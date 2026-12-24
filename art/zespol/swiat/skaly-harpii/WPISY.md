# Wpisy do plików wspólnych: swiat.skaly-harpii v02

**v02 (2026-12-24, po ocenie krytyka 74).** Pliki v01 zostają. Obowiązuje ta część; opis v01 niżej jest historią
(iglice, gniazda na nich i zachowanie harpii bez zmian).

- Plik `v02.glb`, znacznik i nazwa modelu te same (`world_harpy_rocks_01`), **31 493 trójkąty**, 37 obiektów (każdy < 5 tys.).
- **Płaskowyż:** ściany z warstw popękanych bloków z półkami i szczelinami, śnieg leży na samych ściankach skały.
- **Rampa:** jeden zamknięty ciąg schodów z kamienia (stopnie ok. 0,4 studa) bez szpary między odcinkami, od wewnątrz
  dosunięty do skały. Punkty drogi jak w v01, wejście na płaskowyż otwarte.
- **Iglice** z pionowych odłamów skały; **wodospad** na własnym warstwowym klifie.
- **Poprawki po drugiej ocenie (76):** klif wodospadu zamknięty z tyłu i głębszy (7.2), bez czarnej szpary przy iglicy 4;
  ostre iglice (4, 7, 9, 10, 11, 12) z pionowych płyt ze skośnie odłupanym czubkiem, iglica 4 wyższa (36); szkielet
  z czaszką kozicy przeniesiony na skraj kręgu Elity (12.5, −51); kości w stosach leżą płasko.
- **Gniazda** plecione z gałęzi, z piórami, szmatami i łupem (monety, puchary, klejnoty, skradziony sztandar na krzywym
  drzewcu bez poprzeczki).
- Przesunięte: gniazdo_dol (−31.5, −44), gniazdo_plaskowyz (14.5, 4.0), latarnia myśliwych na szczycie słupka
  (−42, −22, 5.6), bez ramienia; zamiast skrzyżowanego totemu kopiec kamieni z czaszką kozła.
- Kolory nowe: slomka2 #B89E6C, rysa #24211F (szczeliny), jajo_w #232C32 (wnętrze skorup); zmienione: sciezka #A9B0BA,
  jajo #A9BCC0, jajo_c #3E5560.
- Kolizja liczona z siatki (`tools/kit/world_models.py`): kliny na rampie, zagłębienia przy rampie wypełnione, góra
  płaskowyżu na wysokości śniegu, pióra i kości bez kolizji.
- Wspólne narzędzia kształtów obu modeli: `swiat/skalnik.py`.
- Zdanie na kartę: „Skała jest teraz z popękanych warstw i półek, na górę prowadzą zamknięte kamienne schody, a w plecionych
  gniazdach leżą pióra i skradzione skarby.”
- docs: 2026-12-24 swiat: Skały Harpii v02 (31 493 trójkąty), montaż `skaly-harpii/v02_montaz.png`.

---

## Historia: wpisy do plików wspólnych: swiat.skaly-harpii v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry.

## Kit / import (Data/WorldModels, tools/kit, Data/KitColors.luau)
- Model `world_harpy_rocks_01` (propozycja), plik `v01.glb` (Y w górę, 1 j. = 1 stud), **29 788 trójkątów**, 37 obiektów
  `harpie_<element>` (każdy z własnymi slotami materiałów, początek obiektu = środek podstawy) + znacznik
  `world_harpy_rocks_01__ref` (sześcian 1 stud w początku sceny, dla Import 3D / sort_imports).
- Elementy: `plaskowyz`, `rampa`, `wodospad`, `luk`, `iglica_1`…`iglica_12`, `polka_1`…`polka_6`, 12 gniazd
  (`gniazdo_matki`, `gniazdo_iglica_1/2/3/5/6/8`, `gniazdo_luk`, `gniazdo_polka_1/5`, `gniazdo_plaskowyz`, `gniazdo_dol`),
  `kosci` (szkielet ofiary, stosy kości), `piora` (pióra na placu i płaskowyżu), `rekwizyty` (głazy, zaspy, latarnia
  i totem myśliwych, kryształy, monety).
- Początek = środek placu u podnóża na poziomie gruntu. Stopa rampy i droga dojścia od −Y Blendera = **−Z gry**.
- Obrys całości: x −71.8…65.9, y(Blender) −60.0…62.2 (ok. **138×122 studów**), wys. 50.5 (gniazdo na najwyższej
  iglicy; sama iglica 46). Rdzeń (płaskowyż + rampa + plac) ok. 120×110.
- Kolory (nowe do `KitColors`): skala #6A6560, skala2 #56524E, skala3 #7E7872, skala_c #433F3C (Slate/Rock),
  snieg #E4EAF1 (Snow), sciezka #C2C8D0 (wydeptany śnieg), lod #A9D6EA / lod2 #6EA7C4 (Ice / Glass), galaz #4E3C2C,
  galaz2 #6E5438, galaz3 #3A2E24, slomka #9C8458 (Wood/Fabric), kosc #DCD0B4, kosc2 #B8AA8C, rog #5E5246,
  oczodol #18161A, jajo #C9D6DA, jajo_c #6F8288, pioro #4C536A, pioro2 #D6D0C6, pioro3 #7A6652, szmata_r #8E3A34,
  szmata_n #3A5276, szmata_b #CFC3A6, sztandar #1A4E58 + herb #ECE8DC (skradziony sztandar Lodowej Strażnicy),
  zloto #D2A64A / srebro #C0C4CC (Metal), drewno #5C3E27, metal #2B2B30.
- Neon (osobne materiały): `lod_blask` #7FE8FF (kryształy lodu), `klejnot` #D2344E i `klejnot2` #2EC48A (klejnoty
  w gniazdach, słabo), `okno` #F4B862 (szybka latarni myśliwych).

## Układ (Blender x, y, z; gra = (x, z, −y)) dla teren-kompozytora i spawnów
- **Plac u podnóża (A):** otwarty śnieg x −44…44, y −56…−20 (bez przeszkód poza kilkoma kośćmi i piórami) — główny
  plac walki z harpiami, które nurkują z iglic przednich (6, 7) i bocznych (4, 5, 11, 12).
- **Rampa (B):** stopa (−38, −18, 0) → (−16, −15, 3.2) → (6, −13, 6.4) → (22, −10, 9.2) → (29.5, −1, 11.6) →
  (29.5, 9, 13.8) → wejście na płaskowyż (21, 14, 14.6); szer. 6.4, spadek max ok. 1:7, okrągłe podesty na zakrętach.
- **Płaskowyż (C):** środek (0, 14), góra superelipsa 46×36 na z = 14.55 (śnieg), wolny środek ok. x −16…14, y −1…18.
  Gniazdo matki (D) (−6, 23) r 8 (3 olbrzymie jaja, łupy, sztandar); małe gniazdo (17, 15) r 4.2; iglica 8 (15, 27).
- **Iglice z gniazdami na szczycie (miejsca startu nurkowania harpii):** 1 (2, 50) ok. 46, 2 (−36, 36) 35, 3 (38, 36) 41,
  5 (53, 4) 30, 6 (−50, −46) 25, 8 (15, 27) 14.6 + 22; łuk (F) między 2 a 1, szczyt ok. z = 39 z gniazdem.
  Półki z gniazdami: (47, −46, 15) i (8, 41.5, 24). Iglice ostre bez gniazd: 4 (wodospad), 7, 9, 10, 11, 12.
- **Wodospad (E):** z półki (−46, 2, 24.5) do stawu (−33, 2), lód 18×15.

## Światła (Blender (x, y, z))
- PointLight ciepły #FFA050 zasięg 14: latarnia myśliwych (−40.4, −23, 4.9) — jedyne ciepłe światło.
- PointLight lodowy #73D9FF słaby, zasięg 10–12: kryształy (−21, 9.5, 16), (18.5, 25.5, 15.7), (−39, −4, 2), (−38.5, 8.6, 1.6),
  (44, 10, 1.7).

## Kolizje
- Płaskowyż: wypukła bryła (superelipsa 56×46 u dołu → 46×36 u góry, wys. 14.6) — kolizja Hull albo kilka pudełek;
  rampa: ciąg pochylonych pudełek 6.4 szer. po punktach wyżej + podesty walce r 3.4.
- Iglice: walce/Hull wg obiektu `harpie_iglica_*`; półki pudełka; gniazda: walec r jak wyżej, wys. ok. r × 0.4
  (gracz może wejść do gniazda matki). Pióra, szmaty, sople, kości, monety — bez kolizji.
- Zachowanie (balansista/programista): harpie stadem 4–8 siedzą na gniazdach iglic, nurkują na gracza na placu A
  i płaskowyżu C, wracają na iglice; matka przy gnieździe D.

## docs (PROGRESS / SESJE)
- 2026-12-18 swiat R09: Skały Harpii v01 (Blender, 29 788 trójkątów, ok. 138×122 studów, iglice do 46),
  montaż `zespol/swiat/R09/skaly-harpii/v01_montaz.png`.
