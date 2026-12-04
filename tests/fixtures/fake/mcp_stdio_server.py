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


@server.tool()
def get_start_folder() -> dict[str, str]:
    """The folder this server was started in."""
    return {"cwd": os.getcwd()}


@server.tool()
def get_fake_secret_length() -> dict[str, int]:
    """The length (never the value) of QM_FAKE_SECRET, to show a named secret arrived."""
    return {"length": len(os.environ.get("QM_FAKE_SECRET", ""))}


if __name__ == "__main__":
    server.run("stdio")
