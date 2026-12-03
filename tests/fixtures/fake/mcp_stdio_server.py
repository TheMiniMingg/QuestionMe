"""Fake stdio MCP server for tests (generated data only). Started as a subprocess."""

from __future__ import annotations

import os

from mcp.server.fastmcp import FastMCP

from fake_mingstreet import envelope

server = FastMCP("fake-stdio")


@server.tool(structured_output=False)
def get_feature(feature_id: str) -> str:
    """Read a fake feature."""
    import json

    return json.dumps(envelope("get_feature", {"feature": feature_id}))


@server.tool()
def get_env_names() -> dict[str, list[str]]:
    """Names (not values) of the environment variables this server received."""
    return {"names": sorted(os.environ)}


if __name__ == "__main__":
    server.run("stdio")
