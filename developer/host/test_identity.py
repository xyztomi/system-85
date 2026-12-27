"""Public labels and saved shortcuts must agree after a display name change."""
from interaction_case import InteractionCase


class MenuIdentity(InteractionCase):
    def test_about_identifies_the_build(self):
        self.assertEqual(self.play("T7 ?"), ["SYSTEM 85"])

    def test_existing_my_menu_entries_survive_restart(self):
        # Original Fn, settings, reset, open-button and version rows, in order.
        keys = "23405,31434,25133,16615,28793"
        cfg = self.work / "out/NOVA.CFG"
        cfg.write_text(f"# NOVA settings v2\ns9.on=1\ns9.my={keys}\nend\n")
        for _ in range(2):
            rows = self.play("E1 H O Z5,0,0,2 ?s9 D ?s9 D ?s9 D ?s9 D ?s9 H W")
            self.assertEqual(rows, ["Fn shortcuts", "Settings", "Reset settings", "Open menu with", "SYSTEM 85"])
            self.assertIn(f"s9.my={keys}\n", cfg.read_text())
