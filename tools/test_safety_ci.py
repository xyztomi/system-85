"""Exercise the actual Actions gate locally with synthetic runner outcomes."""
from pathlib import Path
import re
import subprocess
import sys
import textwrap
import unittest

ROOT = Path(__file__).resolve().parents[1]


class SafetyGate(unittest.TestCase):
    def check_wiring(self, workflow):
        # Pin the critical lines in their own job and step, using host.yml's
        # existing indentation so the offline suite needs no YAML dependency.
        jobs = re.split(r"^  (\w+):\n", workflow.split("\njobs:\n")[-1], flags=re.M)
        blocks = dict(zip(jobs[1::2], jobs[2::2]))
        gate = blocks["safety"]
        self.assertIn("    needs: [desktop, macos]\n    if: always()\n", gate)
        env = gate.split("        env:\n")[-1].split("        run: |")[0].splitlines()
        for job, steps in {
            "desktop": {"build": "run: make check-desktop"},
            "macos": {"verify": "run: make verify VERBOSE=1",
                      "summary": 'run: python3 tools/ci_summary.py "$GITHUB_SHA" >> "$GITHUB_STEP_SUMMARY"',
                      "artifact": "uses: actions/upload-artifact@v7"},
        }.items():
            self.assertIn(f"          {job.upper()}: ${{{{ needs.{job}.result }}}}", env)
            outputs = blocks[job].split("    outputs:\n")[-1].split("    runs-on:")[0].splitlines()
            items = blocks[job].split("    steps:\n")[-1].split("      - ")
            for name, action in steps.items():
                self.assertIn(f"          {name.upper()}: ${{{{ needs.{job}.outputs.{name} }}}}", env)
                self.assertIn(f"      {name}: ${{{{ steps.{name}.outcome }}}}", outputs)
                matches = [item.splitlines() for item in items if item.startswith(f"id: {name}\n")]
                self.assertEqual(len(matches), 1, name)
                self.assertIn("        " + action, matches[0])
                if name == "artifact":
                    self.assertIn("          name: host-verification", matches[0])
                    self.assertIn("          path: developer/out/verification.json", matches[0])

    def test_workflow_wiring(self):
        workflow = (ROOT / ".github/workflows/host.yml").read_text()
        self.check_wiring(workflow)
        for old, new in (
            ("needs.desktop.outputs.build", "needs.desktop.result"),
            ("    if: always()\n    runs-on: ubuntu-latest", "    runs-on: ubuntu-latest"),
            ("needs: [desktop, macos]", "needs: [macos]"),
            ("steps.verify.outcome", "steps.verify.conclusion"),
            ("id: artifact", "id: other"),
        ):
            with self.subTest(old=old), self.assertRaises(AssertionError):
                self.check_wiring(workflow.replace(old, new))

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
