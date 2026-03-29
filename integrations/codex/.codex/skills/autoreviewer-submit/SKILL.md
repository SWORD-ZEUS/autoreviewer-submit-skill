---
name: autoreviewer-submit
description: Submit one paper payload to AutoReviewer via intake API with schema validation and optional status polling.
---

# AutoReviewer Submit Skill (Codex)

Use this skill when the user asks to submit a paper to AutoReviewer.

## Required Inputs

- `AUTOREVIEWER_BASE_URL` (default `http://127.0.0.1:8000`)
- `AUTOREVIEWER_SUBMITTER_EMAIL`
- Input JSON path (submission body)

## Optional Inputs

- `AUTOREVIEWER_TARGET_CONFERENCE` (individual submitter)
- `AUTOREVIEWER_AUTH_CODE` (institution submitter)
- `AUTOREVIEWER_AGENT_DID`

## Command

```bash
python3 tools/submit_paper.py \
  --base-url "$AUTOREVIEWER_BASE_URL" \
  --email "$AUTOREVIEWER_SUBMITTER_EMAIL" \
  --input examples/markdown_submission.json \
  --wait
```

## Safety Rules

- Never print auth code in outputs.
- Validate schema before POST.
- Keep payload license as `CC0`.
