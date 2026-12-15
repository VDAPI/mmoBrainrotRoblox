# Brakujące grafiki (jedna lista, stan 2026-12-15)

Jedyna aktualna lista. Starsze (BRAKI-GRAFIK-3, -4, -5) są w `docs/archiwum/`.

Sprawdzone w kodzie 2026-12-15 skryptem `lune run tools/icons/braki.luau`: każdy obrazek, o który gra może poprosić
(`Logic/UiArtKeys` → `UiArt.cell`/`UiArt.single`), każdy przedmiot (`ItemIcons.ownPicture`: **ikona zastępcza nie liczy
się jako „jest”**, czyli niższy próg, zwykła broń zamiast unikatu albo ikona innego materiału), malowane waluty
(`ui/gold`, `ui/exp`, `ui/dragon`), modele broni unikatowych (`WeaponLooks.assets`) i potworów (`Data/MonsterAssets`,
wszystkie 50 mają model). Reszta już jest: mapy, bossowie, portrety, lochy, HUD, niebo, efekty, dźwięki, aury, smugi.

**Dla Ciebie: 2 ikony Wojownika (A8), 11 modeli Tripo (sekcja B) + wgrać 4 atlasy z nowymi ikonami emotek** (`ui_shop_01/02/04/05`, 14.12).
**W trakcie: nic** (sekcja C). Id `ui_status_01` (wgrany 14.12) wpisuje wątek testów w Studio. `ui_shop_01/02/04/05` zmienione 14.12 (nowe ikony
emotek): wcześniej wgrane wersje są nieaktualne, potrzebne nowe id.
**Dla Ciebie:**
1. **24 ikony przedmiotów w jednej rozmowie** (sekcja A8, prompty w
   `/mnt/project-files/przedmioty-2026-12-15/PROMPTY-IKONY.md`): 8 unikatów Hrimvalda, 13 części legendarnych, 3 waluty.
2. **Wgrać 16 podbitych atlasów ikon** (`items_4` … `items_19`, kadr długich broni, jasny obrys, +15% jasności):
   `/mnt/project-files/przedmioty-2026-12-15/do_wgrania/` + `INSTRUKCJA.txt`, id do `Data/ItemIconSheets.luau`.
3. 11 modeli Tripo (sekcja B) i 4 atlasy z ikonami emotek (`ui_shop_01/02/04/05`, 14.12; wcześniej wgrane wersje są
   nieaktualne, potrzebne nowe id).
4. 3 symbole usług NPC na mapie bez obrazka: `mapa/service_armorer`, `mapa/service_jeweler`, `mapa/service_weaponsmith`
   (nowe usługi; do dopisania do najbliższej sesji ikon UI).

**W trakcie: nic** (sekcja C).

Poprawka 2026-12-15: lista z 14.12 podawała „0 przedmiotów bez ikony” i 8 unikatów Hrimvalda jako zrobione. To był błąd
skryptu: liczył ikonę zastępczą (zwykły Topór progu 100 zamiast Topora Praojca) jako własną. Teraz liczy tylko własne.

Co się zmieniło od części 5 (2026-12-09):
- Zrobione i usunięte z listy: fryzury `look_hair_mane` i `look_hair_warrior`.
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

## A. Ikony AI — do zrobienia tylko A8
### A1. Umiejętności — ZROBIONE 2026-12-12 (atlas `ui_skills_03`, wgrany)

### A2. Efekt Krwawienie — ZROBIONE 2026-12-12 (atlas `ui_status_01`)

### A3. Tytuły znawcy regionu — ZROBIONE 2026-12-12 (atlas `ui_emblems_01`)

### A4. Usługi NPC na mapie — ZROBIONE 2026-12-12 (atlas `ui_map_01`)

### A5. Kosmetyki — ZROBIONE 2026-12-12 (zarost, ozdoby, malunki, skóra, rząd gladiatora; atlasy `ui_shop_04/05`)

### A6. Emotki — ZROBIONE 2026-12-14 (symboliczne, narysowane przez Claude)

29 ikon narysowanych w kodzie (`tools/icons/emote_icons.py`: SVG → PNG, jeden symbol, gruby kontur, własny kolor
każdej emotki), bez Gemini. Komórki zostały na swoich miejscach w atlasach `ui_shop_01/02/04/05`.
Poprawka jednej ikony: zmień jej funkcję w skrypcie, `python tools/icons/emote_icons.py <folder> --only emote_x`,
plik do `Graphics\tylko_2d\kosmetyki\`, potem `import_ui.py --only kosmetyki`.

### A7. Przedmioty — ZROBIONE 2026-12-12 (atlas `items_19`)

### A8. Wojownik, drzewko A — 2 ikony (nowe, 2026-12-15)

Nowa umiejętność Czempiona „Pojedynek” (`duel`) i efekt „Wyzwany” (`challenged`). Do czasu ikon gra pokazuje znak ⚔.
Ta sama rozmowa i **Start** co umiejętności (A1 w `docs/archiwum/BRAKI-GRAFIK-5.md`).

- **Wojownik: Pojedynek**
```
Icon `tylko_2d/umiejetnosci/warrior/skill_duel.png`: "Duel" (the warrior challenges one enemy to single combat) - a longsword held out level, its point aimed at the viewer, a thin ring of red-orange ember light drawn on the ground around it, sparks along the edge. Dominant colour: steel and ember orange. Full square painted tile, dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Efekt: Wyzwany**
```
Icon `tylko_2d/efekty/effect_challenged.png`: "Challenged" (status: this enemy was challenged to a duel) - two steel swords crossed, a small ring of red-orange ember light around the crossing. Dominant colour: steel and ember orange. Full square painted tile, dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
### A8. Przedmioty: 24 brakujące ikony — DO ZROBIENIA (jedna rozmowa)

Prompty, nazwy plików i Start: `/mnt/project-files/przedmioty-2026-12-15/PROMPTY-IKONY.md`. Po zapisaniu plików w
`Graphics\tylko_2d\` ja robię `import_graphics.py` + `import_png.py`; po wgraniu nowego atlasu gra sama bierze nowe
ikony zamiast zastępczych (klucze już są w kodzie).

| Grupa | Ile | Klucz w grze ← co gra pokazuje dziś | Plik |
|---|---|---|---|
| Unikaty Hrimvalda | 8 | `uniq/unique_hrimvald_<axe,bow,crozier,staff,shield,helm,mantle,robe>` ← zwykły przedmiot progu 100 | `tylko_2d/unikaty/unique_hrimvald_*.png` |
| Części legendarne | 13 | `mat/<id>` ← ikona podobnego materiału: `bear_claw`, `basilisk_fang` ← Pazur Wilkołaka; `troll_tusk`, `imp_horn` ← Kieł Dzika; `rime_crystal`, `giant_rune` ← Mroźna Łuska; `ent_bark` ← Gruba Skóra; `shaman_totem` ← Przeklęta Kość; `grave_dust` ← Pył Esencji; `witch_charm` ← Ektoplazma; `wyvern_hide` ← Łuska Salamandry; `golem_core` ← Odłamek Magmy; `mammoth_hide` ← Futro Yeti | `tylko_2d/materialy/<id>.png` |
| Waluty | 3 | `ui/gold`, `ui/exp`, `ui/dragon` ← płaska ikona rysowana kodem | `tylko_2d/waluty/<gold,exp,dragon>.png` (nowy folder) |

---

## B. Modele Tripo — 11 broni unikatowych

Dziś te unikaty w ręce wyglądają jak zwykła broń swojego typu. Każdy dostanie własny model (`WeaponLooks.assets`).

Jak robić (jak broń z Łąk, `docs/GRAFIKA.md` 3):
- Tripo → **Image to 3D** → wgraj **ikonę** przedmiotu (Azgor, Morvane, Vaelgrath: ikony już masz w
  `Graphics\tylko_2d\unikaty\`; Hrimvald: najpierw ikony z A8).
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

Łowienie (2026-12-15): 4 nowe wędki mają model Prostej Wędki z innym kolorem szczytówki, a 6 znalezisk (korzeń
trzciny, perła, czarna perła, atrament, odłamek żaru, odłamek mrozu) ikony zastępcze (`ItemIcons.MATERIAL_ALIASES`).
Do zrobienia razem z rundą wyglądu portu.

Zrobione 2026-12-12: 56 ikon strojów (16 klas, 40 z arkusza; render modeli gry w Blenderze) i nowa ikona Shadow
w atlasie `ui_shop_04`, 23 starsze ikony strojów bez ciemnego tła w `ui_shop_02`; wyglądy broni z areny
(`weapon_gladiator`, `weapon_arenastar`) w `ui_shop_03`. Oba arkusze strojów wgrane 12.12 15:27, id w `Data/UiArtSheets`.

## D. Blender i Studio

Nic do generowania po Twojej stronie: modele w Blenderze robię ja przez Blender MCP (stroje, pety, rekwizyty map).
Rekwizyty map i pety w miejscu sprawdza w grze komenda `/artcoverage` (Studio).

Opcjonalnie, duży temat: broń progów 25–100 ma ikony, ale w ręce pokazuje model progu 20. Jeśli chcesz, przygotuję
listę z jednym modelem na region (Bór, Pustkowia, Szczyty), ok. 75 modeli Tripo.

## Jak sprawdzić listę jeszcze raz

`lune run tools/icons/braki.luau` (Lune 0.10.5) wypisuje wszystkie brakujące klucze obrazków, przedmioty bez własnej
ikony PNG (z kluczem, który dostaną, i ikoną zastępczą, którą pokazują dziś), malowane waluty i bronie unikatowe bez
modelu.
