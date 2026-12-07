# Surety Receipts

![Surety](assets/logo.png)

Record what an agent changed in a repository as a hybrid signed receipt chain, then verify it offline without trusting the machine that wrote it.

## What it is

A Cursor plugin with two skills, one rule and a small command line tool. Each agent action becomes a receipt. Each receipt is signed twice, with the developer's own Ed25519 key and with an ML-DSA-65 post-quantum key, chained to the one before it, and stored in `.surety/receipts.jsonl` inside the repository.

Verification requires both signatures and fails closed if either is missing. A receipt that declares no hybrid posture is refused unless the verifier is explicitly told to accept classical chains, and then the result reports `posture: classical`.

Anyone with the two public keys can verify the chain offline. No account, no network, no server.

## What it is not

- Not an audit, a certification or a compliance grade.
- Not a record of whether a change was correct, reviewed or authorised.
- Not a data collector. Nothing leaves the machine.
- Not a wrapper around the WitnessOS engine. The engine is not imported, linked or downloaded.

A passing chain proves integrity and authorship. Nothing more, and the skill text says so.

## Install

Add `bin/` to your PATH, or call the script directly:

```bash
chmod +x bin/surety-receipt
python3 -m pip install --upgrade cryptography
```

ML-DSA needs a recent `cryptography`. Verified on 51.0.1. Version 46.x does not ship the `mldsa` module and the command says so rather than failing silently.

## Use

```bash
surety-receipt init
surety-receipt record --action file.edit --file src/app.py
surety-receipt record --action command.run --subject "pytest -q" --meta exit=0
surety-receipt verify --json
```

`init` creates two signing keys in `~/.surety/keys/`, `ed25519.pem` and `ml-dsa-65.pem`, both mode 0600, plus a config in `.surety/config.json` that records the hybrid posture and both key ids. Keys never enter the repository.

## Chain format

One JSON object per line:

```json
{"receipt":{"v":1,"seq":1,"at":"2026-12-06T12:00:00Z","actor":"cursor-agent","action":"file.edit","subject":"src/app.py","digest":"<sha256>","prev":"0000...","meta":{},"crypto":{"posture":"hybrid","signature_suites":["ed25519","ml-dsa-65"],"hash_suite":"sha256","key_id":"<16 hex>","pqc_key_id":"<16 hex>"}},"signatures":[{"key_id":"<16 hex>","algorithm":"ed25519","sig":"<base64>"},{"key_id":"<16 hex>","algorithm":"ml-dsa-65","sig":"<base64>"}]}
```

`prev` is the SHA-256 of the previous line's exact bytes. The first receipt uses 64 zeros. Both signatures cover the same canonical JSON of `receipt` with sorted keys and no whitespace.

## Verify against public keys someone gave you

```bash
surety-receipt verify --pqc-pubkey /path/to/their-ml-dsa-65.pub.pem --pubkey /path/to/their-ed25519.pub.pem --json
```

## Licence

MIT. The verification contract is public on purpose.
