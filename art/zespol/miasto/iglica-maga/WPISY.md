# Iglica Maga v1: wpisy dla integracji (dyrektor-tech)

Model: `v01.glb` (Y w górę, 1 jednostka = 1 stud, środek placu w (0,0,0), front w Blenderze -Y; po eksporcie glTF
front leży na osi +Z pliku: przy wstawianiu sprawdzić i w razie potrzeby obrócić o 180° wokół Y, żeby wejście
patrzyło na ulicę z rynku). Plac ok. 52×52, najwyższy punkt (kryształ nad kopułą) ok. 66 studów.

## Obiekty (nazwy węzłów w GLB)
| obiekt | co to | ruch (propozycja) | pivot (Blender x,y,z) |
|---|---|---|---|
| `iglica_base` | plac, staw (kształt C), kryształy z bruku, dolna wieża, wejście, daszek, lada | statyczny, kolizja z klocków gry | (0,0,0) |
| `fx_beam` | słup światła (rdzeń + 2 półprzezroczyste powłoki) | puls jasności / Beam w grze, bez kolizji | (0,0,0) |
| `anim_top` | unoszona góra: skała, platforma z balustradą, bęben obserwatorium | kołysanie ±0,6 studa w pionie, okres ok. 6 s | (0,0,41) |
| `anim_dome` | kopuła ze szczeliną, luneta, iglica, kryształ | obrót wokół osi pionowej (wolny, ~60 s/obrót), porusza się razem z `anim_top` | (0,0,53) |
| `anim_ring_1..3` | mosiężne pierścienie sfery armilarnej | obrót w płaszczyźnie pierścienia (wokół osi poniżej), różne prędkości | (0,0,50.5) |
| `anim_stone_1..6` | kamienie z runami | orbita wokół osi wieży (r 11,8–12,8) + lekkie kołysanie | środek kamienia |
| `anim_shards` | 5 okruchów skały w szczelinie, w słupie światła | wolny obrót wokół osi pionowej | (0,0,36.5) |
| `anim_lanterns` | 14 lampionów na liściach w stawie | lekkie kołysanie w pionie (±0,1) | (0,0,0.45) |

Osie obrotu pierścieni (w układzie Roblox, Y w górę, przy założeniu Blender (x,y,z) → (x, z, -y)):
- `anim_ring_1` (r 13,6): (0.083, 0.970, 0.227)
- `anim_ring_2` (r 15,6, z małą planetą): (0.740, 0.616, -0.270)
- `anim_ring_3` (r 17,6): (-0.230, 0.839, 0.494)
Obrót wokół tej osi nie zmienia zajętej przestrzeni, więc pierścienie nie wchodzą w wieżę.

## Światła (≤ 6 PointLight, przez LightBudget)
1. Słup światła, środek (0, 0, 36) Blender: fiolet #7A6CFF, zasięg ~24.
2. Okna bębna obserwatorium (0, 0, 48): błękit #4FC3FF, zasięg ~16.
3. Lada kupca pod daszkiem (0, -11, 4.5): ciepłe #FFB45A, zasięg ~12.
4. Staw, dwa punkty po bokach (±13, 3, 1.5): ciepłe #FF9A3A, zasięg ~10.
5. (opcjonalnie) kryształy przy bruku z tyłu (0, 21, 3): fiolet, zasięg ~10.

## NPC
- `vendor_mage` stoi między ladą a drzwiami: (0, -9.6, 1.2) Blender (twarzą do -Y, do gracza).

## Materiały
Bez tekstur. Emisyjne materiały: `glass_violet`, `glass_blue`, `rune`, `fissure`, `crystal_*`, `beam_*`, `lantern*`,
`flame` → w Roblox Neon albo SurfaceAppearance z emisją. `beam_glow`/`beam_haze` są półprzezroczyste (alpha 0,45 / 0,2).
