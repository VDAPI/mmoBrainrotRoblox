# Wpisy do plików wspólnych: swiat.nawiedzone-ruiny v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry (Mroczny Bór, expowisko widm,
PLAN.md §10: „Nawiedzone Ruiny = mgła i widma krążące po ruinach”).

## Kit / import (Data/WorldModels, tools/kit/world_models.py)
- Nazwa modelu: `world_haunted_ruins_01`, plik `v01.glb` (Y w górę, 1 jednostka = 1 stud). 30 936 trójkątów,
  30 siatek (jedna na materiał, `ruiny_<materiał>`), kolory płaskie, bez tekstur. Znacznik
  `world_haunted_ruins_01__ref` (kostka 1 stud w początku układu); przy `world_models.py` dodać
  `'drop': ['world_haunted_ruins_01__ref']`.
- Początek układu = środek dziedzińca na wysokości gruntu. Brama patrzy w glTF +Z (Blender −Y).
  Mur obwodowy 112 × 100 (Blender x ±56, y −50…50); z ziemią x −62…62, y −58…57, wys. do 29.6 (wieża), dno krypty −4.5.
- Grunt jest częścią modelu (`ruiny_trawa`, `trawa2`, `mech`, `ziemia`, `ziemia2`, `plyty`, `liscie`), brzegi opadają
  1.2 pod spód. **W gruncie jest dziura na zejście do krypty**: Blender x 38…46, y 26…40 (gra x 38…46, z −40…−26).
  Teren Roblox w tym prostokącie (i ok. 1 stud wokół) trzeba wyciąć, inaczej zakryje schody.
- Strefy (Blender x, y): brama (0, −50); fontanna (0, −16), misa r 5.9; wielka sala x −22…22, y 14…40, drzwi w
  środku ściany południowej (szer. 6.4), ściana wschodnia zwalona (wyrwa y ≈ 23…30); wieża (−44, 36), r 6.2,
  drzwi na wschód, wyrwa na południe; krużganek x 34, y −30…8, tylna ścianka x 40; studnia (47, −12);
  cmentarz środek (−40, −28), ok. 28 × 28 z płotem (furtka y −41.5, x −42.5…−37.5); krypta x 38…46, y 26…45;
  ruina kuchni x −50…−36, y 2…18. Otwarte place dla widm: dziedziniec ok. 40 × 50, wnętrze sali 40 × 22,
  ogród za krużgankiem, pas za salą (y 42…48).

## Materiały (tablica `MAT`)
- trawa/trawa2/mech/trawa_k/listowie/listowie2/bluszcz/bluszcz2 → Grass; ziemia/ziemia2/liscie → Ground;
  plyty/k_mid/k_dark/k_light/k_ziel → Slate; dachowka → Slate; belki/belki2/kora/kora2 → Wood; zelazo → Metal;
  sztandar/sztandar2 → Fabric; mrok → SmoothPlastic.
- Neon: duch (#6CFFD8, rdzenie latarni i widmowy ogień w kominku), duch2 (#78C8FF), znak (#9CFFE0, wymyślone znaki
  na nagrobkach i nad kryptą: pierścień z kropką, fala z dwiema kropkami, trzy kropki), ognik (#D4FFF6, ogniki).
- `ruiny_mgla` (#9DB8C6): płaty mgły przy ziemi → SmoothPlastic, Transparency 0.6–0.7, CanCollide/CanQuery false,
  CastShadow false. Można je też usunąć i zostawić same emitery mgły z listy niżej.
- Bez cieni (propozycja): mgla, ognik, duch, duch2, znak, bluszcz, bluszcz2, trawa_k, sztandar*.

## Światła (PointLight), Blender (x, y, z) → gra (x, z, −y)
- 21 świateł: kolor zimny zielono-niebieski #6BFFD9 (latarnie, kominek) albo #80CCFF (krypta, otwarty grobowiec).
  Pełna lista z zasięgami: wydruk `LIGHTS` z `build.py`. Najważniejsze: kominek (−17.9, 27, 2.5) zasięg 26;
  latarnie przy ścieżce (±3.6, −41), (±4.2, −28), (±3.8, 8.5) zasięg 18; drzwi sali (±4.2, 12, 7.1) zasięg 14;
  brama (−6, −55, 5.6), (6, −55, 3.4); cmentarz (−37.5/−42.5, −42.7, 3.7); krypta (36.4/47.6, 24.4, 5.3) i dno (42, 39, −1.9).
- W grze wystarczy ok. 12: kominek, 6 przy ścieżce, 2 przy krypcie, 2 przy cmentarzu, 1 w wieży; reszta sam Neon.

## Efekty (programista)
- Mgła: ParticleEmitter (szara-błękitna, duże miękkie cząstki, Rate 2–3, LightEmission 0.2) w 18 punktach z listy
  `FOG` w `build.py` (x, y, z, promień), m.in. fontanna (0, −16), cmentarz (−46, −33), (−33, −22), krypta (42, 36.5, −3.1),
  wnętrze sali (−2, 26), (12, 32).
- Ogniki (`ruiny_ognik`): w grze mogą się powoli unosić (TweenService ±1 stud) albo zostać jako stałe.
- Kominek: słaby emiter zielonkawego „zimnego ognia” (Rate 6). Brak dymu.

## Kolizje
- Ściany: pudełka wzdłuż segmentów (grub. 1.2–1.6) do ich wysokości; wyrwy zostają przejezdne. Wieża: pierścień 16
  pudełek r 6.2, grub. 1.6 (drzwi wschód, wyrwa południe). Łuki, belki, gruz, bluszcz, trawa: bez kolizji albo
  proste pudełka. Fontanna: pierścień 8 pudełek wys. 1.2 (jeden segment niski). Krypta: schody jako 9 stopni
  (klinem), ściany boczne pudełka. Widma latają, więc kolizje dla graczy wystarczą.

## Treść
- Bez krzyży, dzwonnic i prawdziwych symboli religijnych (to dawny dwór: kominek, długi stół, żyrandol, studnia);
  bez krwi. Widma i postacie na renderach są tylko poglądowe (render-only).
