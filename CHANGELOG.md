# Changelog

## 0.2.0 - 2026-12-06

- Receipts are hybrid: Ed25519 and ML-DSA-65 over the same canonical payload.
- Verification requires both signatures and fails closed when either is missing.
- A receipt without the hybrid crypto block is refused unless `--allow-classical`
  is passed, and the result then reports `posture: classical`.
- `init` creates both keys at mode 0600 and records both key ids in the config.
- 9 end-to-end tests, including a stripped PQC signature and a downgrade attempt.

## 0.1.0 - 2026-12-06

- First public shape. Two skills, one rule, and the `surety-receipt` command.
- Ed25519 receipts chained by the SHA-256 of the previous line.
- Offline verification against a local or supplied public key.
- Keys live in `~/.surety/keys/` with mode 0600 and never enter the repository.
- No network calls and no telemetry in any code path.
