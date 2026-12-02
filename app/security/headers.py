from starlette.types import ASGIApp, Receive, Scope, Send

CDN = "https://cdn.jsdelivr.net"
CSP = (
    "default-src 'self'; "
    f"script-src 'self' {CDN}; "
    f"style-src 'self' {CDN} 'unsafe-inline'; "
    f"img-src 'self' data:; font-src 'self' {CDN}; "
    "connect-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'self'; object-src 'none'"
)


class SecurityHeadersMiddleware:
    def __init__(self, app: ASGIApp, hsts: bool = False) -> None:
        self.app = app
        self.headers = [
            (b"x-content-type-options", b"nosniff"),
            (b"x-frame-options", b"DENY"),
            (b"referrer-policy", b"same-origin"),
            (b"content-security-policy", CSP.encode()),
            (b"permissions-policy", b"camera=(), microphone=(), geolocation=()"),
            # Ask search engines not to index either app (a courtesy, not a security control).
            (b"x-robots-tag", b"noindex, nofollow"),
        ]
        if hsts:
            self.headers.append((b"strict-transport-security", b"max-age=31536000"))

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                existing = {k.lower() for k, _ in message.get("headers", [])}
                message["headers"] = list(message.get("headers", [])) + [
                    (k, v) for k, v in self.headers if k not in existing]
            await send(message)

        await self.app(scope, receive, send_with_headers)
