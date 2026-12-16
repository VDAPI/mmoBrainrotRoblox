# postac.zakon_lampy: wpisy do plików wspólnych i uwagi do integracji

Źródła: `tools/postac/stroje/zakon_lampy.py` (warstwy, malowanie, budowa, kość latarni, pomiary),
`zakon_lampy_kit.py` (wagi, atlas, AO, rendery, test przebić; z Kapłana Świtu v4, wątki renderu 1),
`zakon_lampy_geo.py` (z Kapłana v4; poprawki: podszewka ma wagi swojego wierzchołka, czworokąty siatek dzielone na
trójkąty po tej samej przekątnej co podszewka, części wspólne dziedziczą prostokąt podszewki),
`zakon_lampy_paint.py` (z Kapłana v4 + znak lampy i płomienia: `lamp_glyph`, `flame_glyph`, motywy `lamp`, `flame`).
Ciało: `tools/postac/cialo_b.py` v3.

Uruchomienie: `/tmp/bpyenv/bin/python -I tools/postac/stroje/zakon_lampy.py --templates <szablony> --out <dir> --variant v4`
(domyślnie v4; `v1a`, `v1b`, `v2`, `v3` też; `--no-render --fast` = tylko liczby i test przebić; `--preview` = sam arkusz widoków).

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

## Przebicia (v4)
- Test główny bez zmian; v4 dokłada parę latarnia ↔ buty, łydki, stopy, lewa dłoń i przedramię (`vN_pomiary.json` →
  `przebicia.latarnia_vs_nogi_buty`: wierzchołki w środku i najmniejszy odstęp na pozę).
- Spódnica kolczugi +0.05 przy przodzie lewego uda: 3 przebicia w biegu → 0.

## Przebicia (v3)
- Test: wierzchołki stroju wewnątrz części ciała, pozy rest / walk / run (`vN_pomiary.json` → `przebicia`).
  Zostają tylko punkty w pasze (tułowie przeszywanicy, kolczugi i komży nad ramieniem oraz nasada rękawów;
  nakładanie ramienia i tułowia ciała B, zakryte rękawem), ok. 4 punkty w biegu przy kroku (pod kolczugą).
  Latarnia, pasy, naramienniki, karwasze, buty: 0.
