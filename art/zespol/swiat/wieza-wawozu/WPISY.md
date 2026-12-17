# Wpisy do plików wspólnych: swiat.wieza-wawozu v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry.

## Kit / import (tools/kit/town_models.py, Data/KitColors.luau)
- Nazwa modelu: `pass_wolfgorge_tower_01` (propozycja), plik `v01.glb` (Y w górę, 1 jednostka = 1 stud).
- Początek układu = środek drogi pod bramą, na poziomie drogi. Droga biegnie wzdłuż osi Z gry (Blender Y):
  front bramy (od Łąk) patrzy w −Z (Blender −Y), dalej Bór.
- Siatki: jedna na materiał, `wieza_<materiał>` (22 szt.). Kolory = paleta miasta (baszta/brama/mosty), nowe tylko:
  `wieza_rzezba` #6B4A30 (rzeźbiona głowa wilka), `wieza_plomien` #FF7A1F (płomień kosza, Neon).
- Neon: `wieza_ogien` (latarnie, oczy głowy wilka), `wieza_plomien` (kosz sygnałowy).
- Światła (PointLight, ciepłe #FFA857), współrzędne Blendera (x, y, z) → w grze (x, z, −y):
  kosz sygnałowy (−8.4, −10.1, 40.5) zasięg ~40, jasność duża; latarnie bramy (±9.4, −4.2, 10.0); latarnia przy
  drzwiach wieży (−13.3, −7.5, 9.4); latarnia pod daszkiem platformy (−15.9, −2.4 + 1.6, 36.1); zasięg 16–18.
  Pełna lista: `LIGHTS` w `build.py`.

## Kolizje (dla programisty / teren-kompozytora)
- Przejazd: 18 studów między słupami (x −9…9), prześwit min. 14.6 pod łukiem przy słupach, 16 w kluczu;
  chorągiewki pod łukiem kończą się na 14.2 (tkanina, bez kolizji).
- Skrzydła bramy otwarte, przy ścianach przejazdu (x ±9.4, od 3 do 11.6 za bramą), zwężają przejazd do 17.4.
- Skały `wieza_rock*`, `wieza_mech*` to tylko styk z urwiskiem wąwozu; teren wąwozu ma do nich dojść
  (lewa ściana od x ≈ −24, prawa od x ≈ +17, wysokość ok. 22–30 przy wieży).
- Proste pudełka kolizji: wieża 13×13×31 (środek x −16.9), filar 6×6.4×18.6 (x 10.4…16.4), kładka x −10.4…10.4,
  y −3.2…3.2, z 17…18.6; reszta (balustrady, sztandary, kosz) bez kolizji.

## docs (PROGRESS / SESJE)
- 2026-12-17 swiat R03: wieża strażnicy Wilczego Wąwozu v01 (Blender, 9 132 trójkątów, wys. 54.8), czeka na krytyka
  i kartę; montaż `zespol/swiat/R03/wieza-wawozu/v01_montaz.png`, GLB `zespol/swiat/R03/do_wgrania/wieza-wawozu_v01.glb`.

---

# Wpisy do plików wspólnych: swiat.wieza-wawozu v02 (zastępuje v01)

## Kit / import
- Model `pass_wolfgorge_tower_02`, plik `v02.glb` (Y w górę, 1 j. = 1 stud), 10 998 trójkątów, 24 siatki
  `wieza_<materiał>`, obrys x −30.9…28.0, z (gra) −46.9…12.5, wys. 53.8. Początek = środek drogi pod bramą, front
  (od Łąk) patrzy w −Z gry (Blender −Y).
- Kamień = paleta muru miasta (k_mid/k_light/k_dark/fuga jak `city_wall_02`). Nowe kolory (do `KitColors`):
  `drewno` #6E4A2E, `deski` #8A6240, `belki` #4E3422, `rzezba` #B08250, `tynk` #D8CFBC, `dach` #7A3F2E,
  `listwy` #552C21, `kora` #5A4130, `sloj` #C9A574, `k_v` #9A968E, `skala` #77736B, `okno` #F4B862 (Neon),
  `plomien` #FF7A1F (Neon), `ogien` #FFB35C (Neon).
- Światła PointLight #FFA857 (Blender (x, y, z) → gra (x, z, −y)): kosz sygnałowy (−22.5, −4.5, 48.0) zasięg 60,
  mocny; latarnie bramy (±9.9, −5.3, 9.8), drzwi wieży (−21.8, −7.0, 8.6), latarnia budki (15.0, −15.7, 6.8),
  dwa słupy przy drodze (9.5, −30, 6.9) i (−9.5, −46, 6.9), pod daszkiem czatowni, okna piętra bramy i budki
  (zasięg 10–18). Pełna lista: `LIGHTS` w `build.py`.

## Kolizje (programista / teren)
- Przejazd: słupy bramy x ±8.8 (wewnętrzne lica) → 17.6 szer.; nadproże 16, pod zastrzałami ≥ 14 przy x ±8;
  skrzydła bramy otwarte przy ścianach przejazdu za bramą (x ±8.5, y 3.6…12.5).
- Pudełka: wieża 12×12×44 (środek x −18), filar prawy x 10.6…13.8, y ±4.4, z 0…17.4; piętro bramy x −12…13.8,
  y −5…4.4, z 17.4…31; budka x 16…24, y −19…−10, wys. 14. Balustrady, sztandary, kosz, latarnie bez kolizji.
- Bez ścian skalnych w modelu (tylko 6 małych głazów z mchem przy podstawie); wąwóz robi teren, zbocza mogą
  dochodzić do x ≈ −30 i x ≈ +28 przy bramie.

## docs (PROGRESS / SESJE)
- 2026-12-17 swiat R04: wieża strażnicy Wilczego Wąwozu v02 po ocenie 51 (bez ścian skalnych, jaśniejsze ciepłe
  drewno, wyłom korony czytelny z drogi, brama z muru pruskiego, budka strażników); montaż
  `zespol/swiat/R04/wieza-wawozu/v02_montaz.png`. GLB jeszcze nie w `do_wgrania`.
