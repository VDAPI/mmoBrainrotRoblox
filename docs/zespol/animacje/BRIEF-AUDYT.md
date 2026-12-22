# Brief audytu ruchów klasy (krytyk + reżyser ruchu)

Przeczytaj `docs/zespol/animacje/KARTA.md` (biblia ruchu, rubryka), `docs/zespol/GUST.md`, `.claude/agents/krytyk.md`.
Oceń KAŻDĄ aktywną umiejętność swojej klasy z filmu obecnego ruchu: obejrzyj narzędziem Read
`/mnt/project-files/zespol/animacje/R00/<id>_klatki.png` (górny rząd przód 3/4, dolny bok, złota ramka = zdarzenie).
Co umiejętność robi: `src/shared/Data/Skills/<Klasa>.luau`, efekt: `src/shared/Data/SkillVfx.luau`, czasy i klucze:
`src/shared/Data/SkillMotions.luau` (grep po `motions.<id>`). Broń puli jest na filmie. Nie renderuj, nie zmieniaj `src/`.

Zapisz `docs/zespol/animacje/R00/audyt-<Klasa>.md`:
1. Tabela wszystkich umiejętności: id | nazwa pl | poziom | pula | oceny 1–5 (czytelność, charakter, wykonanie, funkcja)
   | średnia | najgorsza wada w jednym zdaniu (z czasem klatki).
2. Które są do siebie podobne sylwetką (pary i grupy).
3. Kolejność pracy: od najważniejszych (niski poziom / często używane / najsłabsze). Zdrowe (średnia ≥ 4,3) oznacz „zostaje”.
4. Dla każdej do przerobienia mini-brief dla animatora (4–6 linii): pomysł a, pomysł b (wyraźnie różne, bogate, w
   charakterze klasy), poza zdarzenia (gdzie dłonie, dokąd celuje broń, która noga), pułapki. Zaplanuj całą klasę
   naraz tak, żeby żadne dwie umiejętności nie miały tej samej sylwetki zdarzenia. Bądź kreatywny i konkretny.

Ostatnia wiadomość: maks. 12 linii: średnia klasy, 8 najsłabszych z ocenami, ile „zostaje”, ścieżka pliku.
