import json

from app.main import app


async def asgi_request(
    method: str,
    path: str,
    body: dict | None = None,
    raw_body: bytes | None = None,
    headers: dict[str, str] | None = None,
    query_string: str = "",
) -> tuple[int, dict | list]:
    payload = (
        raw_body
        if raw_body is not None
        else (json.dumps(body).encode() if body is not None else b"")
    )
    header_list: list[tuple[bytes, bytes]] = []
    if body is not None or raw_body is not None:
        header_list.append((b"content-type", b"application/json"))
    if headers:
        for key, value in headers.items():
            header_list.append((key.lower().encode(), value.encode()))

    raw_path = f"{path}?{query_string}" if query_string else path
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": path,
        "raw_path": raw_path.encode(),
        "query_string": query_string.encode(),
        "headers": header_list,
        "server": ("testserver", 80),
    }

    sent = False

    async def receive():
        nonlocal sent
        if not sent:
            sent = True
            return {"type": "http.request", "body": payload, "more_body": False}
        return {"type": "http.disconnect"}

    status_code = 0
    chunks: list[bytes] = []

    async def send(message):
        nonlocal status_code
        if message["type"] == "http.response.start":
            status_code = message["status"]
        elif message["type"] == "http.response.body":
            chunks.append(message.get("body", b""))

    await app(scope, receive, send)
    return status_code, json.loads(b"".join(chunks).decode())
