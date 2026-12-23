# bossy.anim-vaelgrath v2: stan wpisów do wspólnych plików

Ruchy: `src/shared/Data/VaelgrathStyle.luau` (styl `wyvern` w `Data/BipedStyles`), śmierć: `Data/BossMotions`.
Filmy na prawdziwej siatce: `/mnt/project-files/zespol/bossy/R03-animacje/vaelgrath/`.

## 1. Pysk i efekty: naniesione na tej gałęzi (v2)

- `Data/BipedRigs`, JAWS `vaelgrath.actions`: dziesięć nowych ruchów.
- `Data/MotionFx`: osobna tabela `VAELGRATH` (kopia `WYVERN` + jego ataki) pod stylem `wyvern`; `wyvernRegular` bez zmian.
  Uderzenie lawiny siedzi na `wings` (między nadgarstkami na lodzie), bo `front` na dwunożnym to stopy.

## 2. Narzędzie filmowe `tools/anim/film/mobs/sim.luau` (wspólne, nie ruszane)

Boss nie jest w `Data/Monsters`, a pysk (`MeshJaw`) potrzebuje: `FindFirstAncestorWhichIsA`, błędu z `GetBoneByName`
przy braku kości i `cf` kości siatki (`CFrame` z `d.bones` w układzie części). Filmy v2 powstały na lokalnej kopii z tymi
poprawkami i zapisem `akcja@W+hold`; warto wnieść je do wspólnego pliku razem z kopiami pozostałych bossów.

## 3. Braki w silniku i serwerze (nie ruszane)

- Ogon nie ma własnej kości (patrz 4). Opóźnienie ogona i jego bicz wymagają kanału ogona w
  `Logic/BipedMotion`. Opóźnienie szyi działa tylko przez `lag.head`.
- Kołysanie szyi w postawie bojowej nie jest ustawiane stylem (jest oddech; rozglądanie tylko poza walką).
- Wejście: chwila uderzenia jest stała (0,5 s w kliencie), a przejście 0,1 s sprawia, że pierwsze ok. 3 klatki to
  uniesienie z ziemi na wysokość zeskoku. Poprawka: `spawnHit` w stylu i start bez przejścia. Boss pojawia się na
  środku areny, nie przy gnieździe, więc to zeskok pionowy.
- vg_skyShards jest rzucany tylko z ziemi (w locie `onTick` zwraca prawdę, więc wzory tła nie lecą). Dlatego smok sam
  wzbija się na uderzenie skrzydeł; w narzędziu filmowym cast ma domyślnie `flying`.
- vg_frostOrbs wypuszcza 3 kule naraz w W. Kolejne dwa splunięcia (F) są tylko obrazem; równy rytm wymaga `every`.
- Stan `Fallen` trwa dłużej niż `stagger` (3 s): po nim wraca postawa. Potrzebne trzymanie pozy w kliencie.

## 4. Wada modelu (skóra), widoczna na siatce

- Ogon jest w ok. 70% przypięty do lewej stopy (`L_Foot`), reszta do miednicy. Przy kroku lewej nogi ogon się unosi i
  naciąga. Poprawka: przepiąć skórę ogona na `Pelvis` w eksporcie albo w kodzie, jak robi to `MeshJaw` z żuchwą.
- Lewe palce stóp wchodzą do 0,9 studa pod lód w przysiadach (już w postawie 0,4).

## 5. Do sprawdzenia w Studio

- Efekty ruchu (lawina między nadgarstkami, ładowanie w pysku) i śmierć: klon leży 5,2 s, potem rozpada się 2,8 s.
