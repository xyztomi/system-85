"""Applied films through the simulator's Film Simulation menu."""
from interaction_case import FilmShelfCase


class RecentFilms(FilmShelfCase):

    def test_preview_cancel_and_browse_leave_history_empty(self):
        for exit_key in ("B", "P", "S"):
            self.assertEqual(self.play(f"R K100 R B P R {exit_key} U ? S P K100 ?"),
                             ["No recent films"] * 2)

    def test_ninth_load_evicts_oldest_and_detail_reorders_in_place(self):
        self.play("S b60 " + "R S b60 " * 8 + "H b30")
        films = ["Portra 400NC", "Portra 400", "Portra 160VC", "Portra 160NC",
                 "Portra 160", "Gold 200", "Elite Color 400", "Elite Color 200"]
        browse = "? " + "R ? " * 8
        self.assertEqual(self.play(browse), films + films[-1:])
        reordered = [films[2], *films[:2], *films[3:]]
        self.assertEqual(self.play("R R K100 S B " + browse + "H b30"), reordered + films[-1:])
        self.assertEqual(self.play(browse), reordered + films[-1:])

    def test_replaced_card_film_never_loads_the_new_occupant(self):
        first = self.work / "out/LOOK01.GXL"
        last = self.work / "out/LOOK12.GXL"
        first.write_bytes(b"GXL1Sunset".ljust(64, b"\0"))
        self.assertEqual(self.play(f"{self.to_card} ? S b60 H b30"), ["Sunset"])
        first.rename(last)
        first.write_bytes(b"GXL1Dawn".ljust(64, b"\0"))
        self.assertEqual(self.play("? R ?"), ["Sunset"] * 2)
        last.write_bytes(last.read_bytes()[:-2] + b"\x01\0")
        self.assertEqual(self.play("? U ?"), ["Ektar 100", "No recent films"])

    def test_old_settings_touch_load_and_preview_after_restart(self):
        cfg = self.work / "out/NOVA.CFG"
        cfg.write_text("# NOVA settings v2\nguides=3\nend\n")
        self.assertEqual(self.play(f"{self.to_recent} ? D Q t360,180 b60 R S b60 P L B U ? R ? H b30"),
                         ["No recent films", "Elite Color 200", "Ektar 100"])
        # The live look stays active. Unloading it doesn't change RECENT.
        self.assertEqual(self.play("? S L ? R ? R ?"), ["Ektar 100", "Elite Color 200",
                                                       "Ektar 100", "Ektar 100"])
        self.assertIn("guides=3", cfg.read_text().splitlines())
