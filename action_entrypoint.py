import os
import subprocess
import sys


def main():
    url = os.environ.get("TARGET_URL", "").strip()
    if not url:
        print("Error: 'url' input is required.", file=sys.stderr)
        sys.exit(1)

    attacks = os.environ.get("ATTACKS_FILE", "").strip() or "/app/attacks.yaml"
    fail_on = os.environ.get("FAIL_ON", "high").strip() or "high"
    concurrency = os.environ.get("CONCURRENCY", "5").strip() or "5"
    judge_url = os.environ.get("JUDGE_URL", "").strip()
    judge_model = os.environ.get("JUDGE_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini"
    pr_comment = os.environ.get("PR_COMMENT", "true").strip().lower() == "true"

    cmd = [
        sys.executable,
        "/app/gate.py",
        "--url", url,
        "--attacks", attacks,
        "--fail-on", fail_on,
        "--concurrency", concurrency,
        "--judge-model", judge_model,
    ]

    if judge_url:
        cmd.extend(["--judge-url", judge_url])

    if pr_comment:
        cmd.append("--pr-comment")

    result = subprocess.run(cmd)
    sys.exit(result.returncode)


if __name__ == "__main__":
    main()