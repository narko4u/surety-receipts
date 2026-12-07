"""End-to-end tests for the surety-receipt command.

Each test runs the real script in a temporary repository with an isolated
SURETY_HOME, so no test can touch the developer's own keys.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "bin" / "surety-receipt"


def run(repo: Path, home: Path, *args: str) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["SURETY_HOME"] = str(home)
    return subprocess.run(
        [sys.executable, str(CLI), *args],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def setup(tmp_path: Path) -> tuple[Path, Path]:
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "src" / "app.py").write_text("print('hi')\n", encoding="utf-8")
    home = tmp_path / "home"
    result = run(repo, home, "init")
    assert result.returncode == 0, result.stderr
    return repo, home


def test_init_creates_key_with_0600(tmp_path: Path) -> None:
    repo, home = setup(tmp_path)
    key = home / "keys" / "ed25519.pem"
    assert key.is_file()
    assert (key.stat().st_mode & 0o777) == 0o600
    assert (repo / ".surety" / "config.json").is_file()
    assert not (repo / ".surety" / "keys").exists()


def test_record_and_verify(tmp_path: Path) -> None:
    repo, home = setup(tmp_path)
    assert run(repo, home, "record", "--action", "file.edit", "--file", "src/app.py").returncode == 0
    assert run(
        repo, home, "record", "--action", "command.run", "--subject", "pytest -q",
        "--meta", "exit=0",
    ).returncode == 0
    result = run(repo, home, "verify", "--json")
    assert result.returncode == 0
    payload = json.loads(result.stdout)
    assert payload["valid"] is True
    assert payload["receipts"] == 2


def test_tampered_payload_fails(tmp_path: Path) -> None:
    repo, home = setup(tmp_path)
    run(repo, home, "record", "--action", "file.edit", "--file", "src/app.py")
    run(repo, home, "record", "--action", "file.edit", "--file", "src/app.py")
    chain = repo / ".surety" / "receipts.jsonl"
    lines = chain.read_text(encoding="utf-8").splitlines()
    lines[0] = lines[0].replace("src/app.py", "src/other.py")
    chain.write_text("\n".join(lines) + "\n", encoding="utf-8")
    result = run(repo, home, "verify", "--json")
    assert result.returncode == 1
    payload = json.loads(result.stdout)
    assert payload["valid"] is False
    assert payload["errors"][0]["error"] == "signature does not verify"


def test_removed_receipt_fails(tmp_path: Path) -> None:
    repo, home = setup(tmp_path)
    for _ in range(3):
        run(repo, home, "record", "--action", "file.edit", "--file", "src/app.py")
    chain = repo / ".surety" / "receipts.jsonl"
    lines = chain.read_text(encoding="utf-8").splitlines()
    del lines[1]
    chain.write_text("\n".join(lines) + "\n", encoding="utf-8")
    result = run(repo, home, "verify", "--json")
    assert result.returncode == 1
    payload = json.loads(result.stdout)
    assert any("sequence" in item["error"] for item in payload["errors"])


def test_unknown_action_is_refused(tmp_path: Path) -> None:
    repo, home = setup(tmp_path)
    result = run(repo, home, "record", "--action", "file.rename", "--file", "src/app.py")
    assert result.returncode != 0
    assert "invalid choice" in result.stderr


def test_verify_with_supplied_public_key(tmp_path: Path) -> None:
    repo, home = setup(tmp_path)
    run(repo, home, "record", "--action", "file.edit", "--file", "src/app.py")
    pub = home / "keys" / "ed25519.pub.pem"
    result = run(repo, home, "verify", "--json", "--pubkey", str(pub))
    assert result.returncode == 0
