# Questy R01: wspólne decyzje (po krytyku)

Krytyk sprawdził 11 audytów (22 dowody plik:linia, 21 zgodnych) i wyłapał sprzeczności. Te decyzje obowiązują
wszystkie audyty w fazie 2. Opiera się na wcześniejszym audycie `audyt.questy` (/mnt/project-files/zespol/audyt/R01/questy/)
i idzie głębiej: jedna dziedzina = jeden audyt.

1. **Budżet EXP**: fabuła 14% / poboczne 8% / bossowie 3% / zlecenia łowieckie 10% (liczby z nagrody.md, jeden balansista).
2. **Ogłoszenia dnia**: progi trudności 4/6/8% poziomu (średnio 6%, dziś płasko 9%).
3. **Kolory**: fabuła złoto, poboczne bursztyn, powtarzalne błękit; główny przycisk zawsze bursztynowy, zieleń tylko „gotowe do oddania”. Jedna paleta `UiPalette.mark.*`.
4. **Śledzenie**: „Prowadź” = zawsze 1 quest (romb, strzałka, ścieżka; na telefonie pigułka „Teraz”). „Śledź” = fabuła + do 3 w trackerze, max 6 wierszy.
5. **Jedno słowo**: wszędzie „Prowadź”; „Mapa” tylko otwiera mapę.
6. **Jedno zdanie celu**: klucz `.goal` (do 60 znaków) zasila linię „Teraz” w trackerze, dzienniku i ofercie; `.hook` = kwestia NPC w oknie rozmowy.
7. **Nazwy**: Ogłoszenia (Dziś / Tydzień) i Zlecenia łowieckie („Łowy”) — te same słowa na tablicy, w dzienniku i trackerze; „Odliczanie” zamiast „Minutniki”. Do słownika UI-ZASADY §3.
8. **Kronika** = tylko zakładka dziennika (atlas odkryć to jej rozdział). Meta-łuk Anzelma = „Archiwum”. Latarnia na plecy tylko raz (poz. 5).
9. **Pierwsza godzina vs fabuła**: kolejność trzyma fabuła; jeden pakiet odmrożenia 1–20 z wpisem do księgi balansu. Mini-bossowie: Basior 7, Herszt 12, Grimrok 18. Łańcuch Wilczego Wąwozu 19–21 zastępuje quest `portal`. Mira od 2. minuty („poznanie”).
10. **Liczby**: 70 fabuły, 109 pobocznych, rozdział II = „Zapomniany Ród”. Liczbę celów z x/z w Side przeliczyć w fazie 2 (audyty podają 37 / 6, grep krytyka 0).
11. **Krok „porozmawiaj”**: wersja z dialogi.md (wybór tonu albo jeden klik, usunąć `off1–6`, bez zgadywanki).
12. **Posterunek** (jeden wzór): tablica ogłoszeń i zleceń, dowódca z łukiem przełęczy, woźnica, 2–3 zleceniodawców pobocznych. Do `swiat/PLAN.md` przez wątek świata.
