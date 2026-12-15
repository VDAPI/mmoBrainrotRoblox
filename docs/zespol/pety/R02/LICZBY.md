# Pety v2 (walczący towarzysz) i wierzchowce: liczby (R02)

Autor: balansista + dyrektor gameplayu · 2026-12-15 · tylko projekt, bez kodu gry.
Podstawa: wariant A „Towarzysz z walki” z `R01/PROJEKT.md` (wybór właściciela). Zmiany z notatki właściciela:
mocniejsze bonusy (ruch do +10%), pet naprawdę walczy, wierzchowce różnią się szybkością.
Plansze: `/mnt/project-files/zespol/pety/R02/pet_walka.png`, `.../wierzchowce.png` (liczby = liczby w tym pliku).

Nazwy petów jak w grze: Lisek (`pet_fox`), Sowa (`pet_owl`), Smoczek (`pet_dragon`), Kryształowy Duszek (`pet_wisp`),
Kotek (`pet_cat`), Żaba (`pet_frog`), Chart (`pet_hound`), Śnieżny Lis (`pet_s1_snowfox`).

## Zasady bez zmian z R01 (potwierdzone)

- Poziom 1 = dzisiejsza para z `Data/PetBonuses`, nic nie maleje. Kategoria = gatunek, 1 aktywny pet, level zostaje przy pecie.
- Level peta tylko grą: brak PD peta, przysmaków i resetów za Robux/odłamki.
- **W każdej kategorii najlepszy jest pet darmowy** (Lisek: osiągnięcie „Skarbnik”, Śnieżny Lis, Chart, Żaba: quest
  bagienny lub 20 wygranych pojedynków). Płatny pet = inny wygląd, na max nigdy lepszy w statystykach kategorii.
- **Walka peta jest taka sama dla każdego gatunku** (ten sam budżet obrażeń i HP); gatunek zmienia wygląd ataku, kategoria
  zmienia 2 umiejętności o tej samej wartości.
- Arena rankingowa: pet tylko wygląd (bez bonusów i bez walki).

---

## 1. Bonusy kategorii (poz. 1 → 30)

Wzór dla każdej statystyki: `wartość(N) = v1 + (v30 − v1) × (N − 1) / 29`. Statystyki „stałe” mają v30 = v1.

| Pet | Kategoria | Skąd | Poz. 1 (dziś) | Poz. 30 |
|---|---|---|---|---|
| **Lisek** | Skarby | 600 odł. **lub darmowo** (osiągn. „Skarbnik”) | złoto 3%, łup 1% | **złoto 15%, łup 6%** |
| Smoczek | Skarby | 1200 odł. | EXP 2%, złoto 2% | złoto 13%, łup 4%, EXP 2% (stałe) |
| Kryształowy Duszek | Skarby | 900 odł. | łup 2%, mikstury −3% | złoto 11%, łup 6%, mikstury −3% (stałe) |
| **Śnieżny Lis** | Łowy | darmowy (sezon) | odp. lód 3%, EXP 2% | **EXP 8%**, odp. lód 6% |
| Sowa | Łowy | 600 odł. | EXP 2%, kryt. 0,5% | EXP 7%, kryt. 0,5% (stałe) |
| **Chart** | Wędrówka | darmowy | ruch 2%, złoto 2% | **ruch 10% (pieszo)**, przedm. do questa +25%, złoto 2% (stałe) |
| Kotek | Wędrówka | 500 odł. | ruch 2%, kryt. 0,5% | ruch 9% (pieszo), przedm. do questa +25%, kryt. 0,5% (stałe) |
| **Żaba** | Strażnik | 400 odł. **lub darmowo** (quest / 20 pojedynków) | mikstury −4%, odp. trucizna 3% | **mikstury −12%, odp. trucizna 10%** |

Przykład: Chart poz. 12 → ruch 2 + 8 × 11/29 = **5,0%**, przedm. do questa 25 × 11/29 = **+9,5%**, złoto 2%.

Skala (ile daje pet na max wobec innych źródeł z `Data/*`):

| Źródło | EXP | Złoto | Łup | Ruch |
|---|--:|--:|--:|--:|
| Pet dziś | 2% | 3% | 2% | 2% |
| Pet R01 (max) | 5% | 8% | 4% | 4% |
| **Pet R02 (max, najlepszy w kategorii)** | **8%** | **15%** | **6%** | **10%** |
| Afiks zwykły / legendarny (`Data/Bonuses`) | 2–5 / 12–18% | 3–8 / 15–25% | 2–5 / 10–15% | 2–5 / 6–10% |
| Gildia max (`GuildSkills`, 10 poz.) | 20% | 30% | 10% | 0 |
| Błogosławieństwo tier 1 → 5 (`Blessings`) | 5 → 22% | 5 → 25% | 0 → 12% | 0 |
| VIP | 0 | 0 | 0 | 0 |

Wniosek: pet na max ≈ jeden słabszy afiks legendarny albo połowa gildii. Odczuwalny, nigdy główne źródło.
Ruch: limit `Stats.moveSpeed.cap = 30` zostaje, pet daje max 1/3 limitu.

**Ruch peta działa tylko pieszo.** Na wierzchowcu liczy się tylko ruch ze sprzętu (`Logic/Mounts.gearMove`, źródło
`source.gear`); pet to inne źródło, więc nic nie trzeba zmieniać w kodzie jazdy. W UI chip „+10% ruch (pieszo)”.
Powód: inaczej Chart dokładałby 10% do każdego wierzchowca i zlewał różnice między nimi (sekcja 4).

Nowe `PetBonuses.LIMITS`: EXP 8, złoto 15, łup 6, ruch 10, kryt. 0,5, mikstury 12, odporności 10, przedm. do questa 25.
Atuty poz. 15 / 30 bez zmian z R01.

---

## 2. Pet w walce

### Kiedy i kogo bije
- Atakuje tylko potwory, z którymi gracz już walczy (cel gracza albo potwór, który bije gracza), w promieniu 30 st. od gracza.
  Sam nie zaczyna walki, nie bije biernych potworów, nie „podkrada” cudzych (obrażenia peta liczą się jako obrażenia
  właściciela w `ResolveKillCredit`).
- **Nie tankuje:** potwory nigdy nie celują w peta (brak zagrożenia). Trafiają go tylko ataki obszarowe Elit, Elit II
  i bossów, za 50%. Przy 0 HP pet „wycofuje się” na **20 s** i wraca z 50% HP. Poza walką leczy się 5% HP/s.
- Bossy, Elity II, boss świata: obrażenia peta **×0,5**, spowolnienia na nie nie działają (bossy strojone pod 3–5 graczy).
- **PvP: pet nigdy nie bije graczy**, nie da się go zaatakować, jego umiejętności nie działają na graczy, a „Osłona”
  nie działa w strefie PvP. Uzasadnienie: 6 z 8 petów jest za odłamki, więc każdy procent obrażeń w PvP to pay2win;
  kategoria Strażnik daje w PvP tylko bierne odporności i tańsze mikstury (jak w R01).
- Samodzielne Łowy (AFK): pet walczy normalnie, PD peta ×0,5 (R01).

### Wzory (jedna liczba odniesienia)
`HPref` = HP zwykłego potwora na **poziomie gracza** (rodzaj ×1, wariant zwykły: `MonsterStats.baseHp(L)` × krzywa
`LevelCurves.monsterHp`, tak jak tabela „Zwykły potwór” w `docs/BALANS.md`). `p` = poziom peta, `t = (p − 1) / 29`.

| Stat | Wzór | Gracz 20 (HPref 1458) | Gracz 50 (7193) | Gracz 100 (25 064) |
|---|---|--:|--:|--:|
| HP peta | HPref × (0,25 + 0,15 t) | 364 → 583 | 1798 → 2877 | 6266 → 10 026 |
| Mana | 100 stałe; +3/s w walce, +20/s poza walką | 100 | 100 | 100 |
| Atak podstawowy (co 2,0 s) | HPref × (1,4% + 0,6% t) × klasa | 20 → 29 | 101 → 144 | 351 → 501 |
| Umiejętność 1 (poz. 10) | HPref × 3,0% × klasa, 40 many, odn. 12 s | 44 | 216 | 752 |
| Umiejętność 2 (poz. 20) | użytkowa, 60 many, odn. 20 s (Osłona 30 s) | – | – | – |
| DPS peta (poz. 1 → 30) | 0,70% → 1,25% HPref/s | 10 → 18 | 50 → 90 | 175 → 313 |

Mnożnik klasy (`klasa`): Wojownik 1,0, Łowca 1,15, Mag 1,15, Kapłan 0,8 (wyrównuje udział wobec DPS klasy).
Obrażenia peta są stałe: bez pancerza (już jest w DPS odniesienia), bez krytyków, bez żywiołu, nie rosną ze sprzętem.
Mana ogranicza umiejętności w długiej walce (zużycie 6,3/s wobec 3/s regeneracji): w zwykłej walce 6–10 s pet używa
obu, przy bossie po ok. 30 s już co drugi raz.

**Ile to jest wobec gracza** (DPS gracza z tabel `docs/BALANS.md`, ekwipunek na poziomie):

| Gracz | Wojownik | Łowca | Mag | Kapłan |
|---|--:|--:|--:|--:|
| poz. 20, pet 1 / 30 | 5,3 / 9,5% | 4,9 / 8,8% | 4,8 / 8,7% | 5,7 / 10,3% |
| poz. 50, pet 1 / 30 | 5,6 / 9,9% | 5,0 / 9,0% | 4,8 / 8,6% | 6,6 / 11,8% |
| poz. 100, pet 1 / 30 | 5,3 / 9,4% | 4,7 / 8,4% | 4,4 / 7,9% | 6,6 / 11,8% |

Pet na max = **8–12% DPS gracza**. Zabicie trwa ~0,6 s krócej; walka to mała część godziny (75 zabić/h × 7 s), więc
EXP/h rośnie tylko o kilka procent. Pet jest odczuciem walki, nie nową mocą.

### Umiejętności kategorii (ta sama wartość w każdej kategorii)

| Kategoria | Poz. 1: atak podstawowy | Poz. 10: umiejętność 1 (3% HPref) | Poz. 20: umiejętność 2 (użytkowa) |
|---|---|---|---|
| Łowy | wg gatunku | **Skok łowcy** / *Hunter's Pounce*: doskok do celu, 3% | **Podcięcie** / *Hamstring*: cel −30% szybkości na 4 s (nie bossy, Elity II, gracze) |
| Skarby | wg gatunku | **Błysk chciwości** / *Greed Flash*: pocisk z dystansu, 3% | **Aport** / *Fetch*: zbiera złoto i łup gracza z 25 st. |
| Wędrówka | wg gatunku | **Przebieg** / *Rush*: przebiega przez linię, 1,5% dla max 2 celów | **Zew drogi** / *Call of the Road*: po walce +15% ruchu na 6 s (pieszo, nie w PvP) |
| Strażnik | wg gatunku | **Jadowity język** / *Venom Lash*: 3% jako trucizna przez 6 s | **Osłona** / *Ward*: tarcza 8% maks. HP gracza na 6 s, gdy HP < 50% (tylko PvE) |

### Atak podstawowy gatunku (ten sam wzór, inny wygląd)

| Pet | Atak podstawowy (pl / en) | Zasięg | Wygląd umiejętności 1 |
|---|---|---|---|
| Lisek | Ugryzienie / *Bite* | wręcz 6 st. | złoty błysk z ogona |
| Smoczek | Iskra / *Ember Spit* | dystans 30 st. | płonąca moneta |
| Kryształowy Duszek | Błędny płomyk / *Wisp Flicker* | dystans 30 st. | kryształowy odłamek |
| Śnieżny Lis | Mroźne ugryzienie / *Frost Bite* | wręcz 6 st. | skok w szronie |
| Sowa | Dziobnięcie z lotu / *Diving Peck* | dystans 20 st. (nurkuje) | nurkowanie ze skrzydłami |
| Chart | Kłapnięcie / *Snap* | wręcz 6 st. | pył spod łap |
| Kotek | Drapnięcie / *Scratch* | wręcz 6 st. | cień za kotem |
| Żaba | Smagnięcie językiem / *Tongue Lash* | 10 st. | zielona kropla jadu |

---

## 3. Krzywa PD i przysmaki (bez zmian z R01, potwierdzone)

- Max poz. 30. Awans z poz. N kosztuje `30 + 6 × N` PD → razem **3480 PD / 150 PD/h = 23,2 h**.
- Odblokowania walki: umiejętność 1 na poz. 10 (540 PD, **3,6 h**), umiejętność 2 na poz. 20 (1710 PD, **11,4 h**).
- PD z walki: zwykłe zabicie (±10 poz.) 1, Elita 5, Elita II 10, boss 30. Limity na konto: walka 400/dzień,
  karmienie 400/dzień (max 2 Suchary). Samodzielne Łowy ×0,5.

| Przysmak | PD | Drop | Handel | Sklep NPC |
|---|--:|---|---|---|
| Suchar Tropiciela | 30 | zwykłe potwory ±10 poz. 1% | tak | Treserka, złoto, max 2/dzień |
| Miodowe Serce | 120 | Elity 15%, Elity II 30%, skrzynka z łowienia 25%, zioła 2% | nie | nie |
| Smocza Kość | 400 | bossy 40% na zwycięzcę, boss świata 100% | nie | nie |

Złotem (Suchary) da się przyspieszyć max 60 PD/dzień = ok. 24 min gry. Nic za Robux.

---

## 4. Wierzchowce

### Stan dziś (kod)
6 wierzchowców, przypisane do postaci. Wszystkie mają ten sam sufit: `Config.Mount` 2,0 → 2,6 (poz. 1–10), różnią się
tylko poziomem startowym (`startLevel` 1/3/4/5/6). Źródła: Gniady koń (quest stajennego, od poz. 20), 4 bossy
(osobisty rzut 2% / 1,5% / 1,2% / 1%), Królewski Gryf (produkt premium, wyłączony). Skiny (`mountskin`) to tylko wygląd.
`Config.Mount.moveLimit = 2,5` to **nie** limit szybkości, tylko ile studów można się ruszyć w trakcie wsiadania.
Serwer sam ustawia WalkSpeed (`StatService.RefreshWalkSpeed`), osobnej walidacji prędkości nie ma.

### Nowe tiery: najsłabszy na max = drugi na starcie
Każdy wierzchowiec ma własny mnożnik i **5 poziomów**, każdy poziom +0,05. Krok między tierami 0,20 (+10% konia).

| Tier | Wierzchowiec | Skąd | Postać od | Poz. 1 | Poz. 5 | st./s (1 → 5) |
|---|---|---|--:|--:|--:|--:|
| 1 | Gniady koń | quest stajennego | 20 | ×2,00 | ×2,20 | 32,0 → 35,2 |
| 2 | Bojowy Warg Grimroka | boss Grimrok (poz. 20), 2% | 20 | ×2,20 | ×2,40 | 35,2 → 38,4 |
| 2 | Królewski Gryf | premium (dziś wyłączony) | 20 | ×2,20 | ×2,40 | 35,2 → 38,4 |
| 3 | Upiorny Jeleń Morvane | boss Morvane (45), 1,5% | 45 | ×2,40 | ×2,60 | 38,4 → 41,6 |
| 4 | Żarogrzywy Lew Azgora | boss Azgor (70), 1,2% | 70 | ×2,60 | ×2,80 | 41,6 → 44,8 |
| 5 | Szronoróg Vaelgratha | boss Vaelgrath (100), 1% | 100 | ×2,80 | ×3,00 | 44,8 → 48,0 |

Najlepszy wobec najgorszego: **+40% na starcie**, +36% obu na max (dziś: wszystkie razem na 2,6). Pieszo ze sprintem 21,6 st./s.

### Levelowanie (delikatne): Kondycja + podkucie u stajennego
Każdy poziom = **Kondycja** (karmienie i jazda) + **podkucie** u stajennego (złoto i części, jak dziś). Wsiadanie 1,0 s
od poz. 3 (było od 5).

| Awans | Kondycja | T1 Koń | T2 Warg / Gryf | T3 Jeleń | T4 Lew | T5 Szronoróg |
|---|--:|---|---|---|---|---|
| 1 → 2 | 300 | poz. 20, 1500 zł, 15 goblin_ear, 10 thick_hide | 25, 2000 zł, 12 werewolf_claw | 45, 7000 zł, 20 ectoplasm | 70, 22 000 zł, 20 magma_shard, 10 yeti_fur | 100, 32 000 zł, 20 yeti_fur, 15 frost_scale |
| 2 → 3 | 400 | 25, 2000 zł, 12 werewolf_claw | 30, 2500 zł, 20 werewolf_claw, 10 ectoplasm | 50, 8500 zł, 15 salamander_scale | 75, 24 000 zł, 20 yeti_fur | 100, 34 000 zł, 20 frost_scale |
| 3 → 4 | 500 | 30, 2500 zł, 20 werewolf_claw, 10 ectoplasm | 35, 4000 zł, 15 ectoplasm | 55, 10 500 zł, 15 salamander_scale, 10 magma_shard | 80, 25 500 zł, 25 yeti_fur | 100, 36 000 zł, 25 frost_scale |
| 4 → 5 | 600 | 35, 4000 zł, 15 ectoplasm | 40, 6000 zł, 20 ectoplasm | 60, 12 500 zł, 15 salamander_scale, 15 magma_shard | 85, 28 000 zł, 20 yeti_fur, 10 frost_scale | 100, 40 000 zł, 30 frost_scale |
| razem | 1800 | 10 000 zł | 14 500 zł | 38 500 zł | 99 500 zł | 142 000 zł |

(Komórka: poziom postaci, złoto, części.) Złoto liczone jak S97 (0,3–1,0 dochodu poziomu); asercje `balance.spec` do
przeliczenia. Dawny koszt 1 → 10: 112 500 zł.

Kondycja (osobno dla każdego wierzchowca, limity na postać):

| Źródło | Kondycja | Limit |
|---|--:|---|
| Jazda | 1 na 100 st. przejechanych | 300/dzień (ok. 15 min jazdy) |
| Worek owsa / *Sack of Oats* (stajenny, 150 zł × poz. postaci / 10) | 50 | 2/dzień, handlowy |
| Złote jabłko / *Golden Apple* (Elity 8%, Elity II 20%, skrzynka z łowienia 15%) | 150 | związane |
| Karmienie razem | | 300/dzień |

Max 600/dzień → wierzchowiec na max najszybciej w 3 dni, zwykle 5–7 dni gry. Za Robux nic.

### Szansa z bossa: pewność po 2 × średniej
Szybkość teraz realnie się liczy, więc pech nie może blokować tieru: osobisty licznik zabić bossa na postać; po
`2 / szansa` zabiciach bez dropu wierzchowiec wypada na pewno (Grimrok 100, Morvane 134, Azgor 167, Vaelgrath 200).

### Sprzęt na wierzchowcu
Dziś ruch ze sprzętu (do +30%) mnoży szybkość konia. Przy ×3,0 dałoby to 62 st./s. Propozycja: na wierzchowcu ruch
ze sprzętu liczy się **×0,5** (max +15%): Szronoróg max 55 st./s (dziś najszybciej 2,6 × 1,3 × 16 = 54), koń 1 z
pełnym sprzętem 36,8 st./s, dalej szybszy niż piechur z +30% i sprintem (28,1).

### Migracja
- Nowy poziom = `ceil(stary / 2)` (1–2 → 1, 3–4 → 2, 5–6 → 3, 7–8 → 4, 9–10 → 5), Kondycja dla osiągniętych poziomów
  zaliczona. Wierzchowce z bossów i tak są szybsze niż dziś (Szronoróg poz. 1 = 2,8 > dzisiejsze 2,6).
- Gniady koń poz. 3+ zwalnia (np. poz. 10: 2,6 → 2,2). Zwrot u stajennego: złoto i części za stare podkucia minus koszt
  nowych osiągniętych poziomów (koń poz. 10: 112 500 − 10 000 = **102 500 zł** + nadwyżka części).
- Gra nie jest jeszcze publiczna, więc dotyczy głównie profili testowych.

### Anty-pay2win
- Najszybsze tiery (3–5) **tylko z bossów** (grą, z pewnością po 2 × średniej). Płatny Królewski Gryf = **tier 2**
  (jak warg z pierwszego bossa), nigdy szybszy. Skiny wierzchowców = wygląd.
- Kondycji nie da się kupić za Robux; Worek owsa za złoto max 2/dzień (100 Kondycji, 1/6 dziennego maksimum).
- Arena: jazda zabroniona jak dziś (`RULES.noBiomes`), więc szybkość nie daje przewagi w walce rankingowej.

---

## Do kodu

**`Data/PetBonuses.luau`** (bez zmiany `byPet` = poz. 1), nowe `LIMITS`:
```
goldBonus = 15, dropBonus = 6, expBonus = 8, moveSpeed = 10, critChance = 0.5,
potionDiscount = 12, resPoison = 10, resIce = 10, resFire = 10, resLightning = 10, questDrop = 25
```

**Nowe `Data/PetLevels.luau`**:
```
MAX_LEVEL = 30
costToNext = function(n) return 30 + 6 * n end          -- n = 1..29, total 3480
EXP = { kill = 1, elite = 5, elite2 = 10, boss = 30, levelWindow = 10, afkMul = 0.5 }
DAILY = { fight = 400, feed = 400, feedRusk = 2 }
CATEGORY = { pet_fox = "treasure", pet_dragon = "treasure", pet_wisp = "treasure",
             pet_s1_snowfox = "hunt", pet_owl = "hunt", pet_hound = "travel", pet_cat = "travel", pet_frog = "guard" }
-- stat = { v1, v30 }; v(N) = v1 + (v30 - v1) * (N - 1) / 29
GROWTH = {
  pet_fox        = { goldBonus = {3, 15}, dropBonus = {1, 6} },
  pet_dragon     = { goldBonus = {2, 13}, dropBonus = {0, 4}, expBonus = {2, 2} },
  pet_wisp       = { goldBonus = {0, 11}, dropBonus = {2, 6}, potionDiscount = {3, 3} },
  pet_s1_snowfox = { expBonus = {2, 8}, resIce = {3, 6} },
  pet_owl        = { expBonus = {2, 7}, critChance = {0.5, 0.5} },
  pet_hound      = { moveSpeed = {2, 10}, questDrop = {0, 25}, goldBonus = {2, 2} },
  pet_cat        = { moveSpeed = {2, 9}, questDrop = {0, 25}, critChance = {0.5, 0.5} },
  pet_frog       = { potionDiscount = {4, 12}, resPoison = {3, 10} },
}
PERKS = { at = {15, 30} }  -- perk ids per category as in R01
```

**Nowe `Data/PetCombat.luau`**:
```
LEASH = 30, MELEE_REACH = 6, RANGED_REACH = 30, OWL_REACH = 20, FROG_REACH = 10
HP = { base = 0.25, perLevel = 0.15 }          -- x HPref x (base + perLevel * t), t = (p-1)/29
MANA = { max = 100, regenCombat = 3, regenIdle = 20 }
BASIC = { interval = 2.0, base = 0.014, perLevel = 0.006 }   -- x HPref x classMul
SKILL1 = { level = 10, mana = 40, cooldown = 12, dmg = 0.03 } -- travel: 0.015 x 2 targets; guard: poison over 6 s
SKILL2 = { level = 20, mana = 60, cooldown = 20, guardCooldown = 30 }
UTILITY = { hamstringSlow = 0.30, hamstringSec = 4, fetchRadius = 25, roadMove = 15, roadSec = 6,
            wardPct = 0.08, wardSec = 6, wardBelowHp = 0.5 }
CLASS_MUL = { Warrior = 1.0, Hunter = 1.15, Mage = 1.15, Cleric = 0.8 }
BOSS_MUL = 0.5            -- boss, elite2, world boss
AREA_TAKEN = 0.5, RETREAT_SEC = 20, RETURN_HP = 0.5, IDLE_HEAL = 0.05
PVP = false               -- never hits players; skills ignore players; ward off in PvP zones; ranked arena: look only
```

**Nowe `Data/PetTreats.luau`** (pozycje w `Data/Items`, drop w `LootTables`):
```
pet_treat_rusk  = { exp = 30,  tradable = true,  shop = { npc = "trainer", perDay = 2 }, drop = { normal = 0.01 } }
pet_treat_honey = { exp = 120, tradable = false, drop = { elite = 0.15, elite2 = 0.30, fishChest = 0.25, herb = 0.02 } }
pet_treat_bone  = { exp = 400, tradable = false, drop = { boss = 0.40, worldBoss = 1.0 } }
```

**`Config.Mount`**: usunąć `baseMul`/`maxMul`; `maxLevel = 5`, `perLevel = 0.05`, `fastFromLevel = 3`,
`gearOnMount = 0.5`; reszta bez zmian (`moveLimit` = tolerancja wsiadania).

**`Data/Mounts.luau`**: pole `tier` i `baseMul` w każdym `MountDef` (`startLevel` = 1 dla wszystkich):
```
mount_horse 1/2.00, mount_grimrok 2/2.20, mount_royal 2/2.20, mount_morvane 3/2.40, mount_azgor 4/2.60, mount_vaelgrath 5/2.80
UPGRADE[tier][toLevel] = step(level, gold, materials)   -- tabela z sekcji 4
CONDITION = { toLevel = {[2]=300,[3]=400,[4]=500,[5]=600}, ridePerStuds = 100, rideDaily = 300, feedDaily = 300 }
FEED = { mount_feed_oats = { cond = 50, perDay = 2, goldPerLevel = 15, tradable = true },
         mount_feed_apple = { cond = 150, tradable = false, drop = { elite = 0.08, elite2 = 0.20, fishChest = 0.15 } } }
BOSS_PITY = 2             -- guaranteed after ceil(PITY / mountChance) kills without the mount
MIGRATE = function(old) return math.ceil(old / 2) end  -- refund = old steps spent - new steps reached
```
`Logic/Mounts.speedMul(def, lvl) = def.baseMul + perLevel × (lvl − 1)`; `walkSpeed` na wierzchowcu:
`gear × gearOnMount`. Animacja: `RIDER.stride` / `walkSpeed` modeli sprawdzić do 48 st./s (komentarz mówi 25–42).

Wpisy powodów do `tools/balance_reasons.luau` (Config.Mount, Data/Mounts, PetBonuses) zrobi integracja; liczby wiki:
`npm run data` po wdrożeniu.
