# postac.gwiezdna_suknia: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v6 (`v6_gwiezdna_suknia.glb`, `v6_atlas.png`, `v6_normal.png`, `v6_mr.png`, `v6_maska.png`).
Źródło: `tools/postac/stroje/gwiezdna_suknia.py --variant v6`, `gwiezdna_suknia_haft.py` (haft), `gwiezdna_suknia_kit.py`,
`gwiezdna_suknia_wlosy.py`, `gwiezdna_suknia_skora.py` (kontrola prześwitów skóry) (część geometrii i malowania importowana z `uczen_akademii*`, `wedrowiec.py`,
`zelazny_lord_kit.py`: ich zmiana zmienia ten strój).
Zastępuje skórkę `outfit_lc_rose_starry` (każda klasa, id bez zmian).

## Wybór wariantu
- Obrazy `v1a_*` i `v1b_*` wykonano na końcu ze wszystkimi poprawkami, więc `v1a` pokazuje ten sam kształt co `v2`.
- v1a (symetryczny tren, oba brzegi wywinięte fioletową podszewką i przypięte gwiazdami) wybrany zamiast v1b (tren podpięty
  na prawym biodrze). v1b odsłania z tyłu nogi, ma mniej miejsca na haft u dołu i ściągnięty na skos wzór; z kamery gracza
  podpis (jaśniejący, gwiaździsty dół) jest w nim słabszy.
- v2: krótszy przedni panel (nie wchodzi w but w chodzie), szarfa przylega do pleców, haft bardziej szary i nieregularny,
  bardziej miękki ruch w biegu, dłonie nie wchodzą w tren.
- v3: kokarda leży na trenie, zaokrąglone i bliższe spódnicy boki trenu, dłuższy plisowany panel, jaśniejsza podszewka spódnicy
  (w v2 czytała się w cieniu jak czarny płat), bardziej nasycony granat, jaśniejszy gorset.
- v4: rękaw przylega do ramienia także od strony tułowia (w v3 w biegu widać było skórę ramienia pod bufką); tren płaski do
  kolan; plisowana kryza (12 fałd) z koronką; wielkie gwiazdy i jasny dół na przednich polach spódnicy; szersze i jaśniejsze
  wywinięcia trenu; przetarcia rąbków i gorsetu, dwie cery.
- v5: tkanina trenu i spódnicy ciemna do samego rąbka, jasność ku dołowi robią gęstniejące gwiazdy; haft malowany z poprawką na
  skos materiału (gwiazdy przy brzegach trenu nie są już rozmazane); ciemniejsze wywinięcia ze wzorem, dwoma sznurkami, szwem i
  łamaną krawędzią; rękawy z poprzecznymi zmarszczkami; pełniejsze nogawki (w biegu nie widać skóry); mniejsze wielkie gwiazdy z przodu.
- v6: panel w siodle leży na udach (część wagi na `LowerTorso`), w chodzie nie przechodzi przez niego noga; tren i spódnica
  rozłożone w atlasie prosto, więc gwiazdy po bokach nie są smugami także w biegu; 9 wielkich gwiazd na ciemnym tle, mniej kropek;
  jaśniejsza i równa kryza; mankiety butów spłaszczone między kolanami.

## Import (Roblox)
- Wspólny atlas 1024 + normal 1024 + MR 512. GLB zawiera części ciała poglądowego `Body_*` (bez głowy): nie importować.
- Wszystko warstwowe, brak części sztywnych: `L1_Spodnie` 520 tr., `L2_Stanik` 2692, `L3_Spodnica` 1812, `L4_Tren` 2486,
  `L5_Gorset` 2459, `L6_Buty` 1544. Razem 11513 (limit 12000).
- Warstwa luźna (`loose` w `tools/postac/roblox_b.py`): `L4_Tren`. Kości `Cape1`..`Cape3` idą na `UpperTorso` jak w pelerynach.
- Na tych samych kościach są też: tył `L3_Spodnica` (do 51% wagi) oraz kokarda i tył pasa z `L5_Gorset` (do 97%). Przy
  konwersji wszystkie trzy warstwy muszą przepiąć `Cape*` na `UpperTorso`, inaczej pas i kokarda odejdą od trenu.
- Wychylenia trenu sprawdzone w Blenderze (stopnie Cape1 / Cape2 / Cape3): chód 17 / 4 / -8, bieg 37 / 11 / -20, siodło
  31 / 30 / -58, schody w górę 6 / 0 / 0, schody w dół 38 / 34 / -10. Bez ClothSway tren jest sztywną płachtą na tułowiu:
  w biegu może w niego wejść noga wykopana do tyłu, a na schodach w dół koniec trenu może wejść w stopień.
- **Włosy**: 10 z 15 fryzur bez przecięć; bob, long, mane i straight przechodzą przez kryzę i plecy stanika, warkocze
  (twinbraids) tylko śladowo. Wyglądają na opadające za kryzę (`v6_wlosy_bron.png`). Bez ukrywania fryzur.
- Panel (`L3_Spodnica`) wisi na `LeftUpperLeg` / `RightUpperLeg` (55–85%) i `LowerTorso` z wąskim przejściem pośrodku: w kroku środek mocno się rozciąga (na to
  są malowane plisy). Kryje spodnie w chodzie i biegu z Blendera; w animacjach gry sprawdzić, czy kolano go nie przebija.
- Broń na plecach: w spoczynku kostur ma do trenu 0,36 studa (od z = -0,9 w górę tren nie wychodzi za y 0,84, przód kostura stoi
  na 0,85). W biegu uniesiony tren nadal może go przeciąć.
- `v6_suwaki.png` to rozciągnięcie siatki w Blenderze, nie klatka Roblox: sprawdzić w Studio.

- Siodło: `v6_siodlo.png` pokazuje pozę z Blendera (uda 68°, rozstaw 30°) na zastępczym koniu z kul. Po podpięciu wierzchowca
  sprawdzić w Studio panel i boki spódnicy (z boku mają fałd przy zgiętym kolanie).

## Barwienia
- `v6_maska.png` (biały = kolor główny): nocny granat stanika, bufek, spódnicy i trenu. Haft, złoto, krem, gorset i fioletowa
  podszewka bez zmian. Przeliczenie: `atlas * (1 - m) + atlas * (nowy / #2A2E59) * m`.

## Świecenie
- Brak (bez Neon i PointLight); gwiazdy to nić i drut.

## Inne
- Nazwa w katalogu bez zmian: pl „Gwiezdna Suknia”, en „Starry Gown”.
- Cena: brief podaje 600, a wpis w `src/shared/Data/Cosmetics.luau` ma 1300. Do rozstrzygnięcia przy integracji.
- `docs/zespol/postac/KARTA.md`: `postac.gwiezdna_suknia` | modelarz-postaci | `tools/postac/stroje/gwiezdna_suknia.py`;
  `zespol/postac/gwiezdna_suknia-v1` | v6 | 4,0 (v5) | do krytyka.
