# Łowienie i łowiska: runda lowienie-R01 (koncepcja)

Właściciel 2026-12-15 (rozmowa głosowa przy planie świata): łowienie ma dawać **przydatne rzeczy, których naprawdę
potrzeba w grze**, nie tylko ryby. **Prosta wędka w mieście**, lepsze wędki w **Porcie Mgieł** (Wybrzeże Mgieł,
`docs/zespol/swiat/PLAN.md` v3), tam też **ulepszanie wędek**. Bez pay2win.

Ta runda to koncepcja: wspólna podstawa (wędki, port) + 3 warianty tego, **po co się łowi**. Właściciel ocenia
warianty, zwycięzca (albo mieszanka z notatek) idzie do wdrożenia.

## 0. Co jest dziś (main 41814b8)

- Jedna wędka `fishing_rod` (300 zł, rybak w mieście i rybak na Łąkach), bierze się ją do ręki, rzut na wodę,
  spławik, minigra 3 trafienia (2 pudła wybaczone, 20 s). `Data/Fish`, `Services/FishingService`.
- 4 łowiska (po jednym na krainę), 6 ryb. Ryby prawie do niczego: złota płetwa do błogosławieństwa Fortuny,
  węgorz do eliksiru na błyskawice, reszta do sprzedania za grosze. 2–4% szansy na skrzynkę (pył/odłamek esencji, złoto).
- Questy „złów N ryb” (dzienne, tygodniowe, kilka pobocznych), osiągnięcia 50/500 ryb.
- Rytm: ok. 15–20 s na rzut (branie 2,5–6 s + minigra + zwijanie), czyli ok. 180–220 rzutów na godzinę.

## 1. Wspólna podstawa (we wszystkich wariantach)

### 1.1 Pięć wędek

Wędki zmieniają **tylko łowienie** (zero statystyk walki), nie ma ich w sklepie za Robuxy ani za Smocze Odłamki.

| Wędka | Gdzie | Poz. | Cena | Zasięg rzutu | Zielona strefa | Branie | Szczęście | Woda |
|---|---|---|---|---|---|---|---|---|
| Prosta wędka (dzisiejsza) | rybak w mieście, Przystań Rybaka | 1 | 300 zł | 22 st. | ×1,0 | 2,5–6 s | +0 | słodka |
| Wędka Dębowa | Port Mgieł | 10 | 3 000 zł | 26 | ×1,1 | 2,3–5,5 | +2 | słodka, przybrzeżna |
| Wędka Morska | Port Mgieł | 20 | 15 000 zł | 30 | ×1,2 | 2,0–5,0 | +4 | + głębokie morze |
| Wędka Mistrzowska | Port Mgieł | 45 | 120 000 zł | 34 | ×1,3 | 1,8–4,5 | +6 | + lawa, przerębel |
| Wędka Lewiatana | Port Mgieł, wymaga Mistrzowskiej +5 | 75 | 500 000 zł + trofeum | 38 | ×1,4 | 1,5–4,0 | +8 | wszystko |

- **Szczęście** = punkty procentowe szansy na „znalezisko” zamiast ryby (§ warianty, baza 10%).
- **Woda**: każde łowisko ma typ wody; słabsza wędka tam rzuca, ale łowi tylko ryby z „płytkiej” części tabeli
  (bez znalezisk tej wody). Gracz widzi to w opisie łowiska (i). **Nic nie znika**: dzisiejsze ryby i skrzynie
  (2–4%, pył/odłamek/kryształ esencji, złoto = poziom × 15) zostają dla każdej wędki na każdym łowisku; lepsza wędka
  tylko dokłada nowe znaleziska.
- Każda wędka to osobny model z Blendera (5 rzeczy dla `modelarz-blender`, osobna runda wyglądu): kij, kołowrotek,
  spławik w kolorze wędki. Wędka nadal **bez slotu ekwipunku** (jak dziś: z plecaka do ręki).

### 1.2 Ulepszanie wędki w porcie (+0…+5)

U **Mistrza Wędkarskiego** w Porcie Mgieł (budka przy molo, zarezerwowana w PLAN.md §12).
- Każdy poziom: zielona strefa +3%, branie −3%, szczęście +1. Wędka +5 ≈ prawie następna wędka, ale bez nowej wody.
- Bez porażek (to nie broń); koszt: złoto + ryby z tej wody + 1 materiał portowy (Smolna Żyłka, kupowana w porcie).
- Przykład Wędka Morska: +1 1 000 zł, 10 dorszy … +5 10 000 zł, 10 rekinów, razem ok. 28 000 zł.
- Ulepszenie przechodzi na kolejną wędkę w połowie (Morska +4 → Mistrzowska +2), żeby nie było żalu za wydane złoto.

### 1.3 Łowiska

| Łowisko | Kraina | Woda | Poz. ryb |
|---|---|---|---|
| Staw pod Młynem, Przystań Rybaka | Łąki | słodka | 1–20 |
| Ujście rzeki, Zatoka Krabów | Wybrzeże Mgieł | przybrzeżna | 10–25 |
| Koniec mola, skały przy latarni, okolice Wraku | Wybrzeże Mgieł | głębokie morze | 15–35 |
| Moczary Wiedźm, czarne jezioro | Mroczny Bór | słodka (mętna) | 20–45 |
| Jeziorka lawy | Popielne Pustkowia | lawa | 45–70 |
| Przeręble na jeziorze | Mroźny Szczyt | przerębel | 70–100 |

Miejsca w porcie (budka Mistrza Wędkarskiego przy molo, 3 punkty nad głęboką wodą) zarezerwował wątek świata w
`docs/zespol/swiat/PLAN.md` §12 (main 16eab8f). Łowiska przypinamy do nazw miejsc (krainy przesuną się w etapie S2). Nowe ryby: dorsz, makrela, rekin
mgielny, mątwa, ryba-lampa (głębina), żarołuska (lawa), lodowy sum. Każda z 1–2 zastosowaniami (§ warianty).

### 1.4 Zasady anty-p2w i anty-bot

- Wszystko z łowienia tylko z gry: wędki i ulepszenia za złoto i ryby; żadnych płatnych przynęt ani „auto-łowienia”.
- Każdy połów to minigra (nie da się zostawić postaci). Cenne znaleziska mają **limit dzienny** (niżej), żeby
  łowienie nie wyparło polowania na potwory jako źródła materiałów do kucia.
- Rzadkie materiały do kucia Legendarnych (rare_*) z łowienia tylko **w odłamkach** (5 odłamków = 1 materiał),
  max 3 odłamki dziennie na postać; Gwiezdny Metal (rare_starmetal) nigdy z łowienia.
- Nowe znaleziska są „tylko do kucia” (CRAFT_ONLY, jak części potworów): nie da się ich sprzedać u NPC za złoto.

---

## Wariant A: „Przynęty” (kontrola nad tym, co łowisz)

Gracz **zakłada przynętę** przed rzutem i ona decyduje, co bierze. Tanie przynęty kupuje się w porcie, lepsze
robi się z części potworów (łączy łowienie z polowaniem).

| Przynęta | Skąd | Co daje |
|---|---|---|
| Robak (bez przynęty) | zawsze | ryby i dzisiejsze skrzynie; 10% + szczęście: znalezisko ogólne (pył esencji, zioło) |
| Magnes na linie | port, 150 zł | „złom z dna”: ruda poziomu wody (miedź/żelazo/srebro), max 20 rud dziennie, żeby kopanie nie straciło sensu |
| Świecący wabik | 1 ektoplazma + 1 pióro harpii | głębina, lawa, przerębel: perły, atrament mątwy, odłamki rare_* (max 3/dzień) |

**Co jest przydatne** (wszystko wpięte w to, co już jest w grze):
- **Ruda** z magnesu (dziś ruda tylko z kopania lub od graczy) → kucie u Brannoca i Heddy.
- **Perły** → jubiler Orsino: w przepisach pierścieni i naszyjników Heroicznych perła zastępuje połowę części
  potwora (tier 30: 4 z 8), więc polowanie dalej jest potrzebne; przepis zostaje przy 3 składnikach.
- **Atrament mątwy** → alchemik: Zwój Ochrony bierze 1 atrament + 1 Księżycowy Płatek zamiast 2 płatków.
- **Esencje** (pył, odłamek, rzadko kryształ) → ulepszanie przedmiotów.
- **Odłamki rare_*** (5 = 1 materiał) → kucie Legendarne.

Razem ok. 12 nowych przedmiotów (3 przynęty, 2 perły, atrament, 2 odłamki, 4 nowe ryby).

Plus: najwięcej kontroli i głębi, łowienie żyje z handlu (przynęty z części potworów). Minus: nowe okienko
przynęty przy wędce i więcej do wytłumaczenia nowemu graczowi.

## Wariant B: „Żywe łowiska” (każda woda daje swoje)

Bez przynęt. **Każde łowisko ma swoje znalezisko**, potrzebne w konkretnym miejscu gry, więc gracz idzie łowić
tam, gdzie leży to, czego potrzebuje. Do tego **ławice**: wydarzenie na mapie.

| Łowisko | Znalezisko (10% + szczęście) | Do czego |
|---|---|---|
| Łąki, staw | kłącze tataraku, pył esencji | błogosławieństwa Zwykłe (zamiast jednego zioła), ulepszanie |
| Wybrzeże, zatoka | perła, muszla ostrygi | jubiler Orsino (pierścienie, naszyjniki Heroiczne: perła zamiast połowy części potwora); muszle na nowy kosmetyk „morski” barwnik (wpis w Cosmetics) |
| Wybrzeże, głębina | czarna perła, atrament mątwy, skrzynia z wraku | jubiler (Legendarne pierścienie), Zwój Ochrony u alchemika (atrament zamiast 1 płatka), esencje + złoto |
| Bór, moczary | utopiony amulet, ektoplazma | rzadko: losowy pierścień Unikatowy z krainy; część do kucia |
| Pustkowia, lawa | odłamek żaru (5 = Serce Żaru, rare_emberheart) | Legendarne kucie |
| Szczyt, przerębel | odłamek mrozu (5 = Rdzeń Mrozu, rare_frostcore), zamarznięta skrzynia | Legendarne kucie, esencje |

**Ławice** (co 40–60 min na serwerze, 8 min): na losowym łowisku pojawia się bulgocząca woda + znacznik na mapie
i komunikat. W ławicy: branie 2× szybciej, znaleziska 2× częściej, szansa na **rybę legendarną** tej wody
(trofeum do kolekcji + duża sprzedaż). Kilku graczy łowi razem, każdy dostaje swoje (bez kradzieży).

Plus: łowienie wpięte w świat (otwarty świat, chodzenie do miejsc), mało nowych mechanik, ławice ożywiają mapę.
Minus: mniej wyboru w danym miejscu, ławice wymagają ogłoszeń i znacznika na mapie.

## Wariant C: „Port i zlecenia” (łowienie jako ekonomia portu)

Ryby niosą wartość przez **port**: Tablica Zleceń Portu i **Muszle** (waluta portu, tylko z łowienia).

- **Tablica Zleceń** u Mistrza Wędkarskiego: 3 zlecenia dziennie („5 dorszy”, „2 ryby z lawy”), nagroda Muszle +
  złoto + EXP (EXP jak zadanie dzienne, nie więcej).
- **Skup ryb** w porcie płaci Muszlami (tylko ryby, bez znalezisk). Esencje w sklepie max 10 odłamków esencji na tydzień.
- **Sklep za Muszle**: esencje (limit tygodniowy), jednorazowe kamienie teleportu, przynęty, Smolna Żyłka do
  ulepszeń, karma dla petów (jeśli wejdzie levelowanie petów), **wygląd łódki/kapelusza rybaka/wędki** (kosmetyki), tytuł „Wilk Morski”.
- **Trofea**: każda ryba ma rozmiar (losowy), rekordy trafiają na **ranking tygodnia „Największy połów”**
  (top 3: tylko tytuł i kosmetyk na tydzień, nic do mocy, bo ranking łatwo zafarmić) i do **Atlasu Ryb** (kolekcja: każdy nowy gatunek = mała nagroda, komplet
  regionu = kosmetyk).

Plus: jasny cel na każdy dzień, ranking i kolekcja dla graczy „zbieraczy”, mocna rola portu.
Minus: nowa waluta (kolejna rzecz w UI), przydatność „pośrednio” przez sklep, mniej przygody w świecie.

---

## Rekomendacja

**B jako rdzeń** (każda woda daje coś konkretnego, ławice) **+ z C Tablica Zleceń** (3 dziennie, bez nowej waluty:
nagroda złoto + EXP nie większy niż 1 zadanie dzienne + znalezisko tej wody; dane questów przez
`tools/quest_budget.luau`) **+ z C Atlas Ryb** (kolekcja bez poziomów, nagrody kosmetyczne i tytuły). Przynęty z A
na później, jeśli łowienie się przyjmie. B najlepiej pasuje do otwartego świata i daje przedmioty realnie używane
(jubiler, alchemik, kucie Legendarne).

Koszt rekomendacji: ok. 22 nowe przedmioty z ikonami i tekstami (7 ryb, 5 wędek, ok. 10 znalezisk), 5 modeli wędek,
NPC Mistrz Wędkarski, okno wędek (kupno + ulepszanie, na wspólnym `VendorShop`), znacznik ławicy na mapie,
zakładka Atlasu w Księdze Statystyk.

## Liczby kontrolne (rekomendacja)

- Złoto: dziś łowienie na lawie przy poz. 50 daje ok. 13 tys. zł/h (ryby ok. 9 tys., skrzynie ok. 4,5 tys.).
  Cel: łowienie najwyżej **50% złota/h polowania** na tym samym poziomie; `balansista` liczy to modelem
  `Logic/AreaRates` dla poz. 20/50/80 i w razie potrzeby obniża ceny ryb. Znaleziska CRAFT_ONLY nie dają złota.
- Godzina na głębinie Wędką Morską +0 (ok. 200 rzutów, 14% znalezisk): ok. 28 znalezisk, w tym ok. 5 pereł,
  1–2 skrzynie z wraku.
- Odłamki rare_* tylko z lawy i przerębli, ok. 1,5/h, limit 3/dzień: 1 materiał co ok. 1,7 dnia. Przedmiot
  Legendarny tier 50 potrzebuje 3 Serc Żaru (ok. 5 dni samego łowienia). Dla porównania: Elita 4%, Elita II 30%,
  bossy krain 2–4 sztuki na pewno. Łowienie jest wolniejszą, spokojną drogą, nie szybszą.

## Otwarte pytania do właściciela (z domyślnymi)

1. Wariant? *Domyślnie: rekomendacja (B + zlecenia + atlas).*
2. Odłamki rare_* z łowienia (max 3/dzień)? *Domyślnie: tak.*
3. Wędka Lewiatana wymaga trofeum (ryba legendarna z ławicy)? *Domyślnie: tak.*
4. Ranking „Największy połów” w rekomendacji? *Domyślnie: nie teraz (atlas wystarczy).*
