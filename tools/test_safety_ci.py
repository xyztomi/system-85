"""Exercise the actual Actions gate locally with synthetic runner outcomes."""
from pathlib import Path
import subprocess
import sys
import textwrap
import unittest

ROOT = Path(__file__).resolve().parents[1]


class SafetyGate(unittest.TestCase):
    def test_only_complete_success_passes(self):
        workflow = (ROOT / ".github/workflows/host.yml").read_text()
        gate = workflow.split("\n  safety:\n")[1]
        decision = textwrap.dedent(gate.split("run: |\n")[1])
        good = dict(DESKTOP="success", MACOS="success", BUILD="success", VERIFY="success",
                    SUMMARY="success", ARTIFACT="success")

        def run(values):
            return subprocess.run(["bash", "-eu", "-c", decision], env=values, capture_output=True)

        for key in good:
            for outcome in ("failure", "skipped", "cancelled", ""):
                with self.subTest(key=key, outcome=outcome):
                    self.assertNotEqual(run({**good, key: outcome}).returncode, 0)
        self.assertEqual(run(good).returncode, 0)


class Rules(unittest.TestCase):
    def test_only_active_strict_actions_gate_without_bypass_passes(self):
        import json
        import tempfile

        with tempfile.TemporaryDirectory() as temp:
            gh = Path(temp) / "gh"
            gh.write_text("""#!/bin/sh
case "$2" in
    repos/xyztomi/system-85/rules/branches/main) echo "$EFFECTIVE" ;;
    repos/xyztomi/system-85/rulesets/43) echo "$DETAIL" ;;
    *) exit 1 ;;
esac
""")
            gh.chmod(0o700)
            policy = json.loads((ROOT / ".github/safety-ruleset.json").read_text())
            rule = dict(policy["rules"][0], ruleset_id=43)

            def audit(rules, detail):
                return subprocess.run([sys.executable, "tools/check_safety_rules.py"], cwd=ROOT, capture_output=True,
                                      env=dict(PATH=f"{temp}:/usr/bin:/bin", EFFECTIVE=json.dumps(rules),
                                               DETAIL=json.dumps(detail))).returncode

            self.assertNotEqual(audit([], policy), 0)
            self.assertNotEqual(audit([rule], dict(policy, bypass_actors=[{}])), 0)
            self.assertNotEqual(audit([rule], dict(policy, enforcement="evaluate")), 0)
            self.assertNotEqual(audit([dict(rule, parameters={})], policy), 0)
            self.assertEqual(audit([rule], policy), 0)
