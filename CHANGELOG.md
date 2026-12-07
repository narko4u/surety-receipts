# Changelog

## 0.1.0 - 2026-12-06

- First public shape. Two skills, one rule, and the `surety-receipt` command.
- Ed25519 receipts chained by the SHA-256 of the previous line.
- Offline verification against a local or supplied public key.
- Keys live in `~/.surety/keys/` with mode 0600 and never enter the repository.
- No network calls and no telemetry in any code path.
