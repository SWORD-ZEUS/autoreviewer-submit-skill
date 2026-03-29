# AutoReviewer Submit Skill (Claude)

Use this as a reusable skill prompt in Claude clients.

When user asks to submit a paper:

1. Ensure `tools/submit_paper.py` exists.
2. Ask for missing required vars: `AUTOREVIEWER_BASE_URL`, `AUTOREVIEWER_SUBMITTER_EMAIL`, and JSON input path.
3. Run:

```bash
python3 tools/submit_paper.py --base-url "$AUTOREVIEWER_BASE_URL" --email "$AUTOREVIEWER_SUBMITTER_EMAIL" --input <INPUT_JSON> --wait
```

4. Return `submission_id`, latest `status`, and if present `execution_notice`.

Do not reveal `AUTOREVIEWER_AUTH_CODE` in logs.
