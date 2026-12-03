"""Bound memory and request frequency before multipart decoding and protect private responses."""

import re
import time
from urllib.parse import urlsplit
from collections import OrderedDict
from fastapi.responses import JSONResponse
from app.config import settings


class Buckets:
    def __init__(self):
        self.entries = OrderedDict()

    def allow(self, key, limit):
        now = time.monotonic()
        last, tokens = self.entries.pop(key, (now, limit))
        tokens = min(float(limit), tokens + (now - last) * limit / 60)
        allowed = tokens >= 1
        self.entries[key] = (now, tokens - 1 if allowed else tokens)
        while len(self.entries) > 4096:
            self.entries.popitem(last=False)
        return allowed


buckets = Buckets()
HEADERS = {
    "content-security-policy": "default-src 'self'; script-src 'self' https://cdn.jsdelivr.net; style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; font-src 'self' https://cdn.jsdelivr.net; img-src 'self' blob: data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
    "x-frame-options": "DENY",
}


class BoundRequests:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        path = scope["path"]

        async def safe_send(event):
            if event["type"] == "http.response.start":
                hdrs = list(event.get("headers", []))
                hdrs.extend((k.encode(), v.encode()) for k, v in HEADERS.items())
                if path.startswith("/api/"):
                    hdrs.append((b"cache-control", b"no-store"))
                event = {**event, "headers": hdrs}
            await send(event)

        async def fail(code, msg, status):
            return await JSONResponse(
                {"error": {"code": code, "message_key": code, "message": msg}},
                status_code=status,
                headers={"Retry-After": "2"} if status == 429 else {},
            )(scope, receive, safe_send)

        headers = dict(scope["headers"])
        if scope["method"] in ("POST", "DELETE"):
            origin = headers.get(b"origin", b"").decode("latin1")
            if origin and urlsplit(origin).netloc != headers.get(b"host", b"").decode("latin1"):
                return await fail("origin", "Open the tutor in its own window.", 403)
            limit = settings.rate_limit_per_min
            peer = (scope.get("client") or ("local",))[0]
            match = re.match(r"^/api/sessions/([^/]+)", path)
            if not buckets.allow(("ip", peer), limit) or (
                match and not buckets.allow(("session", match[1]), limit)
            ):
                return await fail("rate", "Give the tutor a moment, then retry.", 429)
        if scope["method"] != "POST":
            return await self.app(scope, receive, safe_send)
        maximum = (
            (settings.max_images * settings.max_upload_mb + 1) * 1024**2
            if path == "/api/sessions"
            else (settings.max_upload_mb * 1.4 + 1) * 1024**2
        )
        length = headers.get(b"content-length", b"0")
        if not length.isdigit() or int(length) > maximum:
            return await fail("large", "Choose fewer or smaller photos, then try again.", 413)
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body.extend(message.get("body", b""))
            if len(body) > maximum:
                return await fail("large", "Choose fewer or smaller photos, then try again.", 413)
            if not message.get("more_body"):
                break
        consumed = False

        async def buffered():
            nonlocal consumed
            if consumed:
                return await receive()
            consumed = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        await self.app(scope, buffered, safe_send)
