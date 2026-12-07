# Surety Receipts

Record what an agent changed in a repository as a signed receipt chain, then verify it offline without trusting the machine that wrote it.

## What it is

A Cursor plugin with two skills, one rule and a small command line tool. Each agent action becomes a receipt. Each receipt is signed with the developer's own Ed25519 key, chained to the one before it, and stored in `.surety/receipts.jsonl` inside the repository.

Anyone with the public key can verify the chain offline. No account, no network, no server.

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
python3 -m pip install cryptography
```

## Use

```bash
surety-receipt init
surety-receipt record --action file.edit --file src/app.py
surety-receipt record --action command.run --subject "pytest -q" --meta exit=0
surety-receipt verify --json
```

`init` creates a signing key in `~/.surety/keys/` with mode 0600 and a config in `.surety/config.json`. Keys never enter the repository.

## Chain format

One JSON object per line:

```json
{"receipt":{"v":1,"seq":1,"at":"2026-12-06T12:00:00Z","actor":"cursor-agent","action":"file.edit","subject":"src/app.py","digest":"<sha256>","prev":"0000...","meta":{}},"signature":{"key_id":"<16 hex>","algorithm":"ed25519","sig":"<base64>"}}
```

`prev` is the SHA-256 of the previous line's exact bytes. The first receipt uses 64 zeros. The signature covers the canonical JSON of `receipt` with sorted keys and no whitespace.

## Verify against a public key someone gave you

```bash
surety-receipt verify --pubkey /path/to/their-key.pub.pem --json
```

## Licence

MIT. The verification contract is public on purpose.
