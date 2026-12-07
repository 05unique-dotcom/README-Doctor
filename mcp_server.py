import hmac
import os

from mcp.server.fastmcp import FastMCP
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

import tools
from config import start

start(dict(os.environ))

mcp = FastMCP("readme-doctor")
mcp.tool()(tools.fetch_readme)
mcp.tool()(tools.propose_readme)
mcp.tool()(tools.open_pr)


class TokenAuth(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        expected = os.environ.get("MCP_AUTH_TOKEN", "")
        given = request.headers.get("authorization", "").removeprefix("Bearer ")
        if not expected or not hmac.compare_digest(given, expected):
            return JSONResponse({"error": "unauthorized"}, status_code=401)
        return await call_next(request)


app = mcp.streamable_http_app()
app.add_middleware(TokenAuth)