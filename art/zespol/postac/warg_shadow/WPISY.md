# postac.warg_shadow: wpięcie w grę

Wersja: v3. Kosmetyk `mountskin_warg_shadow` („Cienisty Warg”, wierzchowiec `mount_grimrok`, 900 odłamków).
Źródło: `tools/mountgear/warg_cien.py --variant v3` na bazie `warg_baza.py` (baza bez zmian). Rendery i pomiary: `/mnt/project-files/zespol/postac/R21/warg_shadow/`.

## Co importuje właściciel (Studio)
`do_wgrania/IMPORT.txt`: GLB do `ReplicatedStorage.Assets.MountGear`, nazwa `gear_mountskin_warg_shadow` (zastępuje stary model). Nazwa siatki i 28 kości
te same co w starym modelu.

## Co robi integrator (repo)
- `art/mounts/gear/gear_mountskin_warg_shadow.glb` jest już nowy na tej gałęzi (stary w historii gita).
- Ikona `v3_ikona.png` (512 px, obok tego pliku) w miejsce `kosmetyki/mountskin_warg_shadow`: nowe pole `_b` w arkuszu sklepu i wpis
  w `REDRAWN` (`Logic/UiArt.luau`), jak przy Kościanym Wargu.
- `src/shared/Data/Cosmetics.luau`, wpis `mountskin_warg_shadow`: do `wisp` na `tripo::Spine_1` dopisać światło (niżej).
- `docs/PROGRESS.md`, `docs/SESJE.md`, `docs/zespol/postac/KARTA.md`: wpis jak dla `postac.warg_kosc`.

## Świecenie
Kod gry (`Util/MountGear`) zna dla rzędów dwie drogi i obu tu używamy; części Neon nie ma żadnej.
1. **Runy, pierścień kuli, linie, kamienie: maska świecenia w `SurfaceAppearance`.** `MountGear.attach` klonuje cały model, więc `SurfaceAppearance` ze szablonu
   zostaje i kod się nie zmienia. GLB ma w sobie mapę emisji (kolor razy maska); według opisu Roblox importer 3D sam robi z niej `EmissiveMaskContent`.
   Nie sprawdzone w Studio. Gdyby pole było puste: `EmissiveMaskContent` = `v3_emisja.png`, `EmissiveTint` = biały, `EmissiveStrength` = 1 (rendery `v3_zmierzch`,
   dolna połowa, udają siłę 1). Maska: runy i linie 100%, kamienie 55%, srebrne ostrza i rąbek welonu 18%, jasna połowa księżyca 10%.
2. **Poświata na ziemi i sierści: `fx` w `Cosmetics.luau`** (dane, wpisuje integrator):

       mountSkin("mountskin_warg_shadow", "mount_grimrok", 900, "◐", "#231833", "#8A5CF6", {
           { bone = "tripo::Spine_1", kind = "wisp", color = "#B48CFF" },
           { bone = "tripo::Spine_1", kind = "light", color = "#8A5CF6" },
       })

   To ten sam `kind = "light"` (PointLight 1,6 / 9 studów), którego używa Burzowy Smok. Liczy się do limitu świateł gracza (`WornLights`, miejsce „mount” prawie na
   końcu kolejki), więc przy świecącej broni i aurze może zgasnąć; runy świecą dalej z maski.
- Zwykła część Neon dołożona do modelu ręcznie nie zadziała: `attach` ukrywa każdą część, która nie jest `MeshPart`, i spawa ją z tułowiem zamiast z kością.
- Bez maski runy są tylko jasne (górna połowa `v3_zmierzch`). Srebrne brzegi sierpów i welonu są wtedy jaśniejsze niż w v2 tylko o ok. 10% (z maską o ok. 50–70%), więc krok z maską jest konieczny.

## Wersje
- v1: sam półksiężyc, trzy ostrza na bok, jeden welon, runy.
- v2: szerszy księżyc z jasną wewnętrzną połową, wstęgi na rogach, dłuższe ostrza, welon z dwóch warstw, zachodzące naramienniki, wilk na tybince.
- v3: księżyc trzymają dwie kute klamry (po jednej na bok, dwa nity, pasek ze sprzączką do siodła); ostrza to kute sierpy: czarny trzpień, skuwka, gruby grzbiet,
  szlif, hak na końcu, metal w mapie MR; na bok 6 dużych run (2,3 raza większe) z dala od obręczy; jasna połowa księżyca z trzema większymi kraterami i dwoma małymi, rysami
  i grawerowaną podziałką; gładki pierścień światła na kuli siodła; tylny łęk niski pośrodku, z dwoma rogami, siedem małych faz księżyca bez światła;
  srebrny rąbek welonu.
- odrzucone po drodze: świecące pełnie na łęku i pięć dużych faz (z tyłu wyglądały jak oczy i pysk), szeroki biały szlif sierpów (z boku wyglądał jak płatki).

## Uwagi
- 8744 z 10000 trójkątów, rozpiętość 4,46 studa.
- 18 póz (stanie, 6 kłusa, 10 galopu, spoczynek). Peleryny Żelaznego Lorda i Władcy Nocy: 0 przecięć w każdej pozie.
- Płaszcz Strażnika Lasu a siodło: 4 pozy zamiast 14. W galop2, 3, 7 i 8 środek niskiego łęku dalej wychodzi (61-72 trójkąty, było 73-83), ciemny i bez światła:
  płaszcz przechodzi tam przez samo siedzisko. W tych czterech pozach dotyka też paska i klamry (księżyc 83-103, było 49-55). Ostrza, welon i skóra zadu jak w v2.
- Poły kaftana jeźdźca dotykają nasady przedniego ostrza w galop0, 4 i 5, jak w v2. Pasek i klamra nie dotykają jeźdźca.
- Sierść w nasadach ostrzy: 13 próbek we wszystkich pozach (v2: 45), do 0,30 studa, pod spodem.
- Naramiennik od strzemienia najmniej 0,25 studa. Czerwona uprząż: widać 1,3-2,0%. Fałda skóry za sprzączką w galop1 i 6 pochodzi z bazy.
