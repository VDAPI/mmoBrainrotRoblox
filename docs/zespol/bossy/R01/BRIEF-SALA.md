# Brief: sala bossa (R01)

Robisz jedną salę bossa. Przeczytaj: `docs/zespol/bossy/KARTA.md` (kontrakt areny, zakazy, budżety), `docs/zespol/GUST.md`,
`docs/wyglad/STYL.md`, `.claude/agents/modelarz-blender.md`, `docs/ZESPOL.md` §5, audyt bossa
`docs/zespol/lochy/R01/<boss>/AUDYT.md`, dzisiejszą salę: `Data/CaveShapes` (`dungeon_<region>`) i jej moduł
`Logic/CaveDress/*`. Wzór techniki i poziomu (oceniony na 100): `art/zespol/swiat/kuznia-lawy/` (build.py, montage.py,
WPISY.md) i wspólne `art/zespol/kit.py`. Kod innych modeli: `git show origin/main:art/zespol/...`.

## Co oddajesz
- `build.py` (bpy, uruchamiany `python3 build.py`), `v1.glb`, rendery i jeden montaż `v1_karta.jpg` 1280 × 1440:
  na górze widok **z oczu gracza przy wejściu** (kamera w grze (0, 14, 62), patrzy na północ), pod nim widok
  z kamery walki (30 studów za graczem na środku), półlot z góry i zbliżenie głównego punktu.
- `WPISY.md`: co to jest, układ w współrzędnych gry (Blender (x, y, z) → gra (x, z, −y)), lista obiektów z trójkątami,
  kolory i materiały Roblox, Neon, światła, kolizja, które stare elementy z `CaveDress` zastępuje, a które zostają.
- Początek modelu = środek walki, czyli punkt gry (0, 0, -10); Blender −Y = południe (wejście); 1 jednostka = 1 stud.
- Ściany, kopuła i posadzka to teren Roblox: zrób je w scenie jako tło do renderów (kolekcja `TLO`, nie eksportuj), w
  kształcie z `CaveShapes`. Kształt terenu wolno Ci zmienić, jeśli sala na tym zyska: opisz to w WPISY jako propozycję.
- Eksportowane obiekty: `<boss>_<element>`, osobne tam, gdzie gra stawia je wiele razy.
- W renderach postaw sylwetkę gracza (5,5 studa) i prostą sylwetkę bossa (Grimrok 14, Morvane 16, Azgor 16, Vaelgrath ok. 20
  wys. i 40 dł.) w TLE, żeby było widać skalę.

## Technika
- Blender 5.3 `bpy` w python3, już zainstalowany. Rendery: Cycles CPU, 24–32 próbki z odszumianiem, 1280 × 720,
  `scene.render.threads_mode='FIXED'`, `threads = 2` (na maszynie pracuje kilku modelarzy). Próbne kadry 640 × 360.
  Eevee w chmurze nie działa.
- Najpierw duże bryły i kadr z wejścia. Dopiero gdy sylwetka robi wrażenie, detal. Obejrzyj każdy render (narzędzie Read)
  i popraw co najmniej dwa razy, zanim oddasz: pustka, pływające części, przenikanie, za jasna posadzka, brak skali.
- Wersję po uwagach krytyka zapisujesz jako `v2*`.

## Oddanie
Commituj tylko swój folder na swojej gałęzi i wypchnij (`git push -u origin <gałąź>`). Montaż skopiuj do
`/mnt/project-files/zespol/bossy/R01/<rzecz>/`. Nie ruszaj `src/`, nie uruchamiaj Studio. Raport ≤ 15 linii: gałąź i commit,
ścieżka montażu, trójkąty i siatki, co jest podpisem sali, czego nie jesteś pewien.
Stopka commita:

    Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
    Claude-Session: https://claude.ai/code/session_01RZoNmeZG8343jXzuug4CZp
