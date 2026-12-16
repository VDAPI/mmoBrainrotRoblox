# Vaelthorn: zespół agentów i praca w rundach

> Właściciel 2026-12-15: „Zrób duży podział takich subagentów (…) żeby przygotować idealny produkt, a nie byle jaki”.
> Ten plik to jedyne źródło zasad pracy zespołu. Briefy ról leżą w `.claude/agents/*.md` (Claude Code ładuje je jako
> subagentów), strona odbioru w `tools/review/`, karty obszarów i oceny rund w `docs/zespol/<obszar>/`.

## 1. Co zmieniamy i dlaczego

Do tej pory jeden wątek robił cały region albo cały system naraz, sam oceniał efekt i szybko szedł dalej. Wychodziło
dużo rzeczy na „6/10”. Teraz:

1. **Jeden agent = jedna mała rzecz** (chatka, młyn, włócznia v5, panel ekwipunku, dialog Miry). Ma swój brief, swoje
   pliki i swoją historię wersji.
2. **Wersje w rundach.** Każda runda daje nową wersję tylko tych rzeczy, które właściciel ocenił poniżej „Podoba się”.
3. **Dwie bramki jakości.** Najpierw wewnętrzna (krytyk + dyrektor działu, wg rubryki §5), potem właściciel na stronie
   odbioru (suwak + notatka). Do właściciela nie trafia nic, co nie przeszło bramki wewnętrznej.
4. **Oceny uczą zespół.** Notatki właściciela trafiają do konkretnej rzeczy i do wspólnego pliku gustu
   `docs/zespol/GUST.md`, który czyta każdy agent przed pracą.

## 2. Skład zespołu

Wątek, który prowadzi obszar, jest **Producentem**. Dyrektorzy i specjaliści to subagenci, których Producent
uruchamia narzędziem Agent (`subagent_type` = nazwa pliku z `.claude/agents/`). Dyrektor nie robi assetów, tylko
pisze briefy, pilnuje stylu i ocenia. Specjalista robi jedną rzecz na raz.

### Dyrektorzy

| Rola (plik) | Odpowiada za | Pilnuje |
|---|---|---|
| Producent (`producent`) | plan rundy, podział na rzeczy, kolejka Studio, strona odbioru, oceny → następna runda | żeby nic się nie zderzało i żeby właściciel dostał jedną stronę, nie 10 wiadomości |
| Dyrektor artystyczny i animacji (`dyrektor-art`) | styl, paleta, sylwetki, materiały, ruch, VFX, dźwięk | biblia stylu obszaru, rubryka §5, `GUST.md` |
| Dyrektor świata i fabuły (`dyrektor-swiat`) | układ map, kompozycja widoków, ścieżki gracza, NPC, questy, teksty | `docs/SWIAT.md`, `docs/FABULA.md`, czytelność drogi gracza |
| Dyrektor techniczny i testów (`dyrektor-tech`) | budżety (części, trójkąty, tekstury, skrypty), import, integracja plików wspólnych, `check.sh`, CI | wydajność na telefonie, porządek w miejscu Studio, testy |
| Dyrektor gameplayu i UI (`dyrektor-gameplay`) | odczucie walki, balans, ekonomia, HUD i okna | `docs/DESIGN.md`, `docs/UI-ZASADY.md`, `tools/balance_reasons.luau` |

### Specjaliści (jedna rzecz na agenta)

| Rola (plik) | Robi | Wyjście |
|---|---|---|
| `modelarz-blender` | budynki, propy, broń, skały, rośliny (bpy w chmurze) | `.blend`/skrypt bpy, GLB, 3 rendery |
| `modelarz-postaci` | stroje warstwowe, NPC, potwory, wierzchowce, pety | GLB z klatką / rigiem, rendery przód/bok/tył |
| `animator` | animacje gracza, potworów, NPC, emotki (klucze w kodzie lub klipy) | dane animacji + film/klatki podglądu |
| `vfx-artysta` | efekty umiejętności, aury, ślady, pogoda, światło | moduł VFX + klatki podglądu |
| `teren-kompozytor` | teren, kształt map, rozmieszczenie propów, oświetlenie mapy, widoki | dane mapy / generator + podgląd z góry i z oczu gracza |
| `projektant-ui` | jedno okno albo jeden element HUD | ekran Fusion + makieta PNG |
| `grafik-2d` | ikony, ramki, tła UI (rysowane w kodzie albo prompty do Gemini) | PNG źródłowe + atlas |
| `dzwiekowiec` | dźwięki i muzyka z bibliotek CC0 / Roblox | lista plików + wpisy `Data/AudioIds` |
| `pisarz` | dialogi, questy, nazwy, opisy (pl + en) | wpisy `Data/*` i `Localization` |
| `balansista` | liczby jednej funkcji (EXP, łup, ceny, obrażenia) | zmiana `Data/*` + powód w `balance_reasons` |
| `programista` | kod jednej funkcji gry (serwis, kontroler, logika) | kod + testy Lune |
| `operator-studio` | jedyny, kto dotyka Studio MCP: import, ustawienie, zrzut w grze, Play-check | raport + zrzuty do kart |
| `krytyk` | niezależna ocena wersji przed właścicielem, bez znajomości tłumaczeń autora | ocena wg §5 + 3 konkretne poprawki |
| `tester-qa` | testy Lune, audyty statyczne, lista błędów po rundzie | raport błędów z plikami |

## 3. Obszar, rzecz, wersja

- **Obszar** = większy kawałek gry prowadzony przez jeden wątek (np. `laki` = wjazd do miasta i Łąki, `postac` =
  stroje i broń w ręce, `hud`). Folder `docs/zespol/<obszar>/` zawiera:
  - `KARTA.md` (z `docs/zespol/_SZABLON-KARTY.md`): cel, odniesienia, biblia stylu, budżety, lista rzeczy z id,
    właścicielem plików i stanem.
  - `R01/`, `R02/`… : `karty.json` (to, co idzie na stronę odbioru), `oceny.json` (pobrane oceny), `oceny.md`
    (decyzje na następną rundę).
- **Rzecz** ma id `<obszar>.<rzecz>` (np. `laki.mlyn`), zawsze ten sam przez wszystkie wersje.
- **Wersja** `v1, v2…` rośnie przy każdej nowej próbie. Karta pokazuje, co zmieniło się od poprzedniej wersji i co
  zrobiono z notatką właściciela.

## 4. Runda krok po kroku

| Krok | Kto | Co |
|---|---|---|
| 0. Brief obszaru (raz) | Producent + dyrektorzy | `KARTA.md`: cel, 3–6 odniesień (opis słowny, nie cudze assety), biblia stylu, budżety, lista 6–12 rzeczy |
| 1. Plan rundy | Producent | wybiera rzeczy do zrobienia (nowe + ocenione < 80), dla każdej pisze brief rzeczy (szablon w `producent.md`) |
| 2. Praca | specjaliści, równolegle, max 6 naraz | każdy robi swoją rzecz w swoich plikach (§6), kończy rendery/podglądem i krótkim opisem |
| 3. Bramka wewnętrzna | `krytyk`, potem dyrektor działu | rubryka §5; poniżej progu → jedna poprawka tego samego agenta, potem decyzja dyrektora: na stronę czy odpada z rundy |
| 4. Integracja | `dyrektor-tech` + `operator-studio` | pliki wspólne, `check.sh`, import do Studio przez kolejkę (§7), zrzut w grze dla rzeczy, które już są w grze |
| 5. Strona odbioru | Producent | `python tools/review/build.py docs/zespol/<obszar>/RNN` → publikacja (§8), jedna wiadomość z linkiem |
| 6. Oceny | właściciel | suwak + notatka na każdej karcie, kiedy ma czas (telefon też działa) |
| 7. Wnioski | Producent + dyrektorzy | `oceny.py` → `oceny.md`, nowe wzorce gustu do `GUST.md`, plan następnej rundy |

Runda trwa zwykle 1–2 godziny pracy chmury. Producent nie czeka bezczynnie na oceny: zaczyna rzeczy, których jeszcze
nie było, i dopieszcza te ocenione najwyżej. Nocą rundy idą jedna po drugiej, rano właściciel dostaje jedną stronę.

### Co znaczy ocena

Suwak ma 5 opisów (0–100). Notatka zawsze wygrywa z liczbą.

| Ocena | Opis na suwaku | Następna runda |
|---|---|---|
| 80–100 | Podoba się | **zostaje**: zamrożona, tylko integracja i drobny szlif z notatki |
| 60–79 | Raczej mi się podoba | **popraw**: ta sama koncepcja, zmiany z notatki i z krytyka |
| 40–59 | Neutralnie | **popraw mocno**: dyrektor dopisuje 2 kierunki, agent robi lepszy z nich |
| 20–39 | Raczej nie | **nowe podejście**: 2 warianty A/B na następnej stronie |
| 0–19 | Nie podoba się | **od nowa**: dyrektor pisze nowy brief, stara wersja do archiwum |
| brak | (nieruszony suwak) | bez zmian, karta wraca w następnej rundzie |

Rzecz, która po 3 wersjach nie ma 60, idzie do właściciela jako decyzja (zmienić koncepcję, wyciąć, zlecić inaczej).

## 5. Rubryka bramki wewnętrznej

Krytyk ocenia każdą pozycję 1–5. Na stronę idzie wersja ze średnią ≥ 4 i żadną pozycją < 3.

1. **Sylwetka i czytelność**: czy z odległości kamery gracza (ok. 30–40 studów) wiadomo, co to jest.
2. **Styl**: zgodność z biblią obszaru i `GUST.md` (poważne fantasy, stare drewno, brud, ciepłe światło, bez kreskówki).
3. **Wykonanie**: detal, proporcje, brak dziur, rozjechanych UV, płaskich kolorów tam, gdzie miała być faktura.
4. **Budżet**: mieści się w limitach z `KARTA.md` (części, trójkąty, tekstury, koszt skryptu).
5. **Miejsce i funkcja**: pasuje do miejsca na mapie, do drogi gracza i do swojej roli w grze. Nowa funkcja albo
   opcja (filtr, sortowanie, ustawienie) musi zasłużyć na miejsce: realna potrzeba, mało kodu, bez kosztu wydajności
   (`GUST.md` → Funkcje); zbędna = ocena ≤ 2.

Krytyk nie dostaje uzasadnień autora, tylko brief, rendery i pliki. Pisze 3 konkretne poprawki („dach o 20% wyżej,
belki ciemniejsze o 2 tony”), nie ogólniki.

## 6. Pliki: kto co może ruszać

- Każda rzecz ma w `KARTA.md` kolumnę **pliki**: tylko te ścieżki zmienia jej agent. Źródła 3D i rendery:
  `art/zespol/<obszar>/<rzecz>/` (skrypt bpy, `.blend` tylko gdy mały, rendery `vNN_*.png`). Kod: pliki nazwane
  w karcie.
- **Pliki wspólne** zmienia tylko `dyrektor-tech` przy integracji (krok 4): `src/shared/Data/Localization/*`,
  `src/shared/Net/Definitions.luau`, `src/shared/Config.luau`, rejestry w `Data/` (np. `AudioIds`, `UiArtSheets`,
  `ItemIconSheets`), `default.project.json`, `docs/DECYZJE.md`, `docs/SESJE.md`, `docs/PROGRESS.md`,
  `tools/balance_reasons.luau`. Specjalista zostawia potrzebne wpisy w `art/zespol/<obszar>/<rzecz>/WPISY.md`.
- Każdy specjalista pracuje we własnym klonie (`git worktree` albo `isolation: "worktree"`), commituje tylko swoje
  ścieżki i oddaje gałąź `zespol/<obszar>/<rzecz>-vNN`. Na `main` scala tylko Producent albo `dyrektor-tech`
  (rebase, `check.sh`, push). Dwie rzeczy nigdy nie mają wspólnego pliku w jednej rundzie; jeśli muszą, Producent
  daje je jednemu agentowi.
- Wątki różnych obszarów nie ruszają nawzajem swoich folderów `docs/zespol/<obszar>/` ani `art/zespol/<obszar>/`.

## 7. Studio i Blender na PC właściciela

Na PC jest jedno Studio i jeden Blender z MCP. Mogą z nich korzystać różne wątki, ale nigdy naraz.

- Blokada to plik `/mnt/project-files/zespol/blokady/studio.txt` (i `blender.txt`): `wątek | rzecz | start UTC`.
  Przed użyciem sprawdź plik: jeśli jest wpis młodszy niż 30 min, czekaj i rób co innego. Po pracy usuń swój wpis.
- W obrębie wątku Studio dotyka tylko `operator-studio`, jeden naraz. Inni dają mu zlecenia.
- Modele i rendery robimy w chmurze (`bpy` 5.3 jako moduł, tak jak `tools/pets`, `tools/layered`). Blender na PC
  tylko wtedy, gdy potrzebny jest dodatek z PC albo podgląd na żywo.
- Paczki do wgrania (obrazy, modele) idą do `Downloads\do_wgrania\<obszar>-RNN\`, właściciel wgrywa wszystko naraz.
  Bez krwi i ran na obrazach (`tools/icons/content_block.json`).
- Nie używamy myszy ani klawiatury na PC, gdy właściciel pracuje.

## 8. Strona odbioru

Jedna strona (artefakt na claude.ai, ten sam link dla wszystkich rund i obszarów), karty jak na wzorze od Rybsona:
dział, tytuł, kto robił, etap (Koncepcja, Model, W grze, Kod), krótki opis, obraz, „gdzie w grze”, suwak
„Nie podoba się … Podoba się”, notatka opcjonalna, „Cofnij ocenę”.

- Generator: `python tools/review/build.py docs/zespol/<obszar>/RNN [--out <katalog>]`. Bierze `karty.json` i obrazy,
  zmniejsza je do JPEG 1280 px i składa folder strony (`index.html`, `rundy.json`, `rundy/<id>.json`, `img/…`).
  Kolejne rundy dopisują się do tego samego folderu (domyślnie `/mnt/project-files/zespol/strona/`).
- Publikacja: `publish_files` z tego folderu na stały artefakt „Vaelthorn: odbiór rund” (slug w
  `docs/zespol/STRONA.md`). Oceny zapisują się w bazie strony (kolekcja `oceny`, dokument `<runda>__<rzecz>`), więc
  Producent czyta je sam (`db_list`), bez wklejania. Otwarta lokalnie strona trzyma oceny w przeglądarce i ma
  przycisk „Kopiuj oceny”.
- Wnioski: zapisz wynik `db_list` (albo wklejony tekst) do `RNN/oceny.json`, potem
  `python tools/review/oceny.py docs/zespol/<obszar>/RNN` → `oceny.md` z decyzją dla każdej rzeczy wg tabeli §4.
- Format `karty.json`: zob. `tools/review/przyklad/karty.json`.
- **Jeden obraz na kartę (2026-12-16).** Artefakt mieści najwyżej 512 plików w wersji (było 511 po lowienie-R02).
  Złóż widoki rzeczy (PC, zbliżenie, telefon) w jeden pionowy PNG 1280 px szerokości (np. przykład w
  `docs/zespol/lowienie/R02/karty.json`, obrazy w `/mnt/project-files/zespol/lowienie/R02/`) i buduj z
  `build.py … --max-side 2400`. Obrazy rund w pełni ocenionych zdejmuje się ze strony tylko za zgodą właściciela
  (oceny w bazie i stare wersje artefaktu zostają).

## 9. Gust właściciela

`docs/zespol/GUST.md` to krótka lista reguł wyciągniętych z ocen („budynki brudniejsze i bardziej zagęszczone”,
„mniej tekstu, więcej (i)”), każda z datą i rzeczą, z której wyszła. Dyrektorzy dopisują nowe reguły po każdej
rundzie, a sprzeczne poprawiają (nowsza wygrywa). Każdy brief rzeczy zaczyna się od „Przeczytaj GUST.md”.

## 10. Jak uruchomić zespół w nowym wątku

1. Wątek czyta ten plik, `docs/zespol/GUST.md` i `.claude/agents/producent.md`, dalej działa jako Producent.
2. Tworzy `docs/zespol/<obszar>/KARTA.md` z szablonu (z dyrektorami: `dyrektor-art`, `dyrektor-swiat`,
   `dyrektor-tech`, `dyrektor-gameplay` jako subagenci, każdy dopisuje swoją część).
3. Rundy wg §4. Po każdej rundzie jedna wiadomość do właściciela: link do strony + 1 zdanie, co nowego.
4. Na koniec obszaru: `KARTA.md` z listą zamrożonych rzeczy, wpis w `docs/SESJE.md`, reguły gustu w `GUST.md`.

## 11. Pierwszy cel: przebudowa wyglądu całej gry (właściciel 2026-12-15)

Najpierw wygląd: miasto, góry, domy, areny, mapy i całe UI. Potwory zostają z Tripo, nowych modeli potworów nie robimy.

**Dlaczego dotąd wychodziło „średnio”** i co to zmienia:
- Jeden wątek robił 8 modeli naraz i sam je oceniał → teraz 1 agent = 1 rzecz, ocenia krytyk, który jej nie robił.
- Nie było jednego kierunku wizualnego, każda rzecz miała swój styl → najpierw przewodnik stylu (krok A), potem
  wszystko porównujemy z nim.
- Poprawki szły „na czuja” → każda wersja ma rendery z tych samych ujęć, rubrykę i notatkę właściciela przy karcie.
- Brak progu „dość dobre” → na stronę idzie tylko wersja ≥ 4/5 u krytyka, a zostaje tylko to, co właściciel da ≥ 80.

**Kolejność:**
- **A. Przewodnik stylu** (`docs/zespol/styl/`): jedna scena próbna (fragment bramy miasta: chata, kamienica, drzewo,
  skała, droga, latarnia, góry w tle) zrobiona w 3 kierunkach (A/B/C, każdy w stylu „roblox-fantasy”: proste, mocne
  bryły, czytelne kolory, ciepłe światło, faktura tylko tam, gdzie widać). Właściciel ocenia na stronie, zwycięzca
  (albo mieszanka z notatek) staje się biblią stylu dla wszystkich obszarów: paleta, materiały, proporcje, światło,
  wzorcowe rendery. Do tego tło gór i nieba.
- **B. Miasto**: bramy i mury, rynek, kamienice, świątynia, zamek, góry wokół. Wątek „Upiększ wjazd do miasta i Łąki”
  przechodzi na ten tryb.
- **C. UI całe**: HUD, okna, ramki, ikony (jedna rodzina wyglądu z przewodnika).
- **D. Areny i Plac Czempionów**, potem **E. mapy** (Łąki, Mroczny Las, Popielne, Mroźny Szczyt) i jaskinie.
**Kierunek świata (właściciel 2026-12-15 12:11):** gra ma być bardziej otwarta. Mniej skakania portalami między
małymi, kwadratowymi mapami; zamiast tego większe, połączone tereny ze ścieżkami, którymi się idzie, a zejście z
nich blokują naturalnie góry, skały i las (i potwory). Każdy obszar `teren-kompozytor` + `dyrektor-swiat` projektują
pod to: najpierw szkic połączeń i ścieżek, potem detal.
12:13 właściciel wybrał jeden ciągły świat z przełęczami: plan i etapy S0–S6 w `docs/zespol/swiat/PLAN.md`.

Każdy obszar to osobny wątek-Producent; Studio i Blender na PC dzielą się blokadą (§7).

## 12. Model i wysiłek dobiera agent sam (właściciel 2026-12-15)

Każdy, kto uruchamia agenta (Prowadzący, kierownik działu), dobiera model i poziom wysiłku do trudności zadania:
w wywołaniu narzędzia Agent `model` (fable / opus / sonnet / haiku) i `effort` (low / medium / high / xhigh / max).
Wątki mogą zmienić swój model i wysiłek tak samo. Domyślnie:

| Rodzaj pracy | Model | Wysiłek |
|---|---|---|
| Przewodnik stylu, architektura, trudny błąd, którego nikt nie naprawił | opus / fable | max |
| Dyrektorzy, krytyk, kierownik działu, projekt systemu, złożony kod | opus | high |
| Typowy specjalista (model 3D, UI, VFX, teksty, balans, zwykły kod) | sonnet albo opus | medium–high |
| Proste i mechaniczne (rendery wg skryptu, atlasy, przenosiny plików, raporty, wpisy) | haiku albo sonnet | low |

Jeśli wersja nie przeszła krytyka dwa razy, następną robi mocniejszy model albo z wyższym wysiłkiem. Proste zadania
nie dostają max: szkoda czasu i limitu.
