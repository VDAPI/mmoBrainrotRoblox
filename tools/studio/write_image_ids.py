"""Writes the ids of uploaded pictures into the repo: src/shared/Data/VfxTextures.luau (effect textures, by `file`),
src/shared/Data/UiArtSheets.luau (atlases ui_*.png) and the pins of the atlases in tests/uiart.spec.luau.

    python tools/studio/write_image_ids.py ids.txt [--dry-run]

ids.txt: one picture a line, its file name in the repo and the number: `paw.png 123456789` (`=`, `:` and a leading
`rbxassetid://` are fine; empty lines and # are skipped). A file nobody knows, one that must not be uploaded or a number
given twice stops the script before it writes anything."""
import hashlib
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEXTURES = "src/shared/Data/VfxTextures.luau"
SHEETS = "src/shared/Data/UiArtSheets.luau"
PINS = "tests/uiart.spec.luau"
# trail_s1_snowdrift is being redone (docs/DECYZJE.md, 2026-12-24): with these ids the game would switch to the old draft
HELD = {"snow_track.png", "snow_band.png", "snow_hook.png", "snow_gust.png"}


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8", newline="") as f:
        return f.read()


def main():
    args = [a for a in sys.argv[1:] if a != "--dry-run"]
    if len(args) != 1:
        sys.exit(__doc__)
    ids, errors = {}, []
    with open(args[0], encoding="utf-8-sig") as f:
        for line in f:
            line = line.split("#")[0].strip()
            if not line:
                continue
            m = re.fullmatch(r"(\S+?\.(?:png|jpg))\s*[=:]?\s*(?:rbxassetid://)?(\d{6,})", line)
            if not m:
                errors.append(f"nie rozumiem linii: {line}")
            elif m[1] in ids or m[2] in ids.values():
                errors.append(f"powtórzona nazwa albo numer: {line}")
            else:
                ids[m[1]] = m[2]
    text = {p: read(p) for p in (TEXTURES, SHEETS, PINS)}
    for name, number in ids.items():
        new = f'"rbxassetid://{number}"'
        if name in HELD:
            errors.append(f"{name}: Ślad Zawiei jest w przeróbce, tego obrazu nie wpisujemy")
        elif name.startswith("ui_"):
            row = re.compile(r'(\["' + re.escape(name) + r'"\] = )"[^"]*"')
            path = os.path.join(ROOT, "art", "ui", name)
            if not row.search(text[SHEETS]) or not os.path.exists(path):
                errors.append(f"{name}: nie ma takiego arkusza w {SHEETS}")
                continue
            text[SHEETS] = row.sub(lambda m: m[1] + new, text[SHEETS])
            with open(path, "rb") as f:
                sha = hashlib.sha256(f.read()).hexdigest()[:16]
            pin = f'\t["{name}"] = {{ id = {new}, sha = "{sha}" }},\n'
            old = re.compile(r'\t\["' + re.escape(name) + r'"\] = \{ id = [^\n]*\n')
            if old.search(text[PINS]):
                text[PINS] = old.sub(lambda _: pin, text[PINS], count=1)
            else:
                head = re.search(r"local UPLOADED[^\n]*\n", text[PINS])
                text[PINS] = text[PINS][: head.end()] + pin + text[PINS][head.end():]
        else:
            row = re.compile(r'(id = )"[^"]*"(,\s*file = "' + re.escape(name) + '")')
            text[TEXTURES], n = row.subn(lambda m: m[1] + new + m[2], text[TEXTURES])
            if n != 1:
                errors.append(f"{name}: nie ma takiej tekstury w {TEXTURES}")
    if errors:
        sys.exit("Nic nie zapisano:\n  " + "\n  ".join(errors))
    if "--dry-run" not in sys.argv:
        for path, body in text.items():
            with open(os.path.join(ROOT, path), "w", encoding="utf-8", newline="") as f:
                f.write(body)
    print(f"Wpisano {len(ids)} numerów. Dalej: scripts/check (testy uiart i vfxtextures), commit, push, Rojo.")


if __name__ == "__main__":
    main()
