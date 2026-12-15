# questy.teksty: jakość tekstów questów (pl + en)

Pisarz + krytyk. Próbka: 25 fabularnych, 12 pobocznych, zlecenia, 22 tytuły dzienne/tygodniowe (ok. 40). Liczby: wszystkie questy (skrypt po `pl.luau`/`en.luau`).

## Jak jest teraz
- 242 id z kluczami `quest.*`, 2997 kluczy pl (tyle samo en). 70 fabularnych (`Data/Quests/Main.luau:140–1377`), 109 pobocznych (`Side.luau`), zlecenia, dzienne, tygodniowe, bossowie.
- Rodzaje: 596 stron oferty `p1..pN` (śr. 87 znaków, maks. 137, limit `dialogPage` 140, `Logic/TextCaps.luau:81`), 277 linii oddania `.done*`, 72 `.text` (tylko fabuła), 114 `.progress` (poboczne), 608 `bark`, 632 `say`, ok. 45 „złych odpowiedzi” `wrongN`.
- Oferta questu to śr. 266 znaków na 2–6 stronach (97 questów ma 3 strony, 11 ma 5–6). Najdłuższe: `oathWords` 478, `side_oldShaggy` 465.
- Cele w tropicielu i na karcie składa kod z szablonów `quest.obj.*` (`pl.luau`, np. „Pokonaj: {monster} {count}”). Pod „Opowieść ▸” karta pokazuje `.text` (`UI/Screens/QuestJournal.luau:504`).
- Mocne strony: fabuła zgodna z `docs/FABULA.md`, poważny ton, NPC mają własny głos, limit 140 dotrzymany.

## Problemy
1. **[duży] Różne imiona w pl i en, w pl imiona się powtarzają.** 21 NPC ma inne imię po angielsku: Bartosz→Piast, Ignacy→Kazimir, Hanna→Ludmila, Tobiasz→Bogdan (`pl.luau:3843` / `en.luau:3845`, decyzja tymczasowa `docs/DECYZJE.md:6085`). Na wspólnym serwerze gracz pl i gracz en szukają „różnych” ludzi. Do tego w pl są dwaj Bartoszowie (farmer `:3843` i Łowczy `:5388`) i dwaj Ignacy (`:3790`, `:10051`).
2. **[duży] Cel nie jest zdaniem.** Tylko 25 ze 114 `.progress` zaczyna się od czasownika. Reszta to wyliczanka: „Kryjówka Przemytników, Herszt Bandytów i jego księga rachunkowa dla sierżanta Dobiesława.” (`pl.luau:3983`). Do tego słowa z mechaniki w prozie: „od hien pustkowi (Elity)” (`:7589`).
3. **[duży] „Opowieść ▸” powtarza cele.** `.text` fabuły to instrukcja („Odszukaj…, skuj…, przerzedź…”, `pl.luau:5855`), czyli ta sama treść co wiersze celów. Łamie to zasadę „jedna treść w jednym miejscu” (UI-ZASADY §1). Prawdziwa historia jest tylko w „Przypomnij rozmowę”.
4. **[średni] Trzy angielskie nazwy jednej rzeczy.** Lodowa Straż to „Ice Guard” (6×), „Ice Watch” (10×) i „Frost Watch” (3×), np. `en.luau:6366` i `:6443`. Kraina to raz „Frostpeak” (mapa), raz „the Peaks”/„Frost Peaks”. Słownik questów „czeka na potwierdzenie” (UI-ZASADY §3).
5. **[średni] Za długie oferty.** 33 strony mają ponad 120 znaków, 11 questów ma 5–6 stron. Właściciel nie lubi długich opisów.
6. **[średni] Powtarzane frazy.** „przerzedź” 32× (en „thin out/the” 39×), „Weź to” 24× w oddaniach („Weź to, należy ci się” 5×). Wszystkie zlecenia łowieckie mają jeden tekst (`contract.text`, `pl.luau:5341`).
7. **[średni] Angielski jest sztywny.** „do not” 160× wobec „don't” 29×, „I will” 112× wobec „I'll” 45×. W jednej rozmowie mieszają się oba style, a prosty zwiadowca brzmi jak kronika.
8. **[mały] Błędy treści.** Ysolde: „Nie kupuję rzeczy z ciał orków” (`pl.luau:11745`), a amulet pochodzi od goblinów. Wdowa po spalonym młynie siedzi „przy młynie w mieście” (`:3969`). „Herszt Bandytów” jest raz nazwą, raz tytułem.
9. **[mały] Wielkie litery w tytułach.** W en raz „First hunt”, „Ash orcs” (`en.luau:2243`), raz „The Grain Order”. W pl „Kryjówka Przemytników”, choć to nie nazwa własna.
10. **[mały] Wypełniacze-żarty** w złych odpowiedziach: „Nie widziałeś mojego konia?” (`pl.luau:11713`).

## Propozycja
1. **Jedno imię w obu językach.** Imię zostaje w pl, a en dostaje tylko pisownię bez polskich znaków (Wacław→Vaclav). Usuwamy też duble w pl (Łowczy Bartosz → Dalibor, tak jak dziś w en).
2. **Nowy klucz `quest.<id>.goal`**: jedno zdanie w trybie rozkazującym, do 60 znaków, z celem i miejscem. Karta i ekran przyjęcia pokazują je pod tytułem. `.progress` znika.
3. **`.text` to fabuła, nie instrukcja**: 1–2 zdania „dlaczego” pod „Opowieść ▸”.
4. **Strony oferty**: najwyżej 3, cel ok. 110 znaków. Lore wyżej tego idzie do „Opowieść ▸”.
5. **Słownik fabuły** w UI-ZASADY §3: Lodowa Straż/Ice Watch, Cierń Vaela/Thorn of Vael, Kajdany Zimy/Chains of Winter, Lodowe Szczyty/Frostpeak, Herszt (tytuł, małą literą). + test wariantów.
6. **Rejestr en**: skróty („don't”) w mowie potocznej, pełne formy tylko u kapłanów, duchów i Halgrima. Każdy NPC dostaje 1 linię „głosu” w `Data/Npcs`.
7. **Nagrody z charakterem**: oddanie kończy się zdaniem, które pasuje do NPC i do przedmiotu, a nie „Weź to”. Zlecenia łowieckie dostają 4 warianty tekstu zależnie od rodzaju potwora.
8. **Czasowniki celu**: zamiast „przerzedź” wymiennie „oczyść”, „odpędź”, „rozbij”, „wytrop”, zależnie od tego, z kim walczymy.
9. **Tytuły**: w pl wielka litera tylko w nazwach własnych, w en Title Case wszędzie.

### Przed → po
| Klucz | Przed | Po |
|---|---|---|
| `side_smugglers.progress`→`.goal` | Kryjówka Przemytników, Herszt Bandytów i jego księga rachunkowa dla sierżanta Dobiesława. | Zabierz hersztowi księgę i zanieś ją sierżantowi. |
| `side_ash_partners.progress`→`.goal` | Trzy blaszki górników od hien pustkowi (Elity) w Opuszczonej Kopalni. | Odbierz hienom w Kopalni 3 blaszki górników. |
| `moonstone.text` | Odszukaj leśniczego Radomira…, skuj runę… i przerzedź wilkołaki w Wilczych Ostępach. | Wilki rozniosły obóz w jedną noc. Radomir mówi, że ktoś był na Polanie przed nimi. |
| `warCouncil.wrong2.reply` | Nie kupuję rzeczy z ciał orków. Ale mogę go zbadać. | Nie kupuję łupów z goblinów. Ale mogę go zbadać. |
| `side_den.done` | …Jar znów jest nasz. Weź to, należy ci się. | …Jar znów jest nasz. Myśliwi będą pić za ciebie, a ja dokładam swoje. |
| `contract.text` | {area}: myśliwi nie nadążają. Ubij {n}× {monster}. Zapłata czeka tu, u Łowczego albo u zwiadowcy regionu. | (bestie) {area}: {monster} schodzą do ludzi. Ubij {n}. |
| en `coldFire.anzelm` | the Order of the Frost Watch | the Order of the Ice Watch |
| en `frostRuins.comp.wait1` | Do not fall behind. The forest does not like loners. | Don't fall behind. The forest doesn't like loners. |

## Szybkie wygrane vs Duże zmiany
- **Szybkie (<1 h każda)**: poprawka orków i młyna (8). Ujednolicenie Ice Watch (4). Tytuły en w Title Case (9). Usunięcie `talk.off3/off4` (10). Rozbicie dubli Bartosz i Ignacy w pl (część 1).
- **Duże**: klucz `.goal` dla 242 questów i zmiana karty oraz ekranu przyjęcia (2). `.text` jako fabuła (3). Skrócenie stron (4). Rejestr en (6). Imiona en zgodne z pl (1, decyzja właściciela). Warianty zleceń (7).

## Otwarty świat
- 8 tekstów mówi o portalu (`quest.portal.text`, `pl.luau:2181`), 49 podaje kierunki i bramy („na zachód od kapliczki”, „za bramą Łąk”). Po złączeniu świata część z nich będzie kłamać.
- Zanim plan świata ruszy: wstrzymać nowe kierunki w tekstach i kierować przez nazwę miejsca (strzałka i mapa pokażą resztę). Teksty portalu przepisać razem z etapem przełęczy.

## Ryzyka i testy
- `tests/locale.spec` (te same klucze w pl i en), `textcaps.spec` (dodać powierzchnię `.goal` = `line` 60), `shorttext3.spec`, `questtalk.spec` (strony i `say`), `questrows.spec`, `sidequests.spec`, `story.spec`. Nowe testy: `questterms.spec` (słownik) i brak powtórzonych imion NPC w obrębie języka.
- Ryzyko: imiona en zmieniają wiki (`quests.json`); `.goal` wymaga zmiany `Components/QuestCard`.

## Pytania do właściciela
1. Imiona NPC po angielsku: takie same jak po polsku (bez ogonków) czy osobne słowiańskie? **Rekomendacja: takie same.**
2. Czy pod tytułem questu ma stać jedno zdanie celu (`.goal`)? **Rekomendacja: tak, do 60 znaków.**
3. Limit oferty to 3 strony? **Rekomendacja: tak, reszta w „Opowieść ▸”.**
