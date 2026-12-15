# Discord Vaelthorn: załącznik do planu (promo-R01, v2)

Załącznik do `DISCORD-PLAN.md`. Tu są szczegóły dla wykonawcy i teksty do wklejenia (po angielsku). Właściciel
nie musi tego czytać: przy zakładaniu serwera instrukcja w planie odsyła do konkretnych punktów (Z3, Z5 itd.).

---

## Z1. Fakty, które wpływają na plan (sprawdzone 2026-12-15)

- **Discord wymaga min. 13 lat** (w niektórych krajach więcej). Od 2026 Discord ma ustawienia „teen-by-default”:
  niezweryfikowani użytkownicy mają rozmyte treści wrażliwe, wiadomości od nieznajomych w osobnej skrzynce, kanały
  z oznaczeniem wiekowym są dla nich zamknięte, mówić na Stage mogą tylko potwierdzeni dorośli. Wniosek: **żadnych
  kanałów 18+**, eventy głosowe na zwykłym kanale głosowym, nie na Stage.
- **Roblox, linki w grze:** w poście na DevForum z 18.11.2025 Roblox zapowiedział na początek 2026 zakaz pokazywania
  linków i nazw kont społecznościowych w grach. Linki zostają w profilu, na stronie gry (Social Links) i w Communities
  (grupie) i widzą je tylko osoby 13+ po sprawdzeniu wieku. Dozwolony przykład z FAQ tego posta: *"Check out our
  social media links on our game's page"*; niedozwolony: *"Join our Discord discord.gg/…"*. Źródło pierwotne:
  DevForum (lista źródeł).
- **Community Server** wymaga zweryfikowanego e-maila, filtra mediów, kanału z regułami i prywatnego kanału na
  komunikaty Discorda. Daje kanał ogłoszeń do obserwowania, Onboarding, Server Insights.
- **Onboarding** wymaga min. 7 kanałów domyślnych, z czego min. 5 z prawem pisania dla @everyone. Wariant A to spełnia.
- **Server Guide**: powitanie, 3–5 zadań dla nowej osoby, strony zasobów z kanałów tylko do odczytu.
- **AutoMod**: gotowe listy słów, własne słowa do 1000 haseł na regułę (z `*` jako symbolem wieloznacznym),
  blokada słów w nazwach profili, filtr spamu, limit wzmianek, akcje: blokuj, alarm na kanał, timeout.
- **Forum**: do 20 tagów, można wymagać tagu, ustawić wytyczne posta i domyślną reakcję.
- **Discord Social SDK dla gier Roblox**: Discord ogłosił 28.05.2026 oficjalne integracje dla m.in. Steal a Brainrot,
  Grow a Garden i Brookhaven RP (blog Discorda + FAQ w Discord Support). Funkcje zależnie od twórcy: rola Verified
  po autoryzacji gry (odblokowuje kanały), Rich Presence z nazwą gry, zaproszenia do gry w DM, crossbany (ban w grze
  może dać ban na serwerze, w jedną stronę). Dostępne „tylko na oficjalnych serwerach wybranych gier Roblox”;
  innym twórcom Discord daje formularz kontaktowy. Wymagania (np. minimalne DAU): **niepotwierdzone**, strona ich
  nie podaje.
- **Bloxlink, wiązania (binds)**: dokumentacja wymienia Rank, Group, Group Role, Asset, Gamepass i Badge. **Subskrypcji
  Roblox (Experience Subscriptions) nie ma na liście.** VIP w Vaelthorn to subskrypcja (`src/shared/Data/Products.luau`,
  `SUBSCRIPTIONS`: `vip`, `EXP-…`; dawny game pass `vip` jest wyłączony). Wniosek: **brak roli VIP na start**.
- **Kod DISCORD poza Discordem:** w planie premiery (`promo/PREMIERA-WSZYSTKO.md`, §7.1) kod DISCORD jest w ogłoszeniu
  grupy Roblox („Group code: DISCORD”). Dlatego Discord dostaje później własne kody przy progach (Z9).

---

## Z2. Warianty B i C oraz progi

**Wariant B „Średni” (ok. 16 publicznych).** A plus: `#help` (forum pytań, tagi Classes/Quests/Items/Mobile),
`#guilds` (forum: jedna gildia = jeden post), `#fan-art`, `#creators` (dla roli Content Creator), `#off-topic`,
głosowe `Party 2` i `Town Hall`. Dobry przy 1000–5000 osób albo gdy w A spełnią się progi.

**Wariant C „Pełny” (ok. 30 kanałów).** B plus: kanały klas (`#warrior`, `#mage`, `#hunter`, `#cleric`), `#pvp-arena`,
`#fishing`, `#trading`, `#memes`, `#polls`, `#leaderboard` (wymaga bota z danymi z gry), osobno `#patch-notes`
i `#sneak-peeks`, `#faq`, kategoria POLSKI z 3 kanałami, 4+ głosowe, 3 kanały staff. Tak wyglądają duże serwery
gier Roblox. **Nie na premierę**: solo dev nie utrzyma ruchu ani porządku w 30 kanałach.

**Progi: kiedy dodać kanał z B** (sprawdzać w piątek przy Weekly Chronicle):

| Dodaj | Gdy |
|---|---|
| `#help` (forum) | to samo pytanie pada w `#general` 3+ razy dziennie przez tydzień |
| `#guilds` (forum) | 5+ postów rekrutacji gildii tygodniowo w `#lfg` |
| `#fan-art` | 10+ prac rysowanych tygodniowo w `#media` |
| `#off-topic` | moderator 3+ razy dziennie prosi o trzymanie się tematu |
| `Party 2` | `Party` zajęty 3+ wieczory w tygodniu |
| `#creators` + rola Content Creator | 3+ osoby regularnie wrzucają filmy o grze |
| ostrzejszy slowmode / moderator nr 3 | serwer przekracza 1000 osób |

---

## Z3. Uprawnienia (wariant A)

@everyone na poziomie serwera: **View Channels, Send Messages, Send Messages in Threads, Read Message History,
Add Reactions, Use External Emoji, Attach Files, Embed Links, Use Application Commands, Create Polls, Connect, Speak**.
Wyłączone: Mention @everyone/@here/All Roles, Create Invite (zostaje tylko oficjalny link), Video, Use Soundboard,
Create Public/Private Threads (posty w forach działają same), Send Voice Messages.

| Kanał | Nadpisania |
|---|---|
| `#rules`, `#codes` | @everyone: Send Messages ✗, Add Reactions ✗ |
| `#announcements` | @everyone: Send Messages ✗, Send Messages in Threads ✓, Add Reactions ✓ |
| `#general` | slowmode 5 s |
| `#lfg` | slowmode 30 s, Attach Files ✗ |
| `#media` | slowmode 30 s |
| `#polski` | @everyone: View ✗; Polski: View ✓ |
| `#bug-reports`, `#suggestions` | Require tag ✓, slowmode postów 10 min, w wątkach 5 s |
| `Party`, `Boss Raid` | @everyone: Connect ✗; Linked: Connect ✓, Speak ✓; Video ✗ dla wszystkich |
| `#mod-log`, `#team` | @everyone: View ✗; Developer, Moderator ✓; `#team` także Tester ✓ |

Serwer: powiadomienia domyślne **Only @mentions**, weryfikacja **Medium**, filtr mediów **wszyscy członkowie**,
**wymagaj 2FA dla akcji moderatorskich**.

---

## Z4. Role (kolejność od góry)

| Rola | Kolor | Jak dostaje | Uprawnienia |
|---|---|---|---|
| Developer | `#D9B45A`, osobno na liście | właściciel | Administrator |
| Moderator | `#E05A4F`, osobno na liście | ręcznie, od D14 | Timeout Members, Manage Messages, Manage Threads, Kick Members, View Audit Log, widzi STAFF. Bez Ban i Manage Roles na start; pełnoletni, zaufani, 2FA |
| Bloxlink | rola bota | automatycznie | Manage Roles, Manage Nicknames; musi stać nad Linked |
| Tester | `#9B7BFF` | ręcznie (soft launch T-10) | widzi `#team` |
| Warrior / Mage / Hunter / Cleric | `#B5703A` / `#5B8DEF` / `#5DAE6B` / `#EDE6D6` | Onboarding, pytanie 1 | brak (kosmetyczne, ping tylko danej klasy przy zmianach balansu) |
| Linked | bez koloru | Bloxlink po połączeniu konta Roblox | Connect na głosowych |
| Polski | bez koloru | Onboarding, pytanie 3 | widzi `#polski` |
| Updates / Events / Codes | bez koloru | Onboarding, pytanie 2 | brak; „Allow anyone to @mention” ✗ |
| Champion (tymczasowa) | dowolny | ręcznie, na tydzień, zwycięzca konkursu | brak |

**Bez roli VIP na start** (Z1: Bloxlink nie wiąże subskrypcji). Do rozważenia później, jeśli pojawi się oficjalne
wiązanie (np. przez Discord Social SDK albo Linked Roles). Żadnych płatnych kanałów. Na później (wariant B):
Content Creator `#FF6FB5`, Legend (z odznaki za poziom 100, jeśli gra ją dostanie).

---

## Z5. Teksty do wklejenia (EN)

### Z5.1 `#rules`
```
**Vaelthorn Rules**
1. Be kind. No harassment, hate speech, slurs or bullying.
2. Keep it clean. No NSFW, gore or shocking content, including in names and avatars.
3. Stay safe. Don't ask for or share personal info (age, address, photos, socials). Don't move people to DMs.
   Staff will never DM you first or ask for your password.
4. No scams. No "free Robux", account selling, real-money trading or suspicious links.
5. No spam or self-promo. No DM advertising, no other server invites.
6. No cheats or exploits. Found one? Report it in #bug-reports, don't share it.
7. English in all channels except #polski. Keep channels on topic.
8. Follow Discord's Terms of Service and Community Guidelines, and Roblox Community Standards.
   You must be 13+ to use Discord. Moderators have the final word.

Something wrong? Use "Report Message" or ping @Moderator.
```

### Z5.2 `#codes` (przypięte, edytowane przy nowym kodzie)
```
**Active codes** 🎁
Enter in game: Options → Codes

`DISCORD`: 300 gold, Blessing of Fortune, 5 potions
`VAELTHORN`: 500 gold, 10 HP potions, 5 mana potions
`WELCOME`: 300 gold, 5 potions

New codes drop here first. Get pinged: Channels & Roles → New codes.
```

### Z5.3 Server Guide
Welcome sign:
```
Welcome to Vaelthorn, traveller. A frozen kingdom, four classes and bosses that need a party. Grab your free code,
find a group and tell us what breaks. The dev reads everything.
```
To-dos: *Read the rules* → `#rules` · *Claim your free reward: code DISCORD* → `#codes` · *Say hi and tell us your
class* → `#general` · *Find a party for the World Boss* → `#lfg`.

### Z5.4 Pierwsze ogłoszenie (dzień premiery)
```
@everyone **Vaelthorn is live!** ⚔️
A fantasy MMORPG on Roblox: 4 classes, 140+ skills, dungeon bosses, and World Bosses
that need a party of four.

🎁 Code **DISCORD** → Options → Codes for 300 gold, a Blessing of Fortune and 5 potions.
▶️ Play: <link do gry>
🐞 Bugs go to #bug-reports. Every fixed report gets credited in the patch notes.

See you in Frostpeak.
```

### Z5.5 Weekly Chronicle (szablon, piątek)
```
**Weekly Chronicle #N** 📜
**Patch:** 3 bullet points max, credit bug reporters by name.
**Arena ranking:** 🥇 name · 🥈 name · 🥉 name
**Clip of the Week:** by @user (on our TikTok this Sunday!)
**Next raid:** World Boss raid night <date>, see Events at the top of the channel list.
**Your idea we're building:** link to top suggestion.
```

### Z5.6 Opis serwera
Nazwa **Vaelthorn**. Opis: *Official server of Vaelthorn, a fantasy MMORPG on Roblox by Runehearth Studio. Codes,
events, party finder.* Ikona `promo/logo/final/awatar_1080.png`, baner `promo/logo/final/discord_baner_960x540.png`.

---

## Z6. Fora: wytyczne i tagi

`#bug-reports`, Post Guidelines:
```
One bug per post. Title = what went wrong.
1. What happened? 2. What did you expect? 3. Steps to reproduce
4. Device: PC / phone / tablet 5. Screenshot or clip if you can
Exploits: report here, don't share how to use them publicly.
```
Tagi: Combat, Skills, Quests, Items & Upgrades, Mounts & Pets, UI, Mobile, Performance, Other.
Status (tylko zespół): Confirmed, Fixed, Duplicate, Can't reproduce. Reakcja 👀. Sortowanie: Recent Activity.

`#suggestions`, Post Guidelines:
```
One idea per post. Say what you want and why it would make the game more fun.
Search first: if it exists, add 👍 instead of a new post.
```
Tagi: Classes, Bosses & Dungeons, Items & Cosmetics, Mounts & Pets, PvP, Quality of Life, Other.
Status: Under Review, Planned, Added, Not Planned. Reakcja 👍. Sortowanie: Creation Date.

---

## Z7. AutoMod (Server Settings → Safety Setup → AutoMod)

Alarmy wszystkich reguł → `#mod-log`. Wyjątki: Developer, Moderator.

| # | Reguła | Ustawienie | Akcja |
|---|---|---|---|
| 1 | Block Mention Spam | 5 unikalnych wzmianek, ochrona przed raidem wzmiankami | blokuj + timeout 10 min + alarm |
| 2 | Block Suspected Spam | włączona | blokuj + alarm |
| 3 | Commonly Flagged Words | wszystkie 3 listy | blokuj + alarm |
| 4 | Custom: Scams & invites | `free robux*`, `*robux generator*`, `robux gen*`, `free nitro*`, `*nitro gift*`, `discord.gg/*`, `discord.com/invite*`, `*.gift`, `steamcommunity*`, `*account for sale*`, `selling account*` (zaproszenie Vaelthorn na liście dozwolonych) | blokuj + alarm, komunikat *"Links and invites like this aren't allowed here."* |
| 5 | Custom: Child safety watch | `how old are you`, `how old r u`, `asl`, `a/s/l`, `what's your snap*`, `whats ur snap*`, `add me on snap*`, `send pic*`, `send a pic*`, `*your address*`, `dm me*`, `*come to dm*` | **tylko alarm**; `send pic*` blokuj + alarm. Moderator ocenia kontekst |
| 6 | Block Words in Member Profile Names | `*admin*`, `*moderator*`, `*vaelthorn staff*`, `*runehearth*`, `*roblox staff*` + lista obelg | blokuj nick |

`asl` i `a/s/l` bez gwiazdek, żeby nie łapać słów typu „castle”, „hassle”. Dodatkowo: alerty aktywności (raid, spam
DM). W razie raidu: **Security Actions → Pause Invites** i **Pause DMs** na 24 h. Polskie wulgaryzmy dopisać do
reguły 3/4 po pierwszym tygodniu.

---

## Z8. Boty (na start 1)

1. **Bloxlink** (podstawowa wersja darmowa): `/verify` łączy konto Roblox, rola **Linked**, nick = nazwa z Roblox.
   Bez wiązania VIP (Z1). Jeśli w panelu jest opcja natywnych Linked Roles Discorda, można ją włączyć zamiast komendy.
2. **Bez drugiego bota.** Bez MEE6 / Carl-bota / poziomów (zachęcają do spamu); powitania, role, eventy i ankiety
   Discord ma wbudowane.

**Później: Discord Social SDK** (Z1). Wymaga kodu w grze i zgody Discorda przez formularz; wymagania niepotwierdzone.
Wrócić do tematu, gdy gra będzie miała stały ruch.

---

## Z9. Powiązanie z grą, stroną gry i filmami

```
TikTok / Shorts ──► „Search VAELTHORN on Roblox” + kod TIKTOK ──► strona gry Roblox
                                                                  │ Social Links: Discord
                                                                  ▼
Discord ◄──────────────────────────────────────────── gracz 13+ po sprawdzeniu wieku (16+ na start)
  │  #media: klipy graczy
  └──► „Clip of the Week” w niedzielnym slocie wariantu na TikToku, z podpisem autora (za jego zgodą)
```

- **Discord linkujemy tylko** w Social Links strony gry i grupy Roblox oraz w opisach filmów YouTube (decyzja 2).
  Nie w bio TikToka, nie w filmach.
- **W grze:** w oknie kodów tekst *"Codes and events: links on our game's page"*, bez nazwy serwera i linku (Z1).
- **Discord → filmy:** Weekly Chronicle linkuje najnowszy film; prośba „like & share” tylko tam.
- **Kody tylko dla Discorda** przy progach 100 / 500 / 1000 członków (propozycja dla działu kodu, decyzja 7).
  Nagrody: kosmetyka albo złoto/mikstury, nigdy przewaga w PvP.
- `#announcements` jako Announcement Channel: serwery fanów i twórców mogą go obserwować.

---

## Z10. Co się zmieniło od starego pakietu (`promo/DISCORD.md`)

| Stary pakiet | Nowy plan | Powód |
|---|---|---|
| 6 kanałów tylko do odczytu | 3: `#rules`, `#announcements`, `#codes` | `#welcome` zastępuje Server Guide, update i eventy idą do ogłoszeń + Scheduled Events |
| `#trading`, `#guild-recruitment`, `#screenshots` | `#media`, gildie w `#lfg` do progu | handel nie jest funkcją gry, gildie na start są małe |
| Kategoria PL z 2 kanałami | 1 kanał `#polski` po wyborze w onboardingu | mniej do pilnowania |
| 3 kanały głosowe | 2: `Party`, `Boss Raid` | pusty głosowy wygląda smutno |
| Brak łączenia z Roblox | Bloxlink, rola `Linked` | mniej alt-kont, głos tylko z połączonym kontem |
| AutoMod: 2 reguły | 6 reguł | scamy i bezpieczeństwo młodych graczy |
| Brak planu treści | rytm tygodnia + plan 14 dni | Discord bez rytmu umiera po 2 tygodniach |

---

## Z11. Ryzyka

| Ryzyko | Odpowiedź |
|---|---|
| Pusty serwer pierwszego dnia | testerzy z soft launchu (T-10) i znajomi, 3 posty startowe, tylko 9 kanałów |
| Raid / spam botów | weryfikacja Medium, AutoMod 1–4, Pause Invites na 24 h |
| Dorosły szuka kontaktu z dzieckiem | reguła 3, AutoMod 5 (alarm), głos tylko z Linked, kamera wyłączona, zespół nie pisze pierwszy na DM, zgłoszenie do Discord Trust & Safety |
| Właściciel nie ma czasu | 1 h/tydz., gotowe paczki tekstów od Claude, moderatorzy od D14 |
| Fala „when update?” | stały piątkowy Chronicle |
| Wycieki exploitów | reguła 6, moderator ukrywa post i taguje Confirmed |

---

## Źródła

- Roblox DevForum, Age checks to access chat, Team Create and links (18.11.2025, aktualizacja 7.01.2026): https://devforum.roblox.com/t/age-checks-to-access-chat-studio-team-create-and-links-on-roblox/4079702
- Discord Blog, Official Discord integrations for Steal a Brainrot, Grow a Garden, Brookhaven RP and more (28.05.2026): https://discord.com/blog/official-discord-integrations-for-steal-a-brainrot-grow-a-garden-brookhaven-rp-and-more
- Discord Support, Discord Social SDK Integration for Roblox Games FAQ: https://support.discord.com/hc/da/articles/40758571676951-Discord-Social-SDK-Integration-for-Roblox-Games-FAQ
- Discord, formularz dla twórców Roblox: https://discord.com/developers/roblox-contact-us
- Bloxlink docs, Binding: https://docs.blox.link/bloxlink/guides/binding
- Bloxlink docs, Asset Bind: https://docs.blox.link/bloxlink/guides/binding/assetbind
- Bloxlink docs, setup: https://docs.blox.link/bloxlink/guides/others/setup
- Roblox Creator Docs, Subscriptions: https://create.roblox.com/docs/en-us/production/monetization/subscriptions.md
- Discord Developers, How to create a community for your game: https://docs.discord.com/developers/game-development/how-to-create-a-community-for-your-game
- Discord Support, Community Onboarding FAQ: https://support.discord.com/hc/en-us/articles/11074987197975
- Discord Support, Server Guide: https://support.discord.com/hc/en-us/articles/13497665141655
- Discord Support, Enabling Community: https://support.discord.com/hc/en-us/articles/360047132851
- Discord Support, AutoMod FAQ: https://support.discord.com/hc/articles/4421269296535
- Discord Support, Server Member Applications / Access: https://support.discord.com/hc/articles/29729107418519
- Discord, Teen-by-default settings globally (2026): https://discord.com/press-releases/discord-launches-teen-by-default-settings-globally
- Roblox Newsroom, age checks (11.2025): https://about.roblox.com/newsroom/2025/11/roblox-requires-age-checks-limits-minor-and-adult-chat
- Pliki projektu: `src/shared/Data/Products.luau` (VIP = subskrypcja), `src/shared/Data/Codes.luau` (nagrody kodów), `promo/PREMIERA-WSZYSTKO.md` §7.1 (kod DISCORD w ogłoszeniu grupy).
