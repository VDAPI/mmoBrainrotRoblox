# Brief: szkielet i ruch jednego potwora

Czytasz najpierw: `docs/zespol/potwory/KARTA.md`, `docs/zespol/GUST.md`, `CLAUDE.md`, w `docs/ANIM-WZORCE.md` tylko
fragmenty o swoim potworze i rodzinie (grep), górne komentarze swojego silnika i mapy.
Pracujecie w kilku na JEDNYM katalogu repo (`/home/user/mmobrainrotroblox`), każdy na swoich plikach. `ID` = twój potwór.

**Twoje pliki** (już podpięte, dziś zaślepki; tylko te zmieniasz):
`art/zespol/potwory/ID/*`, `src/shared/Data/MonsterRigs/ID.luau` (mapa kości), `src/shared/Data/MonsterStyles/<Nazwa>.luau`
(`return { a = styl, b = styl }`), `tools/anim/rigs/<model>_v2.json`. Rejestry (`QuadRigs`, `BipedRigs`, `RigidRigs`,
`*Styles`, `MonsterAssets`) i git (commit, checkout, stash) są Producenta: nie ruszaj ich. Potrzebna zmiana w silniku =
tylko jeśli twoje zlecenie na to pozwala, inaczej opisz ją w raporcie.
Zepsuty plik psuje film wszystkim: pisz szkic w `/tmp`, sprawdź `lune run`, dopiero potem skopiuj na miejsce.
Zaślepka mapy ma nazwy kości z próby na rysiu; kości-znaczniki z `remodel` (w `MonsterAssets`) muszą zostać w twoim
szkielecie i mieć własne wierzchołki. Każda kość na końcu łańcucha musi mieć wierzchołki (import gubi puste).

## Narzędzia (działają, sprawdzone na rysiu)
- Siatki: `M=/mnt/project-files/zespol/potwory-siatki` (`Monsters.<model>.json`; tylko czytasz, nic tam nie piszesz).
- Szkielet i skóra (~2 s): `python3 tools/anim/rigskin/rigskin.py art/zespol/potwory/ID/szkielet.py --meshes $M --out
  /tmp/rig_ID --view /tmp/rig_ID/skora.png`. Opis pól na górze pliku, wzór: `art/zespol/potwory/lynx/szkielet.py`.
  Obejrzyj `skora.png` (Read): stawy MUSZĄ leżeć w środku kończyn na wszystkich widokach (lewa i prawa osobno, modele
  nie są symetryczne), granice kolorów tam, gdzie zgina się ciało, noga nie zabiera brzucha.
- Film w prawdziwych rigach gry (~10 s na potwora):
  `lune run tools/anim/film/mobs/sim.luau /tmp/rig_ID /tmp/rig_ID/f.json 24 ID:walk,run,attack1` i
  `python3 -I tools/anim/film/mobs/render.py --meshes /tmp/rig_ID --film /tmp/rig_ID/f.json --out /tmp/rig_ID/film --size 260`
  (`--views bok,gra,przod`, `--mp4`). Stany: idle, walk, trot, run, turn, attack1..4, cast, heavy, throw, alert, spawn,
  hit, stun, death albo nazwa akcji. Złota ramka = chwila trafienia. Obecny ruch: ten sam film na `$M`.
  Dłuższy odcinek obejrzyj gęściej (`--cols 12`), a kontakt i śmierć klatka po klatce.

## Praca
1. Szkielet, aż skóra zgina się czysto (film z przesadnym zgięciem każdej kończyny). FBX (`--fbx`) i rig dump
   (`--dump tools/anim/rigs/<model>_v2.json`) na końcu.
2. Mapa kości w `MonsterRigs/ID.luau`.
3. Własny styl w `MonsterStyles/<Nazwa>.luau` (`--!strict`, komentarze po angielsku; nie require'uj QuadStyles /
   BipedStyles / RigidStyles, bo one require'ują ciebie; możesz `require("../../Logic/MotionTimeline")` dla typów).
   Zacznij od najbliższego stylu, ale chód, bieg, ciosy, zdolność, oberwanie, śmierć, spoczynek mają być z twojego gatunku.
   Zostają klucze `abilities`, `throw`, `aggro`, `spawn`, `basic` potrzebne potworom na tym modelu.
4. Dwie wersje: `a` = najlepsza (ta wejdzie do gry), `b` = inny charakter biegu, ciosu 1 i śmierci (ten sam szkielet).
   Film wersji b: `ID@b:run,attack1,death`.
5. Min. 3 przebiegi: film → najsłabszy punkt → poprawka. Sprawdź ślizganie stóp, stopy pod ziemią, przenikanie,
   rozdarcia skóry, klatkę trafienia, czy zwłoki leżą na ziemi.
6. Na koniec do `/mnt/project-files/zespol/potwory/R01/`: `ID@teraz.mp4`, `ID@a.mp4`, `ID@b.mp4` i takie same
   `_klatki.png` (render z `--mp4 --size 420 --views gra,bok --label @a`, stany `idle,walk,run,attack1,attack2,cast,hit,death`),
   `ID.fbx` oraz `Monsters.<model>.json` w podfolderze `rigi/`.
7. Całego zestawu testów nie uruchamiasz (trwa ponad 10 minut; robi to Producent po rundzie).

Procesor jest wspólny dla kilku agentów: jeden render naraz, małe klatki w trakcie. Nie zmieniasz plików innych potworów.

## RAPORT (ostatnia wiadomość, krótko)
pliki; styl; kości; pomysł wersji a i b po jednym zdaniu; co zmienione we wspólnych silnikach
(najlepiej nic); największa słabość, którą widzisz.
