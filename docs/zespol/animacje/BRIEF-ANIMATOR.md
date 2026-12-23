# Brief animatora umiejętności (obszar `animacje`)

Czytasz najpierw: `docs/zespol/animacje/KARTA.md` (biblia ruchu, twarde reguły), `docs/zespol/GUST.md`,
górny komentarz `src/shared/Data/SkillMotions.luau` (osie stawów), obecny ruch swojej umiejętności w tym pliku
(`grep -n "^motions.<id>"`), jej opis w `src/shared/Data/Skills/<Klasa>.luau` i wygląd efektu w
`src/shared/Data/SkillVfx.luau` (żeby ruch pasował do efektu: pocisk z ręki / kija, obszar pod stopami, skok…),
oraz klatki stanu obecnego `/mnt/project-files/zespol/animacje/R00/<id>_klatki.png` i swój mini-brief w `docs/zespol/animacje/R00/audyt-<Klasa>.md` (pomysły a i b, poza zdarzenia, pułapki;
liczby to punkt startu, pomysł możesz ulepszyć, ale sylwetka zdarzenia zostaje tą zarezerwowaną dla Twojej umiejętności).

## Zadanie
Dwie wyraźnie różne wersje ruchu jednej umiejętności: `art/zespol/animacje/<id>/v1a.luau` i `v1b.luau`
(samodzielne moduły `--!strict` zwracające Motion; pomocnicze funkcje kopiujesz do pliku). Te same zdarzenia
(`hit`/`release`/`land`/`lock`/`loop`) co obecny ruch; zachowaj warianty broni (Łowca: wariant kuszy przy każdym strzale).

## Pozy licz, nie zgaduj: `tools/anim/film/kin.py`
Piszesz `v1a.spec.py`: dla każdego klucza podajesz, gdzie jest dłoń z bronią i dokąd broń celuje (wzniesienie, obrót),
gdzie druga dłoń i gdzie kostki stóp; narzędzie liczy kąty, pilnuje zakresów i zapisuje moduł:
`python3 tools/anim/film/kin.py build art/zespol/animacje/<id>/v1a.spec.py art/zespol/animacje/<id>/v1a.luau` (~1 s).
Opis pól na górze `kin.py`, gotowy przykład: `art/zespol/animacje/mightyStrike/v1a.spec.py`. Stopa, która stoi, ma ten
sam cel kostki we wszystkich kluczach. `kin.py report <film.json>` mierzy gotowy ruch klatka po klatce (też między
kluczami: tam broń potrafi przejść przez głowę). `root` ma dokładnie 4 wartości.
- **Twarz patrzy na cel**: `kin.py` sam liczy szyję w każdym kluczu (pole `look`, domyślnie (0, 0) = cel). Czary w niebo,
  ukłon, spojrzenie na dłoń: podaj własne `look`. Pełne obroty i salta: `look: None` we wszystkich kluczach.
- **`run = true`** w META, gdy obecny ruch nie ma `lock` (umiejętność rzuca się też w biegu): w biegu nogi i `root` zostają
  przy chodzie, więc ręce i talia same muszą czytelnie pokazać czar. Nie dawaj `run` skokom, obrotom i ruchom z `lock`.
- Chwyt spoczynkowy broni sam wygasa na początku i wraca w `recover` (jak na filmie); ostatni klucz niech będzie blisko
  niego. Ruch, który nie rusza prawej ręki, zostawia broń w chwycie.
- Łuk: ramiona licz przez `art/zespol/animacje/aimedShot/luk.py`; kusza: `art/zespol/animacje/heavyBolt/kusza.py`
  (`Hold.braced`: kolba przy barku albo biodrze; `clip()` mierzy przenikanie). Uchwyt z heavyBolt v1a to wzorzec klasy.
- Miecz dwuręczny: `art/zespol/animacje/brutalStrike/oburacz.py` liczy obie dłonie na jednej rękojeści; samo `TWO` w
  `kin.py` gubi lewą dłoń. Ostrze 2h sięga 4,8 studa od dłoni: przy ciosach w dół pilnuj, żeby nie weszło w ziemię.
- Pliki robocze i skrypty trzymaj tylko w `/tmp/<id>_praca/` (inni animatorzy pracują obok, wspólne nazwy się nadpisują).
- Broń przekręca się między kluczami? Solver zaczyna każdy klucz od nowa. Pomocnicy liczący rękę od poprzedniego klucza:
  `weaveRune/runa.py` i `chainLightning/seeds.py` (kij), `piercingArrow/ramie.py` (prawa ręka przy strzale), `charge/taran.py`,
  `fireball/ramiona.py` (obie ręce naraz), `huntersMark/gest.py` (wolna prawa ręka Łowcy; łuk i kusza są w LEWEJ ręce),
  `shieldSweep/tarcza.py` (tarcza: środek, lico, przenikanie), `arrowRain/niebo.py` (strzały w niebo), `heal/dlon.py` (lewa dłoń),
  `sunder/ciag.py` i `bloodlust/lokcie.py` (miecz 2h), `brandOfLight/pietno.py` (buława, z pomiarem), `bladeWhirl/wir.py` i
  `elementalVortex/wir.py` (obroty), `frostTrap/noga.py` (stopa dokładnie na ziemi: przysiad, klęk; w głębokim przysiadzie podaj kolano `knee=(±0.25, 1, -1)`, inaczej „leg short by”), `lastBastion/bastion.py` (broń wbita w ziemię),
  `earthquake/rozkrok.py` (szeroki rozkrok, lot), `venomArrow/jad.py` (strzał z przechyłem),
  `intercept/oslona.py` (tarcza, miecz, klęk bez zapadania palców), `iceBarrier/bariera.py` (obie dłonie na jednej broni),
  `emberShield/oslona.py` (obie ręce z łokciem), `fortuneDice/kosci.py` (buława i kostur w jednym zestawie kluczy),
  `stormArmor/burza.py` (obie ręce z łokciem i pomiar przeskoków; mierz `dump.luau` z fps 120, bo 30 ukrywa przeskoki),
  `battleCry/v1b.spec.py` (machanie mieczem bez kantu do kamery: `side=-1`), `drawBead/muszka.py` (broń na linii oka), `vindicate/sad.py` (szybkie cięcie bez zapadania między kluczami), `counterspell/palm.py` (otwarta dłoń),
  `shieldWall/mur.py` (tarcza przed ciałem, noga bez wykopu przy powrocie), `arcaneTorrent/strumien.py` (ruch z pętlą, dwie ręce na broni),
  `warBanner/drzewce.py` (pięść z tarczą na pionowym drzewcu), `heartseeker/bicie.py` (żywa pętla bez skoku, stopa nie tonie),
  `carnage/szal.py` (ręce, stopy i biodra liczone razem dla całego ruchu, z tarczą i bez), `prayer/modlitwa.py` (klęk i siad, oddech w pętli),
  `stormArrow/burza.py` (obrót całego ciała z łukiem lub kuszą), `wheelOfFortune/kolo.py` (jedne klucze dla buławy i Kostura, przenikanie obu broni),
  `titansWrath/gromy.py` (seria ciosów oburącz, obrót w powietrzu, pomiar filmu), `glacialSpike/oszczep.py` (skupienie z krótką pętlą, potem rzut),
  `falcon/sokol.py` (głowa prosto przy pochylonym ciele, głęboki przysiad), `rebuke/zapora.py` (druga dłoń na trzonku buławy, płaska stopa),
  `advanceOrder/v1a.spec.py` (pionowa broń z boku płazem do kamery),
  `tempest/nawalnica.py` (obie ręce z kijem lub różdżką w ok. 10 s, szybciej niż `burza.py`), `deepFreeze/wieko.py` (bezruch bez kołysania kija),
  `cataclysm/v1a.spec.py` (`body`: głowa prosto przy mocno pochylonym tułowiu i obrocie),
  `immolate/slup.py` (dłonie w układzie postaci, lewa na broni), `lightningLance/lanca.py` (broń dokładnie w cel, dłoń oparta o ziemię, pomiar w biegu),
  `warStomp/tup.py` (przechył ciała na bok, broń na karku), `resurrection/dzwig.py` (pięta przy ziemi, start bez zapadania palców),
  `pyroblast/pozoga.py` (skupienie z krótką pętlą, głowa prosto), `sanctuary/krag_ziemi.py` (jedne klucze dla berła i Kostura, `between()` przeciw zapadaniu stóp),
  `windstep/wiatr.py` (obrót liczony jak poza stojąca, `between()` i `unwind()` dla nóg), `divineIntervention/zaslona.py` (`toes()`: długa tylna noga, nie klęk),
  `meteor/ciezar.py` (lewa dłoń na broni w podanej odległości od prawej),
  `manaShield/zaslona.py` (punkty dłoni w układzie postaci, lewa dłoń na broni), `holyNova/nova.py` (szybsza `burza.py` dla samej buławy, biodra bez przeskoku o 180°),
  `back()` w `frozenOrb/v1a.spec.py` (długa tylna LEWA noga),
  `hammerOfHeaven/kowal.py` (sama buława, druga pięść na drzewcu przez `on()`), `disengage/salto.py` (salto i przerzut, dłoń na ziemi w obrocie, `hold()`: broń w cel),
  `blizzard/zamiec.py` (`ground()`: stojąca stopa nie zapada się między kluczami),
  `judgement/wyrok.py` (ręce z buławą), `wovenShields/splot.py` (szybsza wersja `burza.py`),
  `doubleShot/serie.py` (serie strzałów, oburęczny chwyt kuszy, `flow()`: ręka nie leci przez głowę ani żebra).
- `frostTrap/noga.py`: przy udzie uniesionym poziomo podaj `knee=(0.1, 1, -1)`, bo goleń potrafi się odwrócić. Płaska stopa na koniec: `air=(±0.36, -1.948, 0)`.
- Kapłan: `python3 tools/anim/film/poza_t.py film.json` (film.json z `dump.luau`) szuka pozy „T” (krzyż) w każdej chwili ruchu.
- Wysoki skok albo broń nad kadrem: `film.sh … --headroom 4` dla wszystkich filmów tej umiejętności, także obecnego (`earthquake` już tak ma).
- Kamera `gra` stoi 30° w lewo od osi pleców: o widoczności dłoni decyduje ok. 0,87·x + 0,5·z, nie samo x.
- Z kamery gracza (zza pleców) broń w chwili trafienia nie może się schować za ciałem: to najczęstszy zarzut krytyka.
- Kij wskazuje mniej więcej wstecz wzdłuż przedramienia: przy głowicy 50° w górę dłoń sięga najwyżej ok. 0,6 studa nad bark i stoi po przeciwnej
  stronie niż głowica. Głowica na zewnątrz w prawo z wysoko uniesioną prawą ręką jest nieosiągalna.
- Osobnego wariantu dla Kostura (`smash`) gra nie odróżni od buławy: klucze mają działać z obiema broniami.
- Mag: klucze główne dla różdżki (`<id>#wand`), wariant `staff` dla kija, jak w `firebolt/v1a.spec.py`.

## Pętla pracy (min. 2 przebiegi na wersję)
1. Napisz wersję. 2. `bash tools/anim/film/film.sh /tmp/anim_<id> --no-mp4 --size 320 --views gra,przod,bok -- <id>=art/zespol/animacje/<id>/v1a.luau`
   (z katalogu repo; ~30 s). 3. Obejrzyj `<id>@v1a_klatki.png` (Read). Sprawdź: broń w klatce zdarzenia celuje w cel,
   brak przenikania, stopy, sylwetka z boku i z przodu, różnica a/b. 4. Popraw najsłabszy punkt, powtórz.
   Wariant innej broni: `<id>#sword2h=…/v1a.luau` (albo `#crossbow`, `#spear2h`…). Kilka ruchów naraz w jednym
   poleceniu jest szybsze. Procesor jest wspólny: nie uruchamiaj dwóch renderów naraz.
5. Na koniec film: ten sam skrypt bez `--no-mp4` i bez `--size` (z `--views gra,przod,bok`), wynik skopiuj do `/mnt/project-files/zespol/animacje/R01/`
   (`<id>@v1a.mp4`, `<id>@v1a_klatki.png`, to samo dla b).
6. `v1a_notatka.md` i `v1b_notatka.md`: 3–5 zdań po polsku (pomysł, co widać w której chwili).

Nie ruszasz `src/` ani plików innych umiejętności. Nie commitujesz; Producent integruje.

## Zanim oddasz: częste zarzuty krytyka (R02, R03)
Obejrzyj gęste klatki (co ok. 0,07 s) z kamery gracza i sprawdź po kolei:
- broń albo czarująca dłoń widoczna obok ciała w chwili zdarzenia, ostrze płazem, a nie kantem do kamery;
- żaden staw ani broń nie przeskakuje w jednej klatce (zamach w 0,03–0,07 s, puszczenie rękojeści, powrót);
- pocisk/cios wypada w trakcie ruchu, ręka nie staje przed zdarzeniem; odrzut dopiero po nim;
- stopa stoi płasko (palce nie w górze), z tyłu widać dwie osobne nogi, stopa nie migocze;
- a i b różnią się także zza pleców, nie tylko z boku; sylwetka nie powtarza gotowych ruchów klasy.

Uwaga (2026-12-22): do rundy 5 `render.py` rysował miecz obrócony o 90° względem gry. Teraz jest jak w grze: szerokość
ostrza idzie wzdłuż osi Y dłoni (góra pięści), płaz patrzy w osi X dłoni. Krawędź ma prowadzić cięcie. Pole `flat` w
`charge/taran.py` już to uwzględnia; oceny „kantem / płazem” sprzed poprawki sprawdź na nowych klatkach.

## RAPORT (ostatnia wiadomość)
```
rzecz: animacje.<id>  wersje: v1a, v1b
tytul: <nazwa umiejętności po polsku>
a: <1 zdanie: pomysł wersji a>
b: <1 zdanie: pomysł wersji b>
zmiana: <co naprawiono względem obecnego ruchu>
obrazy: <ścieżki klatek a i b w /mnt/project-files/zespol/animacje/R01/>
budzet: <długość a/b vs obecna, zdarzenia bez zmian: tak/nie>
ryzyka: <max 2>
```
