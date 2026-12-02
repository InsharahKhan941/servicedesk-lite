"""Caps the size of multipart (file upload) requests before they are parsed.

The limit is MAX_UPLOAD_MB x files-per-upload plus room for the form fields. Oversized requests
get a friendly 413 page. The body is read and discarded first (up to a hard cap) so the browser
receives the page instead of a reset connection. Each file is checked again individually later.
"""
from starlette.exceptions import HTTPException

HARD_CAP = 200 * 1024 * 1024


class UploadLimitMiddleware:
    def __init__(self, app, limit_bytes, message):
        self.app = app
        self.limit_bytes = limit_bytes  # callable, so tests can change MAX_UPLOAD_MB
        self.message = message

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST":
            return await self.app(scope, receive, send)
        headers = dict(scope.get("headers") or [])
        if not headers.get(b"content-type", b"").lower().startswith(b"multipart/form-data"):
            return await self.app(scope, receive, send)
        limit = self.limit_bytes()
        declared = headers.get(b"content-length", b"")
        too_big = declared.isdigit() and int(declared) > limit
        seen = 0

        async def limited_receive():
            nonlocal seen
            message = await receive()
            if message["type"] == "http.request":
                seen += len(message.get("body", b""))
                if too_big or seen > limit:
                    # drain what the browser is still sending, then refuse
                    while message.get("more_body") and seen <= HARD_CAP:
                        message = await receive()
                        seen += len(message.get("body", b""))
                    raise HTTPException(status_code=413, detail=self.message())
            return message

        return await self.app(scope, limited_receive, send)
