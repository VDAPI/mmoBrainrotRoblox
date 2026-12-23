# Wpisy do plików wspólnych: swiat.stara-sztolnia v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry.

## Co to jest
Hala kołowrotu w połowie Starej Sztolni, skrótu z Szepczących Łąk na Spalone Pustkowia (od poziomu 45). To **wnętrze**:
zestaw, który ubiera halę wykutą dziś w skale przez generator. Nie ma własnej skały ani dachu. Na renderach skałę
udaje prosta skorupa, której **nie ma w GLB** (tak samo tunele, ludzie i snop światła).

- **Zachód:** drewniane koło wyciągowe o średnicy 30 studów, w połowie schowane w szybie. Przez koło idzie wielki
  łańcuch i schodzi w dół, w słabą pomarańczową poświatę (żar Pustkowi). Na osi koła siedzi bęben, a na jego
  łańcuchach wisi winda, która stanęła na poziomie podłogi, przekrzywiona, ze skrzynią.
- **Wschód:** tory na trzech poziomach. Od podłogi wzdłuż ściany wspina się pochylnia (0 → 12), na 12 przechodzi w
  most nad drogą, a nad nią na 17.6 wisi urwana galeria z wózkiem i rynną na rudę. Most jest zerwany w środku:
  przerwa ma 7 studów, więc da się ją przeskoczyć. Nad przerwą wisi wózek.
- **Chata sztygara** na palach nad pochylnią, z ciepłym oknem, podestem i drabiną.
- **Kruszarka** z dwoma kamiennymi walcami, lejem, drewnianymi zębatkami i zsypem.
- **Wykolejony skład:** trzy wózki u stóp pochylni i rozsypana ruda.
- **Zawał** w południowo-zachodnim rogu: głazy spadły do szybu i zablokowały koło, a z komina w stropie pada zakurzone
  światło dnia.
- **Ślady ludzi:** pod tym światłem stoi ławka z sześcioma hełmami w rzędzie i siedmioma kilofami (siódme miejsce
  zajmuje zapalona latarnia). Obok jest płyta skalna z kreskami liczącymi dni. Na północnym zachodzie jest boczny
  chodnik zabity deskami z tablicą w wymyślonych znakach: zamykające się skalne szczęki, spadające kamienie, ślady
  pazurów. Bez ciał i bez kości.
- **Żyły** miedzi (też zaśniedziałej) i niebieskich kryształów w ścianach.
- **Dwie strony:** od Łąk wilgoć (paprocie, mech, korzenie, kałuże, grzyby), od Pustkowi sucho (popękane płyty z żarem w
  szczelinach, ciepła, ruda skała, popiół).

Rendery: `v01_1` hala od strony Łąk, `v01_2` przekrój (zdjęty strop i bliższe ściany), `v01_3` od strony Pustkowi,
`v01_4` z oczu gracza w tunelu od Łąk. W montażu są 1, 4 i 3.

Od Starego Wyrobiska różni się wszystkim: tam jest otwarty, zielony kamieniołom w dziennym świetle, tu ciemna hala z
jednym wielkim kołem.

## Zmierzona hala (Data/Terrain/Tunnels + Logic/TunnelWay, uruchomione w Lune)
| Co | Wartość |
|---|---|
| środek | świat (2478, −1010) = Łąki lokalnie (870, −1010) = Pustkowia lokalnie (778, 1090) |
| podłoga | y = 13 |
| promień / wysokość | 24 / 24 (strop y = 37), walec |
| tunel | szer. 20, wys. 18; hala leży na s ≈ 122–170 z 324.7 studów |
| wejście od Łąk | Blender (−2.8, −23.6), podłoga 13.5 |
| wyjście na Pustkowia | Blender (−1.6, 24.2), podłoga 13.0 |
| góra nad halą | teren y ≥ 72 w promieniu 43 studów, czyli ≥ 35 studów skały nad stropem |

Zwykły rozmiar modeli (110–140) się tu nie mieści. Model ma 48 studów średnicy, a w tunelu może stać tylko to, co nie
zagradza przejścia.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **25 623 trójkąty** (limit ~30 000, każdy obiekt < 5 000), 17 obiektów
  `sztolnia_<element>` + sześcian 1 stud `world_old_adit_01__ref` w początku sceny (znacznik, nie renderować). Każdy
  obiekt ma własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek obiektu = środek dołu.
  - `kolo` 3196 (koło, piasta, wielki łańcuch);
  - `szyb` 1130 (obudowa szybu, żar na dnie, płot);
  - `winda` 764 (bęben, winda, łożysko osi);
  - `pochylnia` 1750 (pochylnia z torem i kozłami);
  - `most` 886 (zerwany most);
  - `galeria` 798 (galeria 17.6, rynna, wózek);
  - `tory` 468 (tory na podłodze, zwrotnica);
  - `wozki` 1890 (pięć wózków, rozsypana ruda);
  - `kruszarka` 1316 (kruszarka);
  - `chata` 1364 (chata sztygara na palach);
  - `stemple` 2274 (portale, stemple, belki stropu, latarnie);
  - `zyly` 2820 (żyły miedzi i kryształów);
  - `slady` 2732 (ławka z hełmami i kilofami, kreski, zabity chodnik, worki, skrzynie);
  - `zawal` 436 (głazy, komin w stropie);
  - `laki` 2249 (strona Łąk: paprocie, mech, korzenie, kałuże);
  - `popioly` 1208 (strona Pustkowi: ciepła skała, popękane płyty);
  - `glazy` 342 (kamienie u stóp ścian).
- Proponowana nazwa: `world_old_adit_01` (Data/WorldModels, rola `"landmark"`, mapa `meadows`).
- Obrys: x −25.4…24.4, y −25.4…24.6, z −17.4…24.3. Wszystko, co wychodzi poza r 24, to skały, korzenie i końce belek
  celowo wpuszczone w ścianę. Najwyższe drewno ma 23.2, a wyżej sięgają tylko głazy komina.
- Punkty (Blender):
  - oś koła (−17, 0, 4.5), promień 15, wierzch 19.5;
  - szyb: x −21…−14.5, y −16…16, dno −17; jama windy: x −14.5…−10.6, y −4.5…4.5;
  - początek pochylni (8.7, −16.3), koniec (12.4, 13.7) na +12, pomost 5.2 szerokości;
  - most: y 16.2, wysokość 12, przerwa x −5.4…1.6;
  - chata (14.4, −11.2), podłoga +11; kruszarka (16.7, 11.2);
  - zabity chodnik (−14.1, 18.0); ławka z hełmami (−12.6, −15.4…−5.9); komin zawału (−13.2, −14.6).
- **Otwarta podłoga pod walkę:** koło o środku (2, 1) i promieniu ok. 10 (najbliższy wózek 9.7 studa od środka), płaskie (tylko szyny, podkłady i dwie łaty
  płyt po 0.16), do tego cały pas drogi od wejścia do wyjścia.

## Kolory i światła
- Nowe kolory (do `KitColors`):
  - drewno: `belki` #4E3727, `drewno` #6E4A2E, `deski` #8A6240, `stare` #75604A, `lata` #A98052 (świeże łaty),
    `drzazga` #C09A68;
  - żelazo: `metal` #33343A, `rdza` #74452F, `szyna` #5C5E66, `lancuch` #43444C, `lina` #86704E;
  - skała: `skala` #565C68, `skala2` #474C58, `skala_c` #6A4C40, `skala_c2` #553B33, `szyb` #2C2A30, `kamien` #8E8C88,
    `kamien2` #74726F, `czern` #0C0B0E;
  - ruda: `miedz` #D27A3E, `miedz2` #4E9C84, `ruda` #4A4240;
  - wilgoć: `mech` #55803E, `mech2` #416A34, `paproc` #5F9A48, `paproc2` #477C3C, `korzen` #5A4636, `woda` #1E3440,
    `grzyb` #C8D8C0;
  - reszta: `kreda` #D8D4C8, `znak` #B8482E, `helm` #8C7A5A, `helm2` #6C7078, `skora` #5E4230, `dach` #4B3A35, `dach2`
    #3A2D29, `worek` #A8966E, `beczka` #6E5A44, `obrecz` #3A3634, `popiol` #7C7470.
- Neon: `ogien` #FFB35C (latarnie), `okno` #F4B862, `zar` #FF6A1E i `zar2` #B43C12 (żar), `krysztal` #2F8CF0, `swit`
  #BFD6F2 (otwór w stropie). `krysztal2` #2456B4 lepiej jako `Glass`.
- Światła (Blender):
  - ciepłe PointLight #FFA857, Brightness ~1.5, zasięg 16–20: portale (7.3, −21.1, 9.1), (−12.1, −18.8, 9.1), (−11.1,
    19.4, 9.1), (8.4, 20.7, 9.1); ściana za kołem (−20.8, 0, 15.2); słupy (20.3, −5.2, 14) i (10.5, 18, 14.9);
    kruszarka (12.2, 11.8, 6.9); chata (15.1, −6.1, 14.4) i okno (10.3, −8, 13.7); ławka (−12.6, −6.6, 3.2); zabity
    chodnik (−11, 19.1, 6.1);
  - żar w szybie #FF5C1A: (−17.8, ±8, −12) zasięg 20 i (−17.8, ±8, −3) zasięg 16. To on podświetla koło od dołu;
  - płyty z żarem: słabe #FF5C1A, zasięg 5, nad (5.4, 20.6), (−8, 20.4), (−4.8, 10.4), (4.8, 11.8);
  - kryształy: #4D8CFF, zasięg 10, Brightness 0.6, sześć punktów przy żyłach.
- Snop światła dziennego: `Beam` od (−13.2, −14.6, 23.4) do (−10.6, −11.2, 0), szerokość 4 → 9, przezroczystość ~0.9,
  plus `ParticleEmitter` z drobnym pyłem.

## Ustawienie w grze
- **at = { x = 870, z = −1010 }** (lokalnie Łąki; świat 2478, −1010), **rot = 180**: Blender (0, 1) → świat (0, −1), czyli
  Blender +Y patrzy na Pustkowia, a Blender +X na wschód. Sprawdzone `ModelFrame.point`.
- **ground = { y = 13 }** na sztywno. Próbkowanie terenu promieniem z góry trafiłoby w szczyt góry (~77), a nie w podłogę
  hali.
- Sprawdzone odległości: najbliższe koło `avoid` Łąk to 322 studia, najbliższa kotwica zadania 577, najbliższy inny model
  (`goblin_camp`) 634. W hali nie ma NPC ani punktów odrodzenia. `clear` = 24 i dotyczy wnętrza: na powierzchni góry nad
  halą nic nie trzeba czyścić.
- **Co model zastępuje:** `TunnelWay.hallProps` dla tej hali, czyli `winchTrestle`, `winchDrum`, `winchRope`, `rubble`,
  `oreSack`, `toolRack`, `pick`, `timberProp` i sześć `lantern`. Części siedzą w `Workspace.World.Tunnel_stara_sztolnia`,
  nie są `Build`, więc `replacesBuilds` ich nie ukryje. Trzeba dodać do hali pole, np. `halls = { { at = 9, r = 24, h =
  24, model = "old_adit" } }`, i pominąć `hallProps`, gdy model jest zaimportowany.
- To samo pole powinno przerwać w hali (s 122–170) `rails` (model ma własny tor z tym samym rozstawem 4.4 i na tej samej
  linii) i `crystal` na s ≈ 141 (dziś wisi przy (9, −6)).
- Tunele przed i za halą zostają bez zmian: stemple, szyny, latarnie, zawalone chodniki, pułapki.

## Teren
- **Szyb trzeba wyciąć w `TunnelWay.carve` / `TunnelWriter`, nie przez `holes` w Data/WorldModels.** `writeHole` czyści
  kolumnę do 64 studów w górę, więc przebiłby strop hali i górę. Proponuję pole `shaft` obok `dock`:
  - powietrze x −21…−14.5, y −16…16 oraz x −14.5…−10.6, y −4.5…4.5 (Blender), od y = 13 do y = −4 (świat);
  - pod spodem i dookoła wykładzina skalna 7 studów. Dziś `BELOW` = 6, więc pod szybem trzeba ją pogłębić do y ≈ −11;
  - `floorOf` ma zwracać w szybie dno, tak jak przy basenie `dock`.
  Dodatkowo narożniki szybu (−21, ±16) wychodzą na r 26.4, czyli 2.4 studa pod ścianę. To dobrze: koło ma wyglądać na
  wpuszczone w skałę.
- **Miejsce na koło:** jego zewnętrzna tarcza (x −19, y ±15) dotyka ściany hali (r 24). Woksele mają 4 studia i mogą
  wejść w obręcz. Proszę wyciąć za kołem płytką wnękę: x −24…−19, y −16…16, z 0…21.
- Podłoga hali ma być równa na y = 13 (jest). Nic więcej w terenie.

## O ile poszerzyć halę (propozycja, nie jest potrzebna do v01)
Obecna hala działa, ale jest ciasna: po odjęciu koła i pochylni zostaje plac o promieniu ok. 10, a nie 12–16 jak w
innych obozach. Większa hala byłaby wyraźnie lepsza:
- **Polecam r 24 → 36 i h 24 → 38** (średnica 72). Mieszczą się wtedy: koło 44 studia, plac o promieniu 16, pełny drugi
  tor nad głową i chata, na którą da się wejść.
- Skały wystarcza: strop na 13 + 38 = 51, do tego 9 studów wykładziny daje 60, a góra ma tu ≥ 72. Z wykładziną 7 studów
  hala sięga r 43 i nie dotyka zawalonych chodników (najbliższy ma koniec 64 studia od środka).
- Zmiana to jedna linia w `Tunnels.luau` (`halls = { { at = 9, r = 36, h = 38 } }`) i nowa wersja modelu: v02 dla
  większej hali zrobię po decyzji. Testy `tests/tunnelway.spec.luau` liczą strop i skałę same.
- Wersja pośrednia: r 30, h 30 (koło 36, plac 13).

## Kolizje / rozgrywka
- **Droga jest wolna.** Pas 9 studów w każdą stronę od linii drogi, do wysokości 10, sprawdza `check_fit` w `build.py`.
  Wchodzą w niego tylko drobiazgi: liście paproci przy (−9.4, −18.3), stopa łożyska osi (−9.4, −3.8) o 0.1 i róg wózka
  (8.0, 13.3) o 0.1. Pod mostem jest 10.6 studa prześwitu, pod zwisającą szyną 9.4 (przy x ≈ −0.5, y ≈ 18.3).
- Kolizja: oś, bęben i łożysko koła; koło jako dwie–trzy skośne bryły; pomosty pochylni i mostu; słupy; chata
  (podłoga, ściany, dach); kruszarka; wózki; ławka; głazy; płyta z kreskami; portal; deski chodnika.
- Bez kolizji: łańcuchy, liny, paprocie, korzenie, mech, kałuże, płyty na podłodze, szyny, drobna ruda, kryształy na
  ścianach, belki stropu.
- **Szyb i jama windy:** niewidoczna ściana wzdłuż ich krawędzi (wys. 6) albo niewidoczna podłoga na poziomie 0. Szyb ma
  17 studów, dno się żarzy i nie ma stamtąd wyjścia.
- Pochylnia ma 18° i da się po niej wejść i wjechać. Przed chatą, z pochylni, na podest prowadzi drabina: niewidoczny
  `TrussPart` w ok. (19.6, −6.0) od +5.1 do +11. Na galerię (17.6) nie ma wejścia, to dekoracja.
- Zerwany most to przerwa 7 studów na wysokości 12: skok z rozbiegu, upadek na drogę. Zachodni koniec to dobre miejsce
  na skrzynię.
- **Grupy potworów:** elita `stara_sztolnia_2` stoi na (−6.6, −5.0) z promieniem 4, przy łożysku koła; lepiej dać jej
  `side = −2`. Grupa `stara_sztolnia_3` ma środek (6.7, 4.7) i promień 10, czyli sięga pod kruszarkę i wózek (14.2, 0.6);
  proszę zmienić `radius` na 7 i `side` na 4.
- Żadnych krzyży ani szubienic: koło ma 12 szprych, stężenia są pojedynczymi zastrzałami, okna nie mają szczebli, deski
  na chodniku są tylko poziome, a winda wisi na bębnie koła, nie na wysięgniku.

## docs (PROGRESS / SESJE)
- 2026-12-23 swiat: Stara Sztolnia v01 (wnętrze hali kołowrotu, koło 30 st. w szybie z żarem, zerwany most, zawał; 25 623
  trójkąty, 17 obiektów, średnica 48 st.), montaż `art/zespol/swiat/stara-sztolnia/v01_montaz.png`.
