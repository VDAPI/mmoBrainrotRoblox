# Pety: levelowanie i kategorie — 3 warianty (R01, koncepcja, poprawka v2)

Autor: dyrektor gameplayu + balansista · 2026-12-15 · tylko projekt, bez kodu gry. Modele 8 petów bez zmian.
Plansze: `wariant_{A,B,C}.png` (znaczek „v2”), liczby na planszach = liczby w tym pliku.

## Stan dziś i skala liczb

- 8 petów, każdy 2 małe bonusy (`Data/PetBonuses`), 1 pet wyposażony na konto, źródło statystyk `"pet"` (CosmeticService).
- 6 petów za Smocze Odłamki (400–1200), darmowe: Ogar (`pet_hound`), Śnieżny Lis (`pet_s1_snowfox`, sezon).
- Zasada: nigdy obrażenia, szybkość ataku ani obrona. Tak zostaje w każdym wariancie.

Dzisiejsze pary (`Data/PetBonuses`), we wszystkich wariantach **to jest poziom 1 i nigdy nie maleje**:

| Pet | Bonus 1 | Bonus 2 |
|---|---|---|
| Lis | złoto 3% | łup 1% |
| Sowa | EXP 2% | kryt. 0,5% |
| Smok | EXP 2% | złoto 2% |
| Ognik | łup 2% | mikstury −3% |
| Kot | ruch 2% | kryt. 0,5% |
| Żaba | mikstury −4% | odporność na truciznę 3% |
| Ogar | ruch 2% | złoto 2% |
| Śnieżny Lis | odporność na lód 3% | EXP 2% |

Porównanie (ile daje pet na max wobec innych źródeł, z `Data/*`):

| Źródło | EXP | Złoto | Łup |
|---|--:|--:|--:|
| **Pet dziś** | 2% | 3% | 2% |
| **Pet na max, A i C** | **5%** | **8%** | **4%** |
| **Pet na max, B** (liczy się wyższy z gatunku/drzewka, 2 gałęzie) | **3%** | **5%** | **2%** |
| Afiks ekwipunku (zwykły / legendarny) | 2–5% / 12–18% | 3–8% / 15–25% | 2–5% / 10–15% |
| Umiejętności gildii (max) | 20% | 30% | 10% |
| Błogosławieństwo (tier 1 → 5) | 5 → 22% | 5 → 25% | 0 → 12% |
| VIP | 0 | 0 | 0 |

Wniosek: pet na max ≈ jeden zwykły afiks. Odczuwalne, ale nigdy główne źródło.
Nowe limity w `PetBonuses.LIMITS`: EXP 5, złoto 8, łup 4, ruch 4, kryt. 0,5 (nie rośnie), mikstury 8, **odporności 6**, przedmiot do questa 15.

## Zasady wspólne (we wszystkich wariantach)

1. **Poziom 1 = dzisiejsza para** (tabela wyżej). Kategoria dokłada swój bonus **od poz. 2**, równo co poziom; nic nie jest odbierane przy wdrożeniu ani przy awansie.
2. **Level peta tylko grą.** Brak PD peta, przysmaków ani resetów za Robux/odłamki, w sklepie premium i w przepustce.
3. **Kategoria PvP = użytkowa**, nie obrażenia: odporności (**max 6%**), tańsze mikstury, ostrzeżenie o wrogim graczu, mniejsza strata po śmierci w PvP.
4. **Arena rankingowa: bonusy peta wyłączone** (pet tylko wygląd), obie strony równe.
5. **Każda kategoria ma darmowego peta do zdobycia w grze** (A i C; w B drzewko działa na każdym pecie). Płatny pet = inny wygląd, nie silniejszy na max.
6. **Level zostaje przy pecie** (pety są kontowe: `account.pets.levels[id]`), zmiana peta nic nie zabiera.
7. **AFK:** Samodzielne Łowy dają PD peta ×0,5 i liczą się do limitu walki.
8. Krytyk (`critChance`) z dzisiejszych par **nie rośnie** z levelem (to cecha walki).

Wspólna jednostka: **PD peta**. Zwykłe zabicie (±10 poz.) 1 PD, Elita 5, Elita II 10, boss 30.

**Jedno tempo we wszystkich wariantach: 150 PD/h** = ok. 95 PD/h z walki (75 zabić/h wg BALANS, w tym Elity) + ok. 55 PD/h z przysmaków z dropu (Suchar ~0,7/h × 30 + Miodowe Serce ~0,3/h × 120). Wszystkie godziny w tym pliku i na planszach = koszt w PD / 150. Zadania dnia, wyprawy i Smocza Kość z bossów są **ponad** to tempo (skracają drogę, nie są wliczone).

**Limity dzienne (na konto):** walka **400 PD**, karmienie **400 PD** (było 1500), w tym **max 2 Suchary** (60 PD) bez względu na źródło. Tempo 150 PD/h obowiązuje mniej więcej do 3–4 h gry dziennie, potem limity.

### Przysmaki (baza wspólna)

| Przysmak | PD | Skąd | Handel | Sklep NPC |
|---|--:|---|---|---|
| Suchar Tropiciela (zwykły) | 30 | zwykłe potwory ±10 poz. 1% | **tak (jedyny)** | Treserka, za złoto, max 2/dzień |
| Miodowe Serce (rzadki) | 120 | Elity 15%, Elity II 30%, skrzynka z łowienia 25%, zbieranie ziół 2% | **nie (związane)** | nie |
| Smocza Kość (królewski) | 400 | bossy (Grimrok → Vaelgrath) 40% na zwycięzcę, boss świata 100% | **nie (związana)** | nie |

### Ile przyspiesza złoto (= Smocze Odłamki przez gold_small/medium/large)

Jedyna rzecz dająca PD peta, którą da się kupić za złoto, to Suchar (Treserka lub rynek). Do karmienia wchodzą max 2 Suchary dziennie, więc:
**zakup za złoto daje max 60 PD/dzień = 60 / 150 = 0,4 h ≈ 24 min gry dziennie.** Gracz, który i tak gra ~3 h, dropi ~2 Suchary sam, więc realnie zysk bliski zeru; maksimum dotyczy kogoś, kto gra mało (np. 1 h/dzień: 150 → 210 PD, ok. 24 min na dobę). Nic innego za złoto nie daje PD; przestawienie drzewka w B nie dodaje siły.

---

## Wariant A — „Towarzysz z walki” (kategoria = gatunek)

**Pomysł:** każdy pet ma stałą kategorię i rośnie od walki obok gracza oraz przysmaków; żeby mieć pomoc do wszystkiego, levelujesz kilka różnych petów.
**Co gracz poczuje:** „mój ogar rośnie razem ze mną, a do questów zmieniam na kota”. Prosto, kolekcjonersko.

### Kategorie (poz. 1 → 30)

Bonus kategorii rośnie od poz. 2: na poz. N = bonus na max × (N − 1) / 29. Dzisiejsza para zostaje w całości.

| Kategoria | Pety | Kategoria dokłada (poz. 30) | Przykład na max | Atut poz. 15 / 30 |
|---|---|---|---|---|
| Łowy (EXP) | Sowa, Śnieżny Lis (darmowy) | EXP +3%; bonus spoza kategorii ×2 (bez kryt.) | Sowa: EXP 5%, kryt. 0,5%; Śn. Lis: EXP 5%, **odporność na lód 3 → 6%** | +10% PD peta / znacznik najbliższej Elity |
| Skarby (złoto, łup) | Lis (darmowy: osiągnięcie „Skarbnik”), Ognik, Smok | złoto +5%, łup +2% | Lis: złoto 8%, łup 3%; Ognik: złoto 5%, łup 4%, mikstury −3%; Smok: złoto 7%, łup 2%, EXP 2% | +1 miejsce worka / co 15 min mały skarb |
| Wędrówka (questy) | Ogar (darmowy), Kot | ruch +2%, przedmiot do questa +15% | Ogar: ruch 4%, **złoto 2% (zostaje)**, questy +15%; Kot: ruch 4%, kryt. 0,5%, questy +15% | cel questa w 40 st. / kamień powrotu −20% odnowienia |
| Strażnik (PvP) | Żaba (darmowa: quest bagienny lub 20 wygranych pojedynków) | odporność +3%, mikstury −4% | Żaba: odporność na truciznę 6%, mikstury −8% | wrogi gracz w 60 st. / −25% straty po śmierci w PvP |

Nikt nic nie traci: Smok zachowuje EXP 2%, Ognik mikstury −3%, Kot kryt. 0,5%, Ogar złoto 2%. Płatny Smok nie jest najlepszy do złota (darmowy Lis: 8%).

Przykład z planszy: Ogar poz. 12 → ruch 2 + 2 × 11/29 = **2,8%**, złoto **2%**, przedmiot do questa 15 × 11/29 = **+5,7%** (chipy: „+2,8% ruch”, „+2% złoto”, „+5,7% przedm. do questa”).

### Krzywa
- Max poz. 30. Koszt awansu z poz. N: `30 + 6 × N` PD (N = 1…29) → razem **3480 PD / 150 = 23,2 h ≈ 23 h** gry z tym petem (gracz do 100 ≈ 79 h).
- Źródła: walka obok (limit 400/dzień), przysmaki (limit 400/dzień, w tym max 2 Suchary), Łowy ×0,5.

### Ryzyka i zamknięcie
| Ryzyko | Zamknięcie |
|---|---|
| Płatny pet silniejszy | darmowy pet w każdej kategorii, najwyższy bonus kategorii ma darmowy (Lis, Śn. Lis, Ogar, Żaba) |
| Kilka petów = więcej siły | 1 aktywny pet; reszta nic nie daje |
| AFK-farm peta | limit 400 PD/dzień z walki, Łowy ×0,5 |
| Rynek przysmaków dla bogatych | handlowy tylko Suchar, max 2/dzień do karmienia = max 24 min gry/dzień |

### UI
- Wierzch okna: portret · „Ogar · Poz. 12 · Wędrówka” · pasek PD · chipy bonusów (aktualne liczby) · „Nakarm”.
- Pod (i): poz. 1 (jak dziś) i poz. 30, następny atut, limity dnia (walka x/400, karmienie x/400).
- HUD: kółko z ikoną peta przy portrecie gracza, pierścień = pasek PD, przy awansie toast „Ogar: poziom 13!”.

### Koszt: **średni**
`Data/PetBonuses` (skalowanie + nowe LIMITS), nowe `Data/PetLevels` (koszty, kategorie, atuty), `Data/Items` + `LootTables` (3 przysmaki, 2 związane), `Shops` (Treserka, 2/dzień), nowy `PetProgressService` (PD z zabić, karmienie, limity), `CosmeticService` (bonus z levelem), profil `account.pets.levels`, `AutoGrindService` (×0,5), filtr areny rankingowej, darmowe drogi do Lisa i Żaby (osiągnięcie, quest), okno peta, HUD, Localization, `tests/petbonuses.spec`.

---

## Wariant B — „Tresura” (kategoria = wybór gracza)

**Pomysł:** każdy pet ma 2 bonusy gatunku (dzisiejsza para), a za każdy awans dostaje punkt tresury do drzewka z 4 gałęziami; gracz sam decyduje, pod co szkoli ulubieńca.
**Co gracz poczuje:** „mój kot to tropiciel questów, a kolegi kot to strażnik PvP”.

### Gatunek a drzewko: **liczy się wyższy, nie suma**
Bonus gatunku to podłoga. Gdy drzewko daje tę samą statystykę, działa wyższa wartość. Przykład na farmie (Łowy + Skarby): Smok EXP max(2, 3) = 3%, złoto max(2, 5) = 5%, łup 2%; darmowy Ogar: EXP 3%, złoto 5%, łup 2% **i ruch 2%**. Płatny Smok nie jest lepszy do farmienia. Poz. 1 = dzisiejsza para bez zmian.

### Punkty
- **1 pkt za każdy awans**, max poz. 20 → **max 19 pkt**.
- Gałąź: 3 węzły × 3 rangi (9 pkt) + atut (10. pkt). 19 pkt = jedna pełna gałąź z atutem + 9 pkt w drugiej (bez atutu) lub dowolny podział. Jeden atut na peta.

| Gałąź | Węzły (pełne) | Atut |
|---|---|---|
| Łowy | EXP +3%, PD peta +15%, EXP z Elit +2% | znacznik najbliższej Elity |
| Skarby | złoto +5%, łup +2%, sprzedaż u NPC +3% | co 15 min mały skarb |
| Zadania | przedmiot do questa +15%, EXP z zadań dnia +5%, kamień powrotu −20% | podświetlenie celu questa |
| Arena (PvP) | odporność +3% (wybór żywiołu; z gatunkiem liczy się wyższy, max 6%), mikstury −5%, strata po śmierci w PvP −15% | ostrzeżenie o wrogim graczu |

Przestawienie punktów u Treserki: 1/tydzień za darmo, kolejne za złoto (tylko zmiana, nie dodaje siły ani PD).

### Krzywa
- Max poz. 20. Koszt awansu z poz. N: `50 + 10 × N` PD (N = 1…19) → **2850 PD / 150 = 19,0 h**.
- Źródła wspólne + **Gwizdek tresury** (zadanie dnia u Treserki, 1/dzień, 100 PD, ponad tempo).

### Ryzyka i zamknięcie
| Ryzyko | Zamknięcie |
|---|---|
| Płatny pet lepszy do farmienia | gatunek i drzewko się nie sumują; na tym samym buildzie wszystkie pety równe |
| Najlepszy build „meta” | jeden atut na peta, gałęzie o podobnej wartości |
| Gałąź Arena za silna | tylko użytkowe; arena rankingowa: wyłączone |
| Skomplikowane dla nowych | na wierzchu tylko główna gałąź, drzewko pod „Tresura ▸”, przycisk „Polecane” |

### UI
- Wierzch: portret · „Kot · Poz. 14 · Zadania” · pasek PD · chipy bonusów · **jedna ikona głównej gałęzi z liczbą** (Zadania 10) · „Nakarm” · „Tresura ▸”.
- Pod „Tresura ▸”: drzewko 4 × 4 kafelki, na telefonie arkusz z przewijaniem. Pod (i): punkty (13/19), wolne punkty.
- HUD: pierścień PD przy portrecie + kropka „wolny punkt”, toast „+1 punkt tresury”.

### Koszt: **duży**
Wszystko z A (bez darmowych dróg) + `Data/PetTraining`, zapis punktów na pecie, reguła „liczy się wyższy” w StatCalc, przestawianie, okno drzewka (PC + telefon), testy kombinacji.

---

## Wariant C — „Więź i wyprawy”

**Pomysł:** aktywny pet buduje Więź (1–10) we wspólnej walce i karmieniu, a pety w domu chodzą na krótkie wyprawy swojej kategorii po przysmaki i materiały.
**Co gracz poczuje:** „mam stadko, każdy pet ma swoją robotę”.

### Kategorie i Więź 1 → 10
Więź 1 = dzisiejsza para. Kategoria dokłada bonus od Więzi 2: na Więzi N = bonus × (N − 1) / 9.

| Kategoria | Pety (darmowy) | Kategoria dokłada (Więź 10) | Wyprawa (pet w domu) |
|---|---|---|---|
| Łowy | Sowa, **Śnieżny Lis (darmowy, sezon)** | EXP +3% (→ 5%) | ryby, skóry, 50% Miodowe Serce |
| Skarby | **Lis (darmowy: osiągnięcie „Skarbnik”)**, Ognik, Smok | złoto +5%, łup +2% | rudy, kamienie, 50% Miodowe Serce |
| Zwiad (questy) | **Ogar (darmowy)**, Kot | ruch +2% (→ 4%), przedmiot do questa +15% | zioła, 50% Miodowe Serce |
| Straż (PvP) | **Żaba (darmowa: quest bagienny lub 20 pojedynków)** | odporność +3% (→ 6%), mikstury −4% (→ −8%) | składniki mikstur, 50% Miodowe Serce |

Więź 4 / 7 / 10: atut kategorii (te same co w A) + mały znak przy imieniu. Przykład z planszy: Sowa Więź 6 → EXP 2 + 3 × 5/9 = **3,7%**, kryt. 0,5%.

### Koszty Więzi (tempo 150 PD/h)

| Awans | PD | Razem PD | Razem h |
|---|--:|--:|--:|
| 1 → 2 | 150 | 150 | 1,0 |
| 2 → 3 | 250 | 400 | 2,7 |
| 3 → 4 | 300 | 700 | 4,7 |
| 4 → 5 | 400 | 1100 | 7,3 |
| 5 → 6 | 450 | 1550 | 10,3 |
| 6 → 7 | 550 | 2100 | 14,0 |
| 7 → 8 | 650 | 2750 | 18,3 |
| 8 → 9 | 800 | 3550 | 23,7 |
| 9 → 10 | 950 | **4500** | **30,0** |

Źródła wspólne + **zadanie dnia peta** (1/dzień, wybór z 2, 150 PD) i Miodowe Serca z wypraw (śr. 60 PD na wyprawę); oba ponad tempo 150 PD/h, liczą się do limitów.

### Wyprawy
- 1 miejsce za darmo, +1 za osiągnięcie konta. **Miejsc nie da się kupić.**
- Wyprawa trwa 4 h, **max 2 wyprawy dziennie**.
- Nagrody **tylko przysmaki (Miodowe Serce, związane) i materiały kategorii**. Bez złota, bez Znaków areny.
- Wymaga min. 2 petów → oba darmowe od startu wystarczą (Ogar + Śnieżny Lis).

### Ryzyka i zamknięcie
| Ryzyko | Zamknięcie |
|---|---|
| Więcej kupionych petów = więcej wypraw | miejsca stałe (1–2), nie za odłamki, max 2/dzień |
| Wyprawy zalewają złotem | brak złota w nagrodach; Serce związane |
| Płatny pet potrzebny do kategorii | darmowy pet w każdej kategorii (plansza mówi to wprost) |
| Najwięcej pracy | wdrożyć etapami: najpierw Więź, wyprawy później |

### UI
- Wierzch: portret · „Sowa · Więź 6 · Łowy” · pasek Więzi · chipy · kafelek „Wyprawa 1/2: Ogar · wraca za 1:12” · „Nakarm” · „Wyprawy ▸”.
- Pod (i): następny atut, zadanie dnia, limity dnia.
- HUD: pierścień Więzi przy portrecie + ikona plecaczka, gdy wyprawa wróciła.

### Koszt: **duży**
Wszystko z A + `ExpeditionService` (czas serwera, nagrody, limit 2/dzień), dane wypraw, zadania dnia peta, okno stadka, zapis wypraw w profilu, testy limitów.

---

## Rekomendacja

**Wariant A**, z jednym dodatkiem z C: zadanie dnia peta (1/dzień) jako zachęta do grania z petem zamiast AFK.
A najlepiej trafia w słowa właściciela („expić różne rodzaje petów”), jest najprostszy i najtańszy, a pay2win zamyka twardo: dzisiejsza para zostaje, darmowy pet ma najwyższy bonus w każdej kategorii, złotem da się przyspieszyć max ~24 min gry dziennie. B i C są teraz bezpieczne, ale droższe i trudniejsze w odbiorze; wyprawy z C można dołożyć później.
