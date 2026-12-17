# Wpisy do plików wspólnych: swiat.chata-wiedzmy v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry.

## Kit / import (Data/WorldModels, tools/kit)
- Nazwa modelu: `world_witch_hut_01` (propozycja), plik `v01.glb` (Y w górę, 1 jednostka = 1 stud).
  14 478 trójkątów, 54 siatki (jedna na materiał, `chata_<materiał>`), kolory płaskie, bez tekstur.
- Początek układu = poziom wody pod środkiem chaty. Chata stoi na palach (pomost na wys. 6, kalenica ok. 24.5,
  komin 29.3). Front (ganek, schody, wysepka, kładka) patrzy w glTF +Z (Blender −Y); kładka kończy się na brzegu
  w glTF z ≈ +64 (Blender y −64), x ≈ −5. Wysepka błotna (siatki `chata_bloto*`, `chata_trawa`) ma płaski wierzch
  na wys. 1.1, środek glTF (0.5, 1.1, 17); teren-kompozytor może ją zastąpić terenem Mud/Grass.
- Pale i trzciny schodzą do −3 pod wodę – woda = woda terenu Roblox (styl C #17585F), nie ma jej w GLB.
- Emisyjne (Neon, osobne siatki): `okno` (okrągłe okno i okna boczne), `wnetrze` (uchylone drzwi), `ogien`
  (latarnie, żar), `plomien`, `wywar` (kocioł + bąble), `eliksir_z/_f/_n/_b/_r` (fiolki: zielone, fioletowe,
  turkusowe, bursztynowe, różowe), `grzyb_sw` (świecące grzyby), `oczy` (oczy sowy).
- Nowe kolory: deski #7A5C40/#6A4E36/#8C6E4E, belki #4A3424, dach (mech) #5C6E3A, listwy #43532C, podbitka
  #4A3828, mech #7C9A48, porost #8FA36A, kość #E4DAC0, kamień #8A847A/#4E4B47/#9C9486, błoto #5A4A38/#4A3D2F.

## Efekty (programista)
- **Dym z komina**: ParticleEmitter w wylocie komina, glTF ≈ (8.5, 27.3, −6.8) (Blender `SMOKE_BASE` (8.7, 6.8, 29.1) minus ok. 1.8 w dół, drukowany w build.py),
  kolor #B4CCA8 (zielonkawy), Transparency 0.4→1, Size 1→3.5, Speed 2–3, Rate 4, wiatr w +X. Kłęby na renderach
  to tylko zastępstwo (`c_smoke`, nie ma ich w GLB).
- Kocioł: opcjonalnie ParticleEmitter bąbli/pary nad `chata_wywar`, kolor #7CFF5A, mały.

## Światła (PointLight), Blender (x, y, z) → gra (x, z, −y)
- Ciepłe #FFA352: uchylone drzwi (0.2, −2.0, 9.5) zasięg 12; okrągłe okno (0.5, −2.6, 18.6) 10; okna boczne
  (7.7, 2.4, 11.6), (−7.2, 5.1, 11.4), (−3.3, 10.5, 11.7) 8; latarnie ganku (−7.9, −6.8, 10.1), (4.6, −6.5, 9.7) 16;
  latarnia klatki (8.4, −19.0, 6.7) 14; latarnia na końcu kładki (−1.7, −23.6, 2.5) 14; latarnia na krzywym słupie
  (−9.2, −42.2, 8.9) 18; latarnia przy brzegu (−9.6, −54.4, 5.8) 18.
- Ogień pod kotłem #FF8030 (−5.6, −15.5, 2.0) zasięg 20; zielona poświata wywaru #73FF59 (−5.6, −15.5, 6.0) 14.
- Słabe kolorowe: półki z fiolkami (−3.8, −3.0, 9.7) zielona, (4.1, −3.0, 9.7) fioletowa, zasięg 8.
- Pełna lista: wydruk `LIGHTS` na końcu `build.py`.

## Kolizje
- Pomost chaty: pudełko x −8.4…8.4, glTF z −10.4…6.6 (Blender y −6.6…10.4), wierzch na 6. Ściany chaty
  pudełko 12×10 do wys. 15, drzwi to dekoracja (bez wnętrza).
- Schody ganku: rampa 3.6 szer. z pomostu (6) na wysepkę (1.1), Blender y −7…−12.5.
- Kładka: szer. 4, wierzch ok. 1.35, przebieg Blender (−5,−64)→(−6.5,−50)→(−1.5,−38)→(0.8,−30)→(0.5,−23.5);
  dwie deski brakują (dziury na 1 stud – do przeskoczenia, nie pułapka).
- Kocioł, klatka (3.8×3.8, wys. 6.6), pieniek: proste pudełka; trzciny, zioła, kości, dym bez kolizji.

## Do zadań (opcjonalnie)
- Klatka z „nieudanym eksperymentem” (człowiek z głową królika) – naturalny NPC/zadanie „uwolnij”, zamek
  z przodu klatki; jeden pręt odgięty.

## docs (PROGRESS / SESJE)
- 2026-12-17 swiat R05: Chata Wiedźmy (Wiedźmie Moczary, Mroczny Bór) v01 (Blender, 14 478 trójkątów, wys. 29),
  czeka na krytyka i kartę; montaż `zespol/swiat/R05/chata-wiedzmy/v01_montaz.png`.
