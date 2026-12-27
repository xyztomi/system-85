"""Exercise Live LUT through the simulator's keys, touch targets and rendered frames."""
from hashlib import sha256
import struct
import unittest

from interaction_case import InteractionCase


class Favourites(InteractionCase):
    entry = "R S"
    title = (120, 8, 194, 52)
    rows = (12, 86, 468, 350)

    def list_area(self, name):
        return self.crop(name, *self.title) + self.crop(name, *self.rows)

    def test_touch_and_keys_share_the_filtered_list(self):
        self.play("D S Q !empty S R Q t448,395 M0 B S D S Q !one "
                  "t448,210 M0 Q !removed S R K100 B S D S Q !keys")
        self.assertTrue(self.list_area("one") != self.list_area("empty"))
        self.assertTrue(self.list_area("one") == self.list_area("keys"))
        self.assert_same_region("empty", "removed", self.rows)
        self.assert_same_region("empty", "removed", self.title)

    def test_full_library(self):
        names = [f"Look {i:03}" for i in range(338)]
        with (self.work / "out/NOVALUTS.BIN").open("wb") as f:
            f.write(struct.pack("<4sHH", b"NLUT", len(names), 2212))
            for i, name in enumerate(names):
                f.write(struct.pack("<20sB2191x", name.encode(), 1 + i % 10))
        order = ["V-Log L V-Gamut", "V-Log L lift"]
        for group in range(10):
            order.extend(names[group::10])
        self.play("R " + "K100 D " * 48 + "Q K100 !full " + "D K100 " * 11 + "H b30")
        # Reviewed crops of "Favourites full" and the "Favourites 48" title after restart.
        self.assertEqual(sha256(self.crop("full", 278, 395, 152, 34)).hexdigest(),
                         "e22463829c81b83268ef64a587a4290e8924c5e6fc9d082bedc0a024c99fd71b")
        self.assertEqual(self.play("D S Q !count " + "? D " * 49), order[:48] + ["All LUTs"])
        self.assertEqual(sha256(self.crop("count", *self.title)).hexdigest(),
                         "5be4dec21542fcca55602ae138c14dbd4f42fdd1c3785af7916a092aa27b7043")
        self.assertEqual(self.play("R " + "? D " * 341), order + ["Off"])

    def test_replacing_cube_does_not_transfer_star(self):
        folder = self.work / "out/LUTS"
        folder.mkdir()
        cube = folder / "WARM.CUB"
        original = b"LUT_3D_SIZE 2\n" + b"0 0 0\n" * 8
        cube.write_bytes(original)
        self.assertEqual(self.play("R ? K100 H b30"), ["WARM"])
        self.assertEqual(self.play("D S ?"), ["WARM"])
        cube.write_bytes(original.replace(b"0 0 0", b"1 1 1"))
        self.assertEqual(self.play("D S ?"), ["All LUTs"])
        cube.write_bytes(original)
        self.assertEqual(self.play("D S ?"), ["WARM"])

    def test_card_restart(self):
        card = self.work / "out"
        cfg = card / "NOVA.CFG"
        cfg.write_text("look_strength=70\nguides=3\n")
        a = card / "LUT01.GX3"
        b = card / "LUT02.GX3"
        a.write_bytes(b"GX3L00Amber".ljust(16, b"\0") + bytes(2187))
        b.write_bytes(b"GX3L00Blue".ljust(16, b"\0") + bytes([90]) * 2187)
        self.play("D S Q !empty S R K100 B S D S Q !chosen H b30")
        saved = cfg.read_text().splitlines()
        self.assertIn("end", saved)
        self.assertIn("look_strength=70", saved)
        self.assertIn("guides=3", saved)
        a.rename(card / "LUT03.GX3")
        self.play("D S Q !reordered")
        (card / "LUT03.GX3").rename(card / "absent")
        self.play("D S Q !missing S R K100 H b30")
        (card / "absent").rename(a)
        self.assertEqual(self.play("D S ? D ?"), ["Amber", "Blue"])

        self.assertTrue(self.list_area("chosen") != self.list_area("empty"))
        self.assertTrue(self.list_area("chosen") == self.list_area("reordered"))
        self.assertTrue(self.list_area("missing") == self.list_area("empty"))

    def test_peek_keeps_active_lut_at_filter_boundary(self):
        selected = self.play("R K100 B S D S S b45 P !active L ? !edge P K100 P !empty")
        self.assertEqual(selected, ["V-Log L V-Gamut"])
        for name in ("edge", "empty"):
            self.assert_same_region("active", name, (190, 420, 340, 40))

    def test_second_hint_tap_cannot_change_the_next_row(self):
        labels = self.play("R K100 D K100 B S D S Q t610,460 ? t610,460 ?")
        self.assertEqual(labels, ["V-Log L lift", "V-Log L lift"])
        self.assert_double_tap("R K100 B S D", (260, 460), "B S ?", ["Off"])

    def test_second_tap_cannot_fall_through_filter(self):
        for x in (448, 200):
            self.assert_double_tap("R K100 B S", (x, 210), "? B S ?", ["V-Log L V-Gamut", "Off"])

    def test_drag_between_star_and_name_does_not_activate_either(self):
        self.assert_drag_cancelled("R", (448, 395), (200, 395), "B S ? D S ?", ["Off", "All LUTs"])

    def test_play_hint_stars_and_unstars(self):
        self.assertEqual(self.play("R Q p570,460 u570,460 B S D S ?"), ["V-Log L V-Gamut"])
        self.assertEqual(self.play("R Q t570,460 Q t570,460 B S D S ?"), ["All LUTs"])

    def test_play_toggles_star(self):
        self.play("R Q !before K100 Q !star K100 Q !after")
        def icon(name):
            return self.crop(name, 420, 370, 48, 48)
        self.assertTrue(icon("before") != icon("star"))
        self.assertTrue(icon("before") == icon("after"))


if __name__ == "__main__":
    unittest.main()
