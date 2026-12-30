"""Restart the demo against the same disposable virtual camera."""
import json
import tempfile
import unittest
from pathlib import Path

import virtual_camera
from test_engine import run_engine, user


def prompt_keys(messages):
    keys = [m.get("key") for m in messages if m["t"] == "prompt"]
    return keys, [key for key in keys if key and key.startswith("update-")]


class Interruptions(unittest.TestCase):
    def setUp(self):
        virtual_camera.require_isolation()

    def exercise(self, fault, code, reason):
        for number in (1, 2):
            with self.subTest(update=number), tempfile.TemporaryDirectory() as tmp:
                self.restart(Path(tmp), number, fault, code, reason)

    def restart(self, root, number, fault, code, reason):
        journal = root / "camera"
        journal.write_text("stock\n")
        progress = root / "state/progress.json"
        blocked = progress.with_suffix(".tmp")
        update = f"update-{number}"
        checked = f"Update {number} checked: OK."
        previous = ["stock"] if number == 1 else ["stock", "keyed"]
        targets = ["keyed", "installed"]
        uncertain = fault in ("power", "disconnect", "verification")

        def answer(prompt):
            key = prompt.get("key")
            if key == update:
                if fault == "power":
                    with journal.open("a") as out:
                        out.write("unknown\n")
                    return "secondary"
                if fault == "storage":
                    blocked.mkdir()  # The real atomic progress write will fail.
                if fault in ("disconnect", "verification"):
                    (root / "fault").write_text(fault)
            if key == "notfound":
                return "secondary"
            if prompt["kind"] == "text":
                return "power loss"
            return user(prompt)

        cancel = None
        if fault == "cancel":
            cancel = f"confirm-{number}"
        if fault == "storage":
            cancel = "prepare-2" if number == 1 else "final"

        messages, bad, status, _ = run_engine(answer, workspace=root, cancel_key=cancel)
        self.assertEqual(bad, [])
        self.assertEqual(status, code, messages[-1])
        self.assertIn(reason, messages[-1]["result"])
        self.assertFalse(messages[-1]["next"])
        texts = [m["text"] for m in messages if m["t"] == "say"]
        self.assertEqual(checked in texts, fault == "storage")
        prompts, updates = prompt_keys(messages)
        count = number - 1 if fault == "cancel" else number
        self.assertEqual(updates, ["update-1", "update-2"][:count])
        if number == 2:
            self.assertIn("Update 1 checked: OK.", texts)
        if cancel:
            self.assertEqual(prompts[-1], cancel)
        record = json.loads(progress.read_text())["_last"]
        self.assertFalse(record["done"])
        self.assertEqual(record["serial"], "virtual001")
        if fault == "storage":
            blocked.rmdir()
            self.assertEqual(record["step"], f"firmware update {number} of 2")
        if fault == "disconnect":
            self.assertIn("camera reported by user", record["step"])
            self.assertEqual(prompts[-1], "notfound")
            # Report the frozen help defect separately from the state checks.
            help_text = " ".join(messages[-1]["help"])
            self.assertTrue(help_text)
            if "Nothing irreversible was done" in help_text:
                print(f"Finding #40, disconnect after update {number}: "
                      "unknown outcome conflicts with 'Nothing irreversible was done'.", flush=True)
            if "start the installer again" in help_text:
                print(f"Finding #40, disconnect after update {number}: "
                      "help recommends restarting before verification.", flush=True)
        expected = previous + ["unknown"] if uncertain else ["stock", *targets[:count]]
        self.assertEqual(journal.read_text().splitlines(), expected)

        messages, bad, status, _ = run_engine(user, workspace=root)
        self.assertEqual(bad, [])
        self.assertTrue(any("Last time the installer stopped" in m.get("text", "") for m in messages))
        prompts, updates = prompt_keys(messages)
        if uncertain:
            self.assertEqual(updates, [], "Blind retry after an uncertain rewrite")
            self.assertEqual(prompts[-1], "connect")
            self.assertIn("will not touch", messages[-1]["result"])
            self.assertFalse(messages[-1]["next"])
        else:
            self.assertIn("DONE: the firmware for 1.3 is installed", messages[-1]["result"])
            self.assertEqual(updates, ["update-1", "update-2"][:2 - count])
        self.assertEqual(status, 1 if uncertain else 0, messages[-1])
        self.assertEqual(journal.read_text().splitlines(), expected if uncertain else ["stock", *targets])
        self.assertEqual(json.loads(progress.read_text())["_last"]["done"], not uncertain)

    def test_power_loss(self):
        self.exercise("power", 1, "did not finish normally")

    def test_cancel_before_update(self):
        self.exercise("cancel", 5, "Stopped at your request")

    def test_progress_storage_failure_after_verified_update(self):
        self.exercise("storage", 5, "Stopped at your request")

    def test_disconnect_after_user_report(self):
        self.exercise("disconnect", 2, "camera was not found")

    def test_failed_verification(self):
        self.exercise("verification", 1, "not as expected after the update")
