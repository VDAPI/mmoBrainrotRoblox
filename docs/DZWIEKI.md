# Dźwięki i muzyka: paczka właściciela (2026-12-08)

Zgłoszenie właściciela (POPRAWKI1 pkt 2): „jeden dźwięk na wszystko”, kusza ma brzmieć jak kusza, lepszy dźwięk przy
odbieraniu questów, muzyka w cutscenkach i w ogóle w grze. Przyczyna: gra miała ok. 20 dźwięków z Creator Store
(twórca Roblox) dzielonych przez wszystko (łuk = kusza = trafienie w kości), trafienia w zbroję, drewno i kamień były
puste (zawsze grało „ciało”), potwory i bossowie nie mieli żadnego dźwięku, muzyki nie było wcale, a każda udana akcja
(przyjęcie questa, zakup, wytworzenie) grała fanfarę poziomu.

## Jak to działa w grze

- **Broń** (`Data/Sfx.WEAPON_GROUP`): każdy typ broni ma grupę (ostrze, miecz dwuręczny, topór, obuch, kapłańska,
  włócznia, łuk, kusza, różdżka, kostur). Atak podstawowy gra `weapon.<grupa>.<start|swing|release>` zamiast klucza
  ruchu, a jego trafienie dokłada `weapon.<grupa>.hit` na dźwięk materiału celu (`Logic/SfxRules.attackKeys`,
  `weaponKey`; `CombatFxController`). Grupa bez wgranego pliku gra stary dźwięk ruchu.
- **Umiejętności (2026-12-23, `docs/zespol/animacje/E00/uderzenie-i-dzwiek.md` P5)**: gra je `Vfx/SkillSounds`, zasady są w
  `Logic/SfxRules` (`weaponUse`, `skillWeaponKey`, `heldKey`, `focusTimes`), czasy w `Config.Sfx.skill`.
  - Zapowiedź: cios Wojownika = świst broni z ręki 0,12 s przed ciosem; strzał Łowcy = naciąg łuku albo korba kuszy od 0;
    okrzyki, pułapki i znaki = głos 0,2 s przed ciosem (`SkillJuice.VOICES.lead`); czary od 0. Długie skupienie powtarza
    głos co 0,35 s (naciąg co 0,7 s), nigdy w ostatnich 0,2 s. Przerwany rzut ucisza resztę.
  - Cios: na trafieniu także `weapon.<grupa>.hit` (tarcza, bark i tupnięcie = obuch, `Sfx.SKILL_GROUP`), wylot strzału to
    wystrzał łuku lub kuszy (`skill.<id>` i `skill.<id>.crossbow`). Zabójstwo brzmi jak dotąd (`skill.execute`).
  - Ogon `skill.tail.<styl>`: tylko nasze ciosy ciężkie (jeden) i popisowe (dwa, na telefonie jeden), najniższy priorytet.
  - Fale 2+: `skill.<id>.wave`, dwie wysokości na zmianę (`turns`).
- **Trafienia, blok, unik, krytyk, potwory, bossowie**: klucze jak dotąd (`hit.<materiał>`, `mob.<rodzina>.<…>`,
  `boss.<id>.<…>`), teraz z własnymi plikami. Pięść ma własny zamach (`swing.unarmed`).
- **Questy**: przyjęcie questa lub zlecenia gra `ui.quest.accept` (otwarta księga + krótki pizzicato), oddanie
  słychać z serwera (`QuestCompleted` → `ui.quest`, orkiestrowy motyw zwycięstwa), bez podwójnego dźwięku.
- **Rodziny dźwięków (audyt R01)**: każdy rodzaj udanej akcji ma własną nazwę `Sounds.play` i klucz (`Sfx.EVENTS`):
  zakup i sprzedaż `buy` (monety), kowal `craft` (kowadło) i `craftTick`, mikstura `potion`, zaproszenie `invite`,
  ogłoszenie bossa `bossAnnounce`, branie i wyłowienie ryby `fishBite` / `fishCatch`, zebrano `gathered`, kilof
  `mine`, zioło `herb`; odbiór nagrody `reward`; reszta (wygląd, gildia, list) krótkie `ui.success`; fanfara `ui.levelup`
  tylko przy nowym poziomie. Nowe klucze pożyczają istniejący plik do czasu własnego (`Sfx.FALLBACK`, „Fala 1” niżej).
- **Głośność (audyt R01)**: suwaki Główna (wszystko), Efekty (walka, świat), Muzyka, Otoczenie i Interfejs (klik,
  nagrody, alarmy); muzyka cichnie o 40% na ok. 2 s pod fanfarę poziomu, legendarny łup i alarm bossa (`duck`).
- **Muzyka** (`Data/Music`, `Logic/MusicPick`, `MusicController`): cutscenka (nastrój spokojny / mroczny / podniosły,
  `Music.SCENE_MOOD`) > walka z bossem lochu (pasek bossa) > walka z bossem świata (gracz w kręgu) > ekran wyboru
  postaci > mapa (własne `music` mapy, `Music.BY_MAP`, inaczej biom). Przenikanie 1,2 s / 2 s (cutscenka 0,8 s);
  muzyka mapy po walce lub scenie wraca od miejsca, gdzie stanęła (do 4 min). Grupa „Muzyka” w opcjach
  (`settings.musicVolume`).
- **Jaskinie (2026-12-23)**: `Logic/CaveAmbience` + `Logic/SoundMix`, grane przez `AmbienceController` i `Util/SoundFader`.
  - Pętle sali wchodzą i cichną płynnie na ostatnich studach przy ścianie (`IN` 8, `OUT` 18), a nie na jednej linii; tło
    jaskini (nastrój mapy) gra pod każdą salą na połowie głośności i nigdy nie staje. Wnęka należy do swojej sali.
  - Źródła dźwięku (`Ambience.points`) stoją tam, gdzie są w narysowanej jaskini (skala 1,35 z S134h), i za skałą są
    stłumione. Ta sama pętla nie gra jednocześnie z miejsca i w całej sali.
  - Korytarz do jaskini na mapie krainy: tło i muzyka jaskini narastają z głębokością, jeszcze przed portalem.
  - Nowa pętla czeka na wczytanie pliku i dopiero wtedy narasta; po powrocie gra dalej od miejsca, gdzie ucichła.
- **ID**: `Data/AudioIds` (nazwa pliku → `rbxassetid://…`). Klucz, którego pliki mają ID, gra tylko je; reszta zostaje
  przy starych dźwiękach lub ciszy. Gra działa z dowolną częścią paczki wgraną.

## Wgrywanie (właściciel)

1. Paczka: folder `Downloads\do_wgrania` (93 pliki `vs_*.ogg`, 27 MB).
2. Klucz API (jednorazowo, 2 min): [Creator Hub → Open Cloud → API Keys](https://create.roblox.com/dashboard/credentials)
   → **Create API Key** → nazwa „dzwieki” → *Access Permissions*: **Assets** → zaznacz **Read** i **Write** →
   *Accepted IP Addresses*: `0.0.0.0/0` → **Save & Generate Key** → skopiuj klucz.
3. Twoje ID użytkownika: liczba w adresie Twojego profilu Roblox (`roblox.com/users/<ID>/profile`). Jeśli gra należy
   do grupy, użyj `--group-id <ID grupy>` zamiast `--user-id`.
4. W folderze repo (np. `D:\Dev\mmoBrainrotRoblox`, po `git pull`):
   `py tools\audio\wgraj_dzwieki.py --user-id <ID> --git`
   Skrypt zapyta o klucz (wpisywanie ukryte), wgra pliki po kolei (najpierw broń, trafienia, questy, muzyka; potem
   potwory i bossowie), po każdym zapisze `src/shared/Data/AudioIds.luau` (Rojo od razu wysyła to do Studio) i
   `ids.txt` w folderze paczki, a z `--git` zrobi commit i push samego pliku z ID. Przerwany: uruchom znowu, pominie
   wgrane. `--dry` pokazuje tylko listę.
5. Limit Roblox: 100 wgrań audio na 30 dni z weryfikacją tożsamości (10 bez). Przy limicie skrypt staje; reszta po
   odnowieniu.

Bez skryptu: Studio → Asset Manager → Bulk Import (nazwy assetów = nazwy plików), potem ID trzeba wpisać do
`Data/AudioIds` (np. sesja z MCP Studio: `search_asset` po `vs_`).

## Pliki dźwięków (79)

Wszystkie CC0 (domena publiczna, bez wymogu atrybucji). Część to warstwy kilku źródeł zmiksowane w paczce (ffmpeg:
przycięcie, wysokość, filtry, normalizacja szczytu do -1 dB, mono, OGG). Źródła pobrane z publicznych repozytoriów
GitHub z plikami licencji/podziękowań: `lavenderdotpet/CC0-Public-Domain-Sounds` (paczki Kenney, rubberduck, bb),
`ayao22661-cell/pierre_et_force` (miecze StarNinjas, uderzenia Kenney, świsty artisticdude), `lospolosadwords-dev/birodalmak`
(róg, świsty), `Taan9448/Four` (krytyk, wściekłość), `FomaBy/FantasyDisk` i `feuvan/abyssfire` (fanfary).

| Plik | Do czego | Źródło (wszystko CC0) |
|---|---|---|
| vs_w_blade_swing_1 | miecz / szabla: zamach | 20 Sword Sound Effects · StarNinjas |
| vs_w_blade_swing_2 | miecz / szabla: zamach | 20 Sword Sound Effects · StarNinjas |
| vs_w_blade_swing_3 | miecz / szabla: zamach | 20 Sword Sound Effects · StarNinjas |
| vs_w_blade2h_swing_1 | miecz dwuręczny: zamach | 20 Sword Sound Effects · StarNinjas + Micro Pack: Organic Wooshes (bb) |
| vs_w_blade2h_swing_2 | miecz dwuręczny: zamach | 20 Sword Sound Effects · StarNinjas + Micro Pack: Organic Wooshes (bb) |
| vs_w_axe_swing_1 | topór: zamach | Swishes / RPG Sound Pack · artisticdude + Micro Pack: Organic Wooshes (bb) |
| vs_w_axe_swing_2 | topór: zamach | Swishes / RPG Sound Pack · artisticdude + Micro Pack: Organic Wooshes (bb) |
| vs_w_blunt_swing_1 | buława / cep / młot / kapłańskie: zamach | Swishes / RPG Sound Pack · artisticdude + Micro Pack: Organic Wooshes (bb) |
| vs_w_blunt_swing_2 | buława / cep / młot / kapłańskie: zamach | Swishes / RPG Sound Pack · artisticdude + Micro Pack: Organic Wooshes (bb) |
| vs_w_spear_thrust_1 | włócznia: pchnięcie | Micro Pack: Organic Wooshes (bb) + Swishes / RPG Sound Pack · artisticdude |
| vs_w_spear_thrust_2 | włócznia: pchnięcie | 20 Sword Sound Effects · StarNinjas + Swishes / RPG Sound Pack · artisticdude |
| vs_w_bow_draw_1 | łuk: naciąganie | RPG Audio · Kenney |
| vs_w_bow_release_1 | łuk: strzał (cięciwa) | Novice Cello (bb) + Swishes / RPG Sound Pack · artisticdude + Swishes Sound Pack · artisticdude |
| vs_w_bow_release_2 | łuk: strzał (cięciwa) | Novice Cello (bb) + Swishes / RPG Sound Pack · artisticdude + Swishes Sound Pack · artisticdude |
| vs_w_crossbow_release_1 | kusza: strzał (spust, szczęk, bełt) | Smol Mechanisms (bb) + Retail Therapy Sample Pack (bb) + Swishes / RPG Sound Pack · artisticdude |
| vs_w_crossbow_release_2 | kusza: strzał (spust, szczęk, bełt) | Smol Mechanisms (bb) + Retail Therapy Sample Pack (bb) + Swishes / RPG Sound Pack · artisticdude |
| vs_w_crossbow_reload_1 | kusza: naciąg korbką (cicho) | Smol Mechanisms (bb) + RPG Audio · Kenney |
| vs_w_wand_cast_1 | różdżka: czar | 80 CC0 RPG SFX · rubberduck + Micro Pack: Organic Wooshes (bb) |
| vs_w_wand_cast_2 | różdżka: czar | 80 CC0 RPG SFX · rubberduck + Micro Pack: Organic Wooshes (bb) |
| vs_w_staff_cast_1 | kostur maga: czar | 80 CC0 RPG SFX · rubberduck + Micro Pack: Organic Wooshes (bb) |
| vs_w_staff_cast_2 | kostur maga: czar | 80 CC0 RPG SFX · rubberduck + Micro Pack: Organic Wooshes (bb) |
| vs_w_holy_cast_1 | broń kapłana: dzwonek przy trafieniu | 100 CC0 SFX · rubberduck + 80 CC0 RPG SFX · rubberduck |
| vs_hit_blade_1 | trafienie ostrzem (warstwa) | RPG Audio · Kenney + Impact Sounds · Kenney |
| vs_hit_blade_2 | trafienie ostrzem (warstwa) | RPG Audio · Kenney + Impact Sounds · Kenney |
| vs_hit_blunt_1 | trafienie obuchem (warstwa) | Impact Sounds · Kenney |
| vs_hit_blunt_2 | trafienie obuchem (warstwa) | Impact Sounds · Kenney |
| vs_hit_arrow_1 | trafienie strzałą (warstwa) | Impact Sounds · Kenney + Retail Therapy Sample Pack (bb) |
| vs_hit_arrow_2 | trafienie strzałą (warstwa) | Impact Sounds · Kenney + Retail Therapy Sample Pack (bb) |
| vs_hit_bolt_1 | trafienie bełtem (warstwa) | Retail Therapy Sample Pack (bb) + Impact Sounds · Kenney |
| vs_hit_magic_1 | trafienie czarem (warstwa) | Impact Sounds · Kenney + 80 CC0 RPG SFX · rubberduck |
| vs_hit_flesh_1 | trafienie: ciało | Impact Sounds · Kenney |
| vs_hit_flesh_2 | trafienie: ciało | Impact Sounds · Kenney |
| vs_hit_armor_1 | trafienie: zbroja | Impact Sounds · Kenney |
| vs_hit_armor_2 | trafienie: zbroja | Impact Sounds · Kenney |
| vs_hit_wood_1 | trafienie: drewno | Impact Sounds · Kenney |
| vs_hit_stone_1 | trafienie: kamień | Impact Sounds · Kenney |
| vs_hit_stone_2 | trafienie: kamień | 75 CC0 Breaking/Falling/Hit SFX · rubberduck |
| vs_hit_bone_1 | trafienie: kości | Impact Sounds · Kenney + 80 CC0 RPG SFX · rubberduck |
| vs_hit_slime_1 | trafienie: szlam | 80 CC0 Creature SFX · rubberduck |
| vs_hit_crit_1 | krytyk | Punch + Impact · qubodup + Impact Sounds · Kenney |
| vs_block_1 | blok | 20 Sword Sound Effects · StarNinjas |
| vs_block_2 | blok | 20 Sword Sound Effects · StarNinjas |
| vs_miss_1 | unik / pudło / pięść | RPG Audio · Kenney + RPG Sound Pack · artisticdude |
| vs_mob_animal_attack_1 | animal: attack | 80 CC0 Creature SFX · rubberduck |
| vs_mob_animal_hurt_1 | animal: hurt | 80 CC0 Creature SFX · rubberduck |
| vs_mob_animal_death_1 | animal: death | 80 CC0 Creature SFX · rubberduck |
| vs_mob_animal_aggro_1 | animal: aggro | 80 CC0 Creature SFX · rubberduck |
| vs_mob_humanoid_attack_1 | humanoid: attack | 80 CC0 Creature SFX · rubberduck |
| vs_mob_humanoid_hurt_1 | humanoid: hurt | 80 CC0 Creature SFX · rubberduck |
| vs_mob_humanoid_death_1 | humanoid: death | 80 CC0 Creature SFX · rubberduck |
| vs_mob_humanoid_aggro_1 | humanoid: aggro | 80 CC0 Creature SFX · rubberduck |
| vs_mob_undead_attack_1 | undead: attack | 80 CC0 Creature SFX · rubberduck |
| vs_mob_undead_hurt_1 | undead: hurt | 75 CC0 Breaking/Falling/Hit SFX · rubberduck |
| vs_mob_undead_death_1 | undead: death | 75 CC0 Breaking/Falling/Hit SFX · rubberduck + 80 CC0 RPG SFX · rubberduck |
| vs_mob_undead_aggro_1 | undead: aggro | 80 CC0 Creature SFX · rubberduck |
| vs_mob_beast_attack_1 | beast: attack | 80 CC0 Creature SFX · rubberduck |
| vs_mob_beast_hurt_1 | beast: hurt | 80 CC0 Creature SFX · rubberduck |
| vs_mob_beast_death_1 | beast: death | 80 CC0 Creature SFX · rubberduck |
| vs_mob_beast_aggro_1 | beast: aggro | 80 CC0 Creature SFX · rubberduck |
| vs_mob_elemental_attack_1 | elemental: attack | 80 CC0 Creature SFX · rubberduck |
| vs_mob_elemental_hurt_1 | elemental: hurt | 80 CC0 RPG SFX · rubberduck |
| vs_mob_elemental_death_1 | elemental: death | 75 CC0 Breaking/Falling/Hit SFX · rubberduck |
| vs_mob_elemental_aggro_1 | elemental: aggro | 80 CC0 Creature SFX · rubberduck |
| vs_mob_dragon_attack_1 | dragon: attack | 80 CC0 Creature SFX · rubberduck |
| vs_mob_dragon_hurt_1 | dragon: hurt | 80 CC0 Creature SFX · rubberduck |
| vs_mob_dragon_death_1 | dragon: death | 80 CC0 Creature SFX · rubberduck |
| vs_mob_dragon_aggro_1 | dragon: aggro | 80 CC0 Creature SFX · rubberduck |
| vs_boss_roar_1 | boss: ryk | 80 CC0 Creature SFX · rubberduck |
| vs_boss_roar_2 | boss: ryk | 80 CC0 Creature SFX · rubberduck |
| vs_boss_death_1 | boss: śmierć | 80 CC0 Creature SFX · rubberduck |
| vs_boss_phase_1 | boss: nowa faza | Impact Sounds · Kenney + RPG Sound Pack · artisticdude |
| vs_boss_attack_1 | boss: atak | 80 CC0 Creature SFX · rubberduck + Impact Sounds · Kenney |
| vs_ui_quest_accept_1 | przyjęcie questa | RPG Audio · Kenney + Music Jingles · Kenney |
| vs_ui_quest_done_1 | ukończenie questa | Medieval: Victory Theme · RandomMind |
| vs_ui_success_1 | udana akcja (zakup, wytwarzanie…) | Music Jingles · Kenney |
| vs_ui_levelup_1 | nowy poziom | Medieval: Victory Theme · RandomMind |
| vs_ui_worldboss_spawn_1 | boss świata się budzi (róg) | War Horns · Michel Baradari |
| vs_ui_worldboss_victory_1 | boss świata pokonany | Victory Fanfare Short · cynicmusic |
| vs_ui_achievement_1 | osiągnięcie | Music Jingles · Kenney |

## Sygnały bossów (do wgrania, audyt lochy R01 P7)

Cztery krótkie (0,5–1 s), wyraźnie różne sygnały walki z bossem. Do czasu wgrania grają zastępstwa (podane obok),
więc gra działa bez nich. Pliki: `Downloads\do_wgrania`, potem skrypt jak wyżej (nazwa pliku = nazwa poniżej).

| Plik | Do czego | Teraz gra (zastępstwo) |
|---|---|---|
| vs_boss_signal_run_1 | wielki cios: uciekaj (alarm z napisem) | alarm zwykłego ostrzeżenia, niżej |
| vs_boss_signal_together_1 | złoty krąg: stańcie razem | róg bossa świata (vs_ui_worldboss_spawn_1) |
| vs_boss_signal_mark_1 | piętno na graczu: odejdź od grupy | aggro nieumarłego, niżej |
| vs_boss_signal_channel_1 | zaklęcie do przerwania | dźwięk rzucania czaru, niżej |

## Muzyka (14)

Wszystkie CC0 (opengameart.org; pliki z repozytoriów `feuvan/abyssfire`, `Kaesual/grudgelands`,
`Austin-Senna/the-dm-is-real`, `ayao22661-cell/pierre_et_force`, `lospolosadwords-dev/birodalmak`, `eclancy/WizardWars`,
`FomaBy/FantasyDisk`), głośność wyrównana do -16 LUFS, OGG stereo.

| Plik | Gdzie gra | Utwór · autor (CC0) |
|---|---|---|
| vs_music_city | miasto Vaelthorn | [Town Theme RPG · cynicmusic](https://opengameart.org/content/town-theme-rpg) |
| vs_music_meadows | Szepczące Łąki | [GrassLands Theme · DST](https://opengameart.org/content/grasslands-theme) |
| vs_music_duskwood | Mroczny Bór | [Dark Forest Theme · cynicmusic](https://opengameart.org/content/dark-forest-theme) |
| vs_music_ashen | Spalone Pustkowia | [Desert Theme · Tarush Singhal](https://opengameart.org/content/desert-theme-0) |
| vs_music_frostpeak | Lodowe Szczyty | [Fantasy Choir 2 · Cesar da Rocha](https://opengameart.org/content/fantasy-choir-3-orchestral-pieces) |
| vs_music_cave | jaskinie | [Loopable Dungeon Ambience · JaggedStone](https://opengameart.org/content/loopable-dungeon-ambience) |
| vs_music_dungeon | lochy i krypty | [Dungeon Ambience · yd](https://opengameart.org/content/dungeon-ambience) |
| vs_music_boss | walka z bossem lochu | [Epic Boss Battle · Juhani Junkala](https://opengameart.org/content/boss-battle-music) |
| vs_music_worldboss | walka z bossem świata (w kręgu) | [Determined Pursuit · Emma_MA](https://opengameart.org/content/determined-pursuit-epic-orchestra-loop) |
| vs_music_arena | arena | [Battle Theme A · cynicmusic](https://opengameart.org/content/battle-theme-a) |
| vs_music_cutscene | cutscenki spokojne | [Fantasy Orchestral Theme · joth](https://opengameart.org/content/fantasy-orchestral-theme) |
| vs_music_cutscene_dark | cutscenki mroczne | [Laments of the War · Cethiel](https://opengameart.org/content/laments-of-the-war) |
| vs_music_cutscene_epic | cutscenki podniosłe (rozdziały) | [A Legend Will Rise (Orchestral) · CodeManu](https://opengameart.org/content/a-legend-will-rise-orchestral) |
| vs_music_menu | wybór postaci | [Medieval: Exploration · RandomMind](https://opengameart.org/content/medieval-exploration) |

## Do wgrania: Azgor i Vaelgrath (audyt lochy 2026-12-15)

Gra ma już miejsca na te pliki (`Sfx.BOSS_OWN`, `Music.BY_BOSS`). Dopóki plik nie ma ID w `Data/AudioIds`, gra
wspólny zestaw bossów i wspólną muzykę walki, więc można wgrywać po jednym. Szukać CC0 (opengameart.org, freesound.org
z filtrem CC0), OGG, głośność jak reszta paczki (-16 LUFS muzyka). Najpierw ryk i muzyka.

| Plik | Klucz w grze | Czego szukać |
|---|---|---|
| vs_boss_azgor_roar_1 | boss.azgor.roar | niski ryk demona ognia z trzaskiem płomieni, ok. 1,5 s |
| vs_boss_azgor_phase_1 | boss.azgor.phase | uderzenie młota o kowadło + buchnięcie pieca (miech) |
| vs_boss_azgor_death_1 | boss.azgor.death | gasnący żar: syk lawy stygnącej w wodzie, długi wydech, ok. 3 s |
| vs_boss_azgor_attack_1 | boss.azgor.attack | ciężkie uderzenie miecza w kamień z wybuchem ognia |
| vs_boss_vaelgrath_roar_1 | boss.vaelgrath.roar | ryk dużego smoka (nie ten sam co ryk gracza), echo w jaskini |
| vs_boss_vaelgrath_phase_1 | boss.vaelgrath.phase | łopot wielkich skrzydeł + wycie wiatru (start lotu, burza) |
| vs_boss_vaelgrath_breath_1 | boss.vaelgrath.attack | mroźny oddech: syk pary i trzask zamarzającego lodu |
| vs_boss_vaelgrath_fall_1 | boss.vaelgrath.death | upadek ciężkiego cielska na lód, pękający lód, ok. 3 s |
| vs_music_boss_azgor | muzyka walki z Azgorem | epicka pętla z kuźnią: bębny, młoty, niskie dęte (CC0) |
| vs_music_boss_vaelgrath | muzyka walki z Vaelgrathem (finał gry) | orkiestra z chórem, zimowa, kulminacyjna pętla (CC0) |

Meteor i kule ognia Azgora już teraz grają niżej niż czary Maga (`boss.azgor.meteor`, `boss.azgor.fireballs`, bez
nowych plików).

## Do wgrania: własne dźwięki Grimroka i Morvane (lochy-R01, 2026-12-15)

Sloty są w kodzie. Dopóki pliku nie ma w `Data/AudioIds`, gra wspólny zestaw bossów (ryk, atak, śmierć, faza) albo
wspólna muzyka `vs_music_boss`. Wystarczy wgrać plik o tej nazwie i dopisać jego id do `Data/AudioIds`.

| plik | co | czego szukać (CC0) |
|---|---|---|
| vs_boss_grimrok_roar_1, vs_boss_grimrok_roar_2 | Grimrok: ryk (wejście, fazy) | goblin warchief roar |
| vs_boss_grimrok_cry_1, vs_boss_grimrok_cry_2 | Grimrok: okrzyk przy Skoku i Rozłupaniu | goblin war cry, short shout |
| vs_boss_grimrok_bomb_1, vs_boss_grimrok_bomb_2 | Grimrok: syk i wybuch bomby | fuse hiss, small bomb pop |
| vs_boss_grimrok_attack_1 | Grimrok: cios | heavy cleaver chop |
| vs_boss_grimrok_phase_1 | Grimrok: zmiana fazy | war drum boom |
| vs_boss_grimrok_death_1 | Grimrok: śmierć | goblin death scream |
| vs_boss_morvane_roar_1, vs_boss_morvane_roar_2 | Morvane: zawodzenie (wejście, fazy) | banshee wail |
| vs_boss_morvane_phase_1 | Morvane: dzwon na zmianę fazy | deep bell toll |
| vs_boss_morvane_attack_1 | Morvane: czar | dark spell cast |
| vs_boss_morvane_death_1 | Morvane: śmierć | ghost wail fading |
| vs_music_boss_grimrok | muzyka walki z Grimrokiem | bębny wojenne (tribal war drums loop) |
| vs_music_boss_morvane | muzyka walki z Morvane | chór lub organy (dark choir / organ loop) |
## Fala 1 do wgrania (audyt R01, 2026-12-15)

Kod już gra te klucze; do czasu wgrania każdy pożycza istniejący plik (`Sfx.FALLBACK`, kolumna „Teraz gra”), więc nic
nie milknie. Po wgraniu (ten sam skrypt, `--only vs_ui_` itd.) plik zastępuje pożyczony sam. 22 pliki (razem
z 4 „Sygnałami bossów” wątku lochów 26), mieści się w limicie 100 / 30 dni. Źródła: te same repozytoria i paczki CC0
co paczka z 2026-12-08 (tabela wyżej); bez CC-BY.
Nazwy z „Proponowany plik” to pliki tych paczek (Kenney: nazwy z paczki); gdzie paczka nie ma pasującego dźwięku,
podano, czego szukać (CC0). Plik przyciąć do 0,3–1,5 s, mono, OGG, szczyt -1 dB (jak reszta paczki).

| Plik (nazwa do wgrania) | Klucz | Do czego | Proponowany plik CC0 | Teraz gra |
|---|---|---|---|---|
| vs_fish_cast_1 | `fish.cast` | zarzut: świst żyłki | Swishes / RPG Sound Pack · artisticdude (krótki, wysoki świst) | zamach miecza wyżej |
| vs_fish_splash_1 | `fish.splash` | spławik wpada do wody | 100 CC0 SFX · rubberduck: mały plusk („splash”, „drop”) | szlam wyżej |
| vs_ui_fish_bite_1 | `ui.fish.bite` | branie: plusk + dzwonek | plusk jak wyżej + Impact Sounds · Kenney `impactBell_heavy_000` (krótko, wysoko), zmiksowane | dzwonek broni kapłana |
| vs_fish_reel_1 | `fish.reel` | kołowrotek przy wyciąganiu | Smol Mechanisms (bb): grzechotka / zapadka | korbka kuszy |
| vs_ui_fish_catch_1 | `ui.fish.catch` | wyłowienie: chlupot | 100 CC0 SFX · rubberduck: większy plusk + Impact Sounds · Kenney `impactSoft_medium_000` | szlam niżej |
| vs_gather_mine_1 | `gather.mine` | kilof w skałę | Impact Sounds · Kenney `impactMining_000` | trafienie w kamień |
| vs_gather_mine_2 | `gather.mine` | kilof w skałę (wariant) | Impact Sounds · Kenney `impactMining_003` | trafienie w kamień |
| vs_gather_herb_1 | `gather.herb` | zrywanie zioła | RPG Audio · Kenney `cloth1` (szelest, wyżej) | szelest łupu |
| vs_ui_gathered_1 | `ui.gathered` | „zebrano” | RPG Audio · Kenney `handleSmallLeather` | szelest łupu |
| vs_ui_craft_1 | `ui.craft` | kowadło: wytworzenie, ulepszenie, przetop, przelosowanie | Impact Sounds · Kenney `impactMetal_heavy_000` (+ `impactBell_heavy_002` cicho) | metal (zbroja) wyżej |
| vs_ui_craft_tick_1 | `ui.craft.tick` | tyknięcia napięcia u kowala | Impact Sounds · Kenney `impactMetal_light_000` | metal (zbroja) |
| vs_ui_invite_1 | `ui.invite` | zaproszenie (drużyna, gildia, handel...) | War Horns · Michel Baradari: najkrótszy róg, przycięty do 0,8 s | róg bossa świata wyżej |
| vs_ui_boss_announce_1 | `ui.boss.announce` | ogłoszenie bossa: daleki róg | War Horns · Michel Baradari: długi róg, z pogłosem i ściszonymi wysokimi | róg bossa świata niżej |
| vs_ui_potion_1 | `ui.potion` | mikstura: bulgot | 100 CC0 SFX · rubberduck: „bubble” / „gulp”; albo RPG Audio · Kenney `metalPot1` + bąble | szlam wyżej |
| vs_mount_summon_1 | `mount.summon` | przywołanie wierzchowca: gwizd + parsknięcie | brak w paczkach z 2026-12-08: szukać CC0 „horse snort” i „whistle” (opengameart.org, licencja CC0) | świst zrywu |
| vs_mount_hoof_grass_1 | `mount.hoof.grass` | kopyta: trawa, ziemia, śnieg | Impact Sounds · Kenney `footstep_grass_000` (niżej, ciężej) | trafienie w ciało wyżej |
| vs_mount_hoof_stone_1 | `mount.hoof.stone` | kopyta: kamień, bruk, drewno, lód | Impact Sounds · Kenney `footstep_concrete_000` (niżej) + `impactWood_light_000` | trafienie w drewno wyżej |
| vs_ui_death_1 | `ui.death` | śmierć gracza: stłumiony dzwon | Impact Sounds · Kenney `impactBell_heavy_004`, niżej i z filtrem dolnoprzepustowym | dzwonek broni kapłana nisko |
| vs_ui_open_1 | `ui.open` | otwarcie okna (drewno) | Interface Sounds · Kenney `open_001` albo RPG Audio · Kenney `bookOpen` | klik |
| vs_ui_close_1 | `ui.close` | zamknięcie okna | Interface Sounds · Kenney `close_001` albo RPG Audio · Kenney `bookClose` | klik niżej |
| vs_ui_loot_rare_1 | `ui.loot.rare` | rzadki łup (nie plik umiejętności) | Music Jingles · Kenney: krótki `jingles_STEEL` (inny niż osiągnięcie) | jingiel osiągnięcia wyżej |
| vs_ui_loot_legendary_1 | `ui.loot.legendary` | legendarny łup | Music Jingles · Kenney `jingles_PIZZI` / Victory Fanfare Short · cynicmusic (inna niż boss świata) | fanfara bossa świata |

Alarm ciosu bossa i 3 mechaniki bossów mają pliki z sekcji „Sygnały bossów” (`vs_boss_signal_*`, wątek lochów);
alarm nie gra już pliku Błyskawicy, do wgrania pożycza fazę bossa (`vs_boss_phase_1`) niżej.
Bez nowego pliku: zakup (`ui.buy`) gra monety `ui.coin`; bicie serca przy niskim HP (`ui.lowHp`) gra plik serca
z drzwi bossów (`9043365842`). Zwykłe „udane akcje” (wygląd, gildia, list) zostają przy `ui.success`.
**Odbiór nagrody (2026-12-25)**: `ui.reward` (logowanie, przepustka, poczta, ranking tygodnia, cel gildii, prezent powrotny),
plik `vs_ui_reward_1` (wybrana przez właściciela wersja C: przebieg harfy z kodu + `item_coins_04`, 80 CC0 RPG SFX · rubberduck), ID 136660411806233.

## Dalej (opcjonalnie)

- Własny zestaw innego bossa = nazwy w `Sfx.BOSS_OWN` (plik bez ID gra wspólny).
- Czary (ogień, lód, piorun, światło) nadal grają dźwięki Creator Store z S111–S145: brakuje prawdziwych plików żywiołów.
