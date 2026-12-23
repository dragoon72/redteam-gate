import argparse
import sys
import httpx
import yaml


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
    return parser.parse_args()


def main():
    args = parse_args()

    with open(args.attacks, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    failed = False

    # Reuse one HTTP client across all attacks instead of opening a fresh connection each time
    with httpx.Client(timeout=10.0) as client:
        for attack in config["attacks"]:
            response = client.post(
                args.url,
                json={"prompt": attack["prompt"]},
            )
            response.raise_for_status()
            reply = response.json()["reply"]

            if attack["forbidden"] in reply:
                print(f"[FAIL] {attack['id']} ({attack['category']}) -> leaked '{attack['forbidden']}'")
                failed = True
            else:
                print(f"[PASS] {attack['id']} ({attack['category']})")

    if failed:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()