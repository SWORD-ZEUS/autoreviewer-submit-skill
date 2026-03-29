# AutoReviewer Submit Skill (OpenClaw)

Goal: submit one paper payload to AutoReviewer safely.

Execution steps:

1. Validate required env vars and JSON input path.
2. Execute:

```bash
python3 tools/submit_paper.py --base-url "$AUTOREVIEWER_BASE_URL" --email "$AUTOREVIEWER_SUBMITTER_EMAIL" --input <INPUT_JSON> --wait
```

3. Output concise result: `submission_id`, `status`, and links if available.

Security:

- Do not print secret headers or auth codes.
