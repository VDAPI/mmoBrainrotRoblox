# Audyt: wybór i tworzenie postaci (runda audyt-R01, 2026-12-15)

Werdykt: kreator wyglądu jest bogaty i porządnie zrobiony, ale **klasa się nie „sprzedaje”**, a nowy gracz
ma za dużo kroków i przewijania (na telefonie dużo za dużo), zanim w ogóle wejdzie do świata.

## Stan teraz (co gracz robi i widzi)
1. Po wczytaniu: rozmyty widok miasta, tytuł gry, „Wybierz postać” i 5 kart w poziomym rzędzie: 3 „Wolne miejsce”
   oraz 2 z kłódką „Odblokuj 99 R$” / „149 R$”. Nowy gracz (0 postaci) też widzi najpierw tę listę.
2. „Utwórz postać” otwiera kreator: tytuł „Nowa postać · miejsce 1”, „Wybierz klasę” i 4 karty 220×270
   (emblemat, nazwa, rola, 1 linia, (i)). Wojownik jest wybrany z góry.
3. Pod kartami „Wygląd”: z lewej zakładki Twarz / Włosy / Ciało / Malunki, z prawej podgląd 3D postaci w stroju klasy
   (obrót przeciąganiem, ◀ ▶, kółkiem; na zakładce Twarz kamera podjeżdża do głowy). „Losuj” i „Domyślny”.
4. Opcje: 8 twarzy, 8 kolorów oczu, 16 fryzur (część tylko po imporcie zestawu), 12 kolorów włosów, 16 zarostów,
   8 ozdób, 16 odcieni skóry, sylwetki + 7 suwaków ciała, 10 malunków, 6 kolorów malunku. 18 opcji jest płatnych.
5. Przypięta stopka: pole „Imię postaci” (3–16 znaków, sprawdzane na żywo), „Wróć”, „Utwórz”.
6. Po „Utwórz”: powrót do listy postaci i komunikat „{imię} wkracza do świata Vaelthorn.”, ale gracz dalej stoi
   na liście i musi kliknąć „Graj”. Potem ekran wczytywania, miasto, list, samouczek.
7. Minimum: 3 kliknięcia + wpisanie imienia (Utwórz postać → Utwórz → Graj).

## Problemy (od największego)
1. **Wybór klasy nie budzi „wow”.** Portret klasy na karcie przykrywa pergaminowa zasłona w 85% (przezroczystość
   0,15), więc obrazka prawie nie widać. Linia pod nazwą to statystyki („Miecz, topór lub młot. Siła i Energia.”),
   rola ma angielski żargon („Tank”). Podgląd to sztywny manekin bez broni w ręce i bez oddechu (garderoba już ma
   PreviewRig z bronią). Nie ma pokazu ataku ani trudności. Gracz wybiera klasę na ślepo.
2. **Telefon: przewijanie w szczelinie.** Na telefonie poziomo (~390 px wysokości) przewijany obszar ma ok. 210 px,
   a treść (2 rzędy kart klas + podgląd 360 + panel wyglądu) ma ok. 1500 px. Na dotyku panel wyglądu stoi NAD
   podglądem, więc zmiana twarzy dzieje się poza ekranem. Podgląd siedzi w przewijanej liście (tylko obrót w poziomie).
3. **Zbędne kroki i mylący komunikat.** Nowy gracz bez postaci najpierw widzi listę slotów (w tym 2 kłódki za Robux),
   a nie kreator. Po „Utwórz” wraca na listę, a komunikat mówi, że postać „wkracza do świata”, choć gracz dalej jest
   na liście.
4. **Brak losowania imienia.** Imię musi być unikalne w całej grze. Bez przycisku 🎲 gracz zgaduje kilka razy.
   Podpowiedź w polu brzmi technicznie: „3–16 liter lub cyfr”.
5. **Przełącznik „mój awatar Roblox / strój gry” (decyzja 2026-12-11) nie istnieje w kreatorze.** Jest tylko w menu i
   garderobie. Gdy jest włączony, suwaki ciała są wyszarzone, ale podgląd dalej pokazuje strój klasy (podgląd nie
   dostaje informacji o awatarze), więc gracz widzi coś innego niż dostanie.
6. **Płatne opcje to ślepy zaułek przy tworzeniu.** Ozdoby: 6 z 8 płatnych, zarost 6 z 16. Nowy gracz nie ma
   odłamków. „Utwórz” z płatną opcją daje tylko czerwony komunikat „Najpierw kup tę opcję wyglądu.” i nie wskazuje,
   którą opcję zdjąć.
7. **Karty na liście postaci nie pokazują postaci.** Jest tylko okrągły emblemat klasy, imię, poziom i mapa.
   Pergaminowe karty nie pasują do drewnianych okien (zasada z 2026-12-09).
8. **Drobne:** w grze klasa nazywa się „Kapłan” (16 miejsc), a w rozmowach „Kleryk”. Tytuł „Nowa postać · miejsce 1”
   (numer miejsca nic graczowi nie mówi). Domyślny wygląd jest jeden dla wszystkich klas (spokojna twarz, krótkie
   ciemne włosy, suwaki na zero), niezależnie od klasy.

## Propozycje
- **P1 Scena klasy (najważniejsze).** Duży podgląd na środku. Postać trzyma startową broń, oddycha (PreviewRig jak
  w garderobie), tło lekko w kolorze klasy. Klasy to 4 portrety w rzędzie, bez zasłony. Pod podglądem 1 zdanie „jak
  się gra” i 3 paski: Obrażenia / Przetrwanie / Trudność. Przycisk „▶ Pokaż atak” odgrywa podpis klasy (PreviewFx)
  dopiero na kliknięcie, bez samoczynnego kręcenia. Efekt: w 10 s gracz wie, czym klasy się różnią, i myśli „wow”.
  Wielkość L · programista, projektant-ui, vfx-artysta, animator.
- **P2 Szybka ścieżka.** 0 postaci → od razu kreator. Przycisk „Utwórz i graj” wpuszcza od razu do świata.
  Komunikat „wkracza do świata” dopiero w świecie. Efekt: 2 kliknięcia zamiast 3, bez listy z kłódkami na start.
  S · programista.
- **P3 Układ 3 kolumn / telefon.** PC: klasy z lewej, podgląd na środku, zakładki wyglądu z prawej, wszystko na jednym
  ekranie bez przewijania strony. Telefon poziomo: podgląd przypięty z lewej, panel z prawej przewija się sam
  (klasy jako 4 małe ikony nad panelem). Efekt: każda zmiana od razu widoczna. M · projektant-ui, programista.
- **P4 Losuj imię 🎲** obok pola: pule imion fantasy (męskie i żeńskie brzmienia), od razu sprawdzone na serwerze.
  Podpowiedź: „Wpisz imię bohatera”. S · programista, pisarz.
- **P5 Teksty klas po ludzku.** Linia karty = styl gry („Pierwszy w szeregu, przyjmuje ciosy”), statystyki pod (i).
  „Tank” → „Obrońca”. Jedna nazwa czwartej klasy wszędzie. S · pisarz.
- **P6 Przełącznik awatara w kreatorze**: „Strój gry | Mój awatar” nad podglądem, a podgląd pokazuje wybraną
  opcję. Efekt: zgodnie z decyzją z 2026-12-11 i bez niespodzianki po wejściu. S–M · programista.
- **P7 Płatne opcje bez ślepego zaułka.** Zostają (decyzja 2026-12-07), ale „Utwórz” z płatną opcją pyta: „Zdjąć
  płatne opcje i utworzyć?” [Tak] [Kup]. S · programista.
- **P8 Karty postaci z wizerunkiem.** Na karcie nieruchomy podgląd postaci (stoi, nie kręci się), ramka drewniana.
  Kłódki slotów 4–5 mniejsze, bez wielkiej ceny, póki gracz ma wolne miejsca. M · programista, projektant-ui.
- **P9 Domyślny wygląd dla klasy.** Każda klasa startuje z dobranym zestawem (np. Wojownik: sylwetka „Heroiczna”,
  zarost; Mag: dłuższe włosy). Pierwszy podgląd od razu wygląda „bohatersko”. S · projektant-ui (sprawdzić w Play).

## Co zostawić
- Bogate opcje twarzy, oczu, fryzur i 7 suwaków ciała. Płatne są na końcu list, a „Losuj” bierze tylko darmowe.
- Podgląd obraca się tylko ręką, a na zakładce Twarz kamera sama podjeżdża do głowy i obraca twarz do przodu.
- Imię sprawdzane na żywo (błąd od razu, dostępność po 0,45 s), Enter tworzy postać.
- Stopka z imieniem i „Utwórz” zawsze na ekranie. Usuwanie postaci wymaga wpisania imienia (bezpieczne).
- Ekran wczytywania przykrywa listę i wejście do świata. Na telefonie przyciski „Graj” / „Usuń” nie uciekają z karty.

## Pytania do właściciela
1. Czwarta klasa: „Kapłan” (tak jest w grze) czy „Kleryk”? Rekomendacja: jedna nazwa wszędzie. W grze jest „Kapłan”,
   więc najmniej pracy to zostawić „Kapłan”.
2. Czy po „Utwórz” od razu wchodzić do gry? Rekomendacja: tak, „Utwórz i graj” (P2).
3. Czy przełącznik „Mój awatar Roblox” ma być już w kreatorze? Rekomendacja: tak, domyślnie „Strój gry” (P6).

## Technicznie
- `src/client/UI/Screens/CharacterSelect/init.luau`: lista slotów (`Config.MaxCharacters` = 5, `FreeCharacters` = 3),
  `OnDone` (318–323) wraca do listy i daje komunikat `charSelect.created`; `play()` 92–107.
- `.../CharacterSelect/Creator.luau`: `classCard` (Shade 116–121: przezroczystość 0,15/0,25/0,3), `CARD` 220×270 (55),
  `LookPreview` bez `Avatar` (375–389), na dotyku `LookPicker` LayoutOrder 1 nad podglądem (351–355, 404), `create()`
  248–273 (komunikat `look.error.locked`).
- `.../CharacterSelect/SlotCard.luau`: karta = emblemat + teksty, bez podglądu; zablokowane sloty 237–301.
- `src/client/UI/Components/LookPreview.luau`: zakotwiczony manekin `AvatarBuild.previewFigure`, bez PreviewRig
  i bez broni (garderoba ma `Anim/PreviewRig`, `Vfx/PreviewFx`).
- `src/client/UI/Components/LookPicker.luau`: 4 zakładki, płatne opcje (lock + cena), „Losuj” / „Domyślny”.
- `src/shared/Logic/WorldLayout.luau` 537–594: telefon: nagłówek 78 + stopka 30 + stopka kreatora 72 → przewijanie ok. 210 px.
- `src/shared/Data/ClassLooks.luau` 325–494 (listy, `paid`), `DEFAULT_LOOK` 541. Teksty: `pl.luau` 10–50, 5169–5172.
- `src/server/Services/CharacterService.luau` `createCharacter` (nie wpuszcza do świata), handler 574.
