# Głowa B w grze: umowa między modelami a kodem

Modele: `tools/postac/glowa/` → trzy pliki GLB (Import 3D) → `ReplicatedStorage.Assets.FaceLooks` (prefiks `face_`):
`face_b_heads` (głowy, oczy, brwi), `face_b_hair` (fryzury), `face_b_beards` (zarost, detale; `beard_stubble` osobno na każdą twarz). Każdy ma trzy znaczniki
jak stary zestaw (`<plik>__ref`, `__up`, `__fwd`: `Util/MarkerFrame`), ten sam układ: środek = środek części Head,
skala = głowa 1,2.

Nazwy siatek: `<grupa>-<rola>[_dol|_gora]`, grupa = id wyboru z `Data/ClassLooks` (te same, zapisane id):
- `face_calm-skin` cała głowa z uszami i szyją (kolor = skóra), `face_calm-eye` obie gałki (kolor = kolor oczu)
- `hair_long-hair_gora`, `hair_long-hair_dol`, `hair_long-hairdark_dol`, `hair_warrior-silver_dol`…: fryzura przecięta na
  wysokości z = 0,14 nad środkiem głowy; pod nakryciem zostaje `_dol`
- `brows_1-hair`, `beard_full-hair`, `beard_full-hairdark`, `detail_circlet-gold`…

Tekstury siedzą w GLB: półprzezroczyste malowanie, które leży NA kolorze części (SurfaceAppearance,
AlphaMode Overlay). Import 3D robi ją tylko siatce z mapą normalnych; głowom, oczom i `beard_stubble` zakłada ją `sort_imports`,
bo tekstura w MeshPart.TextureID zasłania kolor części. Kod ich nie czyści i nie potrzebuje żadnych id.

Zachowanie:
- Część Head zostaje (hitbox, klatka, zaczepy), ale jest niewidoczna, gdy model twarzy z `face_b_heads` jest w miejscu;
  siatki są do niej przyspawane jak dzisiejszy zestaw i rosną z suwakiem głowy.
- Każdy element osobno wraca do starego, gdy nowego jeszcze nie ma: bez `face_b_heads` całość zostaje po staremu (stare
  brody i włosy pasują tylko do klocka), a przy nowej głowie brak danej fryzury = najbliższa nowa.
- Brwi, zarost i detale przesuwają się z twarzą (`Data/HeadB.faces[id]`: przesunięcie w przód i w dół, generowane).
- Malunek: obraz `BodyLooks.paints` jako Decal na `…-skin` (ten sam układ UV od przodu: 2 × 0,552 studa).
- Pod nakryciem głowy: `hair = "all" | "low" | "none"` w stroju (dziś tylko hood / hidesHair).
- Działa w podglądach (ViewportFrame) i w pierwszej osobie, u NPC tak samo.
