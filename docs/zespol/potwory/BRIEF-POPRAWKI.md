# Brief: poprawki ruchu po krytyku

Czytasz: `docs/zespol/potwory/KARTA.md`, `docs/zespol/potwory/BRIEF-SZKIELET.md` (narzędzia, zasady wspólnego katalogu,
twoje pliki), `docs/zespol/potwory/R01/krytyka.md` (twój potwór) i komentarze w jego szkielecie, mapie i stylu.
Szkielet z R01 odtwarzasz poleceniem z góry `szkielet.py`. Obecne klatki: `/tmp/kr/ID@a.jpg`, `@b.jpg`.

1. Zrób poprawki z krytyki, od najważniejszej; nie psuj tego, co chwalone. Chwilę trafienia, śmierć i każdy poprawiony
   ruch oglądaj gęsto (`--cols 12`, tylko ten stan).
2. `a` = najlepsza mieszanka, `b` = wyraźnie inny charakter (bieg, cios 1, śmierć).
3. Nazwy akcji zmieniasz tylko, gdy musisz; jeśli tak, wypisz je w raporcie (efekty w `Data/MotionFx` idą po nazwach).
4. Na końcu: `stylua` na swoich plikach i `luau-lsp analyze --platform=roblox --sourcemap=sourcemap.json
   --definitions:@roblox=globalTypes.d.luau <twoje pliki>` bez TypeError (tabele mieszane rzutuj na `any` przy definicji).
5. Nadpisz filmy w `/mnt/project-files/zespol/potwory/R01/` (`ID@a`, `ID@b`: mp4 i `_klatki.png`, jak w briefie szkieletu;
   `@teraz` zostaje) i pliki w `rigi/`, jeśli zmienił się szkielet.

RAPORT: co poprawione (punkt krytyki → efekt), czego się nie udało i dlaczego, zmienione nazwy akcji, zmiany w silnikach.
