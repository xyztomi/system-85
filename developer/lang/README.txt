SYSTEM 85 translations
================

One UTF-8 text file per language: lang/<code>.txt. lang/en.txt is the English source (generated from the C sources by
gen/mkstrings.py; do not edit it). SYSTEM 85 keeps English built in: without a:\NOVALANG.BIN, or for any line that is not
translated, it shows English.

Format of lang/<code>.txt
    @code de                  one of: it de fr es pt nl sv da nb fi pl cs hu ro tr ru uk el (src/i18n.c LANGS[])
    @name Deutsch             the language's own name
    @status draft             draft = provisional wording, may lack newer strings;
                              partial = labels / choices / titles only, help lines stay English;
                              needs-review = unsure wording (please review before release)
    # comment
    <English line exactly as in lang/en.txt>      ("\n" = new line)
    = <translation>                                ("=? <translation>" = shipped, but marked as uncertain)

Rules
  - Keep the camera's own wording: where the GX80 has the same concept in its menu, use the term it shows in that language
    (Photo Style = Stile foto / Bildstil / Style photo / Fotoestilo ...). The firmware's strings can be listed per language
    with the tool described in map/native-menu-model.md (osdover string table, 28 languages).
  - Keep it short: rows have about 330 px for the label in the classic menu (24 px font) and ~360 px in the S9 menu; longer texts
    are cut with "…". Check with host/langshots.py <code> (writes contact sheets to out/s4/shots/).
  - Keep numbers, units, key names (MENU, DISP., Fn1, SET), "SYSTEM 85", original NOVA credits, filenames, film and brand names as they are.
  - A line whose English text changes in the sources is dropped from the build (mklang.py reports it as STALE) until it
    is translated again: an old translation is never shown for a new text.

Build
    For coverage without fonts, run make check-strings from the Git root. For the full pack, set
    SYSTEM85_NOTO_DIR as described in DEVELOPERS.md under Language pack fonts. From developer/ run
    python3 gen/mkstrings.py        refresh lang/en.txt after changing UI strings in src/
    python3 gen/mkassets.py         re-run when a translation uses a Latin letter the fonts do not have yet
    python3 gen/mklang.py           writes out/NOVALANG.BIN (copy it to the card root)

Scripts: Latin-1, Latin Extended-A and Romanian are drawn by the built-in fonts (accented letters are composed from a base
letter and a mark). Cyrillic and Greek letters come with the language from NOVALANG.BIN (only the letters that language
uses, for each menu font) and need free RAM: they fit in the SD-boot build (GX80LDR.BIN), not always in the PC-loaded
development build (NOVA.BIN), which then stays in English for that language. Chinese, Japanese, Korean, Thai, Arabic,
Persian, Hindi and Vietnamese are out of scope (no glyphs; Arabic would need shaping and right-to-left layout).
