# bossy.walka R01: przegląd walki z pięcioma bossami

Stan kodu: `f30d9d9` (2026-12-23), gałąź `zespol/bossy/walka-v1`. Przegląd z kodu, testów i modelu balansu; bez gry w Studio.
Numery linii w „do decyzji” są z tej gałęzi.

## 1. Błędy naprawione (osobne commity, bez zmiany liczb)

| Commit | Boss | Co gracz widział | Przyczyna |
|---|---|---|---|
| `663cb24` | wszyscy | **Ciosy „wokół bossa” nie istniały**: Wir ostrzy (i jego topory), Pierścień śmierci, Piekielny krąg, Uderzenie skrzydeł, Lodowy pierścień, Tąpnięcie Lodowca. Boss stał, bez kręgu i bez obrażeń | `targetsFor` zwracało `{ nil }`, a pętla po takiej tabeli nie wykonuje się ani razu |
| `e9a4cee` | Azgor, Vaelgrath | Lawa i mróz: dwóch graczy blisko siebie dostawało cios podwójnie, biegnący nie dostawał wcale | cios szukał celów w kole zamiast trafić gracza, który tam stoi |
| `4b1aa87` | lochy | Tank ginie albo się ukrywa, a boss wraca na środek **z pełnym życiem**, choć inni walczą | brak zagrożenia = powrót jak u zwykłego potwora |
| `83a98a0` | wszyscy, f. 3 | Dowolny efekt (spowolnienie, podpalenie) kasował przyspieszenie fazy 3 i tempo lotu smoka | prędkość liczona od nowa bez przyspieszenia |
| `62fab65` | wszyscy | Ogłuszenie „uwalniało” bossa: chodził w trakcie zaklęcia, zachwiania, Kajdan, lotu i upadku | koniec ogłuszenia zdejmował cudzą blokadę ruchu |
| `7c5b855` | Grimrok | Skok wyrywał go ze środka sali w trakcie tarczy goblinów | brak warunku tarczy |
| `e0fb8c2`, `5dad281` | Grimrok, Azgor, Vaelgrath | Zamiast „tarcza pękła” surowy klucz tekstu | brak tekstu pl i en |
| `d52d428` | Hrimvald | Dołączenie graczy przy zmianie fazy psuło postęp przerywania zaklęcia | nowe HP bez przeliczenia startu |
| `2ad0cb9`, `f4694e2` | Morvane, Vaelgrath, Hrimvald | Zaklęcie przerwane, a pasek zaklęcia leciał dalej do końca | klient nie dostawał wiadomości |
| `4cea4fb` | Azgor, Morvane | W fazie 3 krążki lawy i podłogi zasłaniały wypełnienie telegrafów (zostawała sama obwódka) | krążki leżały wyżej niż telegrafy |

**Uwaga dla właściciela: po `663cb24` walki będą wyraźnie trudniejsze niż te, w które grałeś.** To nie nowy balans: opisy, dane i
model od początku liczyły te ciosy. Po wdrożeniu potrzebna jest jedna próba każdego bossa w grze.

Testy Lune doszły do `663cb24` i `e0fb8c2`. Pozostałe poprawki siedzą w kodzie zależnym od Robloxa: sprawdzone czytaniem i
analizą typów, nie w grze.

## 2. Błędy do decyzji (zmieniają balans albo projekt)

1. **Runy Azgora solo niewykonalne na początku fazy 3** (`azgor.luau`, `lightRunes`: pierścień = bezpieczny krąg − 5 = 45 studów).
   Trzy runy to ok. 140 studów biegu w 6 s; sprint daje ok. 130. W fazie 2 (22 study) jest dobrze. Rada: pierścień najwyżej 30. **S**
2. **Requiem i Zero Absolutne nie do przerwania solo** (`boss_solo_diag`: `false`). Przeżyć się da, ale solo nigdy nie zobaczy
   zachwiania Morvane i „Wypowiedz imię”. Rada: niższy próg `breakPct` tylko dla jednego gracza. **S**
3. **Krąg za stanie w miejscu** (`Boss.luau`, `stepStill`) działa też wtedy, gdy gra każe stać: 3 s w złotym kręgu, atak na
   zachwianego lub skutego bossa, wbijanie Ciernia. Rada: zegar stoi w tych chwilach. **S**
4. **Szał po 9 minutach nie ma żadnego obrazu**: życie znika bez powodu (`fury` nie ma wpisu w `BossMotions`, więc
   `CombatFxController.channelBlow` kończy od razu). Rada: fala od bossa i dźwięk (lista VFX, poz. 1). **S**
5. **Przelot smoka rani całą linię od razu**, a smok leci nią jeszcze ok. 1,1 s (`vaelgrath.luau`, `pass`). Cios rozmija się
   z obrazem. Rada: obrażenia odcinkami, razem ze smokiem. **M**
6. **Telegraf widać tylko do 80 studów**. Gracz dalej nie zobaczy złotego kręgu, a pusty krąg zabija. Rada: ciosy bossów
   na całą salę, jak hazardy. **S**
7. **Cierń bez kontroli odległości na serwerze** (`DungeonService`, `BossFinisher`): 30 studów pilnuje tylko klient. **S**
8. **Wyczyn „szybki smok” (< 3,5 min)** przy modelu 4,8 min w trójkę i 3,9 min w piątkę: prawie nieosiągalny. Rada: 4,5 min. **S**
9. **Okno Kajdan przepada**, gdy skuty Azgor spada do 35 %: tarcza wchodzi od razu. Rada: tarcza po końcu Kajdan. **S**

Czas z modelu (umiejętności włączone; 1 / 2 / 3 graczy, min): Grimrok 15,0 / 5,7 / 3,9 · Morvane 11,7 / 7,9 / 4,7 ·
Azgor 12,1 / 7,7 / 4,5 · Vaelgrath 11,3 / 7,5 / 4,8. Trójka mieści się w 4–5 min. **Solo szał zaczyna się po ok. 9,3 min,
więc na poziomie bossa solo przegrywa**: do rozstrzygnięcia, czy „trudny solo” ma znaczyć „do wygrania z lepszym ekwipunkiem”.

## 3. Gdzie jest nudno i co zmienić

Wspólne: tarcza z falą sług przy 70 i 35 % (prawie u wszystkich), ten sam znak na graczu u czterech bossów, ten sam pierścień
z bezpiecznym środkiem w fazie 3 u trzech. Dlatego propozycje **zamieniają** powtórki na sztuczkę sali; nic nie dochodzi obok.

| Boss | Zmiana | Zamiast | Rozmiar | Powód |
|---|---|---|---|---|
| Grimrok | **Bębny wojenne.** W fazie 3 fala nie daje tarczy: dwa bębny (galerie x ±96) co kilka sekund wołają zwiadowców, aż gracz uderzy w bęben u stóp galerii | drugiej, identycznej fali z tarczą | M | dziś fazy 2 i 3 zaczynają się tak samo; pierwszy boss uczy „patrz na salę” |
| Morvane | **Sarkofagi.** W fazie 2 i 3 Żniwo Dusz (dziś tylko fazy 1–2) wychodzi z otwartego sarkofagu (±78, 25), nie z niej: najpierw świeci wieko, potem długi stożek w stronę gracza | tego samego stożka z ciała bossa | M | sala zaczyna walczyć, a ruch jest inny niż u reszty |
| Azgor | **Kajdany na pierwszym planie.** Runy bliżej (pkt 2.1), a skuty Azgor gasi lawę na czas Kajdan | nic nowego, wzmacnia istniejące | S | jego jedyna własna sztuczka dziś solo nie działa i słabo się opłaca |
| Vaelgrath | **Gasnące kosze.** W burzy pali się tylko część z 4 koszy i co kilka sekund ciepło przechodzi do następnego | stania przy jednym koszu do końca | S/M | dziś burzę rozwiązuje się raz; tu drużyna biegnie razem |
| Vaelgrath | **Lot bez pustych sekund.** Między przelotami grad lodu (istniejący atak) | ok. 5 s czekania po każdym przelocie | S | smoka nie da się wtedy bić, więc gracz stoi |
| Hrimvald | bez zmian teraz | | | wróciło mu Tąpnięcie (`663cb24`); najpierw zagrać, sala jest w planie później |

Kolejność: Azgor, kosze Vaelgratha, bębny Grimroka, sarkofagi Morvane, lot. Liczby koszy, bębnów i sarkofagów ustala model.

## 4. Efekty ciosów ogólne zamiast własnych (wg wagi)

1. **Szał** (wszyscy): brak efektu. **Przelot i lądowanie smoka**: brak wpisu, więc odłamki skał zamiast mrozu.
2. **Wielkie zaklęcia**: Requiem Umarłych, Zero Absolutne, Wieczna Zima: wspólny `ringWave`. To szczyt walki, każde ma mieć swój obraz.
3. **Pierścienie fazy 3**: Pierścień śmierci, Piekielny krąg, Lodowy pierścień: ten sam `ringWave`, różni je tylko kolor.
4. **Wspólne bomby „stańcie razem”**: głaz Grimroka, Wulkaniczny Cios, Lodowa Kometa, Kamień Rozbicia: ten sam `meteor`.
5. **Znaki**: Piętno Krypty, Popielne Piętno, Piętno Mrozu, Lodowy Grobowiec: ta sama `rune`; gest `cast` ogólny u trzech.
6. **Cięcia i zamachy**: Żniwo Dusz (`slash` i ogólny gest `wide`), Płomienne cięcie, Zamach Grimroka, ogon smoka: `slash`.
7. **Reszta**: Wir ostrzy, Uderzenie skrzydeł, Tąpnięcie (`ringWave`), skok Grimroka i pięść Hrimvalda (`shockwave`), Pole klątwy
   (`rune`), Erupcja (`pillar`, gest `erupt`), krąg za stanie w miejscu (jeden dla wszystkich).
8. **Dźwięki** pożyczone od umiejętności graczy: część hazardów Azgora, Vaelgratha i Hrimvalda oraz ryki.

Poz. 1–3 dają najwięcej: ok. 8 efektów, które gracz widzi w najważniejszych chwilach.

## 5. Sprawdzenie

Po ostatniej zmianie kodu (`5dad281`): StyLua, Selene (0 błędów, 0 ostrzeżeń), rojo i luau-lsp czyste (zostały tylko dawne
uwagi lint). Testy Lune: wszystkie 450 plików zielone, `balance.spec` 6087/6087. Nic nie było czerwone przed zmianami w
sprawdzonych plikach (`balance`, `textcaps`).

- Testy szły plik po pliku: maszyna była zajęta renderami i jeden wspólny przebieg `check.sh` nie zdążył się skończyć.
  Pełny zestaw przeszedł na `f4694e2`; po skróceniu dwóch angielskich napisów (`5dad281`) powtórzone zostały testy tekstów,
  bossów i balansu.
- Nie sprawdzone: krok „Wiki keys” (gałąź robocza nie ma katalogu wiki; dane wiki nie były ruszane) i zachowanie w grze.
