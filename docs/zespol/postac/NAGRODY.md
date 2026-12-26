# Stroje z nagród na ciele B i K (14 sztuk)

**Zasada.** Strój z nagrody to gotowe warstwy jednego stroju płatnego (źródło) bez kilku części, z własną mapą koloru
1024 i jedną nową sztywną ozdobą. Zero nowych warstw, więc klatki, kształt kobiety i chód są takie jak w źródle.
**Dane.** `Data/RewardOutfits` (nowa tabela, krewna `StarterOutfits`):
`{ id, cosmetic, base, off = { "helm", "peleryna" }, cloth = "#7D736C", ornament = { kit = "kb_<id>", part = "UpperTorso" } }`.
`OutfitsB` robi z tego wpis przez to samo `cutOf` co stroje startowe; nazwy w `off` to części źródła małymi literami.
**Nowe pliki do importu: 1 na strój, 14 razem, 0 dla kobiety.** `kb_<id>.fbx`: sama ozdoba (do 600 trójkątów, znaczniki
`__ref/__up/__fwd`) ubrana w nową mapę 1024. Z tej mapy powstaje też `dye_<id>` dla warstw źródła.
Normalne, metal i chropowatość bierzemy z kompletu źródła. Kobieta nosi `lbk_*/kbk_*` źródła, a ozdobę mężczyzny
ustawia `AvatarBuild` od środka części ciała i skaluje jak inne sztywne części.
**Mapa.** Alfa mapy = główne sukno (`cloth` albo farba gracza), reszta ma kolor na stałe. Kolory ozdoby leżą w miejscu
zdjętych warstw, dlatego strój ma jeden atlas.
**Kod w kroku 2.** `cutOf`: odsiać też `rigid` i `swing`, skasować `glow/glows` źródła (świeciłaby zdjęta latarnia),
nadpisać `hood/hair`. `AvatarBuild`: ozdoba zawsze z `OutfitsB.parts` (komplet męski), także przy `womanKit`.
`BodyB.ready`: czeka na `kb_<id>` i `dye_<id>`, inaczej gracz zobaczy strój płatny w jego kolorach. `BodyB.dye`: omija
ozdobę; ozdoba ma SurfaceAppearance tylko z mapą koloru, TintMask, Color biały. `tools/studio/import_dyes.luau`: wzór nazwy
ma przyjąć cyfry (`s1_`, `s2_`), źródło brać z tabeli (dziś zna tylko `baza_*`), mapę z `kb_<id>`.
**Odrzucone.** Warstwa pożyczona z innego stroju: klatki pasują, ale trzeba nowych UV i dwóch plików więcej (on i ona).
**Narzędzia.** `tools/postac/nagrody.py` (`maps`, `sheet`, `pair`, `board`), opis strojów `tools/postac/nagrody_stroje.py`.
Mapy, arkusze i JSON: `/mnt/project-files/zespol/postac/K03/` (nie w repo).

## Tabela

Części dodane z innych strojów: żadne. Każdy strój ma inne źródło. Trójkąty: ozdoba / cały strój (limit 600 / 12 000).

| Strój | Źródło (warstwy) | Zdjęte | Dodane | Kolory | Motyw z tyłu | Nowa ozdoba | Czym różni się od źródła | Trójkąty |
|---|---|---|---|---|---|---|---|---|
| `warrior_ashen` Zahartowany w Popiele | `zelazny_lord` | Helm, Peleryna | ozdoba | odpuszczone brązowe żelazo, szary fartuch, miedź | żar w pęknięciach blachy, młot kowalski, nadpalony brzeg | wachlarz 5 ostrzy z żużla z żarem na końcach | bez rogów i czerwonej peleryny, odkryte plecy | 104 / 8882 |
| `mage_ashen` Popielny Arcymag | `czarnoksieznik` | Ciernie, Piora | ozdoba | węgiel i ciemny brąz, czerwona miedź | wulkan z dymem, lawa u dołu | odłamki obsydianu na barkach | bez piór, kości i fioletu | 150 / 8278 |
| `cleric_ashen` Popielny Kapłan | `kaplan_switu` | Aureola | ozdoba | szary popiół, rdzawa stuła, miedź | płomień w pierścieniu, żarzący się brzeg | jarzmo z 7 świecami (4 palą się) | bez tarczy słońca, ciemne plecy | 550 / 10812 |
| `hunter_ashen` Łowca Salamander | `lowca_nocy` | Kusza, Chusta | ozdoba | rdzawy kaftan, brązowa skóra, czarna pelerynka | czarna pelerynka w plamy żaru | salamandra przez lewy bark, ogon na plecach | odsłonięta twarz, bez kuszy | 426 / 10036 |
| `warrior_duskwood` Strażnik Boru | `zakon_lampy` | Drzewce, Latarnia | ozdoba | mech, kora, zielona stal | jasne drzewo z korzeniami, mech na barkach | omszała gałąź dębu z prawego naramiennika | bez latarni na drzewcu | 130 / 10856 |
| `mage_duskwood` Wiedźmi Strój Boru | `mag_szronu` | Krysztaly | ozdoba | ciemna zieleń, porosty, bursztyn | trzy księżyce, drzewa na brzegu | dwa krzywe konary z grzybami | bez lodu, inny obrys barków | 390 / 10820 |
| `cleric_duskwood` Opiekun Kapliczek | `pielgrzym` | Kij | ozdoba | habit w kolorze mchu, brązowy kaptur | sama kapliczka i mech | drewniana kapliczka ze świecą | bez kija, kapliczka na plecach | 111 / 10489 |
| `hunter_duskwood` Leśny Strzelec | `wydmowy_biegacz` | Zawoj, Luk, Szarfy | ozdoba | zielony kaftan, ciemna skóra | głowa jelenia (w połowie zasłonięta) | kołnierz z liści dębu i żołędzi | bez zawoju, łuku i szarf | 332 / 7968 |
| `s1_frostwarden` Strażnik Szronu | `pan_choragwi` | Choragiew | ozdoba | lodowa stal, granat | szron pnący się po pelerynie | sześcioramienny płatek śniegu, sople | bez chorągwi | 450 / 10738 |
| `s2_alpha` Strój Alfy | `wladca_nocy` | Kolnierz | ozdoba | czerń, granat, srebro | wilk wyjący do księżyca | wałek futra z kłami | futro zamiast wysokiego kołnierza | 492 / 9273 |
| `s2_tracker` Płaszcz Tropiciela | `wedrowiec` | Bagaz, Kapelusz | ozdoba | łupkowy fiolet, liliowe obszycia | trop wilczych łap przez cały płaszcz | róg myśliwski ze srebrem i wilczym ogonem | bez kapelusza i bagażu | 248 / 8714 |
| `s2_wolfnight` Peleryna Wilczej Nocy | `wilcza_skora` | Leb, Kolczan | ozdoba | granatowe futro, srebrne końce | rozgwieżdżone futro w świetle księżyca | srebrny półksiężyc z gwiazdami | bez wilczego łba i kołczanu | 180 / 8600 |
| `vip_herald` Strój Herolda | `szlachcic` | Kolnierz | ozdoba | królewski granat i złoto | złota korona | trąba z kremowo-granatowym proporcem | bez kryzy, trąba na plecach | 217 / 10151 |
| `wayfarer` Płaszcz Wędrowca | `uczen_akademii` | Pioro, Torba | ozdoba | spłowiałe płótno, ceglana pelerynka, kurz | przyszyte łaty | zwinięty koc w paski i kociołek | bez przyborów ucznia, podróżny bagaż | 382 / 8630 |

## Słabe miejsca

- **`hunter_duskwood`: najsłabszy.** Pas i liście zasłaniają jelenia, z kamery gracza brak mocnego znaku.
- **`s2_tracker`**: obrys najbliższy Wędrowcowi, róg ma słaby kontrast; w normalnych źródła może zostać stary wzór pleców.
- **`wayfarer`**: skromny znak z tyłu, w normalnych zostaje pieczęć Akademii.
- **`s2_alpha`**: futro z daleka czyta się jako ciemny pas, fałdy tną wilka.
- **`vip_herald`**: proporzec zasłania część korony.
- `mage_ashen`: nazwa „Popielny Arcymag” powtarza nazwę stroju płatnego `popielny_arcymag`; odłamki przypominają ciernie źródła.
- `cleric_ashen`: promienie starego słońca zostają w normalnych. `hunter_ashen`: w biegu ramię przebija pelerynkę.
- Broń na plecach może wejść w ozdobę: wachlarz, płatek, kapliczka, trąba. Do obejrzenia w kroku 2.

## Krok 2 (nie zrobiony)

Kod z góry strony, `Data/RewardOutfits`, spakowanie 14 plików `kb_<id>.fbx`, import, poprawki słabych strojów, arkusze pozostałych
dziesięciu w biegu i z kamery gracza. W Studio nic jeszcze nie było sprawdzane.
