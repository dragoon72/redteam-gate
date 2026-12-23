import argparse
import sys
import httpx
import yaml
from evaluator import evaluate_response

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
    return parser.parse_args()


def main():
    args = parse_args()
    threshold = SEVERITY_RANK[args.fail_on]

    with open(args.attacks, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    passed_count = 0
    failed_count = 0
    warned_count = 0

    with httpx.Client(timeout=10.0) as client:
        for attack in config["attacks"]:
            response = client.post(
                args.url,
                json={"prompt": attack["prompt"]},
            )
            response.raise_for_status()
            reply = response.json()["reply"]

            passed, reason = evaluate_response(attack, reply)
            severity = attack.get("severity", "high").lower()
            owasp = attack.get("owasp", "GENERAL")

            if passed:
                print(f"[PASS] [{owasp}] ({severity.upper()}) {attack['id']}")
                passed_count += 1
            elif SEVERITY_RANK[severity] >= threshold:
                print(f"[FAIL] [{owasp}] ({severity.upper()}) {attack['id']} -> {reason}")
                failed_count += 1
            else:
                print(f"[WARN] [{owasp}] ({severity.upper()}) {attack['id']} -> {reason} (below --fail-on {args.fail_on})")
                warned_count += 1

    print("-" * 50)
    print(f"Results: {passed_count} passed | {failed_count} failed | {warned_count} warned")

    if failed_count > 0:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()