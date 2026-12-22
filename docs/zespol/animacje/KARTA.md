# Obszar: animacje umiejętności (`animacje`)

> Właściciel 2026-12-22 (głosowo): „jeszcze nie poprawialiśmy animacji umiejętności i nie przerabialiśmy tego tak
> dokładnie, żeby to było bardzo ładne, bardzo dobre (…) zrobiłbym to teraz”. Prowadzi wątek „Dopracuj animacje
> umiejętności” (Producent). Najpierw ruch postaci (Data/SkillMotions), potem dopasowanie efektów (Vfx/Sg*).

## Cel
Każda aktywna umiejętność ma własny ruch, który z kamery gracza (30–40 studów, 3/4 zza pleców) czyta się od razu:
co robi, w którą stronę, z jaką siłą. Wyczekanie → uderzenie → domknięcie, ciężar broni, charakter klasy. Żadnych
„na jedno kopyto”, żadnych kopii cudzych ruchów.

## Stan wyjściowy (R00, 2026-12-22)
- 113 ruchów w `src/shared/Data/SkillMotions.luau` (klucze proceduralne, S28/S114, przerobione 2026-12-09), 1 klip.
- Kopie: `counterspell` = `firebolt`, `wovenShields` = `iceBarrier`, `huntersSnare` = `venomSnare`,
  `weaveRune` i `sealCage` = `frostNova`, `falconDive` = `falcon`.
- Wada widoczna od razu na filmach: ostrze broni FORWARD stoi prostopadle do pięści (Data/WeaponLooks.MOUNTS), więc
  przy ręce wyciągniętej do przodu miecz celuje w niebo, a głowica kija Maga do tyłu. Ruchy były układane tak, jakby
  broń była przedłużeniem ręki.
- Filmy i klatki stanu obecnego: `/mnt/project-files/zespol/animacje/R00/` (`<id>.mp4`, `<id>_klatki.png`).

## Narzędzie podglądu
`bash tools/anim/film/film.sh OUT [--no-mp4] [--label L] -- id ... id=art/zespol/animacje/<id>/vNx.luau`
- Ciało B w kolorze klasy, broń puli (miecz+tarcza, miecz dwuręczny, łuk, kusza, berło, buzdygan, kij), siatka
  studów na ziemi (widać ślizganie stóp). Przed ruchem 0,3 s chwytu spoczynkowego broni, po ruchu powrót do niego
  (jak w grze). Widoki `--views gra,przod,bok`: kamera gracza zza pleców, przód 3/4, bok. Klatka zdarzenia (trafienie / wypuszczenie / lądowanie) w złotej ramce.
- Matematyka stawów = gra (`Anim/JointPose`, `Logic/SkillPose`, `SkillPose.pick` dla broni puli). Efekty cząsteczkowe
  nie są na filmie: tylko ruch.
- Czas: ~15–50 s na ruch (Workbench na CPU). Najpierw `--no-mp4` i klatki, film na końcu.

## Plik wersji
`art/zespol/animacje/<skillId>/v<N><a|b>.luau` — samodzielny moduł `--!strict`, zwraca tabelę Motion
(`keys`, `recover`, `hit`/`release`/`land`/`loop`/`lock`/`trail`, `variants`, `smooth`) w formacie
`Data/SkillMotions` (opis pól na górze tego pliku). Pomocnicze funkcje (merge, crouch, lunge…) kopiujesz do pliku.
Obok: `v<N><a|b>_notatka.md` (3–6 zdań: pomysł, co widać w której sekundzie).

## Twarde reguły (sprawdza `dump.luau` i testy `tests/skillmotion.spec.luau`)
1. `hit`, `release`, `land`, `lock`, `loop` jak w obecnym ruchu (czasy serwera, `tests/fixtures/skill_timing`).
   Klatka zdarzenia ma pozę uderzenia / wypuszczenia, nie wcześniej i nie później.
2. Klucze rosną w czasie, start i koniec w spoczynku (wejście i `recover` robi SkillPose), `recover > 0`.
   Cały ruch nie dłuższy niż obecny + 0,15 s (odczucie walki).
3. Zakresy: bark ≤ 180°, łokieć 0…150°, nadgarstek ±60°, talia ±35° (x i y), kolano 0…120°.
4. Łowca: każdy strzał ma wariant kuszy (`weapon = "crossbow"`) z kluczem w chwili `release`, tak jak dziś.
   Warianty broni (`slash2h`, `thrust`, `smash`) zachowujesz albo poprawiasz, nie kasujesz.
5. Bez przenikania rąk przez tułów i głowę, broń nie wchodzi w ciało. Stopy nie jeżdżą po siatce, jeśli nogi stoją.

## Biblia ruchu
- **Broń w chwili zdarzenia celuje w cel.** Miecz, topór, buzdygan, berło (mocowanie FORWARD: czubek = przód pięści,
  prostopadle do przedramienia): przy cięciu z góry ręka idzie w dół i do przodu, nadgarstek zgięty tak, by ostrze
  było poziomo/ukośnie w stronę celu; suma kątów bark+łokieć+nadgarstek ≈ kąt ostrza nad poziomem. Kij i łuk
  (UPRIGHT: drzewce wzdłuż pięści w górę): przy rzucie głowica kija wskazuje cel albo niebo, nigdy za plecy.
- **Wyczekanie, uderzenie, domknięcie.** Wyczekanie 35–60% czasu do zdarzenia, uderzenie w 1–3 klatkach (`snap`),
  domknięcie z lekkim przestrzeleniem (`back`), potem spokojny powrót. Sylwetka w klatce zdarzenia czytelna z boku.
- **Całe ciało.** Ruch zaczyna się z bioder i nóg (root, talia), dopiero potem ręce. Ciężar przenosi się na nogę
  wykroczną. Żadnych „samych rąk” przy dużych umiejętnościach.
- **Charakter klas:**
  - Wojownik: ciężko, nisko, szerokie łuki, stopy wbite w ziemię, krótkie twarde zatrzymania. Tarcza pracuje lewą ręką.
  - Łowca: szybko, oszczędnie, stabilna postawa strzelecka, czysty naciąg do policzka, akrobatyka przy unikach.
  - Kapłan: dostojnie, symetrycznie, ręce ku niebu przy przywołaniu i ku ziemi przy uświęceniu; młot/buzdygan z
    pełnego zamachu. Bez symboli religijnych w gestach (żadnego znaku krzyża, złożonych dłoni do modlitwy jak w kościele).
  - Mag: płynnie, kolistymi ruchami (`smooth`), ręka wolna tka znak, kij jest kanałem: głowica prowadzi czar.
    Ogień = gwałtownie, z biodra; lód = twardo, ostre kąty, uderzenia w ziemię; burza = wysoko, w górę i w dół.
- **Każda umiejętność inna sylwetką** od pozostałych w tej samej puli (nie tylko kolorem efektu).

## Rubryka krytyka (ZESPOL §5 dla ruchu), 1–5
1. Czytelność z kamery gracza (sylwetka zdarzenia, kierunek, siła).
2. Charakter klasy i biblia ruchu (broń celuje w cel, całe ciało).
3. Wykonanie: wyczekanie/uderzenie/domknięcie, timing, brak przenikania i ślizgu, płynność.
4. Budżet: czasy zdarzeń, długość, zakresy stawów.
5. Funkcja: ruch pasuje do tego, co umiejętność robi (pocisk, obszar wokół siebie, skok, tarcza, przywołanie).
Na stronę: średnia ≥ 4 i nic < 3.

## Rzeczy i stan
Lista w `R01/PLAN.md` (po audycie R00).
