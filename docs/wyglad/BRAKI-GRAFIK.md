# Brakujące grafiki (jedna lista, stan 2026-12-14)

Jedyna aktualna lista. Starsze (BRAKI-GRAFIK-3, -4, -5) są w `docs/archiwum/`.

Sprawdzone w kodzie na `main` (039b6713, 2026-12-14: 0 brakujących obrazków, 0 przedmiotów bez ikony) skryptem w Lune: każdy obrazek, o który gra może poprosić
(`Logic/UiArtKeys` → `UiArt.cell`/`UiArt.single`), każdy przedmiot (`ItemIcons.candidates` → `ItemIconAtlas.PNG`),
modele broni unikatowych (`WeaponLooks.assets`) i potworów (`Data/MonsterAssets`, wszystkie 50 mają model).
Reszta już jest: mapy, bossowie, portrety, lochy, HUD, niebo, efekty, dźwięki, aury, smugi, ramki.

**Dla Ciebie: tylko 11 modeli Tripo (sekcja B).** 29 symbolicznych ikon emotek (A6) robi Claude (owner 14.12).
**W trakcie: nic** (sekcja C). Wszystkie atlasy wgrane; id `ui_shop_02`, `ui_shop_05`, `ui_status_01` (wgrane 14.12) wpisuje wątek testów w Studio.
Nowe ikony emotek z A6 składa i podpina wątek emotek.

Co się zmieniło od części 5 (2026-12-09):
- Zrobione i usunięte z listy: 8 ikon unikatów Hrimvalda, fryzury `look_hair_mane` i `look_hair_warrior`.
- Nowe: 19 ikon emotek (nowe emotki z 12.12), symbol mapy „Zamrożenie EXP”, 6 ikon nowych materiałów kowala
  (5 rzadkich + Pióro Harpii).
- Przeniesione do „w trakcie”: 16 starych strojów klas + 40 nowych strojów z arkusza (renderuję w Blenderze)
  i 2 wyglądy broni z areny (przerabiam ikony efektów broni).

Zasady:
- Żadnej krwi, ran, odciętych części, surowego mięsa ani czerwonych plam (moderacja Roblox,
  `tools/icons/content_block.json`). Każdy prompt to powtarza. Czerwień tylko jako ogień, żar, metal albo tkanina.
- Zapisuj dokładnie pod ścieżką z promptu, w folderze `D:\Dev\Graphics\` (np.
  `Graphics\tylko_2d\umiejetnosci\warrior\skill_spoilsOfWar.png`). PNG 1024×1024.
- Osobna rozmowa w ChatGPT na każdą sekcję; pierwsza wiadomość to jej **Start**, potem po jednym prompcie.
- Gdy skończysz, napisz „grafiki gotowe”. Ja składam atlasy (`tools/icons/import_ui.py`, `import_graphics.py`) i kładę
  gotowe pliki do wgrania w `D:\Users\vdapi\Downloads\do_wgrania\`, Ty wgrywasz wszystko naraz.

---

## A. Ikony AI — do zrobienia tylko A6 (emotki)
### A1. Umiejętności — ZROBIONE 2026-12-12 (atlas `ui_skills_03`, wgrany)

### A2. Efekt Krwawienie — ZROBIONE 2026-12-12 (atlas `ui_status_01`)

### A3. Tytuły znawcy regionu — ZROBIONE 2026-12-12 (atlas `ui_emblems_01`)

### A4. Usługi NPC na mapie — ZROBIONE 2026-12-12 (atlas `ui_map_01`)

### A5. Kosmetyki — ZROBIONE 2026-12-12 (zarost, ozdoby, malunki, skóra, rząd gladiatora; atlasy `ui_shop_04/05`)

### A6. Emotki — NOWE symboliczne ikony (29), w trakcie: robi je Claude (wątek emotek), nie Ty

Stare ikony (cała postać w pozie) są nieczytelne z daleka. Nowe: **jeden duży symbol**, gruby ciemny kontur, płaskie
kolory, prawie zero detali, czytelne w 48 px. Każda emotka ma własny kolor, żeby różniły się już samą barwą.

- Jedna rozmowa w Gemini na całą sekcję: najpierw wklej **Start**, potem po jednym prompcie na wiadomość.
- Zapisz pod nazwą z promptu w `D:\Dev\Graphics\tylko_2d\kosmetyki\` (nadpisz stare pliki; ich kopie są w plikach
  projektu `grafika/a3/`). Jeśli Gemini zapisze JPG, wystarczy zmienić nazwę, ja to przekonwertuję.
- Gdy skończysz, napisz „grafiki gotowe”, złożę atlas (`import_ui.py --only kosmetyki`) i dam plik do wgrania.

**Start:**
```
We are making emote icons for a fantasy MMO on Roblox. Every icon follows the SAME style:
- ONE big bold symbol in the centre, filling about 70% of the square. No characters, no people, no faces unless the prompt says so, no scenery.
- Flat vector game-icon style with simple cel shading (one shadow tone, one highlight), thick dark brown-black outline around the symbol (about 4% of the width), clean shapes, minimal detail. It must stay readable at 48x48 pixels and from far away.
- The symbol uses the main colour given in the prompt, bright and saturated, with a soft glow of the same colour behind it.
- Background: plain solid very dark navy blue (#141C26), with a faint radial lighter area behind the symbol. Full square, no frame, no border, no circle badge.
- Square image, 1024x1024. No text, no letters, no numbers (except "Zzz" if asked). No watermark.
- Never blood, wounds, gore, or red splashes that could read as blood.
I will send one icon per message. Answer each with exactly one image.
```

| plik | emotka | symbol | kolor |
|---|---|---|---|
| emote_wave | Pozdrowienie | otwarta dłoń z łukami ruchu | jasne złoto |
| emote_point | Wskazanie | palec + strzałka w prawo | kość słoniowa |
| emote_nod | Tak | zielony ptaszek | zieleń |
| emote_headshake | Nie | gruby krzyżyk X | pomarańcz |
| emote_laugh | Śmiech | śmiejąca się buźka z łzami | złoto |
| emote_clap | Brawo | dwie klaszczące dłonie | ciepłe złoto |
| emote_shrug | Nie wiem | dwie dłonie w górę + „?” | piasek |
| emote_bow | Ukłon | piktogram w ukłonie | stare złoto |
| emote_salute | Salut | miecz pionowo przed twarzą | stal |
| emote_kneel | Przyklęknięcie | piktogram na jednym kolanie | błękit |
| emote_cheer | Wiwat | uniesiona pięść z promieniami | złoto |
| emote_ponder | Zaduma | dymek myśli z kropkami | lawenda |
| emote_sit | Odpoczynek | małe ognisko | ciepły brąz/pomarańcz |
| emote_beckon | Chodź tu | zgięty palec + strzałka do siebie | miedź |
| emote_facepalm | Załamka | dłoń zakrywająca buźkę | fiolet |
| emote_stretch | Przeciąganie | piktogram w literę Y | jasny błękit |
| emote_lookout | Wypatrywanie | luneta | mosiądz |
| emote_flex | Siła | napięty biceps | pomarańcz |
| emote_sad | Smutek | smutna buźka z łzą | niebieski |
| emote_heart | Serce | serce | róż |
| emote_joy | Radość | wybuch konfetti / gwiazda | cytrynowe złoto |
| emote_nap | Drzemka | księżyc + Zzz | szaroniebieski |
| emote_meditate | Medytacja | świecący lotos | lodowy błękit |
| emote_jig | Hopsa | podskakujący but + nuta | złoto |
| emote_dance | Taniec | wirujący piktogram tancerki | róż |
| emote_dance2 | Taniec II | dwie nuty z falami | błękit |
| emote_dance3 | Taniec III | tamburyn ze wstążkami | jasna zieleń |
| emote_s1_breath | Chuchanie w dłonie | obłoczek oddechu ze śnieżynką | lodowy |
| emote_s1_brushfrost | Strzepnięcie szronu | śnieżynka rozpryskująca się po zamachu | srebrny błękit |

- **Pozdrowienie**
```
Icon emote_wave.png: one open hand raised palm forward, fingers spread, with three curved motion arcs beside it showing a friendly wave. Main colour: light warm gold (#F2D98A). Same style as the Start message. No blood, no gore.
```
- **Wskazanie**
```
Icon emote_point.png: one hand seen from the side with the index finger pointing to the right, and a bold chevron arrow in front of the fingertip pointing the same way. Main colour: ivory cream (#EDE3C8) with a gold arrow. Same style as the Start message. No blood, no gore.
```
- **Tak**
```
Icon emote_nod.png: one big bold check mark (tick), thick and slightly rounded. Main colour: bright emerald green (#4FD16A). Same style as the Start message. No blood, no gore.
```
- **Nie**
```
Icon emote_headshake.png: one big bold X cross made of two thick rounded bars. Main colour: vivid orange (#FF8A2A), not red. Same style as the Start message. No blood, no gore.
```
- **Śmiech**
```
Icon emote_laugh.png: one round smiley face laughing hard: eyes squeezed shut as two arcs, big open grin, two light blue tears of joy flying off the sides. Main colour: golden yellow (#FFC93C). Same style as the Start message. No blood, no gore.
```
- **Brawo**
```
Icon emote_clap.png: two open hands clapping together, palms meeting, with short burst lines around the point where they touch. Main colour: warm gold (#E8C25A). Same style as the Start message. No blood, no gore.
```
- **Nie wiem**
```
Icon emote_shrug.png: two open hands side by side with palms turned up, and one bold question mark floating above between them. Main colour: sand beige (#D8C8A0), question mark white. Same style as the Start message. No blood, no gore.
```
- **Ukłon**
```
Icon emote_bow.png: a simple solid pictogram figure (like a road-sign person, round head, no face) bowing deeply at the waist with one arm across the chest. Main colour: old gold (#C9A45C). Same style as the Start message. No blood, no gore.
```
- **Salut**
```
Icon emote_salute.png: one straight longsword held vertically, point up, with a bright glint on the blade and a gold crossguard, like a knight's salute. Main colour: bright steel silver (#C8D0DA) with gold hilt. Same style as the Start message. No blood, no gore.
```
- **Przyklęknięcie**
```
Icon emote_kneel.png: a simple solid pictogram figure (round head, no face) kneeling on one knee, head slightly lowered, one hand resting on the raised knee. Main colour: soft sky blue (#9FC3E8). Same style as the Start message. No blood, no gore.
```
- **Wiwat**
```
Icon emote_cheer.png: one raised clenched fist pointing up, with bright radiating rays and a few small stars around it. Main colour: bright gold (#FFD24A). Same style as the Start message. No blood, no gore.
```
- **Zaduma**
```
Icon emote_ponder.png: one big rounded thought bubble (cloud shape with two small circles trailing down-left) with three dots inside. Main colour: soft lavender (#B8A8E8), dots white. Same style as the Start message. No blood, no gore.
```
- **Odpoczynek**
```
Icon emote_sit.png: one small cosy campfire: three crossed logs with a friendly orange flame on top. Main colour: warm orange flame (#FF9F3A) over brown logs (#8A5A3A). Same style as the Start message. No blood, no gore.
```
- **Chodź tu**
```
Icon emote_beckon.png: one hand with the palm up and the index finger curled in a "come here" gesture, with a curved arrow sweeping from the right back toward the hand. Main colour: copper (#D9894A). Same style as the Start message. No blood, no gore.
```
- **Załamka**
```
Icon emote_facepalm.png: one simple round face (just a circle with closed eyes) with a big open hand pressed flat over its forehead and eyes. Main colour: violet (#A88AD8) face, hand in pale skin tone. Same style as the Start message. No blood, no gore.
```
- **Przeciąganie**
```
Icon emote_stretch.png: a simple solid pictogram figure (round head, no face) stretching with both arms straight up in a Y shape, with small curved stretch lines next to the arms. Main colour: light ice blue (#8FD3FF). Same style as the Start message. No blood, no gore.
```
- **Wypatrywanie**
```
Icon emote_lookout.png: one extended brass spyglass (telescope) lying diagonally from lower left to upper right, with a bright lens glint at the wide end. Main colour: polished brass (#D9B060). Same style as the Start message. No blood, no gore.
```
- **Siła**
```
Icon emote_flex.png: one flexed arm showing a big round biceps, fist clenched, with a few short power lines around the muscle. Main colour: strong orange (#F29A4A). Same style as the Start message. No blood, no gore.
```
- **Smutek**
```
Icon emote_sad.png: one round face with sad downturned mouth, raised worried eyebrows and one big blue tear under one eye. Main colour: cool blue (#6FB4F0) face, tear lighter blue. Same style as the Start message. No blood, no gore.
```
- **Serce**
```
Icon emote_heart.png: one big plump glossy heart with a white shine spot, and two tiny sparkles next to it. Main colour: bright pink (#FF6FA0), clearly pink, not blood red. Same style as the Start message. No blood, no gore.
```
- **Radość**
```
Icon emote_joy.png: one bright eight-pointed starburst exploding in the middle with colourful confetti pieces and streamers flying out around it. Main colour: lemon gold (#FFE38A) with confetti in mixed bright colours. Same style as the Start message. No blood, no gore.
```
- **Drzemka**
```
Icon emote_nap.png: one crescent moon with a small sleeping-cap tip, and three letters "Zzz" rising diagonally from it, getting bigger. Main colour: soft grey-blue (#9FB8D8), letters white. Same style as the Start message. No blood, no gore.
```
- **Medytacja**
```
Icon emote_meditate.png: one glowing lotus flower seen from the front, symmetrical petals open, a soft light rising from its centre. Main colour: pale ice blue (#B8E0FF) with white highlights. Same style as the Start message. No blood, no gore.
```
- **Hopsa**
```
Icon emote_jig.png: one leather boot in mid-hop, tilted, with bounce arcs under it and one small music note above. Main colour: gold (#E8C25A) note, warm brown boot (#9A6A40). Same style as the Start message. No blood, no gore.
```
- **Taniec**
```
Icon emote_dance.png: a simple solid pictogram figure (round head, no face) twirling on one foot with arms out and a flared skirt, a swirl trail spiralling around it. Main colour: hot pink (#FF8AC8). Same style as the Start message. No blood, no gore.
```
- **Taniec II**
```
Icon emote_dance2.png: two beamed music notes (a pair of eighth notes joined by a bar), tilted as if bouncing, with small wavy rhythm lines beside them. Main colour: bright sky blue (#5CC0FF). Same style as the Start message. No blood, no gore.
```
- **Taniec III**
```
Icon emote_dance3.png: one round tambourine with small metal jingles around the rim and two ribbons fluttering from it in a gentle wave. Main colour: fresh light green (#9BE86A) ribbons and rim, gold jingles. Same style as the Start message. No blood, no gore.
```
- **Chuchanie w dłonie**
```
Icon emote_s1_breath.png: one puffy round cloud of frosty breath with a single crisp snowflake glowing in its centre, a few tiny ice sparkles around. Main colour: pale frost white-blue (#CFE3F2). Same style as the Start message. No blood, no gore.
```
- **Strzepnięcie szronu**
```
Icon emote_s1_brushfrost.png: one big snowflake bursting into small flakes that fly off to the right, with a curved swipe arc across it like a quick brush stroke. Main colour: silver blue (#A9C8E8). Same style as the Start message. No blood, no gore.
```

### A7. Przedmioty — ZROBIONE 2026-12-12 (atlas `items_19`)

---

## B. Modele Tripo — 11 broni unikatowych

Dziś te unikaty w ręce wyglądają jak zwykła broń swojego typu. Każdy dostanie własny model (`WeaponLooks.assets`).

Jak robić (jak broń z Łąk, `docs/GRAFIKA.md` 3):
- Tripo → **Image to 3D** → wgraj **ikonę** przedmiotu (Azgor, Morvane, Vaelgrath: ikony już masz w
  `Graphics\tylko_2d\unikaty\`; Hrimvald: ikony już są).
- **Smart Low Poly**, ok. **3000 trójkątów** (max 5000), tekstura 1024, **bez rigu, bez animacji**, eksport **GLB**.
- Plik: `D:\Dev\Graphics\modele_3d\bronie\<id>\<id>.glb` (jak `unique_grimrok_cleaver`).
- Dopisek do każdego promptu (jeśli Tripo pyta o tekst): `stylized hand-painted fantasy weapon, single object, no blood, no gore`.
- Ja obracam je w osie dłoni (`tools/weapons/prepare_glb.py`) i kładę gotowe do Import 3D w
  `D:\Users\vdapi\Downloads\do_wgrania\bronie\`.

| id | Nazwa | Typ | Opis do Tripo (EN) |
|---|---|---|---|
| `unique_hrimvald_axe` | Topór Praojca | topór 2h | huge two-handed axe, crescent blade of clear blue ice, fur-wrapped haft with silver bands |
| `unique_hrimvald_bow` | Łuk Zamieci | długi łuk | tall longbow of pale frosted wood, ice crystals along the limbs |
| `unique_hrimvald_crozier` | Pastorał Pierwszego Śniegu | kostur święty | priest crozier, curled silver head holding a snowflake crystal, pale wooden shaft |
| `unique_hrimvald_staff` | Kostur Wiecznej Zimy | kostur | staff of black ice topped with a pale blue crystal shard |
| `unique_hrimvald_shield` | Tarcza z Kurhanu | tarcza | rectangular rune-carved stone slab shield, frosted iron rim |
| `unique_azgor_staff` | Kostur Pożogi | kostur | obsidian staff with a molten lava crystal and a crown of flame at the top |
| `unique_morvane_bow` | Łuk Zawodzących Cieni | łuk | dark violet bow of thorned black wood, ghostly pale string |
| `unique_morvane_scepter` | Berło Krypt | berło | black iron thorn-crown sceptre with a pale violet gem |
| `unique_vaelgrath_fang` | Kieł Vaelgratha | miecz 2h | greatsword shaped like a huge pale dragon fang, ice-blue edge, wrapped grip |
| `unique_vaelgrath_eye` | Oko Zimy | kula | glowing ice-blue dragon eye orb set in silver dragon claws |
| `unique_vaelgrath_scale` | Łuska Smoka Mrozu | tarcza | shield made of one huge pale blue dragon scale with a silver rim |

Dla Azgora, Morvane i Vaelgratha opis bierz z ikony (Image to 3D); kolumna wyżej to tylko podpowiedź do tekstu.

Opcjonalnie (dziś to przebarwione modele, działają): własny `snowLeopard` (rig Quadruped, prompt w
`/mnt/project-files/wyglad/TRIPO-POTWORY-GOTOWE.md`) i `iceWolf`.

---

## C. W trakcie — nic

Zrobione 2026-12-12: 56 ikon strojów (16 klas, 40 z arkusza; render modeli gry w Blenderze) i nowa ikona Shadow
w atlasie `ui_shop_04`, 23 starsze ikony strojów bez ciemnego tła w `ui_shop_02`; wyglądy broni z areny
(`weapon_gladiator`, `weapon_arenastar`) w `ui_shop_03`. Oba arkusze strojów wgrane 12.12 15:27, id w `Data/UiArtSheets`.

## D. Blender i Studio

Nic do generowania po Twojej stronie: modele w Blenderze robię ja przez Blender MCP (stroje, pety, rekwizyty map).
Rekwizyty map i pety w miejscu sprawdza w grze komenda `/artcoverage` (Studio).

Opcjonalnie, duży temat: broń progów 25–100 ma ikony, ale w ręce pokazuje model progu 20. Jeśli chcesz, przygotuję
listę z jednym modelem na region (Bór, Pustkowia, Szczyty), ok. 75 modeli Tripo.

## Jak sprawdzić listę jeszcze raz

`lune run tools/icons/braki.luau` (Lune 0.10.5) wypisuje wszystkie brakujące klucze obrazków, przedmioty bez ikony PNG
i bronie unikatowe bez modelu.
