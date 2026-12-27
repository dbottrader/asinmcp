#!/usr/bin/env python3
"""ASIN-HHC Verify MCP — minimal read-only client stub.

Connects to the public, read-only MCP server and prints what it returns.
No API key, no signup, no writes. Standard library only.

Usage:
    python3 client-stub.py

Expected output: the server name and version, the 12 tools from tools/list,
then the ledger head and the checkpoint witness status.

The MCP protocol version is negotiated at initialize: the server answers
with the version it speaks. PROTOCOL_VERSION below is the version this stub
offers first; if initialize fails, the server's answer names the version
it speaks — set the constant to that and run again. The server release
(1.0.0) is not a protocol version.
"""

import json
import sys
import urllib.error
import urllib.request

MCP_URL = "https://asin-hhc.org/mcp"
TIMEOUT_SECONDS = 30
PROTOCOL_VERSION = "2024-11-05"


def post_raw(payload, session_id=None):
    """POST one JSON-RPC message. Returns (body text, session id)."""
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(MCP_URL, data=data, method="POST")
    request.add_header("Content-Type", "application/json")
    request.add_header("Accept", "application/json, text/event-stream")
    if session_id:
        request.add_header("Mcp-Session-Id", session_id)
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return response.read().decode("utf-8"), response.headers.get(
            "Mcp-Session-Id", session_id
        )


def parse_message(body):
    """Parse one MCP reply: plain JSON, or the first data: line of an SSE stream."""
    for line in body.splitlines():
        line = line.strip()
        if line.startswith("data:"):
            return json.loads(line[5:].strip())
    return json.loads(body)


def rpc(method, params, request_id, session_id=None):
    """Send one request and return (result, session id). Raises on MCP error."""
    payload = {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}
    body, session_id = post_raw(payload, session_id)
    message = parse_message(body)
    if "error" in message:
        raise RuntimeError("MCP error for %s: %s" % (method, message["error"]))
    return message.get("result"), session_id


def notify(method, session_id=None):
    """Send one notification (no reply expected)."""
    post_raw({"jsonrpc": "2.0", "method": method}, session_id)


def main():
    try:
        result, session_id = rpc(
            "initialize",
            {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "asin-hhc-verify-stub", "version": "1.0.0"},
            },
            request_id=1,
        )
        server = result.get("serverInfo", {})
        print(
            "Server: %s %s (protocol %s)"
            % (
                server.get("name"),
                server.get("version"),
                result.get("protocolVersion"),
            )
        )
        notify("notifications/initialized", session_id)
        tools, session_id = rpc("tools/list", {}, 2, session_id)
        names = [tool["name"] for tool in tools.get("tools", [])]
        print("Tools (%d): %s" % (len(names), ", ".join(names)))
        for request_id, tool in ((3, "ledger_head"), (4, "checkpoint_status")):
            result, session_id = rpc(
                "tools/call", {"name": tool, "arguments": {}}, request_id, session_id
            )
            print("--- %s ---" % tool)
            print(json.dumps(result, indent=2))
    except urllib.error.HTTPError as exc:
        print("STUB FAILED: HTTP %s: %s" % (exc.code, exc.read().decode("utf-8")[:500]))
        return 1
    except (urllib.error.URLError, RuntimeError, ValueError, KeyError) as exc:
        print("STUB FAILED: %s" % exc)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
