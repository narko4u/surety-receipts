---
name: verify-agent-work
description: Verify a receipt chain before claiming work is done or reporting to a reviewer
---

# Verify agent work

## Trigger

Before saying a task is complete, before opening a pull request, and whenever a reviewer asks what the agent changed.

## Workflow

1. Run `surety-receipt verify --json` in the repository root.
2. If it exits zero, report the receipt count and the head hash.
3. If it exits non-zero, stop and report the first failing sequence number and the named error. Do not repair the chain by hand.
4. For a specific change, find its receipt by subject and quote the digest, the timestamp and the sequence number.
5. If a reviewer supplies a public key, re-run with `--pubkey <path>` and report the result against that key.

## Rules

- A passing chain proves integrity and authorship of the receipts. It does not prove the change was reviewed, correct or complete.
- Never describe a receipt chain as an audit, a certification or a grade.
- Never paste private key material, and never ask a user to send it.
- If the repository has no receipts, say so plainly rather than implying coverage.

## Output

- Pass or fail
- Receipt count and head hash
- The first failing sequence number when the chain fails
