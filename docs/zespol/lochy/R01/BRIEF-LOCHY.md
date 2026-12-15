# Dodatek do briefu: obszar „Lochy i bossy” (runda lochy-R01)

Najpierw przeczytaj `/tmp/audyt/_kit/BRIEF.md` (ogólne zasady audytu). Ten plik go uzupełnia i w sprzecznościach WYGRYWA.

- Obszar: lochy (dungeony bossów), jaskinie, bossy lochów, boss świata Hrimvald, potwory Elite, mechaniki i
  telegrafy bossów, łup z bossów, bramy bossów. Twój system jest podany w zadaniu; inne części obszaru robią inni
  audytorzy równolegle (nie dubluj, możesz wspomnieć jednym zdaniem).
- Repo tylko do czytania: `/tmp/mmo` (to samo co `/tmp/repo`). NIE commituj, NIE zmieniaj plików w repo.
  Lune jest w `~/bin/lune` (np. `cd /tmp/mmo && ~/bin/lune run tools/diag/boss_solo_diag.luau` liczy czasy walk solo/2p/3p).
  Możesz pisać własne skrypty Lune/Python w SWOIM folderze scratch, które wołają moduły z repo (require ścieżką).
- Ważne notatki pamięci (czytaj `mcp__memory__memory_read`, jeśli masz): `/channel_private/vaelthorn-bossy-solo.md`,
  `/channel_private/vaelthorn-wejscia-bossow.md`, `/channel_private/vaelthorn-audyt-2026-12-11.md` (czego NIE proponować
  ponownie), `/channel_private/vaelthorn-design-decisions.md`, `/channel_private/vaelthorn-otwarty-swiat.md` (lochy i
  jaskinie zostają osobne, wejście tunelem/portalem).
- Decyzje właściciela, których nie podważasz bez dopisku „(zmienia decyzję z <data>)”: boss lochu raz dziennie na
  postać; bossy trudne solo, do zrobienia w drużynie (2026-12-09); PvP przy bossie świata wyłączone; nagroda bossa
  świata od lvl 70; brak krwi i ran w obrazach i efektach (ciemnoczerwone poświaty zabronione); bez pay2win.
- Patrz oczami gracza: co widzi przed walką, w walce (czy rozumie atak, ma czas uciec, wie co robić), po walce
  (nagroda, czy chce wrócić). Oceniaj też: czy boss ma charakter (wygląd, ruch, dźwięk, nazwa, scena), czy mechaniki
  są różne od innych bossów, czy trudność rośnie z poziomem, czy jest powód wracać (łup, osiągnięcia, czas).
- Wyjście: pracujesz w `/tmp/audyt/lochy-<id>/`, gotowe pliki kopiujesz do
  `/mnt/project-files/zespol/lochy/R01/<id>/` (zamiast `.../audyt/R01/<id>/`).
  karta.json: `"id":"lochy.<id>"`, `"dzial":"Lochy i bossy"`, `"autor":"Audytor: <system>"`.
- W makiecie bossa możesz pokazać: oś czasu walki (fazy 70%/35%, ataki, enrage), mapę areny z góry z telegrafami,
  albo okno/HUD (pasek bossa, cast bar). Wybierz to, co najlepiej pokazuje Twoją najważniejszą propozycję.
- Odpowiedź końcowa max 15 linii, po polsku.
