# Alchemicy w mieście: 3 warianty rozgrywki (alchemia-R01, koncepcja)

Producent wątku „Dodaj alchemików do miasta” · 2026-12-15 · tylko projekt, bez kodu gry.
Plansze: `/mnt/project-files/zespol/alchemia/R01/wariant_{A,B,C}.png`. Budynek robi wątek miasta („Zbuduj miasto z miejscami klas”).

Prośba właściciela (rozmowa głosowa): dom alchemika w mieście, typowy, z flakonami i kolorowymi dziwnymi rzeczami;
kilku alchemików (np. jeden robi błogosławieństwa, drugi coś innego); można tam craftować różne rzeczy.

## Stan dziś (audyt `zespol/audyt/R01/sklep_alchemik`)
- Jedna alchemiczka Ysolde: błogosławieństwa I–IV (20 receptur), Zwój Ochrony + 7 wiecznych kamieni, 2 przemiany
  esencji, 4 eliksiry odporności. Warzy w czasie rzeczywistym (też offline), kolejka 3 miejsca (VIP 4).
- Mikstury HP/many/energii sprzedaje tylko Lekarka Mirela; zioła służą tylko do błogosławieństw i 4 eliksirów.
- Błędy: nieczytelna zakładka błogosławieństw, zioła z wyższych krain niż receptura, kamienie za złoto 7–12x
  droższe niż za Odłamki, brak celu na 100 poziomie.

## Wspólne dla wszystkich wariantów
1. **Bez płać-i-wygrywaj**: nic z alchemii za Odłamki ani Robux, brak przyspieszania warzenia za Odłamki.
   Rzeczy dające siłę w walce są wiązane (nie do handlu); handlowalne są tylko dziwne mikstury bez wpływu na walkę.
2. Poprawki z audytu: kafle linii błogosławieństw + pigułki stopni (P1), zioła zgodne z poziomem (III: Księżycowy
   Płatek, IV: Ognik) (P2), zlecenie x1/x3/x5 w jednym miejscu kolejki (P3), porządek zakładek + „tylko gotowe” (P6),
   teksty i składniki jako żetony z ikoną (P8).
3. **Błogosławieństwo V** od 85 poziomu (dane już istnieją w `Blessings.luau`): Szronolist x7, rare_frostcore x1,
   legend_core x1, 15 000 złota, 30 min (P7). Statystyki V już są w `Blessings.luau`, receptura jest nowa w `Recipes.luau`
(pętla do 5, piąte wpisy w `BLESSING_LEVEL`, `BLESSING_GOLD`, `BLESSING_MINUTES`).
4. **Wieczne kamienie**: rekomendacja z audytu P4 (cena ok. 8–15 godzin polowania, najtańszy od 20 poziomu).
   Proporcje uzgadniam z wątkiem sklepów (Teodor sprzedaje te same kamienie za Odłamki).
5. Każdy alchemik ma własną kolejkę? **Nie**: jedna kolejka gracza (3 / 4 z VIP) wspólna dla wszystkich
   alchemików, odbiór u dowolnego z nich. Prościej i bez „4 kolejek naraz”.

## Wariant A: Dom Trzech Mistrzów (stałe receptury)
Jeden dom z flakonami (budynek: wątek miasta), w środku 3 stanowiska:

| NPC (id) | Co robi |
|---|---|
| **Ysolde**, Błogosławieństwa (`alchemist`) | 5 linii x stopnie I–V (nowe okno z kaflami) |
| **Fabian Destylator** (`alchemist_distiller`) | **Mikstury Ziołowe partiami po 20** (Duża/Wielka/Potężna HP, mana, energia): zioła + **ta sama cena co u Mireli**, 10 min, a mikstura leczy **+15 %** więcej (zysk za zbieranie, nie rabat, więc złoto dalej wypływa z gry); **eliksiry odporności** (przeniesione); **oleje na broń** (nowe, patrz niżej) |
| **Mistrz Przemian Orvel** (`alchemist_transmuter`) | wieczne kamienie, Zwój Ochrony, przemiany esencji (pył → odłamek → kryształ) i **wymiana rzadkich materiałów 3:1** tylko w obrębie tej samej krainy lub w dół, nigdy na `rare_frostcore`, `rare_starmetal` ani `legend_core` |

**Oleje na broń** (nowy, osobny slot obok błogosławieństwa, 30 min, wiązane): +6 % obrażeń przeciw jednej rodzinie
potworów (`Families`), jeden olej na rodzinę: Olej Myśliwego (zwierzęta, lvl 15), Olej Łowcy Potworów (bestie, 25),
Olej Kata (humanoidy, 30), Srebrny Olej (nieumarli, 35), Olej Kamieniołupa (żywiołaki, 50), Smocza Smoła (smoki, 70).
Sumuje się z afiksem `vs_<rodzina>` (5–12 %, `Bonuses.luau`). Składniki: zioło krainy + część potwora + złoto. Liczby do balansu
(`balansista`), cel: jak jeden zwykły afiks.

Przykład: 20 x Wielka Mikstura HP u Mireli = 14 000 zł (4 000 HP każda); u Fabiana 6 Ognika + 14 000 zł, 10 min,
każda leczy 4 600 HP.

Plusy: prosto, czytelnie, zioła mają sens. Minusy: mało „dziwnego” i mało zabawy, to głównie lista receptur.

## Wariant B: Pracownia Odkryć (A + Kocioł Eksperymentów) — POLECANY
Wszystko z A, a na środku domu wielki **Kocioł Eksperymentów** (prop, interakcja E / dotyk):
- Gracz wrzuca 2–3 dowolne składniki (zioła, części potworów, ryby, rudy, esencje) + 20 x poziom złota.
  Kocioł bulgocze 8 s na oczach wszystkich, dym przybiera kolor składników, komin domu dymi tym kolorem.
- **30 ukrytych receptur „Dziwnych Mikstur”**. Trafiona kombinacja = odkrycie: błysk, wpis w **Księdze Alchemii**,
  od teraz można ją zlecać normalnie u Fabiana. Nietrafiona = **Mętny Wywar** (zawsze coś wychodzi): mętny
  dym wokół postaci na 2 min, bez kary.
- Księga pokazuje puste strony z podpowiedzią („coś z bagien + coś, co świeci w nocy”); 1 podpowiedź więcej co dzień.
  Pierwsze odkrycie receptury na serwerze ogłaszane na czacie.
- Nagrody za odkrycia: tytuły „Uczeń Kotła” (5), „Szalony Alchemik” (15), „Mistrz Kotła” (30) + aura „Opary Kotła”.

**Dziwne Mikstury** (nic do walki, 10–30 min):
- *Wyglądowe, handlowalne*: Mikstura Olbrzyma (postać x1,3), Wywar Skurczenia (x0,7), Opary Cienia
  (półprzezroczysta postać), Eliksir Zorzy (świecący ślad), Smoczy Oddech (emotki zieją ogniem), Oczy Sowy (świecące
  oczy nocą). Zmiana rozmiaru nie działa na arenie i w PvP (hitbox bez zmian).
- *Pożyteczne poza walką, wiązane*: Wywar Zbieracza (+1 zioło/ruda co 3. zbiór), Napar Wędkarza (łatwiejsza minigra),
  Ekstrakt Tropiciela (zioła i żyły na minimapie), Lekka Stopa (+10 % ruchu poza walką).

Plusy: dokładnie „kolorowe dziwne rzeczy” (ale w tonie poważnego fantasy), pętla odkrywania (wracasz, testujesz, chwalisz się), handel miksturami,
widowisko w mieście. Minusy: najwięcej pracy (kocioł, księga, 30 efektów, modele/VFX).

## Wariant C: Uliczka Alchemików + Tablica Zamówień
Zamiast jednego domu krótka uliczka z 4 sklepikami (każdy inny kolor dymu i szyldu):
- Ysolde (błogosławieństwa), Fabian (mikstury, eliksiry, oleje), Orvel (kamienie, przemiany) jak w A.
- **Kuriozum Mirabeli** (`alchemist_curio`): wyglądowe Dziwne Mikstury z B, ale **kupowane za złoto**, 6 w rotacji dziennej
  (jak wędrowny kupiec), bez odkrywania.
- **Tablica Zamówień Alchemików** (`alchemy_board`): 3 zamówienia dziennie („przynieś 15 Ognika + 4 Łuski
  Salamandry”), nagroda: EXP ok. 8 min polowania, złoto i **Żetony Alchemika**. Żetony: przepisy na pożyteczne Dziwne
  Mikstury (Zbieracz, Wędkarz, Tropiciel), pas z flakonami do garderoby.

Plusy: codzienny powód, żeby zbierać zioła i części; ładna uliczka. Minusy: bez odkrywania, Dziwne Mikstury to
zwykły sklep; zajmuje więcej miejsca w mieście (4 budynki).

## Rekomendacja
**B**, z jedną rzeczą z C na później (Tablica Zamówień, jeśli zioła będą leżały). Kolejność wdrożenia B:
1) wspólne poprawki + Błog. V, 2) Fabian (mikstury z ziół, eliksiry, oleje) i Orvel, 3) kocioł + księga + 10 pierwszych
Dziwnych Mikstur, 4) pozostałe 20 + tytuły i aura.

## Pytania do właściciela (domyślne odpowiedzi w nawiasie)
1. Oleje na broń dają małą siłę w walce (+6 % przeciw jednej rodzinie). Zostawić? (tak, wiązane, tylko z gry)
2. Dziwne Mikstury handlowalne między graczami? (tak, nie dają siły)
3. Wieczne kamienie taniej wg audytu P4? (tak)

## Bramka wewnętrzna (krytyk, v1 → v1a)
A 3,6 · B 3,2 · C 3,0. Poprawione: mikstury Fabiana bez rabatu (+15 % leczenia zamiast), wymiana rzadkich tylko w obrębie
krainy/w dół, jeden olej na rodzinę (+humanoidy), receptura Błog. V nowa, poważniejsze nazwy, pożyteczne mikstury wiązane,
rozmiar wyłączony na arenie, bez +1 miejsca kolejki za żetony, plansze w palecie zmierzchu. Budżet B (najdroższy) zostaje:
to świadomy koszt za „wow”.
