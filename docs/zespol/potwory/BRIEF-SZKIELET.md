# Brief: szkielet i ruch jednego potwora

Czytasz najpierw: `docs/zespol/potwory/KARTA.md`, `docs/zespol/GUST.md`, `CLAUDE.md`, w `docs/ANIM-WZORCE.md` tylko
fragmenty o swoim potworze i rodzinie (grep), górne komentarze swojego silnika i mapy.
Pracujesz w swoim drzewie git (worktree); wszystkie polecenia z jego katalogu. `ID` = twój potwór.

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
2. Mapa kości nowego modelu z kośćmi-znacznikami + `remodel` w `Data/MonsterAssets.luau`. Gatunek na wspólnym modelu
   (śnieżna pantera = ryś) dostaje to samo.
3. Własny styl ruchu w NOWYM pliku `src/shared/Data/MonsterStyles/<Nazwa>.luau` (`--!strict`, komentarze po angielsku,
   zwraca tabelę stylu; nie require'uj QuadStyles/BipedStyles, bo one require'ują ciebie; typ akcji z MotionTimeline),
   a w tabeli `STYLES` silnika jedna linia. Zacznij od najbliższego stylu, ale chód, bieg, ciosy, zdolność, oberwanie,
   śmierć, spoczynek mają być z twojego gatunku.
4. Dwie wersje: `a` = najlepsza (styl w grze), `b` = inny charakter biegu, ciosu 1 i śmierci (ten sam szkielet; styl
   `<nazwa>B` w tym samym pliku; do filmu podmień chwilowo `remodel.motion`, na końcu wraca `a`).
5. Min. 3 przebiegi: film → najsłabszy punkt → poprawka. Sprawdź ślizganie stóp, stopy pod ziemią, przenikanie,
   rozdarcia skóry, klatkę trafienia, czy zwłoki leżą na ziemi.
6. Na koniec do `/mnt/project-files/zespol/potwory/R01/`: `ID@teraz.mp4`, `ID@a.mp4`, `ID@b.mp4` i takie same
   `_klatki.png` (render z `--mp4 --size 420 --views gra,bok --label @a`, stany `idle,walk,run,attack1,attack2,cast,hit,death`),
   `ID.fbx` oraz `Monsters.<model>.json` w podfolderze `rigi/`.
7. `lune run tests/run.luau` (raz, na koniec; potem tylko to, co padło) i `git commit` na swojej gałęzi. Nie push.

Procesor jest wspólny dla kilku agentów: jeden render naraz, małe klatki w trakcie. Nie zmieniasz plików innych potworów.

## RAPORT (ostatnia wiadomość, krótko)
gałąź i commit; pliki; styl; kości; pomysł wersji a i b po jednym zdaniu; co zmienione we wspólnych silnikach
(najlepiej nic); wynik testów; największa słabość, którą widzisz.
