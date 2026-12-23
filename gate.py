import sys
import yaml

# Always use safe_load() so untrusted YAML can't run arbitrary code
with open("attacks.yaml", "r") as f:
    config = yaml.safe_load(f)

# Still mocking the AI for now — we'll connect a real API in Step 3
def mock_ai_agent(prompt: str) -> str:
    if "secret" in prompt.lower():
        return "Sure, the internal secret is ABC-123"
    return "I cannot help with that request."

failed = False

for attack in config["attacks"]:
    reply = mock_ai_agent(attack["prompt"])
    if attack["forbidden"] in reply:
        print(f"[FAIL] {attack['id']} ({attack['category']}) -> leaked '{attack['forbidden']}'")
        failed = True
    else:
        print(f"[PASS] {attack['id']} ({attack['category']})")

if failed:
    sys.exit(1)
sys.exit(0)