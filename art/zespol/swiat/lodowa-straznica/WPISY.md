# Lodowa Strażnica v01 – wpisy do plików wspólnych (do przeniesienia przez Producenta)

## v02 (2026-12-24, po przeglądzie „z oczu gracza”: 66/100)
Ten sam środek, obrót, skala w grze (1,4), brama, dziedziniec, wieże, wodospad i miejsca NPC.
- **Bez krzyży**: strzelnice to sama pionowa szczelina, okna mają dwa pionowe pręty zamiast krzyża.
- **Tył donżonu** (miejsce elity za twierdzą) ma lico: cztery uskokowe przypory, zapieczętowany dębowy portal z niedźwiedziem
  obrośnięty lodem, dwa kamienne posągi rycerzy w niszach, świecące okna, gzymsy z soplami, sztandary, blanki, zamarznięty przelew
  z zapadniętego dachu, dwa kosze **zimnego ognia** (−12.8, 57) i (6.8, 57). Prawa ściana: strzelnice i ciosy. Mur boczny ma też
  lico od środka i schodkowo urwany koniec (y do 48,6).
- **Zamarznięci rycerze** (`KNIGHTS`, rzeźba SDF z `../rzezba.py`, trzy pozy, włócznia, tarcza ze szczytami, lód na nogach): pięciu między
  placem (68, −20) a wodospadem (od strony patrolowej drogi plac zostaje otwarty), dwóch na skraju miejsca elity; poza kręgami obozów i drogami.
- **Latarnie** z ramieniem (wyglądały jak szubienica, jedna stała na skrzyżowaniu) zastąpione dwoma kamiennymi słupkami z latarnią
  na wierzchu, pod murem: (−19, −11.5), (30.5, −11.5) (`LAMPS`). Wycięcie `cut` w kicie niepotrzebne.
- **Narożniki bramy**: czarne kwadraty na parapecie (dwie ściany w jednej płaszczyźnie) usunięte.
- **Skała i wodospad** wyrzeźbione: ławice ze śniegiem, pasma lodu na czterech stopniach. Kolory skał jak na Szlaku Olbrzymów:
  `skala` #626973, `skala2` #757C86.
- Nowe materiały: `zbroja` #74839A, `zbroja2` #434E60 (Metal), `posag` #ADA99F (Slate). Światła zimnych koszy 24 / 1,6, #8FDCFF.
- Kolizje: przypory, cokoły posągów, progi i lód portalu, słupki koszy, latarnie, rycerze (walec r 1,9, h 5,6), koniec muru, skały w dwóch
  piętrach, wodospad w trzech.
- 31 915 trójkątów, 28 siatek (po materiale), największa `straz_k_light` ok. 4 000. `v02.glb`, `v02_1..4.png`, `v02_montaz.png`.

## Co to jest
Punkt orientacyjny Lodowych Szczytów (lvl 70–100, PLAN §9): na wpół zrujnowana górska twierdza dawnej północnej straży
na ośnieżonej grani. Wzorem były oceny 100 (Wiatrak, Spalony Bród, Strażnicy, Serce Puszczy, Wieża Wąwozu, Iglica v02):
jeden czytelny temat, ręcznie „zrobione” detale, ciepłe światła na chłodnym zmierzchu, kamień czytelny z bloków,
skala przez bramę i postać. Kamień ciepło-szary (nie granat), żeby nie wyszła biało-niebieska plama.

- Przysadzisty donżon z łupkowym dachem pod grubym śniegiem; prawa część dachu zapadnięta (gołe krokwie ze śniegiem,
  w środku zaspa i kryształy). Pięć okien, trzy świecą ciepło (tu obozują ostatni obrońcy), drzwi z latarnią, komin.
- Cała okrągła wieża (lewa, z tyłu): blanki, stożkowy dach ze śniegiem, turkusowy proporzec, świecące okno, sztandar.
- Zawalona okrągła wieża (prawy narożnik muru): skorupa złamana skośnie (z tyłu ~36, z przodu ~9), rumowisko
  wysypane na śnieg, ze środka rosną świecące kryształy lodu.
- Mur kurtynowy 18 st. z blankami, wyłom w lewym odcinku (rumowisko + kryształy), narożnik z murem bocznym.
- Brama: łuk z 13 klińców, przejście **17 szer. × 14,5 w świetle** pod zębami do połowy podniesionej brony
  (łuk 23), machikuły, blanki, ogniowy kosz na dachu bramy, latarnie w przejeździe.
- Sztandary (wymyślony herb): **biały niedźwiedź nad trzema szczytami na ciemnym turkusie**, postrzępione dołem;
  ten sam znak na tarczach przy stojaku z bronią. Bez symboli religijnych, bez krwi.
- Śnieg na każdym gzymsie, blance, parapecie i dachu; sople pod każdym gzymsem, pod broną, pod parapetami.
- Obok skała z **zamarzniętym wodospadem** (4 kaskady lodowych zasłon z frędzlami sopli) i zamarzniętym stawem.
- Przy bramie: dwa kosze ogniowe na słupkach, stojak z włóczniami i tarczami, zamarznięte skrzynie (lód cieknie po
  ściankach), beczki, sanie z ładunkiem pod płótnem, 2 latarnie przy drodze. Na dziedzińcu (widać przez bramę):
  ognisko z kociołkiem na trójnogu, zadaszenie z płótna przy donżonie, posłania z futer, drewno, skrzynie.

## Model
- `art/zespol/swiat/lodowa-straznica/v01.glb` (jeszcze NIE w `do_wgrania`, czeka na ocenę).
- Źródło: `build.py` (`/tmp/bpyenv/bin/python build.py --ver v01` → GLB + 3 rendery; `--no-render` tylko GLB;
  `--pct 50 --samples 16` szybki podgląd), montaż `montage.py v01` (python3 + PIL) → `v01_montaz.png`.
- Skala 1 j. = 1 stud, Y w górę. Początek = środek drogi przy zewnętrznym licu bramy, poziom dziedzińca.
  Gracz przychodzi od −Y Blendera (= +Z Roblox po imporcie; sprawdzić orientację przy wstawianiu).
- Wysokość 73 (proporzec; dach wieży 68, kalenica donżonu ok. 57, brama 32), obrys ok. 140 × 94
  (x −52..88 ze skałą i wodospadem, y −31..64). Cokoły sięgają do −4 (wkopać w grań).
- **17 698 trójkątów** (limit 20 000), 25 siatek = 25 materiałów (jedna siatka na materiał, każda < 3,1k tri).

## Materiały → Roblox (propozycja)
| siatka | kolor | Roblox |
|---|---|---|
| straz_k_mid / k_light / k_v / k_dark | #8A8885 / #A9A59E / #958D84 / #5C5A58 | Slate (bloki jaśniejsze, cokoły ciemne) |
| straz_fuga / straz_szczelina | #3E3A36 / #14161E | SmoothPlastic |
| straz_skala / skala2 | #6A6560 / #56524E | Rock |
| straz_snieg | #E4EAF1 | Snow / SmoothPlastic |
| straz_lod / straz_lod2 (sople, wodospad, staw) | #A9D6EA / #6EA7C4 | Glass albo Ice, Transparency 0.2 |
| straz_lod_blask (kryształy w pęknięciach) | #7FE8FF | **Neon** + PointLight (Range 14, Brightness 0.8, 120,220,255) – osobna emisja |
| straz_okno / straz_ogien / straz_plomien | #F4B862 / #FFB35C / #FF7A1F | **Neon** + PointLight (Range 20–24, Brightness 1.4, 255,170,100) – osobna emisja |
| straz_drewno / deski / belki | #5C3E27 / #7C5636 / #3C281A | Wood / WoodPlanks |
| straz_dach / listwy | #474650 / #34333B | Slate |
| straz_metal | #2B2B30 | Metal (brona, kosze, okucia) |
| straz_sztandar / straz_herb | #1A4E58 / #ECE8DC | Fabric (turkus) / SmoothPlastic (niedźwiedź) |
| straz_plotno / straz_futro | #8E7B5C / #6B5A48 | Fabric |
| straz_mosiadz | #B08A4A | (nieużywany w v01) |

## Rozgrywka / kolizja
- Chodliwe: droga do bramy, przejazd (podłoga równa, poziom 0, 17 × 17), dziedziniec y 13..27 (obóz),
  zaspy przy murach. Brona do połowy: zęby na 15,0, przejście w świetle 14,5.
- Kolizja: mury, brama, donżon, wieże, skała → Box/Hull lub niewidzialne Party; sople, kryształy, sztandary, ogień,
  płótno → CanCollide=false. Wyłom w lewym murze ma stopnie z rumowiska (nie wejdzie się bez skoku, ok. 7 st.).
- Spawny (propozycja): potwory mrozu na rumowisku zawalonej wieży i przy wodospadzie; NPC „ostatni obrońcy” przy
  ognisku na dziedzińcu (miejsce na posterunek/odrodzenie).

## Docs (do PROGRESS / DECYZJE)
- 2026-12-17 swiat.lodowa-straznica v1: punkt orientacyjny Lodowych Szczytów – ruina twierdzy na grani: donżon z
  zapadniętym dachem, cała i zawalona wieża, brama z broną do połowy (17 × 14,5), zamarznięty wodospad, obóz obrońców
  z ogniskiem; herb własny (biały niedźwiedź nad trzema szczytami na turkusie); 17 698 tri; bez krwi i symboli religijnych.
