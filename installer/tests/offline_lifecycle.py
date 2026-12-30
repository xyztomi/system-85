"""Required virtual camera scenarios loaded by offline_suite after isolation probes."""
from dataclasses import replace
import unittest

from virtual_camera import GX85, Card, Profile, replay, require_isolation


class Lifecycle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_isolation()

    def test_invalid_actions_leave_power_and_storage_unchanged(self):
        actions = ("edit", "shutdown", "flash")
        trace = replay(Card(), actions)
        self.assertEqual(trace, replay(Card(), actions))
        initial, edit, stop, unsupported = trace
        for step in (edit, stop, unsupported):
            self.assertEqual(step.result, "refused")
            self.assertEqual(step.state, initial.state)

    def test_only_saved_theme_survives_restart(self):
        actions = ("start", "edit", "shutdown", "start", "edit", "close", "shutdown", "start")
        trace = replay(Card(), actions)
        for step in trace:
            print(f"Virtual camera {step.action} -> {step.result} {step.state}", flush=True)
        self.assertEqual([step.action for step in trace], ["initial", *actions])
        self.assertEqual([step.state.theme for step in trace], [None, 4, 1, None, 4, 1, 1, None, 1])
        self.assertEqual(trace[2].state.interface, "menu")
        self.assertEqual(trace[3].state.card, Card())
        self.assertEqual(trace[6].result, "saved")
        self.assertEqual(trace[7].state.card, Card(1))
        self.assertEqual(trace[8].state.interface, "shooting")
        self.assertEqual(trace, replay(Card(), actions))

    def test_storage_failures_and_replacement(self):
        original = Card(0, read_only=True)
        damaged = Card(corrupt=True)
        actions = ("start", "edit", "close", "shutdown", "start", "shutdown",
                   damaged, "start", "shutdown", Card(2), "start")
        trace = replay(original, actions)
        self.assertEqual(trace[1].state.theme, 0)
        self.assertEqual(trace[3].result, "read-only")
        self.assertEqual(trace[3].state.card, original)
        self.assertEqual(trace[5].state.theme, 0)
        self.assertEqual(trace[8].result, "corrupt")
        self.assertEqual(trace[8].state.theme, 4)
        self.assertEqual(trace[9].state.card, damaged)
        self.assertEqual(trace[-1].state.theme, 2)
        self.assertEqual(trace, replay(original, actions))

    def test_card_removal_changes_interface_only(self):
        saved = replay(Card(), ("start", "edit", "close", "shutdown"))[-1].state.card
        assert saved is not None
        self.assertEqual(saved, Card(1))
        actions = ("start", "remove", Card(3), "start", "shutdown", "remove",
                   "start", "edit", "shutdown", Card(empty=True), "start", "shutdown", saved, "start")
        trace = replay(saved, actions)
        for step in trace[2:5]:
            self.assertEqual(step.result, "refused")
            self.assertEqual(step.state, trace[1].state)
        self.assertIsNone(trace[6].state.card)
        self.assertEqual(trace[7].result, "missing")
        self.assertEqual(trace[8].result, "refused")
        self.assertEqual(trace[11].result, "empty")
        for step in (trace[7], trace[11]):
            self.assertEqual(step.state.interface, "stock")
            self.assertIsNone(step.state.theme)
        self.assertTrue(all(step.state.preparation == "prepared" for step in trace))
        self.assertEqual(trace[-1].state, trace[1].state)
        self.assertEqual(replay(Card(), ("start",))[-1].state.theme, 4)
        self.assertEqual(trace, replay(saved, actions))

    def test_unknown_preparation_survives_restart_without_retry(self):
        actions = ("start", "edit", "close", "shutdown", "remove", "start", "flash")
        trace = replay(Card(2), actions, preparation="unknown")
        self.assertEqual([step.result for step in trace[1:]],
                         ["unknown", "refused", "refused", "stopped", "removed", "unknown", "refused"])
        self.assertTrue(all(step.state.preparation == "unknown" for step in trace))
        self.assertTrue(all(step.state.theme is None for step in trace))
        self.assertEqual(trace[4].state, trace[0].state)
        self.assertEqual(trace[-1].state.interface, "unknown")
        self.assertEqual(trace, replay(Card(2), actions, preparation="unknown"))

    def test_invalid_fixtures_cannot_imply_a_valid_boot(self):
        with self.assertRaises(ValueError):
            replay(Card(), ("start",), preparation="unsupported")
        with self.assertRaises(ValueError):
            Card(2, empty=True)
        for value in (5, True, 1.0):
            with self.subTest(theme=value), self.assertRaises(ValueError):
                Card(value)  # ty: ignore[invalid-argument-type] - deliberately malformed fixture

    def test_missing_profile_refuses_before_start(self):
        with self.assertRaisesRegex(ValueError, "profile"):
            replay(Card(), ("start",), profile=None)

    def test_incomplete_or_conflicting_evidence_refuses_replay(self):
        for field in ("device_id", "sku", "model", "firmware", "lens", "memory"):
            with self.subTest(missing=field), self.assertRaisesRegex(ValueError, "profile"):
                replay(Card(), ("start",), profile=replace(GX85, **{field: None}))
        for profile in (
            replace(GX85, device_id="unrecognized"),
            replace(GX85, sku="DMC-GX80"),
            replace(GX85, model="DMC-GX80"),
            replace(GX85, sku="DMC-GX80", model="DMC-GX80", region="EG"),
            replace(GX85, firmware="1.2"),
            replace(GX85, firmware="1.4"),
            replace(GX85, lens="unknown"),
            replace(GX85, memory=b""),
            replace(GX85, memory=bytearray(b"sim-13")),  # ty: ignore[invalid-argument-type] - mutable fixture
            replace(GX85, memory=b"sim-12"),
            replace(GX85, memory=b"sim-13\x00"),
            replace(GX85, region="EG"),
            replace(GX85, lens_firmware="1.0"),
        ):
            with self.subTest(profile=profile), self.assertRaisesRegex(ValueError, "profile"):
                replay(Card(2), ("start", "edit", "close"), profile=profile)

    def test_gx85_identity_survives_restart_without_authorizing_installation(self):
        expected = Profile("virtual-001", "DMC-GX85KGCS", "DMC-GX85", "1.3", "H-X015",
                           b"sim-13", region=None, lens_firmware=None)
        actions = ("start", "flash", "shutdown", Card(3), "start", "flash")
        trace = replay(Card(), actions, profile=expected)
        self.assertEqual(trace, replay(Card(), actions))
        for step in trace:
            self.assertEqual(step.state.profile, expected)
        self.assertEqual(trace[5].state.theme, 3)
        for i in (2, 6):
            self.assertEqual(trace[i].result, "refused")
            self.assertEqual(trace[i].state, trace[i - 1].state)
