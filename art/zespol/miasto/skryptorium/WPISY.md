# Skryptorium Klepsydry (miasto.skryptorium, R14): wpisy dla integracji

Prefab `city_scriptorium_01`, miejsce Mistrza Eldwina (`teacher`, plan: ok. (-165, -160) przy Placu Czterech Ścieżek).
Jedno źródło: `python3 art/zespol/miasto/skryptorium/build.py --version 1|2|3 [--render 1,2,3] [--samples 24]`, montaż
`--version N --karta`. Rendery Cycles 24 próbki + OIDN, 1280×800: `vN_1` 3/4 z przodu z oczu gracza, `vN_2` bok/tył,
`vN_3` detal przodu (arkada/loggia, pulpit). Karta `vN_karta.jpg` 1280×1080. Domy, mur, góry i postać Eldwina na
renderach są tylko w scenie renderu (nie w GLB).

## Wspólne
- Front = Blender −Y (ulica). **W GLB (Y w górę):** front = −Z, pivot (0, 0, 0) = środek działki na wysokości progu,
  podmurówka schodzi do −0.5. Importer Roblox ustawia pivot w środku obwiedni: przesuń model tak, żeby y = 0 było na
  poziomie ulicy (różnica niżej).
- Jedna siatka = jeden materiał, nazwy `skr_<materiał>__<MateriałRoblox>`. Bez tekstur, **0 świateł**. Neon: `okna`
  #FFB35C (okna, latarnie), `piasek` #FFC45A (piasek klepsydry), `szklo_neon` #9AD6F2 (słaba niebieska obwódka przy
  dyskach). Szkło klepsydry `szklo` (Glass, #BFE2F0, alpha 0.32, glTF `BLEND`): w Roblox ustaw Transparency ok. 0.6.
- Klepsydra: piasek płynie W GÓRĘ: w dolnej bańce mała kupka z lejem w środku, z niego świecący strumień i ziarna
  idą przez szyjkę do góry, w górnej bańce duży odwrócony kopiec przy pokrywie (więcej piasku u góry). Statyczna
  siatka; ewentualny ruch (obrót ziaren) to osobny skrypt, poza tą rzeczą.
- Miejsce NPC: wolne 4×4 przed wejściem (pozycje niżej); pulpit z otwartą księgą stoi po prawej od Eldwina.
- Kontrola briefu: bez krzyży (okna z dwoma pionowymi szczeblinami, zastrzały muru pruskiego tylko w narożnych
  polach, regały bez środkowych pionów, zwieńczenia kulą, zastrzały loggii nigdy się nie spotykają), bez szubienic
  (latarnie stoją: na słupie, na kamiennej półce przy ścianie, na kamiennym słupku przy pulpicie, na regale, na
  niskich żelaznych słupkach w loggii; nic nie wisi na pojedynczym ramieniu).
- Światła do dodania w grze (opcjonalnie, PointLight 255,186,110 wg STYL.md): latarnia na słupie, latarnia przy
  pulpicie, latarnia w arkadzie/loggii, ewentualnie słabe złote światło w klepsydrze.

## v1 „Wieża z klepsydrą na koronie” (`v1.glb`)
- **5 826 trójkątów** (limit 6 000), 28 siatek. Obwiednia x −7.4..6.5, y −8.1..7.2, z −0.5..29.5 (13.9 × 15.3 × 30.0);
  środek obwiedni w pionie 14.5 → w Roblox przesuń o −14.5 w Y, żeby próg był na 0.
- Wąska kamienna wieża 8.6×8.6 (mury do 17), stary brudny kamień w 3 odcieniach z ciemnym cokołem, mchem i zaciekami.
  Z przodu otwarta arkada (łuk 4.4, klińce z większym kluczem) do sklepionej niszy 3 głębokości: regał ze zwojami
  i księgami, latarnia na regale. Nad arkadą wykusz z muru pruskiego (5.6×1.5, z 9.4..14.9) na schodkowych kamiennych
  wspornikach, okno z dwoma szczeblinami (świeci), boczne okienka, łupkowy daszek. Korona: wsporniki, gzyms, blanki;
  na kamiennym bębnie klepsydra 6.4 szkła w drewnianej ramie z 4 toczonymi słupkami i złotymi obręczami (szczyt 27.9,
  kula 29.5). Z tyłu po lewej okrągła wieżyczka schodowa (r 2.1, stożkowy łupkowy dach do 26.4, świecące strzelnice).
- Przed frontem: pulpit (3.6, −7.2) z otwartą księgą i latarnią na słupku, latarnia na słupie (−4.6, −6.6), beczka ze
  zwojami (−3.3, −5.4), skrzynie i beczka przy prawym boku. **Miejsce NPC: x −2.2..1.8, y −9.6..−5.6** (środek
  (−0.2, −7.6), twarzą do −Y).

## v2 „Ośmiokątna wieża z latarnią” (`v2.glb`)
- **5 963 trójkąty** (limit 6 000), 31 siatek. Obwiednia x −6.7..6.7, y −10.2..8.3, z −0.5..30.3 (13.4 × 18.5 × 30.8);
  środek obwiedni w pionie 14.9 → w Roblox przesuń o −14.9 w Y.
- Ośmiokątna kamienna wieża (apotema 4.6, środek (0, 1.6), kamień do 10.5) z zamkniętymi drzwiami, oknem (świeci)
  i strzelnicami; wysunięta o 1.0 galeria z muru pruskiego (10.5..15.0) na kamiennych wspornikach, trzy świecące okna;
  ośmiokątny łupkowy dach otwarty u góry na latarnię z 8 słupów, w której stoi klepsydra (skala 0.85), nad nią mały
  ośmiokątny hełm ze złotą kulą (30.3).
- Z przodu drewniana loggia 8×3.6 (słupy na kamiennych stopach, zastrzały, brązowy daszek pulpitowy), pod nią dwa
  regały ze zwojami po bokach drzwi i dwie latarnie na niskich żelaznych słupkach.
- Pulpit (3.4, −8.9), beczka ze zwojami (−4.9, −7.6), latarnia na słupie (−5.4, −9.6). **Miejsce NPC: x −2.2..1.8,
  y −11.0..−7.0** (środek (−0.2, −9.0), twarzą do −Y).

## v3 „Ośmiokątna wieża z latarnią, poprawki krytyka” (`v3.glb`, na bazie v2)
- **5 880 trójkątów** (limit 6 000), 31 siatek. Obwiednia x −6.7..6.7, y −10.2..8.3, z −0.5..31.4
  (13.4 × 18.5 × 31.9); środek obwiedni w pionie 15.45 → w Roblox przesuń o −15.45 w Y, żeby próg był na 0.
  Pivot jak wyżej (środek działki na progu, front −Z w GLB).
- Klepsydra i latarnia o 25 % większe (skala klepsydry 1.06 zamiast 0.85, latarnia apotema 3.4 zamiast 2.72; szkło
  6.8 wys., 5.3 średnicy). Piasek czytelny w górę: w dolnej bańce cienki lejek (wklęsły stożek, przy ściankach ok.
  10 % wysokości bańki), z jego środka gruby strumień Neon (średnica ok. 0.4–0.5) przez szyjkę, w górnej bańce piasek
  przyklejony do pokrywy z płaską powierzchnią od dołu i kopczykiem czubkiem w dół w miejscu uderzenia strumienia;
  6 ziaren wydłużonych w pionie. Bez obręczy przy szyjce (pionowy strumień + pozioma obręcz dawały „+”); 8 słupków
  latarni tylko w narożnikach ośmioboku.
- Ganek: bez słupów przed drzwiami; dwa narożne słupy z zastrzałami (czołowe do środka, boczne do tyłu), jedna belka
  przez całą szerokość (8.9), belki boczne wchodzą w mur wieży na kamiennych wspornikach. Lewy regał ze zwojami
  zostaje, prawy zastąpiony oknem.
- Po prawej od drzwi (ściana przód-prawo) głębokie okno 2.75 × 3.2 w kamiennym obramieniu (węgary, parapet, nadproże
  z kluczem), dwa pionowe szczebliny, ciepłe światło (Neon) za niskim regałem: dwie piramidki zwojów i książki,
  bez półki w połowie (nic nie krzyżuje się ze szczeblinami).
- Na dachu galerii (niższy niż v2: 3.9 zamiast 4.6) lukarna na froncie (świeci, dwa szczebliny, daszek dwuspadowy)
  i kamienny komin na stoku przód-prawo (czapa, sadza) — widać z ulicy na tle nieba.
- Kamień: cokół ciemniejszy (#38342F), więcej zacieków (2–3 na ścianę spod wsporników) i sadza nad cokołem. Mniej
  belek pod galerią (2 końce legarów na ścianę) dla budżetu.
- Pulpit (3.4, −8.9), beczka ze zwojami (−4.9, −7.6), latarnia na słupie (−5.4, −9.6), latarnia na żelaznym
  słupku pod gankiem (−1.15, −6.1). **Miejsce NPC: x −2.2..1.8, y −11.0..−7.0** (środek (−0.2, −9.0), twarzą do −Y).
- Render: w Cycles piasek nie oświetla szkła (Neon w Roblox też nie świeci na inne części), stąd bańki nie zalewają
  się światłem jak w v2.
