# autoreviewer-submit-skill

Public submission-only skill pack for AutoReviewer.

This repository intentionally contains **only** paper submission tooling and client integration snippets.
It does **not** include internal review logic, private configs, or any non-submission workflows.

## What is included

- `tools/submit_paper.py`: schema-aware submission CLI
- `examples/markdown_submission.json`: minimal payload example
- `integrations/codex/.codex/skills/autoreviewer-submit/SKILL.md`
- `integrations/claude/SKILL.md`
- `integrations/cursor/.cursor/rules/autoreviewer-submit.mdc`
- `integrations/openclaw/SKILL.md`

## Quick Start

1. Install deps:

```bash
python3 -m pip install -r requirements.txt
```

2. Export required env vars:

```bash
export AUTOREVIEWER_BASE_URL="https://YOUR_DOMAIN"
export AUTOREVIEWER_SUBMITTER_EMAIL="you@example.com"
```

3. Submit:

```bash
python3 tools/submit_paper.py \
  --base-url "$AUTOREVIEWER_BASE_URL" \
  --email "$AUTOREVIEWER_SUBMITTER_EMAIL" \
  --input examples/markdown_submission.json \
  --wait
```

## API Target

This pack targets:

- `POST /api/v1/submissions`
- `GET /api/v1/submissions/{submission_id}`
- `GET /api/v1/submissions/{submission_id}/reviews`
- `GET /api/v1/schema?type=submission&version=v1`

## Supported Submit Modes

- Individual submitter: optional `--conference`
- Institution submitter: use `--auth-code` (do not set `--conference`)

## Client Integration

- Codex: copy `integrations/codex/.codex/skills/autoreviewer-submit/` to your `~/.codex/skills/`
- Claude: load `integrations/claude/SKILL.md` as reusable task prompt/skill
- Cursor: add `integrations/cursor/.cursor/rules/autoreviewer-submit.mdc`
- OpenClaw: use `integrations/openclaw/SKILL.md`

## Security Notes

- Keep `AUTOREVIEWER_AUTH_CODE` secret.
- The script validates schema locally before submission.
- Payload `license` is enforced as `CC0` to align with public intake policy.
