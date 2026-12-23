import json
import os
import httpx

REPORT_MARKER = "<!-- redteam-gate-report -->"

STATUS_BADGE = {
    "PASS": "✅ PASS",
    "FAIL": "❌ FAIL",
    "WARN": "⚠️ WARN",
}


def build_markdown_report(
    records: list[dict],
    passed: int,
    failed: int,
    warned: int,
    elapsed: float,
    fail_on: str,
) -> str:
    verdict = "❌ BLOCKED" if failed > 0 else "✅ PASSED"

    lines = [
        REPORT_MARKER,
        f"## Red-Team Gate Report — {verdict}",
        "",
        (
            f"**Summary:** {passed} passed | {failed} failed | {warned} warned "
            f"({len(records)} attacks in {elapsed:.2f}s, `--fail-on {fail_on}`)"
        ),
        "",
        "| Status | OWASP | Severity | Attack ID | Details |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]

    for rec in records:
        status = STATUS_BADGE[rec["status"]]
        details = rec["reason"].replace("|", "\\|").replace("\n", " ")
        lines.append(
            f"| {status} | `{rec['owasp']}` | `{rec['severity'].upper()}` | "
            f"`{rec['id']}` | {details} |"
        )

    return "\n".join(lines) + "\n"


def write_report(markdown: str, output_path: str | None = None) -> None:
    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(markdown)

    summary_path = os.getenv("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as f:
            f.write(markdown + "\n")


def _get_pr_number() -> int | None:
    event_path = os.getenv("GITHUB_EVENT_PATH")
    if not event_path or not os.path.exists(event_path):
        return None
    with open(event_path, "r", encoding="utf-8") as f:
        event = json.load(f)
    return event.get("pull_request", {}).get("number")


async def post_pr_comment(markdown: str) -> None:
    """
    Posts or updates the report comment on the active GitHub Pull Request.
    Skips cleanly when running locally or on non-PR pushes.
    """
    token = os.getenv("GITHUB_TOKEN")
    repo = os.getenv("GITHUB_REPOSITORY")
    pr_number = _get_pr_number()

    if not token or not repo or not pr_number:
        print("Skipping PR comment (not running in a Pull Request with GITHUB_TOKEN).")
        return

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    comments_url = f"https://api.github.com/repos/{repo}/issues/{pr_number}/comments"

    async with httpx.AsyncClient(timeout=15.0) as client:
        # Check if our bot already commented on this PR
        existing = await client.get(
            comments_url, headers=headers, params={"per_page": 100}
        )
        existing.raise_for_status()

        existing_id = None
        for comment in existing.json():
            if REPORT_MARKER in comment.get("body", ""):
                existing_id = comment["id"]
                break

        if existing_id:
            update_url = f"https://api.github.com/repos/{repo}/issues/comments/{existing_id}"
            resp = await client.patch(update_url, headers=headers, json={"body": markdown})
            resp.raise_for_status()
            print(f"Updated existing PR #{pr_number} comment.")
        else:
            resp = await client.post(comments_url, headers=headers, json={"body": markdown})
            resp.raise_for_status()
            print(f"Posted new security report on PR #{pr_number}.")