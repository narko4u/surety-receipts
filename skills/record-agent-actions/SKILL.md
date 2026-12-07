---
name: record-agent-actions
description: Record each agent change as a hybrid signed receipt so a later reader can verify what was done
---

# Record agent actions

## Trigger

Any change the agent makes to a repository that a reviewer, an auditor or a customer may later need to verify: file edits, generated files, migrations, dependency bumps, script or command execution, configuration changes.

## Workflow

1. Run `surety-receipt init` once per repository. It creates the local signing key outside the repository and starts the chain.
2. Before or immediately after each change, run:
   `surety-receipt record --action <action> --subject <what changed>`
   with `--file <path>` for a file change or `--digest <sha256>` for content you already hashed.
3. Use these action names, and do not invent new ones: `file.create`, `file.edit`, `file.delete`, `command.run`, `dependency.change`, `config.change`.
4. After a batch of work, run `surety-receipt verify --json` and report the head hash to the user.
5. If verification fails, stop. Do not continue editing. Report the first failing sequence number and the named error.

## Rules

- Never edit, reorder or delete a receipt. The chain is append only.
- Never commit the signing key. It lives in the user's home directory, not the repository.
- Record the real subject. A receipt that says nothing useful is worse than no receipt, because it looks like evidence.
- If a command failed, record `command.run` with the exit code in `--meta`. A failed action is still an action.
- Do not claim a change is verified until `surety-receipt verify` exits zero.

## What this proves

It proves the hybrid receipt chain is internally consistent and that each receipt was signed by the key that the chain names. It does not prove the change was correct, authorised or complete.

## Output

- One appended, hybrid signed receipt per action
- The head hash of the chain
- The verify result, pass or fail with a named error
