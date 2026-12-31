"""Read effective main rules and require an active Actions gate with no bypass."""
import json
import subprocess
import sys


def api(endpoint):
    return json.loads(subprocess.check_output(["gh", "api", "repos/xyztomi/system-85/" + endpoint], timeout=30))


def enforced():
    for rule in api("rules/branches/main"):
        if rule["type"] != "required_status_checks":
            continue
        params = rule["parameters"]
        if params.get("strict_required_status_checks_policy") is not True:
            continue
        if not any(check["context"] == "safety" and check.get("integration_id") == 15368
                   for check in params["required_status_checks"]):
            continue
        detail = api(f"rulesets/{int(rule['ruleset_id'])}")
        if detail["enforcement"] == "active" and detail.get("bypass_actors") == []:
            return True
    return False


def require_enforced():
    try:
        if enforced():
            print("main requires GitHub Actions safety with strict updates and no listed bypass.")
            return
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
        sys.exit("Could not verify main safety rules. Check GitHub access and rule details.")
    sys.exit("No verified strict Actions safety ruleset without bypass on main.")


if __name__ == "__main__":
    require_enforced()
