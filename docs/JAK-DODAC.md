# Vaelthorn: jak dodać (przepisy)

> Przeniesione z `CLAUDE.md` (2026-10-20), żeby nie ładować ich do każdej sesji. Szukaj grepem po haśle (np.
> `grep -n "Osiągnięcie" docs/JAK-DODAC.md`) i czytaj tylko swój wpis. Nowy przepis dopisuj tutaj, nie w `CLAUDE.md`.

- **Serwis**: `src/server/Services/XService.luau` z `Name`, `Deps`, `Init(registry)` (bez yieldów), `Start()`.
  Loader sam go znajdzie. Inne serwisy przez `registry.Get("Name")` w `Init`.
- **Kontroler**: to samo w `src/client/Controllers/`.
- **Remote**: wpis w `src/shared/Net/Definitions.luau` (`kind`, `dir`, `rate`, `args`), potem
  serwer `Net.On`/`Net.Handle`, klient `Net.Send`/`Net.Invoke`/`Net.On`. Handlery zwracają `(ok, errorKey?)`.
- **Stan gracza**: serwer pisze przez `PlayerStateService.Set/Update/ArrayInsert/ArrayRemove` (ścieżki
  `{"character", ...}`, `{"account", ...}`); klient czyta `State.Value({...})` (Fusion Value).
- **Okno**: `WindowManager.Register({ id, titleKey, size, hotkey?, build })` (np. w `ScreenController`).
- **Ekran**: moduł w `UI/Screens/` zwracający `(scope, props) -> Instance`; montuje go kontroler.
- **Tekst**: klucz w `src/shared/Data/Localization/pl.luau` i `en.luau`; w UI `Text.T(scope, key, args)`,
  w Computed `Text.get(use, key)`, jednorazowo `Text.now(key)`. Test sprawdza, że klucze z kodu istnieją.
- **Bonus do statystyk** (ekwipunek, pasywki, buffy): `StatService.RegisterModifierSource(name, fn)` zwracające
  `{ key, flat, pct }`, a po zmianie `StatService.Invalidate(player)`. EXP zawsze przez `LevelService.GiveExp`,
  obrażenia/leczenie przez `ResourceService`.
- **Komenda admina** (S23): wpis w `Data/AdminCommands.luau` (kategoria, schemat argumentów) + `run` w module kategorii
  `src/server/Admin/<Kategoria>.luau` + klucz `admin.usage.<nazwa>` (PL i EN). Panel (F8) pokaże ją sam.
- **Zdarzenie bossa dla `/boss cast`**: ataki i wzory z `Data/Bosses` / `Data/BossTuning` są na liście same
  (`Logic/BossCasts`); własne zdarzenie skryptu to wpis w tabeli `events` w `BossScripts/<boss>.luau`.
- **Nowy potwór / boss** (S24): wpis w `Data/MonsterLooks.luau` (plan, kolory, części; wariant regionalny przez
  `inherit`); test pilnuje budżetu części i unikalności w regionie. Podgląd: `/mobviz <id>` albo
  `lune run tools/lookdump.luau out.json <id>` + `docs/miasto/tools/render3d.py`. Prawdziwy model: `docs/ASSETS.md`.
  Po zmianie wyglądu (`Data/MonsterLooks`, pety w `Data/Cosmetics`): `npm run renders` w `wiki/` i commit obrazków z
  `tools/wiki-renders/manifest.json` (S38). Rodzaj w `Data/Monsters` ma `family` (`Data/Families`) i opcjonalnie
  `defence` z cech tej rodziny; boss ma `family` w `Data/Bosses` (S66; `data.spec` pilnuje). S162m: plan ciała w
  `Data/MonsterRelease.KINDS` (skąd wylatują strzały, `Muzzle`; `monstermove.spec` pilnuje), umiejętność, która ma
  przenieść potwora, dostaje `dash` w `Data/MonsterAbilities` (atrybuty `Dash*`, `docs/ANIM-WZORCE.md` §10).
- **Efekt drużyny / osłabienie wroga** (S53): `category` w `SkillEffect` z `Data/BuffCategories` (`own` dla efektów
  na sobie), reguła łączenia w `Logic/EffectStack` (w kategorii najsilniejszy, `own` się sumuje, redukcja mnożnikowo z
  limitem 75%), klucz efektu `(kind, sourceKey, skillId, category)`; każde `Apply` z umiejętności podaje `skillId`.
  Test: `tests/effectstack.spec`.
- **Krzywa poziomu** (S54): kotwice w `Data/LevelCurves` (tożsamość do 20.), odczyt tylko przez `Logic/LevelCurves.at`;
  wiki bierze wartości z `Logic`, nigdy z `LevelCurves`.
- **Linia przedmiotu / cecha broni** (S62): linia w `Data/Bonuses` (`bonus(..., tier)`, pula, `CLASS_STATS`, waga w
  `Data/ItemTraits.affinity`) + statystyka w `Data/Stats` i `StatCalc` albo hak czytany przez `CombatService.Hook`;
  cecha typu w `Data/ItemTraits` (`live = true` dopiero z kodem) + teksty `trait.<id>.name/.line`.
- **Efekt przy trafieniu z przedmiotu** (S63): pole `onHit` cechy w `Data/ItemTraits` i `live = true` (hak
  `TraitDef.hook` z wartością rosnącą trafia do `ItemRoll.itemStats.hooks`; stałe liczby `onHit` idą do linii
  `trait.<id>.line` przez `TooltipModel.traitArgs`), rozgałęzienie w `CombatService.applyTraitEffect`, efekty z
  `skillId = "item"` i stosami przez `EffectStack.restack`; ciosy wtórne z `DealOptions.noProc`; pomocniki i testy w
  `Logic/Traits` / `tests/traits.spec`.
- **Efekt przedmiotu** (S134g): wpis w `Data/ItemEffects` (`fx(id, { tier, class, skill, role, pool, bp, score })`, `bp`
  w kształcie przełomu; klucz zachowania ma odbiorcę w typie umiejętności i nie występuje w jej przełomach ani węzłach,
  `score` = szacunek `ItemScore`) + teksty `itemfx.<id>.name/.line` (PL, EN; `{skill}` i liczby `bp` z
  `ItemEffects.lineArgs`), `tests/itemeffects.spec`. `id` jest trwały (zapis `ItemInstance.fx`), wycofany efekt dostaje
  `replacedBy`; działa przez `Paths.effectiveFor`. Przy zmianie umiejętności przepnij efekty jej roli (DESIGN-18 §0.9).
- **Efekt żywiołu broni** (S65): przepis w `Logic/Traits.elementPlan`, wykonanie w `server/Skills/Elements.luau`
  (umiejętności z `Data/Skills.ADAPTIVE`, Iskra z `ItemTraits.params`), wzmocnienie hakiem `elementRider`; leczenie
  sojusznika spoza umiejętności przez `Context.healFrom`, wybór rannego przez `Context.mostWounded`.
- **Model broni / ikona PNG** (S52): `.glb` przez `tools/weapons/prepare_glb.py` (osie Gripa, `assets/Weapons/<id>.glb`,
  tylko lokalnie) + wpis w `WeaponLooks.assets` (`model`, `length`, `grip`, `hold`; ułożenie typu w `WeaponLooks.MOUNTS`) +
  MeshPart w `Assets.Weapons` (lista właściciela w `docs/ASSETS.md` → „Broń”); próg bez modelu bierze niższy
  (`Logic/ArtTiers`). Ikona: `art/icons/src/<grupa>/<klucz>.png` (`eq/<typ>@<próg>`, `mat/<id>` …; z folderu Graphics
  `tools/icons/import_graphics.py`), potem `py -3 tools/icons/import_png.py` i `npm run data`; testy `artassets` /
  `arttiers`. Umowa plików: `docs/GRAFIKA.md`.
- **Efekt broni** (2026-12-25): styl w `Data/CosmeticStyles` (bez brył: kolor smugi `swing`; warstwa, którą ma być widać zza hełmu, `lead = true`; `few`,
  `prod`, `calm`, `marks`, `spots` w nagłówku pliku). Nowe pole warstwy przepisz też w funkcji `layer()`, inaczej po cichu znika. Efekt sam znajduje ostrze albo
  głowicę (`Logic/WeaponWork`); źle siedzący model dostaje `work` w swoim wierszu. Testy `weaponwork`, `weaponfx` (25 cząstek, 1,6 studa); zdjęcia: `tools/postac/bron/render.py`.
- **Ikona przedmiotu z PNG** (S118): `docs/sessions/IMPORT-GRAFIK.md` (nazwa pliku = id przedmiotu, `quest_<item>` dla
  przedmiotów questowych; `import_graphics.py` sprawdza nazwy z `tools/icons/ids.luau`, wgranie atlasów przez MCP
  `upload_image`, id w `ItemIconSheets.luau`, `import_png.py --check-ids`). Przed wgraniem każdy obrazek oglądany; krew,
  rany i podobne na liście blokad `tools/icons/content_block.json` (oba importery i `npm run art` je pomijają).
- **Grafika interfejsu** (S119): plik według `docs/wyglad/BRAKI-GRAFIK.md` (jedna aktualna lista, `lune run tools/icons/braki.luau`) → `docs/sessions/IMPORT-GRAFIK.md`
  (`tools/icons/import_ui.py`, id w `Data/UiArtSheets.luau`); nowe miejsce w UI: `ArtIcon` (pole `Glyph` = dawny znak,
  test `uiart.spec`) albo `UiArtState.decorate` z kluczem z `Logic/UiArt`.
- **Ikona węzła drzewka** (Ikony drzewek R01): PNG (kafelek ≥ 256 px) do `Graphics\tylko_2d\drzewka\node_<idWęzła>.png`, głowa
  kierunku `dir_<Klasa>_<kierunek>.png`, gałęzi `dir_<Klasa>_<kierunek>_<gałąź>.png` (albo `dir_<Klasa>_<gałąź>.png`),
  potem `import_ui.py --only drzewka` (atlas `skills`) i wgranie arkusza; do tego czasu okno K rysuje dawny znak.
- **Wybór ataku bossa** (S87): `Logic/BossSchedule` (gra i model); stałe bossów poza `Data/Bosses` w `Data/BossTuning`,
  ale linie `local NAZWA = liczba` czytane przez wiki zostają w skryptach.
- **Pociski i zagrożenia do unikania** (S159): wzór w `Data/HazardPatterns` (emitery `bolt` / `lob` / `wave` / `ring` /
  `sweep`, pola w nagłówku `Logic/Hazards`; zapowiedź ≥ `Hazards.MIN_WARN`, prędkość ≤ 70), wygląd po `look` w
  `Vfx/HazardFx`, gest bossa w `Data/BossMotions.patterns` (S159a: styl z `Data/MonsterMotions` z `follow`, dźwięki
  `windSound` / `sound` z grających kluczy `Data/Sfx`, `rides` dla wzoru po ataku; czasy liczy `Logic/HazardGesture`,
  `tests/bossgestures.spec` wymaga gestu dla każdego wzoru bossa). Bossowi przypina się go w
  `BossTuning.patterns` (`replace` ataku, `add` po ataku, `ambient` z fazami i odstępem); rzuca `HazardService.Cast`
  (serwer liczy trafienia, klient rysuje z tego samego ziarna). `tests/hazards.spec` pilnuje zasad i udziału HP Maga.
- **Portal / przejście między mapami** (S25): wpis w `Data/Portals.luau` (layout stawia go przez
  `Prefabs.portalFrom(ctx, id)`); trasa (`Logic/MapRoute`), mapa świata i prowadzenie widzą go same.
- **Karta na mapie świata** (S25): treść w `UI/Screens/WorldMap/Cards.luau` (albo `CreatureCards`) jako spec
  `DetailCard` (sekcje, akcje); ikona w `WorldMap/Canvas.luau` z kategorią z `Logic/MapMarkers` (kolor, kształt,
  chip filtra, `worldmap.cat.<id>` PL i EN; bez stałego napisu, nazwa z `Cards.hint`). Prowadzenie: `NavController.Guide/Walk` z celem
  `UI/NavTarget.Target`.
- **Teren / budowla / nastrój** (Łąki S26, krainy S45–S47) i **jaskinia** (silnik S48–S51): pełny opis pól, narzędzi
  podglądu i fixture'ów w `docs/SILNIKI.md` → „Jak dodać”. W skrócie: kraina = `Data/Terrain/<mapa>` + `Data/Areas/<mapa>` +
  generator `Logic/<Mapa>Gen` w `Logic/WorldGen`; jaskinia = wpis w `Data/CaveShapes` (obowiązkowy) + ubiór
  `Logic/CaveDress/<Motyw>`. Po zmianie dróg/wody/terenu `python tools/arrivals_apply.py`; zmiana kształtu = świadomie
  `lune run tools/fixture_*.luau`.
- **Wnętrze jaskini z Blendera** (jaskinie-R01, 2026-12-23): sztuka w `art/zespol/jaskinie/<co>/` (`cave_<motyw>_*.glb`,
  `place.json`, `light.json`), potem w `tools/kit/cave_models.py` wpisy `PACKS`, `MAPS` (mapa, zastąpione Buildy z
  `Logic/CaveDress`) i `SOLID` (części z kolizją), uruchomienie skryptu, `stylua src/shared/Data/CaveModels`, dwa `require` w
  `Data/CaveModels/init.luau`. Zmiana kształtu jaskini: `lune run tools/maps/fixture_caveshapes.luau`. Pola `place.json`: `p`,
  `rot`, `s`, `paint`, `lights`, `lod: "fine"` (ozdoba klienta), `posts` (niewidzialne filary w studach mapy).
- **Sala bossa z Blendera** (bossy-R06, 2026-12-23): jeden GLB i jeden JSON rozmieszczenia w `art/zespol/bossy/sala-<boss>/`, wpis w
  `HALLS` w `tools/kit/boss_halls.py` (mapa, materiały slotów, zastąpione Buildy, kolizja, lampy, światło), uruchomienie skryptu, `stylua
  src/shared/Data/CaveModels`, dwa `require` w `Data/CaveModels/init.luau`, teren w `Data/CaveShapes`, `lune run
  tools/maps/fixture_caveshapes.luau`, mapa w `tests/bosshalls.spec`. Element świecący w walce: `sign` + `HallSign` w skrypcie bossa;
  lampa przy każdej kopii: `lamps`; cząsteczki dressingu do wyłączenia: `still`.
  Podgląd: `lune run tools/maps/caveview.luau <mapa> v.json 2 models`, `caveview.py v.json out --pack <paczka> --cam …`.
- **Rzeźba mapy w oknie M** (2026-12-08): mapa z terenem w `Logic` dostaje ją sama, gdy nie ma malowanego obrazu w
  swoim aktualnym kadrze. Nowa rodzina terenu: źródło w `MapRelief.source` (`sample`, `materialAt`, `waterOf`; brzeg
  krainy z `info.rim`). Kolory materiałów z `MapLooks.terrainColorsOf`; nowy rodzaj kształtu szkicu, który rysuje ziemię
  (nie budowlę), dopisz do `LAND` w `UI/MapSketch`, inaczej leży nad rzeźbą.
- **Brzeg mapy** (2026-12-08, Łąki): `rim` w `Data/Terrain/<mapa>` (punkty konturu, `canyons` do portali, `calm` przy
  portalach i jaskiniach, profil podnóża/klifu/szczytów) → `Logic/MapRim`; funkcja wysokości dodaje `rim.lift`, materiał
  ma gałąź `info.rim > 2`, generatory sadzą tylko gdy `rim.inside`, warstwa mapy stawia `Build.rimWalls(rim.walls())`,
  zapis terenu z `topOf` (`blockTop`). `Maps.size` = 2 × `HALF`; `spawnFrame` w `Data/Areas` trzyma stare grupy potworów.
  Podgląd: `lune run tools/maps/regiondump.luau <mapa> m.json 8 builds` + `python tools/maps/regionmap.py m.json m.png --overlay`.
  Regiony (Mroczny Bór, Popieliska, Mroźne Szczyty): to samo przez `Logic/RegionTerrain` (`rim` w kształcie, wzrost w
  `raw`, więc płaskie miejsca poziomują też kanion), `portals` w kształcie (czyta `Data/Portals`), `rimTrees` (drzewa na
  zboczach), reguły materiału `minRim`/`maxRim`, `moods` (wyższy/niższy brzeg w kółku), `peaks.terrace` (tarasy mes),
  `calm` z czwartą liczbą (wąskie podnóże przy jaskini), `WorldGen/RimScree` (głazy u stóp), `Flora` `outer` (drzewa
  pierścienia bez ruszania starego kwadratu). Test `tests/regionrim.spec` wypisuje wszystko, co wyszło poza ląd.
- **Quest poboczny** (S27): wpis w `Data/Quests/Side.luau` (`side(...)`: giver, turnIn, arc, pages, requires,
  cele `use`/`deliver`/`kill` z `area`…) + teksty `quest.<id>.title/.p1..pN/.progress/.done` (PL i EN); nowy NPC w
  `Data/Npcs` (`townsfolk` / `meadowsfolk`, miejsce w mieście w `Data/Town/npcExtra`); interakcja = kotwica
  `questAnchors` w `Data/Areas/<mapa>` + efekt w `QuestAnchorController` (rzecz widoczna przed użyciem: `Logic/QuestThings`). Reguły w `Logic/SideQuests`, testy w
  `tests/sidequests.spec`. Admin: `/side`, `/anchor`, `/npc`.
- **Umiejętność: animacja / efekt / przełom** (S28): animacja w `Data/SkillMotions` (klucze póz, `hit`, `lock`;
  podgląd bez Studio: `lune run tools/diag/posedump.luau out.json <skillId>` + `render3d.py`), wygląd w `Data/SkillVfx`
  (składniki z `client/Vfx/Library`), przełomy `breakpoints = Build.bp2({ a = {...}, b = {...}? }, { a = {...}, b = {...}? })`
  w `Data/Skills/<Klasa>` ze słownika w `Data/Skills/Types` + teksty `skill.<id>.bp5/.bp10` (A) i `.bp5b/.bp10b` (B);
  serwer, opis i wiki biorą umiejętność z `Skills.effective(skill, rank, choices, mods)` (ROZWOJ 2.7), gracz przez
  `Paths.effectiveFor`. Każda aktywna umiejętność ma `delivery = "melee" | "ranged"` (S64; `data.spec` sprawdza regułę
  z `docs/STATY.md` 6); odnowienie zawsze przez `Skills.cooldown`. Stawy postaci graczy to `AnimationConstraint` (nie `Motor6D`).
  Tekstury efektów (S112): rejestr `Data/VfxTextures` (generator `tools/vfx/make_textures.py`, `art/vfx/`), właściwości
  tylko przez `client/Vfx/Textures`, uchwyty `Pool.holder`; nowe składniki `impactFlash`, `sparks`, `groundDecal`,
  `smokePuff`, `magicCircle`, `ringWave`, pola `SkillVfx` `decal` / `circle` / `sparks` (`docs/ANIMACJE.md` §8).
  Obraz widać dopiero po załadowaniu (R18): poza `Vfx/Textures` wołaj `TextureLoad.hold` po ustawieniu `Texture`; instancja budowana na serwerze i
  noszona przez postać dostaje tag `VfxTextures.TAG`, a kod włączający ją pyta `TextureLoad.held`.
  Prawdziwy klip (S113): `SkillMotions.<id>.clip` / `AttackMotions.motions.<ruch>.clips` / `clipsByWeapon` (`{ id, hit =
  "Hit", hitTime? }`, znacznik `Hit`, prędkość z `Logic/ClipFit`, zapas: poza z kodu; `docs/ANIMACJE.md` §6); czas
  trafienia ataku tylko z `AttackMotions.SERVER_HIT`, pozy ataku podgląda `lune run tools/diag/posedump.luau out.json attack:all`.
  Strzały Łowcy (S115): funkcja kluczy na `ShotRig` (`BOW`, `CROSSBOW`, wariant `crossbowOf`), puszczenie w `release`;
  pola `SkillVfx` `launch` / `strike`, składnik `snare`, dźwięki faz `skill.<id>.trigger` /
  `.wave` (`docs/ANIMACJE.md` §12).
  S114: czasy serwera przypięte w `tests/fixtures/skill_timing.luau` (wiersz nowej umiejętności dopisuje się ręcznie);
  warianty ruchu `SkillMotions.<id>.variants` (`variant({ weapon?, hits?, move?, keys })`, bez zdarzeń, `SkillPose.pick`);
  wpis `SkillVfx` w trzech warstwach i z innym podpisem niż reszta klasy (`tests/SkillLooks`: nowy składnik dostaje
  warstwę i koszt), klucz dźwięku `skill.<id>` w `Data/Sfx`; znaczenie `n` zdarzenia tylko przez `Logic/SkillFxWave`.
  Podpis umiejętności (2026-12-08/09): kawałki `<id>_…` w `client/Vfx/SkillFx/<id>` z kosztem w `Data/SkillFx/<id>`
  (`tests/sgvfx.spec`), narzędzia w `Vfx/SgKit`; szybki łuk lub spirala (ponad ~10 rad/s, np. zamach, wir) to
  `SgKit.ribbon(…, { beams = n })` (wiązki do pół obrotu każda, gładkie przy każdym FPS; koszt 2 wiązki na kawałek,
  1 z `coreOnly`), wolniejsze i proste smugi zostają na `Trail`. Łuk zamachu, który w chwili trafienia jest już w
  połowie, dostaje `pre` (sekundy łuku narysowane przed trafieniem, z czasów `Data/SkillMotions`). Czerwień nie jaśnieje
  ku bieli (to róż: `white = 0`, jasny koniec ku `EMBER`/`HOT`; rozjaśnianie przez `SgKit.lighten`, które czerwień
  prowadzi ku złotu), a tekstura `darkSpark` (kropla) nigdy w czerwieni (krew; `sgvfx.spec` pilnuje Wojownika i szkoły
  furii), tak samo ciemna czerwień i czerwono-czarny dym (poświata furii `FURY`, dym `ASH`). Światło kawałka liczy
  się w jego koszcie: umiejętność z własnym światłem nie dostaje światła `Juice` (`SkillJuice.ownLight`). Runa i inny obrazek na ziemi bez symboli religijnych
  (krzyż, heksagram, oko w trójkącie, cztery jednakowe ramiona); przerysowany obrazek do czasu wgrania: `id = ""`
  i `stand = "<wgrany klucz>"` w `Data/VfxTextures`.
- **Okno umiejętności** (S139): drzewko puli i szczegóły tylko z `PathView.poolView` / `skillDetails` (rezerwacja przez
  `PathView.planned`), kafelek `SkillsWindow/Tile`; nowa umiejętność dostaje `skill.<id>.short` (PL, EN, ≤ 60 znaków,
  najwyżej jeden placeholder z `values`), nowe pole `values` etykietę `skills.field.<pole>` (`localization.spec`).
- **Podpalenie Ognia / ocalenie** (S140): stosy przez pole `burnStacks` (`add.burnStacks` w przełomach) i
  `CombatService.ApplyBurn` (jeden wpis `Burn.KEY` na celu, `uncapped`), reguły tylko w `Logic/Burn` (`cap`, `add`,
  `tick`, `stackBonus`, `vsBurning`, `detonate`, `phoenixSave`); lustro w `tests/SkillModel` (`applyBurn`), test
  `tests/burn.spec`. Wariant buildu wzorcowego Maga jednego żywiołu: `ReferenceBuild.weapon.element`.
- **Chłód Lodu** (S141): reguły tylko w `Logic/Chill` (licznik `chillToFreeze`, `onFreeze`: zamrożenie lodu na bossie
  to `deepChill` gracza, `vsFrozen`, `shatterMul`); każde zamrożenie lodu przez `ctx.applyEffect` / `ctx.freeze`,
  odwet tarczy przez tabelę `RETALIATIONS` w `CombatService`; ruchomy krąg `travel`, efekty każdej fali `waveEffects`,
  narastające spowolnienie `SkillEffect.maxStacks`; lustro w `tests/SkillModel` (`chillHit`), test `tests/chill.spec`.
- **Kusza Łowcy / zwieńczenia Łowcy** (S144): reguły kuszy tylko w `Logic/Crossbow` (`tipFor`, `tipReady`, `venomMul`,
  `cdrFor`; trucizna grotów przez `CombatService.ToxicTip`), unieruchomienie, które na bossie spowalnia, przez
  `SkillEffect.bossSlow` i `Logic/Snare`, Martwe Oko w `Logic/DeadEye`; lustra w tabeli `Hunt` w `tests/SkillModel` (plik
  na limicie 200 lokalnych: nowe pomocniki w tabelach), test `tests/crossbow.spec`.
- **Szkoły Kapłana** (S145): reguły tylko w `Logic/Faith` (`mostWounded`, `rayHeal`, `ward` Światła Przewodniego,
  `zealCut` / `zealShortens` Gorliwości tylko dla puli `hammer`, `brandShare` Wędrującego Piętna, `interrupts` Upomnienia;
  stałe `Data/Skills.FAITH`); przerwanie kanału wroga zdarzeniem `"interrupt"` w `Logic/Channel` (`services.Interrupt`,
  nigdy kanał bossa); lustra w tabeli `Hunt` w `tests/SkillModel`, test `tests/faith.spec`.
- **Leczenie / tarcza umiejętności** (S69): pola `values.healHp` / `healMag` (`shieldHp` / `shieldMag`), kwota tylko
  przez `Skills.healAmount` (serwer `ctx.healAmount`, podpowiedź `SkillInfo.healLine`); pole leczenia przez `ctx.healZone`.
- **Losowe wzmocnienie / kanał** (S70): ściany kości to efekty z `face` (los przez `Logic/Roll` i `ctx.rollDice`);
  przerwanie kanału tylko przez `Logic/Channel.stops`; ocalenie od śmierci przez filtr `guardianAngel` (priorytet 90).
- **Ścieżka / węzeł** (S57): `Data/Paths/<Klasa>` (kształt: `tests/fixtures/paths.luau`), umiejętność z `path` i
  `unlock` = poziom rzędu, teksty `path.<pathId>.*`, na wiki od S148 (`wiki = false` chowa), `statPlan` (plan przycisku „Rozdaj jak
  zaleca ścieżka”, nigdy na wiki), `paths.spec` sprawdza dane. S138: ścieżki to mieszalne kierunki (bez ścieżki
  głównej i broni ścieżki; wymóg broni tylko `node.weapon`), jedno zwieńczenie na zestaw, kierunek przewodni tylko
  przez `Paths.mainOf` (tytuł, `statPlan`, `itemWeights`, znak w drużynie). S145: węzeł `skill` tylko w rzędach
  `PathData.SKILL_ROWS` (4 i 8, najwyżej jeden na rząd, umiejętność z `path`, bez `pool`; test bez wyjątków dla każdej
  klasy), zwieńczenie bez umiejętności = węzeł `keystone`; build wzorcowy ma `ranks` (kolejność kupna rang). Reguły
  (punkty, rzędy, broń, pasek, pasywki) tylko w `Logic/Paths`; serwer `PathService`. Wzór pełnej klasy: Kapłan (S71,
  `Data/Paths/Cleric`): buildy w kształcie `ReferenceBuild`, opis węzła = placeholdery pól `values` (mnożniki
  `{<pole>Pct}`), każdy hak węzła z odbiorcą w kodzie (test), nowy klucz przełomu w `Data/Skills/Types` i
  `tests/BreakpointKeys`.
- **Premia czaru do obszaru / jednego celu** (S79): tag z `Skills.tag`, handler podaje `areaHits` i `secondary` w
  `ctx.damage`; strefy przez `Skills.castZones` i `ctx.lingering(center, percent, wave, inCircle)`.
- **Łup Elity II** (S134h): `LootTables.ELITE2_SLOTS[kind]` (2–3 grupy, czytane tylko przez `LootTables.slotsFor`), pasma
  `ELITE2_BANDS` (test pokrycia `tests/elite2loot.spec`); jaskinia: `scale` w `CaveShapes`, plan i współrzędne przez
  `Logic/CavePlan` (ubiór: `Kit.at`).
- **Zlecenie dzienne / tygodniowe** (S159, powroty 2026-12-15 „3 z 5”): szablon w `Data/Quests/Daily` albo `Weekly`
  (`slot`: `combat` / `cave` / `gather` / `town` z `Daily.SLOTS`, `tier` 1–3 = płaca `Daily.TIER_EXP` / `TIER_MARKS`, `weight`, `pvp` = najwyżej `Daily.MAX_PVP` karta, `needsHandin`
  = tylko gdy postać ma co oddać; cel z typów `Data/Quests/Types`, nowy typ = gałąź w `QuestLogic.amount` i zdarzenie
  `QuestEvents`) + tekst `daily.<id>.title` / `weekly.<id>.title` (PL, EN), etykieta celu w `UI/QuestText` i glif w
  `UI/Screens/QuestBoard.ICONS` (jedyne okno zleceń: tablica, pasek HUD, dziennik) oraz `tools/WikiData/Quests.label`. Zadanie płaci od razu (`QuestService.payDaily`),
  skrzynia, jej poziom z serii dni, zamiany i odłamki tylko w `Logic/Dailies` (liczby `Daily.BONUS`, `Daily.TIERS`,
  `Daily.CAP`, `Weekly.BONUS`); sufit odłamków (27) i tempo EXP pilnuje `tests/dailies.spec`, zmiana liczb idzie z
  powodem w `tools/balance_reasons.luau`.
- **Zlecenia łowieckie** (S99): reguły w nagłówku `Data/Quests/Contracts` (`RULES`); po każdej zmianie `lv` / `groups`
  łowisk albo reguł `lune run tools/contracts_gen.luau`, potem `lune run tools/quest_budget.luau` (i powody w księdze);
  test `tests/contracts.spec`. Kolejka i biorący tylko w `Logic/Contracts`, serwer `ContractService`. S134k: rodzaj
  potwora wybiera `ContractGen` (udział z `AreaSpawns.kindShares`), Znaki tylko z `RULES.marks` (`Contracts.marksFor`),
  sklep Łowczego `Data/HuntShop` + `Logic/HuntShop` (serwer `HuntShopService`).
- **Rozmowy w questach** (S101b): `choices` / `recall` (`Logic/Dialogue`, konstruktory `Data/Quests/Talk`, remote
  `QuestSay`, `quests.said`), `barks` (`Logic/Barks`, `BarkController`, ustawienie `barks`, wyciszanie
  `BarkController.SetQuiet`), `companion` + cel `escort` (`Logic/Companion`, `CompanionService`, najwyżej jeden, bez
  kolizji); minima treści w `tests/dialogue.spec.luau` (`NEW_QUESTS`, `COMPANION_GROUPS`, `BARKS_ONLY`, `RETROFIT`).
- **Krok „porozmawiaj / oddaj”** (2026-12-09, właściciel: „powinienem klikać konkretne opcje dialogowe”): cel `talk` /
  `deliver` liczy się tylko po dobrej odpowiedzi w oknie NPC (`Logic/QuestTalk`, wiersz „»” w `NpcDialog`, remote
  `QuestTalk(npcId, questId)`), nigdy przy otwarciu okna, przyjęciu ani oddaniu. Krok jest dostępny, gdy wszystkie
  wcześniejsze cele questu są zrobione. Własna dobra odpowiedź `quest.<id>.ask<i>` (i = numer celu), zła z fabuły
  `quest.<id>.wrong<i>` + `.reply`; bez nich ogólne `quest.talk.*`. Test `tests/questtalk.spec`.
- **Fabuła** (S102): postęp = `quests.mainLast` + `Logic/StoryProgress` (przeliczenie przy każdym wczytaniu), więc
  wstawka questu fabuły nie potrzebuje migracji (id w `EXPECTED_INSERTS` w `tests/story.spec`); EXP z `weight` w
  `q(def)` (`settleStory`, `STORY_BANDS`); przerywniki w `Data/Cutscenes` (kolejka `QuestService`, gra
  `CutsceneController`, `quests.scenes`; komentarze milkną przez `BarkController.SetQuiet`); questy fabuły używają pól
  rozmów S101b (`choices` na numerze strony, gdy mają `pages`).
- **NPC widoczny od questu** (S104): `NpcDef.showFrom` = id questu fabuły (`regionfolk(..., { showFrom = ... })`);
  reguła tylko w `Logic/NpcVisibility`, klient (figura, mapy, znaki) i serwer (rozmowa) czytają ją same.
- **Pora roku w mieście / rekwizyty scen** (S105): pora z postępu fabuły tylko w `Logic/CitySeason` (bez pola zapisu;
  klient `CitySeasonController`, `UI/CitySeasonState`, `/season`), wiosna z `Logic/TownGen/Spring`; rekwizyt sceny =
  pole `props` w `Data/Cutscenes` (rodzaj w `Cutscenes.PROPS`, budowa w `client/Util/StoryProps`).
- **Zachowanie przełomu z liczbą od węzła** (S73): pole typu `ValueRef` (liczba albo nazwa pola `values`,
  `Skills.resolve` / `ctx.resolve`); tarcze z umiejętności tylko przez `ctx.shield`.
- **Punkty umiejętności / pula broni** (S137, `docs/DESIGN-18.md`): pule klasy w `Data/SkillPools/<Klasa>` (`pools`
  z `weapon` i `plan`, `defaultPool`, `version`), umiejętność podstawy z `SkillDef.pool` (`"common"` albo id puli) i
  `role` (kod drabiny); ranga = kupione punkty (`Logic/SkillPoints`, reguła tylko w `Paths.skillRank`, limit poziomu
  `Skills.rankAt`), pula z broni `Logic/SkillPools.activePool`. Zmiana pul klasy: podbij `version` (czyszczenie i
  darmowy reset przy wczytaniu), bez migracji. Zmiana reguł `SkillPoints` / `Paths` = to samo w lustrze planera wiki
  (`wiki/src/lib/skills.ts`, S148; wektory w `wiki/test-fixtures/planner.json`, `npm run data` i `npm test`).
- **Umiejętność w puli broni** (S145, koniec stanu przejściowego): rola z drabiny (`Data/SkillPools.LADDER` /
  `COMMON_LADDER`, `unlock` = poziom rungu), `pool` + `role` w `Data/Skills/<Klasa>`, miejsce w `plan` puli (kolejność
  drabiny, aktywne przed pasywkami), `version` puli + 1; każda pula ma pełną drabinę (`tests/skillpools.spec`, wszystkie
  klasy), aktywna ma przełomy A / B 5 i 10, `short`, ruch, wygląd, klucz dźwięku i wiersz `skill_timing` (ten sam test).
- **Okno / kolor UI** (S135, S136): okno w `Data/UiWindows` (`surface = "paper" | "iron"`), ekran poza oknem w
  `UiWindows.SCREENS`; kolory tylko z ról `Theme.Paper` / `Theme.Iron` / `Theme.Brass` (wartości `Data/UiPalette`, para w
  `PAIRS`; `Theme.Colors` nie istnieje), kolor z danych jako tekst przez `Theme.readable`, jako grafika przez
  `Theme.tint`; HUD na żelazie (`Theme.HudAlpha`); test `uitheme.spec` (ścisły: bez literałów koloru i `TextSize`).
- **Krótki opis + (i)** (2026-10-21, właściciel: „za dużo szczegółowych opisów, gra nieczytelna”; od 2026-11-10 według
  `docs/UI-ZASADY.md`): nowy tekst ma swoją powierzchnię i mieści się w jej limicie (§2, np. linia w oknie i `.short`
  60, toast 60, przycisk 18, (i) 240; po wstawieniu przykładowych wartości, pl i en; liczy `Logic/TextCaps`, pilnuje
  `tests/textcaps.spec`), nowa zwijana część okna ma id w `Data/Folds` (przepis „Zwijana sekcja”), a nowy element HUD
  ma miejsce w `Logic/HudZones` (PC, tablet) albo `Logic/PhoneHud` (telefon), bez nowych pikseli w `Screens/Hud`.
  W oknie widać jedną krótką linię (bez pauz), a długi tekst (zasady, wzory, źródła, fabuła, porównania) idzie pod nowy
  klucz `<x>.info` (PL i EN; nic nie znika, tylko się chowa) i jest dostępny na jeden z trzech sposobów:
  `InfoTip.new(scope, { Text, Title?, Surface = "paper" | "iron", Size?, LayoutOrder?, Position?, AnchorPoint?,
  Visible? })` (`UI/Components/InfoTip`: okrągłe „i” obok linii; PC: wskazanie pokazuje dymek, klik go przypina;
  telefon: dotknięcie przełącza, cel dotyku ≥ `Theme.Size.MinTouch`; klik / dotyk obok zamyka; dymek w warstwie Tooltip,
  więc ScrollingFrame go nie przycina; `Text` / `Title` mogą być rich text i stanem Fusion),
  `Details.new(scope, { Key?, Open?, Children? | Build?, MoreText?, LessText?, Surface?, LayoutOrder? })`
  (`UI/Components/Details`: nagłówek „Więcej ▸” / „Mniej ▾”, domyślnie zwinięte; `Key` pamięta stan do końca sesji,
  `Details.isOpen/setOpen`; `Build(s)` buduje treść dopiero po otwarciu) albo
  `Tooltip.attach(scope, obiekt, krótki, szczegóły?)` (dymek pokazuje krótki tekst i „Alt: szczegóły”; przytrzymany
  klawisz `item_details`, domyślnie Alt, bo Shift to sprint, albo dłuższe przytrzymanie na telefonie dokłada szczegóły;
  ze szczegółami oba teksty są rich text; skład w czystym `Logic/TipText`, test `tests/tiptext.spec`). Tooltip
  przedmiotu: `TooltipModel.build(..., { view = "compact" | "more" | "full" })` (2026-12-09: skrócony pokazuje każdą
  statystykę ze zmianą, Alt / „Więcej ›” = `more`, czyli skrócony plus tylko to, czego mu brakuje, w miejscu: zakres
  linii, skład DPS, działanie cechy i efektów; nowa rola pełnego widoku trafia do skróconego przez `COMPACT_KEEP` albo
  zwinięcie w `compactOf`, inaczej tylko do `more`; limit linii poza statystykami `COMPACT_MAX_OTHER` pilnuje
  `tests/tooltip.spec`;
  nowa liczba w tooltipie dostaje zmianę z porównania przez `changeText` i sumę w `Logic/ItemCompare.worn`, 2026-10-31);
  umiejętność na pasku: `SkillInfo.tooltip` → `{ short, details }`, rodzaj linii w `TipText.SKILL_COMPACT`.
  Linia z „i” zaraz za tekstem: `InfoLine.new(scope, { Text, Info, InfoTitle?, InfoVisible?, Center?, Font?,
  TextSize?, Color?, Size?, LayoutOrder? })` (`UI/Components/InfoLine`: tekst zawija się przed „i”, więc mieści się w
  wąskiej karcie i na telefonie). „i” nie budować w `Computed` przebudowywanym co sekundę (zegar areny, karta mapy):
  sprzątnięcie zakresu zamyka dymek; „i” w stałym miejscu (tytuł karty), a tekst dymku jako stan.
  Okno potwierdzenia (`Modal.Spec`): krótkie `Message` (1–2 zdania) i `Details` = dłuższy tekst pod „Więcej ▸”
  (zwinięte, wspólne `Details`); powitanie NPC skrócone do pierwszego zdania (najwyżej 60 znaków): reszta w
  `npc.<id>.greeting.info` („i” w oknie rozmowy, `NpcDialog`).
- **Zwijana sekcja** (2026-11-10, właściciel: „nie da się zwinąć”): część okna z własnym tytułem to
  `Section.new(scope, { Id, Title, Summary?, Accent?, Info?, Children? | Build?, Surface?, Padding?, LayoutOrder?,
  Visible? })` (`UI/Components/Section`): nagłówek „▾ Tytuł” (otwarta) / „▸ Tytuł” i jedna krótka linia `Summary`
  (zwinięta; `Accent` = plakietka, gdy coś czeka), cały nagłówek jest przyciskiem (na dotyku ≥ `Theme.Size.MinTouch`),
  „i” obok tytułu (`Info`) nie zwija. Stan na koncie (`account.settings.sections`, `SetSetting "sections"`): nowe `Id`
  najpierw w pliku swojego obszaru `Data/Folds/<obszar>.luau` (`Hud`, `Gear`, `World`, `Menu`) z domyślnym stanem
  `true` / `false` albo `{ pc = …, phone = … }` (2026-11-10; `phone` = układ telefonu, `PhoneLayout.Compact`, tablet
  jak PC). Id jest jedno w całym `Data/Folds` (powtórzone: błąd przy wczytaniu, `Logic/SectionFold.merge`), serwer
  przyjmuje tylko znane, test `tests/sectionfold.spec` (sprawdza też każde id z `Section.new` / `Section.state` w
  kliencie). Nagłówek, który nie jest `Section` (linia panelu HUD, grupa ustawień), bierze ten sam stan, domyślny
  stan urządzenia i zapis z `Section.state(scope, id)` (zwraca stan i funkcję `set(open)`). Co zwijać domyślnie:
  `docs/UI-ZASADY.md` §4. `Details` („Więcej ▸”) zostaje dla dłuższego tekstu pod krótką linią.
- **Wiersz listy, który się rozwija** (2026-12-09, właściciel: „żeby była sama nazwa, a to w opcji rozwijanej”):
  `FoldRow.new(scope, { Title, Open, OnToggle, Build, Height?, Locked?, Selected?, Stripe?, Marks? })`
  (`UI/Components/FoldRow`): nagłówek z samą nazwą (pasek koloru, 🔒, znaki ★ ◈, strzałka ▲ obrócona jak w `Section`),
  pod nim linie z `Build(scope)` budowane dopiero po otwarciu (`FoldRow.line` dla linii tekstu). Który wiersz jest
  otwarty, trzyma okno (jedna wartość z id wiersza, zerowana przy otwarciu okna), stan nie trafia na konto. Przykłady:
  `Screens/AreaPicker` (wybór + stopka „Ruszaj”), `Screens/StonePicker` (przycisk w rozwiniętym wierszu).
- **Sklep NPC / nowy towar u handlarza** (2026-12-09, właściciel: „te same interfejsy u handlarzy”): okno zwraca
  `VendorShop.new(scope, { Groups, Entries, Wallet, Line?, LineColor?, Info?, Empty? })`; `Groups` = `{ Id, Title, Info? }`
  w kolejności półki, każdy `Entry` ma `Key`, `Group`, `Name`, `Price` (`{ currency, amount }`, waluty
  `CurrencyIcon`), `Icon(s, size)` (przedmiot: `ItemSlot` z `ItemRoll.makeStack`, `SlotId = "view:<sklep>:<klucz>"`),
  `Badge`, `Dim`, `Note` (powód przez `VendorShop.red`), `Max`/`Afford` dla ilości i `Actions` (`Text`, `Run(n)`,
  `Width`, `TextSize`). Reguła zakupu zostaje w `Logic/<Sklep>.canBuy` (serwer i okno); okno nie rysuje własnych
  wierszy. Napis przycisku musi się mieścić (`tests/gearlayout.spec`, pasek handlarza).
- **Walka z podsumowaniem** (S134f): `FightLogService.Begin/End` + `Logic/FightStats`; nowe źródło liczb przez sygnał, nie kopię.
- **Wiązka / kanał z tykami** (S80): typ `beam` (`Offense.beam` → `services.Beam`), koniec tylko przez `closeChannel` i
  `Logic/Channel.stops`; stosy z licznikiem przez `StatusEffectService.Stacks` / `UseStack` i `ApplyOptions.stacks` (S76).
- **Podgląd ruchu** (S110): `/animlab` (Studio, admin), klatki kontrolne `Logic/MotionKeys`, zegar efektów
  `client/Vfx/Clock` (każde nowe opóźnienie, tween i emiter efektu przez `Clock`), `docs/ANIMACJE.md`.
- **Dźwięk** (S111): klucz w `Data/Sfx` (`ids`, `hint`; ID tylko twórca Roblox, sprawdzone `/animlab sfx try`, wiersz w
  `docs/ASSETS.md`), wybór klucza w `Logic/SfxRules`, granie `SfxController.Play/Ui/After` (nigdy `Instance.new("Sound")`
  w efektach); skill: `SkillVfx.sound` = klucz albo `""` (`docs/ANIMACJE.md` §7). Własny plik właściciela
  (2026-12-08): plik `vs_<nazwa>.ogg` do paczki `Downloads\do_wgrania`, nazwa w `Sfx.UPLOADS` (broń:
  `Sfx.WEAPON_UPLOADS`, nowy typ broni: `Sfx.WEAPON_GROUP`) i w tabeli `docs/DZWIEKI.md`; ID wpisuje
  `tools/audio/wgraj_dzwieki.py` do `Data/AudioIds`. **Muzyka**: utwór w `Data/Music.tracks` (+ `BY_BIOME` / `BY_MAP` /
  `SCENE_MOOD`), wybór w `Logic/MusicPick`, granie `MusicController`.
- **Tytuł** (powroty/tytuly 2026-12-15): wpis w `Data/Titles` w bloku swojego systemu na końcu listy: `id`,
  `nameKey = "title.<id>"` (PL, EN, nazwa jedyna w grze, test `titles.spec`), `req` i `rarity` ("common" | "rare" |
  "epic" | "legendary"; kolor z `Data/UiPalette.titleRarity`, bez własnego hexa; typ `Titles.Rarity`). Kupiony
  (◆, VIP, płatna ścieżka) ma `bought = true` i najwyżej "rare". Gdy domyślne „skąd” z `req.kind` mówi za mało:
  `source = { key = "title.src.<x>", args? }` (argument `"@klucz"` to klucz Localization). `secret = true` ukrywa nazwę
  zablokowanego. Katalog w Plecaku (`TitleChooser`, `Titles.catalog`) i tabliczka pokazują go same.
- **Tytuł ścieżki** (S59): wpis w `Data/Titles` (`id = "path_<pathId>"`, `req = { kind = "mainPath", path = "<pathId>" }`,
  `rarity = "common"`) i `title.path_<pathId>` (PL, EN); okno umiejętności rysuje ścieżkę samo z `Data/Paths`
  (`Logic/PathView`), opis węzła dostaje argumenty z `Paths.nodeArgs`. Od powroty/tytuly nie jest domyślnym tytułem.
- **Produkt premium** (S120–S131): wpis w `Data/Products` (id `0` / `""`), przyznanie przez
  `MonetizationService.RegisterProduct` albo istniejącą ścieżkę (paragon idempotentny), sprawdzenie na serwerze przez
  `Premium.canBuy` (okno liczy to samo), przypadek w `tests/paywall.spec.luau` (listy dozwolonych z powodem; wyjątek jak
  Zwój Ochrony / Kamień Przemiany: `dailyLimit = 1` i własny test w `paywall.spec`), potem
  `lune run tools/shop_report.luau` (świeży `docs/SKLEP-ID.md`, `--check` w `premium.spec`). Wiki tylko przez
  `tools/WikiData/Premium.luau`, nigdy cena, id ani kwota Smoczej Waluty. Lejek: `src/server/PremiumFunnel` (`Logic/ShopFunnel`).
  W28: wywołanie z okna przez `Logic/ShopPayload` (bez nilów na końcu; `tests/shoppayload.spec` sprawdza każdy wpis
  katalogu z `Net/Definitions`); klucz produktu Robux dopisz też w `ShopPayload.productIdOf`.
- **Test zakupów w Studio** (W28): w Studio Play produkty, przepustki i VIP z id `0` / `""` kupują się jako zakup
  symulowany bez Robux (`MonetizationService.simulated`, tylko `RunService:IsStudio()`), przyznanie od razu, przepustki
  do końca sesji. Smocza Waluta: przycisk „+1000 ◆ (Studio)” w nagłówku Smoczego Sklepu (tylko w Studio, przez
  `AdminRun shards`) albo `/shards <ile>`. Instrukcja id dla Creator Hub: `docs/SKLEP-ID.md` (sekcje 1 i 1a).
- **Kryjówka Elity II** (S134i): wpis `lairs` w `Data/Areas/<mapa>` + `ELITE2_SLOTS[kind]` + `lair.<id>.name` (PL, EN);
  ubiór `Logic/WorldGen/Lairs`; po zmianie `python tools/arrivals_apply.py`; testy `tests/lairs.spec`, model
  `Balance.targetsS134i`.
- **Sezon przepustki / źródło punktów** (S152; Przepustka 2.0 2026-12-15): wpis w `Data/Seasons` (start w poniedziałek
  końca poprzedniego, bez dziury; 50 stopni, nagroda na każdym stopniu obu ścieżek przez `track(...)`, Płaszcz Przynęty
  tylko na darmowej, `star` = kosmetyk za 10 gwiazd), kosmetyki z `obtain.season` (aura / ślad / efekt broni z własnym
  stylem w `Data/CosmeticStyles`, tytuł z `rarity` w `Data/Titles`, emotka z ruchem w `Data/Emotes`); źródło przez
  `SeasonService.Add(player, source)` (zdarzenie bez punktów: `Seasons.EVENTS`), czyn Kroniki przez `SeasonService.Deed`
  (`Seasons.DEED_ACTIVE`), wyzwanie tygodnia = wpis w `Seasons.CHALLENGES` (źródła, cel) + `season.ch.<id>` (PL, EN);
  nagroda tylko z listy w `paywall.spec` (reguły tylko w `Logic/Season`, test `tests/season.spec`, model
  `Balance.targetsS152` na `Balance.seasonDef()`); okno, HUD i karta w sklepie tylko przez `Logic/SeasonView`.
- **Wpis „Co się zmieniło”** (S153): `Data/Changelog` (id rosnące, dzień UTC) + `changelog.<id>.title/.body` (PL, EN;
  `<id>` = pole `key` wpisu); list pokazuje wpisy nowsze niż `account.returning.seen` (`Logic/Returning.letter`). Sam
  otwiera się tylko po 7+ dniach przerwy (`Returning.letterDue`, kolejka `EntryController`), reszta graczy widzi „!” na
  kafelku (powroty 2026-12-15).
- **Pole Kalendarza Wędrowca / kosmetyk kamienia milowego** (powroty 2026-12-15): rytm 7 dni w `Data/LoginReward.days`
  (28 pól to 4 × ten rytm), kosmetyk na polu 7/14/21/28 w `milestones` (`cosmetic` albo rotująca `pool` istniejących
  wyglądów; tytuł = kosmetyk `obtain.login` + wpis w `Data/Titles` z `rarity`); płomień w `flame`. Logika tylko w
  `Logic/LoginReward`, serię dni zapisuje tylko `LoginRewardService.TouchStreak` (`Logic/DayStreak`).
- **Krok samouczka / lejek onboardingu** (S155): krok w `Logic/Tutorial.STEPS` (warunek `server` albo `client` z białej
  listy) + `tutorial.<id>.pc/.touch` (PL, EN); numer kroku lejka tylko z `Tutorial.FUNNEL`.
- **Boss świata** (S149): wpis w `Data/Bosses` z `world = true` + `Data/WorldBoss` (terminy, miejsce, udział, nagroda);
  serwis `WorldBossService`, udział przez `Logic/Contribution`.
- **Osiągnięcie / czyn Kroniki** (S151, powroty-kronika 2026-12-15): `deed(id, kategoria, ranga, licznik, cel, { … })` w
  `Data/Achievements` (ranga = Chwała z `RANKS`; licznik z `COUNTERS`, konto sumuje wszystkie postacie; `key` / `all` dla
  zbiorów; `after` = poprzedni stopień serii) + nagroda: tytuł (blok „Kronika Czynów” na końcu `Data/Titles`, `req
  { kind = "achievement", id }`, `rarity`) albo istniejący kosmetyk; nigdy Smocze Odłamki ani moc. Teksty `ach.<id>.name/
  .desc` ({goal}, {n} = próg wyczynu z `Achievements.featArg`). Nowy wyczyn walki = klucz w `Logic/Achievements.featsOf`
  (dane z `FightStats.deedView`, progi w `Data/Achievements.FEATS`) i czyn z `counter = "feats"`, `key`; sekret = `secret
  = true`. Nowe źródło postępu = rodzaj `QuestEvents` + `COUNTER_EVENTS`. Nagroda za Chwałę = wiersz `GLORY` (co
  `GLORY_STEP`). Hak dla innych systemów: `AchievementService.DeedEarned` (przepustka: jedyne połączenie w `Start` →
  `SeasonService.Deed`, nie dodawaj punktów sezonu gdzie indziej). Wyczyn z danych innego systemu (np. `Logic/BossFeats`
  w zdarzeniu `boss`) = własny licznik zbioru + czyn z `feat = true`, `key`. Tytuł, który przestaje być celem: zostaje
  z `legacy = true` (+ `source = title.src.legacy`, `wiki = false`), katalog pokazuje go tylko posiadaczom. Widok tylko
  z `Logic/AchievementView`.
- **Cel tygodnia gildii / źródło EXP gildii** (S159g): cel = wpis w `Data/GuildProgress.GOALS` (grupa z `GROUPS`,
  `counts` z aktywności, `perMember` / `min` / `step`) + `guild.goal.<id>.name/.desc` (PL, EN); nowe źródło = punkty w
  `POINTS` + mapowanie zdarzenia w `Logic/GuildProgress.activity` + `guild.source.<id>`; test `tests/guildprogress.spec`.
  Nowe uprawnienie rangi: `Guild.EDITABLE` + domyślne w `RANK_DEFAULTS` + `guild.right.<akcja>`.
- **Wpis bestiariusza** (S151c): nowy rodzaj w `Data/Monsters` albo boss w `Data/Bosses` sam staje się wpisem
  (`Data/Bestiary`, kraina z `region`); łupy z jego tabeli (`LootTables`). Stopnie, punkty i limit premii rodziny tylko
  w `Data/Bestiary`; widok tylko z `Logic/Bestiary` (`view`, `rows`, `regions`). Nowa kraina = wpis w `REGIONS` +
  tytuł `best_<kraina>` (`req = { kind = "bestiary", region }`, z `rarity`) w bloku „Bestiariusz” `Data/Titles` + czyn
  Kroniki `master_<kraina>` z nagrodą `best_<kraina>` (`Data/Achievements`, kategoria `bestiary`) + id
  zwinięcia `best_<kraina>_<open|cave|dungeon>` w `Data/Folds/World` (pętla). Nowy potwór/boss potrzebuje opowieści
  `monster.<id>.lore` / `boss.<id>.lore` (pl i en), a nowa zdolność Elity II wskazówki `best.ability.<id>`
  (`tests/bestiary.spec`). Progi 1/10/50/200 (bossowie 1/3/10/25) liczone z surowych zabić: zmiana progów nie wymaga
  migracji (powroty/bestiariusz 2026-12-15).
- **Funkcja między serwerami** (S124–S130): moduł serwera z `pcall`, ponowieniami (`Market/Retry`), atrapą w pamięci
  (`Logic/MemoryFake`, `Leaderboard/Stores`) i stanem „tylko ten serwer” w oknie; limity w `Config`; serwery `arena` /
  `tournament` przez `Arena/ServerMode` (strażnik `ServerMode.isWorld()`); ogłoszenie na wszystkie serwery przez
  `AnnounceService.Global` (kolejka). Wymuszenie wydarzeń: `/bloodmoon start`, `/tourney force`, terminy `/sched`;
  obecność gracza: `FriendService`/`Friends/Presence` (jeden zapis na gracza, budżet odczytów `Config.Friends`).

- **Wiązanie przedmiotu** (2026-10-31): nowe źródło przedmiotów na serwerze nadaje je przez
  `Binding.apply(przedmiot, "<źródło>")` (`drop`, `craft`, `gold`, `boss`, `quest`, `reward`, `currency`, `shop`, `premium`; reguły w
  `Data/Binding.SOURCES`), nigdy `bound = true` ręcznie (`binding.spec` to sprawdza); przedmiot z własną regułą: pole
  `bind = "pickup"` albo `"equip"` w definicji; nowa kategoria przedmiotów: wpis w `Data/Binding.CATEGORY`.
- **Własna kamera skryptowa** (2026-10-31): nigdy `CameraType = Scriptable` wprost; `CameraController.Claim("<właściciel>",
  { lockMovement?, ttl?, travel?, onLost?, onRegain? })`, potem własne `CFrame`, a na każdej drodze wyjścia
  `CameraController.Release("<właściciel>")` (gracz dostaje kamerę z powrotem, gdy nikt jej nie trzyma). Bez właściciela
  strażnik oddaje kamerę po 0,5 s; `cameralease.spec` pilnuje, że `Scriptable` pisze tylko `CameraController` (i pisarz
  przerywnika).
- **Okno ze stopką, przewijaniem i przyciskiem w nagłówku** (2026-11-10, plan UI, pakiet C; `docs/UI-ZASADY.md` §7):
  `build` w `WindowManager.Register` zwraca zamiast samej treści `Window.Parts`: `{ Content = ..., Footer = { przyciski
  }, Scroll = true, HeaderAction = { Text, OnClick, Visible? } }`. Główny przycisk idzie do `Footer` (52, przypięta pod
  treścią; miejsce nad nią daje `WindowFrame.body`), długa treść ma jedno przewijanie (`Scroll`), przycisk w nagłówku
  stoi przed ✕ (na dotyku jego miejsce bierze przełącznik usługi i plecaka). Wiersz listy to `ListRow` (48) albo
  `ListRow` z `Tall = true` (64, z linią `Sub`), bez własnej `Height`; zakładki to `Tabs` bez własnej wysokości (rząd sam
  się zwęża i przewija). Modal: `WindowManager.ShowModal` z krótkim `Message` (do 90) i resztą w `Details`. Pas
  przycisków na dole okna (stopkę) tooltip przedmiotu na dotyku omija sam, a okno z przyciskami akcji w innym miejscu
  (przy slotach) zgłasza ich ramkę przez `ItemTooltip.avoid(scope, ramka)`, żeby ich nie zasłaniał; własny dymek
  stawia `Popover.place` w obszarze `Tooltip.SafeArea`.
- **Okno świata z listą i długa kwestia** (2026-11-10, plan UI, pakiet E): prostokąty okna (nagłówek, zakładki, lista,
  stopka, przyciski) liczy funkcja w `Logic/WorldLayout` z treści okna (`WindowFrame.content`) i urządzenia
  (`WorldLayout.device(touch, compact)`: `pc`, `tablet`, `phone`), wysokości nagłówka sekcji i tekstu z
  `WorldLayout.SECTION` (spec sprawdza je z `Components/Section` i `Theme`); okno czyta wynik w `Computed`, bez
  własnych liczb: z `WorldLayout.CHROME`, gdy lista wypełnia resztę ramki, albo ze zmierzonej treści
  (`Out("AbsoluteSize")`, `Scale.toVirtual`), gdy od niej zależy podział (rozmowa z NPC, bestiariusz). Test w
  `tests/worldlayout.spec.luau` na wszystkich ekranach i pasku Robloxa 0, 36, 58: bez ujemnych rozmiarów, na telefonie
  co najmniej 2 wiersze listy, na PC 5, przyciski przypięte. Część, która może się zwinąć, to `Section` z id w
  `Data/Folds/World` (ustawienia: `Menu`), a plik okna na liście testu sekcji. Kwestia dłuższa niż 140 znaków (strona
  rozmowy `quest.<id>.p1`, `.done`): dalszy ciąg pod kluczem ciągu (`p1` → `p1b`, `p1c`; `done` → `done2`;
  `Logic/Dialogue.partKey`, najwyżej 4 części), PL i EN z tymi samymi znacznikami; `QuestDialog` pokazuje go po
  „Dalej ▸”, dziennik i wiki czytają całość (`Dialogue.whole`), test `tests/dialogue.spec`. Linia questu mówiona u NPC
  (`line` celu `talk` / `deliver`, np. `quest.<id>.<npc>`) nie ma stron: najwyżej 140 znaków, reszta w
  `<klucz linii>.info` (PL i EN), którą `NpcDialog` pokazuje za (i); podpowiedź pola tekstowego do 20 znaków
  (`tests/worldlayout.spec` czyta je z plików pakietu). Ekran w warstwie okien poza ramką okna (koło emotek, łowienie)
  liczy układ z rozmiaru tej warstwy, czyli bezpiecznego obszaru urządzenia: `Scale.HudSize` z paskiem Robloxa nad nim
  (`Scale.TopBar / Scale.Value`), nie `Scale.VirtualSize`. Zwinięta sekcja, w której coś czeka (np. zlecenia do
  oddania), mówi to w tytule albo w `Summary`, a `WorldLayout` liczy tę wysokość. Nowy typ celu questu
  (`quest.obj.<typ>`, linia tropiciela na każdym urządzeniu) i tekst questu nie mają nazw klawiszy ani słów sterowania
  („(F)”, „kliknij”, „dwuklik”; `tests/dialogue.spec`).
- **Okno pakietu E ze stopką** (2026-11-10, plan UI, pakiet E po pakiecie C): ekran zwraca `Window.Parts` z główną akcją
  w `Footer` (przycisk `Theme.Size.ButtonHeight` wysoki, bez własnej pozycji; linia stanu obok niego dostaje
  `UIFlexItem` z `Fill`) i `Scroll = true`, gdy treść może być dłuższa niż okno na telefonie (treść to wtedy lista z
  `UIListLayout` albo części z `AutomaticSize`, bez własnego `ScrollingFrame`). Prostokąty w `Logic/WorldLayout` liczy
  się z treści nad stopką (`WindowFrame.body(ramka, true)`), wiersze to `WorldLayout.ROW` (48) albo `ROW_TALL` (64),
  paski zakładek `WindowFrame.tabStrip`. Okno dopisz do testu „footer windows” w `tests/worldlayout.spec.luau` (id z
  `WindowManager.Register`, plik ekranu, czy przewija): stopka stoi na ekranie pod paskiem Robloxa i w oknie, a nad nią
  mieszczą się co najmniej 2 wiersze na telefonie i 5 na PC. Toast jest bez klawisza i bez nazwy okna (UI-ZASADY §3),
  drogę wskazuje HUD (☰, „!” na przycisku); toasty `unlock.*` sprawdza `tests/dialogue.spec`. Przycisk ma na dotyku co
  najmniej 44 px wysokości (mały: `if touch then Theme.Size.MinTouch else Theme.Size.ButtonHeightSmall`), czego pilnuje
  `tests/worldlayout.spec`. Okno z własnymi wierszami (jak „Dokąd?”) opisuje swoją kolumnę w `WorldLayout`
  (`areaPicker`), a w teście „footer windows” ma `ownRows = true` i osobny test liczby wierszy. Treść pod paskiem tytułu
  nie powtarza tytułu okna (UI-ZASADY §1).
- **Układ okna z prostokąta treści** (plan UI 2026-11-10, pakiet D; właściciel: „niektóre rzeczy zasłaniają inne”):
  kolumny, listy i przyciski okna przedmiotów i postaci liczy czysta funkcja w `Logic/GearLayout` z rozmiaru treści
  okna (`WindowFrame.content` albo część pod zakładkami okna), nigdy z ekranu (`Scale.VirtualSize`). W widoku:
  `local view = ViewSize.new(scope)`, `view.ruler` wśród dzieci ramki (nie pod `UIListLayout`), `view.watch(ramka)`
  zaraz po jej utworzeniu, w `Computed` `use(view.size)` (nil przed pierwszym pomiarem: wtedy rozmiar treści na PC) i
  `UDim2.fromOffset` z prostokątów. `UI/ViewSize` mierzy w px wirtualnych bez animacji otwierania okna (samo
  `AbsoluteSize` przez `Scale.Value` ją zawiera); widok buduje się od nowa tylko przy zmianie rodzaju układu, a
  przesunięcia idą przez `Computed` `UDim2`. Przycisk główny w stopce okna (`Window.Parts.Footer`, przepis niżej), na
  dotyku 44 px (`GearLayout.TOUCH`), długa treść przewija się w swoim prostokącie, telefon jedną kolumną tylko tam,
  gdzie dwie się nie mieszczą. Nowy widok: funkcja w `GearLayout`, przypadek w `tests/gearlayout.spec` (PC i trzy
  telefony `PhoneHud.DEVICES` przy pasku Robloxa 0, 36 i 58 px prawdziwych, w oknie `bar / PhoneHud.SCALE`: w obszarze,
  bez nakładania, przyciski w stopce, co najmniej 2 rzędy listy na telefonie i 5 na PC) i plik widoku na liście
  czytelników w tym teście.
- **Tekst okna plecaka, umiejętności i usług w limicie** (plan UI 2026-11-10, pakiet D, część tekstowa; właściciel:
  „bardzo dużo napisów, zbyt szczegółowe opisy”): krótki opis umiejętności `skill.<id>.short` ma najwyżej 60 znaków i
  jedną myśl, opcja przełomu `skill.<id>.bp5|bp10|bp5b|bp10b` najwyżej 48 i wszystkie swoje liczby, pisana wzorem
  („Rozprysk: 13% obrażeń do 4 st. od celu”, „Fala ciosu: 50% obrażeń do 6 st. od celu”, „pkt proc.”, po angielsku
  „points”); resztę mówi pełny opis `skill.<id>.desc` (najwyżej 300, pod „Więcej ▸”). Węzeł kierunku z opisem dłuższym
  niż `NodeText.LONG` (60) dostaje `path.<ścieżka>.<węzeł>.short` z placeholderami z opisu; linia mówi zmianę („Kanał
  Inwokacji: {archmage} s”), a po angielsku teksty węzłów piszą punkty procentowe jako „pt” i bez liczby mnogiej zaraz
  po liczbie, bo ranga daje często 1. Okno potwierdzenia: pytanie z ceną w `Message` (najwyżej 90), reszta w
  `Details` (240, „Więcej ▸”). Przycisk najwyżej 18 znaków i bez liczby,
  którą mówi linia obok, zakładka 12, linia okna 60; podpowiedź mówi, co wybrać, bez „kliknij”, „najedź” i
  „przeciągnij”; Smocza Waluta pełną nazwą raz na ekranie, dalej ◆. Liczy `Logic/TextCaps` po wstawieniu przykładów
  (`{n}` 6 znaków, `{item}` 28, inne 12), pilnuje `tests/textcaps.spec`, a lista D w `tests/fixtures/textcaps/D.luau`
  zostaje pusta.
- **Komunikat, zaproszenie albo karta** (2026-11-10, plan UI, pakiet B; `docs/UI-ZASADY.md` §6): wszystko idzie przez
  kolejkę `UI/Notify`, nigdy własny `ScreenGui` ani rodzic w warstwie Toasts (`topband.spec` to sprawdza). Toast:
  `Toast.push(tekst, "info" | "success" | "warning" | "error", sekundy?)`, ogłoszenie: `Announcement.push(tekst,
  styl?, sekundy?, { key, crossServer })` jak dotąd. Linia alarmu (do 28 znaków; cios bossa na czas rzucania, faza
  walki): `Notify.alert(tekst, sekundy?, kolor?)`, a nowszy alarm zamyka starszy przez jego uchwyt (`close()`).
  Zaproszenie: `Prompt.push({ class = "invite", icon, line = function(use, left) ... end, seconds, accept, decline,
  more?, moreHeight? })` (`class` z drabiny `NoticeQueue.ORDER`: `partyInvite`, `arenaOffer`, `readyCheck` albo
  `invite`; linia do 60 znaków, reszta w `more` pod „Więcej ▸”); uchwyt `close()` zamyka je, gdy zaproszenie zniknie
  na serwerze. Karta: `Notify.card({ class, title, line?, accent?, seconds?, details?, action? })` (tytuł i linia do 40
  znaków), a pełny widok w `details` przez `Notify.details(function(scope, close, sheet) ... end)` (`sheet` na
  telefonie: widok wypełnia szerokość od góry i się przewija). Nowy rodzaj komunikatu: `Notify.push({ class, text,
  build = function(scope, live) ... end })` z miejscem w `NoticeQueue.ORDER`, `CAPACITY` i `SECONDS`, a jego
  zachowanie w walce przez `hold` (`false`: nie czeka) albo `crossServer`; test w `tests/noticequeue.spec`.
- **Element HUD i panel kolumny** (2026-11-10, plan UI, pakiet A; właściciel: „niektóre rzeczy zasłaniają inne, nie
  da się zwinąć”): nowy element HUD na PC i tablecie ma miejsce w `Logic/HudZones.pc` (prostokąt strefy i nazwa w
  `ELEMENTS` z plikiem) i czyta je przez `HudSlots.at(scope, "<miejsce>")`, `HudSlots.point` albo `HudSlots.sizeOf`,
  bez własnych pikseli w `Screens/Hud`; na telefonie miejsce w `Logic/PhoneHud.places` (`edge`, `touch` = cel dotyku
  ≥ 44, `control` = sterowanie kciukiem ≥ 52, nic w strefie kciuka) czytane przez `PhoneLayout`. Nowy panel kolumny:
  id w `HudStack.ORDER` (kolejność od góry), `HudSlots.join(scope, id, box)` z `line` = wysokość linii nagłówka
  (`PanelHeader.Height`), nagłówek `Hud/PanelHeader.new(scope, { Title, Value?, Open, OnClick, Info? })` (▾/▸, nazwa do
  20 znaków, jedna wartość, „i” ze szczegółami), zwinięcie na koncie przez `Section.state(scope, "<id>")` z domyślnym
  `{ pc = true, phone = false }` w `Data/Folds/Hud`, a `HudSlots.forced(scope, id)` mówi, że zwinęła go kolumna (panel
  pokazuje linię nagłówka, klik przywraca go przez `HudSlots.bring(id)`); nazwa na liście „+N”: `hud.stack.<id>` (PL,
  EN). Element, na który wskazuje samouczek: nazwa w `Logic/Tutorial.ANCHOR_NAMES` (zamrożone, `tutorial.spec`
  sprawdza, że `Screens/Hud` ją buduje), tekst kroku `tutorial.<krok>.pc` / `.touch` i, gdy telefon jest inny,
  `.phone`. Testy: `hudzones.spec` (PC i tablet; losowe stany na PC), `phonehud.spec` (3 telefony), `hudlayout.spec`
  (kolumna, zastrzeżone miejsca), `sectionfold.spec` (id w `Folds/Hud`). Tekst elementu (część tekstowa pakietu A):
  linia HUD najwyżej 32 znaki, dymek najwyżej 48 w jednej linii, bez słów sterowania i „(K)”; reszta idzie w szczegóły:
  czwarty argument `Tooltip.attach` zwracany wprost przez `scope:Computed(function(use) return Text.get(...) end)`
  (tak `tests/TextScan` widzi szczegóły bez limitu; tekst trzymany w zmiennej lokalnej liczy jako linia HUD), a „i”
  nagłówka to `Info` wpisane wprost w propsy `PanelHeader`. Lista A w `tests/fixtures/textcaps/A.luau` jest pusta, więc
  za długi nowy tekst A wywraca `textcaps.spec`. Po przeglądzie pakietu A: pudełko w `HudSlots.join` liczy wysokość z
  wyboru gracza (`open`) i nigdy nie czyta kolumny (`forced`, zwinięcia, miejsca ani slotu), bo kolumna wraca do niego
  przez `joined` i Fusion przerywa pętlę; `hudslots.spec` sprawdza to w źródłach i na prawdziwym Fusion
  (`tests/FusionGraph`). Element stosu telefonu ma najwyżej `PhoneHud.PANEL_WIDTH` (210), panel w strefie bierze
  `HudSlots.sizeOf` i mieści w niej swoje wiersze (bez `AutomaticSize`), `Value` nagłówka stoi tylko w zwiniętym panelu
  (`KeepValue`, gdy treść jej nie mówi), przytrzymanie dłuższe niż `PotionPress.TIP_HOLD` nie naciska przycisku HUD z
  dymkiem na dotyku (`hudtips.spec`), a wywołanie tekstu podaje każdy znacznik klucza (`textargs.spec`).
- **Usługa z przyciskami w stopce okna** (plan UI 2026-11-10, pakiet D, etap przyjęcia po pakiecie C): funkcja `build`
  okna zwraca `Window.Parts` (`{ Content = ..., Footer = ... }`), a główne przyciski stoją w `Footer`: rząd 52 px
  wyrównany do prawej, przycisk z `Size = UDim2.new(0, szerokość, 1, 0)`, a grupa od lewej (filtry, podpowiedź, strony)
  to jedna `Frame` na cały rząd z własnym `UIListLayout`. Okno z zakładkami: widok zakładki zwraca `{ View: Instance,
  Footer: Fusion.Child }`, okno trzyma `Computed` wybranej zakładki i podaje `Content` (pasek `Tabs`, pod nim ramka z
  `use(view).View`) oraz `Footer` jako `Computed` z `use(view).Footer`; każda zakładka daje swój rząd, więc stopka nie
  stoi pustym pasem. Widok zaczyna się pod paskiem zakładek w `GearLayout.tabsTop(scroll)` (`true` przy `Tabs` z `Scroll
  = true`), a `Tabs` nie dostaje własnej wysokości. Funkcja widoku w `GearLayout` liczy w ciele okna nad stopką
  (`GearLayout.area(..., footer)` = `WindowFrame.body`), a przyciski w rzędzie stopki
  (`GearLayout.footerRow(szerokość)`, od 0). Test w `tests/gearlayout.spec`: przypadki `cases(okno, pod, true)`, `check`
  dla widoku, `footerRow` dla przycisków (wysokość `GearLayout.BUTTON`) i plik okna na liście testu „the services' main
  buttons stand in the window's Footer”. Jedno ciało wyższe niż okno na telefonie (handel) to `Scroll = true` w
  `Window.Parts`, z częściami od góry (`fromOffset`), nie przypiętymi do dołu. Pasek akcji przy slotach, poza stopką,
  okno zgłasza tooltipowi: `ItemTooltip.avoid(scope, pasek)`. Liczby `GearLayout` to miary ramki okna i `Theme`
  (`WindowFrame.FOOTER`, `TAB_HEIGHT`, `tabStrip`, `Theme.Size`); nowa miara dostaje porównanie w teście „measures with
  the window frame's and Theme's sizes”. Główny przycisk w stopce się nie chowa, tylko szarzeje (`Disabled`), a pierwsza
  w rzędzie stoi linia, która mówi, dlaczego jest szary, a gdy jest czynny, podaje jego cenę (u kowala `Picker.status`:
  `Reason`, `Hints` dla wyciszonych podpowiedzi, `Price`, `Inset` = szerokość przycisków z odstępami); test w
  `gearlayout.spec` mierzy każdy powód i najdroższą cenę w dwóch liniach Small 17 na każdym ekranie. Ramka z `UIStroke`
  w przewijaniu stoi o grubość ramki od jego krawędzi, bo przewijanie ucina wszystko poza sobą, a lista, która na niskim
  telefonie nie mieści dwóch wierszy, dostaje niższe wiersze z funkcji widoku w `GearLayout` (jak
  `GearLayout.smithCraft` z rozmiaru widoku w `UI/ViewSize`).
- **Efekt z siatki Blender** (2026-12-07): siatka efektu umiejętności to jeden MeshPart w
  `ReplicatedStorage.Assets.Vfx.<nazwa>` (może siedzieć w Modelu z Import 3D; bez obrotu, Y w górę, przód -Z, rozmiar
  około jednostkowy). Nowa siatka: wpis w `Data/VfxMeshes.meshes` (`axis` i `span`: która oś mierzy promień / długość
  i ile jej przypada na studs wywołującego, `anchor` `centre`/`base`/`front`, domyślny materiał, przezroczystość,
  krzywa z `timing`) i nazwa na liście `tests/vfxmesh.spec.luau`. W elemencie (`Vfx/Library`, `WkFx`, `Lm*`,
  `HazardFx`) najpierw `MeshFx.play(nazwa, ramka, { measure = studs, color, seconds, … })` (sam rośnie, obraca się,
  gaśnie, może iść za `follow`) albo `MeshFx.take` + `MeshFx.place` dla części, którą element rusza sam (pocisk,
  spadająca skała); `nil` = brak siatki albo limit urządzenia (`VfxMeshes.maxLive`), wtedy zostaje stary wygląd.
  Dodatkowa warstwa (nie zamiennik) dostaje `optional = true` i `simple` (znika daleko i na niskiej jakości). Zwrot
  części zawsze przez `Pool.release` / `Pool.later` (trafia do `MeshFx`). Liczby elementu w `VfxMeshes.pieces`.
- **Wygląd do kupienia w edytorze** (2026-12-07): opcja kreatora (twarz, skóra, fryzura, broda, ozdoba, malunek) staje
  się płatna przez `paid(wpis, cena, weekly?)` w `Data/ClassLooks` (cena w Smoczych Odłamkach, 150–400); kosmetyk
  `look_<id>` rodzaju `look` robi się sam (`Data/Cosmetics`), potrzebna tylko nazwa `cosmetic.look_<id>` w obu Locale.
  Nowa twarz: wpis w `FACES`, obraz klasycznej twarzy w `BodyLooks.blockFaces`, `look.face.<id>`; nowa fryzura
  (2026-12-09): funkcja w `tools/faces/hair_kit.py` (czapka `Hair(id, Hairline(...))` + pasma `h.lock(...)`, role
  hair / hairdark / hairlight, wpis w `STYLES`), podgląd `hair_preview.py --out <dir> [--tall|--close] <id>`, potem
  eksport zestawu twarzy jak niżej; w grze wpis w `HAIRS` (`hair(id, styl)`) i `look.hair.<id>`. Włosy Roblox w
  `BodyLooks.hairs` są już tylko zapasem, gdy w zaimportowanym modelu brak fryzury (`BodyLooks.kitHair`); fryzura bez
  własnych włosów Roblox dostaje zastępcze w `BodyLooks.hairStandIn` i pojawia się w kreatorze dopiero, gdy model w
  grze ma jej części (`AvatarBuild.hairAvailable`). Jedna część najwyżej 8500 trójkątów (eksport odmawia; podziel
  pasma na kilka części, np. `left` / `right`); część półprzezroczysta (np. zarost) w `FaceKit.TRANSPARENCY`.
  Nowa broda / ozdoba (2026-12-08): model w `tools/faces/face_kit.py` (`build_beards` / `build_details`, części
  `<id>-<część>` z rolą koloru i kotwicą), `face_blend.py --out <dir>` (GLB + `face_kit.json`), `gen_pieces.py`
  (`Data/FaceKitPieces`), import GLB w Studio i `sort_imports`; do tego zapasowy rysunek z części w `Data/FaceParts`,
  wpis w `BEARDS` / `DETAILS` i nazwa w Locale. Nowy malunek: obrazek w `make_face_art.py` (układ klasycznych twarzy),
  wgrany, id w `BodyLooks.paints`, wpis w `PAINTS`. Podgląd: `face_blend.py --render mask_face+<id>`. Nowe pole wyglądu: `ClassLooks.FIELDS`, `DEFAULT_LOOK`, koniec `CharacterLook.WIRE` i `"string?"` na końcu
  `CreateCharacter` / `SetCharacterLook`. Potem `lune run tools/wikidump.luau`; `tests/lookshop.spec` sprawdza resztę.
- **Część stroju z chmury zamiast części zestawu z PC** (2026-12-09): model w `tools/kits/parts_kit.py` (grupa w
  `GROUPS`, części `<grupa>-<część>` z rolą koloru z `ClassKits.ROLES` i częścią ciała; futro układane jak dachówki
  `shingle`, pod brodą najwyżej `face_cap`, bo twarz jest malowana na płachcie przed głową), eksport
  `parts_kit.py --out art/kits` (GLB + `tools/kits/kit_parts.json`), `python3 tools/kits/gen_kits.py`, podgląd na
  figurze `fitting.py --glb art/kits/kit_parts.glb --kit kit_parts --only <grupa> --close [--standin "..."]`
  (pudełka części zestawu z `kits_boxes.json`). W grze wpis w `ClassKits.PATCH` (`add` grupy, `hide` zastępowane
  części); dopóki w miejscu nie ma modelu `ClassLooks.kit_parts` z tymi grupami, strój wygląda po staremu. Część
  zestawu, która tylko stoi za wysoko (kołnierz na ustach) albo odstaje (łańcuchy przed pasem, aureola za plecami),
  poprawia `ClassKits.FIT` (`drop` / `squash` / `nudge` / `depth`) bez importu. Szaty: spódnica zestawów to rura na
  każdej nodze (`flap()` w skryptach zestawów), więc rdzeń szaty `robe_core` w `parts_kit.py` (wymiary rur
  w `CLERIC_SKIRT` / `MAGE_SKIRT`) wypełnia środek, a `lining` zakrywa otwarte końce rur; podgląd w chodzie i biegu
  ze zrekonstruowanymi rurami nóg jak przy futrach (`--poses idle,walk,run`).
  Strona ścian (2026-12-09): Roblox rysuje siatkę tylko z jednej strony, tej, po której rogi ściany idą przeciwnie
  do wskazówek zegara; podgląd z Cycles pokazuje obie strony, więc odwróconą ścianę widać dopiero z `--onesided`
  (`fitting.py`, `hair_preview.py`: tył ściany przezroczysty jak w Roblox). Rury
  `hg.loft` / `fk.loft_up` / `tube_along`, czapki włosów i `patch` patrzą już na zewnątrz; powłokę, której strona
  zależy od kolejności rzędów, oddaj przez `hg.outward(m)`. Eksport zestawu twarzy i części strojów odmawia, gdy
  któraś zamknięta część patrzy do środka (`hg.inward_parts`).
  Panele przy nogach (2026-12-09): każda część zestawu przyspawana do uda lub łydki (rura szaty, poły, buty)
  poszerza tę nogę dla tabardów, stuł i peleryn (`ClassKit.legReach`, atrybuty nogi `ClothReachTop` /
  `ClothReachBottom`, `ClothController`), więc panel jedzie po rurze szaty zamiast w niej znikać; `fitting.py` liczy
  to tak samo. Rzeczy wiszące przy biodrze (księga, fiolki) przesuwa nad poły `ClassKits.FIT`. Podgląd z atrapami
  zapisuje `tools/kits/kit_robetest.json`: `gen_kits.py` go pomija, nie commituj go.
  Zgięcia długich paneli (2026-12-09, peleryny i tabardy „jak deska”): wpis w `ClassKits.SWAY` dostaje `folds`
  (wysokości zgięć w ramie zestawu, np. `KNEE` = kolano −1.95, `CAPE_FOLDS` = pas i kolana), a
  `tools/kits/fold_parts.py` tnie część zestawu na segmenty w tych wysokościach (zakładka 0.06 za zgięciem, cieńsza
  o `INSET`, żeby ściany się nie pokrywały); `parts_kit.py --src <źródła zestawów>` dokłada je do części z chmury jako
  grupę `fold_<zestaw bez kit_>`, części `fold_<zestaw>-<część>_<k>` z `fold = {y, z}` (oś zgięcia: najbardziej
  wysunięty do przodu punkt panelu na tej wysokości). Źródła zestawów (GLB z PC) są na gałęzi `rc/stroje-zrodla`
  (`git fetch origin rc/stroje-zrodla && git archive FETCH_HEAD art/kits_src | tar -x -C <katalog>`). W grze
  `AvatarBuild` zakłada segmenty zamiast całych części, gdy zaimportowany `kit_parts` ma tę grupę, a
  `ClothSway.chain` zgina je łańcuchem: segment wisi tam, gdzie zostawił go poprzedni, niżej peleryna odchyla się
  bardziej (`Config.Cloth.fold`), a segment, który nie ominie nogi, odpycha ten nad sobą. Panele przy pasie idą
  pierwsze; peleryna zostaje co najmniej tak daleko jak tylny tabard na swoich wysokościach. Noga to rura grubości
  r prostopadle do swojej osi (poziomo wyrzucona łydka jest tak wysoka, jak jej rura), wydłużona o to, ile części
  na łydce sięgają za kostkę (`ClassKit.legPast`, atrybut `ClothReachPast`). Podgląd:
  `fitting.py --glb <zestaw z gałęzi> --parts <kit_parts.glb> --poses idle,walk,run`; `--hide <prefiksy>` chowa
  części, `--probe back:x,y` wypisuje, przez co przechodzi promień z kamery przez ten piksel (co przebija co).
- **Jaskinia z korytarzem** (2026-12-08): wpis w `Data/CaveTunnels` pod id portalu jaskini (`<mapa>_<jaskinia>`):
  `len`, `turn`, `down`, `stairs`, `wall` / `floor` (materiały terenu), `style` (styl z `WorldGen/Tunnel.STYLES`) i
  `front` (gdzie zaczyna się skała, za licem fasady wylotu). Fasada generatora przy wylocie zostawia przejście przez
  `Tunnel.opening(bp, id, ...)` zamiast pełnej bryły, bez `Kit.portalHole` i bez `frames` (ramę portalu daje sala). Nowy
  styl: wpis w `Tunnel.STYLES` (rodzaj światła, kolor, kamień) i gałęzie w `passage` / `hallProps`. Potem
  `lune run tests/run.luau` (`cavetunnel.spec`: skała nad stropem, próg, wolne przejście, schody) i `npm run data`.
- **Scena do filmu** (2026-12-25, `/film <numer>`): wpis na końcu `Data/FilmScenes.list` (`n` po kolei; `map`, `stand`, `face` i ścieżki
  we współrzędnych mapy albo `boss`; `heroes`, `crowd` z planem `stroll` / `column` / `ring` / `hunt`, `packs`, `takes` z kamerą `orbit` /
  `follow` / `pos` + `look`; `hud = true` = gra właściciel, bez ujęć, raz po polsku i raz po angielsku; dopisek `solo` odgrywa scenę bez tłumu) i nazwa `film.scene.<n>` w obu językach. `filmscenes.spec` sprawdza
  nazwy, sprzęt klas, przejścia między budynkami i czy tłum się nie powtarza. Kadr bez Studio: `tools/maps/filmcams.luau`, potem
  `tools/maps/filmview.py` (miejsce z modelami, pudełka zamiast postaci). Twarz `k_...` w `LOOKS` = kobieta; strój musi mieć jej krój.
- **Ujęcie do filmu promocyjnego** (2026-12-10, `/film`): wpis w `Data/FilmShots.list` (`map`, `stand` i `face` we
  współrzędnych mapy, `hour`, `seconds`, kamera: `pos` + `look` (klucze, y bezwzględne) albo `follow` (jazda / marsz do
  `to`, `ride` = id wierzchowca) albo `orbit` (dookoła postaci, kąt 0 = za plecami); `moveAt`, `walkSpeed`, `attack`,
  `casts`, `spawns` z przesunięciem od `stand`), ewentualnie id w `FilmShots.sets`. Współrzędne najprościej zmierzyć w
  Studio Play (pozycja kamery i celu minus `Maps.offset`). Test `filmpath.spec` sprawdza mapy, potwory, wierzchowce i
  umiejętności. Nagranie: `/film <id>` w Roblox Player, Escape przerywa. Ujęcie w miejscu postaci: `here = true` (bez
  `map` i `stand`); kamera wokół bossa: `focus = "boss"` + `orbit` liczone dla bossa wysokości 10 (większy boss mnoży
  promień). Słowo zależne od klasy (`/film skills`): `FilmShots.perClass[słowo] = true` i ujęcia `<słowo>_<klasa>`.
  Walka drużyny: `/film crew` (pozostali gracze serwera walczą sami z najbliższym bossem); umiejętności i odległość
  od bossa każdej klasy w `FilmShots.crew`.
- **Strój warstwowy (odzież warstwowa Roblox z klatkami)** (2026-12-11): wygląd klasy to stos warstw w
  `Data/LayeredLooks` (`ITEMS[id].layers` od spodu: `asset` = `lc_<wygląd>[_<warstwa>]`, `role` = rola koloru z
  `ClassKits.ROLES`, daje kolor i materiał uchwytu; `replaces` = wzorce części zestawu, które zakrywa; `BY_KIT`).
  Model: przepis w `tools/layered/garments.py` (pierścienie `Robe` / `Sleeve`, `band`, `studs`, `front_strip`; pierwsza
  warstwa ze spódnicą podaje `skirt`; `weights`: `hips` = gdzie nogi oddają LowerTorso, `hand` = udział dłoni w
  rękawie). Budowa (bpy 5.3.1, Python 3.13): `python tools/layered/build.py --templates <szablony> --out <katalog>
  [--looks ...] [--kits <art/kits_src z gałęzi rc/stroje-zrodla>]`; szablony Robloxa (`BlockyCharacter.fbx`,
  `Combined-Template.fbx` z Avatar Templates) nie idą do repo (w projekcie: `stroje-warstwowe/szablony`). Wyjście: FBX
  na warstwę (szkielet R15, siatka z wagami, `<nazwa>_InnerCage` / `_OuterCage`, `BodyFront_Att`), `manifest.json`,
  podgląd (`<wygląd>_kit.png` z częściami zestawu, które zostają, ustawionymi jak w grze: `tools/layered/kitview.py`).
  Klatka wewnętrzna pierwszej warstwy = klatka ciała blokowego przeniesiona przez UV na topologię szablonu, każdej
  następnej = zewnętrzna poprzedniej. Zasady: warstwa ≤ 4000 trójkątów (build przerywa), części zestawu, które
  zostają, robiono pod obrys starej sztywnej szaty, więc nowa go trzyma (`kitview.kit_on_body(..., covered=True)` daje
  stary obrys), punkty poza klatką zewnętrzną (wypisuje build) tylko w zakryciach (wnętrze rękawa przy tułowiu).
  Import: Studio Import 3D wszystkich `lc_*.fbx`, potem `tools/studio/sort_imports.luau` w Command Bar
  (`Assets.Layered.<nazwa>`: Accessory, Handle z WrapLayer; 2026-12-13: ustawia `Handle.DoubleSided` i to samo na
  kopiach `lr_*` w zestawie, bo ściany warstw są jednostronne i wnętrze rękawa / spódnicy prześwitywało; skrypt gry
  tej właściwości nie zapisze). W grze `Logic/LayeredLook.worn` (wszystkie warstwy są, nigdy w podglądzie ani na
  figurze `rigid` z `AvatarBuild.applyProcedural`: ViewportFrame i posąg bez Humanoida nie dopasowują warstw, surowe
  stały obok ciała) i `AvatarBuild.placeLayered` (`WrapLayer.Order` = `LayeredLooks.ORDER` + k, `AutoSkin`
  wyłączony: własne wagi). Test `layeredlook.spec`.
- **Stary strój przerobiony na ciało B** (R11): `{ bodyB = "<id>" }` przy tym samym wpisie w `Data/Cosmetics` (id i źródło bez zmian),
  wpis w `OutfitsB`, obraz kafelka `kosmetyki/<id kosmetyku>_b` w nowym arkuszu (stary obraz zostaje do jego wgrania).
- **Strój męski albo kobiecy** (2026-12-25): id w tabeli `BODY` w `Data/Cosmetics` (brak = pasuje obu), odpowiednik dla drugiej płci w `PAIRS`
  (męski → kobiecy; kupno jednego daje oba). Nowe wołanie `outfitOf` / `canEquip` / `applySet` dostaje `CharacterLook.fitOf(look)`.
- **Strój tylko dla kobiet na ciele B** (K02, 2026-12-26): jak każdy strój na ciele B (`roblox_b.py`, pliki `lb_` i `kb_` też trzeba wgrać: `BodyB.ready` i
  `sort_imports` biorą z nich gotowość i wygląd) + `"f"` w `BODY`, a potem kobiecy krój `lbk_` / `kbk_`: `roblox_k.py --outfits <PEŁNA lista>`, bo `Data/OutfitsK` pisze od nowa.
  `extract.box` (torba, kołczan) wycina się przed przełożeniem na kobiece ciało; tkanina, która na niej wychodzi przez wierzchnią: `STACKED` w `roblox_k.py`.
  Do wgrania arkusza kafelek pokazuje obraz podobnego stroju: `UiArt.STAND_IN`. Kafelek: `okno/render_postaci.py` (`WOMEN`: głowa i fryzura), `okno/ikony.py`; światła: `okno/ikony_swiatel.py`.
- **Podstawowy strój klasy** (R10): `bodyB` przy `kit` w `Data/ClassLooks`, wpis w `OutfitsB`, obraz kafelka `outfit_class_<klasa>`.
- **Ciało B / strój warstwowy na ciele B** (postac R02, 2026-12-16): strój modelowany na `tools/postac/cialo_b.py`
  (moduł `tools/postac/stroje/<id>.py`, warstwy jako obiekty skórowane na kości R15, GLB + mapy kolor / normal / MR),
  wpis w `OUTFITS` w `tools/postac/roblox_b.py` (`glb`, `maps`, `layers` od spodu, `rigid` = warstwy sztywne, `glow`,
  `hood`), budowa `python -I tools/postac/roblox_b.py --templates <szablony> --src <katalog z <id>/> --out <paczka>
  --data src/shared/Data/OutfitsB.luau` (bpy 5.3.1, wątki Cycles 1), potem stylua. Wyjście: `body_b.fbx`,
  `lb_<id>_<warstwa>.fbx` (≤ 4000 trójkątów, przerywa), `kb_<id>.fbx`, tekstury, `raport.json`. W grze: wpis
  `classOutfit(..., { bodyB = "<id>" })` w `Data/Cosmetics` + nazwa `cosmetic.<id>` pl/en; `Util/BodyB.ready` pilnuje,
  że ciało, zestaw i wszystkie warstwy są w miejscu (inaczej zestaw klasy). Import: Import 3D (ciało jako rig R15,
  `lb_*` jako odzież warstwowa, `kb_*` zwykłe modele), potem `tools/studio/sort_imports.luau`. Model wstawiony z zasobów
  (InsertService) zamiast Import 3D: ten sam skrypt odpina go od paczki (`PackageLink`) i przenosi punkty warstwy z `RootPart` na siatkę
  (2026-12-24). Szablonów Roblox ani
  plików z ich siatek (głowa, klatki, FBX) nie commitujemy. R03 (2026-12-16): budowa tylko nowych strojów `--only
  <id,...>` (wpisy pozostałych w `OutfitsB` zostają); `fit = "strict"` (0 punktów poza klatką), `extract` (część
  sztywna wycięta z warstwy po kościach), część sztywna na własnej kości (latarnia, koniec chusty) z `swing` =
  `{ hinge = "top" | głowa kości, amp, most }` kołysze się przez `ClothController`, `glows` z `swing` jadą z nią.
  R04: `extract` z `box` (współrzędne Blendera: kawałki siatki leżące całe w pudełku, gdy część ma wagi jak warstwa),
  `pin` (część sztywna w całości na jednej części ciała), glow bez `light` = sam Neon; `hood = true` chowa fryzurę i
  włosy z katalogu (zawój, czepiec). R05: `swing` z `with` (łańcuch kości, np. `HoodTail` + `HoodTailEnd`, kołysany jako
  jedna część wokół zawiasu pierwszej kości); warstwę, która wychodzi poza klatkę (kołczan, torba ze zwojami), robi się
  sztywną (cała warstwa w `rigid` albo `extract.box` + `pin`).
- **Barwnik na stroju B** (postac R11, 2026-12-23): mapa barwienia = atlas stroju z odbarwioną tkaniną główną i maską w
  kanale alfa. Kolejny strój, po jego wpisie w `Data/OutfitsB`:
  1. Do folderu `--src` skopiuj z wersji, która jest w grze: `<id>.glb`, `<id>_atlas.png`, `<id>_normal.png`, `<id>_mr.png`, `<id>_maska.png`.
  2. Wpis na końcu `OUTFITS` w `tools/postac/barwniki.py`: `mask` = kanał gotowej maski (tylko gdy hafty są w niej czarne) albo
     `layers` (warstwy z tkaniną) + `seed` (jej kolor w atlasie) + `near`; `name` = podpis na planszy. W razie potrzeby: `skip` (haft w tym samym
     kolorze), `parts` (druga tkanina: `level`, `hold`), `fold` (głębsze fałdy), `pleats` (fałdy na płaskiej spódnicy), `calm` (plamy), `outline` (obrys haftu), `dust` (kurz u dołu).
  3. `maps --only <id> --peek plik.png` (różowe = barwione), potem `board` z barwą ciemną, jasną i czerwoną, przód i tył.
  4. Wydrukowany średni kolor do `Data/OutfitDyes.cloth`; tkanina tylko na plecach: także `OutfitDyes.back` (garderoba pokazuje barwę od tyłu).
  5. `pack --only <id>,... --name dyes_rNN`: po jednym kwadracie `dye_<id>` na strój; pliki już przekazane do importu zostają, nowy
     dostaje kolejny numer (`dyes_7.fbx`). W Studio Import 3D i `tools/studio/import_dyes.luau`.
  Blokady nie trzeba zdejmować: strój przyjmuje barwniki (`BodyB.takesDye`), gdy jest `Assets.BodyB.dye_<id>` z teksturą, a do tego czasu
  serwer i okno odmawiają. Gra: `Util/BodyB.dye`, kolor z `Logic/OutfitDye.tint`. Próbka barwnika w oknie: `BodyB.dyeColor` (pokazany
  strój) albo `UI/DyeLook` (noszony), nie `def.color`. `OutfitDye.same(bodyB, dye)` = barwa prawie taka jak tkanina stroju.
  Nowy barwnik: `BODY_B_DYES` w `Data/Cosmetics`, gdy jego `main` jest za blisko innej barwy (`outfitdyes.spec`, `OutfitDyes.APART`).
- **Strój z garderoby jako odzież warstwowa + zestaw** (2026-12-12): model w `tools/layered/wardrobe.py` (funkcja
  zwracająca `Outfit(model, "kit_lc_<model>", kolory podglądu)`: `o.layer(sufiks, rola, kształt, skirt=, weights=)` od
  spodu, `o.rigid = lambda objs: ...` dokłada części sztywne `o.piece(nazwa, kształt, rola, część R15)` i panele
  kołysane `o.panel(...)` / `cape(...)` / `tabard(...)` z zagięciami), wpis w `LOOKS`. Budowa: `python -I
  tools/layered/build.py --templates <szablony> --out <katalog> --outfits <model>` (FBX warstw, GLB zestawu, JSON-y,
  generuje `Data/LayeredKitSway` i `Data/LayeredOutfits`), potem `python3 tools/kits/gen_kits.py`, stylua. Strój w
  `Data/Cosmetics` przez `sheetOutfit(id, kit, cena, ikona, kolory, body, zapasowe garments)` i nazwa
  `cosmetic.<id>` (pl, en); ten sam model w innych kolorach = kolejny wpis. Głowa w zestawie (hełm, kaptur) chowa włosy.
  Długa spódnica lub szata: najpierw `hose(o)` (nogawice), rozcięcie lub otwór w warstwie: podszewka od środka i pasy
  lamówek cięte tym samym `cut`; po budowie obejrzyj wiersz chodu w `<model>.png` (prześwity, gołe nogi, druty lamówek).
  Panel, którego góra leży na barkach (peleryna): build zapisuje w `tools/layered/sway/<kit>.json` `face` (twarz pod
  zawiasem), bez tego gra odpycha go od pleców (2026-12-12).
  Ikona w garderobie: render modelu `tools/icons/outfit_icons.py`, ramka `outfit_icon_frame.py` do
  `Graphics\tylko_2d\kosmetyki`, potem `import_ui.py --only kosmetyki` (`tools/icons/README.md` → „Ikony strojów”).
- **Pet ze szkieletem (Blender)** (2026-12-11): specyfikacja `tools/pets/spec_<id>.py` (kształty SDF, kości, malowanie;
  czworonóg dziedziczy `quad.py`), budowa `cd /tmp && python <repo>/tools/pets/build.py <id...>` (bpy 5.3.1 jako moduł,
  Python 3.13; wyjście `/tmp/pets_out/build`: `pet_<id>.glb`, tekstury, `pet_<id>.json`, podgląd). GLB do `art/pets/`,
  zrzut do `tools/anim/rigs/`. Ruch: wpis w `Data/PetRigs` (`kind` quad / owl / dragon / frog / wisp; `scale` = ile razy
  większy od modelu stoi w grze, długości wpisu zostają w skali modelu; `room` = odstęp zwierzaka modelowanego od razu w
  wielkości z gry, ile razy jest dłuższy od małego; `lids` = kierunek
  kości `LidL` / `LidR` ze zrzutu; `ground` = łańcuchy nad ziemią z końcówką ostatniej kości ze zrzutu; czworonóg:
  `sitPose`, ogon i podwinięcie łap dopasowane do zrzutu), id kosmetyku → model w `Data/PetModels.MODEL`. QA:
  `lune run tools/pets/qa_motion.luau <model> <scenariusz> <czasy> > f.json`, potem `python tools/pets/qa_render.py
  <glb> f.json out.png` (podłoga łapie tylko cień: co jest pod ziemią, znika z obrazka, liczby sprawdza
  `petrigs.spec`, kadr podglądu `petframe.spec`). Oddech (dymek z nozdrzy): pole `breath` w `Data/PetRigs`, rysuje go
  `client/Vfx/PetBreath`. Nowy model zwierzaka, który jest już w grze: nowa nazwa w `PetModels.MODEL`, stara w `FALLBACK`, oba wpisy w `PetRigs`. Podgląd w oknie: `Components/PetPreview`, we własnym viewporcie
  `Anim/PetActor`. Import: Studio Import 3D, potem `tools/studio/sort_imports.luau` (`Assets.Pets.<model>`). Obrazek
  na wiki: `python tools/pets/wiki_render.py wiki/public/img/mobs art/pets/pet_<id>.glb` i wpis `{ "fixed": true }`
  w `tools/wiki-renders/overrides.json` (wtedy `npm run renders` go nie nadpisuje), potem `npm run renders` (manifest).

## Wygląd wierzchowca (2026-12-13)
1. `Data/Cosmetics`: wpis `mountSkin("<id>", "mount_<wierzchowiec>", cena, ikona, fx)` (albo stary wygląd w
   `MOUNT_OF`); nazwa w `Localization` pl/en (`cosmetic.mountskin_<id>`), ikona komórką `mountskin_<id>` w `Data/UiArt`.
2. Zestaw w Blenderze: skrypt w `tools/mountgear/kits_<zwierzę>.py` (części z `parts.py`, materiały `mats.py`,
   punkty ciała `lms.py`), budowa `tools/mountgear/build_all.sh` → `art/mounts/gear/gear_mountskin_<id>.glb`
   (≤ 18.5k trójkątów, atlas 1024) + podgląd i ikona.
3. Właściciel: Import 3D (Rig Type Custom) → `tools/studio/sort_imports.luau` → `Assets.MountGear` → Ctrl+S.
   Gra (`Util/MountGear`) skaluje i ustawia zestaw po kościach, `Anim/QuadRig` kopiuje ruch kości ciała na kości zestawu.
4. Wygląd jest per wierzchowiec: `account.cosmetics.mountSkins[mountId]`; garderoba pokazuje wygląd na jego zwierzęciu.

## Mechanika węzła drzewka 2.0 (TreeHooks, 2026-12-15)
1. Węzeł w `Data/Paths/<Klasa>Tree`: `values` + `passive.hooks = { <hak> = "<pole>" }` (warianty żywiołu: pełne `values`).
2. Logika w `server/Skills/Tree/<Kierunek>.luau` (moduł z polami z nagłówka `Skills/Tree/init.luau`: canCast, cooldown,
   damageMul, onSpellHit, onKill, onWave, onEnemyDeath ...); nazwa modułu w `MODULE_NAMES`. Czyste reguły w
   `Logic/Tree<Kierunek>.luau` + `tests/tree<kierunek>.spec.luau`; liczby spoza węzłów w `Data/Paths/<Kierunek>Rules`.

## Cel questa ze spotkaniem (Q-typy-zadan, 2026-12-15)
Typy `packLeader`, `defend`, `track`, `mechanic`, `miniboss` (opis pól: `Data/Quests/Types`, reguły:
`Data/QuestSpawnRules`). Wpisz cel w `Data/Quests/Main` / `Side` jako tabelę, np.
`{ type = "defend", n = 3, monster = "frozenKnight", map = "frostpeak", x = 628, z = 570, radius = 30, place = "place.keep", name = "quest.foe.frostCommander" }`.
Punkt: `anchor` albo `map` + `x`/`z` albo `area`; `track`/`mechanic` biorą `anchors` (istniejące kotwice `QUEST_ANCHORS`),
`n` = `#anchors + 1` (trop) / `#anchors` (mechanika) / 1 (przywódca, mini-boss) / liczba fal. Imię wroga `name` = klucz
`quest.foe.<id>` w pl/en. Potem `lune run tools/audit_quest_kills.luau` (walidacja), `tools/quest_budget.luau`, wiki.
Walka w fazach (Q-fabula): `miniboss` z `phases = { { at = 0.66, guard = "iceElemental", guards = 3, shield = true,
say = "quest.<id>.phase2" }, ... }` (progi HP malejąco w (0,1), `guards` 1–6; `shield` = boss nietykalny, dopóki żyją
strażnicy; `QuestEncounterService.stepPhases`). Cel po innym: `after = <indeks celu>` (kotwica otwiera się dopiero po nim,
`SideQuests.waiting`). Pomocniki w `Data/Quests/Main`: `pack`, `miniboss`, `defend`, `track`, `mechanic`, `after`, `mira`.

## Cały budynek z Blendera w mieście (2026-12-16)
Model z własnym terenem, NPC i światłami (kuźnia, koszary): sekcja `tools/kit/town_models.py` dla jego `build.py`
(siatka gruntu, obrys `core`, kolizja, światła, NPC, tabliczka, dojście, siatki do ukrycia), wpis w
`Data/Town/models.luau` (budynek `id`, model, `x`/`z`/`y`/`rot`, `blend`, `special`, co z planu znika: `clear`, nowe
`streets`), potem `python3 tools/kit/town_models.py ... --glb <do_wgrania>`, `lune run tools/town_lamps.luau`, wiki
`npm run data`. Opis: `docs/wyglad/BLENDER-MAPA.md` → „Całe budynki”.
Model tylko z GLB (miasto-R03): wpis w `SPECS` w `tools/kit/town_models.py` (bez własnej funkcji), uruchomienie
`<nazwa>=<katalog art>`, rejestr `GEO` w `Data/Town/init.luau`; miejsce bez budynku generatora: wpis bez `special`
(znak przez `town.sign.<id>`, `noSign` gdy bez tabliczki), inny budynek z drogi: `move`.
Model bez siatek terenu w GLB (miasto-R04, plac): `groundfn` w `SPECS` (funkcja terenu z build.py dopasowana do
miejsca), części, które wiszą poza terenem planu: `cut`; model zastępujący prop generatora: `props` w `models.luau`.
Kram i propy targu z Blendera (miasto-R05, `art/zespol/miasto/stragany`): kram stawia `TownGen/Props` (stragan z
`city.stalls`) w slocie `prop:stall<Rodzaj>` wg `Kit.stallKind` (id → Bread / Cloth / Pottery / Fish / Herbs / General;
inne id: własne słowo `stall_<x>`, bez slotu zostaje kram generatora). Prop targu: `Props.marketProp(bp, rodzaj, x, y, z,
ry)` w budowie planu (rodzaje `Props.MARKET_KINDS`: Cart, Barrels, Crates, AppleBasket, BasketRack, PriceBoard, Well,
Table; front modelu ku -Z ramki), bez modelu prosty klocek. Targ na Wyspie (R06): kramy i propy w planie (`docs/miasto/tools/plan.py`
`_STALL_ROWS`, `_STALL_KINDS`, `MARKET` z wymiarami `MARKET_SIZE` = `Props.marketSize`, przejścia `MARKET_WAYS`) →
`regen.sh` → `city.stalls` / `city.market` / `city.marketWays`; `Props.all` stawia propy, `town.spec` pilnuje Wyspy,
przejść i odstępów. Kilka kramów jednego rodzaju: id `stall_<rodzaj>_<n>`. Nowy model kitu z pliku wielu węzłów: wpis w `KIT`
w `town_models.py`, `<nazwa>=<plik.glb>` bierze siatki pustaka `<nazwa>` (reszta KitColors zostaje).
Most z Blendera (miasto R06): GLB i kolory przez `KIT` w `town_models.py`, dane (pomost, kolizja, światła, koło) przez
`python3 tools/kit/bridge_models.py <v02.glb>` (wpis w `BRIDGES`: id mostu planu, model, profil pomostu) →
`Data/Town/BridgeModels.luau`; `TownModels.placeBridges` stawia go zamiast `Bridge_<id>`; `bridgemodels.spec` pilnuje
dopasowania do `city.bridges`.
Dom z Blendera w slocie `house:*` (miasto R10): `blenderHouse({ model, foot = { front, głębokość, wysokość pudła },
door, half, anchor, stretch?, maxFront?, fallback })` w `Data/Kit` (front Blender −Y → `turn` 180, `closed` = bez rdzenia
`closeHouse`, skala z `KitSeat.houseFit`, front na linii ulicy); działka narożna: `corner` w `plan.py mark_corners` →
klucz `LotPads.kitKey`. Zapełniacz (scenka w ogrodzie): model w `KIT` (`town_models.py`), wpis `prop:fill<Rodzaj>` +
`Kit.fillerModel`, reguła sensu w `docs/miasto/tools/extras.py` (`FILL_KINDS`, `score`) → `regen.sh` → `city.fillers`
i `gardens[].clear`; bryły kolizji w `TownGen/Fillers.BODIES`; `fillers.spec` pilnuje miejsc.

## Miejsce questa (Q-otwarty-swiat, 2026-12-16)
- Punkt questa (cel `reach`, eskorta, spotkanie, podpowiedź z rozmowy, start towarzysza) nie dostaje gołych x/z: dopisz
  miejsce w `Data/QuestPlaces` (`<kraina>.<miejsce>`: `site` / `spot` / `town` / `anchor` / `cave` + `dx`/`dz`, albo
  `x`/`z`, trasa eskorty `<kraina>.route.<nazwa>` z `path`) i użyj go: `reachAt(id, r, place)` (Main/Side),
  `Talk.hintAt(id, place)`, `Talk.escortAt(npc, id, r, place, routeId)`, `Talk.joinAt(Talk.follow(...), id)`, spotkanie
  `{ at = id }`. Dopisz linię miejsca do `BEFORE` w `tests/questplace.spec`; `lune run tools/quest_places.luau` = 0 gołych.

## Element HUD w układzie gracza (HUD R02 dostosowanie, 2026-12-16)
1. Id w `Logic/HudLayout.SPECS` (`zone`, `phone`, `hide = false` dla nieukrywalnych, `only` dla jednego urządzenia)
   i klucz `hud.layout.el.<id>` w pl i en.
2. Jeden korzeń (`GuiObject`) o stałym rozmiarze bazowym w warstwie HUD (Screens Root albo `HudGate.Layer`), bez
   własnego UIScale nad nim.
3. Po zbudowaniu: `HudSlots.bind(scope, "<id>", root)` (opcje `{ place = false }`, `{ scale = false }`,
   `{ hide = false }`); pozycja, skala i ukrycie gracza wygrywają z własnymi. Przycisk telefonu: `TouchControl.bindPhone`.
4. Element kolumny (`HudSlots.join`) nie obsługuje ukrycia sam. Szczegóły: `docs/zespol/hud/R02/WPISY-dostosowanie.md`.

## Ważny budynek miasta na mapie (2026-12-17)
- Jedna linia w `src/shared/Data/MapLandmarks.luau`: `id` budynku z `Town.city.specials`, `nameKey` (`map.building.<id>`
  w `pl.luau` i `en.luau`), `major = true`, gdy nazwa ma być widać przy każdym przybliżeniu i budynek ma się rysować na
  minimapie. Pozycja, drzwi do „Idź do” i ludzie w środku (NPC z `at`) przychodzą z planu miasta (`Logic/CityLandmarks`);
  mapa M, minimapa, karta i wyszukiwarka biorą je same. `tests/citylandmarks.spec` sprawdza, że budynek jest w planie.

## Światło przy postaci (kosmetyk `light`, 2026-12-22)
1. Wpis w `Data/CosmeticLights`: do 5 brył (`pieces`), każda z `motion` (`orbit` / `hover` / `swing`, pola w
   `Logic/LightMotion`) i `parts` (do 4 prostych części, Neon razem najwyżej 15 na gracza) albo `model`; opcjonalnie `halos` (do 4 poświat
   zawsze przodem do kamery), `tails` (do 2 wstążek), `layers` (format `CosmeticStyles`, najwyżej jedna warstwa) i jedno
   `light` (≤ 2 / ≤ 12) w bryle `on` poza ciałem. Rytm: `motion.beat`; część rośnie w błysku o udział `glow`, poświata o
   `flare`. Świecąca bryła z warstw = Neon z przezroczystością, nie Glass (odblaski jak na żelu). Bez przezroczystej kuli wokół rdzenia
   (twarda skorupka): ciemny brzeg to poświata za płomieniem.
2. Model: `ReplicatedStorage.Assets.CosmeticLights.<nazwa>` ze znacznikami `__ref`, `__up`, `__fwd`; `__ref` stoi w środku
   bryły, a przy `swing` w haku. Część z „glow” w nazwie błyska z rytmem. Bez modelu rzecz nie jest oferowana.
   `flame = { x, y, z }` w bryle = miejsce płomienia od środka (od haka): tam siedzą PointLight i cząsteczki `core`.
3. `add("light_<x>", "light", 0, "✽", kolor, { hidden = true, color2 = … })` w `Data/Cosmetics` i `cosmetic.light_<x>` w
   `pl.luau` i `en.luau`. Oglądanie w grze: `/cosmetic give light_<x>`. Po ocenie: cena 300–800 zamiast 0 i bez `hidden`;
   z modelem `wiki = false`, a po jego imporcie (nowe części dopisz w `tools/studio/import_lights.luau`) `weekly = true`
   zamiast `wiki = false`. Potem `npm run data` w `wiki/`.
4. Klatki do oceny: `lune run tools/postac/swiatla/pozy.luau light_<x> 0.5,5.5 > p.json`, potem `render.py p.json STRÓJ.glb …`
   (na razie tylko bryły z prostych części).
- Nowy PointLight na postaci albo zwierzaku (nie tylko tu): `Util/WornLight.mark(light, slot)`, slot z `Logic/WornLights.ORDER`.

## Aura ze wstęgami (2026-12-23)
- W stylu aury w `Data/CosmeticStyles` pole `ribbons`: do 3 wstęg (`from`, `turn`, `outer`, `knee`), wspólne `inner`,
  `shut`, `width`, `rim`, rytm `every` / `close` / `hold` / `open`, `creep`, kolory `core` / `edge` (1 albo 2). Test:
  `tests/ribbonmotion.spec`. Klatki: `tools/postac/aury/klatki.luau` → `render.py` → `plansza_wstegi.py`.

## Rzecz na kafelku garderoby (2026-12-23)
- Wpis w `Data/Cosmetics` wystarcza: kafelek, karta i przyciski biorą się z niego. Do tego `cosmetic.<id>.sign` (jedno zdanie do 60
  znaków, co widać; bez niego zdanie rodzaju `wardrobe.sign.<rodzaj>`), a przy nazwie dłuższej niż 17 znaków `cosmetic.<id>.short`.
- Nowy sposób zdobycia (`obtain.<pole>`): słowo w `WardrobeShelf.from` i `wardrobe.from.<słowo>`, zdanie w `Wardrobe/Obtain`.
- Barwy stroju przy podglądzie: `tones` i `tone` w `Wardrobe/Model` (lista `{ id, color }`); kółka pokażą się same.
- Test: `tests/wardrobeshelf.spec`.

- **Twarz / fryzura / broda na głowie B**: model w `tools/postac/glowa`, siatki `<id>-<rola>[_dol|_gora]` (id z
  `Data/ClassLooks`, role `HeadB.ROLES`), eksport do jednego z trzech plików `face_b_*`, Import 3D i `sort_imports`. Nowe
  id: wpis w `HeadB.nearest` (fryzura, broda) albo `HeadB.faces` (twarz); broda na ustach albo detal na oczach w
  `HeadB.FOLLOWS`. Nakrycie głowy stroju: `hair` w `Data/OutfitsB`; pojedyncze fryzury, które
  strój przebija kołnierzem albo nakryciem: `HeadB.OUTFIT_STYLES` (`swap` = rysowana inna fryzura tej samej płci, zapis
  bez zmian; `never` / `only` = chowana). Strój nie może zostawić łysej głowy: test `headb`.
- **Kobieca fryzura (twarz, brwi)** (2026-12-25): wpis na końcu listy w `Data/ClassLooks`, `woman(hair("hair_k_x", styl))`
  (albo `woman(...)` w `FACES` / `BROWS`), `look.hair.<id>` w obu językach, najbliższy męski odpowiednik w
  `BodyLooks.womanStandIn` (głowa blokowa) i `HeadB.nearest` (rzeźbiona, dopóki brak siatek), siatki `hair_k_x-<rola>` w
  `face_b_hair`; gdy strój ją przebija, `swap` w `HeadB.OUTFIT_STYLES`. Kreator i okno „Wygląd” biorą listę z
  `CharacterLook.choices(pole, płeć)`. Testy: `looksex`, `classlooks`, `headb`, `wikidump` (liczby).
- **Własny efekt ataku bossa**: funkcja `{ wind?, blow }` w `BossFx.pieces`, nazwa w `Data/BossMotions` (`fx` ataku albo
  `events`), wpis w `EVENTS` w `tests/bossfx.spec.luau`; podgląd: `tools/vfx/bossfx/dump.luau`, potem `render.py`.
- **Styl awansu**: scena w `Logic/LevelUpScene.scenes`, jej nazwa w `STYLES` i w `Cosmetics.LevelUpStyle`, `levelup.style` kosmetyku.
  Rzecz, po której styl się poznaje, nigdy nie jest `extra`. `tests/levelupscene.spec` sprawdza budżet, zasięg, początek i koniec;
  klatki: `lune run tools/postac/awans/klatki.luau`, `tools/postac/awans/plansza.py`.
- **Ślad z własnym kształtem**: `walk` w `Data/CosmeticStyles` (wzór: `trail_spark`), `layers` zostają jako wygląd do wgrania tekstur, `needs` = lista
  ich kluczy. Limity pilnuje `tests/trailwalk.spec.luau`. Podgląd: `tools/postac/slady/klatki.sh`, potem `plansza.py` (tła: `tlo.py`).
- **Strój startowy klasy** (2026-12-24): wpis w `Data/StarterOutfits` (`cut`: warstwy zdjęte, kolor) i ten sam w `CUTS` w `tools/postac/starty.py`,
  teksty `look.outfit.<id>` i `cosmetic.outfit_start_<nazwa>`; `starty.py maps`, `board` (przegląd), `pack` → Import 3D → `tools/studio/import_dyes.luau`;
  kafelek `tools/postac/kafle_startowe.py` i wgranie arkusza `ui_starters_*`.
- **Strój-nagroda** (2026-12-26, niczego nie sprzedaje): 1. opis w `tools/postac/nagrody_stroje.py` (`look` = `nag_<nazwa>`, źródło, zdjęte części, malowanie, ozdoba), `nagrody.py maps`,
  `sheet`, `pack`. 2. Kosmetyk z `obtain` (cena 0) w `Data/Cosmetics` i wpis w `Data/RewardOutfits` z liczb `<look>.json` (`cloth`, `off`, `normal` = `own_normal`); resztę (`OutfitsB`,
  `OutfitsK`, `OutfitDyes`, `bodyB` kosmetyku) robi wspólna droga krojów, ta sama co strojów startowych. 3. Fryzury, przez które przechodzi ozdoba: `nagrody_wlosy.py` → `HeadB.OUTFIT_STYLES` (`offNape`).
  4. Import 3D samego `kb_<look>.fbx`, `tools/studio/sort_imports.luau`, potem `tools/studio/import_dyes.luau` (robi `dye_<look>`). Do tego czasu widać zestaw zastępczy. Test `rewardoutfits.spec`.
- **Droga / ścieżka świata** (2026-12-25): wpis w `roads` krainy (`Data/Areas/<mapa>`, `Data/Lands/<ziemia>`), ulicy (`Data/Town`) albo przejścia (`Data/WorldWays`). „Idź do” zobaczy ją samo (`Logic/RoadNet`); koniec drogi ma leżeć na innej drodze (do ok. 10 studów od jej brzegu), inaczej trasa dochodzi do niej na przełaj. `lune run tests/run.luau roadnet`.
- **Obraz mapy świata**: narysuj `tools/worldmap/paint.py`, wgraj, wpisz id w `Data/WorldPicture` (`overview`, `tiles`,
  `city`; ramka tylko tam). Puste `overview` = rysunek zastępczy z danych.
- **Znak na mapie świata**: `Logic/WorldAtlas.marks` + wygląd w `WorldMap/Atlas.look`; `secret` = trzeba go odkryć.


## Łowisko dla drużyny (2026-12-25)
- Sam wpis w `Data/Areas`: `groups = 0`, `kinds` = trzy rodzaje ról i `party = { min, max, roles = { guard, shooter, healer }, courtyards =
  { { x, z, r, groups }, ... }, elite = { kind, x, z } }`. Bez `profile`, `mix` i `packs`. Wzór: `FIXTURE` w `tests/partyground.spec`.
- Dziedziniec: grupy stoją 42 studów od siebie, więc 1 grupa mieści się w `r` ok. 20, 2 w `r` 30, 3 w `r` 35; razem ok. 8 grup. Miejsca
  płaskie i suche (10 studów wokół). `arrive` poza dziedzińcami. Ten sam test sprawdza każde żywe łowisko z `party`.
- Liczby wspólne: `Data/PartyGrounds` (skład grup, leczenie, czas dziedzińców), `AreaProfiles.PARTY` (życie, EXP, złoto, łup, powrót).
  Ile to daje na godzinę: `lune run tools/party_rates.luau [poziom] [obrońca strzelec leczący]`.

- **Skrzynka w Smoczym Sklepie** (2026-12-25): wpis w `Data/Chests` (grupy z wagami do 100: `rewards` = klucze z `Data/Products`, `pool` = ozdoby od–do ceny), teksty
  `premium.chest.<klucz>`, `.short` i `premium.chest.group.<id>`. Nowy rodzaj nagrody: `SHOP_KINDS` w `Logic/Chests` i `give` w `PremiumShopService`. Zasad pilnuje `tests/chests.spec`.

## Podgląd interfejsu bez Studio (`tools/uiview`, 2026-12-27)
Prawdziwy kod serwera i klienta gry działa w Lune na atrapie silnika, a okna rysuje Chromium. Bez świata 3D: podglądy
postaci to szare sylwetki, minimapa jest pusta. Potrzebne: `lune`, `node` z Playwright, `pip install fonttools brotli`.
- Start (ok. 1 min): `tools/uiview/start.sh /tmp/ui/pc 1920 1080` albo `… /tmp/ui/tel 844 390 touch`. Zmiana w `src` =
  start od nowa. Postać: wojownik, poz. 42, pełny zestaw, złoto, materiały.
- Skrypt w działającym podglądzie: `tools/uiview/do.sh /tmp/ui/pc < skrypt.luau`. Dostępne: `open("inventory")`,
  `close(id)`, `shot("nazwa", tlo?)`, `H.run(sekundy)`, `H.admin("gold", "500")`, `H.invoke("Remote", …)`, `wm()`, `report()`.
  Obraz: `/tmp/ui/pc/nazwa.png`, a w `nazwa.txt` lista błędów układu (CUT ucięty tekst, WIDE / TALL wychodzi z ramki,
  TINY < 9 px, KEY goły klucz tekstu, SCROLL, TOUCH pole dotyku < 44).
- Wszystko naraz: `sweep.luau` (wstaw przed nim `PART="a"` NPC i usługi, `PART="b"` okna), stany HUD-u: `hud.luau`.
- `CUT` bywa fałszywy o 1–2 % szerokości (krój zastępczy); przed poprawką porównaj z obrazem.
