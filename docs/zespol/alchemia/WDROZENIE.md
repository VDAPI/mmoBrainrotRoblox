# Alchemia: wdrożenie wariantu B „Pracownia Odkryć” (właściciel 2026-12-15 13:57)

Właściciel: „B mega spoko z tymi odkryciami… chciałbym, żeby nasza gra była odkrywcza w różnych kierunkach, a nie prosta”.
Projekt: `R01/PROJEKT.md` (wariant A + B, poprawki krytyka). Ten plik = kontrakt dla dwóch równoległych pakietów.
Budynek „apteka” robi wątek miasta (środek ok. (-200, 6), wejście od ulicy, kocioł 4x4 w środku). Do czasu jego
współrzędnych NPC i kocioł stoją tymczasowo przed apteką (niżej).

## Pakiet 1: trzej alchemicy (gałąź alch/mistrzowie)
Pliki: `Data/Recipes.luau`, `Data/Items/Consumables.luau` (+ nowe pliki itemów, jeśli trzeba), `Data/Npcs.luau` (tylko
wpisy alchemików), `Data/Town/city.luau` (tylko linie alchemików), `Services/AlchemyService.luau`,
`UI/Screens/AlchemyWindow.luau`, `Logic/GearLayout.luau` (sekcja ALCHEMY), serwis/logika olejów, testy.
1. Każda receptura ma `npc`: `alchemist` (Ysolde: grupa `blessing`), `alchemist_distiller` (Fabian: `potion`,
   `elixir`, `oil`), `alchemist_transmuter` (Orvel: `travel`, `material`, `exchange`). Okno otwarte u NPC pokazuje
   tylko jego grupy jako zakładki. **Kolejka jedna** (3 / VIP 4), odbiór u każdego z trzech.
2. Ysolde: kafle 5 linii + pigułki stopni I–V, efekt skrótem w wierszu (pełne liczby pod (i)); Błogosławieństwo V
   od 85 (Szronolist x7, rare_frostcore x1, legend_core x1, 15 000 zł, 30 min); zioła wg poziomu (III Księżycowy
   Płatek, IV Ognik), części linii konsekwentnie z krainy stopnia (III Mroczny Las, IV Popielne).
3. Zlecenie x1 / x3 / x5: jedno miejsce kolejki, koszt i czas x n, wynik x n.
4. Fabian: Mikstury Ziołowe (Duża/Wielka/Potężna HP, mana, energia; partia 20, zioła + ta sama cena co u Mireli,
   10 min, leczą +15 %; poziomy jak zwykłe mikstury); eliksiry odporności (przeniesione); **oleje na broń**: osobny
   slot obok błogosławieństwa, 30 min (czas rzeczywisty jak błogosławieństwa), +6 % obrażeń przeciw jednej rodzinie
   (`Families`: animal 15, beast 25, humanoid 30, undead 35, elemental 50, dragon 70), sumuje się z `vs_<family>`,
   wiązane. Składniki: zioło krainy + część potwora z tej rodziny + złoto. Ikona olejku obok błogosławieństwa w HUD.
5. Orvel: kamienie wieczne, Zwój Ochrony, przemiany esencji, wymiana rzadkich 3:1 tylko w obrębie krainy lub w dół
   (nigdy na rare_frostcore, rare_starmetal, legend_core). Ceny kamieni bez zmian w tym pakiecie (osobna decyzja).
6. Poprawki tekstów z audytu (P8: „Alchemiczka skończyła…”, składniki jako żetony z ikoną, filtr „tylko gotowe”).
7. NPC: `alchemist_distiller` (Fabian Destylator), `alchemist_transmuter` (Orvel, Mistrz Przemian), wygląd jak inne
   NPC (NpcLooks/NpcStyles), tymczasowo Ysolde (-200, 22), Fabian (-192, 24), Orvel (-208, 24), twarzą jak Ysolde.

## Pakiet 2: Kocioł Eksperymentów (gałąź alch/kociol)
Pliki: nowe (`Data/Experiments.luau`, `Logic/Experiment.luau`, `Services/ExperimentService.luau`, efekty Dziwnych
Mikstur, okno kotła + Księgi, prefab kotła) + wpisy w plikach wspólnych (Definitions, Localization, Types, Titles,
Cosmetics/aura, rejestr itemów).
1. Kocioł `alchemy_cauldron` tymczasowo na (-200, 32) przed apteką (potem w środku; jeśli w modelu miasta będzie
   Part/Model `AlchemyCauldron`, efekty idą na niego). Interakcja jak przy NPC (E / dotyk / bliskość).
2. Gracz wkłada 2–3 dowolne składniki (zioła, części potworów, ryby, rudy, esencje; nie przedmioty wyposażenia)
   + 20 x poziom złota. 8 s bulgotania widoczne dla wszystkich, ciecz i dym w kolorze składników.
3. 30 ukrytych receptur (zbiór składników, kolejność bez znaczenia, ilość 1 każdego). Trafienie = odkrycie (błysk,
   wpis w Księdze na postaci, ogłoszenie na czacie przy pierwszym odkryciu na serwerze). Pudło = Mętny Wywar (mętny
   dym wokół postaci 2 min, bez kary). Znana receptura warzy się z Księgi przyciskiem „Uwarz” (sam dobiera składniki).
4. Księga: 30 stron, puste z podpowiedzią; 1 podpowiedź więcej co dzień (czas UTC). Tytuły: Uczeń Kotła (5),
   Szalony Alchemik (15), Mistrz Kotła (30) + aura „Opary Kotła” za 30.
5. Dziwne Mikstury (10–30 min, nic do walki): wyglądowe handlowalne (Olbrzym x1,3, Skurczenie x0,7, Opary Cienia,
   Eliksir Zorzy, Smoczy Oddech, Oczy Sowy i inne do 30), rozmiar wyłączony na arenie i w PvP (hitbox bez zmian);
   pożyteczne poza walką wiązane (Wywar Zbieracza +1 co 3. zbiór, Napar Wędkarza, Ekstrakt Tropiciela, Lekka Stopa
   +10 % ruchu poza walką). Poważne fantasy, bez kreskówki.
6. Nic za Odłamki ani Robux.
