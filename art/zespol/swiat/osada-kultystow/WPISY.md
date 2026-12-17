# Wpisy do plików wspólnych: swiat.osada-kultystow v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry.

## Kit / import (Data/WorldModels, tools/kit/world_models.py)
- Nazwa modelu: `world_cult_village_01` (propozycja), plik `v01.glb` (Y w górę, 1 jednostka = 1 stud).
  18 490 trójkątów, 33 siatki (jedna na materiał, `kult_<materiał>`), kolory płaskie, bez tekstur.
  W GLB jest już znacznik `world_cult_village_01__ref` (kostka 1 stud w początku układu); `world_models.py` dokłada
  własny, więc przy przepuszczaniu przez niego dodać `'drop': ['world_cult_village_01__ref']`.
- Początek układu = środek polany na wysokości gruntu. Front (ścieżka, brama z kamieni) patrzy w glTF +Z
  (Blender −Y). Całość z ziemią: x −38…38, glTF z −34…34 (Blender y), wys. do 22.5 (totem na kurhanie).
  Zabudowa ok. 70 × 60.
- Grunt jest częścią modelu (siatki `kult_trawa`, `trawa2`, `trawa_k`, `mech`, `ziemia`, `ziemia2`): lekko wznosi się
  ku kurhanowi (+1.5 na tyłach), brzegi opadają 1.2 pod spód, żeby wtopić się w teren. `teren-kompozytor` może
  zostawić go jako podkładkę albo zastąpić terenem (Grass/Mud) i zostawić tylko kurhan (`trawa_k`).
- Kurhan: środek Blender (0, 19), promienie 15 × 12.5, wys. 12. Wejście: wcięcie x −3.3…3.3 od y 2 do 12, dno
  schodzi 0.9 w dół, portal (dwa węgary + nadproże) na y 12, ciemny otwór `kult_mrok` (bez wnętrza).
- Proponowane końcówki materiałów (do tablicy `MAT` w `world_models.py`):
  trawa/trawa2/trawa_k → Grass, mech → Grass, ziemia/ziemia2 → Ground, mrok → SmoothPlastic,
  k_mid/k_dark/k_light/k_v → Slate, belki/deski/deski2/drzwi → Wood, strzecha/strzecha2/strzecha3 → Grass
  (strzecha; ewent. Fabric), sztandar/sztandar2/znak → Fabric, sznur → Fabric, kosc → SmoothPlastic,
  pioro/pioro2 → Fabric, wosk → SmoothPlastic, metal → Metal,
  emisyjne (Neon): runa (wyryte znaki), ogien_z, ogien_f (płomienie koszy), plomyk (świece), wnetrze (drzwi chat,
  okienka, poświata w portalu), zar (żar w koszach i misie).
- Bez cieni (propozycja): pioro, pioro2, sznur, kosc, plomyk, ogien_z, ogien_f, runa, znak.

## Kolory (nowe)
- Drewno kultu #3A2A20 / deski #4C392B, #3F3026 / drzwi #2E2219; strzecha #5A5C46, #4E5440, #403C2E.
- Kamień #6E7072, #4E5053, #85878A, fioletowawy #5C5866. Sztandar #33243F z pasem #22202A, farba znaków #D7CCB0.
- Kość #E2D8BE, pióra #24232A / #5E5246, wosk #D8CDB0, metal #232227.
- Neon: znaki #9DFF8A, ogień zielony #5CFF3A, ogień fioletowy #A050FF, płomyk świecy #E4FFA0,
  wnętrze #7E4CB8, żar #C46CFF.

## Światła (PointLight), Blender (x, y, z) → gra (x, z, −y)
- Kosze (4): zielone #80FF59 Brightness duża, zasięg 22, w (±10.0, −15.4, 4.8) i (±10.0, 1.4, 4.9);
  przy każdym słabsze fioletowe #B366FF zasięg 14 (ok. 0.8 st. niżej).
- Misa na ołtarzu: zielone, zasięg 18, (2.2, −6.1, 3.8).
- Portal kurhanu: fioletowe, zasięg 12, (0, 10.8, 1.0). Totem na szczycie: zielone, zasięg 10, (0, 17.0, 18.2).
- Drzwi chat (4): fioletowe, zasięg 10: (−19.6, −13.8, 0.9), (19.9, −15.2, 1.7), (−19.7, 7.2, 2.8), (19.6, 6.1, 2.6).
- Brama z kamieni: zielone, zasięg 10, (−1.5, −26.0, 4.2).
- Świece: kilkanaście małych (zasięg 6, #D9FF99); w grze wystarczy 4–6 z nich. Pełna lista: wydruk `LIGHTS` z `build.py`.

## Efekty (programista)
- Kosze: ParticleEmitter nad każdym koszem (Blender z ≈ 3.5 nad gruntem): płomienie zielone→fioletowe,
  Size 1.2→0.3, Speed 3–4, Rate 12, LightEmission 1; opcjonalnie drobne iskry fioletowe.
- Misa na ołtarzu: mały zielony ogień/para. Portal: bardzo słaba fioletowa mgiełka wypływająca dołem (Rate 2).
- Świece: opcjonalnie migotanie (PointLight Brightness ±10%).

## Kolizje
- Kurhan: przybliżenie elipsoidą/klinami albo teren; wcięcie wejścia trzeba zostawić przejezdne (szer. 6.6,
  dno ok. −0.9 względem gruntu), otwór portalu zamknięty (dekoracja, bez wnętrza – na później instancja/loch).
- Kamienie kręgu (8) i bramy (2): pudełka ok. 2.6 × 1.6, wys. 5–10. Ołtarz: pudełko 7 × 4.4, wys. 2.4.
- Chaty: pudełko ok. 8 × 9 do wys. 3 + klin dachu; drzwi to dekoracja.
- Kosze: walec r 1.2, wys. 3.5. Sztandary, sznur z amuletami, świece, pióra, kości: bez kolizji.

## Zachowanie / NPC (balansista, programista)
- Kultyści w kręgu przy rytuale (§10): miejsca wokół ołtarza w promieniu 4–6 od środka kręgu Blender (0, −7);
  jeden przy portalu kurhanu, po jednym przy drzwiach chat. Wejście do kurhanu – naturalne miejsce na zadanie/loch.

## docs (PROGRESS / SESJE)
- 2026-12-17 swiat R07: Osada Kultystów przy Kurhanie (Mroczny Bór) v01 (Blender, 18 490 trójkątów, ok. 70 × 60),
  znaki kultu własne (Oko w Spirali, Zwój, Łuki, Strumień), czeka na krytyka i kartę;
  montaż `zespol/swiat/R07/osada-kultystow/v01_montaz.png`.
