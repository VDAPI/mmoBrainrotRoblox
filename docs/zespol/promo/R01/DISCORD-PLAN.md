# Discord Vaelthorn: plan serwera na premierę (promo-R01, v2)

Autor: specjalista community / Discord, 2026-12-15. Nazwy kanałów są po angielsku, opisy po polsku.
Nic jeszcze nie zostało utworzone. Teksty do wklejenia, AutoMod, uprawnienia, role, warianty B/C i fakty ze źródłami
są w `DISCORD-ZALACZNIK.md` (ten sam folder). Makieta: `makieta_kanaly_1600x900.png` (skrypt `makieta_kanaly.py`).

> **Co musisz wiedzieć**
> 1. **Rekomenduję wariant A „Mały na start”:** 9 kanałów publicznych + 2 ukryte dla zespołu. Lepiej 4 żywe kanały
>    niż 15 pustych; kolejne dodajemy, gdy spełnią się progi (załącznik Z2).
> 2. **Serwer zakładasz T-14 przed premierą** (ok. 60–75 min jednorazowo, razem z Claude, instrukcja w §5).
>    Linkujesz go tylko w Social Links strony gry i grupy Roblox oraz w opisach filmów YouTube.
> 3. **Twój czas: ok. 1 h tygodniowo** (3 krótkie sesje po 10 min, 10 min na wklejenie paczki tekstów, raid co
>    2 tygodnie po 30 min). Teksty na cały tydzień pisze Claude. Od D14 pomagają 1–2 moderatorów.
> 4. **Jeden bot: Bloxlink**, tylko rola Linked (połączone konto Roblox, wymagana do kanałów głosowych).
>    **Bez roli VIP na start:** VIP w grze to subskrypcja Roblox, a dokumentacja Bloxlinka wymienia wiązania game passów i odznak, nie subskrypcji.
> 5. **Nagroda za dołączenie: kod DISCORD** jako zadanie nr 2 w Server Guide. Bezpieczeństwo młodych graczy jest
>    wbudowane: weryfikacja Medium, filtr mediów, AutoMod z alarmem na typowe zwroty groomingu, kamera wyłączona.

---

## 1. Wariant A „Mały na start” (rekomendowany)

| Kategoria | Kanał | Typ | Kto pisze | Cel |
|---|---|---|---|---|
| THE GATE | `#rules` | tekst, tylko odczyt | Developer | Regulamin (wymóg Community) |
| THE GATE | `#announcements` | Announcement | Developer | Premiera, patche, Weekly Chronicle; gracze odpowiadają w wątkach |
| THE GATE | `#codes` | tekst, tylko odczyt | Developer | Aktualne kody, jedna przypięta lista |
| THE TAVERN | `#general` | tekst | wszyscy | Główna rozmowa, ankiety, pytania dnia |
| THE TAVERN | `#lfg` | tekst | wszyscy | Drużyny na lochy, bossów świata (4 graczy), arenę; na start też gildie |
| THE TAVERN | `#media` | tekst | wszyscy | Zrzuty i klipy; źródło „Clip of the Week” |
| THE TAVERN | `#polski` | tekst | rola Polski | Dla graczy z Polski, widoczny po wyborze w onboardingu |
| THE FORGE | `#bug-reports` | Forum | wszyscy | Zgłoszenia błędów z tagami i szablonem |
| THE FORGE | `#suggestions` | Forum | wszyscy | Pomysły, głosowanie 👍 |
| WAR CAMP | `Party` | głosowy | rola Linked | Wspólne granie |
| WAR CAMP | `Boss Raid` | głosowy | rola Linked | Raid na bossa świata z Tobą, co 2 tygodnie |
| STAFF (ukryte) | `#mod-log` | prywatny | Developer, Moderator | Alarmy AutoMod, komunikaty Discorda |
| STAFF (ukryte) | `#team` | prywatny | + Tester | Testy wersji, rozmowa zespołu |

Kanały domyślne w Onboardingu: rules, announcements, codes, general, lfg, media, bug-reports, suggestions
(8, w 5 można pisać: wymóg Discorda spełniony). Nowy gracz widzi cały serwer na jednym ekranie telefonu.
Gdy serwer urośnie, dochodzą kanały z wariantu B według progów (załącznik Z2); wariant C (ok. 30 kanałów) nie na start.

---

## 2. Onboarding (co widzi nowa osoba)

1. Klika link ze strony gry Roblox albo z opisu filmu YouTube → ekran serwera z banerem.
2. **Pytanie 1 (wymagane, jedna odpowiedź): „Choose your class”**: ⚔ Warrior · ✦ Mage · ➶ Hunter · ✚ Cleric.
   Daje rolę klasy (kosmetyczna, kolor nicku).
3. **Pytanie 2 (opcjonalne, wiele odpowiedzi): „What should we ping you for?”**: 🎁 New codes · 🐉 World Boss & events ·
   📜 Updates & patch notes.
4. **Pytanie 3 (opcjonalne): „Do you speak Polish? / Mówisz po polsku?”** → rola Polski i kanał `#polski`.
5. Akceptacja regulaminu.
6. **Server Guide** zamiast kanału #welcome: powitanie i 4 zadania: przeczytaj zasady, **odbierz kod DISCORD**,
   przywitaj się w `#general`, znajdź drużynę w `#lfg`. Teksty: załącznik Z5.3.

Połączenie konta Roblox (`/verify` w Bloxlink) **nie** jest wymagane do pisania, tylko do kanałów głosowych.
Każdy dodatkowy krok przed czatem zabiera część nowych osób.

---

## 3. Rytm tygodnia (Twój budżet: ok. 1 h/tydz.)

| Co | Gdzie | Jak często | Ping | Twój czas |
|---|---|---|---|---|
| Przegląd `#mod-log`, tagi statusu w forach, 2–3 odpowiedzi jako Developer | fora, `#general` | 3 razy w tygodniu (np. pn/śr/pt) | brak | 3 × 10 min |
| Wklejenie paczki od Claude: Weekly Chronicle (piątek), 2 pytania/ankiety, 1 sneak peek | `#announcements`, `#general` | raz w tygodniu, przy sesji piątkowej | @Updates przy Chronicle | 10 min |
| **Raid na bossa świata** (Scheduled Event, 30 min, Hrimvald albo Vaelgrath) | `Boss Raid` + `#lfg` | **co 2 tygodnie**, sobota | @Events (Discord sam przypomina zapisanym) | 30 min co 2 tyg. = 15 min/tydz. |
| Nowy kod, duża aktualizacja | `#codes`, `#announcements` | gdy się zdarzy; @everyone maks. raz w miesiącu | @Codes / @everyone | w ramach sesji |

Razem ok. 55 min tygodniowo: 70 min w tygodniu z raidem, 40 min bez. Zasada: maks. **2 pingi tygodniowo** na osobę.
Clip of the Week wybrany w piątkowym Chronicle idzie na TikToka w niedzielnym slocie wariantu (decyzja 4).

**Claude:** w poniedziałek przygotowuje `discord_tydzien_N.md` (Chronicle, pytania, ankiety, sneak peek ze zrzutem)
i po Twoim wklejeniu listy zgłoszeń robi podsumowanie błędów dla działu kodu. **Moderatorzy (od D14, 1–2 zaufane,
pełnoletnie osoby):** alarmy AutoMod, timeouty, porządek w `#lfg`.

---

## 4. Oś przed premierą i plan pierwszych 14 dni

**Przed premierą (wspólna oś, decyzja 9):**

| Kiedy | Co | Kto |
|---|---|---|
| T-14 | Założenie serwera wg §5, test onboardingu z drugiego konta | Ty + Claude (60–75 min, jednorazowo) |
| T-13 … T-11 | Zaproszenie 5–10 znajomych; Claude pisze 3 pierwsze posty (sneak peek, pytanie o klasę, prośba o zgłaszanie błędów) | Ty wklejasz |
| T-10 | Soft launch: testerzy z Discorda i Reddita dostają rolę Tester i `#team`, zgłoszenia w `#bug-reports` | Ty nadajesz role |
| T-7 | Scheduled Event „Launch day” na serwerze (równolegle zgłoszenie eventu premierowego w Roblox, inny dokument) | Claude tekst, Ty wklejasz |
| T-1 | Claude przygotowuje ogłoszenie premierowe i paczkę na tydzień 1 | Claude |

**Po premierze** (posty są w Twoich sesjach, nie codziennie):

| Dzień | Co | Kanał |
|---|---|---|
| D0 | Ogłoszenie premiery + kod DISCORD (@everyone) | announcements, codes |
| D2 | Ankieta „Which class did you pick?” + sneak peek nowego miasta | general |
| D4 | Pierwsze tagi Fixed i podziękowania; konkurs „First Mythic drop” (zrzut ze słupem światła, do D11) | bug-reports, media |
| D6 (sob.) | **Raid nr 1: Hrimvald raid night**, 30 min | Boss Raid + lfg |
| D7 | Weekly Chronicle #1 (patch, Clip of the Week, termin raidu nr 2) | announcements |
| D9 | Ankieta z 3 najlepszych sugestii „Which one first?” | general |
| D11 | Tekstowe „Ask the Dev” w wątku (15 min) + zwycięzca konkursu | announcements |
| D14 | Weekly Chronicle #2, przegląd progów (Z2), wybór 1–2 moderatorów | announcements, team |
| D20 (sob.) | **Raid nr 2: Vaelgrath dragon raid night** | Boss Raid + lfg |

Od tygodnia 3 obowiązuje stały rytm z §3 (Chronicle w piątki). Nagrody w konkursach: wyróżnienie w Chronicle, klip
na TikToku z podpisem autora (za jego zgodą), rola Champion na tydzień. Bez Robux i bez prawdziwych pieniędzy.

---

## 5. Instrukcja założenia (T-14, krok po kroku, razem z Claude)

Na komputerze w aplikacji Discord (Onboarding ustawia się tylko na desktopie). Czas ok. 60–75 min. Nazwy menu mogą
się lekko różnić.

**A. Serwer (5 min)**
1. Lewy pasek → **„+” (Add a Server)** → **Create My Own** → **For a club or community**.
2. Nazwa `Vaelthorn`, ikona `promo/logo/final/awatar_1080.png` → **Create**.
3. Usuń domyślne kanały, zostaw jeden tekstowy i przemianuj go na `general`.

**B. Role (10 min)**
4. **Server Settings → Roles → Create Role**, w kolejności: Developer, Moderator, Tester, Warrior, Mage, Hunter,
   Cleric, Linked, Polski, Updates, Events, Codes, Champion (kolory: Z4). Developer i Moderator: **Display role
   members separately** ✓. **Nie twórz roli VIP.**
5. Developer → **Permissions → Administrator** ✓, nadaj ją sobie.
6. **@everyone → Permissions** jak w Z3.

**C. Kategorie i kanały (15 min)**
7. Prawy klik na pasku → **Create Category**: `THE GATE`, `THE TAVERN`, `THE FORGE`, `WAR CAMP`, `STAFF`
   (STAFF: **Private Category**, dostęp Developer, Moderator, Tester).
8. „+” przy kategorii → **Create Channel** wg tabeli §1. `announcements` najpierw jako Text; po włączeniu Community:
   Edit Channel → **Announcement Channel** ✓.
9. Każdy kanał → **Edit Channel → Permissions**: nadpisania i slowmode z Z3.
10. Fora → **Tags**, **Post Guidelines**, **Require tags** ✓, **Default Reaction**, **Sort Order** (Z6).

**D. Community i bezpieczeństwo (10 min)**
11. **Server Settings → Enable Community**: weryfikacja e-mail, filtr mediów, Rules channel `#rules`,
    Community Updates `#mod-log` → **Finish Setup**.
12. **Safety Setup**: Verification **Medium**, Explicit Image Filter **all members**, **Require 2FA for moderator
    actions** ✓, alerty aktywności ✓. **Overview**: powiadomienia domyślne **Only @mentions**.
13. **Safety Setup → AutoMod**: 6 reguł z Z7, alarmy do `#mod-log`, wyjątki Developer i Moderator.
14. **Access**: Invite Only + wymagana akceptacja reguł (wklej Z5.1).

**E. Onboarding i Server Guide (15 min)**
15. **Server Settings → Onboarding**: Default Channels (8 z §1) → Questions (3 pytania z §2, pytanie 1 „Make
    Required” ✓, „Ask before a member joins” ✓) → **Server Guide** (Z5.3) → **Enable**.
16. **Preview**, potem wejście z drugiego konta albo telefonu: czy widać kod i 8 kanałów.

**F. Teksty, bot, link (15 min)**
17. Wklej `#rules` (Z5.1) i `#codes` (Z5.2), przypnij.
18. Bloxlink: blox.link → **Invite** → serwer → `/setup` w `#team`: rola Verified = `Linked`, nick = nazwa Roblox.
    **Bez bindów VIP.** Rola Bloxlink nad Linked.
19. Link zaproszenia: prawy klik `#rules` → **Invite People → Edit invite link**: Expire **Never**, Max uses
    **No limit**. Ten jeden link wszędzie.
20. Creator Hub → gra → **Social Links** → Discord → wklej link; to samo w grupie Roblox. W grze tylko tekst
    „Codes and events: links on our game's page” (Roblox od 2026 nie pozwala na linki w grach, Z1).
21. Pierwszy **Scheduled Event**: **Create Event** → Voice: Boss Raid → „Hrimvald raid night” (D6), okładka
    `promo/strona_gry/miniatura_1_bossy.jpg`.

`#announcements` zostaje pusty do dnia premiery.

---

## Źródła

Pełna lista w `DISCORD-ZALACZNIK.md`. Najważniejsze:
- Roblox DevForum, Age checks to access chat, Team Create and links (18.11.2025): https://devforum.roblox.com/t/age-checks-to-access-chat-studio-team-create-and-links-on-roblox/4079702
- Bloxlink docs, Binding (rodzaje wiązań, bez subskrypcji): https://docs.blox.link/bloxlink/guides/binding
- Discord Support, Community Onboarding FAQ: https://support.discord.com/hc/en-us/articles/11074987197975
- Discord Support, Server Guide: https://support.discord.com/hc/en-us/articles/13497665141655
- Discord Support, AutoMod FAQ: https://support.discord.com/hc/articles/4421269296535
- Plik projektu `src/shared/Data/Products.luau` (VIP = Experience Subscription `vip`).
