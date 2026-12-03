"""Centralise structured validation, transient retries, fallback and content-free telemetry."""

import asyncio
import importlib
import json
import logging
import random
import time
from typing import Protocol
import httpx
from pydantic import ValidationError
from app.config import settings
from app.errors import LLMOutputError, Problem
from app.llm.cache import Cache, cache_key


class LLM(Protocol):
    async def generate_json(self, *, role, system, user, schema, stage, images=(), temperature=0.0): ...


class Client:
    def __init__(self, config=settings, *, replay=False, record_allowed=False, cache=None):
        self.config = config
        self.mode = "replay" if replay else config.llm_mode
        self.cache = cache or Cache()
        self.record_allowed = record_allowed
        self.degraded = False
        self.calls = 0
        self.metrics = []
        self.exact_dialogue = False

    async def generate_json(self, *, role, system, user, schema, stage, images=(), temperature=0.0):
        key = cache_key(stage, role, system, user, images, schema)
        if self.mode == "replay":
            started = time.perf_counter()
            response = self.cache.read(key, schema)
            self.metrics.append(
                {
                    "stage": stage,
                    "role": role,
                    "ms": round((time.perf_counter() - started) * 1000, 2),
                    "source": "replay",
                }
            )
            return response
        if self.config.reason:
            raise Problem("not_ready", self.config.reason, 503)
        roles = (
            [role, "fast"]
            if role == "reason" and self.config.reason_model != self.config.fast_model
            else [role]
        )
        for model_role in roles:
            try:
                data = await self._validated(model_role, system, user, images, schema, temperature, stage)
            except Problem as err:
                if model_role != roles[-1] and err.error["code"] == "provider_busy":
                    self.degraded = True
                    continue
                raise
            if self.mode == "record" and self.record_allowed:
                self.cache.write(key, data)
            return data

    async def _validated(self, role, system, user, images, schema, temperature, stage):
        request = importlib.import_module("app.llm." + self.config.llm_provider).request
        model = getattr(self.config, role + "_model")
        for repair in range(2):
            for retry in range(self.config.llm_max_retries + 1):
                if self.calls >= self.config.call_budget:
                    raise Problem(
                        "budget", "This notebook has reached its help limit. Start a fresh notebook.", 429
                    )
                self.calls += 1
                started = time.monotonic()
                try:
                    raw, tokens = await asyncio.wait_for(
                        request(self.config.key, model, system, user, images, schema, temperature),
                        self.config.llm_timeout_s,
                    )
                    metric = dict(
                        stage=stage,
                        role=role,
                        ms=round((time.monotonic() - started) * 1000),
                        retry=retry,
                        tokens=tokens,
                    )
                    self.metrics.append(metric)
                    logging.getLogger("kalam").info(json.dumps(metric))
                    return schema.model_validate_json(raw or "")
                except (ValidationError, ValueError) as err:
                    if repair:
                        raise LLMOutputError() from None
                    details = (
                        [str(e["loc"]) for e in err.errors()]
                        if isinstance(err, ValidationError)
                        else ["JSON"]
                    )
                    user += "\nRepair the invalid fields: " + ", ".join(details)
                    break
                except Exception as err:
                    status = getattr(err, "status_code", None) or getattr(err, "code", None)
                    network = (
                        isinstance(err, (TimeoutError, ConnectionError, httpx.TransportError))
                        or "Connection" in type(err).__name__
                        or "Timeout" in type(err).__name__
                    )
                    if status in (401, 403, 404):
                        self.config._provider_problem = "Check the server API key and model IDs, then restart Kalam. Sample notebooks are available."
                    if not network and status != 429 and not (isinstance(status, int) and status >= 500):
                        raise Problem(
                            "provider_config",
                            "Check the server key and model access, or try a sample.",
                            503,
                        ) from None
                    if retry == self.config.llm_max_retries:
                        raise Problem(
                            "provider_busy", "The tutor is busy. Your work is here. Try again.", 503
                        ) from None
                    delay = getattr(getattr(err, "response", None), "headers", {}).get("retry-after", "")
                    await asyncio.sleep(
                        min(60, float(delay))
                        if delay.replace(".", "", 1).isdigit()
                        else 2**retry + random.random()
                    )
        raise LLMOutputError()
