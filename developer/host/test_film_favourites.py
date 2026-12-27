"""Film shelf journeys with a temporary card."""
from hashlib import sha256

from interaction_case import InteractionCase


class FilmFavourites(InteractionCase):
    entry = "S"

    def test_fn1_survives_restart(self):
        film = self.play("R ? K80000 H b30")
        self.assertNotEqual(film, ["-"])
        self.assertEqual(self.play("U ? R ?"), film * 2)

    def test_touch_removes_first_and_fn1_removes_last(self):
        self.assertEqual(self.play("K80000 R K80000 U ? Q t654,336 ? K80000 ? H b30"),
                         ["Ektar 100", "Elite Color 200", "No favourites yet"])
        self.assertEqual(self.play("U ?"), ["No favourites yet"])

    def test_card_star_follows_record_across_slots(self):
        first = self.work / "out/LOOK01.GXL"
        last = self.work / "out/LOOK12.GXL"
        first.write_bytes(b"GXL1Sunset".ljust(64, b"\0"))
        self.assertEqual(self.play("U U ? Q t654,336 H b30"), ["Sunset"])
        first.rename(last)
        first.write_bytes(b"GXL1Dawn".ljust(64, b"\0"))
        self.assertEqual(self.play("U ? U ? R ?"), ["Sunset", "Dawn", "Sunset"])
        last.write_bytes(last.read_bytes()[:-2] + b"\x01\0")
        self.assertEqual(self.play("U ?"), ["No favourites yet"])

    def test_camera_style_restores_off_without_a_star(self):
        cfg = self.work / "out/NOVA.CFG"
        for restore in ("S", "K100 S B"):
            cfg.write_text("look=1\n")
            self.assertEqual(self.play(f"D D D D ? K80000 Q !off {restore} D D ? H b30"),
                             ["Camera style", "No favourites yet"])
            self.assertIn("look=0", cfg.read_text().splitlines())

    def test_older_preferences_and_empty_shelf(self):
        cfg = self.work / "out/NOVA.CFG"
        for header, end in (("", ""), ("# NOVA settings v2\n", "end\n")):
            cfg.write_text(header + "look_strength=70\nguides=3\n" + end)
            self.assertEqual(self.play("U Q ? S P K100 K80000 d400,200,200,200 ? D K80000 H b30"),
                             ["No favourites yet"] * 2)
            self.assertEqual(self.play("U ?"), ["Ektar 100"])
            self.assertIn("look_strength=70", cfg.read_text().splitlines())
            self.assertIn("guides=3", cfg.read_text().splitlines())

    def test_hint_and_double_tap(self):
        self.assertEqual(self.play("Q t626,460 U ?"), ["Ektar 100"])
        self.assert_double_tap("K80000 R K80000 U", (654, 336), "?", ["Elite Color 200"])

    def test_capacity_preserves_luts_and_existing_shelves(self):
        # 26 colour, 17 slide and five monochrome films. The sixth must stay off.
        self.play("B R S R K100 B L S " + "K80000 R " * 26 + "D " +
                  "K80000 R " * 17 + "D " + "K80000 R " * 5 + "Q K80000 !full H b30")
        # Same "Favourites full" toast as the Live LUT list.
        self.assertEqual(sha256(self.crop("full", 278, 395, 152, 34)).hexdigest(),
                         "ed0c2fea08d0d3f3242102d4326cae89575ae592764a741395636d168db2fd0f")
        saved = (self.work / "out/NOVA.CFG").read_text().splitlines()
        self.assertEqual(sum(line.startswith("filmstar=") for line in saved), 48)
        self.assertEqual(sum(line.startswith("lutstar=") for line in saved), 1)
        self.assertEqual(saved[-1], "end")
        self.assertEqual(self.play("U " + "K80000 " * 48 + "? D ? U U ?"),
                         ["No favourites yet", "Ektar 100", "Aerochrome"])

    def test_all_tabs_by_touch_with_card_and_recent(self):
        (self.work / "out/LOOK01.GXL").write_bytes(b"GXL1Sunset".ljust(64, b"\0"))
        taps = " ".join(f"t{x},52 ?" for x in (272, 320, 364, 414, 479, 545, 588, 146, 211))
        self.assertEqual(self.play("S b60 " + taps),
                         ["Ektachrome E100GX", "BW400CN", "Vision 2383", "Camera style",
                          "Aerochrome", "Sunset", "No favourites yet", "Ektar 100", "Ektar 100"])

    def test_drag_inside_star_cancels(self):
        self.assert_drag_cancelled("", (630, 336), (680, 336), "U ?", ["No favourites yet"])

    def test_star_during_swipe_uses_visible_film(self):
        # The reviewed mid-swipe frame shows Portra 400 en route to Portra 400VC.
        for action in ("t654,336", "K80000", "p654,336 b6 u654,336"):
            self.assertEqual(self.play(f"Q d650,180,60,180,100 @moving {action} Q ? U ?"),
                             ["Portra 400", "Portra 400"])

    def test_physical_key_cancels_pending_shelf_touch(self):
        self.assertEqual(self.play("K80000 R K80000 U Q p626,460 K80000 u626,460 ?"),
                         ["Elite Color 200"])
        self.assertEqual(self.play("K80000 U Q p400,180 v300,180 K80000 u300,180 ?"),
                         ["No favourites yet"])
