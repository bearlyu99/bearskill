#!/usr/bin/env python3
"""Configure and validate Getnote OpenAPI credentials.

This script avoids putting secrets in shell history. It writes a small env file
that export_getnote_audio.py can read directly.
"""

from __future__ import annotations

import argparse
import getpass
import json
import os
from pathlib import Path
import re
import stat
import sys
import urllib.error
import urllib.request
import webbrowser


OPENAPI_PAGE = "https://www.biji.com/openapi"
BASE_URL = "https://openapi.biji.com"
DEFAULT_ENV_FILE = Path.home() / ".getnote.env"


def mask_secret(value: str | None) -> str:
    if not value:
        return ""
    if len(value) <= 12:
        return value[:3] + "..." + value[-2:]
    return value[:6] + "..." + value[-4:]


def parse_env_file(path: Path) -> dict[str, str]:
    env: dict[str, str] = {}
    if not path.exists():
        return env
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :]
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip().strip('"').strip("'")
        env[key.strip()] = value
    return env


def load_credentials(env_file: Path) -> tuple[str | None, str | None]:
    env_file_values = parse_env_file(env_file)
    api_key = os.environ.get("GETNOTE_API_KEY") or env_file_values.get("GETNOTE_API_KEY")
    client_id = os.environ.get("GETNOTE_CLIENT_ID") or env_file_values.get("GETNOTE_CLIENT_ID")
    return api_key, client_id


def write_env_file(env_file: Path, api_key: str, client_id: str) -> None:
    env_file.parent.mkdir(parents=True, exist_ok=True)
    content = (
        "# Getnote OpenAPI credentials. Keep this file private.\n"
        f'export GETNOTE_API_KEY="{api_key}"\n'
        f'export GETNOTE_CLIENT_ID="{client_id}"\n'
    )
    env_file.write_text(content, encoding="utf-8")
    env_file.chmod(stat.S_IRUSR | stat.S_IWUSR)


def validate_format(api_key: str, client_id: str) -> list[str]:
    errors: list[str] = []
    if not re.match(r"^gk_(live|test)_[A-Za-z0-9._-]+$", api_key):
        errors.append("GETNOTE_API_KEY 格式不像 gk_live_xxx / gk_test_xxx")
    if not re.match(r"^cli_[A-Za-z0-9_-]+$", client_id):
        errors.append("GETNOTE_CLIENT_ID 格式不像 cli_xxx")
    return errors


def validate_api(api_key: str, client_id: str) -> dict:
    url = f"{BASE_URL}/open/api/v1/resource/note/list?since_id=0"
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": api_key,
            "X-Client-ID": client_id,
            "User-Agent": "Codex/GetnoteSetup/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=25) as response:
        data = json.load(response)
    payload = data.get("data") or data
    return {
        "success": bool(data.get("success", True)),
        "total": payload.get("total"),
        "has_more": payload.get("has_more"),
        "sample_count": len(payload.get("notes") or []),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Configure Getnote OpenAPI credentials safely.")
    parser.add_argument("--env-file", default=str(DEFAULT_ENV_FILE), help="Credential env file path.")
    parser.add_argument("--open-browser", action="store_true", help="Open Getnote OpenAPI page first.")
    parser.add_argument("--check", action="store_true", help="Only check existing credentials.")
    parser.add_argument("--prompt", action="store_true", help="Prompt even if credentials already exist.")
    args = parser.parse_args()

    env_file = Path(args.env_file).expanduser()
    if args.open_browser:
        webbrowser.open(OPENAPI_PAGE)
        print(json.dumps({"opened": OPENAPI_PAGE, "next": "登录后复制 API Key 和 Client ID，再回到终端粘贴。"}, ensure_ascii=False))

    api_key, client_id = load_credentials(env_file)
    need_prompt = args.prompt or not api_key or not client_id

    if args.check and need_prompt:
        print(
            json.dumps(
                {
                    "ok": False,
                    "env_file": str(env_file),
                    "missing": [
                        name
                        for name, value in {
                            "GETNOTE_API_KEY": api_key,
                            "GETNOTE_CLIENT_ID": client_id,
                        }.items()
                        if not value
                    ],
                    "setup": f"python3 {Path(__file__).resolve()} --open-browser",
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1

    if need_prompt:
        print("请在 Get笔记开放平台复制凭证。输入时不会回显 API Key。")
        api_key = getpass.getpass("GETNOTE_API_KEY: ").strip()
        client_id = getpass.getpass("GETNOTE_CLIENT_ID: ").strip()

    assert api_key is not None
    assert client_id is not None

    format_errors = validate_format(api_key, client_id)
    if format_errors:
        print(json.dumps({"ok": False, "format_errors": format_errors}, ensure_ascii=False, indent=2))
        return 2

    try:
        api_result = validate_api(api_key, client_id)
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        print(
            json.dumps(
                {
                    "ok": False,
                    "status": exc.code,
                    "api_key": mask_secret(api_key),
                    "client_id": mask_secret(client_id),
                    "error": body[:500],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 3
    except Exception as exc:  # noqa: BLE001
        print(
            json.dumps(
                {
                    "ok": False,
                    "api_key": mask_secret(api_key),
                    "client_id": mask_secret(client_id),
                    "error": repr(exc),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 3

    if need_prompt:
        write_env_file(env_file, api_key, client_id)

    print(
        json.dumps(
            {
                "ok": True,
                "env_file": str(env_file),
                "api_key": mask_secret(api_key),
                "client_id": mask_secret(client_id),
                "api_result": api_result,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
