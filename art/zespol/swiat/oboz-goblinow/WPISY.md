# Wpisy do plików wspólnych: swiat.oboz-goblinow v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), 17 456 trójkątów (cel 15–20 tys.), 10 osobnych obiektów `oboz_<element>`
  (każdy z własnymi slotami materiałów: kolor bazowy + chropowatość/metaliczność, bez tekstur), początek obiektu =
  środek dołu, plus sześcian-znacznik 1 stud `oboz_goblinow__ref` w początku sceny (magenta, do usunięcia
  albo ukrycia po imporcie; `tools/kit/world_models.py` i tak dokłada własny `<name>__ref`):
  `palisada` 3234, `brama` 752 (blaszana korona na belce, grzechotki z garnków i łyżek, 2 latarnie),
  `czatownia` 559 (trójnóg z beczką-gniazdem, gong z garnka), `nora` 582 (skarpa z mchem, drzwi nory herszta),
  `skarb` 2896 (kopiec złota, kielichy, świeczniki, korony, talerze, lustro, tron z aksamitu na skrzyniach,
  3 skrzynie z wyłamanymi zamkami, worki z rozsypanymi monetami), `chaty` 3888 (4 krzywe chaty, jedna na palach,
  jedna z daszkiem jednospadowym, sznur z kradzionym praniem), `kociol` 954 (kocioł na trójnogu nad ogniem, rzepa),
  `woz` 1298 (przeładowany wózek dwukołowy, niedobrane koła), `pulapki` 1427 (4 wnyki, linka z puszkami przed bramą,
  dół przykryty liśćmi, kosz na patyku z monetą), `drobiazgi` 1866 (pochodnie, beczki, skrzynie, łopata i kilof,
  monety na ścieżkach).
- Proponowana nazwa: `world_goblin_camp_01` (Data/WorldModels), miejsce: Szepczące Łąki, Gobliński Obóz / Kopiec.
- Układ: początek sceny = środek obozu. Brama od −Y (Blender) na y = −25 (gra: z = +25), przejście 7 studów
  (słupy x ±3.9). Obrys x −31…31, y −36…32 (gra: z −32…36), wys. 16.8 (czatownia). Pułapki leżą przed palisadą
  (y −27…−36). Tył (y > 20) zamyka skarpa skalna z modelu (`oboz_nora`); teren-kompozytor może za nią podnieść
  pagórek (Kopiec), boki palisady kończą się na y 20.5.
- Nowe kolory (do `KitColors`): deski `deski_s` #7E776A, `deski_z` #6A6E4C, `deski_c` #5A4232; łaty `lata_z` #5E7A3A,
  `lata_m` #B89A3E, `lata_f` #6E4E7A, `lata_r` #9A5A36, `lata_n` #4A6280; blacha #8C8F94, rdza #8A4E2C, miedź #B0683A;
  złoto #DDB24E / #B5852F, srebro #C4C8CE, aksamit tronu #7A2440 / #5A1A30, szkło-klejnoty #C0303E, #3A6EC8, #3EA06A.
- Neon: `ogien` (latarnie, okna chat), `plomien`, `plomien2` (ogień pod kotłem, pochodnie, świece przy tronie).
- Światła (PointLight ciepłe #FFA857; Blender (x, y, z) → gra (x, z, −y)): ogień pod kotłem (−9.5, −6.5, 2.6) zasięg
  ~25; nad skarbem (1.5, 7.5, 8) i przy tronie (−4, 3.1, 4.5) zasięg ~18; pochodnie (−6.5, −19), (6.5, −22.5),
  (−11.5, 6.5), (12.5, 3), (−6, 19), (6, 19.5) na wys. ~6; latarnie bramy (−4.9, −25.6, 5) i (5.3, −25.7, 5.5),
  latarnia nory (−3.4, 19, 3.6), czatownia (−10.5, −22, 15); 3 okna chat. Lista: `LIGHTS` w `build.py`.

## Kolizje / rozgrywka (PLAN §10)
- Zwiadowca stoi w beczce-gnieździe czatowni (środek x −10.5, y −21, podłoga z 11.0); obok gong z garnka → miejsce na
  dźwięk alarmu. Gobliny kręcą się przy kopcu złota (x 1.5, y 12.5) i przy kotle (x −9.5, y −6); herszt na tronie
  (x −4, y 5.8, siedzisko z 3.8). Goblin z workiem ucieka w stronę nory (drzwi x 0, y 19.7, otwór 4.8 × 4.6).
- Pułapki to dekoracja; jeśli mają działać: wnyki (−9, −30.5), (8, −31.5), (−21, −27.5), (20, −27); dół (−15.5, −31);
  linka z puszkami y −29, x −5.5…5.8 (dźwięk przy przejściu); kosz z monetą (13.5, −31).
- Proste pudełka kolizji: palisada (pas 1.0 wzdłuż linii pali), chaty, czatownia (nogi), wóz, kocioł, kopiec złota
  (stożek/półkula), skarpa z norą; drobiazgi, monety i pułapki bez kolizji.

## docs (PROGRESS / SESJE)
- 2026-12-17 swiat R07: Obóz Goblinów v01 (Blender, 17 456 trójkątów, 10 obiektów + `__ref`), czeka na krytyka i
  kartę; montaż `zespol/swiat/R07/oboz-goblinow/v01_montaz.png`.
