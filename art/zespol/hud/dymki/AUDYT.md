# hud.dymki: audyt R01 (2026-12-15)

## Teraz
- Dymek przedmiotu (`Components/ItemTooltip`): granatowy panel, niebieska rama 2 px, nagłówek (ikona 44, nazwa w kolorze rzadkości, „Typ: …”), pod nim linie z `Logic/TooltipModel`; szer. 340.
- Porównanie: po każdej liczbie różnica w tekście „(+2)” / „(-2)” / „(=)” (`TooltipModel.luau:325-333`); na PC obok drugi panel „Założone” (`ItemTooltip.luau:900-915`).
- Widok skrócony pokazuje każdą statystykę z różnicą; Alt / „Więcej ›” dokłada zakresy, skład DPS, opis cechy (decyzja 2026-12-09). Wylosowana linia łączy się ze statystyką bazową (`TooltipModel.mergeStats`).
- Dymek prosty (`Components/Tooltip`) i (i) (`Components/InfoTip`): jedna etykieta tekstu na żelazie z mosiężną linią (`Tooltip.luau:220,246`, `InfoTip.luau:312-317`).
- Dymek umiejętności: zwykły tekst z `SkillInfo.tooltip` w tym samym prostym dymku, bez ikony i bez układu.
- Telefon: dymek przedmiotu na połowie ekranu z dala od slotu, „Więcej ›” przypięte; prosty dymek po przytrzymaniu 0,45 s, szczegóły po 1,2 s (`Tooltip.luau:32-33`).
- Pozycję liczy `Logic/Popover` (przy kursorze, odbicie przy krawędzi, omija pasek akcji okna). Działa dobrze.

## Problemy (od najważniejszego)
1. **Różnica wtopiona w tekst.** „+38 (+12)” obok „+6,0% (+2,0%)”: kolumny nie trzymają linii, oko skacze, „(=)” to szum. WoW/Lost Ark: strzałka i liczba w stałym miejscu.
2. **Brak werdyktu.** Gracz musi zsumować 8 różnic w głowie; gra już liczy `ItemScore` (karta „Lepszy przedmiot”), a dymek tego nie mówi.
3. **Trzy różne wyglądy dymków.** Przedmiot granat+niebieski, prosty i (i) żelazo+mosiądz, umiejętność goły tekst. Nie wygląda jak jedna gra.
4. **Telefon nie ma porównania z założonym** (`ItemTooltip.luau:905`: na dotyku `wornShown = nil`); są same różnice, nie da się zobaczyć, co się zdejmuje.
5. **Nagłówek przewija się razem z treścią** (`headerBox` w `ScrollingFrame`, `ItemTooltip.luau:1071`): przy długim dymku na telefonie znika nazwa przedmiotu.
6. **Rzadkość słabo widać.** Rama całego dymka zawsze niebieska (`:1088`), rzadkość tylko na krawędzi nagłówka (`:985`); legendarny i zwykły wyglądają prawie tak samo.
7. **Ukryty gest na telefonie:** szczegóły po 1,2 s przytrzymania bez żadnego znaku, że trzeba trzymać dalej.
8. **Sprzeczna zasada:** UI-ZASADY §2 „skrócony dymek: najwyżej 10 linii”, a decyzja 2026-12-09 „każda statystyka”; legendarny ma 12+ wierszy.

## Propozycja
- **P1 (M)** Wiersz statystyki jako siatka: nazwa | wartość (żółta) | różnica w stałej kolumnie „▲12 / ▼6”, „=” szare i ciche. Linia utracona: przekreślona nazwa, „—”, „▼15”.
- **P2 (S)** Werdykt w nagłówku: „▲ LEPSZY” / „▼ GORSZY” z `ItemScore` (ten sam wynik co karta „Lepszy przedmiot”).
- **P3 (M)** Tablica wartości głównej: duży DPS (Merriweather 26) z różnicą, obok obrażenia i szybkość. Na pancerzu: pancerz.
- **P4 (M)** Jedna rodzina dymków: granat + niebieska rama (decyzja 2026-12-08) także dla prostego, (i) i umiejętności; kute narożniki w kolorze rodziny HUD. Nagłówek z paskiem rzadkości (górna kreska + poświata ikony). Dymek umiejętności: ikona, ranga jako romby, koszt/odnowienie/zasięg jako znaczniki, 1 zdanie; Alt: obszar, rzucanie, następna ranga, progi 5/10.
- **P5 (S)** Nagłówek przypięty nad przewijaną treścią; cecha i efekt legendarny jako małe karty z ikoną; ◆ oznacza linie wylosowane i wylosowaną część w scalonym wierszu.
- **P6 (M)** Telefon: przycisk „⇄ Założone” (44 px) w nagłówku przełącza ten sam dymek na założony przedmiot; przytrzymanie pokazuje pierścień, który napełnia się do 1,2 s (szczegóły).
- Wariant B (L): jeden szeroki panel porównania z kolumnami Założone · Ten · ±, pasek „7 lepiej · 1 gorzej”, wstęga rzadkości z ikoną; zastępuje dwa panele, działa też na telefonie.

## Co zostawić
- Kolory `UiPalette.itemTip`, szerokość 340, Popover i całą logikę miejsca, widoki compact/more z 2026-12-09, scalanie statystyk, „Założone” obok na PC, „Więcej ›” przypięte na dotyku, blokady (`blockWhile`, modal).

## Pytania do właściciela
1. Dwa panele obok siebie (makieta_pc) czy jeden panel z kolumnami (wariant_b)? **Rekomendacja:** dwa panele na PC (znane z WoW, już działa), kolumny tylko na telefonie zamiast „⇄”, jeśli ⇄ okaże się niewygodne.
2. Limit 10 linii skróconego dymka (UI-ZASADY §2) skreślić dla statystyk? **Rekomendacja:** tak (zmienia zasadę na rzecz decyzji 2026-12-09): limit liczy tylko linie poza statystykami.

## Wdrożenie
- Pliki: `UI/Components/ItemTooltip.luau` (wiersz siatki, werdykt, nagłówek poza ScrollingFrame, ⇄ na dotyku), `Logic/TooltipModel.luau` (różnica jako osobne pole `delta` zamiast rich textu „(+2)”; rola `verdict`), `UI/Components/Tooltip.luau` i `InfoTip.luau` (kolory `Theme.ItemTip`, pierścień przytrzymania), `UI/SkillInfo.luau` (części zamiast tekstu: ikona, znaczniki, zdanie), `Data/UiPalette.itemTip` (+`delta.same` ciemniejsze), `Localization` („Lepszy”, „Gorszy”, „⇄ Założone”).
- Wspólne: 9-slice ramki dymka z narożnikami (atlas UI, wątek `hud.ikony`), `RarityFrame` dla paska rzadkości.
- Ryzyka: zmiana formatu linii w `TooltipModel` rusza `tests/tooltip.spec.luau` i limity `TextCaps`; werdykt musi liczyć to samo co karta „Lepszy przedmiot” (inaczej sprzeczne komunikaty). Treść statystyk należy do wątku plecaka: tu tylko rama i układ.

## Poprawki po krytyku
- Rama, nagłówek, narożniki i podpis „Założone” biorą kolor rzadkości (paleta ramek z `hud.sloty`); legendarny/mityczny: ramka 2 px + poświata ~12 px na górnej krawędzi; niebieski tylko Heroiczny (**zmienia decyzję z 2026-12-08**: granatowe wnętrze zostaje, niebieska rama już nie dla wszystkich). Werdykt „▲ LEPSZY” jako plakietka na górnej krawędzi.
- makieta_pc / wariant_b: plecak w ramie `hud.okno` ze slotami `hud.sloty`; kursor na wskazanym slocie, dymek wyrasta przy jego lewej krawędzi z dziobkiem na wysokości slotu; para Założone + nowy sklejona (4 px), góra równa.
- Wstęga wariantu B w kolorze rzadkości, napis 14 px; nagłówki tabeli, DPS, klawisze, podpisy min. 12 px, szare podpisy rozjaśnione.
- Zero emoji: ikony przedmiotów = sloty rzadkości, cechy/koszty = rycinowe glify SVG (`dymki.js`), ikony menu i umiejętności z `ikony/svg/A`.
- Telefon: objaśnienia i plakietka rodziny nad oknem (poza siatką), ostatni wiersz pełny + cień przewijania 16 px nad „Więcej ›”. Zbliżenie: dodany rząd 5 ram rzadkości.
