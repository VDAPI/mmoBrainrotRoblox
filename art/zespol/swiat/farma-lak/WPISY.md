# swiat.farma-lak v02 (2026-12-25, po ocenie krytyka 73)

- `v02.glb` zastępuje `v01.glb` pod tą samą nazwą `world_meadow_farm_01`: 31 925 trójkątów, 87 siatek (jedna na materiał, `farma_<materiał>`,
  największa 4 241), 128 × 125 studów, wys. 48. Początek układu, obrót (180) i skala (1) bez zmian.
- **Układ (Blender):** wejście od −Y ścieżką z koleinami między pszenicą a skoszoną łąką z owcami, pod łukiem z pnących róż na
  podwórze (4, −3), r ok. 19. Na wprost dom (8, 29) z gankiem i szczytem przodem do wejścia, kłos na szczycie; po lewej
  ośmioboczny gołębnik (−21, 22), wys. 48, z biegnącym zającem na wietrzniku; po prawej czerwona stodoła (45, 17) z oświetlonym
  sianem w łukowych wrotach i spichlerz na kamiennych grzybkach (54, −12). Ogród (zachód), kurnik, chlew, ule, sad i dąb za
  domem, stratowane rzepy (−46, 34) z norami i kałużą.
- **Zadania:** narożniki płotu ogrodu dalej na `fence_1..4`; gospodarz (6, −13) i skrzynka (12, −17) na wolnym podwórzu;
  owce z `Kit.life("sheep")` przy (−36, −43) mają wolną łąkę; pole królików i wilków bez zmian.
- **Grunt:** `sheet` rysuje podwórze, ścieżkę, pola i grządki jako cienką skórę, której brzeg schodzi pod trawę: bez ciętych krawędzi.
  Dodatkowe `pads` z `Ground` pod podwórzem, pszenicą i rzepami (h 0), żeby źdźbła trawy Terrain nie przebijały skóry.
- **Kolizje:** lista `SOLIDS` w `build.py` (124 bryły), czyta ją `tools/kit/world_models.py`. Bez kolizji: pszenica, grządki,
  siano na pokosach, zwierzęta, nory.
- **Światła i efekt:** 9 lamp w grze (łuk z róż, podwórze, ganek, gołębnik, stodoła), latarnie na szczytach słupów; dym z komina
  (17,6, 31,7, 34,2).
- **Ozdoby siedzib:** wpis `meadow_farm` w `Dressing.luau` usunięty (wóz, towary, stół): model ma własne; elementów jest teraz 92.
- **Bez krzyży i szubienic:** okna z pionowymi szczeblami, zastrzały w jedną stronę, wrota z desek pionowych, strachy z opuszczonymi
  rękami, wiatraczki z pięcioma deskami, wiadro stoi na cembrowinie, bez belki do wciągania.
- **Propozycja (nie dodane):** droga w `roads` meadows od wylotu ścieżki, mapa (−653, −135), do Kupieckiego Traktu (z ≈ 0).
- **Do sprawdzenia w Studio:** łączenie skór gruntu z trawą Terrain, liczba źródeł światła o zmierzchu.

---

# Wpisy do plików wspólnych: swiat.farma-lak v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Pierwsza wersja, od razu
duża (lekcja z obozów: małe modele 22–32, duże 100).

## Co to jest
Farma na Łąkach: gospodarstwo Bartosza w Szepczących Łąkach (1–20), pierwsze „żywe” miejsce za bramą miasta, które
nękają potwory. Wokół otwartego, ubitego podwórza (wolne dla graczy i gospodarza) stoją:
- **dom** – duży, dwukondygnacyjny dom z muru pruskiego: kamienna podmurówka, tynkowany parter, wysunięte piętro na
  końcach belek stropowych, gruba strzecha z wałkiem kalenicy i dwoma pasami, kamienny komin (dym), ciepłe okna
  z jednym pionowym szczeblem i zielonymi okiennicami, skrzynki z kwiatami, ganek na dwóch słupach z daszkiem
  z gontu, ławki i latarenka przy drzwiach. **Szkielet tylko ze słupów, podwalin, oczepów i zastrzałów pochylonych
  w jedną stronę** – nigdzie nie ma X ani krzyża (okna bez poprzeczki);
- **stodoła** – wysoka, z pionowych desek, ciemny gont, wielkie wrota (lewe skrzydło zamknięte, prawe otwarte na
  klepisko z sianem), otwarte drzwi stryszku z wystającym sianem (bez belki do wciągania), boczne drzwi, latarenka;
- **spichlerz na kamiennych grzybkach** (9 grzybków), kryty strzechą, kamienne schodki odsunięte od progu, worki;
- **kurnik** na nóżkach z drabinką i wiklinowym wybiegiem (7 kur), **chlew** – niska kamienna szopa z gontowym
  daszkiem, błotnisty kojec z kałużą, koryto, 3 świnie, otwarta furtka;
- **studnia** z daszkiem i kołowrotem (lina nawinięta, wiadro STOI na cembrowinie – nic nie wisi), kamienne koryto;
- wóz z sianem (koła z 7 szprychami), bele kostkowe i okrągłe, sągi drewna pod daszkiem z pieńkiem i siekierą,
  beczki, worki, skrzynie, bańki, widły, buda z psem, rabata kwiatów, krzewy;
- **pola** przy ścieżce od traktu (z południa): pole pszenicy (SE, z poletkiem już zżętym i snopkami) i skoszona łąka
  z wałami siana, belami i stogami (SW), obie za płotami z żerdzi (górna żerdź leży na czubkach słupków, nic nie
  sterczy ponad nią), furtka przy ścieżce z latarnią na słupku;
- **ogród warzywny** (W) – 5 grządek: kapusta, marchew, kapusta, dynie, fasola na tyczkach; płot z furtką od podwórza,
  2 strachy na wróble + 1 w pszenicy. **Strachy nie są krzyżem**: rozwidlony kij trzyma barki, korpus z worka w starej
  koszuli, ręce zwisają w dół, słoma z rękawów, worek-głowa, kapelusz;
- **sad** (NE) – 11 jabłoni z jabłkami, padanki, drabina oparta o drzewo, kosze; 2 stare dęby; **pasieka** – 4 słomiane
  ule na ławie pod daszkiem z łąką kwiatów;
- **kąt szkód** (NW) – poletko rzepy stratowane przez króliki, dziki i gobliny: zdeptane i wyrwane rośliny, 5 nor
  królików (kopczyki z czarnym otworem), dzicze błotnisko z kałużą i rozrytą ziemią, ślady racic w stronę dziury
  w płocie, przewrócone słupki i żerdzie na ziemi, zerwane deski płotu ogrodu, porzucony łatany worek goblina z rzepą,
  rozbity kosz, prymitywna włócznia goblina leżąca na ziemi, nadgryzione kapusty.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **25 966 trójkątów** (limit ~30 000, każda siatka < 5 000), 9 obiektów
  `farma_<element>` + sześcian 1 stud `world_meadow_farm_01__ref` w początku sceny (znacznik do ustawienia, nie
  renderować). Każdy obiekt ma własne sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek obiektu =
  środek dołu:
  `dom` 3938, `stodola` 1226, `spichlerz` 994, `zagrody` 1887 (kurnik, wybieg, kury, chlew, świnie),
  `podworze` 3524 (klepisko, ścieżki, studnia, wóz, bele, sągi, latarnie, buda, drobiazgi), `ogrod` 3964 (grządki,
  płot, furtka, 2 strachy), `pola` 4540 (pszenica, łąka, siano, płoty, furtka, strach), `sad` 3856 (jabłonie, dęby,
  pasieka), `szkody` 2037 (kąt szkód).
- Proponowana nazwa: `world_meadow_farm_01` (Data/WorldModels, rola "landmark", mapa `meadows`, `persistent = false`).
- **Zastępuje** proceduralną farmę z `Logic/MeadowsGen/Homes.luau` `farm()`: buildy **"Farmhouse"** (cottage),
  **"Barn"** (`Outside.barn`), **"Farmyard"** (studnia, stóg, wóz, sągi, ława, płot podwórza, ogród z kapustą
  i płotem plecionym, ule, zagroda owiec) oraz z `Logic/MeadowsGen/Dressing.luau` **"TornWattle"** (zerwane płotki
  przy ogrodzie, -611, -220) → `replacesBuilds = { "Farmhouse", "Barn", "Farmyard", "TornWattle" }`,
  `sites = { "farm" }`, `spots = { "farmer" }`. `Kit.rect("building"/"garden")` z `farm()` można zostawić albo
  przenieść na obrys modelu. `Kit.life("sheep")` z zagrody owiec: model nie ma owczarni – owce mogą paść się na
  skoszonej łące (Blender (−36, −43) → mapa (−616, −153)); motyle zostają.
- **Ustawienie:** `at = { x = -652, z = -196 }` (site `farm`), **`rot = 180`**: Blender −Y (ścieżka) → mapa +Z, na
  południe do Kupieckiego Traktu (z ≈ 0). Przy rot 180 Blender (x, y) → mapa (−652 − x, −196 − y). Wtedy:
  - ogród Blender x −51…−31, y −20…18 = mapa x −621…−601, z −214…−176 – **narożniki płotu ogrodu leżą dokładnie na
    kotwicach `fence_1..4`** z `Data/Areas/meadows.luau` (side_fence: „napraw płot” – zerwany odcinek jest na
    północnym boku ogrodu, Blender (−44, 18) = mapa (−608, −214), między fence_1 i fence_4);
  - gospodarz `farmer` = spot(farm, 14, 25) = mapa (−646, −183) → Blender (−6, −13): otwarte podwórze przy ścieżce,
    przodem do przybysza; skrzynka pocztowa (Data/Mailboxes dx 6, dz 4) → Blender (−12, −17), trawa – wolne;
  - dom (12…40, 13.5…26.5) → mapa x −692…−664, z −222…−209; stodoła (−27…−1, 24…44) → mapa x −651…−625, z −240…−220.
- Obrys x −62.2…65.7, y −61…63.1 = **128 × 124 studów**, wys. 30.2 (komin), kalenica domu ≈ 27.6, stodoły ≈ 29.9;
  dno −0.9 (podmurówki i słupki wkopane). Ścieżka wchodzi od −Y przy x ≈ 1 (krawędź y −61): do traktu na z ≈ 0
  brakuje ~135 studów – dobrze dopisać drogę w `roads` meadows, np. `{ points = { -653, -135, -650, -60, -645, 0 },
  width = 8, material = "Ground" }` (koniec przy wylocie ścieżki modelu: mapa (−653, −135)).
- Punkty (Blender): podwórze środek (2, 2), studnia (15, 2), wóz (2.5, 25), drzwi domu (26, 13.5), wrota stodoły
  (−14, 24), spichlerz (47, −9), kurnik (−22, 9), chlew x 45…62, y 8…27, pasieka (16, 55), sad x 24…62, y 38…62,
  kąt szkód x −62…−32, y 20…50, pszenica x 11…62, y −60…−22, łąka x −62…−10, y −60…−26.
- **Otwarte pola** (celowo puste): podwórze x −14…10, y −16…14 (gracze, gospodarz, zadania); kąt szkód (spawn
  królików / dzików / goblinów w zadaniach farmy); trawa między sadem a stodołą x −1…22, y 40…62; skoszona łąka
  (bele można obchodzić).
- Nowe kolory (do `KitColors`; reszta jak paleta stylu C / Przystań Rybaka): trawa `trawa` #62904C, `klepisko`
  #7E6B50, `sciezka` #6E5C45, gleba `gleba` #5F4A36, `gleba2` #4E3D2D, `bloto` #4A3B2C, `kaluza` #3A3A34 (chrop. 0.15),
  ściernisko `stern` #A9A862, `stern2` #B8A65E; zboże `pszenica` #D4B25A, `pszenica2` #E3C877; warzywa `kapusta`
  #7FA05A, `kapusta2` #9BBA6E, `nac` #4E8A3A, `marchew` #D07A32, `dynia` #D88A2E, `dynia2` #B86A22, `fasola` #3F6E35,
  `zdeptane` #8A8A4E; siano `siano` #D2B866, `siano2` #B89C4E, `siano3` #C4A85A; tynk `tynk` #E6DCC4, `tynk2` #D8CCB0;
  stodoła `stodola` #7A4A32, `stodola2` #6A3E2A; `okiennice` #2F5A4E; strzecha `strzecha` #A68C55, `strzecha2`
  #8C7444, `strzecha_l` #7D6738; gont `gont` #4B3A35, `gont_l` #362A26; `wnetrze` #1E1712; strach `kapelusz` #7A6438,
  `szmata` #6E7E9A, `szmata2` #9A5A44, `worek2` #9E8A64; sad `pien` #5A4230, `korona` #3F6E35, `korona2` #4E7E3E,
  `korona3` #5E8A44, `jablko` #C0392B, `jablko2` #D9A23A; ule `ul` #C9A55E, `ul2` #A8873E; zwierzęta `kura` #EDE6D6,
  `grzebien` #B83A2E, `dziob` #E0A030, `swinia` #D9A08E, `swinia2` #B88070.
- Neon: `okno` #F4B862 (okna domu, okienka szczytowe), `ogien` #FFB35C (4 latarenki).
- Światła (PointLight #FFA857, `lamp = true`, zasięg ~14, Blender (x, y, z)): ganek domu (28.4, 13.1, 7.4), wrota
  stodoły (−6.1, 23.5, 8.4), latarnia przy furtce pól (−4.5, −22, 5.4), latarnia przy studni (8.5, −2, 5.4).
  Dodatkowo okna domu jako słabe światła (np. (26, 12.5, 5) i (26, 12, 13.5), zasięg 8).
- Efekt: `fx = { { kind = "smoke", p = { 34.3, 22.3, 30.2 } } }` – dym z komina.

## Teren i kolizje
- **Teren:** model stoi na płaskim poziomie 0 (klepisko, ścieżki, grządki i pola to cienkie płyty 0.05–0.35 nad 0).
  Obecne spłaszczenie `site("farm", 44, 30)` w `Data/Terrain/meadows.luau` jest za małe: powiększyć do **r ≈ 66,
  blend ≈ 24** (albo `ground.samples` z 6 punktów: (0, −50), (−45, −45), (45, −45), (0, 0), (−45, 35), (45, 45)
  i `sink = 0.3` + pad `{ x = 0, y = 0, rIn = 60, rOut = 72, h = 0, material = "Grass" }`). Bez dziur w terenie.
- `avoid` farmy w `Data/Areas/meadows.luau` (`{ x = SITES.farm.x, z = SITES.farm.z, r = 58 }`) powiększyć do
  **r ≈ 80**, a `clear` modelu ≈ 80 (las i kamienie nie wchodzą na pola i sad).
- **Kolizje (proste pudła):** dom (28 × 13 × 17 + ganek), stodoła (26 × 20 × 13, wrota otwarte tylko jako dekoracja),
  spichlerz (pudło na wys. 2.4…9 + schodki), kurnik, szopa chlewu, studnia (walec r 2.5, wys. 2.9), wóz, sągi, bele,
  buda, pnie drzew (walce r 0.6 / dęby 1.3), ławka pasieki. Płoty pól i ogrodu: cienkie pudła wys. 3 (furtki otwarte –
  bez kolizji w przejściu). **Bez kolizji:** pszenica, ściernisko, wały siana, grządki i rośliny, korony drzew,
  strzechy ponad ścianami, kury, świnie, rzeczy w kącie szkód, latarnie.
- Kotwice zadań: `fence_1..4` zostają (narożniki płotu), nic nie trzeba przenosić. Kotwica „stratowany ogród” dla
  zadania z królikami może stanąć w kącie szkód: Blender (−47, 35) → mapa (−605, −231).
- Bez prawdziwych symboli religijnych: brak krzyży (okna z jednym pionowym szczeblem, skrzynie bez krzyżowych listew,
  zastrzały tylko w jedną stronę, płot bez wystających słupków), brak szubienic (studnia bez żurawia, stodoła bez belki
  do wciągania, nic nie wisi), strachy z opuszczonymi rękami; brak krwi.

## docs (PROGRESS / SESJE)
- 2026-12-22 swiat: Farma na Łąkach v01 (Blender, 25 966 trójkątów, 9 obiektów, obrys 128 × 124 st.), montaż
  `zespol/swiat/farma-lak/v01_montaz.png`, GLB do wgrania jako `world_meadow_farm_01.glb`.
