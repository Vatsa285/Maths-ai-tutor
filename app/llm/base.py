"""Centralise structured validation, transient retries, fallback and content-free telemetry."""

import asyncio
import importlib
import json
import logging
import random
import time
from email.utils import parsedate_to_datetime
from typing import Protocol
import httpx
from pydantic import ValidationError
from app.config import settings
from app.errors import LLMOutputError, Problem
from app.llm.cache import Cache, cache_key


class LLM(Protocol):
    async def generate_json(self, *, role, system, user, schema, stage, images=(), temperature=0.0): ...


def retry_delay(err, retry):
    value = getattr(getattr(err, "response", None), "headers", {}).get("retry-after")
    if value:
        try:
            return max(0, float(value))
        except ValueError:
            try:
                return max(0, parsedate_to_datetime(value).timestamp() - time.time())
            except (TypeError, ValueError, OverflowError):
                pass
    details = getattr(err, "details", None)
    if isinstance(details, dict):
        for item in details.get("error", details).get("details", []):
            if item.get("@type") == "type.googleapis.com/google.rpc.RetryInfo":
                delay = str(item.get("retryDelay", "")).removesuffix("s")
                if delay.replace(".", "", 1).isdigit():
                    return float(delay)
    return 2**retry + random.random()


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
        self.legacy_dialogue = False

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
        if self.config.setup_error:
            raise Problem("not_ready", self.config.setup_error, 503)
        roles = (
            [role, "fast"]
            if role == "reason" and self.config.reason_model != self.config.fast_model
            else [role]
        )
        for model_role in roles:
            try:
                data = await self._validated(model_role, system, user, images, schema, temperature, stage)
            except Problem as err:
                code = err.error["code"]
                if model_role != roles[-1] and code in (
                    "provider_busy",
                    "provider_quota",
                    "provider_timeout",
                    "provider_model",
                ):
                    self.degraded = True
                    continue
                if code in ("provider_model", "provider_access"):
                    self.config._model_errors[getattr(self.config, model_role + "_model")] = str(err)
                raise
            self.config._model_errors.pop(getattr(self.config, model_role + "_model"), None)
            if self.mode == "record" and self.record_allowed:
                self.cache.write(key, data)
            return data

    async def _validated(self, role, system, user, images, schema, temperature, stage):
        request = importlib.import_module("app.llm." + self.config.llm_provider).request
        model = getattr(self.config, role + "_model")
        for repair in range(2):
            for retry in range(self.config.llm_max_retries + 1):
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
                    if status == 404:
                        raise Problem(
                            "provider_model",
                            f"The provider could not find the configured {role} model. "
                            f"Check {role.upper()}_MODEL in the server .env and restart AnkhaBodha.",
                            503,
                        ) from None
                    if status in (401, 403) or (status == 400 and "api key" in str(err).lower()):
                        raise Problem(
                            "provider_access",
                            "The provider denied access. Check the server API key and its model permissions.",
                            503,
                        ) from None
                    if not network and status != 429 and not (isinstance(status, int) and status >= 500):
                        raise Problem(
                            "provider_config",
                            "The provider rejected the request. Check that the configured model supports "
                            "the requested inputs and structured output.",
                            503,
                        ) from None
                    delay = retry_delay(err, retry)
                    # Return control for long provider cooldowns. Never retry ahead of Retry-After.
                    if retry == self.config.llm_max_retries or delay > 5:
                        if status == 429:
                            raise Problem(
                                "provider_quota",
                                "The provider reached a usage limit. Check the project's "
                                "model quota or retry after the limit resets.",
                                429,
                            ) from None
                        if isinstance(err, TimeoutError) or "Timeout" in type(err).__name__:
                            raise Problem(
                                "provider_timeout", "The model took too long. Please retry.", 503
                            ) from None
                        raise Problem(
                            "provider_busy", "The provider is unavailable. Please retry shortly.", 503
                        ) from None
                    await asyncio.sleep(delay)
        raise LLMOutputError()
