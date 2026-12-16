# postac.zakon_lampy: wpisy do plików wspólnych i uwagi do integracji

Źródła: `tools/postac/stroje/zakon_lampy.py` (warstwy, malowanie, budowa, kość latarni, pomiary),
`zakon_lampy_kit.py` (wagi, atlas, AO, rendery, test przebić; z Kapłana Świtu v4, wątki renderu 1),
`zakon_lampy_geo.py` (z Kapłana v4; poprawki: podszewka ma wagi swojego wierzchołka, czworokąty siatek dzielone na
trójkąty po tej samej przekątnej co podszewka, części wspólne dziedziczą prostokąt podszewki),
`zakon_lampy_paint.py` (z Kapłana v4 + znak lampy i płomienia: `lamp_glyph`, `flame_glyph`, motywy `lamp`, `flame`).
Ciało: `tools/postac/cialo_b.py` v3.

Uruchomienie: `/tmp/bpyenv/bin/python -I tools/postac/stroje/zakon_lampy.py --templates <szablony> --out <dir> --variant v4`
(domyślnie v5; `v1a`, `v1b`, `v2`, `v3`, `v4` też; `ZL_PLAYER=1` = tylko dwie kamery gracza; `--no-render --fast` = tylko liczby i test przebić; `--preview` = sam arkusz widoków).

## v5: latarnia na drzewcu nad barkiem (zastępuje hak u pasa z v1–v4)
- Krytyk 3.8 na v4: latarnia u pasa i kaptur nie czytały się z kamery gracza. v5 przenosi latarnię na krótkie
  drzewce z żelaznym hakiem, przypięte skórzanymi opaskami wzdłuż prawej strony pleców (nowa warstwa `L5_Drzewce`,
  wagi 100% `UpperTorso`, sztywna). Latarnia wisi na haku obok głowy nad prawym barkiem: z obu kamer gracza
  (35 studów, zza pleców i z przodu) jest osobną jasną plamą poza obrysem ciała (jak aureola Kapłana Świtu).
- Kość `Lantern` jest teraz dzieckiem `UpperTorso`, głowa kości = dół haka w (−1.08, 0.82, 3.585) w układzie stroju.
  W grze: `L5_Drzewce` jako sztywny Accessory/MeshPart na `UpperTorso` (np. BackAttachment, Massless, CanCollide
  false), `LanternHook_Att` na drzewcu w punkcie haka, latarnia na `BallSocketConstraint` jak niżej (kąty kołysania
  bez zmian; na zewnątrz = od głowy, w stronę −x). Hak u pasa (`lantern_hook`) w v5 nie istnieje.
- Korpus latarni ~35% większy (skala promienia 2.0, wysokości 1.72; v4 1.5/1.5). Płomień Neon i PointLight: środek
  szkła ok. 0.41 studa nad dnem latarni (przy tej skali), wymiary kropli ×1.3.
- Test par v5 (`vN_pomiary.json` → `przebicia.latarnia_drzewce_pary`): latarnia vs głowa, prawa ręka i dłoń,
  naramienniki, drzewce; drzewce vs głowa, ręka, naramienniki.

## v5: co jeszcze do integracji
- Komża: spódnica w trzech płatach (`komza_skirt` tył, `komza_skirt_fl`, `komza_skirt_fr`) z bocznymi rozcięciami,
  dół rozkloszowany 18%; wagi jak dawna spódnica.
- Kolczuga 0.15 dłuższa (dół −1.13, tył 0.06 krócej za łydkami).

## Latarnia: światło i kołysanie (layered clothing nie ma emisji)
- Warstwa `L5_Latarnia` to sztywny MeshPart (nie layered clothing). W GLB jest skinowana w 100% do własnej kości
  `Lantern` (dziecko `LowerTorso`), głowa kości = czubek żelaznego haka u pasa. v4: hak wychodzi z pasa z tyłu po
  lewej (kąt 50°), czubek w (0.85, 0.84, 0.45) w układzie stroju (v3: x 0.54), łańcuch 0.48 studa dłuższy, więc
  latarnia wisi pod kołyszącą się dłonią (dach ok. z −0.15) i wychodzi poza obrys spódnicy z przodu. Do przodu się nie
  da: każda rzecz na wysokości dłoni w pasie x 0.78–1.1 dostaje dłonią przy wymachu do tyłu (test `lantern_pairs`). Hak (`lantern_hook`) zostaje w `L4_Pas` (sztywno na `LowerTorso`).
- W grze: Attachment `LanternHook_Att` na `LowerTorso` w punkcie głowy kości, latarnia przypięta
  `BallSocketConstraint` (LimitsEnabled, UpperAngle 35°, TwistLimits ±10°) albo, taniej, klientowy skrypt kołysania
  (kąt jak w renderach: spoczynek 0°, chód 14° do tyłu i 4° na zewnątrz, bieg 30° do tyłu i 8° na zewnątrz; sprężyna
  ~2 Hz, tłumienie 0.6). Massless = true, CanCollide = false.
- Płomień: wewnątrz szkła mała część `Neon` (kształt kropli, ok. 0.10 × 0.22 studa, kolor #FFB35C), na środku
  latarni (ok. 0.36 studa nad dnem przy skali 1.5) + `PointLight` (Range 10, Brightness 1.6, Color 255,178,92,
  Shadows false). Szyby są malowane jako świecący bursztyn (rdzeń #FFF2D2 → #FFB35C → #B8501A przy ramce), więc
  latarnia czyta się jako zapalona także bez światła (`v2_roblox_mapy.png`).
- Render kontrolny bez emisji, sheen i światła latarni: `vN_roblox_mapy.png`.

## v4: co nowego do integracji
- Kaptur: `hood_roll` (wałek, rura, sztywno UpperTorso) + `hood` (worek, dwustronny) + `hood_tassel`; wszystko w
  `L3_Komza`, wagi 100% UpperTorso (leży na plecach, nie dotyka rąk).
- Szkaplerz `scap_front` (granat, malowane lampki i płomyki) i podszewka rozcięcia `komza_underlap` w `L3_Komza`,
  wagi jak spódnica komży.

## Paleta (biblia stylu; wyraźnie inna niż Kapłan Świtu)
Len komży #878369 (oliwkowo-szary), granat zmierzchu #1E2A44 / #2B3A5A (kaptur, pasy rąbka), przeszywanica #28354F,
stal #8C9298 / kolczuga #7E858C, skóra #5A3D28 / #76533A / #3B2A1F, mosiądz #B08A4A / #D2B06A, nić #C9A55A,
jedyny ciepły akcent: czerwony wosk #A2442F (pieczęcie; bez plam, bez krwi) i bursztyn szkła #FFB35C.

## Do rejestrów (dyrektor-tech)
- Wpis stroju w garderobie: id `zakon_lampy`, klasa Kapłan, nazwa PL „Zakon Lampy”, EN „Order of the Lamp”
  (klucze Localization do nadania przy integracji).
- Kość `Lantern` nie jest częścią R15: przy imporcie do Roblox latarnię wyciąć z GLB jako osobny MeshPart
  (patrz wyżej); reszta warstw jest skinowana tylko do kości R15.
- GLB w repo jest bez głowy-szablonu (repo publiczne).

## Tekstury
- Atlas koloru 1024 (`vN_atlas.png`), normal 1024 (`vN_normal.png`), MR 512 (`vN_mr.png`: R sheen, G szorstkość,
  B metal; mapa płatów materiału). Kolczuga jest malowana (pierścienie z połyskiem i dziurą, wypukłe w normalu),
  przeszywanica pikowana w romby, len komży ze szwami, załamaniami i kurzem przy rąbku.

## Przebicia (v5)
- Test główny: 14 / 13 / 13 (rest / walk / run), jak w v4 (tylko pacha pod rękawem i 1 punkt spodni w biegu).
  Wstążki pieczęci na naramienniku krótsze i odchylone do przodu (1.5× dłuższe biły w przedramię w biegu: 2 → 0);
  dłuższa kolczuga 0.06 krótsza z tyłu za łydkami (1 przebicie w biegu → 0).
- Latarnia: 0 wierzchołków w ciele; odstęp od głowy ≥ 0.42, od prawej ręki i dłoni ≥ 0.88, od naramiennika ≥ 0.45,
  od drzewca ≥ 0.14; drzewce od głowy 0.26, od ręki ≥ 0.52, od naramiennika ≥ 0.37 (wszystkie pozy).

## Przebicia (v4)
- Test główny bez zmian; v4 dokłada parę latarnia ↔ buty, łydki, stopy, lewa dłoń i przedramię (`vN_pomiary.json` →
  `przebicia.latarnia_vs_nogi_buty`: wierzchołki w środku i najmniejszy odstęp na pozę).
- Spódnica kolczugi +0.05 przy przodzie lewego uda: 3 przebicia w biegu → 0.

## Przebicia (v3)
- Test: wierzchołki stroju wewnątrz części ciała, pozy rest / walk / run (`vN_pomiary.json` → `przebicia`).
  Zostają tylko punkty w pasze (tułowie przeszywanicy, kolczugi i komży nad ramieniem oraz nasada rękawów;
  nakładanie ramienia i tułowia ciała B, zakryte rękawem), ok. 4 punkty w biegu przy kroku (pod kolczugą).
  Latarnia, pasy, naramienniki, karwasze, buty: 0.
