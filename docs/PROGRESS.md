# Vaelthorn: stan prac

> Krótki plik czytany na start sesji. Właściciel dopisuje błędy w „Zgłoszone błędy”.
> Dziennik sesji: `docs/SESJE.md` · decyzje: `docs/DECYZJE.md` · API silników krain i jaskiń: `docs/SILNIKI.md`.

## Stan

> Skrót stanu gry (porządki 2026-10-20). Pełny dawny opis: `docs/archiwum/PROGRESS-STAN-S155.md`; co dokładnie zrobiła
> sesja: grep `### S<n>` w `docs/SESJE.md`. Stare prompty sesji S01–S155, `DALEJ.md`, `WIKI-2.md`: `docs/archiwum/sesje/`
> (kolejka DALEJ nieaktualna). Od 2026-10-20 cała praca idzie prosto na `main` (gałąź `wyglad` scalona).

**Sesje:** gameplay S01–S155 gotowe (bez S116). Faza wyglądu W01–W29 trwa (`docs/WYGLAD.md`, stan
`docs/wyglad/STAN-W.md`, dziennik `docs/wyglad/SESJE-W.md`, decyzje `docs/wyglad/DECYZJE-W.md`).

**Co gra ma (system → gdzie):**
- Rdzeń: konta z 3 postaciami, ProfileStore z migracjami, serwisy z loaderem, remote z typami i limitami
  (`Net/Definitions`), panel admina F8 (`Data/AdminCommands`, `src/server/Admin`).
- Świat: miasto Vaelthorn z porami roku (S105), Łąki i 4 regiony (Bór/Duskwood, Pustkowia/Ashen, Mroźne Szczyty/Frostpeak
  + Vaelgrath) z generatorami terenu (`Logic/WorldGen`, `docs/SILNIKI.md`), jaskinie (`Data/CaveShapes`), portale,
  mapa świata z prowadzeniem, 11 kryjówek Elit II (S134i).
- Klasy: Wojownik, Łowca, Mag, Kapłan; Umiejętności 2.0 (S137–S148, `docs/DESIGN-18.md`): pule broni z drabiną,
  punkty umiejętności, mieszalne kierunki ścieżek, przełomy A/B na 5 i 10, szkoły (Ogień, Lód, Kusza, Wiara).
- Walka i balans 1–100: wzory w `Logic`, model `tests/Balance.luau`, raport `docs/BALANS.md` (generowany), księga
  powodów `tools/balance_reasons.luau`; bossowie lochów z harmonogramem (`Logic/BossSchedule`), boss świata (S149).
- Przedmioty: rzadkości do Mitycznych, linie premii, cechy i efekty przedmiotów (S62–S68, S134g), ulepszanie +0..+9,
  przemiana linii (S134j), łup Elity II (S134h), rzemiosło w Wielkiej Kuźni (Mistrz Oręża, Zbrojmistrzyni, Jubiler; Dorgan tylko ulepsza).
- Treść: fabuła z przerywnikami (S102–S105), questy poboczne regionów (S106–S108), rozmowy i towarzysze (S101b),
  zlecenia łowieckie i sklep Łowczego (S99, S134k), budżet EXP questów (S98, S109), wydarzenia świata i Inwazja (S101),
  Krwawy Księżyc (S129), nagroda za logowanie (S100), osiągnięcia (S151; od 2026-12-09 wstrzymane, okno to księga
  statystyk z bestiariuszem według map), samouczek z działaniem (S155), zestawy zleceń
  dziennych i tygodniowych z premią, serią, zamianą i Smoczymi Odłamkami (S159).
- Pety (2026-12-15, wariant A): poziomy 1–30 z PD (walka i przysmaki, limity dnia), bonusy kategorii rosną z poziomem,
  pet walczy obok gracza (`PetService`), Treserka z Sucharami przy stajni, okno peta i pierścień PD przy portrecie.
- Społeczne: drużyna i tablica „Szukam drużyny”, gildie (S159g: poziomy, cele tygodnia, skarbiec przedmiotów, rangi z
  uprawnieniami, kronika, sztandar), poczta, aukcja, czat, znajomi 2.0 między serwerami (S150).
- PvP i rankingi: arena 1v1 / 3v3 na osobnych serwerach, turnieje, Sala Sław (S124–S130).
- Monetyzacja bez pay2win: sklep Robux, VIP, kosmetyki, wierzchowce, przepustka sezonu (S152), premia powrotu i list
  „Co się zmieniło” (S153); płatne auto-leczenie / auto-EXP z limitami (S134d). Id produktów, przepustek i subskrypcji VIP wpisane
  (2026-12-09; VIP aktywny, 249 R$ / mies.).
- Wygląd: interfejs „Pergamin i żelazo” (S135–S136), od 2026-12-09 okna jak drewniana tablica (`UI/Wood`), animacje, klipy, VFX i dźwięki (S110–S119, W-sesje), kreator
  wyglądu postaci (S132), modele broni i ikony z PNG (S52, S118). Dźwięki broni, questów i muzyka z paczki CC0
  właściciela (2026-12-08, `docs/DZWIEKI.md`): działają po wgraniu paczki (`tools/audio/wgraj_dzwieki.py`).
  Audyt R01 (2026-12-15): osobne dźwięki zdarzeń (zakup, kowal, mikstura, zaproszenie, łowienie, zbieranie,
  wierzchowiec, śmierć) na pożyczonych plikach do czasu „Fali 1” (22 pliki, `docs/DZWIEKI.md`); suwaki Główna i
  Interfejs, muzyka cichnie pod fanfarę, legendę i alarm bossa. Kopyta tylko własnego wierzchowca.
- Wiki: Astro w `wiki/`, dane z `tools/wikidump.luau`, wdrożenie Actions → https://vaelthorn-wiki.pages.dev.

**Decyzje właściciela (otwarte, z rekomendacją):**
- Balans S146/S147: pytania 1–3 (rek. „1a 2b 3b”), cele niespełnione w raporcie; DESIGN-18: zwroty węzłów za złoto (§3.2).
- Kierunki klas na wiki pokazane (S148) albo schowane (`wiki = false`).
- Reroll tylko za pył albo Kamień Przemiany; „E” przy portalach z powrotem? (Zamknięte, DECYZJE: punkty umiejętności
  1 na poziom + 7 na start; boss świata bez PvP, nagroda od 70.)
- Backfill 738 Znaków Łowcy; przepustka: czy 1 h dziennie ma kończyć sezon w 8. tygodniu (SESJE → S152).
- Do zrobienia przez właściciela: wgranie paczki dźwięków i muzyki (`docs/DZWIEKI.md` → „Wgrywanie”), ikony produktów sklepu
  (`docs/SKLEP-ID.md`), id dźwięków bez `ids` (`docs/ASSETS.md`), osierocone
  assety z krwią do archiwum (`docs/ASSETS.md` → „Osierocone”), sekcje „Dla właściciela” w `docs/SESJE.md`.
- Zasada stała: żadnych obrazków z krwią / ranami do Roblox (`tools/icons/content_block.json`).

## Niedokończone (kod)

- Uwagi z gry na 974 (2026-12-29): widziane tylko w podglądzie okien i testach, nie w Studio.

- UI-przeglad-3 (2026-12-31): zmiany oglądane tylko w `tools/uiview`, nie w Studio. Krytyk: średnio 4,1; najniżej umiejętności i mapa
- UI-przeglad-4 (2027-01-01): telefon, alchemia, umiejętności i mapa poprawione i oglądane tylko w `tools/uiview`, nie w Studio.
  (3,8 przed ostatnimi poprawkami), kciuk na telefonie, powiadomienia i alchemia (4,0). Rozmowy bez zadania mają na PC dużo pustego miejsca.

- **Łowiska dla drużyny (2026-12-25):** mechanika gotowa (pole `party` w `Data/Areas`), żadne żywe łowisko jej nie używa: Twierdza Kultu w Borze
  (35–40) czeka na teren świata, wpis według `docs/JAK-DODAC.md`. Nieobejrzane w Studio.
- **Skład potworów (2026-12-25):** `mix` łowisk, więcej stad, przemytnik na Wybrzeżu, krab skalny wyłączony do importu modelu; nieobejrzane w Studio, model
  kraba w robocie (`art/zespol/potwory/shoreCrab`).
- **Ruch potworów (2026-12-23):** nowe szkielety 7 modeli i ruchy 14 potworów są w kodzie (`docs/zespol/potwory/WYBOR.md`), nieobejrzane w
  Studio. Czeka import 7 FBX (tam lista i kroki); do tego czasu te modele grają po staremu.
- **Kurhan Hrimvalda (bossy R04, 2026-12-23):** miejsce bossa świata na (680, 304) w kodzie; do importu
  `art/zespol/bossy/do_importu/world_hrimvald_barrow_01.glb` (`CO-WGRAC-bossy-R04.txt`), do tego czasu proste trony z klocków. Nieobejrzane w Studio.
- **Stroje startowe w kreatorze (2026-12-24):** kod gotowy; czekają import 16 map koloru (`starts_1..4.fbx` + `tools/studio/import_dyes.luau`; bez
  nich strój ma barwy stroju klasy) i wgranie `ui_starters_01.png`, `ui_starters_02.png` (bez nich kafelki mają same nazwy). Nieobejrzane w Studio.
- **Twarze D (2026-12-26):** krótsze i szersze twarze w grze: 3 modele zaimportowane, 5 arkuszy miniatur wgranych i wpiętych.
  Nieobejrzane w Play.
- **Kreator, głowa B (2026-12-23):** komplet w grze i zaimportowany: 8 twarzy, 15 fryzur, 15 zarostów, 7 ozdób, 9 malunków, okno „Nowy
  bohater” i „Wygląd” (PC i telefon), miniatury. Nieobejrzane w Studio: światło, kadr i przejście podglądu, pokaz ataku z kamerą 9,4,
  szczypanie na telefonie, malunek (Decal) na siatce z teksturą, włosy pod nakryciami.
- **Okno garderoby R03 (postac, 2026-12-23):** w kodzie całe okno (`docs/zespol/postac/OKNO.md`). Nieobejrzane w Studio: PC
  (1280×720 i większe), telefon, tablet. „Wygląd broni” ma dawne kafelki, 5 świateł i część strojów czeka na ikony (medalion ze znakiem).
- **Barwniki na strojach B (postac R11, 2026-12-23):** kod gotowy (36 strojów), do importu 10 plików `dyes_*.fbx`; `dyes_7` po strojach R12, `dyes_8` po R13, `dyes_9` po R14, `dyes_10` po R15
  (`CO-WGRAC-barwniki.txt`), potem `import_dyes.luau`. Strój B przyjmuje barwnik, gdy ma swoją mapę; do tego czasu serwer odmawia. Nieobejrzane w
  Studio: `TintMask` na ubraniach warstwowych i w `ViewportFrame`, kolumna kółek barw w garderobie (PC, telefon).
- **Żywy podgląd zwierzaków (postac D1, 2026-12-22):** garderoba i okno zwierzaka, zwierzaki 1,2–1,75 raza większe.
  Nieobejrzane w Studio: ruch kości siatki w `ViewportFrame`, jasność, telefon, większe zwierzaki przy graczu i w walce.
- **Zwierzaki z przepustek (postac R09, 2026-12-23):** dwa wilki, dwa szczenięta i Nocna Sowa w kodzie; do importu 5 GLB i
  do wgrania `ui_shop_06.png` (`CO-WGRAC-zwierzaki.txt`). Do tego czasu wygląd generowany wilków i szczeniąt, Sowa i glify. Nieobejrzane w Studio.

- **Straż pól (2026-12-17, noc/straznicy, PLAN §14):** 3 strażnice na krawędzi pól (Kupiecki Trakt z miejscem Kamienia
  Mapy, droga do Wilczego Wąwozu, Wilczy Trakt), 9 strażników (posterunki + patrole chodzone po stronie klienta),
  alarm i odsyłanie potworów z pasa pól. Niesprawdzone w Studio. Brak: model wieży `world_field_tower_01` (stoi wieża
  zastępcza), własny plik rogu (pożycza róg bossa świata).

- **Jeden świat (2026-12-17, noc/jeden-swiat):** przełącznik `VaelOpenWorld` usunięty, otwarty świat jest jedyną
  wersją; niesprawdzone w Studio. Znane: 739 grup (do 3239 potworów) idzie przez budżet S6 (`Logic/MonsterBudget`,
  najbliższe graczom pierwsze, limit 700; koszt AI na potwora do zmierzenia `/monsters` w Studio); `wagon.error.closed`
  i okno `AreaPicker` (zostaje dla `/portalpick`) bez użycia w grze; generatory terenu dalej mają parametr `on`
  (domyślnie prawda) do sprzątnięcia po scaleniu noc/laki-dookola.

- **Expowiska Łąk jako dom potworów (świat, 2026-12-17):** sceny 9 expowisk (`MeadowsGen/Grounds`), watahy
  chodzące pętlą, zasadzki przy trakcie, obozy i gęstsze grupy (`Data/MeadowsGrounds`, `Logic/GroundSpawns`). Od
  2026-12-17 w grze (jeden świat); niesprawdzone w Studio (marsz watahy, zasięg zasadzki, wygląd scen). Brak: króliki wyskakujące
  z nor, kruki zrywające się stadem, młode niedźwiedzia, zadanie uwolnienia jeńca; reszta krain (Bór, Pustkowia,
  Szczyty) w swoich wątkach.
- **Expowiska Pustkowi jako domy potworów (2026-12-17):** `Logic/AshenGen/Grounds` (domy i scenografia),
  `Logic/AshenPatrol` (stada i patrole), `Data/Areas/ashen` `packs`. Od 2026-12-17 w grze; poza Studio niesprawdzone
  (skala rekwizytów, patrole wywern i bazyliszków na trasach, czas wyliczenia tras przy starcie serwera ~1 s).

- **Wozy na posterunkach (świat S2, 2026-12-17):** `Data/Outposts` (5 posterunków), zadania „Oczyść szlak
  wozu” (`Data/Quests/Wagon`), `WagonService` + remote `WagonRide`, prosta lista `WagonWindow` i zaciemnienie 3 s
  (`WagonController`). Od 2026-12-17 w grze (jeden świat); poza Studio niesprawdzone. Brak: okno wozu i ikony na mapie
  (wątek mapy), model wozu (zastępczy `QuestWagon` bez kolizji), zadania wozu dalej poza budżetem questów (do decyzji).

- **Światła przy postaci i 2 aury (postac R08, R09, 2026-12-23):** w kodzie i w sprzedaży od razu Błędne Ogniki; Latarnia,
  Wieniec Świec, Srebrny Nów i Sfera pojawią się same po imporcie modeli (`tools/studio/import_lights.luau`), wtedy w
  `Data/Cosmetics` `weekly = true` zamiast `wiki = false` i `npm run data`. Czekają na wgranie: `foil`, `foilOne`, `shadowBody`,
  `shadowRim` (puste ID w `Data/VfxTextures`, gra rysuje zapas; obie `shadow*` wpisać razem) i ikona Złotej Aury. Brak: ikon
  5 świateł (glif) i nowej ikony Aury Cienia (stara pokazuje dawny dym). Nieobejrzane w Studio: bloom na Neon, poświaty
  BillboardGui i ich kolejność z przezroczystymi bryłami, ogony `Trail`, siła PointLight, ruch w biegu i na wierzchowcu,
  limit 2 świateł, telefon, garderoba; strona fioletowego brzegu (`SIDE`) i `ZOffset` wstęg w `Util/RibbonLook`.
- **Awans, 16 scen (postac R14, 2026-12-24):** w kodzie; do wgrania 25 tekstur, `lu_crystal.fbx` i 15 ikon (`garderoba/do_importu/R16-obrazy`), do
  tego czasu zapas albo stary efekt. Nieobejrzane w Studio: góra i dół zorzy na wiązce, bloom, ostre promienie z wiązek, jasność miecza.
- **6 śladów z własnym kształtem (postac R14, 2026-12-24):** w kodzie; do wgrania 14 tekstur i 6 ikon (`garderoba/do_importu/R16-obrazy`), do tego
  czasu stary ślad. Zawieja w przeróbce (jej `snow*` bez ID). Nieobejrzane w Studio: jasny brzeg zorzy na dole (`BEAM_TOP`, `TOP_END` w
  `Vfx/TrailFx`), migotanie na zboczu, szwy pasów, kwiaty i zjawy głową do góry, bloom.
- **Dopasowanie efektów broni (postac, 2026-12-25):** nieobejrzane w Studio na modelach z kuźni: rant tarczy, cząstki na rancie i kuli, wstęgi 7 zwykłych
  efektów z jasną linią, bloom. Wstęga efektów z bryłami na sztylecie dalej przechodzi przy hełmie. Sztyletu i krótkiego miecza nie ma jeszcze wśród broni.
- **14 strojów z nagród na ciele B (K03, 2026-12-26):** w kodzie; paczka `garderoba/do_importu/K03-stroje-nagrody` jest w Studio, nieobejrzana w grze.
- **Kobiecy krój 3 nagród (K04, 2026-12-27):** w kodzie i w Studio, nieobejrzany w grze.
- **Stroje z Grimroka i Vaelgratha (K05, 2026-12-27):** 8 strojów w kodzie, czekają na import `kb_nag_wodz_*`, `kb_nag_smok_*` i arkusz `ui_shop_15` (do tego czasu zestaw klasy i zastępcze kafelki). W grze nieobejrzane; po imporcie dopisać id arkusza i odcisk w `tests/uiart.spec`.
- **Popiół Azgora i lew Azgora (R26, 2026-12-27):** w kodzie i w Studio (zapis 949), nieobejrzane w galopie. Lew wgrany drugą drogą (`mount_azgor_wagi.glb`, wagi piersi przybliżone). Przed publikacją usunąć `ServerStorage.KopiaLwa`; zrzucić od nowa `art/mounts/dump/mount_azgor.txt`.
  Kafelki pokazują stare obrazy (trzeba nowego arkusza `<id>_b`). Fryzury przy ozdobach dobrane z pomiaru, nieobejrzane w Studio.
- **Stroje męskie i kobiece (postac, 2026-12-25):** kod w grze, wyłączony (`Config.SexSwitch` = false), do czasu kobiecych strojów i ich modeli.
- **Podpisy 6 efektów broni (postac, 2026-12-24):** w kodzie; do importu 6 plików `wfx_*.glb` (`garderoba/do_importu/efekty-broni`),
  do wgrania `mist.png` (puste ID w `Data/VfxTextures`, zapas `dust`) i ikony w `ui_shop_11.png` (`R16-obrazy`). Do tego czasu stary wygląd.
  Nieobejrzane w Studio: obwódka `edge` i wielkość brył na prawdziwych modelach broni, bloom, kierunki wstęg, telefon.
- Poświaty na ziemi wszystkich aur (`CosmeticStyles.FEET` = -2,85) wiszą ok. 0,3 studa nad podeszwami ciała B (-3,22).
- **Ciało B i 4 stroje (postac R02, 2026-12-16):** wgrane i obejrzane w Studio (R02); poprawka
  `do_wgrania/postac-R02-poprawka` (3 warstwy: peleryny obu Strażników i kołczan, `POPRAWKA.txt`) czeka na wgranie.
  Klatki zewnętrzne pozostałych warstw nie obejmują wszystkich punktów (`raport.json`: do 0,1–0,28 studa, najwięcej
  naramiennik Strażnika Bramy 438 i wierzch Kapłana 209; ich przebudowa = ponowny import wszystkich 30 warstw);
  łańcuch klatek R02 przepuszcza punkty krocza za płaszczyznę środka (`lclib.fit_outer` bez `leg_sides`, poprawione
  tylko dla luźnych warstw, ta sama przebudowa); peleryny Strażników bez pochylania w ruchu; brak ikon garderoby dla 4
  strojów (emoji).

- **4 stroje R03 na ciele B (postac R03, 2026-12-16):** Rycerz Zmierzchu, Mag Szronu, Zakon Lampy, Łowca Nocy w kodzie;
  paczka `do_wgrania/postac-R03` (`LISTA.md`) wgrana przez właściciela (2026-12-16, „wszystko się zaimportowało”). Nieobejrzane
  w Studio: kołysanie latarni i końców chusty (`ClothController`), pozycje świateł, dopasowanie warstw. Peleryny bez
  pochylania (warstwowe); końce chusty Łowcy mogą wchodzić w długie fryzury z tyłu (bez ukrywania włosów); chusta nie
  jest osobnym elementem garderoby; brak ikon garderoby (emoji).

- **4 stroje R04 na ciele B (postac R04, 2026-12-16):** Najemnik Północy, Popielny Arcymag, Wyrocznia, Wydmowy Biegacz
  w kodzie; paczka `do_wgrania/postac-R04` (`LISTA.md`, import po jednym stroju) czeka na wgranie. Nieobejrzane w
  Studio: koniec zawoju (`swing` na głowie), maska Arcymaga a grzywki (włosy nie są
  chowane, od R05 `hood`), Neon kamienia księgi na udzie (księga w warstwie idzie w 61% z udem). Welony Wyroczni bez łańcucha kości
  (jedna płyta z tułowiem jak peleryny); buty Najemnika 8 punktów poza klatką (między łydkami i podeszwa, do 0,137).
  Poprawka najemnik-fix (2026-12-22): łeb wilka z uszami wrócił do warstwy płaszcza (w grze odstawał od kołnierza);
  paczka `do_wgrania/najemnik-fix` (płaszcz jako Layered + `kb_najemnik_polnocy`) czeka na wgranie, do tego czasu
  w grze bez łba wilka.

- **Ikony i mapy świecenia Garderoby (2026-12-26):** `ui_shop_12.png` i 4 mapy (latarnie, Smok Burzy, Obsydianowy Smok, Całun) wgrane i podpięte. Do obejrzenia w grze.
- **Zbroje konia i lwa, nowy Duszek (postac R17, 2026-12-24):** w kodzie i w Studio (`garderoba/do_importu/R17-zbroje-duszek`). Nieobejrzane w grze: strzemiona w galopie, żagle lwa a szeroka peleryna, ruch strzępów Duszka.
- **Złoty Gryf, Kupiecki juk, ślady bez kwadratów (postac R18, 2026-12-24):** w kodzie i w Studio (`garderoba/do_importu/R18-gryf-kupiec`). Nieobejrzane w grze: strzemiona gryfa w galopie, światło latarni, pierwsze założenie śladu, aury i efektu broni w nowej sesji (bez kwadratów), pierwszy awans, jasny brzeg śladu Zorzy na dole (`TOP_END` w `Vfx/TrailFx`).
- **Barwy Łąk, Grzywa Słońca, Gryf Niebios (postac R19, 2026-12-25):** w kodzie i w Studio (`garderoba/do_importu/R19-laki-slonce-niebo`). Nieobejrzane w grze: strzemiona w galopie, kosze i zioła konia, tarcza promieni lwa, proporce gryfa, sierść pod naramiennikiem gryfa.
- **Lew Wojenny, Dziki Gryf, Kościany Warg (postac R20, 2026-12-25):** w kodzie i w Studio (`garderoba/do_importu/R20-lew-gryf-warg`). Nieobejrzane w grze: strzemiona w galopie, czy chorągwie lwa nie migoczą z daleka (dwie strony sukna 0,022 studa od siebie), poroże gryfa, żebra warga.
- **Warg Najeźdźcy, Mroźny Warg, Cienisty Warg (postac R21, 2026-12-25):** w kodzie i w Studio (`garderoba/do_importu/R21-wargi`). Nieobejrzane w grze: czy import sam ustawia maskę świecenia run Cienistego Warga (`EmissiveMaskContent`), strzemiona w galopie, lód i księżyc a peleryny.
- **Szronowy Smok, Rząd Smoczego Jeźdźca, Obsydianowy Smok, Całun Morvane, Śnieżny Lis, Żaba (postac R25, 2026-12-26):** w kodzie i w Studio (`garderoba/do_importu/R25-smoki-calun-lis-zaba`). Nieobejrzane w grze: maska świecenia Całunu (`EmissiveMaskContent`), szron za siodłem, peleryny a zad smoka, strzemiona w galopie, siad Śnieżnego Lisa, skok Żaby.
- **Smok Burzy, Rząd Pierwszej Wiosny, Ogar, Sowa (postac R24, 2026-12-26):** w kodzie i w Studio (`garderoba/do_importu/R24-smok-wiosna-ogar-sowa`). Nieobejrzane w grze: maska świecenia błyskawicy (`EmissiveMaskContent`), iskry między piorunochronami, peleryny a zad smoka, strzemiona w galopie, uszy Ogara w biegu.
- **Rząd Gladiatora, Czaprak straży latarń, Lisek, Kotek (postac R23, 2026-12-26):** w kodzie i w Studio (`garderoba/do_importu/R23-zbroje-zwierzaki`). Nieobejrzane w grze: maska świecenia latarń (`EmissiveMaskContent`), strzemiona w galopie, latarnie a peleryny, siad i ruch Kotka. Popielata maść Czapraka nie działa (`Mounts.coatTint` tylko przyciemnia).
- **Nowy Smoczek (postac R15, 2026-12-24):** w kodzie, model `pet_drake` czeka na import (`R15-zwierzaki`); do tego czasu stary Smoczek bez zmian,
  bez dymka. Ikona w sklepie nadal stara. Nieobejrzane w Studio: dymek w świecie i w podglądzie, powieki, skrzydła w ciasnych miejscach.
- **Gwiezdna Suknia na ciele B (postac R15, 2026-12-24):** 600, w kodzie; paczka `garderoba/do_importu/R15-stroje` czeka na wgranie, razem z
  ikonami całego `ui_shop_10.png`. Do tego czasu stary wygląd. Nieobejrzane w Studio: tren a noga w biegu i na schodach w dół, przedni panel a
  kolana, kostur a tren w biegu, siodło.
- **2 stare stroje na ciele B (postac R14, 2026-12-23):** Władca Nocy (600) i Wędrowiec Zmierzchu (500) w kodzie; paczka
  `garderoba/do_importu/R14-stroje` czeka na wgranie, ikony w `ui_shop_10.png` (bez id). Do tego czasu stary wygląd. Nieobejrzane w Studio:
  dół peleryny Władcy a broń w biegu, kucyk i warkocz przy kołnierzu, końce pasa Wędrowca a kostur w biegu, kucyk na macie.
- **3 stare stroje na ciele B (postac R13, 2026-12-23):** Druid Jesieni, Cień i Hrabia (po 500) w kodzie; paczka
  `garderoba/do_importu/R13-stroje` czeka na wgranie, ikony w `ui_shop_10.png` (bez id). Do tego czasu stary wygląd. Nieobejrzane w Studio:
  końce szala Cienia a broń w biegu, luźne końce owijek poza klatką (do 0,22), dół szaty Druida (do 0,08), poły Hrabiego w biegu.
- **3 kolejne stare stroje na ciele B (postac R12, 2026-12-23):** Wilcza Skóra (500), Czarnoksiężnik i Gwiezdny Mag (600) w kodzie;
  paczka `garderoba/do_importu/R12-stroje` czeka na wgranie, ikony w `ui_shop_10.png` (bez id, do wgrania z następnymi strojami; do tego czasu stare obrazy).
  Nieobejrzane w Studio: ogon wilka w biegu (buja tylko przód-tył) a futro buta, pióra Czarnoksiężnika przy krawędzi klatki, długie włosy
  a ciernie, włosy pod rondem Gwiezdnego Maga.
- **3 stare stroje przerobione na ciało B (postac R11, 2026-12-23):** Pan Chorągwi, Pogromca, Straż Świtu (po 600) w kodzie; paczka
  `garderoba/do_importu/R11-stroje` czeka na wgranie (arkusz ikon `ui_shop_09.png` już jest), do tego czasu stary wygląd.
  Nieobejrzane w Studio: ruch chorągwi i jej wysokość a tabliczka z imieniem, włosy pod rondem Pogromcy, rogi jego kołnierza przy
  obrocie głowy, skrzydła a szerokie fryzury.
- **4 podstawowe stroje klas na ciele B (postac R10, 2026-12-23):** Rekrut Straży, Adept, Nowicjusz, Gajowy w kodzie; paczka
  `garderoba/do_importu/R10-stroje-klas` czeka na wgranie (arkusz ikon `ui_shop_08.png` już jest), do tego czasu stare stroje klas.
  Nieobejrzane w Studio: wszystko, najpierw kreator (pokaz ataku), suwaki budowy, koniec szarfy Adepta w biegu, prawa ręka Gajowego
  a strzały w klipie biegu i w `falconDive` (dotyka powyżej 55 stopni), koszt klatki przy wielu graczach (każda postać ma teraz 6–8 warstw).
- **4 wspólne stroje R06 na ciele B (postac R06, 2026-12-23):** Mieszczanin, Szlachcic, Wędrowiec, Zimowe Święto w
  kodzie; paczka `garderoba/do_importu/R06-stroje` i arkusz ikon `ui_shop_07.png` czekają na wgranie. Nieobejrzane w Studio:
  bufy i kołnierz Szlachcica a długie fryzury, długa broń na plecach a tuba Wędrowca, buty Mieszczanina i Szlachcica
  (3–7 punktów poza klatką, do 0,25), Neony girlandy przy suwakach. Brak: barwienia (maski gotowe w rundzie), sezonowość.

- **8 kobiecych strojów (K02, 2026-12-26):** w kodzie i w Studio, razem z ikonami; nieobejrzane w grze.
- **4 stroje R05 na ciele B (postac R05, 2026-12-17):** Żelazny Lord, Uczeń Akademii, Tropiciel, Pielgrzym
  w kodzie; paczka `do_wgrania/postac-R05` (`LISTA.md`, import po jednym stroju) czeka na wgranie. Nieobejrzane w
  Studio: kołysanie ogona kaptura Pielgrzyma (łańcuch HoodTail+HoodTailEnd jako jedna część, bez zgięcia w węźle),
  kolce Lorda w warstwach. Hełm Lorda nie jest osobnym elementem garderoby (WPISY chciały zdejmowany); buty Ucznia 24
  punkty poza klatką (do 0,216); nazwy „Tropiciel” i „Pielgrzym” powtarzają się ze starymi strojami S132; brak ikon
  garderoby (emoji). Poprawki Studio w danych: Neon Maga Szronu nasycony, maska Arcymaga chowa włosy.

- **HUD R02 (przebudowa HUD i okien, 2026-12-16):** całość nieobejrzana w Studio / emulatorze telefonu (portret i cel PC w lewym
  górnym rogu od 2026-12-16, „Układ HUD”, łuki i skok telefonu ze strażnikiem skoku Robloxa, dymek po przytrzymaniu, tarcze zegara na okrągłych
  przyciskach, kule mikstur, ekran śmierci, czat, ramki rysowane kodem). Atlasy czekają na wgranie przez właściciela
  (`art/ui/ui_hudicons_01/02.png`, `ui_hudframes_01.png`, `ui_hudfx_01.png`, `single/loading__brama.jpg`), potem id w
  `Data/UiArtSheets` (wiersze `""`); id bramy do `src/first/Gate/Data.luau` `BACKDROP` (ReplicatedFirst nie czyta
  Shared). Tablet bez zmian (łuki tabletu i skok gry na tablecie czekają). Serwer publikuje i `EffectFrom` (R02), i
  `EffectBy` (walka-C, już nieczytany przez klienta) — do usunięcia jednego.

- **Drzewka 2.0 Mag (2026-12-15, gałąź `zespol/drzewka/mag-int`, nie na `main`):** Mag na `MageTree`, ale model balansu
  (`tests/Balance`, `SkillModel`, fixture 1–20) zna tylko stare ścieżki Maga: baza klasy kupuje rzędy 1–2 każdego
  kierunku, nowe haki niewycenione, pasma T-SK4 / S147 / regiony poza zakresem (ok. 95 testów balansu). Czeka na sesję
  balansu. Silnik: `bridgeMax`, polish + choice, most niekupowalny dla właściciela. Okno K bez przycisku „Wybierz”
  (Mag: `firstPoint`); wiki planer v3 nie rysuje drzewa 2.0 (eksport działa).
- **Wojownik, drzewko 2.0 (wariant A, 2026-12-15):** 55 węzłów `soon` czeka na haki (lista i opis działania:
  `art/zespol/drzewka/wojownik/BRAKI-HAKOW.md`); do tego czasu dają nic, okno pisze „Wkrótce”. Cele 21–100 Wojownika w
  raporcie (`drzewka-2.0`), `S134.grimrok.skills2` (1–20) w raporcie dla właściciela (Zew Krwi). Okno K jeszcze nie czyta
  `PathView.tree`; ikony Pojedynku w BRAKI-GRAFIK A8.
- **Kuźnia pod Górą i koszary (2026-12-16):** modele czekają na wgranie przez właściciela (`do_wgrania/miasto-R02`);
  nieobejrzane w Studio (oś i skala po Import 3D, kolory z danych, kolizja schodów i placu, chowanie dachu kuźni,
  światła). Bez modelu stoją stare budynki generatora; rojo sourcemap i luau-lsp nie uruchomione.
- **Miasto R06, układ B (2026-12-16):** plan „Miasto Dwóch Brzegów” w kodzie (mur 711 tys. st², mapa 1200); nieobejrzany
  w Studio (czas budowy terenu, liczba części na starcie wobec `maxParts` 8800, wysokości przyczółków mostów). Pięć mostów
  z Blendera wpiętych (`Data/Town/BridgeModels`, `TownModels.placeBridges`), czekają na wgranie
  (`do_wgrania/miasto-R06`); do tego czasu mosty generatora; nieobejrzane w Studio (oś po Import 3D, kolizja pomostu
  i ścian liczona z siatek, latarnie nocą, kręcenie koła Młyńskiego, łączna liczba części kolizji ok. 1550); portale nadal w 4 bramach. Domknięcia R06:
  targ na Wyspie (20 kramów jodełką, 14 propów), koło wodne Kuźni (części generatora, nie model), miejsca Kamienia
  Mapy (targ, Wysoki Brzeg, mosty, Staw Maga) nieobejrzane w Studio (kąty i kotwice modeli kramów, kręcenie koła,
  lądowania). Malowany obrazek mapy miasta stary (odrzucany, okno rysuje szkic); nowy obrazek = nowy zrzut i import
  (`wiki/public/img/maps/city.svg` ma już kadr 1200).
  Poprawki po przeglądzie Studio (2026-12-16): powłoka miasta ok. 8050 części (było 9205, cel ≤ 8200 bez mostów),
  153 latarnie, szyldy z boku schodów, Selma na podeście, skała Maga, bruk Rynku; nieobejrzane ponownie w Studio
  (Sukiennice podniesione `raise`, nowe mury oporowe przy Lecznicy i Domu Kompanii, młynówka Kuźni, kępy z kitu).
- **Miasto R03 (2026-12-16):** karczma, Dom Alchemików, strzelnica, Iglica, Krąg Ćwiczebny, Ogród Świtu, lecznica
  i Stół Wojenny czekają na wgranie (`do_wgrania/miasto-R03`); nieobejrzane w Studio (kolizja liczona z siatek,
  NPC na podłogach, chowanie `dach_*` w karczmie i u alchemików, światła). Kit R03 (latarnia uliczna, 4 świerki, odcinek muru, baszta, barbakan) wpięty w `Data/Kit`, też czeka
  na wgranie; niewpięte: słupek i latarnia ścienna, odcinek schodkowy, wieża czworoboczna, rampa (brak gniazd w
  generatorze), brama dalej 34 w planie (model 1:1 wystaje 3 za wieże generatora).

- **Elity (audyt 2026-12-15):** pierścień i iskry pod elitą, gwiazdki na minimapie, „Więcej ›” w ramce celu, baner Elity
  II i przywódcy stad w łowiskach nieobejrzane w Studio Play (wielkość pierścienia na modelach Tripo, liczba przywódców
  na mapie, łowy przy przywódcy). Bez portretu Elity II na karcie mapy i bez ruchu Elity II zależnego od rodziny.

- **Skrzynia bossa lochu (2026-12-15, audyt lochy-R01):** nieobejrzana w Studio Play (przytrzymanie E, szpara, scena
  otwarcia, pierścień skrzyń w drużynie); `ui.loot.mythic` bez dźwięku (gra dźwięk legendy); 16 nazwanych legend bez
  własnych modeli i ikon (wygląd typu); słup legendy/mityka widzi tylko właściciel skrzyni.
- **Łowienie, żywe łowiska (2026-12-15):** nieobejrzane w Studio Play (okno Mistrza Wędkarskiego, kolor wędki, ławica); karta połowu, Atlas Ryb i zamówienia (2026-12-16) też nieobejrzane.
  Brak: znacznik ławicy na mapie i minimapie, łowiska na Wybrzeżu Mgieł (wątek świata), modele 4 nowych wędek i ikony
  znalezisk (na razie aliasy).

- **Pety A (2026-12-15):** bez atutów poz. 15 / 30, pet bez prawdziwego HP (nie obrywa, nie wycofuje się), Żaba
  za 20 wygranych pojedynków zamiast questu bagiennego (DECYZJE). Nieobejrzane w Studio Play.
- **Zbieranie (2026-12-15, audyt R01 P1–P3):** węzły osobiste, błysk i obrys, kilof z części i pozy zbierania
  nieobejrzane w Studio Play (kąty kilofa, przyklęk, wielkość błysku). Mapa świata nadal pokazuje wyczerpane węzły jak
  pełne (minimapa już szarzy); P4–P8 audytu czekają.
- **Przełącznik awatar Roblox / strój z gry (2026-12-11):** nieobejrzany w Studio Play (awatar z własnym ciałem i
  ubraniem, przyciski w garderobie, wyłączone suwaki ciała).
- **/film (2026-12-10):** kamera do nagrań promocyjnych (`Data/FilmShots`, `FilmController`) nieuruchomiona w Roblox
  Player; ścieżki ujęć z dubli Studio, jazda konna mogła utknąć po ~5 s (ujęcie skrócone do 6 s). `/film crew` po
  poprawkach 2026-12-11 (dystans, leczenie, lądowanie wokół bossa) nieuruchomiony.
  `/film actors` (2026-12-15, aktorzy sterowani przez serwer) nieuruchomiony: chodzenie figur, broń w dłoni, efekty
  `Preview` na bossie, emotki rzędu.
  Sceny `/film 1`-`/film 20` (2026-12-30, `Data/FilmScenes`) nieoglądane po przestawieniu: kadry, chód i jazda figur, start bossów,
  powrót postaci, płynność przy tłumie. Zasłoniętą kamerę zgłasza ostrzeżenie w konsoli klienta.
- **Zasięg do ciała celu (2026-12-11):** umiejętności na cel, wiązki i obszarówki liczą do ciała (wielkie bossy):
  nieobejrzane w Studio Play (wojownik przy nogach Hrimvalda, stożek łowcy, linia przez Vaelgratha).
- **Pierwsza godzina (2026-12-10):** złota strzałka po samouczku, „Fabuła od poz. X”, okno NPC wraca po przyjęciu /
  oddaniu, prezenty za poziomy 2–10: nieobejrzane w Studio Play (zwłaszcza powrót okna po przerywniku „Przybycie”).
- **Poprawki UI 2026-12-09 (ucinanie, znaki, pasek HUD w dwóch rzędach, nagrody areny, podpowiedź przedmiotu):**
  nieobejrzane w Studio Play (zawijanie chipów nagród areny `UIListLayout.Wraps`, drugi rząd ikon obok minimapy,
  widok Alt podpowiedzi).
- **Okna NPC na środku, `UI/TextMeasure`, wspólny sklep `Components/VendorShop` (2026-12-09 wieczór):** nieobejrzane w
  Studio Play (przesuw usługi ze środka, tytuły po wczytaniu czcionki, sześć sklepów na PC i telefonie).
- **Mapa M (2026-12-09):** przeciąganie po drewnianym oknie, zwinięte legenda i filtry oraz nowe znaki (◆ 💎 💰 👑
  🏦 🚩, rysowana lupa) nieobejrzane w Studio Play.
- **Drewniane okna i księga statystyk (2026-12-09):** nieobejrzane w Studio Play (kontrast, ucinanie, telefon).
  Osiągnięcia wstrzymane (`Config.Achievements.paused`) do przebudowy mechanizmu przez właściciela; stare klucze
  `ach.*` okna zostały w Locale.
- **Ruchy i efekty umiejętności (2026-12-23):** wszystkie 113 mają nowy ruch (`Data/SkillKeys`), własny efekt
  (`Data/SkillFx/<id>` + `Vfx/SkillFx/<id>`), dźwięk i siłę uderzenia; obejrzane tylko na filmie z chmury (`tools/vfx/film`),
  nie w Studio. Do obejrzenia: kierunek poszarpanych końców wiązek (`shadowBody`), jasność przy bloomie, ptak Łowcy, ściana
  Zamieci, liczba części na telefonie (`arrowRain`, `snarefield`, `holyChains`, `netShot`), dobór dźwięków.
- **Łup z Blendera (2026-12-09):** kod gotowy (`Vfx/LootModel`), `loot_pouch` i `loot_chest` zaimportowane do `Assets.Loot`
  (2026-12-09, razem z nowym `ClassLooks.kit_parts` i `FaceLooks.face_kit` z fryzurami). Pozy broni na ziemi, wejście i światła nieobejrzane w Play.
- **Malowana mapa świata (2026-12-26):** w grze; niesprawdzone: tabliczki i ramki expowisk z 2026-12-29 w Studio, przybliżanie dwoma palcami na telefonie, ikona jaskini po
  wejściu, krótkie przycięcie przy otwieraniu (laptop do 0,2–0,3 s). Obraz sprzed zmian terenu Łąk z 25.12 (gaje, kanion).
  Twierdze na obrazie wyglądają jak pomniejszone modele (krytyk 82/100).
- **Rzeźba mapy w oknie M (2026-12-08):** `Logic/MapRelief` + `UI/MapReliefState` zastępują stare malowane mapy Łąk,
  Boru, Pustkowi i Szczytów (obejrzane w Studio Play: Łąki i Szczyty, okno M i minimapa, pierwszy obraz po ~9 s);
  niesprawdzone w opublikowanej grze (EditableImage na telefonie). Wiki (2026-12-09) kładzie tę samą rzeźbę pod mapy
  krain (`<mapa>-relief.webp`, `npm run data`).
- **Kreator wyglądu: modele twarzy z Blendera (2026-12-08):** kod gotowy (`Data/FaceKit`, `AvatarBuild.kitFace`),
  `art/face/face_kit.glb` z fryzurami zaimportowany 2026-12-09 do `Assets.FaceLooks.face_kit`; nieobejrzany w Play. 15 obrazków `art/face` wgranych (brwi, malunki). Kształt
  głowy zmierzony w Studio (walec z zaokrągleniem ok. 0,3, jak w `headgeo.py`). Do ustawienia w Studio
  `BodyLooks.faceLayout` (wysokość oczu i ust każdej twarzy, `brows = false` dla twarzy z własnymi brwiami). Typ ciała
  na figurze blokowej i podglądy kształtu nieobejrzane.
- **Pety ze szkieletem (2026-12-11):** 8 GLB zaimportowane wieczorem i przeniesione do `Assets.Pets` przez MCP (stare
  sztywne w `ServerStorage._StareImporty.pety_sztywne`); miejsce czeka na Ctrl+S właściciela. Nieobejrzane w Studio
  Play: wielkość w grze, ruch kości (siad, lot, skoki), garderoba (model w pozie spoczynkowej), światło ognika.
- **Stroje warstwowe (2026-12-11):** 10 warstw `lc_*` w `Assets.Layered` (zaimportowane, rozłożone 2026-12-12; miejsce
  czeka na Ctrl+S właściciela): mag, kapłan i łowca noszą szaty warstwowe. Nieobejrzane w Studio Play: klatki ciała na
  żywej postaci (porównać `WrapTarget` z `BlockyCharacter`), własne wagi przy chodzeniu, suwaki ciała, części zestawu
  nad szatą. Podglądy w oknach i posągi pokazują sztywny zestaw. 2026-12-13: warstwy i kopie `lr_*` dwustronne
  (`DoubleSided`, ustawione przez MCP; miejsce czeka na Ctrl+S właściciela).
- **Stroje z arkusza (2026-12-12):** 40 strojów w garderobie (12 modeli `kit_lc_*`, każda klasa); 12 zestawów w
  `Assets.ClassLooks` i 60 warstw w `Assets.Layered` zaimportowane i rozłożone (komplet sprawdzony przez MCP: 15/15
  wyglądów, klatki warstw w łańcuchu). Nieobejrzane w Studio Play: kołysanie peleryn, pół fraka i tabardów, hełm
  i kaptur na głowie, naramienniki przy ruchach rąk, kolory wariantów. 2026-12-12 peleryny (właściciel: „tektura na
  plecach”): poprawka w kodzie (`ClassKits.Sway.face`, `ClothSway.hang`) i nowe GLB 6 zestawów z peleryną (fałdy, góra
  osobno, mniejsze naramienniki płytowej i mrocznej) zaimportowane i przeniesione do `Assets.ClassLooks` przez MCP
  (stare w `ServerStorage._StareImporty`); miejsce czeka na Ctrl+S właściciela.
- **Aury efektów i żywy ruch (2026-12-07):** `StatusAuraController` i warstwa `CharacterLife` nieobejrzane w Play
  (kierunek przechyłu w zakręcie, postawy broni, wielkość aur na dużych potworach).
- **Stroje klas z Blendera (2026-12-07):** kod gotowy (`kit` w `ClassLooks`), modele `kit_warrior|mage|cleric|hunter`
  czekają na import GLB do `ReplicatedStorage.Assets.ClassLooks`; do tego czasu postaci noszą stare stroje.
- **Efekty umiejętności z Blendera (2026-12-07):** kod gotowy (`Vfx/MeshFx`, `Data/VfxMeshes`), 16 siatek `fx_*` czeka
  na import do `ReplicatedStorage.Assets.Vfx`; do tego czasu efekty mają stary wygląd. Nieobejrzane w Studio.
- **Pasek HUD z przypinaniem (2026-12-07):** kod gotowy (`Logic/HudBar`, „⋯” z listą, PPM / przytrzymanie);
  nieobejrzane w Studio (lista na PC i telefonie, przytrzymanie na dotyku).
- **Plan UI 2026-11-10, pakiet A (HUD):** elementy HUD na PC i tablecie w strefach `Logic/HudZones` (linia rzucania
  wspólna z nazwą puli, „Auto” na prawo, 9 efektów i „+N”, panel areny w paśmie celu, cel pod paskiem bossa lochu, czat
  skrócony pod miejscem kwestii NPC), kolumna bez wychodzenia za podłogę (zwijanie do nagłówka, „+N” z listą,
  `Hud/StackChip`), nagłówki `Hud/PanelHeader` ze zwijaniem na koncie (`Data/Folds/Hud`), siatka telefonu
  (`Logic/PhoneHud`: jeden „Auto”, stos nad strefą kciuka, strefa M, „⋯”, PvP z odliczaniem w środku, kafelki drużyny),
  karta samouczka obok elementu (`Logic/TutorialTile`), przesunięte panele poza zastrzeżonymi miejscami, czerwony błysk
  pod oknami, teksty A w limitach `Logic/TextCaps` (lista A w `tests/fixtures/textcaps` pusta: dymek PvP w jednej linii
  z zasadami w szczegółach, krótsze dymki „Auto”, Łowów i mikstur, przyciski ekranu śmierci, „Questy” w tropicielu i
  samouczku), po przeglądzie kolumna bez pętli Fusion (`tests/FusionGraph`, `hudslots.spec`), stos telefonu o
  szerokości 210 z listą „+N” na ekranie, panel areny na PC w swoich 68 px, okienko „Auto” w swoim miejscu, wartość
  nagłówka tylko w zwiniętym panelu, cały licznik celu w tropicielu, przytrzymanie bez naciśnięcia na dotyku;
  nieobejrzane w Studio (kolumna z „+N” na niskim oknie, nagłówki i zwijanie paneli, okienko „Auto”, skrócony czat,
  panel areny i cel pod paskiem bossa, siatka telefonu na trzech telefonach, karta samouczka na telefonie, upuszczenie
  panelu na pasie wiadomości, szczegóły dymków PvP, Łowów i mikstur pod klawiszem i przy dłuższym przytrzymaniu, „[1]”
  i „[2]” na ekranie śmierci tylko z klawiaturą, dymki paska prowadzenia, pigułki kolejki areny i linii Inwazji,
  wydarzenie świata, które startuje w trakcie gry, i boss, który rośnie po starcie, panel wyniku i powrotu areny na
  PC, lista „+N” i zwinięty tropiciel na telefonie, licznik celu z nazwą skróconą w pikselach, przytrzymanie
  przełącznika PvP, Płaszcza, Łowów i Mikstur na dotyku, panel łowienia nad paskiem prowadzenia na telefonie). Z planu
  zostaje własny układ tabletu (listy `KNOWN` i `THIN` w `hudzones.spec`).
- **Plan UI 2026-11-10, pakiet F (fundament):** zasady `docs/UI-ZASADY.md`, limity tekstu na powierzchnię
  (`Logic/TextCaps`, listy „do skrócenia” pakietów A–E), domyślne zwinięcie na urządzenie (`Data/Folds`,
  `Section.state`), czyste API układu (`Logic/HudZones`, `WindowFrame`, `Popover`), tokeny `Theme` i zaślepka
  `WindowManager.Notice`; na ekranie bez zmian, gra czyta je dopiero z pakietami A–E (HUD, komunikaty, okna), więc nie
  ma tu nic do obejrzenia w Studio. Braki dzisiejszego kodu, które pokazały specy: 697 tekstów ponad limit swojej
  powierzchni albo z długim myślnikiem lub słowem sterowania (listy `tests/fixtures/textcaps`: A 57, B 194, C 6,
  D 237, E 203) i kolizje HUD na tabletach 1210–1280 szerokości i do 800 wysokości (pasmo celu i pasek bossa na strefach
  postaci i menu, przycisk celu dotyku w minimapie, pas wiadomości pod panelem areny i paskiem bossa niższy niż linia
  alarmu; listy `KNOWN` i `THIN` w `hudzones.spec` dla pakietu A).
- **Plan UI 2026-11-10, pakiet B (komunikaty):** jedna kolejka wszystkich komunikatów (`UI/Notify`,
  `Logic/NoticeQueue`), pas wiadomości 8 pod pasmem celu, karty z „Szczegóły” w prawym dolnym rogu PC, zaproszenia jako
  jedna linia z ✓, ✕ i paskiem czasu (`Components/Prompt`), ostrzeżenia bossów na linii alarmu, pasek bossa lochu w
  paśmie celu, na telefonie jeden komunikat naraz w strefie M; nieobejrzane w Studio (baner i dwa toasty pod ramką celu,
  komunikat nad oknem i pod jego paskiem tytułu, toasty obok karty samouczka, karta w rogu i jej pełny widok, arkusz na
  telefonie, „Więcej ▸” zaproszenia, gotowość przed bossem, linia alarmu w walce z bossem, pasek bossa lochu na
  telefonie (pasek 20 pod ramką celu: nazwa, życie, ⌛), czy sygnał walki nie wstrzymuje toastów za często; po tekstach:
  narysowane „i” na toaście i pełny widok po kliknięciu, 🌐 w czcionce banera, dwie linie przeciwnika w „Więcej ▸” oferty
  areny, linia prób dnia na karcie nagrody bossa; po przeglądzie: strefa M na telefonach z wcięciami, arkusz zaproszenia
  i karty pod paskiem Robloxa, obrysy komunikatów w powiększonej grupie, jedna zasłona odsłonięcia legendy, komunikat
  przy okienku potwierdzenia, propozycja meczu przy otwartym zaproszeniu do drużyny). Teksty pakietu B w limitach (lista
  `tests/fixtures/textcaps/B.luau` pusta): toast do 60, baner 56, alarm 28, bez rad i klawiszy, ogłoszenia z innych
  serwerów z 🌐, alarmy bossów bez imion, zaproszenia bez sekund, reszta za „i” toastu (`.info`). Po przeglądzie: alarm
  znika po swoim czasie, propozycja meczu areny idzie przed innymi zaproszeniami, okienka potwierdzenia są omijane,
  napisy pasa co najmniej Small.
- **Plan UI 2026-11-10, pakiet C (okna i komponenty):** ramka okna z `Logic/WindowFrame` (na dotyku pod paskiem
  Robloxa, na telefonie nagłówek 44 i ✕ 52×44, tytuł w jednej linii, przeciąganie pod paskiem), opcjonalne `Footer`,
  `Scroll` i `HeaderAction`, pary usługi i plecaka z `WindowFrame.pair`, przełącznik „Plecak” / „◂ <usługa>” na
  dotyku, modal z tytułem i ✕ w nagłówku, „Więcej ▸” i stopką, dymki z `Logic/Popover`, zakładki 44 przewijane w bok,
  przyciski w jednej linii, teksty pakietu w limitach (lista C w `tests/fixtures/textcaps` pusta; okno zmiany
  umiejętności i reset umiejętności z jedną krótką linią, reszta pod „Więcej ▸”); nieobejrzane w Studio (nagłówek i ✕
  telefonu pod paskiem Robloxa, przełącznik usługi i plecaka, odsuwanie usługi na PC, modal z długimi szczegółami na
  niskim ekranie, okno zmiany umiejętności u maga z dwoma akapitami pod „Więcej ▸”, strzałki zakładek dziennika,
  ramka wybranej zakładki nad rzędem, tooltip przedmiotu na dotyku pod nagłówkiem okna i jego panel szczegółów,
  przewijane (i), „…” na przyciskach). Okna przechodzą na stopkę, przewijanie, `ListRow` `Tall` i zakładki bez własnej
  wysokości z pakietami D i E; propozycja planu dla plecaka-towarzysza czeka na właściciela (DECYZJE).
- **Plan UI 2026-11-10, pakiet E (okna świata i społeczności, rozmowy, ustawienia; ostatni pakiet planu):** układ okien
  z `Logic/WorldLayout` (na telefonie 2–3 wiersze listy, na PC 5, przypięte „Graj” i przyciski rozmowy, koło emotek i
  panel łowienia poniżej paska Robloxa), strony rozmowy i linie questów u NPC do 140 znaków (dalej „Dalej ▸” albo (i)),
  powitania do 60 z (i), podpowiedzi pól do 20, lista „do skrócenia” E pusta, sekcje zapisane na koncie (dziennik, mapa,
  gildia, ustawienia, podium rankingów, regiony bestiariusza, łowy tablicy zleceń); po przeglądzie koło emotek i panel
  łowienia w bezpiecznym obszarze urządzenia, rankingi 900×720 (5 wierszy pod podium na PC, na telefonie odliczanie w
  tytule i „⚠ Tylko ten serwer” w stopce), zwinięty blok łowów z licznikami w nagłówku, przepustka z końcem sezonu w
  nagłówku telefonu, przyciski „Do kolejki”, cele questów bez klawiszy PC, oba zagrożenia portalu jedną linią; z
  częściami okna pakietu C okna dialogowe pakietu (loch, Krwawy Księżyc, nagroda dnia, Co nowego, „Dokąd?”, rozmowa z
  questem, nowy list, zakładanie gildii) z akcją w przypiętej stopce i przewijaną treścią („Wkrótce” tylko przewija),
  karta postaci z „Usuń” i „Graj” w jednym rzędzie stopki, dziennik 680 szerokości z sześcioma zakładkami całymi w
  1280×720, filtr klas rankingów na telefonie w pasku tytułu, wiersze list 48 i 64, toasty odblokowania i linia czatu
  gildii bez klawiszy PC (nieużywane `skills.toast.many` i `bp.toast.many` usunięte); po przeglądzie adopcji wpisy
  bestiariusza jedną linią na każdym urządzeniu, „Dokąd?” z `WorldLayout.areaPicker` (pod ostrzeżeniem 2 regiony na
  telefonie, 5 na PC), przyciski na dotyku co najmniej 44, toasty `unlock.*` do 60 znaków, nagroda dnia i Krwawy Księżyc
  bez powtórzonego tytułu; nieobejrzane w Studio (rankingi, przepustka, osiągnięcia z bestiariuszem i tablica zleceń na
  telefonie, rozmowa z NPC z najdłuższą linią i (i) linii questu u Brata Kaspara, karta wyboru postaci na telefonie,
  koło emotek na niskim ekranie, panel łowienia na telefonie, sekcje ustawień, gildii, dziennika i mapy, rankingi na PC
  z otwartym podium, wybór regionu bestiariusza na telefonie, koło emotek i panel łowienia na telefonie z wcięciem,
  przyciski kolejki areny, modal portalu z dwoma zagrożeniami, okna ze stopką na telefonie i na niskim ekranie PC,
  Krwawy Księżyc z miejscem gracza w stopce, nagroda dnia z linią postaci obok „Odbierz”, „Usuń” i „Graj” w jednym
  rzędzie karty postaci, zakładki dziennika w 1280×720, filtr rankingów w pasku tytułu telefonu, wiersze osiągnięć i
  bestiariusza jedną linią na telefonie, wpisy bestiariusza jedną linią na PC, „Dokąd?” na telefonie pod ostrzeżeniem,
  karta zlecenia z „Zamień” obok „Odbierz” na telefonie, przyciski 44 w drużynie, gildii, dzienniku i Party Finderze na
  dotyku, nagłówki nagrody dnia i Krwawego Księżyca).
- **Plan UI 2026-11-10, pakiet D (plecak, umiejętności, usługi, sklepy, tooltip przedmiotu), część kodowa:** okna z
  prostokąta treści (`Logic/GearLayout`) mierzonego bez animacji okna (`UI/ViewSize`), jedna linia na statystykę i
  cztery zwijane sekcje pochodnych, zwijane „Koszt i odnowienie” i „Przełomy”, jeden pasek arkusza umiejętności na
  telefonie, krótkie linie węzłów, na dotyku 44 px, skrócony tooltip przedmiotu, jedno miejsce na tekst w sklepach
  (DECYZJE, SESJE); etap przyjęcia po pakiecie C: główne przyciski kowala (na każdej zakładce), aukcji, alchemika,
  wyglądu i handlu w stopce okna, kolejka alchemika w wierszach `ListRow`, zakładki okien o wysokości paska `Tabs`,
  tooltip przedmiotu omija pasek akcji plecaka (`ItemTooltip.avoid`), okno zakupu z ceną raz, na przycisku, lista
  tytułów w wierszach z drugą linią, miary `GearLayout` z ramki okna i `Theme`; po przeglądzie (2026-11-11) w stopce
  powód szarego przycisku albo cena czynnego (Przemiana, Efekt, Wygląd kowala, okno wyglądu), ostrzeżenie handlu w
  stopce na dotyku, całe ramki stron handlu, zawijana linia stron aukcji, wiersze wytwarzania 58 px na niskiej liście,
  nazwy kolejki alchemika tekstem Small 17 w kolejce 300 px na PC i telefonie 932 px; nieobejrzane w Studio (arkusz
  umiejętności na telefonie pod paskiem Robloxa, w dolnym marginesie okna, otwieranie okna plecaka na telefonie,
  nagłówek kierunków z długimi nazwami, karty przełomów w panelu 326 px, środek kowadła na niskim telefonie, wiersz
  plecakarza w wąskim oknie, plecak 500 px na 667×375 i obok usługi, przyciski 44 px plecaka i statystyk, stopki kowala
  i aukcji na telefonie z przewijanym porównaniem, formularzem i filtrami nad nimi, kolejka alchemika w wierszach 64 px,
  obie strony handlu przewijane nad stopką na telefonie, podgląd wyglądu bez dolnego marginesu na 844×390, tooltip
  przedmiotu przy pasku akcji plecaka na telefonie, lista tytułów w wierszach 64 px, dwie linie powodu w stopce kowala
  na 667×375, cena i powód w stopce okna wyglądu, ostrzeżenie handlu w stopce telefonu, wiersze wytwarzania 58 px pod
  pełnym paskiem Robloxa, nazwy w kolejce alchemika 300 px na PC i 270 px na węższych telefonach).
- **Plan UI 2026-11-10, pakiet D, część tekstowa:** teksty plecaka, umiejętności, usług i sklepów w limitach
  (`docs/UI-ZASADY.md` §2), lista D w `tests/fixtures/textcaps` pusta (było 237): krótkie opisy umiejętności i węzłów do
  60 znaków, przełomy do 48 z liczbami, pytania potwierdzeń do 90 z resztą pod „Więcej ▸”, podpowiedzi bez nazw ruchów
  myszy, Smocza Waluta raz pełną nazwą i dalej ◆ (DECYZJE, SESJE); zakładka alchemika znów „Błogosławieństwa”, jak w
  sklepie areny (termin słownika ponad limit zakładki, `TextCaps.TERMS`, `docs/UI-ZASADY.md` §2); nieobejrzane w Studio
  (karty przełomów z nowymi tekstami w panelu 326 px i na telefonie, okno zakupu skrzyni łowów i sprzętu wędrowca z
  „Więcej ▸”, linia „Zwoje Przemiany: N” na kowadle pod nazwą przedmiotu, kafelek paczki startowej z samą liczbą przy
  ikonie waluty, pasek zakładek alchemika z „Błogosławieństwa” na telefonie (mniejszy tekst zakładek), zakładki
  garderoby z krótszymi nazwami, pytanie zakupu barwnika i tytułu z nazwą w cudzysłowie).
- **Głowy potworów bez kości (2026-11-10, ANIM-WZORCE §6.5):** kość głowy dodawana w EditableMesh 11 modelom bez kości
  (`client/Anim/MeshHead`, `Logic/NeckBend`, `Logic/HeadGaze`, `Data/RigidRigs.gaze`, `tests/neckbend.spec`,
  `tests/headgaze.spec`); nieobejrzane w Studio (czy silnik przyjmie kości na siatce bez skóry, czy wygląd nie przesuwa
  się przy `ApplyMesh`, gdzie wypada szyja na prawdziwych modelach, uszy i oczy z głową, nogi i skrzydła na miejscu,
  śmierci pająka i skorpiona, koszt kilku głów naraz). Lista: `docs/SESJE.md` „Głowy potworów bez kości”.
- **Dynamika umiejętności (2026-11-10, ANIMACJE §16):** błysk przy rzuceniu, uderzenie (drobiny, obłok, pierścień,
  światło), głos rzucenia, dźwięk dolotu pocisku i płynny wstrząs kamery dla każdej aktywnej umiejętności (`Vfx/Juice`,
  `Data/SkillJuice`, `Logic/SkillJuice`, `Logic/CameraShake`, `tests/skilljuice.spec`); dynamika ustępuje rezerwie pul
  urządzenia (`Config.Vfx.juice.reserve`), cudze i dalekie rzuty grają bez drobin rzucenia, obłoku i odłamków, kolejne
  fale i dalsze cele tylko rdzeń i pierścień, z uderzeń jednego rzutu naraz w pełni jedno, rzut przerwany nie błyska;
  nieobejrzane i nieodsłuchane w Studio (wielkość i jasność przy własnych składnikach umiejętności, kierunek iskier
  stali, siła wstrząsu `Config.Vfx.shake.studs` 0,75, głosy w innej wysokości, koszt na telefonie przy kilku graczach
  naraz i czy rezerwa nie gasi dynamiki za często, przerwane celowanie Pożogi gaśnie bez błysku i bez świecących dłoni).
- **Ozdobne ptaki na grzędach (2026-11-01):** Krucze Pole bez ozdobnych wron, ptaki martwych drzew (Łąki, Bór,
  Pustkowia) na końcu gałęzi swojego drzewa (`Blueprint.mark`, `tests/perches.spec`); nieobejrzane w Studio (martwe
  drzewa Boru i Pustkowi to modele zestawu `tree:blackDead`, więc wrona może nie trafić w ich gałąź; wrona na Starym
  Drzewie Boru i sęp na żebrach Pustkowi stoją przy modelach z zestawu, test ich nie sprawdza).
- **Wieczne kamienie (2026-11-01, DESIGN §13a):** odpoczynek 30 min każdego kamienia, stałe miejsce Wiecznego Kamienia
  Mapy i Lochu, wielokrotny zakup Mapy u Mistrza Portali (`Logic/TeleportStone`, `tests/teleportstone.spec`); w Studio
  sprawdzony tylko Kamień Mapy (ustawienie, podróż, odmowa); nieobejrzane: okno potwierdzenia, Kamień Lochu, linie
  podpowiedzi w plecaku, pytanie o kolejny zakup u Mistrza.
- **Gesty na animacjach Roblox (2026-11-01):** Pozdrowienie, Wskazanie i Wiwat grają klipy R15 Roblox
  (`Data/Emotes` `clip`, `Logic/EmoteClip`, `CharacterClips.gesture`, `tests/emoteclip.spec`); nieobejrzane w Studio
  (czy klipy się wczytują, czy płynnie wchodzą i schodzą, czy ruch, atak i umiejętność je przerywają, czy inny gracz
  widzi ten sam klip, wygląd na postaci z blokowym ciałem).
- **Szczęka Vaelgratha (2026-11-01):** kość `MeshJaw` dodawana w EditableMesh (`client/Anim/MeshJaw`,
  `Logic/JawHinge`, `Data/BipedRigs.jaw`); nieobejrzane w Studio (czy silnik doda kość do importowanej siatki ze
  skórą, zawias i kąt zamknięcia na prawdziwym pysku, kolec pod brodą, tekstura, `/animlab mob vaelgrath roar`).
- **Ubranie z katalogu (2026-11-01):** typ, warstwa i zakrywanie elementów (`docs/WYGLAD-KLAS.md` §3) oraz
  `/trylook`; nieobejrzane w Studio (żaden id nie jest jeszcze wpisany: ubranie warstwowe na ciele Dawsona i jego
  kolejność, tryb awatara z własnym ubraniem awatara, `/trylook body` z pakietem). Podglądy kreatora i garderoby rysują
  przedmioty z katalogu częściami z kodu.
- **Huby okien cofnięte, zwijane sekcje (właściciel 2026-11-10):** pasek HUD znów ma sześć przycisków (Plecak, Umiejętności, Mapa, Questy, Sklep, ☰), każde okno osobno, bez zakładek w pasku tytułu (`Data/UiHubs` usunięte, odsłanianie z samouczkiem według przycisków); okno plecaka bez zakładek, 1240×720, sekcje Statystyki oraz Zestawy i tytuł zwijane (`UI/Components/Section`, `Logic/SectionFold`, `Logic/CharacterSections`, stan na koncie). Zakładki z fazy 3 (krok 1 i 2) i „!” na zakładkach z fazy 4 nie istnieją. Nieobejrzane w Studio (sekcje na PC i telefonie, przewijanie lewej kolumny na telefonie, nagłówek sekcji z „i” na dotyku).
- **Plan UI, faza 4 (2026-10-31):** HUD rośnie z samouczkiem i poziomem (`Logic/HudReveal`), „!” na zakładkach hubów, portret 340×110, jeden podpis minimapy (+ i − po najechaniu), jedna siatka (margines 22, odstęp 8: prawa kolumna i róg przesunięte o 6 px w lewo, kolumna od y 356); nieobejrzane w Studio (pasek z samym ☰ na początku samouczka, przycisk Postać w kroku „plecak”, portret i jego paski, podpis długiego obszaru, ramki drużyny na tablecie, portret telefonu 238×77). Poprawki Studio z tej samej sesji: `3d6f1042` (przesunięty tropiciel pod menu, tropiciel pod każdym oknem, ekran podróży; potwierdzone w Studio) i ekran podróży zdejmowany przy wyjściu do wyboru postaci (potwierdzone). Po przeglądzie Studio fazy 4: karta samouczka na lewo od menu, nie na minimapie (potwierdzone); przesunięty element (zapisany tropiciel był 3 px za krawędzią przy 1108×576) stoi cały na ekranie, 22 od krawędzi, a toasty odsuwają się w bok od karty samouczka (potwierdzone); pas wiadomości (toasty, toast osiągnięcia, ogłoszenia) stoi pod paskiem Robloxa mierzonym na ekranie, a karta samouczka ukrywa się razem z ramką (potwierdzone); karta końcowa tuż nad paskiem akcji, toasty bez skoku w górę, toast osiągnięcia i ogłoszenie czekają na siebie (nieobejrzane). Z planu zostaje: boczne zakładki Ustawień, karty „Lepszy przedmiot” / walki / areny jako jedna kolejka.
- **Plan UI, faza 3, krok 2 (2026-10-31):** pięć hubów i ☰ na pasku, zakładki hubów w pasku tytułu okna, osobne okno Ustawień, timery Elit II w tropicielu; nieobejrzane w Studio (zakładki w wąskich oknach, przejście zakładką z poczty, szuflada telefonu). Z planu zostaje: boczne zakładki Ustawień, „!” na samych zakładkach, odsłanianie hubów z samouczkiem i poziomem (faza 4).
- **Plan UI, faza 3, krok 1 (2026-10-31):** okno plecaka w zakładkach Ekwipunek / Statystyki / Zestawy i tytuły (`Logic/CharacterTabs`), ok. 826×752; nieobejrzane w Studio (przeciąganie z plecaka na ekwipunek, zakładki na telefonie, panel tytułów nad oknem).
- **Plan UI, faza 2, poprawki po Studio (2026-10-31):** kolumna pod zmierzonym dołem menu, rząd „coś czeka” znika z menu pod oknem, toast osiągnięcia nie na pasku tytułu okna, miękkie wczytanie modułów pasa wiadomości; nieobejrzane w Studio.
- **Plan UI, faza 2 (2026-10-31):** rząd „coś czeka”, rząd wzmocnień, „Auto”, kropka PvP jako przełącznik, pas wiadomości, chowanie HUD pod oknem; nieobejrzane w Studio (rząd pod minimapą z belką i bez, panel „Auto” na tablecie nad zapasową kolumną, trafienie w kropkę PvP myszą, toasty pod banerami). Nie zrobione z fazy 2: karty „Lepszy przedmiot”, walki i oferty areny jako jedna karta naraz (odblokowania idą toastem, więc są w pasie); róg PC zostaje zarezerwowany w `HudStack.fixed`.
- **Plan UI, faza 1 (2026-10-31):** jeden rząd przycisków HUD, kafelki menu gry, czat w lewym dolnym rogu (`Hud/ChatDock`), toast zamiast okna nagrody za logowanie; nieobejrzane w Studio (szerokość czatu przy 1366 i 1280 px, zawijanie nazw kafelków, tropiciel od y 380 / 408 z belką prowadzenia, szuflada ☰ na telefonie). Kolejne fazy w `wyglad/UI-PLAN.md`.
- **Kamera po wejściu do świata (2026-10-31):** promień kamery po kolizji mapy, obrót postaci w czystą stronę i kamera
  za plecami świeżej postaci (`Logic/CameraClear`, `CameraController`, `WorldService.OpenFacing`); w Studio dobrze
  (pierwszy widok na poziomie 1 i 100, odrodzenie w stolicy, wejście przy ścianie domu, przejście obok latarni),
  nieobejrzane: zaułek i kamera „z góry” pod okapem.
- **Właściciel kamery (2026-10-31):** `CameraController.Claim` / `Release` i strażnik kamery skryptowej; nieobejrzane w
  Studio (AnimLab `cam`, potem `tp`; przerywnik przerwany teleportem, śmiercią i Escape; ruch po scenie).
- **Fryzury kreatora (2026-10-31):** tony tekstur w `Data/BodyLooks.hairs` odczytane ze zrzutów Studio; nieobejrzane po
  poprawce: kopia siatki klasycznych fryzur (`AvatarBuild.hairShell`) w podglądach kreatora i u innych graczy, czerń na
  jasnych teksturach.
- **S162m ruch potworów pod animacje:** serwer daje tempo (`Gait`), podejście wręcz, `SpawnedAt`, lot `Dash*` i
  `Muzzle` (`docs/ANIM-WZORCE.md` §10); klient jeszcze nie rysuje łuku skoku z `Dash*` ani pojawienia się z `SpawnedAt`
  (sesja animacji potworów). Nieobejrzane w Studio (bieg szarży dzika po linii, skok wilka, start strzałów z pyska).
- **S162e odwrót i ścieżki potworów:** nieobejrzane w Studio (ścieżki `PathfindingService` wokół domów, płotów i skał,
  odwrót spod skały i półki, napis „Odwrót”, koszt ścieżek przy wielu potworach w Inwazji). Do sprawdzenia bez myszy:
  `/chasetest wolf corner|perch|load`, `/chasetest goblinShaman los`.
- **Opisy-1 krótkie opisy:** `InfoTip` („i”), `Details` („Więcej ▸”), `Tooltip` ze szczegółami, skrócone tooltipy
  przedmiotów i paska umiejętności gotowe; okna jeszcze nie przerobione (kolejne sesje, przepis w `docs/JAK-DODAC.md`).
  Bez przeglądu w Studio (dymek „i” przy krawędzi ekranu, wiersz „Więcej ▸” w tooltipie na telefonie).
- **Porównanie w tooltipie (2026-10-31):** zmiany „(+N)” / „(-N)” / „(=)” i wiersze straty w tooltipie wskazanego
  przedmiotu (`Logic/ItemCompare`), bez drugiego panelu; nieobejrzane w Studio (zawijanie długich linii z dopiskiem,
  kolory na żelazie, tooltip na telefonie).
- **Opisy-3 (postać, umiejętności, zadania, menu, tropiciel):** zwijany tropiciel celów (`Logic/TrackerFold`), krótkie
  linie z „i” / „Więcej ▸” w oknach grupy 3; bez przeglądu w Studio (wysokość tropiciela, dymek przytrzymania na telefonie).
- **Przegląd Studio 2026-10-21 (HUD, NPC):** kolumna HUD (`Logic/HudStack`), róg (poczta, plakietka PvP pod
  przełącznikiem), plakietki kosztu umiejętności, ukrycie paneli pod ekranem wczytywania (`UI/HudGate`) i ruch NPC bez
  modelu po zamianie stawów `AnimationConstraint` na `Motor6D` (`Util/RigJoints`) nieobejrzane w Studio. Na tablecie
  1280 x 720 przy wielu panelach naraz kolumna może zejść pod rząd sprintu (brak miejsca w obu kolumnach).
- **Przegląd Studio 2026-10-22 (UI):** podłoga kolumny HUD z warstwy bez paska Robloxa (`Scale.HudSize`) i nad
  zmierzonym rogiem (przełącznik PvP, plakietka, poczta: `HudSlots.corner`, `HudStack.floorAbove`; przesunięty
  tropiciel też: `floorUnder`, `trackerBody`), przyciski
  Mistrza Portali, nagłówki ról umiejętności w dwóch liniach, cienkie paski bez liczb, wąskie przyciski, linia skrzyni
  nagrody za logowanie; nieobejrzane w Studio (szerokości tekstu szacowane w `uifit.spec`).
- **W31 ramy portali i wyjść:** nieobejrzane w Studio (dopasowanie modelu łuku przez `fitModel`, ramy wejść i wyjść,
  płomienie piecyków Krypty, napisy stref na śniegu, brama lochu).
- **S160k kowal i Mistrz Portali:** Kamień Przemiany Efektu i wieczne kamienie teleportu nie mają własnych ikon PNG (rysowany kamień / zwój w kolorze); model Tripo Mistrza Portali do wygenerowania (`TRIPO-NPC.md` nr 68).
- **Animacja NPC (2026-10-26, ANIM-WZORCE §12):** szablon dwunoga dla każdego NPC (postawa roli, praca, powitanie,
  rozmowa ze wskazaniem drogi, kroki przy obrocie, obchód strażnika), `/animlab npc <id> <stan>`; nieobejrzane w Studio
  (lista w §12.4: ręka z bronią strażnika, młot kowala, zgięcie palców, miejsce kowadła). Klony NPC (towarzysz, podgląd
  mapy) zostają w pozie z pliku.
- **S159 pociski bossów do unikania:** serwer, wzory i rysowanie gotowe, testy zielone; nic nieobejrzane w Studio
  (czytelność wzorów, wygląd ścian lodowca i oddechu Hrimvalda do przejrzenia w AnimLab).
- **S159a gesty bossów:** gest i ryk każdego wzoru, warstwa proceduralna na klipach kości (`Anim/BoneOverlay`), rzut
  Elity z zamachem; nieobejrzane w Studio: kierunki osi kości rąk Mixamo (znaki obrotów), siła warstwy na klipie
  idle / walk, wygląd w AnimLab (`/animlab boss <id> <wzór>`, `rage`).
- **Bestiariusz (S151c):** zakładka okna osiągnięć i przycisk ✪ na HUD gotowe. Bez przeglądu w grze (zakładka na PC i
  telefonie, podgląd 3D wpisu, toast stopnia, miejsce przycisku pod przepustką; telefon w poziomie ma osiągnięcia w szufladzie menu W29). Wiki czeka na
  odświeżenie (tytuły „Znawca …” z `wiki = false`). Ikona kategorii `hud/ach_bestiary` do dorobienia (dziś znak ❦).
  Zabójstwa rodzajów liczą się od S151c (zapis wcześniej ich nie miał).
- **Wędrowny kupiec (S159w):** wiki bez artykułu i bez barwników karawany (dane `Data/WanderingMerchant` poza eksportem);
  wóz i muł proceduralne do czasu modelu `Assets.Npcs.wanderer_caravan`; bez przeglądu w Studio (punkty postoju
  sprawdzone testem na otwartym terenie, nie w grze).
- **Zestawy zleceń (S159):** wiki nie opisuje premii za komplet, serii, zamiany ani odłamków (dane wiki mają tylko
  szablony i nagrody zleceń); bez przeglądu w Studio (tablica, dziennik i śledzik na PC i telefonie).

- **Zgłoszenia właściciela 2026-10-20:** zrobione (S156): menu HUD w dwóch rzędach, limit przesuwania mapy, efekty broni
  z jej puli, Zwój Przemiany, kurhan bossa świata jako niecka z przedsionkiem bez PvP i dłuższe ogłoszenia, kolorowe
  stragany z NPC przed ladą, ranking czasu gry i podium, marmurowe posągi, przesuwany i skalowany tropiciel zadań.
  Zostaje: ikona PNG Zwoju Przemiany; „chatki z wygenerowanych” (modele Tripo do miasta?)
  czeka na odpowiedź właściciela; nic z tego nieobejrzane w Studio.

- **Samouczek z działaniem (S155):** wiki czeka na odświeżenie (właściciel 17.10): akapit o samouczku i nagrodzie na 5.
  poziomie w poradniku dla nowych (liczby z `Data/Tutorial` przez eksporter), tytuł „Pierwsze Kroki” w danych wiki.
  Pozycje wskazówki liczone z ramek HUD bez przeglądu w grze (PC i telefon w pionie i poziomie, strefa joysticka,
  łuk przycisków umiejętności). Krok `skill` liczy każde udane rzucenie z paska, także bez celu. S155b (pierwszy cenny
  łup, nagroda za logowanie po samouczku, „!” nowych funkcji i punktów statystyk) bez przeglądu w grze: słup światła
  i okno odsłonięcia Heroicznej broni, toasty awansu na 10. / 20.

- **Premia powrotu i list „Co się zmieniło” (S153):** wiki czeka na odświeżenie wiki (właściciel 17.10): akapit
  „Premia powrotu” w `doswiadczenie.mdx` (PL, EN) z liczbami `Config.Returning` z eksportu. Odliczanie nie stoi
  podczas przerywnika (serwer go nie zna; liczy „postać w świecie”). Grafika ikony premii w `UiArt` (dziś znak »).
  Bez przeglądu w grze (list na PC i telefonie, ikona, toasty, rozbicie `expBonus`).

- **Przepustka sezonu (S152, S152b):** okno, HUD, menu, klawisz C, karta w sklepie i lejek gotowe. Wiki czeka na
  odświeżenie wiki (właściciel 17.10): rekord `season` w `tools/WikiData/Premium.luau` (bez ceny), odsłonięcie
  kosmetyków sezonu (dziś `wiki = false`), artykuł `przepustka-sezonu` / `season-pass` z tabelą „a VIP”, linki z
  `vip.mdx` i `sklep-premium.mdx`, wpis aktualizacji. Toast stopnia bez „Otwórz” (`Toast` nie umie akcji). Grafika
  `hud/season` (dziś znak ❖). Bez przeglądu w grze (okno na PC i telefonie, przycisk, karta, wygląd 17 kosmetyków
  proceduralnych, dwie emotki, pet i skórka wierzchowca). Dla właściciela: decyzje w `docs/SESJE.md` → S152.

- **Osiągnięcia (S151, S151b):** wiki z S151b czeka na odświeżenie wiki (właściciel 17.10): eksporter
  `tools/WikiData/Achievements.luau` (bez kwot odłamków, `retro` z `backfill`, `secretCount`), strona osiągnięć, link z
  tytułów i kosmetyków, publikacja 7 tytułów `ach_*` i 5 kosmetyków (dziś `wiki = false`). Gablota w profilu
  (`showcase`) nie zrobiona. Własny profil otwiera się tylko na sobie (karta drużyny na mapie), osobnego przycisku nie
  ma. Bez przeglądu w grze (okno osiągnięć na PC i telefonie, sekcja trackera, profil, toast z „Zobacz”, wygląd nowych
  ram, ramek czatu, efektu awansu i aury). Dla właściciela: ID dźwięku `ui.achievement` (dziś cisza), grafiki
  `hud/ach_<kategoria>` i `hud/menu_achievements`.

- **Znajomi 2.0 (S150):** bez przeglądu w grze (okno znajomych na PC i telefonie, arkusz „⋯”, popup „Dołącz i wejdź do
  grupy”); teleport na serwer znajomego i zaproszenie między serwerami działają tylko w opublikowanej grze (w Studio
  toast i atrapa „tylko ten serwer”).

- **Boss świata (S149, S149b):** bez przeglądu w grze (Kurhan Praojca i jego wolny środek, panel HUD na PC i telefonie,
  znacznik i karta na mapie, karta nagrody w formie `world`, napis „bez PvP”). Wiki do odświeżenia (właściciel 17.10):
  strona Hrimvalda, `WikiData/Bosses` z `world`, sekcja „Boss świata”, `docs/WIKI.md`. Dla właściciela: ID dźwięków
  `boss.hrimvald.roar|attack|death|phase` i `ui.worldboss.spawn|victory`, obrazek `mapa/map_worldboss` (dziś ♛); ruchy
  ataków to ogólne style `Data/MonsterMotions` (bez własnych póz).

- **Seria „Umiejętności 2.0” (S137–S148, `docs/DESIGN-18.md`), co zostało w jednym miejscu:**
  - Bez przeglądu w grze: okno umiejętności 2.0 (S139: szerokości drzewka 484 / 468 px, podpisy ról, tabela rangi,
    przypięte „Zatwierdź”, napis puli nad paskiem HUD); nowe umiejętności pul (S140–S145): ruchy to warianty ruchów klas
    i pozy `ShotRig` (dopracowanie W03–W07, kilka par z tą samą sylwetką), wygląd z istniejących składników; Łowca
    i Mag mają od W30 własne ruchy i składniki `lm*` (`docs/ANIMACJE.md` §15), bez przeglądu w grze.
  - Dla właściciela: ID dźwięków nowych umiejętności (`docs/ASSETS.md`; Łowca i Mag mają zastępcze z listy S111 od
    W30, pusty `skill.phoenixHeart`), S143 `skill.shieldSweep|shieldBash|vindicate|brutalStrike|sunder|warStomp|
    execute`, S145 `skill.lightRay|blindingLight|miracle|consecrate|holyChains|holyNova|rebuke`; ikony PNG nowych umiejętności i węzłów (dziś znaki), obrazki na wiki (`npm run art`).
  - Balans w trybie raportu z powodem (decyzje właściciela w `docs/SESJE.md` → S146, S147): T-SK6 berła na 45 / 70 /
    100 (2,8 / 8,6 / 14,4, cel 1–2) i R1 Inkwizytora 4,4–6,2 mimo zasady 5 S146; R9 Wojownika dwuręczna / jednoręczna
    (1,45–1,69 w jeden cel, 0,98–1,12 na 3 cele, cel 1,15–1,25); R1 Chorążego; R6 Strażnika, Uzdrowiciela, Fortuny,
    Inkwizytora i Zwiadowcy; strażnicy T-SK1 / T-SK2 Wojownika (71 wierszy) i T-SK1–3 Łowcy i Maga (248); cechy broni S88
    (dwuręczna 5, buildy sprzed pul 14); Berserker / podstawa 1,04–1,18 (cel 1,25–1,37); Fortuna leczy mniej na 70 /
    100; samotny Uzdrowiciel kosturem na 100; obrażenia przyjmowane błyskawica / ogień u Arkanisty na 45. (0,991) i na
    20.; T-SK4 wariantów żywiołów na 50–99 (29 z 84 wierszy) i średnich trzech żywiołów (87); R1 Łowcy i Maga
    (właściciel S90 / S91); Ognisty Pocisk 5A i R4 5B Lodowego Odłamka (0,18) i Gradu (0,19) na 20. (1–20 zamrożone);
    cele względem bazy klasy S85 (20), tempo solo Zwiadowcy (10), Traper z łukiem (8), `S91.gain.standard.commander`.
  - Kod: `tests/SkillModel.luau` na limicie 200 lokalnych zmiennych (nowe lustra w tabelach, jak `Hunt`).
  - Wiki (S148): planer bez przeciągania na pasek i bez „Rozdaj jak zaleca pula”; obrazki umiejętności pul i kierunków
    i ikony nieodświeżone (`npm run art`, `npm run icons`); Lighthouse strony klasy niezmierzony.
  - Do decyzji właściciela: zwroty węzłów za złoto jak rangi (DESIGN-18 §3.2, wartość domyślna od S138), publikacja
    kierunków na wiki (S148 opublikowała; cofnięcie = `wiki = false`).

- **S136:** wygląd „Pergamin i żelazo” bez przeglądu w grze (wszystkie okna S136 i HUD po zmianie `Caption` → `Small`
  i nowych wysokościach: przycięcia w panelach mapy świata, trackerze, panelach wydarzeń, tabliczkach potworów; karty
  postaci z portretem pod pergaminową zasłoną; mosiężna rama minimapy). Listy okien S135 i S136 (poza `character`,
  `menu`, `skills`, `lootlog`) dalej ręcznymi wierszami na rolach pergaminu, bez `ListRow` / `SectionLabel` (zmiana
  układu bez przeglądu w grze). Tabliczki graczy z S135 (płytka 0,45) bez przeglądu. Decyzje właściciela w
  `docs/SESJE.md` → S135 i S136.

- **S134k:** zlecenia na rodzaj, wiele aktywnych i sklep Łowczego bez przeglądu w grze (dziennik „Łowieckie” z
  grupami i przyciskami, karta tablicy, tracker do 3 + „+N”, okno `HuntShopWindow` na PC i telefonie, Łowczy przy
  tablicy w mieście wiosną i poza nią). Kosmetyki sklepu (tytuł „Łowca Nagród”, ramka „Trofeum”) i tytuł „Mistrz Łowów”
  proceduralne, bez obrazków; Skrzynie Łowcy bez ikony (znak ▣). Decyzje właściciela w `docs/SESJE.md` → S134k (mała
  esencja sklepu przy celu ≤ 10%, wielkość retro Znaków). Wiki sprawdzona `npm run check` w S148.
- **S134j:** zakładka „Przemiana” kowala bez przeglądu w grze (układ na PC i telefonie, lista „Może wyjść”, modal z
  ostrzeżeniem o zamknięciu, wynik „stara → nowa”, znak ↻ w opisie). Decyzje właściciela w `docs/SESJE.md` → S134j:
  esencja sam pył (model odrzucił odłamki / kryształy), wartość Kamienia Przemiany przy pyle, tania pierwsza próba
  (`first.vsUpgrade` w raporcie), +9 zestawu ponad dochód pasma (`sink.income` w raporcie). Wiki sprawdzona `npm run check` w
  S148.

- **S134i:** kryjówki bez przeglądu w grze (ubiór czterech motywów, wolny środek dla Doskoku i Druzgocącego Ciosu,
  strażnicy na pierścieniu, czaszka na mapie i minimapie, karta `CreatureCards.lair`). Brak obrazka `mapa/map_lair`
  (znak ☠ zastępczy; plik do `BRAKI-GRAFIK`). Wiki sprawdzona `npm run check` w S148. Łąki mają 2 kryjówki
  (trzecia czeka na decyzję właściciela, `docs/SESJE.md` → S134i).

- **Sale bossów** (2026-12-23): Grimrok, Morvane, Azgor i Vaelgrath czekają na import 4 paczek (`art/zespol/bossy/do_importu/`) i przegląd w
  Studio (jasność lamp i Ambient, kolizja, świecenie bębnów, wiek i run, gasnące kosze i przelot smoka pod żebrami).
- **Jaskinie R01** (2026-12-23): modele Kryjówki, Kopca i Mchów czekają na import 4 paczek
  (`art/zespol/jaskinie/do_importu/`) i przegląd w Studio (strony modeli, kolizja, światło, koszt ok. 420–490 siatek na jaskinię).
  Pomost w Kryjówce nie ma kolizji pokładu (gracz brodzi). Pozostałe jaskinie: rundy R03–R04.
- **Jaskinie R02** (2026-12-23): modele Nory, Kurhanu i Krypty czekają na import 3 paczek (i skał z R01) oraz przegląd w Studio.
  Płachty i sztandary bez ruchu, wir Studni Dusz się nie obraca. Do importu: ołtarz Kurhanu stoi w wodzie nowej apsydy,
  Ossuarium i Krypta Rodowa bez półek z czaszkami, snop w Norze pada w środek sali (dziura jest już nad niszą). Stara runa zostaje na
  Kamieniu Księżycowym w Wilczych Zagajnikach (inny obszar).
- **Jaskinie R03** (2026-12-23): modele Kopalni, Leża i Kuźni (ocena 3 × 100) czekają na import 3 paczek (i skał z R01) oraz przegląd
  w Studio (kolizja z prostych brył, opary Leża, lawa Kuźni pod nowymi modelami).
- **Jaskinie R04** (2026-12-23): modele Lodowej Groty i Serca Lodowca (ocena 2 × 100) czekają na import 2 paczek (i skał z R01) oraz
  przegląd w Studio (kolizja z prostych brył, płaskie rzeczy Groty 0,05–0,3 st. nad terenem, bicie serca, kolosy we wnękach, brama
  bossa między łapami).
- **Jaskinie R04b** (2026-12-24): modele Zamarzniętej Twierdzy (ocena 100, potem poprawione koszary) czekają na import paczki (i skał z R01) oraz przegląd
  w Studio (tafla `Glass` przed Ścianą Poległych, płaskie bruki i kry 0,2–0,5 st. nad gruntem, górne krawędzie wnęk, kolizja z prostych brył).
- **Jaskinie R09** (2026-12-25): 11 paczek i R10 (Kurhan, brama wyjścia) zaimportowane, 18 sal obejrzanych w grze 2026-12-26 (bez pełnego przejścia pieszo). Budżety jaskiń są
  pełne: nowa rzecz wymaga zdjęcia innej. Obrazy map Nory, Kopca i Kryjówki do odświeżenia.
- **Jaskinie R05, R05b** (2026-12-24): paczki `mine`, `warren`, `smugglers` oraz sale `azgor`, `morvane`, `vaelgrath` zaimportowane, czekają
  na zrzuty z gry; minimapa Kopca i Kryjówki do odświeżenia. Otwarte: dziura w Kopalni 5, uwagi krytyka „na później” (WPISY).
- **S134h:** jaskinie 1,35 × większe i jaśniejsze bez przeglądu w grze (ubiór na rozciągniętym planie: stałe punkty przez
  `Kit.at`, drobne odsunięcia lokalne bez skali; pochodnia gracza, presety światła, druga Elita II w salach). Wiki sprawdzona
  `npm run check` w S148. Decyzje właściciela w
  `docs/SESJE.md` → S134h: `eliteGroups` +1 (nie weszło), quest tygodniowy Elit II `n = 4`, tempo łupu ×1,2. S134i
  dołożyła kryjówki z Elitami II do tych samych testów (`elite2loot.spec`).

- **S134g:** efekty przedmiotów bez przeglądu w grze (Salwa z drugą salwą w `cone`, tarcza z nadmiaru leczenia Kręgu
  Światła, przyciąganie Prowokacji / Muru Tarcz / Lodowej Novy, toast `items.toast.legendRework`); liczby efektów
  startowe. Opis przedmiotu (`ItemTooltip`) w nowym układzie i na żelazie (S135) bez przeglądu na PC i telefonie.
  Wiki sprawdzona `npm run check` w S148. W raporcie (decyzje właściciela): strzałka „Lepszy przedmiot” z efektem na biżuterii,
  12 wierszy G8 broni dwuręcznej Legendarnej / Mitycznej.

- **S134f:** dla właściciela: ID dźwięku `ui.lowHp` (bicie serca; klucz bez ID gra cicho, `/animlab sfx list`). Bez
  przeglądu w grze: tablica, gotowość, karta po walce i winieta; pomiar lagu sprzedaży jest na modelu lustra w Lune
  (Fusion nie ładuje się w Lune).

- **S134e:** Druzgocący Cios, Doskok, rzut i Ciężki Cios bez przeglądu w grze (kolor karminu, puls, ruchy z
  `KIT_STYLES` są ogólnymi stylami planów, bez własnych póz; Doskok przenosi Elitę II bez łuku skoku). Model ucieczki
  (`Balance.elite2Kite`) to oszacowanie z założeniami `KITE_UPTIME` / `PIN_SECONDS`; w raporcie: uciekający Mag na
  poziomie Elity II wciąż wygrywa (mikstury odrabiają rzut) i trójka 10 poziomów niżej w modelu S32 bez leczenia
  (decyzje właściciela A / B w `docs/SESJE.md` → S134e). Ikony wiki nieprzeliczone (bez `node_modules`).

- **S134d:** odwet, Samoczynne Mikstury i Samodzielne Łowy bez przeglądu w grze (chodzenie Łowów po ścieżce
  `PathfindingService`, anty-AFK `VirtualUser` w `pcall`: czy Roblox pozwala na nie w LocalScripcie, sprawdzi dopiero
  żywy serwer). Ikona Zwoju Łowów to wspólna `misc/scroll` (bez własnego PNG), przyciski HUD „⚔” i „A” to znaki, karty
  usług w sklepie bez obrazków `sklep/autoPotion`, `sklep/autoGrind`, `sklep/autopotion_*`, `sklep/hunt_*`. Ikony wiki
  nieprzeliczone (`npm run icons` / `sharp` niezainstalowane w tej sesji). Łowy nie biją atakującej Elity (tylko
  zwykłe potwory łowiska).

- **S134c:** ciosy dowódcy Inwazji (`warlord*`) pozują stylami planu (`humanoid`, `beast`, `canine`, reszta `default`),
  bez własnych póz i bez obejrzenia w Studio; „Skok Wodza” przenosi dowódcę bez łuku skoku. Model Inwazji
  (`Balance.invasion`) to oszacowanie: zwykłe ciosy fal łagodne (≤ 0,17 podtrzymania), trudność daje czas, uniki i
  „Rozkaz”. Czempion bez zmian (dalej skala z liczbą graczy).

- **S134b:** bierny członek = bez walki przez `Config.CombatTimeout` (5 s); tyknięcia HoT i pól leczenia nie przedłużają
  walki leczącego (pula liczy rzucenia). Wiki opisuje pulę bez liczb (nowe pole eksportu wymaga zmiany kształtu danych).
  Model drużyny bez wożonych i biernych (wszyscy na poziomie potworów).

- **S134:** nowe ataki bossów pozują ogólnymi stylami `Data/MonsterMotions` (bez własnych póz), mechaniki i ruchy
  nieobejrzane w Studio (`/animlab boss <id> <atak>`); dźwięki `boss.mechanic.<mark|split|channel>` bez ID (wybór
  właściciela, gra je pomija). W raporcie: T-SK6 Morvane ok. 3,5 > 2,7 i Swordplay Strażnika samotnika na 45 (0,037 <
  0,040); decyzje właściciela w `docs/SESJE.md` → S134. Piętno w AnimLab stoi w miejscu (scena nie ma encji gracza).

- **S133:** szept działa tylko na tym samym serwerze (do gracza na innym serwerze gra proponuje list); możliwy krok:
  szept między serwerami przez MessagingService. Ikona menu `hud/menu_friends` bez obrazka (znak ☺). „Zgłoś” w menu
  gracza i przy liście nie istnieje (brak API klienta do okna zgłoszeń Roblox). Obecność, „jest w grze” i listy między
  serwerami niesprawdzone na żywym serwerze (wszystko w `pcall`, przy błędzie status „nieznany”).

- **S132:** Wygląd klas: id z katalogu Roblox i modele akcesoriów do uzupełnienia przez właściciela
  (`docs/WYGLAD-KLAS.md`), do tego czasu procedural.

- **S131:** lejki analityki (`Analytics.funnel` → `LogFunnelStepEvent`) niesprawdzone na żywym serwerze (wywołanie w
  `pcall`); obrazki nowych bloków wiki areny i wydarzeń bez grafik (tabele).
- **S130:** posągi czempionów to kamienna figura Sali Sław bez rozróżnienia klasy (klasa na tabliczce planszy); aura i
  ramka turnieju proceduralne, bez obrazków. Panel HUD na telefonie pod panelem wydarzenia świata przesuwa się o stałe
  150 px (bez dokładnej wysokości tamtego panelu). Teleportów i serwerów turniejowych nie da się sprawdzić w Studio
  (tryb lokalny); prawdziwy test wymaga opublikowanej gry i co najmniej 4 graczy w przedziale. `/tourney force` (S131)
  dociera tylko do serwerów działających w chwili wiadomości; botów turnieju w grze nie ma (drabinka z botami w testach).
- **S129:** ikona menu `hud/menu_bloodmoon` bez obrazka (znak ☾); ramka `frame_bloodmoon` proceduralna; bez dźwięku
  startu (brak klucza ogłoszenia / rogu z id w `Data/Sfx`); czerwone niebo bez kuli księżyca (sam odcień, mgła i
  przejście).
- **S124:** ikona menu `hud/menu_rankings` bez obrazka (znak ♔).
- **S126:** ikona menu `hud/menu_arena` bez obrazka (znak ⚔).
- **S128:** uproszczenie: grupa drużyny 3 na 3 nie odtwarza się po powrocie z serwera areny (komunikat „zaproś ponownie”,
  `PartyService.Restore` nie powstał). Waluta `token` i kosmetyki areny bez obrazków (znaki). Mecz 3 na 3 na serwerze
  areny bez nieobecnego gracza: nieobecny dostaje karę, ale nie przegraną w profilu.
- **S127:** przenosiny między serwerami bez `TeleportService:SetTeleportGui` (nakładka klienta tylko do startu
  teleportu, potem ekran ładowania Roblox).
- **S125:** eksport rankingów na wiki czeka na klucz Open Cloud i `ROBLOX_UNIVERSE_ID` właściciela (`docs/WIKI.md` →
  „Rankingi (S125)”); adresy Open Cloud v2 w `tools/Rankings/OpenCloud.luau` niesprawdzone na żywym API
  (`TODO(owner): verify`). Medalion tytułu `weekly_diligent` bez obrazka (`tytuly/title_weekly_diligent.png`).
- **S122:** fixture przedmiotów `tests/fixtures/balance_items.json` nieaktualny
  (476 wartości przesuniętych przez `QuestBudget` / `Quests/Contracts` przed S122, od S134 856 z `Bosses`; `balance.spec`
  tylko je drukuje).
- **Assety od właściciela** (kod gotowy, puste pola): dźwięki `id = ""` w `Data/Ambience` (podpowiedzi w `hint`);
  puste klucze `Data/Sfx` (66 ze 123: 24 `mob.*`, 16 `boss.*`, 22 `skill.*`, `hit.armor/wood/stone`, `bow.draw`; lista:
  `/animlab sfx list`, `docs/SESJE.md` → S111; twórca Roblox nie ma takich dźwięków, biblioteka Pro Sound Effects to
  decyzja właściciela); muzyka `music = ""` w `Data/Maps`; kosmetyki (stroje, aury, ślady) to Party.
- **Grafika (S52), czeka na właściciela**: Import 3D 121 modeli broni i `assets/Weapons/Meadows.rbxm` (lista w
  `docs/ASSETS.md` → „Broń”).
- **Grafika (S52), kod**: potwory trzymają broń z brył (modele w `Anatomy/Weapons` nie podpięte); księgi stoją pochylone
  jak w pliku Tripo, kolby kusz `crossbow_1` i `_10` lekko ukośnie (oś z PCA, dłoń na kolbie przez `hold`).
- **Walka**: zwykłe ataki potworów zaliczają się od razu (zamach tylko w wyglądzie, szczyt 0,03 s po zdarzeniu; gracze
  mają zamach). Brak „flinch” potwora wg siły ciosu.
  Umiejętności (`Cast`) i strzały łowcy nie używają systemu póz S22. Zręczność od S54 słabnie z poziomem (Łowca L90 3,4 → 5,9 s na
  zabicie bez umiejętności); Instynkt Drapieżnika od S90 oddaje część szybkości (17 → 34%).
- **Ruch**: sprint nie zmienia WalkSpeed lokalnie przed odpowiedzią serwera. Serwer nie kontroluje prędkości ani
  teleportów gracza.
- **Dane**: brak słabości żywiołowych potworów. Jaskinie bez profilu expowiska (`Cave.profile` nieczytane przez
  `AreaSpawns.cave`).
- **Balans 1–100 zamknięty (S94)**; decyzje właściciela: `docs/SESJE.md` → S94 („Dla właściciela”, „Otwarte cele
  1–100”; m.in. drabina Mityka Vaelgratha, komplet +9 366 h, mikstury łańcuchowe, strażniki D1 w pasmach, G7 / G8 z S88).
- **Balans (S94)**: T-SK6 Vaelgratha 15,9 (S134: 18,9) wobec ≤ 2,5 (S94 C6) niedokończone jak Azgora (wiersz w raporcie
  `Balance.S94_REPORT`); decyzja właściciela razem z Azgorem (S93).
- **Sprzedawcy klas (S95)**: remis ciężkich rękawic progu 5 z najsłabszym Unikatem (`TIE_OK` w
  `tests/classvendors.spec`) i komplet u sprzedawcy tańszy niż kuźnia z kupionymi rudami (decyzje właściciela:
  `docs/SESJE.md` → S95); cel `deliver` do sprzedawcy klasy bez tekstu na wiki (pierwszy taki quest).
- **Questy (S98)**: uproszczenia wyglądu: plakietka kategorii w dialogu bez tła, karta zlecenia na bossa bez glifu
  bossa, pasek zakładek dziennika przewijany bez strzałek.
- **Questy (S109)**: budżet EXP audytowany (30% na 20–99); dzienne i tygodniowe poza budżetem (z nimi 1 → 100 ok. 52 h
  przy 2 h dziennie; decyzja właściciela: `docs/SESJE.md` → S109). Wiersze w raporcie: `monsterExpMul` 20–44 do 1,23
  (T-QB5 maks. 1,00; zadania dają tam mniej niż fabuła S94) i złoto zadań na 21–32 do 0,64 dochodu z gry (T-EC2, złoto
  fabuły `gold(level)`). Łąki 1–19 z zadaniami ok. 95% EXP poziomu z założenia (`monsterExpMul` ok. 0,6: kto pomija
  zadania, bije tam ok. 1,6× dłużej).
- **Zlecenia łowieckie (S99)**: zlecenia 1–3 bez EXP od S109; S134k: zlecenie 1. to 4 Króliki (ok. 12 zabić łowiska), na
  1–3 do 1,4 × czasu S99 (cel ≤ 1,2 dopiero od 4.). EXP potworów i EXP/h łowisk na wiki bez `monsterExpMul`: na 1–19 ok. 1,6× ponad serwer, na 20–36 mniej
  (mnożnik 1,04–1,23), od 45. ok. 1,2× więcej (decyzja właściciela).
- **Wiki questów (S109)**: uproszczenie: strony krain bez questów bossowych (są tylko w indeksie zadań, strona bossa ich nie pokazuje).
- **Nagroda za logowanie (S100)**: liczby skrzyni (85 / 15 zamiast planowanych 65 / 35) i to, czy dzień bez odbioru
  przerywa serię, do decyzji właściciela (`docs/SESJE.md` → S100); nagroda bez strony na wiki. Uproszczenie wyglądu:
  karty dni w siatce równej szerokości (karta 7 nie jest szersza), bez dźwięku „reward” (jest `levelUp`).
- **Wydarzenia świata (S101, S134c, S134d)**: Inwazja od S134d to strefa (krąg 70 studów z wyrwą i obozem, na mapie i
  minimapie) z żywą populacją 24–60 potworów uzupełnianą na miejscu, 6 faz (Elity, Elita II, dowódca z ciosami S134),
  skrzynia do Legendarnej. Obóz i punkty strefy bez obejrzenia w Studio (punkty na wodzie i urwiskach odrzucane
  promieniem, reszta niesprawdzona). EXP nagrody to tylko 1,9 zwykłego potwora (limit ≤ 3% przy jednym wydarzeniu na 2 h,
  najostrzej na L3 z `monsterExpMul` 0,5; decyzja właściciela: `docs/SESJE.md` → S101). Szablon tygodniowy `event`
  wchodzi do list od następnego resetu tygodnia. Mapa świata nie ma widoku regionów: glif wydarzenia tylko na mapie
  wydarzenia i na liście map; znak nie jest klikalny (bez karty). Uproszczenie: minimapa bez pulsowania znaku.
- **Rozmowy w questach (S101b)**: strzałka celu `escort`, gdy figury towarzysza nie ma w strumieniu, wskazuje cel
  zamiast towarzysza.
- **Fabuła (S103)**: `G9.up9` na 40 (+1…+9 broni z ochroną = 11,06 poziomu dochodu, pasmo 12–25) w trybie raportu:
  złoto nowych questów rozdziału II, `Config.Upgrade` globalne (decyzja właściciela).
- **Fabuła (S104)**: uproszczenia: scena odlotu wywerny (`ch3_wyvern`) bez figury wywerny, sama kamera i linie;
  komentarz Brokka przy słupach jeńców losuje jedną z trzech linii (bez wariantu na kotwicę).
- **Fabuła (S105)**: uproszczenia: sceny bez dźwięków (ryk, dzwony, ptaki tylko jako `hint` w `Data/Ambience`; sceny
  nie mają pola dźwięku), kamera `firstSpring` przybliża się bez opadania, rycerze w `thornWhole` rozsypują się bez
  klękania, skin `mountskin_spring` bez płatków z grzywy (skin nie ma cząstek).
- **Poboczne Boru (S106)**: uproszczenia wyglądu: efekt `spill` przykrywa stojący kocioł wiedźmy przewróconą bryłą
  (zielone światło kotła generatora zostaje), `ward` przy słupach z urokiem stawia deszczułkę obok, urok rekwizytu
  nie znika.
- **Poboczne Pustkowi (S107)**: uproszczenia wyglądu: runa snu (efekt `rune` z S104) to płyta na ziemi przy sarkofagu
  i przy wrotach piramidy, nie znak na wieku; przecięta skóra bębna leży oparta o róg podestu (pozycja liczona od
  kotwicy), kikut kolumny bez kolizji.
- **Sklep (właściciel)**: 7 produktów, 7 przepustek i subskrypcja VIP założone w Creator Hub 2026-12-09, id w
  `Data/Products`; brak ikon produktów i przepustek (domyślne Roblox).
- **Kosmetyki 2 (S123)**: nowe kosmetyki bez obrazków (znak zamiast
  `kosmetyki/<id>.png`). Koło emotek nie przygasza wpisów w walce (klient nie zna stanu walki; serwer odmawia z
  komunikatem). Emotki bez dźwięku; atak gracza kończy emotkę tylko u klientów (atrybut `Emote` zostaje do następnej,
  więc nowy obserwator nie odgrywa zastanego atrybutu i nie widzi emotki trwającej w chwili wejścia w zasięg).
  Podgląd emotki i efektu awansu tylko na własnej postaci w świecie (nie w okienku garderoby).
- **Wierzchowce (S97)**: wierzchowiec premium `mount_royal` wyłączony (`Data/Products.mounts`, `enabled = false`) do
  decyzji właściciela (cena w Robux, id produktu z Creator Hub).
- **Wierzchowce: tiery i Kondycja (2026-12-15):** szybkości ×2,0–2,75 (5 tierów × 5 poziomów), Kondycja z jazdy i owsa,
  pewny drop z bossa, migracja starych poziomów ze zwrotem; nieuruchomione w Studio (animacja nóg przy ×2,75 = 44 st./s,
  `RIDER.stride` i `QuadStyles` sprawdzane dotąd do ~42 st./s).
- **Gildie / aukcja / poczta**: brak zaproszeń do gildii między serwerami i siedziby gildii (S159g: pytanie do
  właściciela w `docs/SESJE.md`); poczta bez pobrania. Aukcja v2 (2026-12-15): bez P6 (skrzynka „Moje oferty” z
  historią), P8 (teksty czasu i odmiany) i zleceń kupna; stare wpisy indeksu broni/zbroi/biżuterii przenosi
  `AuctionService.migrateLegacy` przy starcie serwera (do usunięcia po tygodniu od wdrożenia).
- **Przedmioty (S62–S68)**: krwawienie, trucizna i podpalenie z danych umiejętności przy odświeżeniu kasują resztę
  (`accumulate` ma od S79 tylko podpalenie z żywiołu broni).
- **Model balansu (S84)**: brak kolumny „z hakami linii” w G7 (`eliteDamage`, `bossDamage`, `lastStand`, `thorns`).
- **Balans**: propozycje S88 dla regionów (S92–S94) i właściciela w `docs/SESJE.md` → S88; `PathDef.itemWeights`
  bez strojenia (S88 C10).
- **Przedmioty (S87)**: wiki pokazuje zakresy linii i krok ulepszenia bez mnożnika broni dwuręcznej (×2,7, 6,6%):
  nowe pole wymaga sesji wiki (decyzja właściciela).
- **Model balansu (S87)**: sprawdzenie mikstur bez walki Elity II solo z miksturami (E2; S92–S94 nie zrobione).
- **Dokumentacja (S87)**: tabela zmian fixture (klucz, przed, po, przyczyna) w SESJE skrócona do opisu najważniejszych
  zmian.
- **Model balansu (S84)**: obrona potworów liczona na rodzaju ogólnym, bez prawdziwych rodzajów regionu (`hpMul`,
  `atkMul`, rodzina).
- **Balans**: propozycje S89 dla regionów (S92–S94) w `docs/SESJE.md` → S89; cele S89 w raporcie do decyzji
  właściciela (DPS Strażnika, suma Chorążego na 70, R1 Inkwizytora, R6 trzech ścieżek): `docs/SESJE.md` → S89.
- **Balans**: propozycje S90 dla regionów (S92–S94) i właściciela w `docs/SESJE.md` → S90.
- **Balans**: propozycje S91 dla S92–S94 i właściciela w `docs/SESJE.md` → S91.
- **Balans**: propozycje S92 dla właściciela w `docs/SESJE.md` → S92 (T-SK6 Morvane ≤ 2,7, Elita II ścieżek
  wsparcia, mikstury łańcuchowe, Odnowa 5A, strażniki planu D1 a pasma ścieżek, tank Morvane z Polem Klątwy, G8
  kostura na 20); obszary Boru szersze niż 5 poziomów (D6, opcjonalne).
- **Balans (S93)**: T-SK6 Azgora 12,8 (S134: 13,4) wobec ≤ 2,5 (S93 C6) niedokończone: wiersz w raporcie
  (`Balance.S93_REPORT`), dźwignie S93 nie sięgają (samo Leczenie z rang ≤ 45 daje ok. 4); decyzja właściciela.
- **Balans**: propozycje S93 dla właściciela w `docs/SESJE.md` → S93 (T-SK6 Azgora, meteor, mikstury łańcuchowe
  28–82%, Elita II ścieżek wsparcia, 229 strażników T-SK ponad limitem D1 w paśmie, Rozpłatanie 10A, T1 Chorążego na
  45).
- **Przedmioty (S93)**: Odłamek Magmy w pancerzach progów 50–70 u kowala (J4, opcjonalne) nie zrobiony.
- **Model balansu (S92)**: `Balance.bossFight` liczy fale tarczy z redukcją grupy S32, a serwer jej nie daje
  przywołanym (`Balance.summonHelpers`); poprawka rusza zamrożony fixture 1–20 (Grimrok bez wsparcia).
- **Model balansu (S91)**: raport bez G5 / G6 na 5–15, R6 rzędów 1–3, rzędów wyboru na 20, Elity II solo z miksturami i
  D5 na godzinę na 1–20; gładkość R1 buildów bez wiersza na 5.
- **Model balansu (S86)**: bez utraty celowania i strumienia przy czerwonych strefach bossa (B10.4, B11.3).
- **Model balansu (S86)**: R6 tylko na 100. dla buildów obrażeń (rzędy 4–11), bez 45 / 70; R4 opcji użytkowych = 0.
- **Model balansu (S90)**: R4 opcji wzmocnień i obron Łowcy i Maga (Namierzenie, Kamuflaż, Znak, Odskok, Tarcza Many,
  Błysk, Inwokacja) bez pomiaru w metryce roli: umiejętności poza rotacją buildów, EHP bez aktywnych obron (DECYZJE S90).
- **Wzory serwera poza `Logic`** (lista Dla S87 z S84 i S86; do osobnej sesji): pętla pułapki (`TRAP_CHECK`), czekanie
  po ściągnięciu, harmonogram sokoła, tyknięcia pola leczenia, pętla strumienia, kości (`Context.rollDice`), `onBlock`,
  `tryCounter`, `savingBlow`, `runThrough`, `spark`, `PrimeFullDraw`, odpływ kanału, mnożniki `DealDamage` (`nextShot`,
  `guaranteedCrit`, wrażliwość, Słaby punkt, `offensiveMultiplier`), `Context.healFactor`, `CombatService.DotBonus`,
  geometria burzy meteorów, listy `HOLY_HEAL_SKILLS` / `ZEAL_SKILLS` / `INSTANT` / `TICK_INTERVAL`, tyknięcia
  `StatusEffectService`, limit kradzieży życia 15 w `Damage.computeDamage`; model je odwzorowuje (`-- mirrors`).
- **`FightSim.dps`** bez `eliteDamage` / `bossDamage`, `executioner`, `damagePerEnemy` i Słabego punktu ataku
  podstawowego (lista Dla S87 z S86; model umiejętności je liczy; do osobnej sesji).
- **Umiejętności i kierunki**: wiki (S148): tytuł kierunku nie jest w planerze (tylko w tabeli tytułów). Oko Zwiadowcy widzi tylko Elity wczytane przez streaming (pewnie do 128 st.); pewność
  dalej wymagałaby remote'u z pozycjami Elit (decyzja właściciela).
- **UI**: ikona plecaka w HUD nie świeci po otwarciu klawiszem B; Esc nie zamyka menu przytrzymania. Stan przełączników
  panelu admina tylko lokalny. `/tparea` bez filtra po mapie. Ikony `crow_feather`, `toad_venom` to aliasy; brak ikon
  walut przy cenach. Mapa świata: budowle Łąk bez ikon, timer Elity II tylko tekstem.
- **Prawdziwe modele**: dodatki Elit i nakrycia bossów nie montują się na `Attachment` modelu z assetu.
- **Na koniec (właściciel, 2026-10-10)**: garderoba graficznie; animacje umiejętności.
- **Świat (kosmetyka, niski priorytet)**: listy „nie zrobione z planu” S45–S51 w `docs/SESJE.md` (reakcje sal na fazy
  bossów, drobne animacje dekoracji, nowe szablony `DecorController`, `crackFields`, `spurs`, zaspy w rzeźbie).
  Wspólne `Logic/TerrainLines` (algorytmy skopiowane między generatorami) i Łąki na `WorldLifeController`.
- **S110: przegląd w Studio nie zrobiony:** tabela bazowa w `docs/SESJE.md` → S110 ma tylko klatki z danych. Od
  2026-10-14 Studio ma dostęp do API i postać, ale `screen_capture` przez MCP pokazuje sam interfejs bez obrazu 3D (także
  w trybie Edit), więc ruchu i efektów nie da się obejrzeć zrzutem; liczby (`state`, `vfx stats`) działają.
- **AnimLab (S110):** `npc` bez klipów do S116 (kopia stoi); atak dystansowy w AnimLab bez strzały w locie.
- **Dźwięki (S111):** 30 dźwięków nieodsłuchanych (wybór po nazwie i długości, `docs/ASSETS.md` → „Dźwięki (S111)”;
  `skill.default.heal` i `.buff` słabe); koszt dźwięku w `/animlab stress 20` nie zmierzony (Studio bez postaci); rzucenie
  umiejętności Łowcy i Maga (`onCast`) bez dźwięku do S115 (od S115 `skill.<id>.cast`, gdy ma ID).
- **S112: przegląd w Studio nie zrobiony (MCP bez obrazu 3D):** tekstury wgrane i wczytane, składniki odegrane w Play
  bez błędów, koszt zmierzony, ale nieobejrzane: strona łuku cięcia (`SLASH_SIDE` w `Vfx/Library`: jasna krawędź ma być
  na końcu zamachu), płaszczyzna płaskiego łuku (`Beam` leży w płaszczyźnie XZ attachmentów), rozmiary iskier i dymu
  (liczby startowe z planu). Do obejrzenia `/animlab vfx all` przy widocznym oknie Studio.
- **S112: flipbooki** (`smoke`, `fire`, `poisonBubble`): `/animlab vfx tex` zgłasza `FlipbookIncompatible` („1024 by
  1024”), choć pliki i wgrane obrazy mają 1024 × 1024 (sprawdzone `EditableImage`); prawdopodobnie Studio bez renderu
  3D nie wczytuje tekstury do karty. Sprawdzić przy widocznym oknie; gdyby zostało, flipbook pokaże cały arkusz.
- **S112:** limity telefonu (`Pool.isTouch`) nie sprawdzone w Play (`execute_luau` dostaje osobną kopię modułów, więc
  podmiana `Pool.isTouch` nie działa na grę); wymuszony zły ID (G4) też nie (ta sama przyczyna; ścieżka ta sama co puste
  ID). `sealRune`, `telegraph`, `banner`, `shield`, `cone` bez tekstur (S117; `dash` i `tether` z kluczem od S114).
- **S118: przegląd ikon w Play nie zrobiony:** atlasy `items_7` i `items_8` wgrane i wczytane (`Success`, `IsLoaded`), ale
  Rojo nie był połączony ze Studio, więc `/icons`, `/icongrid art`, klejnot żywiołu na różdżce i obrazki w dzienniku
  questów nie obejrzane w grze.
- **S114: przegląd w Studio nie zrobiony (MCP bez obrazu 3D):** wszystkie 35 umiejętności Wojownika i Kapłana zagrane
  w AnimLab bez błędów, dźwięki wczytane, koszt zmierzony zbiorczo (bez zestawu ośmiu najcięższych J1), ale ruchy i
  efekty ocenione z danych i testów; render `posedump` tylko dla Potężnego Uderzenia (reszta podstawy i zwieńczeń bez). Do
  obejrzenia przy widocznym oknie: nowe pozy (Potężne Uderzenie, Szarża, Wir Ostrzy i jego warianty, Rozpłatanie, Krąg
  Światła, Wskrzeszenie), `shieldArc` (tarcze na promieniu 15 st. mogą wyglądać na oderwane), `wings`, kostki `die`,
  promień nieba `skyBolt` z `beamHoly`, aura dymu Rzezi. Niska jakość i limity telefonu nie zmierzone (`execute_luau` ma
  osobną kopię modułów).
- **S114: dźwięki bez ID** (twórca Roblox nie ma głosów, chórów, organów): `skill.<id>` dla `advanceOrder`,
  `auraOfEndurance`, `battleCry`, `bloodlust`, `brandOfLight`, `carnage`, `guardianAngel`, `prayer`, `purify`, `renew`,
  `sanctuary`, `wheelOfFortune` oraz `skill.guardianAngel.cast` i `.save` (grają zapas rodzaju albo nic); 23 klucze z
  ID to pliki S111 w innej wysokości, nieodsłuchane. `SfxController` bez pętli: łopot sztandaru i szept Modlitwy bez
  dźwięku ciągłego.
- **S114: przełomy bez wyglądu** (klient nie wie o przełomie z samego zdarzenia): krwawienie Potężnego Uderzenia 10B i
  Rozpłatania 10A, kości na końcu Modlitwy 5B, kolory kręgu Sztandaru 5B / 10B, nadleczenie Leczenia 10A, pękanie Tarczy
  Wiary; Piętno Światła ma runę na ziemi, nie pionową nad celem; Szarża bez pyłu w punkcie startu (pył przy hamowaniu).
  Brak też: szarego dymu pecha na wrogach i segmentów w kolorach ścian kości Koła Fortuny (zdarzenie nie zna wrogów),
  złotej tarczy nietykalności Wskrzeszenia 10A (zdarzenie bez przełomu).
- **S115: przegląd w Studio częściowy:** `screen_capture` z `camera_position` daje już obraz 3D; obejrzane tylko
  Celny Strzał z łukiem i kuszą, Kula Ognia (kostur) i Pole Sideł (lot sideł, runa z góry); reszta z danych, testów i
  przebiegu wszystkich 32 umiejętności w AnimLab bez błędów. Do obejrzenia: łuk pionowo (`lWrist` −60) przy naciągu,
  kusza w każdym wariancie, sidła `snare`, chmura `stormCloud` (wysokość 14 st.), strzały wbite w ziemię, sokół z
  rdzeniem przed dolotem, kamienie Kataklizmu i Gniewu Żywiołów (lądują 0,2 / 0,15 s po obrażeniach: serwer nie
  zapowiada punktu). Niska jakość, telefon i zestaw ośmiu najcięższych (J1) nie zmierzone.
- **S115: dźwięki i braki wyglądu:** `skill.aimedShot.cast` i `skill.heartseeker.cast` bez ID (twórca Roblox nie ma
  naciągu cięciwy, jak `bow.draw`); pozostałe klucze to pliki S111 w innej wysokości, nieodsłuchane. Bez pętli
  (`SfxController`): Strumień Arkanów, Inwokacja, Wir Żywiołów, skrzydła sokoła. Wysokość dźwięku Wyładowania Arkanów
  nie zależy od Ładunków (`SfxController.Play` bez wysokości). Pocisk Magicznego Pocisku bez tekstury żywiołu (kula
  `glow` w kolorze), wiru `vortex` brak (wir to `whirl` co falę), linia celowania bez tekstury (pulsuje), Strumień Arkanów
  bez odrzutu ramion co tyk (pętla przypięta 0,7 s). Sidła pierścienia lecą do punktów liczonych na kliencie z bazowego `ringRadius`.
  Brak też: lotu Ładunków z orbity do czubka broni przy Wyładowaniu Arkanów (gest jest tylko w pozie), smugi `iceShard`
  Lodowego Odłamka (smuga `trailSoft`) i lodowej skorupy zamrożenia 5A, runy `runeHunter` na szczycie słupa Znaku Łowcy
  i znaków 5B (słupy albo `ringWave` r 6) na wrogach wokół.
- **S113: przegląd w Studio nie zrobiony:** przez całą sesję trwał Play (nie zatrzymywany), a MCP i tak nie daje obrazu
  3D; nowe pozy ocenione z pozycji dłoni i czubka broni liczonych z danych i renderów `posedump attack:*`. Do obejrzenia
  w AnimLab: `attack <typ> combo` każdego ruchu, smuga od `VaelthornTrailBase`, iskry (`hit <materiał>`), reakcja
  (`flinch`), hitstop. Próba F6 (klip tymczasowy) i ostrzeżenia `CharacterClips` niesprawdzone w grze (pierwszy klip
  właściciela: `/animlab clip <id>`).
- **S113:** `holystaff` gra `smash` (ruch ułożony pod broń w poprzek dłoni, kostur kapłana stoi wzdłuż ręki): bez
  własnego ruchu, droga przez `clipsByWeapon.holystaff`. R6 nie ma nadgarstka: broń postaci R6 w chwili trafienia
  nie celuje w przeciwnika (postacie graczy są R15).
- **Przedmioty bez obrazka** (po IMPORT-GRAFIK 2026-10-14): materiał `werewolf_claw` i unikaty Grimroka (`cleaver`,
  `fang`, `totem`) zablokowane (krew, do poprawy przez właściciela), 52 z 68 przedmiotów questowych (w tym zablokowane
  `ledger`, `boarHaunch`); ekwipunek krain 2–4 bierze obrazek progu 20 (własny ma tylko `sword1h_25`). Wiki: broń maga z
  obrazkiem bez klejnotu żywiołu; okno rozmowy questa i śledzik HUD bez obrazków przedmiotów. Dodane do folderu po
  imporcie (`sword1h_30`…`45`, broń krain 2–4 w toku): następny przebieg `docs/sessions/IMPORT-GRAFIK.md`.
- **Grafiki zablokowane (krew, IMPORT-GRAFIK 2026-10-14)** zostają zapasem do nowych plików właściciela (lista z opisem
  zmiany: `docs/SESJE.md` → IMPORT-GRAFIK): portret i loch Grimroka, portret i herb Wojownika, mapa `duskwood_den`,
  efekty `bleed`, `vulnerability`, `misfortune`, `slow`, tytuły `bloodied`, `veteran`, `path_berserker`, 8 umiejętności
  Wojownika. Stare zasoby Roblox z tymi obrazkami dalej istnieją na koncie (id: `docs/ASSETS.md`, „Osierocone z
  zablokowanymi obrazkami”): archiwizacja w Creator Dashboard to decyzja właściciela.
- **IMPORT-GRAFIK 2026-10-14: wczytania w grze nie sprawdzone:** w Studio trwał Play właściciela (nie zatrzymywany);
  tymczasowe `ImageLabel` nie wczytały ani nowych, ani starych, działających id (`IsLoaded` false), więc wynik nic nie
  mówi. `/icons ui`, `/icongrid`, mapa świata i pasek umiejętności nie obejrzane. Bez plików (BRAKI): `menu_character`
  (klucz usunięty w FIX); bez promptów: efekty `frostbite`, `fury`, `nextBasic`, `runeSeal`, tytuł `thornbearer`, menu
  i usługa wierzchowców, `vendors`, mapy lochów, skiny wierzchowców.
- **S119:** `mapy/world` bez miejsca w grze (brak widoku świata); wiki bez obrazków tytułów, efektów i portretów bossów
  (WIKI-GRAFIKA ma resztę); ikona gry, miniatury i ikony przepustek tylko instrukcją (`docs/ASSETS.md`).
- **S117 bez S116 (haki prawdziwych modeli):** model z Tripo nie gra klipów ataków bossa `anims[<id ataku>]`, ryku
  `roar`, wyjścia przyzwanych `spawn`, skoku i wiru na `LookWeld.C0`, pozy `static` ani przesunięcia od trafienia
  (style, ryk, łuk skoku, wyjście z ziemi i klon śmierci działają tylko na generatorze); robi to S116.
- **S117: przegląd w Studio częściowy:** obejrzane zrzutami: skok wilka, wspięcie niedźwiedzia, stożek bandyty na
  jaskini, pierścień Morvane, łuk skoku Grimroka; reszta listy I odegrana w AnimLab bez błędów, oceniona z danych i
  testów. Nieobejrzane: trawa i śnieg dla wszystkich kształtów, wersja prosta i niska jakość telegrafu, ryk z wstrząsem,
  klon śmierci bossa (tylko w świecie), wyjście przyzwanych w walce. Koszt zmierzony z 8 telegrafami, bez 20 potworów w
  zamachu naraz.
- **S117: uproszczenia:** reakcja na trafienie rusza tułów i głowę (bez zadu czworonogów, skrzydeł ptaków i nóg pająka po
  stronie ciosu); nogi czworonogów zostają przy korzeniu, gdy tułów skacze (stawy nóg wiszą na korzeniu); przyzwany
  wychodzi z ziemi przy pierwszym pojawieniu się u klienta (także po streamingu); `wingBuffet` to jedno uderzenie skrzydeł
  (plan: dwa).
- **FIX 2026-10-14: przegląd w grze nie zrobiony** (konto moderowane, bez Studio): duch przeciągania, NPC i tablice
  miasta, siatka sklepu i drzewka ścieżek (PC i telefon) sprawdzone tylko w kodzie i testach Lune.

- Poprawki po teście 1–20 (2026-12-28), nieobejrzane w grze. Zostały: prześwietlone miasto nocą (3, 12), kamera w koronach drzew
  i ścianach domów (4, 41, 47, 77), postać Ilvara z klocków i miejsce sceny `ch1_close` (90), pierwsze ujęcie wstępu (95), ikony
  Ognia maga wyglądające jak lód: Ognisty Pocisk, Kula Ognia, Meteor, Żar, Deszcz Meteorów (98), niewczytujące się obrazy (69):
  tekstury `Assets.Weapons.Meadows.hammer2h_1` i `heavycrossbow_1`, `shadow_body.png`. Oba wpisy wymagają wgrania obrazów.

## Zgłoszone błędy
(Właściciel wpisuje tu błędy po testach albo przekazuje je przez sesję poprawek.)
