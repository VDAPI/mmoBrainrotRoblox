# Wpisy do plików wspólnych: swiat.latarnia-cypla v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Pierwsza wersja, od razu
duża (lekcja z obozów: małe modele 22–32, duże 100).

## Co to jest
Latarnia na Cyplu: znak regionu Wybrzeże Mgieł, widoczny z całego wybrzeża. Skalisty cypel wchodzi w morze: płaskowyż
z wrzosowiskiem na schodkowym klifie z zimnej szarej skały (mokry pas i wodorosty przy linii wody). Na czubku cypla
skalny pagór z brukowanym, okrągłym tarasem (niski murek) i wysoka kamienna wieża: podstawa ze skarpą, zwężający się
dwunastokątny trzon w dwóch tonach kamienia z ciemnymi gzymsami i wystającymi ciosami, szczelinowe okna z ciepłym
światłem, drzwi z latarenką, galeria na wspornikach z barierką i laterna (tylko pionowe szprosy) z wielkim światłem
pod zieloną, miedzianą kopułą. Przy wieży dzwon mgłowy pod daszkiem i kamienna składnica oleju z beczkami. Na
płaskowyżu kamienna chata latarnika (łupek, komin, ciepłe okna, drewutnia z polanami) w podwórzu z suchego muru
(pieniek z siekierą, dwie suszarnie sieci, beczki, skrzynie, kosze na homary), ścieżka od lądu do bramy podwórza i po
schodach na taras, płot wzdłuż klifów, sosny nadmorskie pochylone od wiatru, krzewy i skały. Kamienne schody schodzą
po wschodnim klifie trzema biegami z dwoma podestami (latarnie na słupach) na skalną półkę przy wodzie i drewniany
pomost z łodzią, pachołkami, latarnią i sprzętem rybackim. U stóp klifu głazy i trzy skalne iglice w morzu.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **16 973 trójkąty** (limit ~30 000, każdy obiekt < 5 000), 9 obiektów
  `latarnia_<element>` + sześcian 1 stud `world_cape_lighthouse_01__ref` w początku sceny (znacznik do ustawienia,
  nie renderować). Każdy obiekt ma własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek
  obiektu = środek dołu:
  `wieza` 3430 (wieża, galeria, laterna, kopuła, drzwi, składnica oleju), `taras` 1354 (bruk, murek, schody na pagór,
  słupy z latarniami, dzwon mgłowy, ławka), `cypel` 1297 (płaskowyż, klify, pagór, ścieżki, kępy wrzosu),
  `chata` 2302, `podworze` 3474 (suchy mur, brama, sprzęt, płoty, krzewy), `schody` 942 (schody do morza, podesty,
  półka przy wodzie), `pomost` 1086 (pomost, łódź, sprzęt), `sosny` 2552 (9 sosen), `skaly` 536 (skały, iglice).
- Proponowana nazwa: `world_cape_lighthouse_01` (Data/WorldModels, rola "landmark"), mapa `coast`. Zastępuje
  proceduralną latarnię z `Logic/CoastGen.luau` (`lighthouse()`, build **"Lighthouse"**, site `lighthouse`
  { x = 500, z = 392, rot = 225 } w `Data/Areas/coast.luau`) → `replacesBuilds = { "Lighthouse" }`.
- Układ (Blender (x, y, z) → gra (x, z, −y)): początek = środek płaskowyżu na wysokości, na której dochodzi droga.
  Obrys x −65.5…71, y −62.4…76.9 = **137 × 139 studów**, wys. od −19 (dno) do 81.8 (iglica kopuły); wieża stoi na
  tarasie +4 i ma 78 st. nad płaskowyżem. **Linia wody: z −13** (morze w grze −1, płaskowyż terenu cypla y 12, czyli
  początek modelu na y ≈ 12).
- **Droga wchodzi od −Y Blendera** (strona lądu, krawędź y ≈ −57, ścieżka x ≈ 1): dalej do bramy podwórza (−12.5, −14)
  i po schodach na taras (4, 14 → 4, 20.6). Odgałęzienie ścieżki na wschód do głowy schodów morskich (31.5, −28.5).
  Strona lądu (y < −53.5) nie ma klifu: jej ściana schodzi pod teren.
- Punkty: wieża (4, 36), drzwi wieży (4, 27, +4), dzwon (−6, 39, +4), chata (−25, −3), podwórze x −40…−12.5,
  y −25.5…−9.5, półka przy wodzie (44, 0, −10.8), pomost x 49…71, y −2.3…2.3, pokład −10.75, łódź (61, −4.6).
- **Ustawienie (do sprawdzenia w Studio):** w ModelFrame Blender (0, 1) → mapa (sin rot, cos rot), więc stronę lądu
  trzeba odwrócić do ścieżki z wraku (`roads` nr 4 kończy się w (486, 376)), a czubek cypla do morza (morze jest na
  południe od site: koła `lakes` (0, 1060, r 800) i (700, 1000, r 560)). Proponuję **rot ≈ 20**, początek przesunięty
  ok. 30 st. na południe: **x ≈ 492, z ≈ 422** (koniec ścieżki 4 wypada wtedy na płaskowyżu w Blender (−10, −45)).
  Przy obecnym site czubek cypla i wschodni klif stałyby na lądzie, więc w `Data/Areas/coast.luau` trzeba dodać koło
  morza pod cyplem (np. { x = 520, z = 520, r = 90 } albo podobne), żeby woda (−1) obmywała klif z trzech stron,
  a `avoid` `at("lighthouse", 40)` powiększyć do ok. 75. Plateau terenu cypla (`Data/Terrain/coast.luau`, y 12,
  rx 56, rz 48) może zostać pod modelem (płaskowyż modelu leży na jego wysokości).
- Łowisko `fishing_coast_deep` (470, 440, „skały pod latarnią”) najlepiej przenieść na głowę pomostu: Blender
  (68, 1.5) i (70, −1.5), pokład −10.75.
- Nowe kolory (do `KitColors`): wrzosowisko `trawa` #4F6E45, `trawa2` #5B7A4C, `wrzos` #6A5670, ścieżka `sciezka`
  #6E6050, `sciezka2` #5F5242; skała `skala` #5C6168, `skala2` #4E545B, `skala3` #686D74, mokra `mokry` #2E3437
  (chrop. 0.35), `wodorost` #34452F; kamień `kamien` #8E8C88, `kamien2` #A7A49D, `k_dark` #5E5C59, `bruk` #7E7B76,
  `bruk2` #8A867E; dach `lupek` #343B47, `lupek_l` #262B34; miedź `miedz` #4E7A70, `miedz2` #3A5E56 (chrop. 0.55);
  drewno jak Port Mgieł (`drewno` #6E4A2E, `deski` #8A6240, `belki` #3B2A1F, `stare` #7E6A55, `stare2` #6A5B4B,
  `pal` #4A3C30, `drzwi` #2E2017, `okiennice` #2F4652, `kora` #4A3A2E, `sloj` #C9A574); igły `igly` #24442F,
  `igly2` #203C2A, `igly3` #2B4C35; `siec` #56625A, `korek` #C78E4A, `lina` #A8926A, `metal` #1E1E22, `braz`
  #8E6A3A (metal), `kadlub` #5A3D28, `kadlub2` #43301F, `pas` #2F4652, `czern` #121214, `ryba` #9EAAB0.
- Neon: `latarnia` #FFD58A (szyby laterny), `okno` #F4B862 (okna chaty i wieży), `ogien` #FFB35C (latarenki).
- Światła: **latarnia** PointLight #FFC773, Brightness ~5, zasięg 60 w (4, 36, 70.4) (Blender) + najlepiej
  SpotLight/Beam obracający się nad morzem (snop „latarni” to efekt gry, nie geometria); słabsze PointLight #FFA857
  zasięg ~14 przy: drzwiach wieży (7.2, 26.2, 10.5), filarach schodów tarasu (0 i 8, 21.1, 8.5), drzwiach chaty
  (−22.1, −8.8, 6.0), bramie (−12.5, −16.5, 4.1), podestach schodów (42.2, −29, 1.6) i (43.7, −16.5, −2.4), głowie
  pomostu (70.3, 1.9, −5.7); okna chaty zasięg ~8. Dokładne pozycje drukuje `build.py` (LIGHT …).

## Kolizje / rozgrywka
- Płaskowyż, pagór i klify: kolizja z siatki `latarnia_cypel` (albo teren pod spodem na tej samej wysokości); klif
  jest pionowy, nie do wspinania. Taras tarasu (+4) i schody na pagór: rampa pod schodami (z 0 → 4 na 6 st.).
- **Schody morskie**: zamiast stopni (wysokość 0.4–0.7) niewidzialne rampy wzdłuż biegów: (31.5, −28.5, 0) →
  (40.4, −29, −2.6), podest, (40.4, −29) → (41.2, −18.5, −6.6), podest (41.8, −15.5, −6.6), (41.8, −15.5) →
  (43.5, −5.5, −10.6), półka −10.8. Szerokość 3.8, krawężnik od strony morza.
- Proste pudełka: wieża (walec r 7.6 → 5.8, wys. 60 + laterna), składnica oleju, chata (17 × 10.5), drewutnia, suchy
  mur podwórza (wys. 2), filary bramy, murek tarasu (z przerwą na schody), dzwonnica (2 słupy), ławki, beczki,
  skrzynie, pomost (pokład + pale), łódź, głazy przy wodzie, iglice. Płoty: niska kolizja (wys. 3) albo brak, gracz
  może przejść nad przerwami przy ścieżce.
- Bez kolizji: kępy wrzosu, krzewy, sieci, ryby, liny, latarenki, korony sosen (kolizja tylko pień, walec r ≈ 0.8).
- Taras wokół wieży (r ≈ 14.5) i płaskowyż między chatą a klifem są celowo puste: miejsce dla graczy i NPC
  (latarnik/zadanie). Żadnych symboli religijnych: okna bez szczebli, laterna tylko z pionowymi szprosami, dzwon pod
  daszkiem na dwóch słupach (nie szubienica), brak krwi.

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Latarnia na Cyplu v01 (Blender, 16 973 trójkąty, 9 obiektów, obrys 137 × 139 st., wieża 78 st.),
  montaż `zespol/swiat/latarnia-cypla/v01_montaz.png`.
