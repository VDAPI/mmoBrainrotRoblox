# Stroje z nagród na ciele B i K (14 sztuk, wersja 3)

**Zasada.** Strój z nagrody to gotowe warstwy jednego stroju płatnego (źródło) bez kilku części, z własną mapą koloru 1024 i
jedną nową sztywną ozdobą. Zero nowych warstw, więc klatki, kształt kobiety i chód są takie jak w źródle. Kobieta: 0 plików
więcej (nosi `lbk_*`/`kbk_*` źródła, ozdobę mężczyzny ustawia i skaluje `AvatarBuild`).

## Pliki do gry

`/mnt/project-files/zespol/postac/K03/pliki/<look>/` (nie w repo). **Import: tylko 14 plików `kb_<look>.fbx`**, tekstury są w środku.

| Plik | Co to |
|---|---|
| `kb_<look>.fbx` | ozdoba `lb_<look>_ozdoba__UpperTorso` w przestrzeni ciała B i znaczniki `kb_<look>__ref/__up/__fwd` (eksporter `roblox_b.py`); materiał niesie mapy niżej; plik wczytany z powrotem i zmierzony |
| `<look>_color.png` | mapa koloru 1024 całego stroju i ozdoby; **alfa = główne sukno** (maska farby i `cloth`) |
| `<look>_maska.png` | ta sama maska osobno, do podglądu (nie importować) |
| `<look>_normal.png` | tylko 8 strojów: `s1_frostwarden` (od v3), `cleric_ashen`, `hunter_ashen`, `warrior_duskwood`, `mage_duskwood`, `s2_alpha`, `s2_tracker`, `wayfarer`; bez wypukłości starego znaku źródła |
| `<look>_ozdoba_metal.png`, `_ozdoba_rough.png` | metal i chropowatość samej ozdoby, 256 (te same UV) |
| `<look>.json` | `id`, `look`, `base`, `off` (małe litery, jak części w `OutfitsB`), `cloth`, `ornament` (kit, piece, part, offset od środka części i rozmiar w osiach Robloksa, trójkąty), `own_normal`, `source_hair` |

**Nazwy.** `tools/studio/import_dyes.luau` przyjmuje w nazwach tylko małe litery i `_`, a id kosmetyków mają cyfry (`s1_`, `s2_`),
dlatego pliki mają własną nazwę `look` (`nag_szron`). Id kosmetyków zostają bez zmian.

## Co musi zrobić kod

**Zrobione 2026-12-26** (`Data/RewardOutfits`, `Util/BodyB`, `AvatarBuild`, `sort_imports`, `import_dyes`; przepis „Strój-nagroda” w `docs/JAK-DODAC.md`).

1. **Dane.** `Data/RewardOutfits` (krewna `StarterOutfits`): `{ cosmetic, look, base, off, cloth, ornament = { kit, piece, part } }`
   z plików JSON. `OutfitsB` robi wpis przez `cutOf`; `cutOf` ma też: odsiać `rigid` i `swing`
   zdjętych części (zostają tylko `lb_pielgrzym_ogon__HoodTail` i `lb_wilcza_skora_ogon__Tail`), skasować `glow`/`glows`
   (`kaplan_switu`, `zakon_lampy`, `mag_szronu`: wszystkie świecą na zdjętych częściach) i dać `hood = nil`, `hair = "all"`
   (`zelazny_lord`, `wydmowy_biegacz`, `wedrowiec` chowają włosy pod nakryciem, którego tu nie ma).
2. **Wygląd warstw** (`dye_<look>`): `ColorMap` z `kb_<look>`, `NormalMap` z `kb_<look>`, gdy je ma, inaczej ze źródła,
   `MetalnessMap`/`RoughnessMap` **zawsze ze źródła** (te z `kb_<look>` są tylko dla ozdoby), `AlphaMode` TintMask,
   `Color` = `cloth` przez `Logic/OutfitDye.tint` albo farba gracza. `import_dyes.luau` zna dziś tylko źródła
   `baza_*` i karty `dye_*`: ma brać źródło z tabeli, a mapę z `kb_<look>`.
3. **Ozdoba.** Swoja SurfaceAppearance z importu, TintMask, `Color` biały; `BodyB.dye` ją omija. `AvatarBuild` bierze ją z
   `OutfitsB.parts` (komplet męski), także przy `womanKit`.
4. **`BodyB.ready`** czeka na `kb_<look>` i `dye_<look>`, inaczej gracz zobaczy strój płatny w jego kolorach.

## Tabela

Trójkąty: ozdoba / cały strój (limit 600 / 12 000). Każdy strój ma inne źródło.

| Strój | `look` | Źródło | Zdjęte | `cloth` | Kolory | Znak z tyłu | Ozdoba | Normalna | Trójkąty |
|---|---|---|---|---|---|---|---|---|---|
| `outfit_warrior_ashen`<br>Zahartowany w Popiele | `nag_popiol_wojownik` | `zelazny_lord` | helm, peleryna | `#7E736C` | odpuszczone brązowe żelazo, szary fartuch | wachlarz 5 ostrzy z żużla przy plecach, żar w pęknięciach blachy | wachlarz ostrzy | źródła | 104 / 8882 |
| `outfit_mage_ashen`<br>Mag Popielisk | `nag_popiol_mag` | `czarnoksieznik` | ciernie, piora | `#443936` | węgiel, ciemny brąz, czerwona miedź | wielka bryła obsydianu nad lewym barkiem, wulkan na pelerynie, żar w pęknięciach na piersi | bryła obsydianu | źródła | 80 / 8208 |
| `outfit_cleric_ashen`<br>Popielny Kapłan | `nag_popiol_kaplan` | `kaplan_switu` | aureola | `#837C77` | szary popiół, rdzawa stuła, miedź | płomień w pierścieniu, 7 świec za karkiem (4 palą się), płomień w medalionie na piersi | jarzmo ze świecami i medalion | własna | 580 / 10842 |
| `outfit_hunter_ashen`<br>Łowca Salamander | `nag_popiol_lowca` | `lowca_nocy` | kusza, chusta | `#7A361C` | rdzawy kaftan, brązowa skóra, czarna pelerynka | gruba, łuskowata salamandra przez lewy bark, mały łeb na piersi, tylne łapy rozłożone, ogon w S po pelerynce | salamandra | własna | 538 / 10148 |
| `outfit_warrior_duskwood`<br>Strażnik Boru | `nag_bor_wojownik` | `zakon_lampy` | drzewce, latarnia | `#2C5342` | głęboka zieleń sosny, stal, kora | jasne drzewo od pasa po kaptur, gałąź dębu nad prawym barkiem | omszała gałąź | własna | 130 / 10856 |
| `outfit_mage_duskwood`<br>Wiedźmi Strój Boru | `nag_bor_mag` | `mag_szronu` | krysztaly | `#253F21` | ciemna zieleń, porosty, bursztyn | trzy duże księżyce, dwa konary rozchylone na boki | dwa konary z grzybami | własna | 390 / 10820 |
| `outfit_cleric_duskwood`<br>Opiekun Kapliczek | `nag_bor_kaplan` | `pielgrzym` | kij, torba | `#787E61` | szary mech, brązowy kaptur | kapliczka z palącą się świecą | kapliczka | źródła | 111 / 10193 |
| `outfit_hunter_duskwood`<br>Leśny Strzelec | `nag_bor_lowca` | `wydmowy_biegacz` | zawoj, luk, szarfy | `#8C753F` | oliwkowy brąz, ciemna skóra | krótka peleryna z wielkich liści dębu: złota przy szyi, zielona u dołu | peleryna z liści i żołędzie | źródła | 502 / 8138 |
| `outfit_s1_frostwarden`<br>Strażnik Szronu | `nag_szron` | `pan_choragwi` | choragiew | `#3E5585` | lodowa stal, granat | płatek śniegu, szron u dołu peleryny, sople tylko na lewym barku; z przodu mały płatek i paprocie szronu | płatek, sople, lód na zapinkach i klamrze | własna | 468 / 10756 |
| `outfit_s2_alpha`<br>Strój Alfy | `nag_alfa` | `wladca_nocy` | kolnierz | `#2A2A45` | czerń, granat, srebro | głowa wilka z profilu na księżycu, jasne grube futro z 6 kłami | wał futra z kłami | własna | 592 / 9373 |
| `outfit_s2_tracker`<br>Płaszcz Tropiciela | `nag_tropiciel` | `wedrowiec` | bagaz, kapelusz | `#BDB29D` | jasny płaszcz, prawie czarna pelerynka, wiśniowy szalik | ciemna łapa z pazurami nad rozcięciem płaszcza, nad nią róg na szaliku; z przodu sznur kłów | róg myśliwski i kły | własna | 409 / 8875 |
| `outfit_s2_wolfnight`<br>Peleryna Wilczej Nocy | `nag_wilcza_noc` | `wilcza_skora` | leb, kolczan | `#3C3D66` | granatowe futro, srebrne końce | cienki sierp ze starego srebra w futrze, trzy gwiazdy malowane na futrze | sierp | źródła | 92 / 8512 |
| `outfit_vip_herald`<br>Strój Herolda | `nag_herold` | `szlachcic` | kolnierz | `#254085` | królewski granat, kość słoniowa, złoto tylko w obszyciach | czerwony proporzec ze złotą koroną na długiej trąbie | trąba z proporcem | źródła | 217 / 10151 |
| `outfit_wayfarer`<br>Płaszcz Wędrowca | `nag_wedrowiec` | `uczen_akademii` | pioro, torba | `#7C6849` | spłowiałe płótno, ceglana pelerynka | gruby koc w paski i miedziany kociołek, łaty | koc i kociołek | własna | 400 / 8648 |

**Broń na plecach.** W grze na plecach nosi się tylko kołczan. Pole ozdoby w kołczanie: `hunter_ashen` 0,12 w v2 (peleryna źródła 2,65; w v3 nie mierzone, ogon i łapa leżą bliżej kołczanu),
`hunter_duskwood` 1,40 (zdjęty łuk źródła 1,36). Pozostałe ozdoby nie spotykają broni, bo te klasy nie mają kołczanu; stroje bez
klasy (`wayfarer`, `vip_herald`, `s1_`, `s2_`) na łowcy z kołczanem przetną go tak jak plecak albo peleryna źródła.

**Wersja 3.** Zmienione pliki: `nag_popiol_lowca`, `nag_tropiciel`, `nag_wilcza_noc`, `nag_bor_wojownik`, `nag_szron`. Nazwy i układ JSON bez
zmian; inne są `offset`, `size` i `triangles` ozdoby (wszystkie pięć), `cloth` tropiciela i `own_normal` szronu (doszedł `nag_szron_normal.png`).

**Kobiecy krój (K04, 2026-12-27).** `nag_popiol_wojownik`, `nag_alfa` i `nag_herold` są wycięte ze strojów tylko męskich (`BODY` = `"m"`),
których nie było na liście `roblox_k.py`, więc kobieta nosiła męski krój. Źródła mają teraz `lbk_*`/`kbk_*` i wpisy w `Data/OutfitsK`; dostępność
strojów źródłowych bez zmian. Pełna lista `--outfits` ma 41 strojów (38 poprzednich, z 4 `baza_*`, i te 3). Paczka `garderoba/do_importu/K04-nagrody-kobiece`,
podgląd z gotowych FBX: `K04/v1_widoki.png`.

## Słabe miejsca

- **`s2_alpha`**: z kamery gracza (1x) księżyc czyta się od razu, wilk dopiero z bliska; but w biegu przechodzi przez pelerynę pod nim.
- **`mage_ashen`**: w biegu z daleka ciemna plama, czyta się głównie bryła na barku; wulkan jest mały.
- `s2_tracker`: krój dalej Wędrowca (zmienił się układ jasne/ciemne, nie sylwetka); szew w pasie przechodzi przez poduszkę łapy, bo między pelerynką a rozcięciem nie ma większego gładkiego pola.
- `hunter_ashen`: ogon leży na środku pelerynki (x 0,1–0,7), bo dalej ręka w biegu unosi ją nad sztywną ozdobę; ClothSway może ją jednak od ogona odsunąć.
- `warrior_ashen`: wachlarz stoi pionowo za karkiem, z boku nad blachą zostaje wąska szpara.
- `s1_frostwarden`: celowo prosty; na naramiennikach zostały dwie małe gwiazdki źródła (siatka), w kolorze blachy.
- W biegu but przechodzi przez długie peleryny na podglądach, tak samo jak w źródle (w grze rusza nimi ClothSway).
- W Studio nic jeszcze nie było sprawdzane.

## Narzędzia

`tools/postac/nagrody.py`: `maps` (mapy), `draft` (szkic), `sheet`, `pair`, `pairs` (arkusze), `pack` (pliki do gry); opis strojów
`tools/postac/nagrody_stroje.py`. Arkusze: `K03/outfit_<id>_arkusz.png`, `K03/obok_zrodla_1.png`, `K03/obok_zrodla_2.png`,
pięć poprawionych w v3: `K03/obok_zrodla_v3.png`.
**Odrzucone.** Warstwa pożyczona z innego stroju: klatki pasują, ale trzeba nowych UV i dwóch plików więcej (on i ona).
