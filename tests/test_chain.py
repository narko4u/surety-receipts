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


def test_init_creates_hybrid_keys_with_0600(tmp_path: Path) -> None:
    repo, home = setup(tmp_path)
    for name in ("ed25519.pem", "ml-dsa-65.pem"):
        key = home / "keys" / name
        assert key.is_file(), name
        assert (key.stat().st_mode & 0o777) == 0o600
    config = json.loads((repo / ".surety" / "config.json").read_text(encoding="utf-8"))
    assert config["posture"] == "hybrid"
    assert config["signature_suites"] == ["ed25519", "ml-dsa-65"]
    assert config["pqc_key_id"]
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
    assert payload["errors"][0]["error"] == "ed25519 signature does not verify"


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
    pqc_pub = home / "keys" / "ml-dsa-65.pub.pem"
    result = run(
        repo, home, "verify", "--json",
        "--pubkey", str(pub), "--pqc-pubkey", str(pqc_pub),
    )
    assert result.returncode == 0
    assert json.loads(result.stdout)["posture"] == "hybrid"


def test_receipt_carries_both_signatures(tmp_path: Path) -> None:
    repo, home = setup(tmp_path)
    run(repo, home, "record", "--action", "file.edit", "--file", "src/app.py")
    line = (repo / ".surety" / "receipts.jsonl").read_text(encoding="utf-8").strip()
    envelope = json.loads(line)
    algorithms = {item["algorithm"] for item in envelope["signatures"]}
    assert algorithms == {"ed25519", "ml-dsa-65"}
    assert envelope["receipt"]["crypto"]["posture"] == "hybrid"
    # Both signatures cover the same canonical payload.
    assert len({item["sig"] for item in envelope["signatures"]}) == 2


def test_missing_pqc_signature_fails_closed(tmp_path: Path) -> None:
    repo, home = setup(tmp_path)
    run(repo, home, "record", "--action", "file.edit", "--file", "src/app.py")
    chain = repo / ".surety" / "receipts.jsonl"
    envelope = json.loads(chain.read_text(encoding="utf-8").strip())
    envelope["signatures"] = [
        item for item in envelope["signatures"] if item["algorithm"] == "ed25519"
    ]
    chain.write_text(json.dumps(envelope, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
    result = run(repo, home, "verify", "--json")
    assert result.returncode == 1
    payload = json.loads(result.stdout)
    assert any("missing ml-dsa-65 signature" in item["error"] for item in payload["errors"])


def test_classical_receipt_is_refused_by_default(tmp_path: Path) -> None:
    repo, home = setup(tmp_path)
    run(repo, home, "record", "--action", "file.edit", "--file", "src/app.py")
    chain = repo / ".surety" / "receipts.jsonl"
    envelope = json.loads(chain.read_text(encoding="utf-8").strip())
    envelope["receipt"].pop("crypto", None)
    chain.write_text(json.dumps(envelope, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
    result = run(repo, home, "verify", "--json")
    assert result.returncode == 1
    payload = json.loads(result.stdout)
    assert payload["posture"] == "classical"
    assert any("hybrid crypto block" in item["error"] for item in payload["errors"])
