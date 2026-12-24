# HUD R02b: emoji → ikony (inwentarz, 2026-12-16)

Uwaga właściciela: „Dużo elementów… ma ikony z emotek typowo, i to źle wygląda. A nie grafik.”

## Co jest „kolorowym emoji”
Roblox rysuje znak, którego nie ma czcionka napisu, z czcionki zapasowej: Twemoji (kolor) albo Noto Sans CJK
(jednobarwnie). Źródło prawdy: `tests/fixtures/fontglyphs.luau` (mapy znaków czcionek Robloxa).

- **Poziom 1 (zawsze emoji):** U+1F000 i wyżej, znaki BMP z Emoji_Presentation (⚡ ⌛ ⏳ ✋ ✊ ❗ ❔ ✨ ♒ …) i każdy
  znak z U+FE0F. To są „naklejki” z uwagi właściciela (👑 🌙 🛡 🌐 🔒 🚩 🐺 🐎 🔥 📜 👥 💰 🎣 🏆 …).
- **Poziom 2 (też Twemoji, ale znak tekstowy):** ⚔ ⚜ ⚒ ❄ ☠ ☘ ⚖ ☀ ♥ ✉ ⚠ ⚗ ✏ ♨ … Roblox też rysuje je kolorowo (żadna
  czcionka tekstowa ich nie ma), lecz wyglądają jak piktogramy. W tekstach Locale usunięte, w danych i UI zostają
  na razie (następny krok, niżej).
- **Glify proste (zostają):** z Builder Sans / Merriweather / CJK: ★ ☆ ◆ ◇ ◈ ◉ ○ ◎ ● ◐ ■ □ ▣ ▲ △ ▶ ▼ ⬢ ✽ ❖ ※ ≡ ⇄ ∴ ∵
  ∞ ≈ ⊙ ⊕ ♧ ♤ ♪ ♬ ①②③ » › ↗ ✓ × ¤ § Ω ⁂ ∽ ⊥.

## Liczby (napisy w kodzie, bez komentarzy)
- Poziom 1: **553 → 173**; zamienione/usunięte **380**. Zostało: 163 w plikach okna umiejętności (inny wątek:
  `Data/Skills/*`, `Data/Paths/*`, `Data/SkillPools/*`, `UI/Screens/SkillsWindow/*`) i 10 w `Data/Emotes` (cząsteczki).
- Wszystkie znaki Twemoji (poziom 1 + 2): **1108 → 663**; teksty Locale pl+en: **122 → 0**.
- Test `tests/noemoji.spec.luau`: Locale bez żadnego znaku Twemoji; `src/client` bez poziomu 1 (biała lista:
  `SkillsWindow/`, z powodem).

## Zamienniki (jeden znak = jedno znaczenie)
| Emoji | Znaczenie | Glif zapasowy | Obrazek |
|---|---|---|---|
| 👑 | boss, wygląd z bossa | ❖ | **crown** (nowy) |
| 👑 | boss świata na mapach (❖ to kryjówka Elity II) | ◈ | mapa/map_worldboss |
| 👑 | lider grupy / gildii | ★ | (hud/party_leader) |
| 🛡 | tarcza, pancerz, nowicjusz, „czołg” | ⬢ | sk_shield, hud/slot_offhand |
| 🌙 | odpoczynek, Krwawy Księżyc | ◐ | **rest** (nowy), bloodmoon |
| 🔒 | zablokowane | ■ | st_locked, hud/lock |
| 🚩 | gildia, znacznik, flaga | ▲ | guild, mapa/mark_flag |
| 🌐 | ogłoszenie z innego serwera | (usunięte) | ramka ogłoszenia (klucz `…Global`) |
| 👥 | grupa, razem | ∴ | party, **cue_together** (nowy) |
| 🐎 | wierzchowiec | » | mount |
| 🐺 🐾 🐉 | bestia, zwierzę, smok | ◆ ∵ Ω | crest_beast / crest_animal / crest_dragon |
| 📜 📖 📋 | zwój, księga, tablica | ≡ § □ | **scroll**, **book**, **notice** (nowe) |
| 🔍 | szukaj | ⊙ | **search** (nowy) |
| 🎁 | prezent | ▣ | **gift** (nowy) |
| 🎲 | losuj | ⁂ | **dice** (nowy) |
| 🗑 | kosz | × | **trash** (nowy) |
| 🔥 | seria dni | ▲ | **streak** (nowy) |
| 🧊 | zamrożenie EXP | ✽ | **freeze** (nowy) |
| 🏳 | poddaj się | □ | **surrender** (nowy) |
| 🥇🥈🥉 🎖 | medale, tytuł | ①②③ ★ | **medal_1–3**, **title** (nowe) |
| 📅 ⏳ ⌛ | data, odliczanie | ■ ∞ | **calendar** (nowy), st_wait |
| 🏃 | uciekaj (komenda bossa) | » | **cue_run** (nowy) |
| 🎣 🐟 | wędka, ryby | ≈ | **fishing** (nowy), mapa/map_fishing |
| 🌿 | zioła | ♧ | mapa/map_herb |
| 💰 💎 ⚡ | złoto, lepszy łup, szybki EXP | ◉ ◇ ※ | profile/profile_* |
| 🏦 🏹 🏰 | bank, Łowczy, gildia | ¤ ↗ ▲ | mapa/service_* |
| NPC (🍺 🌾 🪓 🌲 🕯 🏮 🐝 🛶 🐂 🎗 📯 🦴 …) | znak nad NPC | ♪ ♧ ⊥ ♤ ◊ ◊ ※ ≈ Ω ∞ ♪ ∽ | (brak; mapa ma obrazki usług) |
| emotki (👍 👎 😂 👏 💃 …) | zapas ikony emotki | ↑ ↓ ◆ ◆ ♪ … | kosmetyki/emote_* (koło emotek rysuje obrazek) |

## Miejsca (plik · znaki poziomu 1 (liczba) · co pokazuje · decyzja)
| Plik | Znaki | Co pokazuje | Decyzja |
|---|---|---|---|
| `client/Controllers/ChatController.luau` | 👥 (1) | zakładka czatu Robloxa „Grupa” | glif ∴ |
| `client/Controllers/FinderController.luau` | 👥 (2) | ikona dymka zaproszenia (Prompt) | glif ∴ |
| `client/Controllers/ScreenController.luau` | ✋🌙🏆🐎👑👥🚩 (7) | zapas kafli menu (pod obrazkami menu/hudicons) | glify ▲ ∴ ★ ◐ » ❖ ♪; emotki dostały obrazek hudicons/emotes |
| `client/Controllers/SocialController.luau` | 🚩 (1) | ikona zaproszenia do grupy znajomego | glif ▲ |
| `client/UI/Components/Announcement.luau` | 🌐 (2) | 🌐 na początku ogłoszeń z innego serwera | usunięte; „inny serwer” z klucza (`crossServer`), LEADS = { ❖ } |
| `client/UI/Components/CurrencyIcon.luau` | 🏆 (1) | zapas waluty „trofeum” | glif ★ |
| `client/UI/Components/FoldRow.luau` | 🔒 (1) | zapas kłódki (obrazek st_locked) | glif ■ |
| `client/UI/Components/ItemSlot.luau` | 🔒 (1) | zapas kłódki przedmiotu (obrazek hud/lock) | glif ■ |
| `client/UI/Components/LookPicker.luau` | 🔒 (1) | kłódka nieposiadanego wyglądu | glif ■ |
| `client/UI/Components/PvpDot.luau` | 🔒🛡 (2) | zapas kłódki i tarczy (obrazki hud) | glify ■ ⬢ |
| `client/UI/Components/QuestRewards.luau` | 🐎🛡 (2) | chip wierzchowca, zapas slotu tarczy | glify » ⬢ |
| `client/UI/Components/Select.luau` | 🔍 (1) | podpowiedź pola szukania | glif ⊙ |
| `client/UI/LevelUpCard.luau` | 🎁 (2) | chip prezentu na karcie awansu | obrazek **gift** (nowy) + glif ▣; chipy odblokowań z obrazkiem (`Unlocks.art`) |
| `client/UI/Screens/AchievementsWindow/BestiaryTab.luau` | 🐉🐺🐾👑 (4) | znak rodziny potwora, korona bossa | obrazki crest_* (arkusz 03) + glify ∵ ◆ Ω; boss ❖ |
| `client/UI/Screens/AchievementsWindow/Chronicle.luau` | 🐺 (1) | chip kategorii „bestiariusz” | glif ◆ |
| `client/UI/Screens/AlchemyWindow.luau` | ⌛ (1) | ⌛ przed czasem warzenia | usunięte |
| `client/UI/Screens/ArenaOffer.luau` | 👑 (1) | ikona zaproszenia do turnieju | glif ★ |
| `client/UI/Screens/ArenaWindow/RewardChips.luau` | 🎖🥇🥈🥉 (4) | medale miejsc, chip tytułu | obrazki **medal_1–3**, **title** (nowe) + glify ①②③ ★ |
| `client/UI/Screens/ArenaWindow/Tourney.luau` | ⏳📅 (2) | 📅 / ⏳ przed datą i odliczaniem | obrazki **calendar** (nowy), st_wait + glify ■ ∞ |
| `client/UI/Screens/ArenaWindow/init.luau` | 👥 (1) | 👥 przed trybem 3 na 3 | obrazki party / arena przed nazwą trybu |
| `client/UI/Screens/BackpackPanel.luau` | 📜🔒🗑 (4) | przyciski: dziennik łupu, kłódka, kosz; kłódka kolejnego plecaka | obrazki **scroll**, st_locked, **trash** (nowe) + glify ≡ ■ × |
| `client/UI/Screens/BlacksmithWindow/Reroll.luau` | 🔒 (1) | kłódka linii bonusu | glif ■ |
| `client/UI/Screens/BlacksmithWindow/Transmog.luau` | 👑🔒 (2) | wygląd z bossa, kłódka | glify ❖ ■ |
| `client/UI/Screens/CharacterSelect/Creator.luau` | 🎲 (1) | przycisk losowania imienia | obrazek **dice** (nowy) + glif ⁂ |
| `client/UI/Screens/CharacterSelect/SlotCard.luau` | 🔒 (1) | zamknięty slot postaci | glif ■ |
| `client/UI/Screens/CharacterWindow/Equipment.luau` | 🔒🛡 (2) | liczba pancerza, kłódka | glify ⬢ ■ |
| `client/UI/Screens/DepositWindow.luau` | 🔒 (2) | kłódka slotu, przycisk ulepszenia | glif ■ |
| `client/UI/Screens/ExpFreezeWindow.luau` | ⌛🧊 (2) | ikony kart zamrożenia EXP | obrazek **freeze** (nowy) + glify ✽ ∞ |
| `client/UI/Screens/FishingGame.luau` | ❗ (1) | ❗ przed „Bierze!” | usunięte |
| `client/UI/Screens/GuildWindow/Members.luau` | 👑 (1) | korona lidera | glif ★ |
| `client/UI/Screens/GuildWindow/Road.luau` | ⏳ (1) | nagroda „dłuższa uczta” | glif ∞ |
| `client/UI/Screens/GuildWindow/init.luau` | ⚡🏰👥 (3) | ikony zakładek gildii | glify ▲ ∴ ※ |
| `client/UI/Screens/Hud/ArenaPanel.luau` | 🏳 (1) | 🏳 poddanie walki | obrazek **surrender** (nowy) + glif □ |
| `client/UI/Screens/Hud/BackpackSlots.luau` | 🎒 (1) | zapas ikony plecaka | glif □ |
| `client/UI/Screens/Hud/ChatDock.luau` | 🔍 (1) | przycisk „pokazane przedmioty” (dotyk) | obrazek **search** (nowy) + glif ⊙ |
| `client/UI/Screens/Hud/DailyPanel.luau` | 📜 (1) | 📜 w nagłówku zleceń dnia | usunięte (medalion kolumny) |
| `client/UI/Screens/Hud/LongBuffs.luau` | 💧 (1) | olej na broni | glif ◊ |
| `client/UI/Screens/Hud/MenuBelt.luau` | 🔒 (1) | zapas kłódki belki menu | glif ■ |
| `client/UI/Screens/Hud/Minimap.luau` | 🌿👑🚩 (4) | krzaki ziół, kurhan bossa, znaczniki | glify ♧ ◈ ▲ (obrazki mapy bez zmian) |
| `client/UI/Screens/Hud/MountButton.luau` | 🐎 (1) | zapas przycisku wierzchowca | glif » |
| `client/UI/Screens/Hud/PvpToggle.luau` | 🛡 (1) | tarcza nowicjusza | glif ⬢ |
| `client/UI/Screens/Hud/RestMark.luau` | 🌙 (1) | 🌙 odpoczynek przy portrecie | obrazki attack / **rest** (nowy) + glif ◐ |
| `client/UI/Screens/Hud/TimerPanel.luau` | 👑 (1) | 👑 przed bossem świata | usunięte (medalion) |
| `client/UI/Screens/Hud/WaitingRow.luau` | 🌙 (1) | zapas przycisku Krwawego Księżyca | glif ◐ |
| `client/UI/Screens/Hud/WorldBossPanel.luau` | 👑 (1) | 👑 w nagłówku bossa | usunięte (medalion) |
| `client/UI/Screens/LoginReward.luau` | 🔥 (1) | 🔥 seria dni | obrazek **streak** (nowy) + glif ▲ |
| `client/UI/Screens/MountWindow.luau` | 🐎 (1) | kafel wierzchowca | obrazek hudicons/mount + glif » |
| `client/UI/Screens/PartyWindow.luau` | 👑 (1) | korona lidera | glif ★ |
| `client/UI/Screens/PremiumShop/Cosmetics.luau` | 👑 (1) | zapas karty garderoby | glif ❖ |
| `client/UI/Screens/PremiumShop/Items.luau` | 📜 (1) | zapas karty przedmiotu | glif ≡ |
| `client/UI/Screens/PremiumShop/Mounts.luau` | 🐎 (1) | karta wierzchowca | obrazek hudicons/mount + glif » |
| `client/UI/Screens/QuestBoard.luau` | ⚡🌿🐟🐾👑 (6) | znaki rodzajów ogłoszeń | glify ∵ ❖ ※ ♧ ≈ |
| `client/UI/Screens/QuestJournal.luau` | 📋📖📜 (3) | zakładki dziennika na telefonie | obrazki **book**, **notice**, **scroll** (nowe) + glify § □ ≡ |
| `client/UI/Screens/SeasonPass.luau` | 🔒 (1) | kłódka pola premium | glif ■ |
| `client/UI/Screens/StonePicker.luau` | 📍 (1) | 📍 „Tutaj” | usunięte |
| `client/UI/Screens/Wardrobe.luau` | 🔒 (1) | zamknięty slot stroju | glif ■ |
| `client/UI/Screens/WardrobeTransmog.luau` | 👑 (1) | wygląd z bossa | glif ❖ |
| `client/UI/Screens/WorldMap/Cards.luau` | ⌛❗🌿🏦🏹🚩 (8) | usługi NPC, zioła, znaczniki | glify ¤ ▲ ! ↗ ∞ ♧ (obrazki mapy bez zmian) |
| `client/UI/Screens/WorldMap/CreatureCards.luau` | 👑 (2) | karta bossa świata | glif ◈ |
| `client/UI/Screens/WorldMap/Overlay.luau` | 👑🚩 (3) | kurhan bossa, znaczniki | glify ◈ ▲ |
| `client/UI/Screens/WorldMap/Panels.luau` | 👑 (1) | boss na liście map | glif ◈ |
| `client/UI/Screens/WorldMap/Search.luau` | 🐺👑🗺 (3) | rodzaje wyników | glify □ ◆ ◈ |
| `client/UI/Screens/WorldMap/init.luau` | 🚩 (2) | przycisk trybu znaczników | glif ▲ |
| `shared/Data/AreaProfiles.luau` | ⚡💎💰 (3) | ikona profilu expowiska (RichText) | glify ※ ◇ ◉ |
| `shared/Data/Cosmetics.luau` | ⚡✊✋❔🌙🌿🎉🎶🏮🐈🐉🐎🐕🐸🐺👀👍👎👏👑💃💤💪🔥🕺😂😢🙆🛡🤦🤷🦉🦊🧘🪑 (97) | zapas ikony kosmetyku (garderoba, sklep, koło emotek) | glify z tabeli niżej; koło emotek rysuje obrazek kosmetyku (`UiArt.cosmetic`) |
| `shared/Data/Emotes.luau` | ✨🌙🐺👏💤💧💨💪😂 (10) | cząsteczki emotek w świecie (😂 👏 💤 …) | **zostaje**: efekt emotki nad postacią, nie ikona HUD (do decyzji właściciela) |
| `shared/Data/GuildBanners.luau` | 🌙🐎👑🚩🛡 (5) | herb gildii (nad graczem, okno) | glify ▲ ⬢ ◐ » ❖ |
| `shared/Data/GuildSkills.luau` | 💰🚩 (3) | ikony umiejętności gildii (zapas obrazków gildia/*) | glify ◉ ▲ |
| `shared/Data/Items/Bases.luau` | ✋📖🗡🛡🥋 (5) | zapas glifu przedmiotu (przed atlasem) | glify ▣ □ ↗ ⬢ § |
| `shared/Data/Items/Consumables.luau` | 🍪🎣🏠💧📜🦴🧭 (16) | zapas glifu przedmiotu, lista mikstur | glify △ ⊕ ≡ ≈ ● ∽ ◊ |
| `shared/Data/Items/Materials.luau` | 🌿 (6) | zapas glifu ziół | glif ♧ |
| `shared/Data/Items/Uniques.luau` | 🛡🥋 (6) | zapas glifu unikatów | glify ▣ ⬢ |
| `shared/Data/Localization/en.luau` | ⚡🌐🌙👑👝👥💬🔒 (29) | teksty ogłoszeń, HUD, sezonu | usunięte (słowa zostają); patrz niżej |
| `shared/Data/Localization/pl.luau` | ⚡🌐🌙👑👝👥💬🔒 (29) | teksty ogłoszeń, HUD, sezonu | usunięte (słowa zostają); patrz niżej |
| `shared/Data/MapMarks.luau` | 💰🚩 (2) | znaczniki gracza na mapie | glify ▲ ◉ (obrazki mapa/mark_*) |
| `shared/Data/Npcs.luau` | ⌛🌙🌲🌾🌿🍺🎗🎣🏆🏦🏮🏹🐂🐎🐝🐟🐾💧📖📜📯🕯🚩🛡🛶🦴🪓 (40) | znak usługi nad NPC i na mapie | glify z tabeli niżej |
| `shared/Data/Products.luau` | ✋👑 (2) | zapas ikon przepustek | glify □ ❖ (obrazki sklep/*) |
| `shared/Data/WorldBoss.luau` | 🌨🌬💥🧊 (4) | ikony ataków bossa świata (karta) | glify ✽ ≈ ※ |
| `shared/Data/WorldEvents.luau` | 👑 (1) | znak wydarzenia czempiona | glif ❖ |
| `shared/Logic/DamageText.luau` | 🛡 (1) | „(🛡120)” przy liczbie obrażeń | glif ⬢ |
| `shared/Logic/EventCalendar.luau` | 🌙🏆💀💰 (4) | znaki wydarzeń w panelu czasu | glify ❖ ◐ ★ ◉ |
| `shared/Logic/MapMarkers.luau` | 👑🚩 (2) | symbole mapy (zapas obrazków) | glify ◈ ▲ |
| `shared/Logic/Nameplate.luau` | 👑 (1) | znak bossa przed nazwą | ❖ (Elita ★, Elita II ★★) |
| `shared/Logic/Social.luau` | 👤🚩 (2) | menu gracza: grupa, profil | glify ▲ ○ |
| `shared/Logic/TelegraphCue.luau` | 🏃👥🛡 (4) | symbol komendy bossa (pasek rzucania) | glify » ⬢ ∴ + obrazki **cue_run**, **cue_together**, sk_shield na pasku |
| `shared/Logic/Unlocks.luau` | 🎣🏰🐎👑🚩 (5) | chipy odblokowań (karta awansu, pasek EXP) | glify ▲ » ❖ ≈ + pole `art` (guild, mount, crown, **fishing**) |

### Locale (pl i en, 61 kluczy)
Usunięte znaki przed tekstem ogłoszeń (`loot.announce*`, `announce.*`, `arena.*`, `bloodmoon.*`, `event.*`,
`tourney.*`, `bounty.*`, `hud.worldboss.*`, `transmog.unlockedBoss`, `guild.chat.button`, `combat.evade`,
`leaderboard.*`). Gdzie znak był całą treścią: `boss.crowd` „Graczy: {n}”, `loot.count` „×{n}”,
`cast.interruptible` „※ {name}”, `combat.evade` „« Wraca”, `season.*premium*` „Premium (zamknięte)”, `skills.tree2.fromLevel`
„Od {level}. poziomu”, `tourney.championBig` „Nowy Czempion”.

## Nie ruszane (świadomie)
- Okno umiejętności K (`SkillsWindow`, `TreeTab`, węzły, `Data/Paths/*`, `Data/Skills/*`, `Data/SkillPools/*`,
  atlas `ui_skills_04+`, kafle paska): inny wątek.
- `ui_hudicons_01/02/03.png`: bez zmian (03 zamrożony w `build_hud_r02.py`, czeka na wgranie).
- `Data/Emotes` (cząsteczki 😂 👏 💤 nad postacią): efekt świata, nie ikona; do decyzji właściciela.
- Poziom 2 w danych i UI (⚔ ⚒ ☠ ⚖ ❄ ☀ ♥ ✉ ⚠ ⚗ ✏ ♨, ~540 w kodzie poza Locale, z czego ~200 w skillach): następny krok
  (obrazki usług mapy i hudicons już są dla większości; reszta przez nowe ikony).

## Nowe ikony (arkusz `ui_hudicons_04.png`, 20)
crown, rest, search, streak, dice, gift, scroll, trash, book, notice, calendar, medal_1, medal_2, medal_3, title,
surrender, freeze, cue_run, cue_together, fishing. Źródło: `art/zespol/hud/ikony/gen_ikony.py` (styl A), arkusz
`tools/icons/build_hud_r02.py --keep-uploaded`, import `tools/icons/import_ui.py --hud`. Arkusz kontrolny:
`art/zespol/hud/_wgranie/R02/kontrola/hudicons_04_kontrola.png`. Do czasu wgrania (id = "") gra pokazuje glify.

## Runda 2026-12-24 (mapa, skille, dane)
Znaki zapasowe w danych (`Data/Npcs`, `Skills`, `SkillPools`, `Paths`, `Cosmetics`, `Items`, `MapMarks`, `WorldEvents`,
`WorldBoss`, `Classes`) widać tylko, gdy obrazek się nie wczytał. 515 podmian według jednej tabeli:

⚔⇔ · ⚒🔨┳ · 🪓⊥ · ⛏⌒ · ☘🌿🍃♧ · 🌲♣♤ · ♥❤❣💔♡ · ⚕♡ (w `Items` ∫) · ☀⊙ · ❄✳✴💥💫✽ · 🌀🌪∮ · 🔄⇄ · ☄↘ ·
🔥♨🚩🎌▲ · ⚡🌩⛈※ · ☔☂∷ · ☁🌫🌬〰〜 · ♒🌊≈ · 💧🩸⚗🕯◊ · ♦◆ · ☠💀⚰∅ · ⚱▽ · ☣👁💰◉ · 🐍∽ · ☝☞ · ☺♟○ · ⚓∪ ·
⚖± (NPC $) · ⚙⊕ · ⚜👑❖ · ⚠❗! · ⌛∞ · ⏩» · ↩⤶ · ↪⇨ · ⛑∩ · ⛸∟ · ⛓〓 · ⛰🗿△ · ⛺∧ · ✂≫ · ✉≡ · ✊▣ · ✋□ · ✖× ·
✏¶ · 🎖★ · 🎯◎ · 🎲⁂ · 🎵📣📯🗣♪ · 🏰∏ · 🐺◆ · 🐾∵ · 🔵● · 🗝¬ · 🗡↗ · 🛡⬢ · 🤝∴ · 🦅∨ · 🧱▩ · 🌙◐ (ostatni znak = nowy)

Test `tests/noemoji.spec.luau`: reguła 2 (klient) odrzuca teraz każdy znak, który Roblox rysuje kolorową czcionką
(także ⚔ ⚒ ☠ ⚖ ❄), bez wyjątków. Zostaje tekstem: strzałki na krawędzi minimapy, ★/★★ Elit, ●○ rangi, ✓ ×.
