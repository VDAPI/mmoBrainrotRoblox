# miasto.choragwie-uliczne (R29): cztery chorągwie klas, wpisy dla integracji

Zastępują płachty `PLAZA_FLAGS` (`Logic/TownGen/Props.luau`, `FlagWarrior` / `FlagHunter` / `FlagMage` / `FlagCleric`).
Źródło: `build.py v2 [render 1 2 3]`. v1 była tylko próbą (łowca i kleryk ponad budżet), oddana jest v2.

| Prefab | Plik | Trójkąty | Siatki | Sukno | Rąbek i pole godła | Lamówka, frędzle | Godło |
|---|---|---|---|---|---|---|---|
| `city_flag_warrior_01` | `v2_warrior.glb` | 666 | 7 | #9A3A2C | #451915 | #C9A050 | topór dwusieczny |
| `city_flag_hunter_01` | `v2_hunter.glb` | 658 | 7 | #3E7A45 | #1B3A22 | #C9A050 | głowa orła |
| `city_flag_mage_01` | `v2_mage.glb` | 662 | 7 | #35609E | #182B4C | #C9A050 | gwiazda ośmioramienna z okiem |
| `city_flag_cleric_01` | `v2_cleric.glb` | 684 | 7 | #B8963E | #4E3A17 | #EBD79C | wschodzące słońce |

- Osie: Blender (x, y, z) → GLB (x, z, −y); front = Blender −Y = GLB +Z. Maszt w (0, 0), ziemia z = 0.
- Pudło każdej: x −1.0..3.32, y −1.0..1.0, z −0.4..17.75 (4.32 × 2.0 × 18.15; środek 1.16, 0, 8.675). Pivot modelu z importu
  to środek pudła, nie maszt.
- Cokół 2 × 2, wierzch 1.3, schodzi 0.4 w ziemię. Maszt do z 16, grot do 17.75. Sukno x 0.12..3.32, z 5.9..15.4
  (frędzle do 5.4).
- Siatki `flag_<klasa>_<część>__<Materiał>`: `cokol__Slate` #8E8C88, `maszt__Wood` #4A3526, `metal__Metal` #B08D55 (grot, trzy
  obejmy, kołnierz), `plachta__Fabric`, `rabek__Fabric`, `zloto__Fabric`, `godlo__SmoothPlastic` #EFE4C8.
- Kolizja: cokół i maszt; sukno, rąbek, złoto, godło, metal CanCollide false, CanQuery false. Świateł brak.
- Godło stoi na ciemnym polu (żeby kremowe czytało się także na złotym suknie). Na odwrocie jest lustrzane, orzeł patrzy zawsze
  od masztu.
- Rendery: `v2_1.jpg` z oczu gracza, `v2_2.jpg` godła, `v2_3.jpg` odwrót z 50 studów. Mur, bruk, góry i postacie tylko w renderze.

- v3 (po krytyku kapłana): słońce na chorągwi kapłana poprawione w `build.py`, reszta bez zmian; do gry idą `v3_<klasa>.glb`.
