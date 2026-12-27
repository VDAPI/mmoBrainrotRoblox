# postac.smok_szron (Szronowy Smok): wpięcie w grę

Wersja: v3. Kosmetyk `mountskin_s1_frost` („Szronowy Smok”, wierzchowiec `mount_vaelgrath`, przepustka sezonu 1, poziom 27, bez zmian).
Źródło: `tools/mountgear/smok_szron.py --variant v3` na bazie smoka `smok_baza.py` (opis: `tools/mountgear/README.md`, „Drake sets”, punkty 18–19).
Pliki: `/mnt/project-files/zespol/postac/R24/smok_szron/`.

## Co importuje właściciel (Studio)
Tylko folder `do_wgrania/` (kroki w `IMPORT.txt`). Cel: `ReplicatedStorage.Assets.MountGear`, model o nazwie dokładnie `gear_mountskin_s1_frost`.

## Co robi integrator (repo)
- `art/mounts/gear/gear_mountskin_s1_frost.glb` jest już podmieniony na tej gałęzi.
- Ikona: `do_wgrania/ikona_mountskin_s1_frost.png` do arkusza sklepu, `tools/icons/import_ui.py --only kosmetyki` (potem przywrócić MAP_FRAMES).
- `src/shared/Data/Cosmetics.luau`, `OLD_FX.mountskin_s1_frost`: efekt `frost` przenieść z siedziska na kapę:
  `{ bone = "tripo::Spine_2", kind = "frost", ... }` → `{ bone = "tripo::Spine_0", kind = "frost", ... }`.
  Spine_2 leży pod jeźdźcem (z -0,21), Spine_0 za siodłem (z 1,09). Kolor i rodzaj bez zmian. Nowych świateł, cząsteczek i mapy świecenia nie ma.
- Id, nazwa, barwy i sposób zdobycia bez zmian.

## Wersje
- v1a / v1b: kapa z trenem po ogonie albo sam dzwon nad zadem (`v1_porownanie.png`). Wybrana v1a: jeden zamknięty kształt.
- v2: jeden granatowoczarny płaszcz zamarznięty na sztywno, dookoła gruba skorupa szronu i sople; grzebień z lodowych ostrzy jak fala od nosa po kark; futro wokół siodła;
  czarna stal i gałązki jodły w srebrze.
- v3: trzy duże gałęzie szronu od brzegu do środka kapy i granat jaśniejszy, więc środek nie jest czarną plamą w galopie; szron raz gruby, raz cienki (0,6–1,5 średniej)
  i rozsypany w płatki na sukno; środek futra za siodłem 0,1 niżej i krótszy; podszewka leży równo pod kapą (w v2 wychodziła na wierzch w galopie); wszystkie plansze policzone od nowa.

## Uwagi
- Ciało smoka przez kapę: 0 w każdej pozie. Peleryny (trójkąty rzędu, które przecinają pelerynę): Żelazny Lord 0; Władca Nocy stanie 24, kłus 17–22, galop 0;
  Strażnik Lasu 16–123 (v2: 55–125), w staniu 37 zamiast 85, bo jego peleryna wchodzi w sam grzbiet smoka.
- W klatce 0 galopu kapa zagina się nad zadem (jak w v2): przez chwilę widać tam przerwę w szronie i ciemną fałdę.
- Popręg w klatkach 4–6 galopu znika za łokciem smoka, jak w pozostałych rzędach smoka.
- Nie sprawdzone w Studio: ruch liczony tym samym `QuadMotion` poza grą.
