# Vaelthorn: biblioteka formatów krótkich filmów (TikTok + YouTube Shorts)

Runda promo-R01, 2026-12-15, wersja v3 (po krytyku i wspólnych decyzjach działu). Autor: scenarzysta formatów.
Nazwy formatów i teksty na ekranie są po angielsku (tak jak filmy). Publikacja dopiero po premierze.

> **Co musisz wiedzieć**
> 1. Mamy **6 stałych formatów (rdzeń)**: F1 4 PLAYERS. 1 BOSS., F2 THIS IS ON ROBLOX?!, F4 WAIT FOR THE MYTHIC,
>    F6 WHICH CLASS ARE YOU?, F8 SOLO DEV BEFORE/AFTER, F10 SATISFYING LOOP. F5, F7, F9 czekają, aż rdzeń zadziała.
>    F3 (kowal) usunięty.
> 2. Każdy film ma ten sam szkielet: hak w 1. sekundzie, payoff w ~75%, koniec łączy się z początkiem.
>    Długość: TikTok 20–35 s, Shorts 15–30 s, F10 7–10 s.
> 3. Montaż dynamiczny jak w filmie 1 v2 A (cięcia w rytm), ale spokojny dla ucha: maks. 3 warstwy dźwięku,
>    bez wstrząsów, bez lektora AI.
> 4. Film premierowy to wariant F2 („IT'S OUT ON ROBLOX”). Pierwsze do nagrania: F8, F1, F2.
> 5. Twoja praca przy filmach: ok. 1,5 h tygodniowo (publikacja 5 filmów + odpowiedzi w komentarzach). Nagrania
>    i montaż robi Claude, ale dopiero po wejściu nowego wyglądu.

Makiety obok tego pliku (kadry poglądowe ze starego wyglądu gry):
- `scenorys_F1_boss_1080x1920.png`: scenorys F1 z Hrimvaldem (8 kafelków z czasem i tekstem, strefy UI).
- `przeglad_formatow_1600x900.png`: rdzeń 6 formatów + 3 „później” na jednej planszy.
- `scenorys_F1.py`, `przeglad_formatow.py`: skrypty PIL, które je generują.

---

*Dalej szczegóły dla montażysty i nagrywającego.*

## 1. Co mówi research (2025–2026), w skrócie

- **Hak w pierwszych 1–2 s.** Dużo widzów odpada w pierwszych 3 s. TikTok w swoich zasadach kreacji każe pokazać
  główną obietnicę w pierwszych 3 s. Pierwszy kadr: już ruch (środek akcji), nie logo, nie pusty ekran z samym
  tekstem, nie wolny najazd.
- **Działa bez dźwięku.** Duża część filmów startuje wyciszona, więc hak musi być też w tekście na ekranie.
- **Długość.** Wg decyzji działu: TikTok 20–35 s, Shorts 15–30 s, F10 7–10 s. Na start nie robimy filmów 60–75 s.
  Shorts mogą mieć do 3 min, ale film powyżej 1 min z muzyką objętą Content ID jest blokowany (YouTube Help), więc
  i tak trzymamy się daleko od 60 s.
- **Krótkie ujęcia i napisy wtopione w obraz** poprawiają utrzymanie widza (obserwacje blogów narzędzi, kierunek).
- **Payoff w 70–80% filmu**, potem krótki domknięty koniec, który płynnie przechodzi w początek (pętla).
- **Co działa dla gier Roblox i indie:** „satysfakcjonujące” momenty walki, przed/po (prototyp vs teraz),
  devlog, rzadkie dropy, „how is this on Roblox”. Większość organicznych filmów gier indie ma poniżej 1000
  wyświetleń, więc liczy się seria i regularność, a nie jeden „idealny” film.
- **Bezpieczna strefa 1080x1920.** Na dole TikTok i Shorts zasłaniają opis, nick, tytuł i przycisk subskrypcji,
  po prawej kolumnę przycisków, na górze zakładki. Szczegóły w sekcji 3.
- **Dźwięk.** Konto TikTok zostaje osobiste (decyzja 1), więc mamy pełną bibliotekę trendów. Nasza muzyka CC0
  jest bezpieczna wszędzie.

Źródła na końcu dokumentu.

---

## 2. Wspólny szkielet każdego filmu

Każdy format to ta sama rama w 5 częściach. Czasy dla filmu 20 s i w procentach (dla innych długości).

| Część | 20-s film | % | Co się dzieje | Zasada |
|---|---|---|---|---|
| **HAK** | 0,0–1,5 s | 0–8% | Najmocniejszy obraz w ruchu + 2–5 słów tekstu: pytanie, obietnica albo liczba („4 PLAYERS. 1 BOSS.”). | Zero logo, zero intro. Tekst w klatce 1, nie później. |
| **STAWKA** | 1,5–4 s | 8–20% | Jedno zdanie, o co chodzi i na co czekać („PHASE 2 IS WORSE”, „WAIT FOR THE LAST ONE”). | Otwarta pętla ciekawości. |
| **ESKALACJA** | 4–14 s | 20–70% | 3–4 sekcje po 2–4 s, każda mocniejsza od poprzedniej. | 1 idea i 1 napis na sekcję. |
| **PAYOFF** | 14–17 s | 70–85% | Obiecany moment: boss pada, mityczny słup światła, wszystkie klasy naraz. Lekkie zwolnienie (0,6–0,8x) na 1 s. | Najlepsze ujęcie filmu. Tu wolno 1 mocniejszy efekt. |
| **PĘTLA / CTA** | 17–20 s | 85–100% | Krótkie pytanie do komentarzy; ostatnia klatka pasuje do pierwszej. | Logo VAELTHORN 0,8 s na końcu albo małe przy payoffie (decyzja 6). |

CTA zależy od celu formatu:
- **zasięg:** brak CTA albo pytanie („WOULD YOU FIGHT HIM?”), pętla do początku;
- **obserwujący:** zapowiedź następnego odcinka, numer odcinka w haku;
- **wejścia do gry:** krótko „FREE ON ROBLOX: VAELTHORN”. Nazwa gry i kod `TIKTOK` zawsze w przypiętym komentarzu
  (TikTok) albo w tytule i opisie (Shorts). Do 1000 obserwujących w bio „Search VAELTHORN on Roblox”, potem link
  do strony gry (decyzje 1 i 2).

---

## 3. Zasady montażu (dynamicznie, ale nie chaos)

Właściciel wybrał dynamiczny styl wersji 1 v2 A jako dużo lepszy, ale chce mniej chaosu dla ucha.
Łączymy to tak: **szybki rytm cięć, spokojne efekty.**

**Rytm (160 BPM)**
- Przy 160 BPM jedno **uderzenie** (beat) trwa 0,375 s, a takt (4 uderzenia) 1,5 s.
- Cięcia zawsze na uderzenie, **co 2–4 uderzenia** (0,75–1,5 s). Wyjątek: najlepsze ujęcie (payoff, hak) może
  trwać do 8 uderzeń (3 s).
- Zmiana sekcji i nowy napis zawsze na początku taktu.

**Obraz**
1. Jedna idea na sekcję: jeśli sekcja mówi „MAGE”, wszystkie jej ujęcia pokazują maga.
2. Bez wstrząsów ekranu i białych błysków. Maks. 1 lekki „punch” zoomu (5–8%) w haku i 1 w payoffie.
3. Ruch kamery w każdym ujęciu (najazd, orbita, jazda), płynny: ujęcia z `/film` już takie są.
4. Kadr: nagrania są 16:9. Akcja: pełne 9:16 z postacią na środku. Porównania (F8): dwa kadry 16:9 jeden nad
   drugim. Okna gry (opis przedmiotu): okno na rozmytym tle.
5. Zero krwi, ran i zbliżeń broni na ciele. Trafienia pokazujemy efektem umiejętności i liczbami obrażeń.
6. **Kowal** pojawia się najwyżej jako krótki złoty błysk „+9” na broni (do 1 s, np. w F6 albo F10). Bez okna
   kuźni, bez ekranów z %, bez słów risk, gamble, try again, attempt.
7. W jednym odcinku F1 jeden boss (np. tylko Hrimvald). Drugi boss = osobny odcinek.

**Dźwięk**
1. Maks. 3 warstwy naraz: muzyka, dźwięk gry (~30%), 1 efekt. Nigdy dwa efekty jednocześnie.
2. „Whoosh” tylko na zmianę sekcji (3–4 razy na film), nie na każde cięcie.
3. Muzyka ściszana pod ważny dźwięk gry (ryk bossa, dźwięk dropu); głośność końcowa −14 LUFS.
4. **Bez lektora** (właściciel nie lubi głosu AI). Wyjątek: F8 z prawdziwym głosem właściciela, jeśli zechce.
5. Zawsze 2 eksporty: z naszą muzyką i „bez muzyki” (sam dźwięk gry) pod dźwięk z biblioteki TikToka.

**Napisy (1080x1920)**
- Bezpieczna strefa na ważny tekst: **x od 80 do 900 px, y od 250 do 1400 px.** Prawe ~160 px to kolumna przycisków,
  dolne ~500 px zasłania opis/nick (TikTok) i tytuł/subskrypcja (Shorts), górne ~200 px to zakładki.
- Hak: Anton 130–160 px, biały albo złoty #d9b45a, czarny obrys 8–10 px + cień, na wysokości y ≈ 500–800.
- Napisy sekcji: Montserrat ExtraBold 64–80 px, maks. 2 linie, maks. 6 słów.
- Czas na ekranie: co najmniej 0,8 s i ok. 0,3 s na słowo; nowy napis = nowa sekcja.
- **Bez emoji** w napisach (Anton, Montserrat i Cinzel ich nie mają). Zamiast strzałki w dół piszemy słowami
  („COMMENT YOUR CLASS”). Emoji wolno tylko w opisie i komentarzu pod filmem.
- Kolory rzadkości tylko na 1 słowo, takie jak w grze (`src/shared/Data/Rarities.luau`, pole `hex`):
  Common #9DA3AB, Unique #F2D33A, Heroic #3D8BFF, Legendary #FF9F1C, Mythic #E5302A.
- Logo VAELTHORN (Cinzel Decorative, złoto) małe u góry przy payoffie albo 0,8 s na końcu; nigdy w 1. klatce.

**Okładka** (Shorts i siatka profilu TikToka): 1 kadr z payoffu, 2–4 słowa z haku, tekst w środkowej części.

**Test haków:** każdy film montujemy w 2 wersjach pierwszych 1,5 s (inny tekst albo inne pierwsze ujęcie).
Lepsza idzie w slocie nowego filmu, druga w slocie wariantu (czw/nd, decyzja 4); porównujemy procent widzów po 3 s.

---

## 4. Rdzeń: 6 formatów w rotacji

Legenda nagrań:
- **/film** = komenda w grze, kamera sama prowadzi ujęcie (istniejące: `city_push`, `city_pull`, `meadows_grass`,
  `meadows_horse`, `meadows_lion`, `ashen_lava`, `ashen_fight`, `frost_wide`, `frost_cave`, `boss_wide`, `boss_low`,
  `boss_top`, `skills_<klasa>`, zestawy `world`, `rides`, `boss`, `skills`).
- **Studio 4** = sesja Studio z 4 postaciami testowymi (Kael, Lyra, Ryn, Elden) i `/film crew`.
- **NOWE** = nowe ujęcie do dopisania w `Data/FilmShots` (lista w sekcji 7).

Wszystkie ujęcia nagrywamy dopiero po wejściu nowego wyglądu (miasto, HUD, pety, otwarty świat).

### F1. 4 PLAYERS. 1 BOSS.  (seria: każdy boss osobny odcinek)

- **Cel:** zasięg + wejścia do gry. Sprawdzony hak (film 1 v2 A, wybrany przez właściciela).
- **Długość:** 20–24 s (TikTok i Shorts). Muzyka: nasza `vs_music_worldboss` (160 BPM, uderzenie 0,375 s), bez lektora.
- **Struktura (odcinek: Hrimvald):**
  - 0,0–1,5 s HAK: twarz Hrimvalda nisko z dołu, kamera krąży (`boss_low`). Tekst: **4 PLAYERS. 1 BOSS.**
  - 1,5–4,5 s STAWKA: 4 klasy ustawiają się; podpisy ról co 2 uderzenia (0,75 s): TANK, HEALER, MAGE, HUNTER.
  - 4,5–10,5 s ESKALACJA 1: 4 przebitki po 4 uderzenia (1,5 s), każda klasa rzuca najlepszą umiejętność w bossa.
  - 10,5–14,5 s ESKALACJA 2: szeroki kadr z góry (`boss_top`) + ryk, muzyka ściszona. Tekst: **PHASE 2.**
  - 14,5–18 s PAYOFF (~75%): Hrimvald pada (zwolnienie 0,7x), mityczny słup światła. Tekst: **MYTHIC DROP.**
    (słowo MYTHIC w kolorze #E5302A).
  - 18–20 s PĘTLA/CTA: drużyna, emotka zwycięstwa; tekst **WHO'S NEXT?** + małe logo 0,8 s; ostatnie ujęcie to
    znów twarz Hrimvalda z dołu (inny kąt orbity), co łączy się z pierwszą klatką.
- **Haki:** „4 PLAYERS. 1 BOSS.” / „HE NEEDS 4 PLAYERS TO FALL” / „THIS BOSS IS ON ROBLOX?!”
- **Ujęcia:** Studio 4 + `/film crew` + `/film boss` (3 orbity). Słup światła: NOWE `loot_beam`. Kolejne odcinki:
  Vaelgrath (osobno), bossowie lochów.
- **Wysiłek:** 3/5 (jedna sesja Studio = 3–4 odcinki z różnymi bossami).

### F2. THIS IS ON ROBLOX?!  (seria: region / pora dnia; wariant premierowy)

- **Cel:** zasięg (efekt „wow” poza graczami MMO), w drugiej kolejności wejścia.
- **Długość:** TikTok 20–24 s, Shorts 15–20 s (krótsza eskalacja). Trend z aplikacji albo nasza `cutscene_epic`.
- **Struktura:**
  - 0,0–1,5 s HAK: nowe miasto o zmierzchu, ciepłe okna, kamera nad dachami (`city_push`).
    Tekst: **WAIT... THIS IS ROBLOX?!**
  - 1,5–3,5 s STAWKA: jeździec wjeżdża w kadr. Tekst: **ONE WORLD. 5 REGIONS.**
  - 3,5–13 s ESKALACJA: 5 widoków po 4–8 uderzeń: łąki, Duskwood, Frostpeak, Ashen, przełęcz. Nazwa regionu małym
    napisem, duży tekst bez zmian.
  - 13–17 s PAYOFF: z mgły wyłania się Hrimvald (skala). Tekst: **...AND RAID BOSSES.**
  - 17–21 s PĘTLA/CTA: jazda w stronę miasta, kamera wraca na dachy jak w 1. klatce. **FREE ON ROBLOX: VAELTHORN**.
- **Wariant premierowy „IT'S OUT ON ROBLOX”** (T0, decyzja 3): ta sama rama, hak **IT'S OUT. ON ROBLOX.**, w CTA
  **SEARCH VAELTHORN**; w tygodniu premiery 2–3 warianty z innym pierwszym ujęciem.
- **Haki:** „WAIT... THIS IS ROBLOX?!” / „ONE DEVELOPER BUILT THIS” / „I DIDN'T KNOW ROBLOX COULD LOOK LIKE THIS”
- **Ujęcia:** `/film world` (do powtórzenia w nowym wyglądzie) + NOWE `city_gate_loop`, `openworld_ride`,
  `terrain_pass`, `mount_fly`. Bossa bierzemy z nagrań F1.
- **Wysiłek:** 2/5.

### F4. WAIT FOR THE MYTHIC  (drabina rzadkości)

- **Cel:** zasięg (dopamina rzadkości, powtórzenia), wejścia.
- **Długość:** TikTok 20–24 s, Shorts 15–18 s (po 1 dropie na rzadkość). Narastający trend albo nasz motyw.
- **5 rzadkości z gry** (`Rarities.luau`; nazwa w kolorze `hex`):

  | Stopień | Nazwa | Kolor | Uwaga |
  |---|---|---|---|
  | 1 | **COMMON** | #9DA3AB (szary) | |
  | 2 | **UNIQUE** | #F2D33A (żółty) | |
  | 3 | **HEROIC** | #3D8BFF (niebieski) | |
  | 4 | **LEGENDARY** | #FF9F1C (pomarańczowy) | ramka z gradientem do #FFE08A |
  | 5 | **MYTHIC** | #E5302A (czerwony) | ogłoszenie na serwer, słup światła; ramka z gradientem do #FF8FB1 |

- **Struktura (22 s):**
  - 0,0–1,5 s HAK: łup spada na trawę, kamera nisko. Tekst: **WAIT FOR THE LAST ONE.**
  - 1,5–3 s STAWKA: zwykły szary łup z bliska. Napis **COMMON** w szarym.
  - 3–13 s ESKALACJA: UNIQUE, HEROIC, LEGENDARY, po 8 uderzeń (3 s) każdy; nazwa w kolorze rzadkości, muzyka
    coraz głośniej. Szybsza wersja Shorts: po 4 uderzenia.
  - 13–18 s PAYOFF (~75%): mityczny słup światła, zwolnienie 0,6x, 1 uderzenie ciszy przed basem. Tekst: **MYTHIC.**
  - 18–22 s PĘTLA: zbliżenie opisu przedmiotu (UI na rozmytym tle), cięcie na szary łup z 1. klatki.
- **Haki:** „WAIT FOR THE LAST ONE.” / „COMMON... COMMON... WAIT WHAT” / „THE RAREST DROP IN VAELTHORN”
- **Ujęcia:** NOWE `loot_beam`, `loot_ladder` (kamera nisko; `/lootlook`, `/givex`, `/legend mythic`). Opis
  przedmiotu: nagranie z UI. Jedna osoba w Player.
- **Wysiłek:** 1/5 po nagraniu ujęć (dobry na regularność).

### F6. WHICH CLASS ARE YOU?

- **Cel:** komentarze + obserwujący; wejścia (widz wybiera klasę przed grą).
- **Długość:** 20–24 s (TikTok i Shorts). Nasza muzyka albo trend.
- **Struktura:**
  - 0,0–1,5 s HAK: 4 postacie w rzędzie, kamera przejeżdża wzdłuż. Tekst: **PICK ONE. NO TAKEBACKS.**
  - 1,5–17 s ESKALACJA: 4 sekcje po ~3,75 s (10 uderzeń), każda: nazwa klasy (Anton, złoto) + 1 cecha
    („WARRIOR: FIRST IN, LAST OUT”, „MAGE: EVERYTHING BURNS”, „HUNTER: NEVER MISSES”,
    „CLERIC: NOBODY FALLS ON MY WATCH”) + najlepsza umiejętność klasy.
  - 17–20 s PAYOFF: wszystkie 4 klasy naraz na bossie (najmocniejszy kadr z F1); opcjonalnie złoty błysk +9
    na broni wojownika (do 1 s, bez okna kuźni).
  - 20–22 s PĘTLA/CTA: znów rząd 4 postaci. **COMMENT YOUR CLASS**
- **Haki:** „PICK ONE. NO TAKEBACKS.” / „YOUR CLASS SAYS A LOT ABOUT YOU” / „ONLY 1% PICK THIS CLASS” (tylko jeśli
  dane z gry to potwierdzą po premierze).
- **Ujęcia:** `/film skills` (4 klasy) + NOWE `lineup_4` w Studio 4. Payoff z nagrań F1.
- **Wysiłek:** 2/5.

### F8. SOLO DEV: BEFORE / AFTER  (devlog)

- **Cel:** obserwujący + zaufanie („jeden człowiek robi MMO”), komentarze z pomysłami. Najlepszy moment: zaraz po
  dzisiejszych zmianach wyglądu, bo stare nagrania są gotowym „przed”.
- **Długość:** TikTok 24–30 s, Shorts 20–28 s. Spokojniejszy trend albo nasza muzyka; tekst zamiast lektora.
- **Struktura:**
  - 0,0–1,5 s HAK: nowe miasto, przez kadr przejeżdża pionowa kurtyna odsłaniająca stary kadr.
    Tekst: **I REBUILT MY WHOLE CITY.**
  - 1,5–4 s STAWKA: **SOLO DEV. ROBLOX MMO.** + prawdziwa liczba (np. czas pracy).
  - 4–20 s ESKALACJA: 4 pary przed/po po ~4 s, w tym samym kadrze kamery: miasto, HUD, stroje/aury, teren.
    Cięcie przed→po zawsze na uderzenie.
  - 20–25 s PAYOFF: przelot nad nowym miastem na pełnym ekranie, bez napisu przez 2 s.
  - 25–28 s PĘTLA/CTA: **WHAT SHOULD I FIX NEXT?** (odpowiedzi = kolejne odcinki, „Replying to”).
- **Haki:** „I REBUILT MY WHOLE CITY.” / „MY ROBLOX MMO, 1 WEEK APART” / „PLAYERS SAID IT WAS UGLY. SO...”
- **Ujęcia:** „przed” z nagrań filmu 1 (v1–v4); „po” to `city_push`, `city_pull`, `city_street_dusk` z TYCH SAMYCH
  ścieżek kamery. HUD: nagranie z UI `hud_overview`.
- **Wysiłek:** 2/5.

### F10. SATISFYING LOOP  (7–10 s, jedno ujęcie bez cięć)

- **Cel:** zasięg (krótki film oglądany 2–3 razy pod rząd).
- **Długość:** 7–10 s. Spokojny trend albo nasz ambient; maks. 1 mały napis.
- **Struktura:**
  - 0,0–1,5 s HAK: ujęcie już w ruchu. Tekst (opcjonalny): **WAIT FOR IT** albo **SOUND ON**.
  - 1,5–6 s: płynna kontynuacja (przejazd przez bramę miasta o zmierzchu, deszcz meteorów maga, orbita wokół
    Hrimvalda, złowienie ryby).
  - 6–8 s PAYOFF: kulminacja (ostatni meteor, latarnie się zapalają, ryba wyskakuje).
  - Ostatnia klatka = pierwsza klatka (kamera kończy tam, gdzie zaczęła).
- **Haki:** „WAIT FOR IT” / „THIS GATE AT NIGHT >>>” / „THE MOST SATISFYING SKILL IN VAELTHORN”
- **Ujęcia:** NOWE `city_gate_loop`, `orbit360_boss`, `fishing_catch`; `skills_mage` (meteory). Jedna osoba.
- **Wysiłek:** 1/5.

---

## 5. Później (gdy rdzeń działa)

Wchodzą, gdy rdzeń ma stały rytm i znamy pierwsze wyniki. Rama ta sama co w sekcji 2.

- **F5. RATING EVERY ___** (mounts / pets / auras / emotes). TikTok 25–35 s, Shorts 20–30 s. Hak: najlepszy
  element w ruchu + pusta lista S/A/B/C („RATING EVERY MOUNT IN VAELTHORN”). Elementy od najsłabszego, ocena
  wskakuje na listę, payoff = ostatni z oceną S+, CTA „WHAT'S YOUR S+?”. Potrzebuje nowego ujęcia `showcase`
  (obrót wokół postaci) i `mount_fly`.
- **F7. LEVEL 1 vs LEVEL 100.** 20–25 s. Ekran dzielony (dwa kadry 16:9), 3 rundy: GEAR, RIDE, SKILL; payoff:
  dolny kadr zajmuje cały ekran. Te same ścieżki `/film` nagrane postacią `/lvl 1` i `/preset 100`, plus `showcase`.
- **F9. POV** (humor). TikTok 15–20 s, Shorts 15 s, zawsze trend z aplikacji. Haki: „POV: you're the healer and
  the tank pulls the dragon”, „POV: 'just one more dungeon' at 3 AM”. Żart o sytuacji w grze, nie o ludziach,
  bez przekleństw. Materiał z nagrań F1 i Studio 4 (emotki).

„Replying to” (odpowiedź filmem na komentarz) to opakowanie dowolnego formatu, nie osobna seria: naklejka
komentarza w strefie bezpiecznej (y ≈ 300) + nasza odpowiedź w 1. sekundzie. Przykłady: „can 1 player solo
him?” → F1 solo; „does the cleric even heal?” → F6 tylko Cleric; „pc only?” → 8 s z telefonu; „game name??” → F2.
1–2 tygodniowo, wybieramy komentarze z największą liczbą polubień.

---

## 6. Kolejność startu i rytm

Rytm (decyzja 4): 5 filmów tygodniowo = 3 nowe (pn/śr/sob) + 2 warianty zwycięzców (czw/nd); w tygodniu premiery 7.
„Clip of the Week” z Discorda wchodzi w niedzielny slot wariantu.

1. **F8 SOLO DEV: BEFORE / AFTER:** jedyny moment z gotowym „przed” i świeżym „po”.
2. **F1 4 PLAYERS. 1 BOSS. (Hrimvald):** sprawdzony hak, flagowy film na zasięg i wejścia.
3. **F2 THIS IS ON ROBLOX?!** + wariant premierowy: nowe miasto i otwarty świat, prawie w całości z `/film world`.
4. **F6 WHICH CLASS ARE YOU?:** najtańszy sposób na komentarze.
5. **F4 WAIT FOR THE MYTHIC** i **F10 SATISFYING LOOP:** najprostsze w produkcji, do regularnych slotów.

---

## 7. Lista ujęć do nagrania po wejściu nowego wyglądu

**A. Istniejące ujęcia `/film` do powtórzenia** (jedna osoba w Player, 60 kl./s): `city_push`, `city_pull`,
`meadows_grass`, `meadows_horse`, `meadows_lion`, `ashen_lava`, `ashen_fight`, `frost_wide`, `frost_cave`,
`skills_warrior`, `skills_mage`, `skills_hunter`, `skills_cleric`. Sprawdzić, czy kamera nie wchodzi w nowe dachy.

**B. Studio z 4 graczami (`/film crew` + `/film boss`):** `boss_wide` / `boss_low` / `boss_top` na Hrimvaldzie
(osobno na Vaelgrathcie do kolejnego odcinka), po 2 przebiegi; `lineup_4` (4 klasy w rzędzie + emotka).

**C. NOWE ujęcia do `Data/FilmShots`** (prośba do działu kodu, tylko propozycja), tylko te, których potrzebuje rdzeń:

| id | Co | Formaty |
|---|---|---|
| `city_gate_loop` | przejazd konno przez bramę miasta o zmierzchu, kamera kończy w punkcie startu | F2, F10 |
| `city_street_dusk` | ulica z latarniami i ciepłymi oknami, kamera za postacią na wysokości oczu | F2, F8 |
| `openworld_ride` | długa jazda przez przejście regionów bez ekranu ładowania | F2, F8 |
| `terrain_pass` | przelot przez przełęcz / skalny łuk, widok na ośnieżone szczyty | F2, F8 |
| `mount_fly` | gryf / mroźny drak w ruchu, follow z boku | F2 |
| `loot_beam` | kamera nisko przy mitycznym słupie światła | F1, F4 |
| `loot_ladder` | rząd łupów od Common do Mythic, powolny najazd wzdłuż | F4 |
| `lineup_4` | 4 klasy w rzędzie, przejazd kamery, emotka | F6, F1 |
| `orbit360_boss` | pełna orbita wokół bossa, koniec = początek | F10 |
| `fishing_catch` | zarzucenie i złowienie ryby, kamera stała przy wodzie | F10 |

(`showcase` dopiero z F5/F7.)

**D. Nagrania z widocznym UI** (`/film` chowa UI, więc ręcznie w Player z UI albo prośba o opcję „film z UI”):
`hud_overview` (nowy HUD w akcji, F8), opis mitycznego przedmiotu (F4).

**E. Postacie do nagrań:** postać poziomu 100 każdej klasy z bogatym strojem i aurą (`/preset 100`).

---

## Źródła

- TikTok Ads, Creative best practices (hak w pierwszych 3 s, dźwięk, 9:16, CTA): https://ads.tiktok.com/help/article/creative-best-practices?lang=en
- YouTube Help, Understand three-minute YouTube Shorts (limit 3 min, blokada Content ID powyżej 1 min): https://support.google.com/youtube/answer/15424877?hl=en
- TikTok Newsroom, Reply to comments with video: https://newsroom.tiktok.com/en-us/product-tutorial-reply-to-comments-with-video
- Opus Clip, Ideal YouTube Shorts length & format for retention: https://www.opus.pro/blog/ideal-youtube-shorts-length-format-retention
- Reap, Short-form video safe zones: https://reap.video/blog/short-form-video-safe-zones
- Quso, TikTok dimensions 2026: https://quso.ai/blog/tiktok-dimensions
- presskit.gg, TikTok indie game marketing: https://presskit.gg/field-guides/tiktok-indie-game-marketing
- ROLearn, Roblox TikTok content strategy: https://rolearn.dev/guidance/roblox-tiktok-content-strategy-viral
- DEV, Hook engineering: the first 3 seconds (2026): https://dev.to/bulkdl/hook-engineering-the-science-of-the-first-3-seconds-in-short-form-video-2026-2jp9
- Kolory rzadkości: repo gry, `src/shared/Data/Rarities.luau` (pole `hex`).

Uwaga: liczby z blogów narzędzi (Opus, DEV, ROLearn, presskit) to obserwacje autorów, nie oficjalne dane;
traktujemy je jako kierunek, a własne wyniki sprawdzamy w statystykach TikToka i YouTube (widzowie po 3 s,
dooglądanie).
