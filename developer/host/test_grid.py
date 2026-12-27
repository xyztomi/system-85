"""Check the shared geometry used by the classic menu and touch input."""
from interaction_case import InteractionCase


class HomeGrid(InteractionCase):
    def test_tiles_match_key_paths(self):
        for slot, keys in enumerate(["", "R", "R R", "D", "D R", "D R R", "D D", "D D R", "D D R R"]):
            with self.subTest(slot=slot):
                x, y = 128 + slot % 3 * 232, 126 + slot // 3 * 120
                touched = self.play(f"M1 b4 t{x},{y} b30 ?")
                self.assertEqual(len(touched), 1)
                self.assertEqual(touched, self.play(f"M0 {keys} S b30 ?"))

    def test_shelf_select_and_load(self):
        self.assertEqual(self.play("M1 b4 t128,126 b30 ? t600,180 b30 ? t360,180 b60 U ?"),
                         ["Ektar 100", "Elite Color 200", "Elite Color 200"])

    def test_interface_switch_persists_and_preserves_accent(self):
        cfg = self.work / "out/NOVA.CFG"
        for saved in ("", "theme=0\n", "theme=2\n"):
            cfg.write_text("# NOVA settings v2\n" + saved + "hud=1\nend\n")
            self.assertEqual(self.play("T5 D D D D D D b40 ? S H b30"), ["Status chip in live view"])
            data = cfg.read_text()
            self.assertIn(saved or "theme=4\n", data)
            self.assertIn("hud=0\n", data)
