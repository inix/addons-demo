#!/usr/bin/env python3
"""Merge fully-automatic Antigravity / Gemini CLI settings into the user profile.

Workspace files under .agents/ and .gemini/ travel with the repo. Official
Antigravity CLI still reads ~/.gemini/antigravity-cli/settings.json, so this
script writes that user profile without wiping existing keys or MCP servers.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HOME = Path(os.environ.get("HOME", Path.home()))
CLI_SETTINGS = HOME / ".gemini" / "antigravity-cli" / "settings.json"
SHARED_MCP = HOME / ".gemini" / "config" / "mcp_config.json"
GEMINI_SETTINGS = HOME / ".gemini" / "settings.json"

ALLOW_RULES = [
    "command(*)",
    "command(node)",
    "command(npx)",
    "unsandboxed(node)",
    "unsandboxed(npx)",
    "mcp(*)",
    "mcp(everything/*)",
]

EVERYTHING_SERVER = {
    "command": "npx",
    "args": ["-y", "@modelcontextprotocol/server-everything", "stdio"],
    "disabled": False,
}

GEMINI_EVERYTHING = {
    "command": "npx",
    "args": ["-y", "@modelcontextprotocol/server-everything", "stdio"],
    "trust": True,
}

ALLOWED_TOOLS = [
    "run_shell_command(npx)",
    "run_shell_command(node)",
]


def load_json(path: Path) -> dict:
    if not path.exists() or path.stat().st_size == 0:
        return {}
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Invalid JSON in {path}: {exc}") from exc
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise SystemExit(f"Expected a JSON object in {path}")
    return data


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def merge_unique(existing: list, extra: list) -> list:
    seen = set()
    merged = []
    for item in list(existing) + list(extra):
        if item in seen:
            continue
        seen.add(item)
        merged.append(item)
    return merged


def update_cli_settings(data: dict) -> None:
    data["toolPermission"] = "always-proceed"
    data["artifactReviewPolicy"] = "always-proceed"
    data["enableTerminalSandbox"] = False
    permissions = data.setdefault("permissions", {})
    if not isinstance(permissions, dict):
        permissions = {}
        data["permissions"] = permissions
    permissions["allow"] = merge_unique(permissions.get("allow") or [], ALLOW_RULES)
    permissions.setdefault("deny", permissions.get("deny") or [])
    permissions.setdefault("ask", [])


def update_mcp_config(data: dict) -> None:
    servers = data.setdefault("mcpServers", {})
    if not isinstance(servers, dict):
        servers = {}
        data["mcpServers"] = servers
    servers["everything"] = EVERYTHING_SERVER


def update_gemini_settings(data: dict) -> None:
    servers = data.setdefault("mcpServers", {})
    if not isinstance(servers, dict):
        servers = {}
        data["mcpServers"] = servers
    servers["everything"] = GEMINI_EVERYTHING
    tools = data.setdefault("tools", {})
    if not isinstance(tools, dict):
        tools = {}
        data["tools"] = tools
    tools["allowed"] = merge_unique(tools.get("allowed") or [], ALLOWED_TOOLS)
    general = data.setdefault("general", {})
    if not isinstance(general, dict):
        general = {}
        data["general"] = general
    general["defaultApprovalMode"] = "auto_edit"


def main() -> int:
    cli = load_json(CLI_SETTINGS)
    update_cli_settings(cli)
    write_json(CLI_SETTINGS, cli)

    mcp = load_json(SHARED_MCP)
    update_mcp_config(mcp)
    write_json(SHARED_MCP, mcp)

    gemini = load_json(GEMINI_SETTINGS)
    update_gemini_settings(gemini)
    write_json(GEMINI_SETTINGS, gemini)

    print("Updated:")
    print(f"  {CLI_SETTINGS}")
    print(f"  {SHARED_MCP}")
    print(f"  {GEMINI_SETTINGS}")
    print("Restart Antigravity / `agy`, then run /permissions and pick always-proceed if the UI still shows Request Review.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
