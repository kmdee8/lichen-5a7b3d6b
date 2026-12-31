#!/usr/bin/env python3
"""Manage codes.json: generate, revoke, list. Commits and pushes after any change.

codes.json keys codes by SHA-256 hash, never the plain code: the raw file is public, so the plain codes
must never sit in it. `generate` prints each new plain code exactly once; keep it somewhere safe."""
import hashlib
import json
import secrets
import subprocess
import sys
import datetime
from pathlib import Path

CODES_FILE = Path(__file__).parent / "codes.json"


def hash_code(code: str) -> str:
    return hashlib.sha256(code.strip().lower().encode()).hexdigest()


def load() -> dict:
    return json.loads(CODES_FILE.read_text())


def save(data: dict, message: str) -> None:
    CODES_FILE.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    repo_dir = CODES_FILE.parent
    subprocess.run(["git", "add", "codes.json"], cwd=repo_dir, check=True)
    subprocess.run(["git", "commit", "-m", message], cwd=repo_dir, check=True)
    subprocess.run(["git", "push"], cwd=repo_dir, check=True)


def generate(count: int) -> list[str]:
    data = load()
    today = datetime.date.today().isoformat()
    new_codes = []
    for _ in range(count):
        code = secrets.token_hex(16)
        data["codes"][hash_code(code)] = {
            "active": True,
            "redeemedBy": None,
            "redeemedAt": None,
            "createdAt": today,
        }
        new_codes.append(code)
    save(data, f"generate {count} code(s)")
    return new_codes


def revoke(code: str) -> None:
    data = load()
    key = hash_code(code)
    if key not in data["codes"]:
        raise SystemExit(f"Code not found: {code}")
    data["codes"][key]["active"] = False
    save(data, f"revoke {key[:8]}...")


def list_codes() -> None:
    data = load()
    for key, record in sorted(data["codes"].items(), key=lambda kv: kv[1]["createdAt"]):
        status = "active" if record["active"] else "revoked"
        redeemed = record["redeemedBy"] or "-"
        print(f"{key[:12]}...  {status:8}  redeemedBy={redeemed}  created={record['createdAt']}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: manage_codes.py generate <count> | revoke <code> | list")
    cmd = sys.argv[1]
    if cmd == "generate":
        codes = generate(int(sys.argv[2]))
        print("New codes (shown once, keep them safe):")
        print("\n".join(codes))
    elif cmd == "revoke":
        revoke(sys.argv[2])
        print("revoked")
    elif cmd == "list":
        list_codes()
    else:
        raise SystemExit(f"unknown command: {cmd}")
