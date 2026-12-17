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
