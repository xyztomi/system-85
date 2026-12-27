# Languages

[Home](../README.md) · [First-time installation](installation-first-time.md) · [Using NOVA](using-nova.md) · [Features](features.md) · [Webcam](webcam.md) · **Languages** · [Troubleshooting](troubleshooting.md)

NOVA speaks English out of the box. Other languages come from the file **`NOVALANG.BIN`** on the card (it is part of
every release). Choose the language in **Interface > Language**; **Auto** follows the language set in the camera.

| Language | Status |
|---|---|
| English | built in |
| Italiano, Deutsch, Français, Español | drafts with untranslated strings in SYSTEM 85 |
| Suomi, Polski, Português, Nederlands | partly translated: labels and titles; help texts in English |
| Русский | partly translated; needs review |

SYSTEM 85 shows English for each missing translation, even when the rest of the menu uses your language.
For example, the four drafts above still show “Favourites full” and “No recent films” in English.

All translations are drafts that use the camera's own wording where possible. Corrections are very welcome – see
[Help translate](#help-translate).

When the camera is set to a language NOVA does not have (for example Japanese or Chinese), NOVA uses English.
Swedish, Danish, Norwegian, Czech, Hungarian, Romanian, Turkish, Ukrainian and Greek can be displayed but have not
been translated yet.

<p>
  <img src="images/screens/it-home.png" alt="NOVA home screen in Italian" width="49%">
  <img src="images/screens/it-s9-nova.png" alt="S9 menu NOVA tab in Italian" width="49%">
</p>
<p>
  <img src="images/screens/de-video.png" alt="Video page in German" width="49%">
  <img src="images/screens/de-shelf.png" alt="Film shelf in German" width="49%">
</p>

## Help translate

To see which lines still need translation, run `python3 developer/gen/mkstrings.py --check --details`
from the repository root. This reads the language files without building a pack.

Each language is one plain text file in [`developer/lang/`](../developer/lang/) – the English line, then the
translation:

```
@code it
@name Italiano
@status draft
Remove 29:59 limit
= Rimuovi limite 29:59
```

Keep texts short (rows have room for about 30 characters) and use the camera's own terms. The full rules and how to
build `NOVALANG.BIN` are in [`developer/lang/README.txt`](../developer/lang/README.txt) and
[DEVELOPERS.md](../developer/DEVELOPERS.md#8-adding-or-improving-a-language).
