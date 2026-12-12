# Brakujące grafiki, część 5 (stan 2026-12-09)

Sprawdzone w kodzie na `main` (2df89df): każdy klucz obrazka, który gra może pokazać (`Logic/UiArtKeys`), każdy przedmiot
(`Logic/ItemIcons`), modele broni (`WeaponLooks.assets`) i potworów (`Data/MonsterAssets`). Wszystko inne już jest:
mapy malowane, bossowie, portrety klas, lochy, HUD, niebo, tekstury efektów, dźwięki, 50 potworów i 6 wierzchowców.

**Razem: 76 obrazków AI + 11 modeli Tripo.** Blender: nic do generowania po Twojej stronie (sekcja C).

Zasady:
- Żadnej krwi, ran, odciętych części, surowego mięsa ani czerwonych plam (moderacja Roblox,
  `tools/icons/content_block.json`). Każdy prompt to powtarza. Czerwień tylko jako ogień, żar, metal albo tkanina.
- Zapisuj dokładnie pod ścieżką z promptu, w folderze `D:\Users\vdapi\Downloads\Graphics\` (np.
  `Graphics\tylko_2d\umiejetnosci\warrior\skill_spoilsOfWar.png`). PNG 1024×1024.
- Osobna rozmowa w ChatGPT na każdą sekcję A1–A6; pierwsza wiadomość to jej **Start**, potem po jednym prompcie.
- Gdy skończysz, napisz „grafiki gotowe”. Ja składam atlasy (`tools/icons/import_ui.py`, `import_graphics.py`) i kładę
  gotowe pliki do wgrania w `D:\Users\vdapi\Downloads\do_wgrania\`, Ty wgrywasz wszystko naraz.

---

## A. Ikony AI (ChatGPT) — 76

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

### A4. Usługi NPC na mapie (2)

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

### A5. Kosmetyki (43)

Folder `tylko_2d/kosmetyki/`. Kwadratowy malowany kafelek, rzecz w środku, ciemne tło (jak istniejące kosmetyki).
Postać w grze jest **klockowa (Roblox R15)**, więc fryzury, zarost, ozdoby i malunki pokazujemy na klockowym popiersiu.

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

**Zarost, fryzury, ozdoby, malunki, skóra (20)**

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
- **Wild mane**
```
Icon `tylko_2d/kosmetyki/look_hair_mane.png`: cosmetic tile "Wild mane": a blocky Roblox-style head bust with a wild shaggy lion-like mane of reddish-brown hair. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Warrior's braid**
```
Icon `tylko_2d/kosmetyki/look_hair_warrior.png`: cosmetic tile "Warrior's braid": a blocky Roblox-style head bust with shaved sides with one long braid running down the back. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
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

**Stroje klas (16)**

- **Knight of the Order**
```
Icon `tylko_2d/kosmetyki/outfit_warrior_knight.png`: cosmetic tile, class outfit "Knight of the Order": a blocky Roblox-style figure wearing silver plate breastplate, pauldrons, gauntlets and greaves, a pale grey tabard and a dark crimson cloth cape, gold trim. Fancy, detailed fantasy outfit. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Banner Lord**
```
Icon `tylko_2d/kosmetyki/outfit_warrior_bannerlord.png`: cosmetic tile, class outfit "Banner Lord": a blocky Roblox-style figure wearing silver plate armour with a deep navy blue tabard, a cream-gold cape and gold trim, a small banner pole on the back. Fancy, detailed fantasy outfit. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Berserker**
```
Icon `tylko_2d/kosmetyki/outfit_warrior_berserk.png`: cosmetic tile, class outfit "Berserker": a blocky Roblox-style figure wearing brown chain mail, a heavy fur collar, wide leather belt, leather bracers and boots, rust-red trim. Fancy, detailed fantasy outfit. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Frostborn**
```
Icon `tylko_2d/kosmetyki/outfit_warrior_frostborn.png`: cosmetic tile, class outfit "Frostborn": a blocky Roblox-style figure wearing steel-grey chain mail, a white fur collar, dark blue-grey leather, pale ice-blue trim. Fancy, detailed fantasy outfit. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Oracle**
```
Icon `tylko_2d/kosmetyki/outfit_cleric_oracle.png`: cosmetic tile, class outfit "Oracle": a blocky Roblox-style figure wearing a long ivory robe, a slate-blue hood and a gold sash. Fancy, detailed fantasy outfit. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Starseer**
```
Icon `tylko_2d/kosmetyki/outfit_cleric_starseer.png`: cosmetic tile, class outfit "Starseer": a blocky Roblox-style figure wearing a long midnight-blue robe sprinkled with small stars, a violet hood and a pale gold sash. Fancy, detailed fantasy outfit. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Lantern Warden**
```
Icon `tylko_2d/kosmetyki/outfit_cleric_warden.png`: cosmetic tile, class outfit "Lantern Warden": a blocky Roblox-style figure wearing a long pale stone-grey robe, a steel-blue hood, a gold sash and a small lantern at the belt. Fancy, detailed fantasy outfit. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Dawnguard**
```
Icon `tylko_2d/kosmetyki/outfit_cleric_dawnguard.png`: cosmetic tile, class outfit "Dawnguard": a blocky Roblox-style figure wearing a long cream-white robe, an amber-bronze hood and a bright gold sash, sunrise motif. Fancy, detailed fantasy outfit. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Ranger**
```
Icon `tylko_2d/kosmetyki/outfit_hunter_ranger.png`: cosmetic tile, class outfit "Ranger": a blocky Roblox-style figure wearing an olive-green hood and cape, a brown leather vest, belt and boots. Fancy, detailed fantasy outfit. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Greenwarden**
```
Icon `tylko_2d/kosmetyki/outfit_hunter_greenwarden.png`: cosmetic tile, class outfit "Greenwarden": a blocky Roblox-style figure wearing a deep forest-green hood and cape with leaf patterns, dark leather vest, light green trim. Fancy, detailed fantasy outfit. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Scout**
```
Icon `tylko_2d/kosmetyki/outfit_hunter_scout.png`: cosmetic tile, class outfit "Scout": a blocky Roblox-style figure wearing a short light hooded jacket, leather vest, belt pouches and soft boots, earthy browns. Fancy, detailed fantasy outfit. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Dune Runner**
```
Icon `tylko_2d/kosmetyki/outfit_hunter_dunerunner.png`: cosmetic tile, class outfit "Dune Runner": a blocky Roblox-style figure wearing a sand-coloured hood and scarf, light tan leather vest and wraps, sun-bleached desert look. Fancy, detailed fantasy outfit. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Warlock**
```
Icon `tylko_2d/kosmetyki/outfit_mage_warlock.png`: cosmetic tile, class outfit "Warlock": a blocky Roblox-style figure wearing a dark purple robe with a high collar, black and silver trim. Fancy, detailed fantasy outfit. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Voidcaller**
```
Icon `tylko_2d/kosmetyki/outfit_mage_voidcaller.png`: cosmetic tile, class outfit "Voidcaller": a blocky Roblox-style figure wearing a near-black robe with deep violet starry void patterns, glowing violet trim. Fancy, detailed fantasy outfit. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Druid**
```
Icon `tylko_2d/kosmetyki/outfit_mage_druid.png`: cosmetic tile, class outfit "Druid": a blocky Roblox-style figure wearing a moss-green robe with a leaf mantle and a wooden belt clasp. Fancy, detailed fantasy outfit. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Autumn Druid**
```
Icon `tylko_2d/kosmetyki/outfit_mage_autumn.png`: cosmetic tile, class outfit "Autumn Druid": a blocky Roblox-style figure wearing an amber-orange and russet robe with an autumn-leaf mantle. Fancy, detailed fantasy outfit. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```

**Nagrody ze sklepu areny (3)**

- **Ostrze Gladiatora (wygląd broni)**
```
Icon `tylko_2d/kosmetyki/weapon_gladiator.png`: cosmetic tile "Gladiator's Edge" weapon look: a short broad gladius-style sword with a polished bronze-gold blade and a dark brown leather grip, a laurel wreath hanging on the crossguard. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Gwiazda Areny (wygląd broni)**
```
Icon `tylko_2d/kosmetyki/weapon_arenastar.png`: cosmetic tile "Arena Star" weapon look: an elegant sword with a pale gold blade glowing warm orange along the edge, a five-pointed star set in the crossguard, sparkles around it. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Rząd Gladiatora (wygląd wierzchowca)**
```
Icon `tylko_2d/kosmetyki/mountskin_gladiator.png`: cosmetic tile "Gladiator's Barding" mount look: a horse head in three-quarter view wearing a dark leather chamfron with bronze-gold studs and a chest plate (peytral), a dark red cloth trim. Full square tile, dark background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```

### A6. Przedmioty (10)

Ikony przedmiotów: jedna rzecz, przezroczyste tło. Unikaty Hrimvalda (boss świata, lodowy olbrzym): lód, szron,
srebro, runy.

**Start:**
```
We are painting item icons for a fantasy MMO on Roblox. Style: hand-painted game item icon, one object in slight three-quarter view, rich colours, strong silhouette readable at 48 px. PNG 1024x1024 with a transparent background. No text, no frame. Never blood, wounds, gore or red splashes that could read as blood. I will send one icon per message; answer each with one image.
```

- **Axe of the Forefather**
```
Icon `tylko_2d/unikaty/unique_hrimvald_axe.png`: item "Axe of the Forefather": a huge two-handed battle axe whose crescent blade is carved from ancient clear blue ice, the haft wrapped in white fur and silver bands, frost runes glowing faintly. Transparent background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Blizzard Bow**
```
Icon `tylko_2d/unikaty/unique_hrimvald_bow.png`: item "Blizzard Bow": a tall longbow of pale frosted wood with ice crystals growing along the limbs, a silvery-white string, snow swirling around it. Transparent background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Crozier of the First Snow**
```
Icon `tylko_2d/unikaty/unique_hrimvald_crozier.png`: item "Crozier of the First Snow": a priest's crozier with a curled head of white silver holding a glowing snowflake, a pale wooden shaft with blue ribbons. Transparent background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Staff of Endless Winter**
```
Icon `tylko_2d/unikaty/unique_hrimvald_staff.png`: item "Staff of Endless Winter": a mage staff of black ice topped with a glowing pale blue crystal shard like a frozen heart, frost mist around it. Transparent background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Barrow Shield**
```
Icon `tylko_2d/unikaty/unique_hrimvald_shield.png`: item "Barrow Shield": a heavy rectangular stone slab shield carved with ancient giant runes, rimmed in frosted iron, rime crystals on its face. Transparent background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Crown of the Rime Barrow**
```
Icon `tylko_2d/unikaty/unique_hrimvald_helm.png`: item "Crown of the Rime Barrow": a giant king's helm-crown of tall jagged ice spikes on a silver band, rime that never melts, a pale blue gem in front. Transparent background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Mantle of the White Ridge**
```
Icon `tylko_2d/unikaty/unique_hrimvald_mantle.png`: item "Mantle of the White Ridge": a thick hooded white wolf-fur mantle with a silver clasp shaped like a wolf head, light snow on the shoulders. Transparent background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Robe of the Frozen Sleep**
```
Icon `tylko_2d/unikaty/unique_hrimvald_robe.png`: item "Robe of the Frozen Sleep": a light flowing robe woven from pale blue frost, silver snowflake embroidery, ends fading into glittering ice. Transparent background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Scroll of Transformation**
```
Icon `tylko_2d/zwoje/transmute_scroll.png`: item "Scroll of Transformation": a rolled parchment scroll with a violet wax seal, faint glowing runes swirling around it in a circle. Transparent background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```
- **Stone of Effect Transmutation**
```
Icon `tylko_2d/zwoje/effect_stone.png`: item "Stone of Effect Transmutation": a smooth round grey-blue river stone carved with a glowing teal rune, small sparks of light orbiting it. Transparent background, no text. No blood, no wounds, no gore, no severed parts, no raw meat, no red splashes that could read as blood.
```

---

## B. Modele Tripo — 11 broni unikatowych

Dziś te unikaty w ręce wyglądają jak zwykła broń swojego typu. Każdy dostanie własny model (`WeaponLooks.assets`).

Jak robić (jak broń z Łąk, `docs/GRAFIKA.md` 3):
- Tripo → **Image to 3D** → wgraj **ikonę** przedmiotu (Azgor, Morvane, Vaelgrath: ikony już masz w
  `Graphics\tylko_2d\unikaty\`; Hrimvald: najpierw zrób ikony z A6).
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

## C. Blender

Nic do generowania po Twojej stronie: modele w Blenderze robię ja przez Blender MCP na Twoim PC (stroje, pety, rekwizyty
map, kit_parts). Studio było zamknięte, więc nie sprawdziłem, czy wszystkie rekwizyty map (`Assets.Kit`) i pety są już
w miejscu. Gdy otworzysz Studio, wpisz w grze `/artcoverage`, a domknę braki sam.

Dużo większy, opcjonalny temat: broń progów 25–100 ma ikony, ale w ręce pokazuje model progu 20 (25 typów × 16 progów).
Jeśli chcesz, przygotuję osobną listę z jednym modelem na region (Bór, Pustkowia, Szczyty), czyli ok. 75 modeli Tripo.

