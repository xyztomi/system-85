"""Film shelf journeys with a temporary card."""
from hashlib import sha256
import struct

from interaction_case import FilmShelfCase


class FilmFavourites(FilmShelfCase):

    def test_fn1_survives_restart(self):
        film = self.play("R ? K80000 H b30")
        self.assertNotEqual(film, ["-"])
        self.assertEqual(self.play(f"{self.to_fav} ? R ?"), film * 2)

    def test_touch_removes_first_and_fn1_removes_last(self):
        self.assertEqual(self.play(f"K80000 R K80000 {self.to_fav} ? Q t654,336 ? K80000 ? H b30"),
                         ["Ektar 100", "Elite Color 200", "No favourites yet"])
        self.assertEqual(self.play(f"{self.to_fav} ?"), ["No favourites yet"])

    def test_card_star_follows_record_across_slots(self):
        first = self.work / "out/LOOK01.GXL"
        last = self.work / "out/LOOK12.GXL"
        first.write_bytes(b"GXL1Sunset".ljust(64, b"\0"))
        self.assertEqual(self.play(f"{self.to_card} ? Q t654,336 H b30"), ["Sunset"])
        first.rename(last)
        first.write_bytes(b"GXL1Dawn".ljust(64, b"\0"))
        self.assertEqual(self.play(f"{self.to_fav} ? U ? R ?"), ["Sunset", "Dawn", "Sunset"])
        last.write_bytes(last.read_bytes()[:-2] + b"\x01\0")
        self.assertEqual(self.play(f"{self.to_fav} ?"), ["No favourites yet"])

    def test_camera_style_restores_off_without_a_star(self):
        cfg = self.work / "out/NOVA.CFG"
        for restore in ("S", "K100 S B"):
            cfg.write_text("look=1\n")
            self.assertEqual(self.play(f"{self.to_lumix} ? K80000 Q !off {restore} D D ? H b30"),
                             ["Camera style", "No favourites yet"])
            self.assertIn("look=0", cfg.read_text().splitlines())

    def test_older_preferences_and_empty_shelf(self):
        cfg = self.work / "out/NOVA.CFG"
        for header, end in (("", ""), ("# NOVA settings v2\n", "end\n")):
            cfg.write_text(header + "look_strength=70\nguides=3\n" + end)
            self.assertEqual(self.play(f"{self.to_fav} Q ? S P K100 K80000 d400,200,200,200 ? D D K80000 H b30"),
                             ["No favourites yet"] * 2)
            self.assertEqual(self.play(f"{self.to_fav} ?"), ["Ektar 100"])
            self.assertIn("look_strength=70", cfg.read_text().splitlines())
            self.assertIn("guides=3", cfg.read_text().splitlines())

    def test_hint_and_double_tap(self):
        self.assertEqual(self.play(f"Q t626,460 {self.to_fav} ?"), ["Ektar 100"])
        self.assert_double_tap(f"K80000 R K80000 {self.to_fav}", (654, 336), "?", ["Elite Color 200"])

    def test_capacity_preserves_luts_and_existing_shelves(self):
        # 26 colour, 17 slide and five monochrome films. The sixth must stay off.
        self.play("B R S R K100 B L S " + "K80000 R " * 26 + "D " +
                  "K80000 R " * 17 + "D " + "K80000 R " * 5 + "Q K80000 !full H b30")
        # Same "Favourites full" toast as the Live LUT list.
        self.assertEqual(sha256(self.crop("full", 278, 395, 152, 34)).hexdigest(),
                         "a5f4a0b679280dbd50d2b9d6faad340d887e7b659820bd7b480283b00d3d6aeb")
        saved = (self.work / "out/NOVA.CFG").read_text().splitlines()
        self.assertEqual(sum(line.startswith("filmstar=") for line in saved), 48)
        self.assertEqual(sum(line.startswith("lutstar=") for line in saved), 1)
        self.assertEqual(saved[-1], "end")
        self.assertEqual(self.play(f"{self.to_fav} " + "K80000 " * 48 + "? D D ? U U U ?"),
                         ["No favourites yet", "Ektar 100", "Aerochrome"])

    def test_all_tabs_by_touch_with_card_and_recent(self):
        (self.work / "out/LOOK01.GXL").write_bytes(b"GXL1Sunset".ljust(64, b"\0"))
        taps = " ".join(f"t{x},52 ?" for x in (272, 320, 364, 414, 479, 545, 588, 146, 211))
        self.assertEqual(self.play("S b60 " + taps),
                         ["Ektachrome E100GX", "BW400CN", "Vision 2383", "Camera style",
                          "Aerochrome", "Sunset", "No favourites yet", "Ektar 100", "Ektar 100"])

    def test_drag_inside_star_cancels(self):
        self.assert_drag_cancelled("", (630, 336), (680, 336), f"{self.to_fav} ?", ["No favourites yet"])

    def test_visible_film_and_destination_during_swipe(self):
        self.assertEqual(self.play("Q d650,180,60,180,100 @moving ?visible ? Q ?visible ?"),
                         ["Portra 400", "Portra 400VC", "Portra 400VC", "Portra 400VC"])
        self.assertEqual(self.play(f"{self.to_fav} Q ?visible ?"), ["No favourites yet"] * 2)

    def test_star_during_swipe_uses_visible_film(self):
        # The reviewed mid-swipe frame shows Portra 400 en route to Portra 400VC.
        for action in ("t654,336", "K80000", self.held_touch((654, 336), "b6")):
            self.assertEqual(self.play(f"Q d650,180,60,180,100 @moving {action} Q ? {self.to_fav} ?"),
                             ["Portra 400", "Portra 400"])

    def test_physical_key_cancels_pending_shelf_touch(self):
        self.assert_interrupted_touch(f"K80000 R K80000 {self.to_fav}", (626, 460), "K80000",
                                      "?", ["Elite Color 200"])
        self.assert_interrupted_touch(f"K80000 {self.to_fav}", (400, 180), "K80000",
                                      "?", ["No favourites yet"], move_to=(300, 180))

    def test_full_settings_round_trip(self):
        card = self.work / "out"
        cfg = card / "NOVA.CFG"
        bases = [f"lutbase.LOOK{i:04d}.CUB={i % 2}" for i in range(32)]
        cfg.write_text("\n".join(bases) + "\n")
        with (card / "NOVALUTS.BIN").open("wb") as pack:
            pack.write(struct.pack("<4sHH", b"NLUT", 55, 2212))
            for i in range(55):
                pack.write(struct.pack("<20sB2191x", f"Look {i:03}".encode(), 1))

        # Fill both lists through real menu actions before the first automatic save.
        browse = "U " + "L " * 48 + "? R " * 48 + "B R S D S " + "? D " * 49
        before = self.play("B R S R " + "K100 D " * 48 + "B L S " +
                           "K80000 R " * 26 + "D " + "K80000 R " * 17 +
                           "D " + "K80000 R " * 5 + "U U " +
                           "S b60 L " * 8 + "U " + browse + "H b30")
        self.assertEqual(len(set(before[:48])), 48)
        self.assertEqual(len(set(before[48:-1])), 48)
        self.assertEqual(before[-1], "All LUTs")
        self.assertLess(cfg.stat().st_size, 6144 - 1)
        self.assertEqual(cfg.read_text().splitlines()[-1], "end")
        self.assertEqual(self.play(browse + "D K100 H b30"), before)
        # Removing one LUT forces a second save after reading the full file.
        saved = cfg.read_text().splitlines()
        self.assertEqual(sum(line.startswith("recent=") for line in saved), 8)
        self.assertCountEqual([line for line in saved if line.startswith("lutbase.")], bases)
        self.assertEqual(sum(line.startswith("lutstar=") for line in saved), 47)
        self.assertEqual(sum(line.startswith("filmstar=") for line in saved), 48)
