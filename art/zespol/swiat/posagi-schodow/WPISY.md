# Wpisy do plików wspólnych: swiat.posagi-schodow v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry.

## Kit / import (tools/kit/town_models.py, Data/KitColors.luau)
- Plik `v01.glb` (Y w górę, 1 jednostka = 1 stud), 3 niezależne zestawy (węzeł = Model, w środku MeshPart na materiał,
  nazwy `<zestaw>__<materiał>`):
  - `posag_topor` (proponowana nazwa `pass_ashstair_guardian_axe_01`): wojownik z toporem, początek = środek spodu
    cokołu; w GLB stoi w (−18, 0, 4) w grze, obrócony o 8° ku drodze. Wys. 50.2.
  - `posag_tarcza` (`pass_ashstair_guardian_shield_01`): wojownik z tarczą i włócznią, (18, 0, 4), obrót −8°. Wys.
    hełmu ok. 50, grot włóczni 60.2.
  - `schody_brama` (`pass_ashstair_gate_01`): dziedziniec, portal, schody, skała; początek = środek drogi u stóp
    pierwszego stopnia. Droga w górę biegnie wzdłuż +Z w grze (Blender +Y); front patrzy w −Z, czyli na Pustkowia.
- Kolory: bazalt #343A46 / ciemny #1E222A / jasne krawędzie #535B68 / twarz #4A525F, stopnie #565A62, skała #3B404A /
  #30343C, popiół #8D8881 / #6F6A64, szron #AFC2D6, śnieg #DCE5F0, lód #8DB8DA, brąz #6E5A3A, żelazo #1E1E22.
- Neon: `ogien` (latarnie), `plomien` (płomienie mis), `zar` (żar w misach, płomień w herbie nadproża, iskry w popiele).
- Herb wymyślony: dwa szczyty nad płomieniem (droga z popiołu w lody); bez symboli religijnych.
- Światła (PointLight, ciepłe #FFA857), lokalnie dla zestawu, Blender (x, y, z) → gra (x, z, −y):
  - każdy posąg: misa ofiarna (0, −11.1, 2.8), zasięg 22, średnia jasność;
  - `schody_brama`: kosze przed portalem (±11.2, 4.4, 7.6), zasięg 34, duża jasność; latarnie na węgarach
    (±9.6, 9.0, 10.5) i w wąwozie (±8.4, 21.0, 13.1), na balustradzie zakosu (−16.2 / −25.8 / −35.4, 30.5,
    20.9 / 24.9 / 28.9), zasięg 18. Pełna lista: `LIGHTS` w `build.py`.

## Kolizje (dla programisty / teren-kompozytora)
- Przejście: 18 studów (x −9…9) między węgarami i ścianami wąwozu; latarnie wystają 0.5 do środka (16.9 wolne).
  Nadproże od wysokości 19.6.
- Stopnie: wysokość 1.0, głębokość 2.0 (bieg 1: 14 stopni, y 2…30, do z 14). Podest y 30…38, potem bieg 2 w lewo
  (−X, 13 stopni po 2.4) do z 27, zakręt przy x ≈ −40…−48 i początek biegu 3 (5 stopni w prawo, y 38…44); dalej
  schody trzeba dobudować w terenie (zbocze, do Lodowych Szczytów).
- Proste pudełka kolizji: cokół posągu 15.2×15.2×5.9 (×1.06), posąg ok. 16×12×44 nad cokołem, a misy, włócznia,
  sople, zaspy i gruz bez kolizji. Skała `schody_brama__skala*` to tylko styk z urwiskiem; teren ma do niej dojść
  (front skały y ≈ 10, góra 12–20; blok z półkami y 38…54, góra 27–45).

## docs (PROGRESS / SESJE)
- 2026-12-17 swiat R03: Strażnicy Popielnych Schodów v01 (Blender, 9 574 trójkątów na cały zestaw, posągi 50 i 60 z
  włócznią), czeka na krytyka i kartę; montaż `zespol/swiat/R03/posagi-schodow/v01_montaz.png`, GLB
  `zespol/swiat/R03/do_wgrania/posagi-schodow_v01.glb`.
