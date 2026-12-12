# Brakujące grafiki (jedna lista, stan 2026-12-12)

Jedyna aktualna lista. Starsze (BRAKI-GRAFIK-3, -4, -5) są w `docs/archiwum/`.

Sprawdzone w kodzie na `main` (4881bd4b) skryptem w Lune: każdy obrazek, o który gra może poprosić
(`Logic/UiArtKeys` → `UiArt.cell`/`UiArt.single`), każdy przedmiot (`ItemIcons.candidates` → `ItemIconAtlas.PNG`),
modele broni unikatowych (`WeaponLooks.assets`) i potworów (`Data/MonsterAssets`, wszystkie 50 mają model).
Reszta już jest: mapy, bossowie, portrety, lochy, HUD, niebo, efekty, dźwięki, aury, smugi, ramki.

**Dla Ciebie: 74 obrazki AI (ChatGPT) + 11 modeli Tripo.**
**W trakcie (robię ja w innych wątkach, nic nie rób): 58 ikon** (sekcja C).

Co się zmieniło od części 5 (2026-12-09):
- Zrobione i usunięte z listy: 8 ikon unikatów Hrimvalda, fryzury `look_hair_mane` i `look_hair_warrior`.
- Nowe: 19 ikon emotek (nowe emotki z 12.12), symbol mapy „Zamrożenie EXP”, 6 ikon nowych materiałów kowala
  (5 rzadkich + Pióro Harpii).
- Przeniesione do „w trakcie”: 16 starych strojów klas + 40 nowych strojów z arkusza (renderuję w Blenderze)
  i 2 wyglądy broni z areny (przerabiam ikony efektów broni).

Zasady:
- Żadnej krwi, ran, odciętych części, surowego mięsa ani czerwonych plam (moderacja Roblox,
  `tools/icons/content_block.json`). Każdy prompt to powtarza. Czerwień tylko jako ogień, żar, metal albo tkanina.
- Zapisuj dokładnie pod ścieżką z promptu, w folderze `D:\Users\vdapi\Downloads\Graphics\` (np.
  `Graphics\tylko_2d\umiejetnosci\warrior\skill_spoilsOfWar.png`). PNG 1024×1024.
- Osobna rozmowa w ChatGPT na każdą sekcję A1–A7; pierwsza wiadomość to jej **Start**, potem po jednym prompcie.
- Gdy skończysz, napisz „grafiki gotowe”. Ja składam atlasy (`tools/icons/import_ui.py`, `import_graphics.py`) i kładę
  gotowe pliki do wgrania w `D:\Users\vdapi\Downloads\do_wgrania\`, Ty wgrywasz wszystko naraz.

---

## A. Ikony AI (ChatGPT) — 74
### A1. Umiejętności (16 pasywek z C5–C8)

Folder `tylko_2d/umiejetnosci/<klasa>/`. Kolory klas: Wojownik stal i żar, Mag fiolet arkanów, Kapłan święte złoto,
Łowca leśna zieleń.

**Start (wklej raz):**
```
We are painting skill icons for a fantasy MMO on Roblox. Style: hand-painted, rich colours, World of Warcraft-like skill icon. Full square tile 1024x1024, dark background, one clear central symbol readable at 48 px, strong rim light. No text, no frame, no border. Never blood, wounds, gore, severed parts, raw meat or red splashes that could read as blood; red only as fire, embers, crimson metal or cloth. I will send one icon per message; answer each with one image.
```

- **Wojownik: Łupy Wojenne**
```
Icon `tylko_2d/umiejetnosci/warrior/skill_spoilsOfWar.png`: "Spoils of War" (passive, more gold from monsters) - a battered round shield lying face up, heaped with gold coins and a small jewelled goblet, a sword stuck upright behind it. Dominant colour: steel and warm gold. Full square painted tile, dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Wojownik: Kondycja**
```
Icon `tylko_2d/umiejetnosci/warrior/skill_warriorStamina.png`: "Stamina" (passive, more energy) - a clenched armoured gauntlet wrapped in a bright orange glowing aura, a strong steady heartbeat line of light around the wrist. Dominant colour: steel and ember orange. Full square painted tile, dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Wojownik: Zahartowanie**
```
Icon `tylko_2d/umiejetnosci/warrior/skill_battleHardened.png`: "Battle-Hardened" (passive, faster recovery out of combat) - a dented steel helmet resting on a log by a small campfire, soft green-gold motes of healing rising from the embers. Dominant colour: steel and ember orange. Full square painted tile, dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Wojownik: Mistrz Oręża**
```
Icon `tylko_2d/umiejetnosci/warrior/skill_weaponMastery.png`: "Weapon Mastery" (passive, physical attack) - a sword, an axe and a mace crossed in a fan behind a small steel buckler, their edges gleaming with a white-hot glint. Dominant colour: steel and ember orange. Full square painted tile, dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Mag: Mistrzostwo Arkanów**
```
Icon `tylko_2d/umiejetnosci/mage/skill_arcaneMastery.png`: "Arcane Mastery" (passive, magic attack) - an open floating spellbook with three violet runes spiralling up out of its pages into a bright arcane star. Dominant colour: arcane violet. Full square painted tile, dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Mag: Głęboka Studnia**
```
Icon `tylko_2d/umiejetnosci/mage/skill_deepWell.png`: "Deep Well" (passive, more mana) - a round stone well seen from above, its water glowing deep blue-violet, sparkling mana motes rising out of it. Dominant colour: deep blue and arcane violet. Full square painted tile, dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Mag: Spokój Umysłu**
```
Icon `tylko_2d/umiejetnosci/mage/skill_calmMind.png`: "Calm Mind" (passive, faster recovery out of combat) - a meditating robed silhouette seen from the front, eyes closed, a slow ring of soft violet light and floating pebbles around it. Dominant colour: arcane violet and soft teal. Full square painted tile, dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Mag: Wiedza o Miksturach**
```
Icon `tylko_2d/umiejetnosci/mage/skill_potionLore.png`: "Potion Lore" (passive, cheaper potions) - three round glass potion flasks (blue, violet, green) on an open recipe book, a small silver coin beside them. Dominant colour: arcane violet. Full square painted tile, dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Kapłan: Błogosławione Dłonie**
```
Icon `tylko_2d/umiejetnosci/cleric/skill_blessedHands.png`: "Blessed Hands" (passive, stronger healing) - two open hands raised palms up, each palm glowing with a soft golden-green light, a thin halo between them. Dominant colour: holy gold. Full square painted tile, dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Kapłan: Wewnętrzne Światło**
```
Icon `tylko_2d/umiejetnosci/cleric/skill_innerLight.png`: "Inner Light" (passive, more mana) - a robed silhouette with a bright golden star shining from the centre of the chest, rays spreading through the robe. Dominant colour: holy gold and white. Full square painted tile, dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Kapłan: Dar Pielgrzyma**
```
Icon `tylko_2d/umiejetnosci/cleric/skill_pilgrimsGift.png`: "Pilgrim's Gift" (passive, cheaper potions) - a pilgrim's walking staff with a small cloth bundle tied to it, two glowing golden potion vials hanging from the cord. Dominant colour: holy gold and warm brown. Full square painted tile, dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Kapłan: Pogoda Ducha**
```
Icon `tylko_2d/umiejetnosci/cleric/skill_serenity.png`: "Serenity" (passive, faster recovery out of combat) - a white dove with spread wings over a calm lake at dawn, golden light reflected on still water. Dominant colour: holy gold and pale blue. Full square painted tile, dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Łowca: Zabójczy Cel**
```
Icon `tylko_2d/umiejetnosci/hunter/skill_deadlyAim.png`: "Deadly Aim" (passive, critical damage) - an arrow flying straight into the exact centre of a target painted on a wooden shield, a bright white star flash at the point of impact. Dominant colour: forest green and bright gold. Full square painted tile, dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Łowca: Opatrunek Polowy**
```
Icon `tylko_2d/umiejetnosci/hunter/skill_fieldDressing.png`: "Field Dressing" (passive, faster recovery out of combat) - a rolled clean white linen bandage tied with twine on a bed of green healing leaves, a small herb pouch beside it. Dominant colour: forest green and white. Full square painted tile, dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Łowca: Skórowanie**
```
Icon `tylko_2d/umiejetnosci/hunter/skill_skinning.png`: "Skinning" (passive, more gold from monsters) - a neatly folded bundle of clean brown furs tied with leather straps, a sheathed hunting knife on top and a few gold coins beside it. Dominant colour: forest green and warm brown. Full square painted tile, dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Łowca: Wytrwałość Tropiciela**
```
Icon `tylko_2d/umiejetnosci/hunter/skill_trackerStamina.png`: "Tracker's Stamina" (passive, more energy) - a leather boot mid-stride on a forest trail, a trail of glowing green-gold footprints stretching behind it into the distance. Dominant colour: forest green. Full square painted tile, dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```

### A2. Efekt (1)

Ta sama rozmowa co A1 (ten sam Start). Efekt „Krwawienie” narysuj **bez krwi**: jako rozdarcie i pazury.

- **Krwawienie (efekt)**
```
Icon `tylko_2d/efekty/effect_bleed.png`: "Bleeding" status effect, shown without any liquid: three deep glowing orange-white claw slashes torn across a dark leather patch, frayed cloth edges, small sparks. Dominant colour: dark leather and hot orange. Full square painted tile, dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```

### A3. Tytuły znawcy regionu (4)

Folder `tylko_2d/tytuly/`. Okrągły medalion na przezroczystym tle.

**Start:**
```
We are painting title emblems for a fantasy MMO on Roblox. Style: hand-painted round heraldic medallion, metal rim, rich colours, readable at 40 px. PNG 1024x1024 with a transparent background around the medallion. No text, no letters. Never blood, wounds, gore or red splashes that could read as blood. I will send one emblem per message; answer each with one image.
```

- **Znawca Łąk**
```
Emblem `tylko_2d/tytuly/title_ach_lore_meadows.png`: round medallion for the title "Znawca Łąk" (bestiary and lore of the region): an open leather-bound book with pressed wildflowers and a wheat ear between its pages, rolling green meadow behind. Colour: meadow green and bronze. Round medallion, transparent background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Znawca Boru**
```
Emblem `tylko_2d/tytuly/title_ach_lore_duskwood.png`: round medallion for the title "Znawca Boru" (bestiary and lore of the region): an open old book with dark pine needles and a crescent moon reflected on its pages, misty dark forest behind. Colour: deep green and silver. Round medallion, transparent background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Znawca Pustkowi**
```
Emblem `tylko_2d/tytuly/title_ach_lore_ashen.png`: round medallion for the title "Znawca Pustkowi" (bestiary and lore of the region): an open scorched book with glowing ember runes on its pages, a cracked desert with a distant volcano behind. Colour: ash grey and ember orange. Round medallion, transparent background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Znawca Szczytów**
```
Emblem `tylko_2d/tytuly/title_ach_lore_frostpeak.png`: round medallion for the title "Znawca Szczytów" (bestiary and lore of the region): an open book with a frosted cover and a six-pointed snowflake glowing above it, snowy mountain peaks behind. Colour: ice blue and silver. Round medallion, transparent background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```

### A4. Usługi NPC na mapie (3)

Folder `tylko_2d/mapa/`. Biała płaska sylwetka na przezroczystym tle (gra sama ją koloruje).

**Start:**
```
We are drawing map symbols for a fantasy MMO on Roblox. Style: a simple flat pure-white silhouette, bold shapes, readable at 20 px, like a game map icon. PNG 1024x1024 with a transparent background. No text, no outline in another colour, no shading. I will send one symbol per message; answer each with one image.
```

- **Cofnij postęp**
```
Icon `tylko_2d/mapa/service_expreset.png`: map symbol for "Reset progress": an hourglass with a circular arrow turning around it anticlockwise. Pure white silhouette, transparent background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Kamienie teleportu**
```
Icon `tylko_2d/mapa/service_portalshop.png`: map symbol for "Teleport stones": a small standing rune stone with a glowing round portal ring above it. Pure white silhouette, transparent background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Zamrożenie EXP (nowe)**
```
Icon `tylko_2d/mapa/service_expfreeze.png`: map symbol for "Freeze experience": an hourglass encased in a block of ice with a small snowflake above it. Pure white silhouette, transparent background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```

### A5. Kosmetyki (23)

Folder `tylko_2d/kosmetyki/`. Kwadratowy malowany kafelek, rzecz w środku, ciemne tło (jak istniejące kosmetyki).
Postać w grze jest **klockowa (Roblox R15)**, więc zarost, ozdoby i malunki pokazujemy na klockowym popiersiu.

**Start:**
```
We are painting cosmetic shop tiles for a fantasy MMO on Roblox. Style: hand-painted, rich colours, the item or look shown clearly in the middle, full square tile 1024x1024, dark background, soft rim light. Hair, beards, face details and face paint are shown on a simple blocky Roblox-style head bust (square head, plain neutral face) seen in three-quarter view. Outfits are shown on a blocky Roblox-style figure standing in three-quarter view, no face details. No text, no frame. Never blood, wounds, gore or red splashes that could read as blood. I will send one tile per message; answer each with one image.
```

**Barwniki z karawany (4)**

- **Barwnik: Caravan Saffron**
```
Icon `tylko_2d/kosmetyki/dye_caravan_saffron.png`: cosmetic tile "Dye: Caravan Saffron": a round corked glass bottle of saffron yellow #D8A43A dye on a folded strip of cloth dyed the same colour, a small merchant caravan tassel tied to the neck. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Barwnik: Caravan Plum**
```
Icon `tylko_2d/kosmetyki/dye_caravan_plum.png`: cosmetic tile "Dye: Caravan Plum": a round corked glass bottle of deep plum #7A3E5A dye on a folded strip of cloth dyed the same colour, a small merchant caravan tassel tied to the neck. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Barwnik: Caravan Teal**
```
Icon `tylko_2d/kosmetyki/dye_caravan_teal.png`: cosmetic tile "Dye: Caravan Teal": a round corked glass bottle of sea teal #2E6B6B dye on a folded strip of cloth dyed the same colour, a small merchant caravan tassel tied to the neck. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Barwnik: Caravan Rust**
```
Icon `tylko_2d/kosmetyki/dye_caravan_rust.png`: cosmetic tile "Dye: Caravan Rust": a round corked glass bottle of rust orange-brown #9A4A2A dye on a folded strip of cloth dyed the same colour, a small merchant caravan tassel tied to the neck. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```

**Zarost, ozdoby, malunki, skóra (18)**

- **Braided beard**
```
Icon `tylko_2d/kosmetyki/look_beard_braided.png`: cosmetic tile "Braided beard": a blocky Roblox-style head bust with a long brown beard braided into one thick plait with a small iron ring. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Forked beard**
```
Icon `tylko_2d/kosmetyki/look_beard_forked.png`: cosmetic tile "Forked beard": a blocky Roblox-style head bust with a long beard split into two pointed forks. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Handlebar moustache**
```
Icon `tylko_2d/kosmetyki/look_beard_handlebar.png`: cosmetic tile "Handlebar moustache": a blocky Roblox-style head bust with a big curled handlebar moustache with waxed tips. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Mutton chops**
```
Icon `tylko_2d/kosmetyki/look_beard_muttonchops.png`: cosmetic tile "Mutton chops": a blocky Roblox-style head bust with thick bushy mutton-chop sideburns, clean chin. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Sage's beard**
```
Icon `tylko_2d/kosmetyki/look_beard_sage.png`: cosmetic tile "Sage's beard": a blocky Roblox-style head bust with a very long flowing grey-white sage beard. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Twin-braided beard**
```
Icon `tylko_2d/kosmetyki/look_beard_twinbraids.png`: cosmetic tile "Twin-braided beard": a blocky Roblox-style head bust with a beard braided into two plaits with bronze beads. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Braid beads**
```
Icon `tylko_2d/kosmetyki/look_detail_beads.png`: cosmetic tile "Braid beads": a blocky Roblox-style head bust with thin hair braids at the temple with colourful wooden beads. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Circlet**
```
Icon `tylko_2d/kosmetyki/look_detail_circlet.png`: cosmetic tile "Circlet": a blocky Roblox-style head bust with a slim silver circlet with a small blue gem on the brow. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Earrings**
```
Icon `tylko_2d/kosmetyki/look_detail_earrings.png`: cosmetic tile "Earrings": a blocky Roblox-style head bust with small gold hoop earrings on both sides of the head. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Eyepatch**
```
Icon `tylko_2d/kosmetyki/look_detail_eyepatch.png`: cosmetic tile "Eyepatch": a blocky Roblox-style head bust with a black leather eyepatch over one eye with a thin strap. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Feather**
```
Icon `tylko_2d/kosmetyki/look_detail_feather.png`: cosmetic tile "Feather": a blocky Roblox-style head bust with a long hawk feather tucked behind one ear. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Monocle**
```
Icon `tylko_2d/kosmetyki/look_detail_monocle.png`: cosmetic tile "Monocle": a blocky Roblox-style head bust with a round gold monocle on a thin chain over one eye. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Chin stripes**
```
Icon `tylko_2d/kosmetyki/look_paint_chin.png`: cosmetic tile "Chin stripes": a blocky Roblox-style head bust with three blue-grey painted stripes running down the chin. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Half face**
```
Icon `tylko_2d/kosmetyki/look_paint_half.png`: cosmetic tile "Half face": a blocky Roblox-style head bust with one half of the face painted dark charcoal grey, sharp edge down the middle. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Brow rune**
```
Icon `tylko_2d/kosmetyki/look_paint_rune.png`: cosmetic tile "Brow rune": a blocky Roblox-style head bust with a single glowing teal rune painted on the forehead. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Tribal pattern**
```
Icon `tylko_2d/kosmetyki/look_paint_tribal.png`: cosmetic tile "Tribal pattern": a blocky Roblox-style head bust with white swirling tribal lines painted across cheeks and brow. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Dusk skin**
```
Icon `tylko_2d/kosmetyki/look_skin_dusk.png`: cosmetic tile "Dusk skin": a blocky Roblox-style head bust with the whole bust in a dusky violet-grey skin tone with a faint evening glow. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Frost skin**
```
Icon `tylko_2d/kosmetyki/look_skin_frost.png`: cosmetic tile "Frost skin": a blocky Roblox-style head bust with the whole bust in a pale icy blue skin tone with faint frost sparkles. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```

**Nagroda ze sklepu areny (1)**

- **Rząd Gladiatora (wygląd wierzchowca)**
```
Icon `tylko_2d/kosmetyki/mountskin_gladiator.png`: cosmetic tile "Gladiator's Barding" mount look: a horse head in three-quarter view wearing a dark leather chamfron with bronze-gold studs and a chest plate (peytral), a dark red cloth trim. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```

### A6. Emotki (19, nowe)

Folder `tylko_2d/kosmetyki/`. Styl jak istniejące ikony emotek (Machanie, Ukłon): ta sama postać, poszukiwacz przygód
w ciemnej skórzanej zbroi z kapturem i peleryną, cała sylwetka, ciemne tło. Każda ikona pokazuje jeden wyraźny gest.

**Start:**
```
We are painting emote icons for a fantasy MMO on Roblox. Style: semi-realistic hand-painted, the same character in every icon: a young adventurer with short brown hair in dark brown leather armour with a dark grey hooded half-cape, belts and tall boots. Full body, centred, one clear pose readable at 48 px, full square tile 1024x1024, plain very dark background, soft rim light. No text, no frame. Never blood, wounds, gore or red splashes that could read as blood. I will send one pose per message; answer each with one image.
```

- **Emotka: Tak**
```
Icon `tylko_2d/kosmetyki/emote_nod.png`: emote "Tak": the adventurer nodding yes, head tilted forward mid-nod, a calm friendly smile. Full body, plain very dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Emotka: Nie**
```
Icon `tylko_2d/kosmetyki/emote_headshake.png`: emote "Nie": the adventurer shaking the head no, head turned to one side, one hand raised palm out. Full body, plain very dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Emotka: Śmiech**
```
Icon `tylko_2d/kosmetyki/emote_laugh.png`: emote "Śmiech": the adventurer laughing heartily, head thrown back, one hand on the belly. Full body, plain very dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Emotka: Brawo**
```
Icon `tylko_2d/kosmetyki/emote_clap.png`: emote "Brawo": the adventurer clapping hands in front of the chest, cheerful face. Full body, plain very dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Emotka: Nie wiem**
```
Icon `tylko_2d/kosmetyki/emote_shrug.png`: emote "Nie wiem": the adventurer shrugging, both shoulders up, palms turned up at the sides. Full body, plain very dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Emotka: Chodź tu**
```
Icon `tylko_2d/kosmetyki/emote_beckon.png`: emote "Chodź tu": the adventurer beckoning the viewer closer with one curled finger, the other hand on the hip. Full body, plain very dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Emotka: Załamka**
```
Icon `tylko_2d/kosmetyki/emote_facepalm.png`: emote "Załamka": the adventurer facepalm, one hand covering the face, head bowed, shoulders slumped. Full body, plain very dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Emotka: Przeciąganie**
```
Icon `tylko_2d/kosmetyki/emote_stretch.png`: emote "Przeciąganie": the adventurer stretching both arms high above the head, fingers laced, leaning back slightly. Full body, plain very dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Emotka: Wypatrywanie**
```
Icon `tylko_2d/kosmetyki/emote_lookout.png`: emote "Wypatrywanie": the adventurer shading the eyes with one hand and looking into the distance, one foot forward. Full body, plain very dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Emotka: Siła**
```
Icon `tylko_2d/kosmetyki/emote_flex.png`: emote "Siła": the adventurer flexing both arms like a strongman, proud grin. Full body, plain very dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Emotka: Smutek**
```
Icon `tylko_2d/kosmetyki/emote_sad.png`: emote "Smutek": the adventurer sad, head hanging, arms limp, a single small tear on the cheek. Full body, plain very dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Emotka: Serce**
```
Icon `tylko_2d/kosmetyki/emote_heart.png`: emote "Serce": the adventurer making a heart shape with both hands in front of the chest, a small glowing pink heart above the hands. Full body, plain very dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Emotka: Radość**
```
Icon `tylko_2d/kosmetyki/emote_joy.png`: emote "Radość": the adventurer jumping for joy with both arms raised, golden confetti in the air. Full body, plain very dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Emotka: Drzemka**
```
Icon `tylko_2d/kosmetyki/emote_nap.png`: emote "Drzemka": the adventurer sitting on the ground asleep, leaning back on a backpack, a few small white Z letters drifting up. Full body, plain very dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Emotka: Medytacja**
```
Icon `tylko_2d/kosmetyki/emote_meditate.png`: emote "Medytacja": the adventurer sitting cross-legged in meditation, eyes closed, hands on the knees, a soft pale blue glow around. Full body, plain very dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Emotka: Hopsa**
```
Icon `tylko_2d/kosmetyki/emote_jig.png`: emote "Hopsa": the adventurer doing a lively folk jig, one knee raised high, arms swinging, small golden music notes. Full body, plain very dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Emotka: Taniec**
```
Icon `tylko_2d/kosmetyki/emote_dance.png`: emote "Taniec": the adventurer dancing with arms out and hips turned, one heel up, pink sparkles. Full body, plain very dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Emotka: Taniec II**
```
Icon `tylko_2d/kosmetyki/emote_dance2.png`: emote "Taniec II": the adventurer a disco dance pose, one arm pointing up diagonally, the other on the hip, light blue sparkles. Full body, plain very dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Emotka: Taniec III**
```
Icon `tylko_2d/kosmetyki/emote_dance3.png`: emote "Taniec III": the adventurer a playful step dance, arms bent at the elbows, one foot crossed behind, small green music notes. Full body, plain very dark background, no text, no frame. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```

### A7. Przedmioty (8)

Ikony przedmiotów: jedna rzecz, przezroczyste tło. Dziś te przedmioty pokazują ogólną ikonę rudy, pióra albo zwoju.

**Start:**
```
We are painting item icons for a fantasy MMO on Roblox. Style: hand-painted game item icon, one object in slight three-quarter view, rich colours, strong silhouette readable at 48 px. PNG 1024x1024 with a transparent background. No text, no frame. Never blood, wounds, gore or red splashes that could read as blood. I will send one icon per message; answer each with one image.
```

- **Scroll of Transformation**
```
Icon `tylko_2d/zwoje/transmute_scroll.png`: item "Scroll of Transformation": a rolled parchment scroll with a violet wax seal, faint glowing runes swirling around it in a circle. Transparent background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Stone of Effect Transmutation**
```
Icon `tylko_2d/zwoje/effect_stone.png`: item "Stone of Effect Transmutation": a smooth round grey-blue river stone carved with a glowing teal rune, small sparks of light orbiting it. Transparent background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Serce Starodrzewu (nowe)**
```
Icon `tylko_2d/materialy/rare_heartwood.png`: item "Serce Starodrzewu": a gnarled heart-shaped chunk of ancient golden-brown wood with glowing green veins and a few fresh leaves sprouting from it. Transparent background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Odłamek Księżyca (nowe)**
```
Icon `tylko_2d/materialy/rare_moonshard.png`: item "Odłamek Księżyca": a crescent-shaped shard of pale silver-blue crystal glowing with soft moonlight, tiny stars inside. Transparent background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Żarzące Serce (nowe)**
```
Icon `tylko_2d/materialy/rare_emberheart.png`: item "Żarzące Serce": a rounded lump of black volcanic stone cracked open, glowing orange-gold molten light inside, small embers rising. Transparent background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Rdzeń Mrozu (nowe)**
```
Icon `tylko_2d/materialy/rare_frostcore.png`: item "Rdzeń Mrozu": a faceted ice-blue crystal core floating in a ring of frost, a cold white light at its centre. Transparent background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Gwiezdny Metal (nowe)**
```
Icon `tylko_2d/materialy/rare_starmetal.png`: item "Gwiezdny Metal": a small ingot of dark midnight-blue metal speckled with glittering silver stars, a faint violet shimmer along its edges. Transparent background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Pióro Harpii (nowe)**
```
Icon `tylko_2d/materialy/harpy_plume.png`: item "Pióro Harpii": a long elegant feather of slate grey and bronze with a glossy teal sheen at the tip, a few small wind swirls around it. Transparent background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```

---

## B. Modele Tripo — 11 broni unikatowych

Dziś te unikaty w ręce wyglądają jak zwykła broń swojego typu. Każdy dostanie własny model (`WeaponLooks.assets`).

Jak robić (jak broń z Łąk, `docs/GRAFIKA.md` 3):
- Tripo → **Image to 3D** → wgraj **ikonę** przedmiotu (Azgor, Morvane, Vaelgrath: ikony już masz w
  `Graphics\tylko_2d\unikaty\`; Hrimvald: ikony już są).
- **Smart Low Poly**, ok. **3000 trójkątów** (max 5000), tekstura 1024, **bez rigu, bez animacji**, eksport **GLB**.
- Plik: `D:\Users\vdapi\Downloads\Graphics\modele_3d\bronie\<id>\<id>.glb` (jak `unique_grimrok_cleaver`).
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

## C. W trakcie (robię ja, nic nie rób) — 58

- **56 ikon strojów** (`tylko_2d/kosmetyki/outfit_*`): 16 strojów klas (`outfit_warrior_*`, `outfit_mage_*`,
  `outfit_cleric_*`, `outfit_hunter_*`) i 40 strojów z arkusza (`outfit_lc_*`). Renderuję je w Blenderze z prawdziwych
  modeli strojów, więc ikona będzie wyglądać jak strój w grze.
- **2 wyglądy broni z areny**: `weapon_gladiator`, `weapon_arenastar`. Razem z przeróbką ikon aur, smug i efektów broni.

Gdy te wątki skończą, ikony trafią do atlasów same.

## D. Blender i Studio

Nic do generowania po Twojej stronie: modele w Blenderze robię ja przez Blender MCP (stroje, pety, rekwizyty map).
Rekwizyty map i pety w miejscu sprawdza w grze komenda `/artcoverage` (Studio).

Opcjonalnie, duży temat: broń progów 25–100 ma ikony, ale w ręce pokazuje model progu 20. Jeśli chcesz, przygotuję
listę z jednym modelem na region (Bór, Pustkowia, Szczyty), ok. 75 modeli Tripo.

## Jak sprawdzić listę jeszcze raz

`lune run tools/icons/braki.luau` (Lune 0.10.5) wypisuje wszystkie brakujące klucze obrazków, przedmioty bez ikony PNG
i bronie unikatowe bez modelu.
