# Dziennik questów (okno L): audyt R01

Autor: projektant-ui + dyrektor-gameplay. Makieta "po": `img/dziennik.png`.

## Jak jest teraz

- Okno 680×600, klawisz L, zawsze otwiera się na zakładce Główne (`src/client/Controllers/QuestController.luau:78,227`).
- 6 zakładek u góry w jednym przewijanym pasku: Główne, Poboczne, Łowieckie, Bossowie, Dzienne, Tygodniowe (`src/shared/Data/Quests/init.luau:30`, `QuestJournal.luau:1143-1155`). Zakładki nie mają liczników.
- Treść: ok. 71 questów fabuły w rozdziałach I-V, ok. 110 pobocznych w 34 łukach, 4 bossów, 99 zleceń łowieckich, 3 dzienne, 3 tygodniowe + kontrakt na bossa. Limit 10 aktywnych pobocznych (`Config.luau:590`).
- Każdy quest to `QuestCard`: tag kategorii, tytuł, linia "co teraz", lista celów z licznikami, ikony przedmiotów, nagrody, "Od/Weź u", "◎ Mapa", przyciski, "Opowieść ›" (`Components/QuestCard.luau:1-13`).
- Sortowanie: poboczne i bossowie od najwyższego poziomu (`QuestJournal.luau:98-108,626,695`), łowieckie po mapie z zaszytą kolejnością (`:927`).
- Śledzony jest jeden quest naraz: fabuła albo jeden inny (`UI/QuestTrack.luau:16-17`).
- Historia: tylko fabuła, zwinięta sekcja do 70 wierszy z "▶" powtórki przerywnika (`QuestJournal.luau:538-617`). Ukończone łuki to same nagłówki "2/5" (`:652-656`), ukończeni bossowie to linia "✓" (`:697-707`).

## Problemy

1. **[duży] Nie widać w jednym miejscu, co robić teraz.** Gracz z fabułą, 3 pobocznymi, zleceniami i dziennymi musi klikać 6 zakładek; żadna nie ma licznika "gotowe do oddania". Dowód: brak widoku zbiorczego, start zawsze na "main" (`QuestController.luau:78`), `Tabs` bez liczników (`QuestJournal.luau:1145`).
2. **[duży] Nie wiadomo "gdzie".** Aktywny poboczny nie ma żadnego tekstu miejsca, dopóki nie jest ukończony (`QuestJournal.luau:331`); fabuła w trakcie pokazuje "Od: <NPC>", czyli kto dał quest, a nie dokąd iść (`:486-488`). Jedyna droga to "◎ Mapa", które wyrzuca do innego okna.
3. **[duży] Za dużo tekstu i za wysokie karty.** Pełna karta (9 części) dla każdego questu i każdej oferty. W Pobocznych oferty do wzięcia to też pełne karty pod każdym łukiem (`:635-648`); przy 34 łukach lista ciągnie się kilka ekranów. Na telefonie (ok. 390 px wysokości) mieści się 1 karta.
4. **[średni] Złe sortowanie.** Gotowe do oddania nie idą na górę; bossowie od najwyższego, więc niedostępny boss stoi nad tym, którego można zrobić (`:695`). Licznik "Aktywne: 3/10" stoi na samym dole listy (`:685-687`).
5. **[średni] Powtórzenia.** Tag "GŁÓWNE" na każdej karcie w zakładce Główne (`QuestCard.luau:266,276`); następny quest fabuły pokazuje poziom dwa razy: "Lv 12" i "Dostępny od poziomu 12." (`QuestJournal.luau:516-530`). Narusza UI-ZASADY §1 "jedna treść w jednym miejscu".
6. **[średni] Łowieckie = ściana linii.** Nagłówek, liczniki, "zakończone", linia z (i), grupy, rozwijana lista z własnym "▶/▼" (nie `Section`, stan nie zapisany: `:235,1017-1025`), blok "następne trzy" jako tekst (`:1063-1086`).
7. **[średni] Śledzenie jednego questu.** Śledzenie pobocznego wyłącza fabułę (`QuestTrack.luau:16`). Nie ma rozróżnienia "pokaż w tropicielu" od "prowadź mnie" (strzałka). Przycisk "Porzuć" ma ten sam rozmiar co "Śledź" na każdej karcie (`:336-339`).
8. **[średni] Słaba kronika.** Brak listy ukończonych pobocznych i bossów z nagrodą, datą, opowieścią do ponownego przeczytania; łuk znika do nagłówka.
9. **[mały] Wygląd.** Wnętrze to płaskie zaokrąglone prostokąty `Paper.Raised` 35% (`QuestCard.luau:420-430`); nie wykorzystuje kamiennych zakładek bocznych z `UI/Wood` (`SideTabs` jak w Osiągnięciach), które były w referencji właściciela.
10. **[mały] Okno 680 px** zostało dobrane tylko po to, żeby zmieścić 6 zakładek u góry (`QuestController.luau:227`), a nie pod czytanie.

## Propozycja

1. **Układ trzech kolumn (PC, okno ok. 1000×640):** kamienne zakładki z lewej (`SideTabs`), lista wierszy w środku, szczegóły wybranego questu z prawej. Telefon: zakładki jako ikony u góry, lista na cały ekran, szczegóły po dotknięciu (jak "FoldRow").
2. **Nowa pierwsza zakładka "Teraz"** (domyślna): wszystko, co aktywne, ze wszystkich kategorii. Grupy: "Do oddania", "W toku", zwinięte "Do wzięcia w pobliżu (n)".
3. **Liczniki na zakładkach:** "Poboczne 3/10", "Dzienne 1 ✓" (zielony = coś czeka na oddanie), "Fabuła II" (rozdział).
4. **Wiersz zamiast karty:** kolorowy pasek rodzaju (zamiast tagu), tytuł, jeden krok, postęp "9/15", kraina i odległość. Wysokość 54 px (telefon 56). Pełna karta tylko w panelu szczegółów.
5. **Panel szczegółów z blokiem "TERAZ":** jeden krok dużą czcionką + "Mroczny Bór · 340 m na NW". Pod nim lista celów, nagrody, na dole "Opowieść ▸" i "Przypomnij rozmowę ▸".
6. **Dwa przyciski, jasno rozdzielone:** "◎ Prowadź" (strzałka/ścieżka na ziemi, jeden quest) i "★ Śledź" (wpis w tropicielu, do 3 questów obok fabuły). "Porzuć" pod "⋯" z potwierdzeniem.
7. **Sortowanie jedną regułą wszędzie:** gotowe → prowadzony → śledzone → najbliżej poziomu gracza → reszta; niedostępne zawsze na dole i wyszarzone z "Lv N".
8. **"Kronika"** zamiast "Dotychczasowej historii": oś rozdziałów fabuły z "▶" przerywników, ukończone łuki rozwijane do questów, bossowie z datą pierwszego zabicia, licznik "41 questów". Opowieść do przeczytania ponownie.
9. **Łowieckie przebudowane na wiersze:** u góry jeden pasek "Wykonane 24/99 · Znaki 12", przyciski NPC tylko przy NPC, "Następne 3" jako wiersze z ◆ zamiast bloku tekstu; rozwijanie przez `Section` z zapisem stanu.
10. **Wygląd deski:** wiersze jak wpuszczone listewki (`Paper.Sunken` + cienka fuga `Wood.seam`), wybrany wiersz z mosiężną ramką `Brass.frame`; kolory pasków rodzaju sprawdzone w `uipalette.spec`.

## Szybkie wygrane vs Duże zmiany

Szybkie (<1 h każda):
- Usunąć tag kategorii, gdy karta stoi we własnej zakładce.
- Usunąć podwójny poziom przy następnym queście fabuły.
- "Gotowe do oddania" na górę w Pobocznych, Bossach, Dziennych; bossowie rosnąco po poziomie.
- Licznik "Aktywne n/10" do nagłówka zakładki.
- "Do wzięcia" w Łowieckich jako `Section` z zapisanym stanem.
- Dla aktywnego questu linia miejsca z celu ("Mroczny Bór") zamiast "Od: NPC".

Duże:
- Zakładka "Teraz", układ 3 kolumn, wiersze, panel szczegółów, telefon (projektant-ui + programista).
- Do 3 śledzonych + osobne "Prowadź" (zmiana `QuestTrack`, tropiciela, strzałki).
- Kronika z zapisem dat ukończenia (nowe pole w zapisie konta).

## Otwarty świat

- Zaszyta kolejność map w Łowieckich (`QuestJournal.luau:927`) i "giver = scout_<region>" u bossów (`:712`) przestaną działać, gdy mapa = kraina z `RegionWatcher`. Przenieść do danych (kolejność krain w `Data/Maps`), zanim plan ruszy.
- Odległość i kierunek w wierszu muszą iść z trasy po drogach (`MapRoute`), a nie z linii prostej przez portale. Do tego czasu pokazywać tylko krainę.
- "Do wzięcia w pobliżu" ma sens dopiero w ciągłym świecie: liczyć po odległości, nie po mapie.
- Zablokować: nie dodawać nowych pól typu `map` w kartach dziennika, zanim nie ma `RegionWatcher`.

## Ryzyka i testy

- `tests/questrows.spec.luau` (lista celów, skrót do 32 znaków dla wiersza), `tests/questcategories.spec.luau` (kategorie, kolejność zakładek, bossowie), `tests/contracts.spec.luau`, `tests/textcaps.spec.luau` (zakładka 12 znaków: "Teraz", "Kronika" OK, "Tygodniowe" już 10), `tests/sectionfold.spec.luau` i `Data/Folds/World.luau` (nowe sekcje), `tests/uifit.spec.luau` (szerokość przycisków), `tests/uipalette.spec.luau` (kolory pasków), `tests/trackerfold.spec.luau` (więcej śledzonych).
- Ryzyko: 3 śledzone zapchają kolumnę HUD na telefonie; trzymać limit 1 na telefonie albo zwijać do linii.
- Ryzyko: lista "Teraz" z 10 pobocznymi + 10 zleceniami = 25 wierszy; potrzebne zwijanie grup.

## Pytania do właściciela

1. Czy zakładka "Teraz" ma być domyślna? Rekomendacja: tak, z pamięcią ostatniej zakładki dopiero po zamknięciu okna.
2. Ile questów śledzić naraz w tropicielu? Rekomendacja: fabuła + 3 (telefon: fabuła + 1).
3. Nazwa historii: "Kronika" czy "Ukończone"? Rekomendacja: "Kronika".
