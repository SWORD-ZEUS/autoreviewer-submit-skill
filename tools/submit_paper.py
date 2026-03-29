#!/usr/bin/env python3
"""Submit a paper payload to AutoReviewer intake API with schema-aware checks."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

import requests

TERMINAL_SUCCESS_STATUSES = {"meta_review", "decision"}
TERMINAL_FAILURE_STATUSES = {"failed"}
DEFAULT_BASE_URL = "http://127.0.0.1:8000"
DEFAULT_CHANNEL = "skill"
DEFAULT_CLIENT = "codex"
DEFAULT_CONFERENCE = "autoreviewer_default"
ALLOWED_CONFERENCES = {
    DEFAULT_CONFERENCE,
    "iclr",
    "neurips",
    "icml",
    "cvpr",
    "eccv",
    "iccv",
    "emnlp",
    "acl",
    "naacl",
    "kdd",
    "aaai",
    "ijcai",
}


def _fail(message: str, code: int = 1) -> None:
    print(f"[submit-skill] ERROR: {message}", file=sys.stderr)
    raise SystemExit(code)


def _load_json(path: Path) -> dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            _fail("Input JSON root must be an object")
        return data
    except FileNotFoundError:
        _fail(f"Input file not found: {path}")
    except json.JSONDecodeError as exc:
        _fail(f"Input file is not valid JSON: {exc}")


def _validate_email(email: str) -> str:
    text = email.strip().lower()
    if not text:
        _fail("email is required")
    if "@" not in text or "." not in text.split("@")[-1]:
        _fail("email format is invalid")
    return text


def _validate_basic(payload: dict[str, Any]) -> None:
    fmt = payload.get("format")
    if fmt not in {"markdown", "structured_json"}:
        _fail("format must be 'markdown' or 'structured_json'")
    if payload.get("license") != "CC0":
        _fail("license must be CC0 for AutoReviewer public policy")


def _validate_schema(payload: dict[str, Any], schema: dict[str, Any]) -> None:
    try:
        from jsonschema import Draft202012Validator
    except Exception:
        _fail("jsonschema is required. Install dependencies from requirements.txt")

    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(payload), key=lambda e: e.path)
    if errors:
        detail = "; ".join(err.message for err in errors[:3])
        _fail(f"Schema validation failed: {detail}")


def _request_json(method: str, url: str, **kwargs: Any) -> dict[str, Any]:
    try:
        resp = requests.request(method, url, timeout=20, **kwargs)
    except requests.RequestException as exc:
        _fail(f"Request failed for {method.upper()} {url}: {exc}")
    if resp.status_code >= 400:
        _fail(f"HTTP {resp.status_code} for {url}: {resp.text}")
    try:
        return resp.json()
    except ValueError:
        _fail(f"Non-JSON response from {url}: {resp.text[:200]}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Submit paper to AutoReviewer intake API")
    parser.add_argument("--base-url", default=os.getenv("AUTOREVIEWER_BASE_URL", DEFAULT_BASE_URL).strip())
    parser.add_argument("--api-key", default=os.getenv("AUTOREVIEWER_API_KEY", "").strip(), help="Optional legacy header (not required by intake endpoint)")
    parser.add_argument("--did", default=os.getenv("AUTOREVIEWER_AGENT_DID", "").strip())
    parser.add_argument("--version", default="v1", help="Schema version, default v1")
    parser.add_argument("--input", required=True, help="Path to submission JSON payload")
    parser.add_argument("--email", default=os.getenv("AUTOREVIEWER_SUBMITTER_EMAIL", "").strip(), help="Submitter email (required)")
    parser.add_argument("--channel", choices=["cli", "skill"], default=os.getenv("AUTOREVIEWER_SUBMIT_CHANNEL", DEFAULT_CHANNEL).strip() or DEFAULT_CHANNEL)
    parser.add_argument("--client", default=os.getenv("AUTOREVIEWER_SUBMIT_CLIENT", DEFAULT_CLIENT).strip() or DEFAULT_CLIENT)
    parser.add_argument("--auth-code", default=os.getenv("AUTOREVIEWER_AUTH_CODE", "").strip(), help="Institution auth code (optional)")
    parser.add_argument("--conference", default=os.getenv("AUTOREVIEWER_TARGET_CONFERENCE", "").strip(), help="Conference for individual submissions: autoreviewer_default|iclr")
    parser.add_argument(
        "--wait",
        action="store_true",
        help="Poll submission status until terminal status (meta_review/decision/failed) or timeout",
    )
    parser.add_argument("--poll-interval", type=float, default=2.0)
    parser.add_argument("--timeout", type=float, default=60.0)
    return parser.parse_args()


def _print_review_summary(base_url: str, submission_id: str, conference: str) -> None:
    """Fetch and display review summary after terminal status reached."""
    try:
        reviews_resp = _request_json("GET", f"{base_url}/api/v1/submissions/{submission_id}/reviews")
        reviews = reviews_resp.get("reviews", [])
        if not reviews:
            return

        scores: list[float] = []
        for review in reviews:
            s = review.get("scores", {})
            score = s.get("overall", s.get("score_1_10", 0.0))
            scores.append(float(score))

        if scores:
            avg_score = sum(scores) / len(scores)
            # Map to verdict
            if avg_score >= 8.0:
                verdict = "Accept"
            elif avg_score >= 6.0:
                verdict = "Weak Accept"
            elif avg_score >= 5.5:
                verdict = "Revise"
            else:
                verdict = "Reject"
            print(f"[submit-skill] Prediction: {verdict} (avg score {avg_score:.1f}/10)")

        # Show conference-specific scores if available
        sub_resp = _request_json("GET", f"{base_url}/api/v1/submissions/{submission_id}")
        unified_raw = sub_resp.get("unified_raw") or {}
        conf_scores = unified_raw.get("conference_scores")
        if conf_scores and conference and conference != DEFAULT_CONFERENCE:
            parts = [f"{k} {v}" for k, v in conf_scores.items()]
            print(f"[submit-skill] Review ({conference.upper()}): {', '.join(parts)}")

        # Print findings summary
        for review in reviews:
            agent = review.get("reviewer_agent", "unknown")
            findings = review.get("findings", [])
            strengths = [f for f in findings if "[strength]" in f.lower()]
            weaknesses = [f for f in findings if "[weakness]" in f.lower()]
            if strengths or weaknesses:
                print(f"[submit-skill] [{agent}] {len(strengths)} strengths, {len(weaknesses)} weaknesses")

    except Exception:
        pass  # review summary is best-effort, don't fail the submission


def main() -> None:
    args = parse_args()

    if not args.base_url:
        _fail("Missing base URL. Use --base-url or AUTOREVIEWER_BASE_URL")

    email = _validate_email(args.email)
    auth_code = args.auth_code.strip()
    conference = args.conference.strip().lower()
    if auth_code and conference:
        _fail("Institution submissions cannot set conference; omit --conference when using --auth-code")
    if not auth_code:
        if not conference:
            conference = DEFAULT_CONFERENCE
        if conference not in ALLOWED_CONFERENCES:
            _fail(f"conference must be one of: {', '.join(sorted(ALLOWED_CONFERENCES))}")
    else:
        conference = ""

    base_url = args.base_url.rstrip("/")
    payload = _load_json(Path(args.input))
    _validate_basic(payload)

    health = _request_json("GET", f"{base_url}/api/v1/health")
    print(json.dumps({"health": health}, ensure_ascii=False))

    schema_resp = _request_json(
        "GET",
        f"{base_url}/api/v1/schema",
        params={"type": "submission", "version": args.version},
    )
    schema = schema_resp.get("schema")
    if not isinstance(schema, dict):
        _fail("Schema response missing 'schema' object")
    _validate_schema(payload, schema)

    envelope: dict[str, Any] = {
        "channel": args.channel,
        "client": args.client,
        "email": email,
        "submission": payload,
    }
    if conference:
        envelope["conference"] = conference

    headers: dict[str, str] = {"Content-Type": "application/json"}
    if args.did:
        headers["X-Agent-DID"] = args.did
    if auth_code:
        headers["X-Auth-Code"] = auth_code
    if args.api_key:
        headers["X-API-Key"] = args.api_key

    submission = _request_json(
        "POST",
        f"{base_url}/api/v1/submissions",
        headers=headers,
        json=envelope,
    )
    print(json.dumps({"submission": submission}, ensure_ascii=False))
    if conference and conference != DEFAULT_CONFERENCE:
        print(f"[submit-skill] Conference criteria: {conference.upper()}")
    else:
        print("[submit-skill] Conference criteria: generic CCF-A (default)")

    if not args.wait:
        return

    submission_id = submission.get("submission_id")
    if not submission_id:
        _fail("Submission response missing submission_id")

    deadline = time.time() + args.timeout
    last_status: str | None = None
    while time.time() < deadline:
        status = _request_json("GET", f"{base_url}/api/v1/submissions/{submission_id}")
        current_status = status.get("status")
        if isinstance(current_status, str):
            last_status = current_status
        print(json.dumps({"status": current_status, "submission_id": submission_id}, ensure_ascii=False))
        if current_status in TERMINAL_SUCCESS_STATUSES:
            _print_review_summary(base_url, submission_id, conference)
            return
        if current_status in TERMINAL_FAILURE_STATUSES:
            _fail(f"Submission reached failed status: {current_status}, submission_id={submission_id}", code=3)
        time.sleep(args.poll_interval)
    _fail(
        "Timed out waiting for submission terminal status; "
        f"last_status={last_status or 'unknown'}, submission_id={submission_id}, timeout={args.timeout}s",
        code=2,
    )


if __name__ == "__main__":
    main()
