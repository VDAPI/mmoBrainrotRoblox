# Poprawka po krytyku (obszar `hud`, R01, druga próba)

Właściciel jeszcze nie widział makiet, więc wersja zostaje `v1`, ale musi przejść bramkę (średnia ≥ 4, nic < 3).
Przeczytaj swój `KRYTYK.md` i zrób WSZYSTKIE 3 poprawki krytyka plus te wspólne reguły całej rodziny:

1. **Tekst min. 12 px** na makiecie 1280 (liczby na paskach, klawisze, czasy, koszty, podpisy, objaśnienia schematów).
   Na telefonie (844×390) min. 11 px. Małe liczby na ciemnej plakietce (krycie ~90%) z obrysem 1 px.
2. **Zero kolorowych emoji** jako ikon HUD/menu/przycisków. Ikony menu i akcji: SVG z
   `art/zespol/hud/ikony/svg/A/*.svg` (arena, attack, auto, character, drawer, friends, guild, inventory, jump, login,
   lure, mail, map, menu, more, mount, party, premium, pvp, quests, rankings, season, skills, sprint, st_*, target),
   wstawiane `<img src="../ikony/svg/A/map.svg">`. Ikony umiejętności, przedmiotów, efektów, portrety potworów:
   jednobarwne rycinowe symbole/sylwetki (SVG inline, kremowe lub w kolorze żywiołu na ciemnym tle, kontur), nie
   kreskówkowe emoji. Tam, gdzie emoji naprawdę zostaje (np. drobny znak w tekście czatu), niech będzie wyjątkiem.
3. **Rodzina spójna:** ramka postaci = medalion z `art/zespol/hud/postac/` (makieta_pc), płytki HUD = kute żelazo
   (profil 2–3 px, jaśniejsza krawędź górna, nity w rogach), nie płaskie granatowe karty „jak strona www”.
   Okna = rama z `art/zespol/hud/okno/` (makieta_pc). Ramki rzadkości = `art/zespol/hud/sloty/`. Możesz kopiować
   ich CSS do siebie.
4. Nic się nie ucina, nie nachodzi, objaśnienia nie zasłaniają elementu. Obejrzyj KAŻDY PNG narzędziem Read po
   renderze i poprawiaj do skutku.
5. Na koniec zaktualizuj `karta.json` (opis/zmiana mogą zostać, popraw, jeśli coś zmieniłeś) i dopisz do `AUDYT.md`
   sekcję „Poprawki po krytyku” (3–6 linii). Nadpisz PNG tymi samymi nazwami.

Odpowiedź końcowa (max 6 linii): co poprawiono, które PNG, czego nie dało się zrobić.
