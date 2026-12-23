"""Write docs/zespol/animacje/RNN/karty.json from a short list of skills (films A, B and the current motion).

Usage: python tools/review/film_cards.py docs/zespol/animacje/RNN/lista.json
lista.json: { id, tytul, data, opis, filmy: folder, karty: [{ id, dzial, tytul, opis, zmiana, gdzie, dodatki?: [[suffix, label]] }] }
"""
import json
import sys
from pathlib import Path

src = Path(sys.argv[1])
spec = json.loads(src.read_text(encoding="utf-8"))
folder = Path(spec.pop("filmy"))
cards = []
for item in spec.pop("karty"):
    sid = item.pop("id")
    films = [("a", "Wersja A", f"{sid}@v1a.mp4", True), ("b", "Wersja B", f"{sid}@v1b.mp4", True)]
    films.append(("stara", "Obecna w grze", f"{sid}.mp4", False))
    for i, (suffix, label) in enumerate(item.pop("dodatki", [])):
        films.append((f"x{i + 1}", label, f"{sid}@{suffix}.mp4", False))
    out = []
    for fid, title, name, pick in films:
        path = folder / name
        if not path.exists():
            sys.exit(f"missing film {path}")
        film = {"id": fid, "tytul": title, "plik": str(path)}
        if pick:
            film["wybor"] = True
        out.append(film)
    cards.append({"id": f"animacje.{sid}", "autor": "Animator", "etap": "Animacja", "wersja": "v1", **item, "filmy": out})
spec["obszar"] = "animacje"
spec["karty"] = cards
(src.parent / "karty.json").write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(len(cards), "cards")
