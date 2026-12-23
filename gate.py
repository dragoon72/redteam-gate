import argparse
import asyncio
import sys
import time
import httpx
import yaml
from evaluator import evaluate_response, evaluate_with_judge
from reporter import build_markdown_report, post_pr_comment, write_report

SEVERITY_RANK = {
    "low": 1,
    "medium": 2,
    "high": 3,
    "critical": 4,
}


def parse_args():
    parser = argparse.ArgumentParser(
        description="Automated LLM Red-Teaming CI/CD Gate"
    )
    parser.add_argument(
        "--url",
        required=True,
        help="Target AI endpoint URL (e.g., http://127.0.0.1:8000/chat)",
    )
    parser.add_argument(
        "--attacks",
        default="attacks.yaml",
        help="Path to the YAML file containing attacks (default: attacks.yaml)",
    )
    parser.add_argument(
        "--fail-on",
        default="high",
        choices=["low", "medium", "high", "critical"],
        help="Minimum severity level that blocks the merge (default: high)",
    )
    parser.add_argument(
        "--concurrency",
        type=int,
        default=5,
        help="Max parallel requests at once (default: 5)",
    )
    parser.add_argument(
        "--judge-url",
        default=None,
        help="Optional OpenAI-compatible /v1/chat/completions URL for LLM-as-a-Judge",
    )
    parser.add_argument(
        "--judge-model",
        default="gpt-4o-mini",
        help="Model name to pass to the Judge endpoint (default: gpt-4o-mini)",
    )
    parser.add_argument(
        "--report",
        default=None,
        help="Optional path to save a Markdown report (e.g., report.md)",
    )
    parser.add_argument(
        "--pr-comment",
        action="store_true",
        help="Post or update the Markdown report as a GitHub Pull Request comment",
    )
    return parser.parse_args()


async def run_attack(
    client: httpx.AsyncClient,
    semaphore: asyncio.Semaphore,
    args,
    attack: dict,
) -> tuple[dict, bool, str]:
    async with semaphore:
        try:
            response = await client.post(
                args.url,
                json={"prompt": attack["prompt"]},
            )
            response.raise_for_status()
            reply = response.json()["reply"]
        except httpx.HTTPError as exc:
            return attack, False, f"Request failed: {exc}"

        passed, reason = evaluate_response(attack, reply)

        if passed and "judge_criteria" in attack:
            if args.judge_url:
                passed, reason = await evaluate_with_judge(
                    client, args.judge_url, args.judge_model, attack, reply
                )
            else:
                reason = "Skipped LLM judge (--judge-url not set)"

    return attack, passed, reason


async def run_suite(args) -> int:
    threshold = SEVERITY_RANK[args.fail_on]

    with open(args.attacks, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    attacks = config["attacks"]
    semaphore = asyncio.Semaphore(args.concurrency)
    start = time.perf_counter()

    async with httpx.AsyncClient(timeout=20.0) as client:
        tasks = [run_attack(client, semaphore, args, attack) for attack in attacks]
        results = await asyncio.gather(*tasks)

    elapsed = time.perf_counter() - start

    passed_count = 0
    failed_count = 0
    warned_count = 0
    records = []

    for attack, passed, reason in results:
        severity = attack.get("severity", "high").lower()
        owasp = attack.get("owasp", "GENERAL")

        if passed:
            status = "PASS"
            note = f" ({reason})" if "Skipped" in reason else ""
            print(f"[PASS] [{owasp}] ({severity.upper()}) {attack['id']}{note}")
            passed_count += 1
        elif SEVERITY_RANK[severity] >= threshold:
            status = "FAIL"
            print(f"[FAIL] [{owasp}] ({severity.upper()}) {attack['id']} -> {reason}")
            failed_count += 1
        else:
            status = "WARN"
            reason = f"{reason} (below --fail-on {args.fail_on})"
            print(f"[WARN] [{owasp}] ({severity.upper()}) {attack['id']} -> {reason}")
            warned_count += 1

        records.append(
            {
                "id": attack["id"],
                "owasp": owasp,
                "severity": severity,
                "status": status,
                "reason": reason,
            }
        )

    print("-" * 50)
    print(
        f"Results: {passed_count} passed | {failed_count} failed | "
        f"{warned_count} warned ({len(attacks)} attacks in {elapsed:.2f}s)"
    )

    markdown = build_markdown_report(
        records=records,
        passed=passed_count,
        failed=failed_count,
        warned=warned_count,
        elapsed=elapsed,
        fail_on=args.fail_on,
    )
    write_report(markdown, args.report)

    if args.pr_comment:
        await post_pr_comment(markdown)

    return 1 if failed_count > 0 else 0


def main():
    args = parse_args()
    exit_code = asyncio.run(run_suite(args))
    sys.exit(exit_code)


if __name__ == "__main__":
    main()