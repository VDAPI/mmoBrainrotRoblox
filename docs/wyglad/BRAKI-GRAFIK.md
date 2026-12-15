<<<<<<< HEAD
# Brakujące grafiki (jedna lista, stan 2026-12-14)

Jedyna aktualna lista. Starsze (BRAKI-GRAFIK-3, -4, -5) są w `docs/archiwum/`.

Sprawdzone w kodzie na `main` (039b6713, 2026-12-14: 0 brakujących obrazków, 0 przedmiotów bez ikony) skryptem w Lune: każdy obrazek, o który gra może poprosić
=======
# Brakujące grafiki (jedna lista, stan 2026-12-12)

Jedyna aktualna lista. Starsze (BRAKI-GRAFIK-3, -4, -5) są w `docs/archiwum/`.

Sprawdzone w kodzie na `main` (4881bd4b) skryptem w Lune: każdy obrazek, o który gra może poprosić
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
(`Logic/UiArtKeys` → `UiArt.cell`/`UiArt.single`), każdy przedmiot (`ItemIcons.candidates` → `ItemIconAtlas.PNG`),
modele broni unikatowych (`WeaponLooks.assets`) i potworów (`Data/MonsterAssets`, wszystkie 50 mają model).
Reszta już jest: mapy, bossowie, portrety, lochy, HUD, niebo, efekty, dźwięki, aury, smugi, ramki.

<<<<<<< HEAD
**Dla Ciebie: 11 modeli Tripo (sekcja B) + wgrać 4 atlasy z nowymi ikonami emotek** (`ui_shop_01/02/04/05`, 14.12).
**W trakcie: nic** (sekcja C). Id `ui_status_01` (wgrany 14.12) wpisuje wątek testów w Studio. `ui_shop_01/02/04/05` zmienione 14.12 (nowe ikony
emotek): wcześniej wgrane wersje są nieaktualne, potrzebne nowe id.
=======
**Dla Ciebie: 1 obrazek AI (efekt Krwawienie, A2) + 11 modeli Tripo.** Reszta ikon zrobiona 12.12.
**W trakcie: nic** (sekcja C: ikony strojów zrobione i wgrane 12.12).
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)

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

<<<<<<< HEAD
## A. Ikony AI — wszystkie zrobione
### A1. Umiejętności — ZROBIONE 2026-12-12 (atlas `ui_skills_03`, wgrany)

### A2. Efekt Krwawienie — ZROBIONE 2026-12-12 (atlas `ui_status_01`)
=======
## A. Ikony AI (ChatGPT) — 1 do zrobienia
### A1. Umiejętności — ZROBIONE 2026-12-12 (atlas `ui_skills_03`, wgrany)

### A2. Efekt (1)

Folder `tylko_2d/efekty/`. Wklej najpierw Start, potem prompt. Efekt „Krwawienie” narysuj **bez krwi**: jako rozdarcie i pazury.

**Start:**
```
We are painting status effect icons for a fantasy MMO on Roblox. Style: hand-painted, rich colours, World of Warcraft-like icon. Full square tile 1024x1024, dark background, one clear central symbol readable at 48 px, strong rim light. No text, no frame, no border. Never blood, wounds, gore, severed parts, raw meat or red splashes that could read as blood. Answer with one image.
```

- **Krwawienie (efekt)**
```
Icon `tylko_2d/efekty/effect_bleed.png`: "Bleeding" status effect, shown without any liquid: three deep glowing orange-white claw slashes torn across a dark leather patch, frayed cloth edges, small sparks. Dominant colour: dark leather and hot orange. Full square painted tile, dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)

### A3. Tytuły znawcy regionu — ZROBIONE 2026-12-12 (atlas `ui_emblems_01`)

### A4. Usługi NPC na mapie — ZROBIONE 2026-12-12 (atlas `ui_map_01`)

### A5. Kosmetyki — ZROBIONE 2026-12-12 (zarost, ozdoby, malunki, skóra, rząd gladiatora; atlasy `ui_shop_04/05`)

<<<<<<< HEAD
### A6. Emotki — ZROBIONE 2026-12-14 (symboliczne, narysowane przez Claude)

29 ikon narysowanych w kodzie (`tools/icons/emote_icons.py`: SVG → PNG, jeden symbol, gruby kontur, własny kolor
każdej emotki), bez Gemini. Komórki zostały na swoich miejscach w atlasach `ui_shop_01/02/04/05`.
Poprawka jednej ikony: zmień jej funkcję w skrypcie, `python tools/icons/emote_icons.py <folder> --only emote_x`,
plik do `Graphics\tylko_2d\kosmetyki\`, potem `import_ui.py --only kosmetyki`.
=======
### A6. Emotki — ZROBIONE 2026-12-12 (atlasy `ui_shop_04/05`)
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)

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
