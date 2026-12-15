# hud.sloty — audyt R01 (slot przedmiotu i ramki rzadkości)

## Teraz
- Jeden komponent `ItemSlot` (64 px, plecak 64/56 na dotyku, postać 72, kowal 84) w ~28 oknach: plecak, postać, sklep, kowal, handel, poczta, łup.
- Rzadkość (5 stopni z `Data/Rarities`): Zwykły szary 2 px, Unikatowy żółty 3, Heroiczny niebieski 3,5 + poświata, Legendarny pomarańczowy 4 + przebłysk, Mityczny czerwono‑różowy 4,5 + oddech. Ćwieki w rogach od Unikatowego, światło od dołu (`RarityFrame.luau`).
- Znaczniki: `+N` lewy‑górny, ilość prawy‑dolny, kłódka prawy‑górny, „związany” 🔑 lewy‑dolny, ⇄ transmog, klejnot żywiołu prawy‑dolny.
- Stany: zaznaczenie, zielona/czerwona podpowiedź upuszczenia, przezroczysta ikona przy przeciąganiu, złota zasłona „do sprzedaży”, czerwonawe tło, gdy nie możesz użyć.
- Animacje oszczędne: jeden zegar ~30 Hz, stoi przy niskiej grafice (dobre).

## Problemy (od najważniejszego)
1. **Zaznaczenie i podpowiedź upuszczenia kasują ramkę rzadkości.** Gdy trzymasz/zaznaczasz legendę, wygląda jak zwykły slot (`ItemSlot.luau:187-205`: Override zastępuje stroke, `front` ukryty).
2. **Brak „nowy” i „lepszy od założonego ▲” na slocie.** Porównanie jest tylko w dymku (`ItemTooltip.luau:222`), więc po walce trzeba najeżdżać każdy przedmiot. WoW/Lost Ark pokazują zieloną strzałkę od razu.
3. **Za wysoki poziom prawie niewidoczny:** tylko tło zmieszane 30% z czerwonym (`ItemSlot.luau:110,174`), bez wymaganego poziomu i bez szarej ikony. Na ciemnobrązowej desce ledwo widać.
4. **Rzadkość tylko kolorem i grubością** (różnica 2 → 4,5 px); przy 40 px i u daltonisty Unikatowy/Legendarny i Heroiczny/Zwykły zlewają się. Ćwieki są te same od Unikatowego do Mitycznego (`Logic/RarityFrame.luau` stud), brak kształtu „legendy”.
5. **„Związany” to 🔑 klucz** (`ItemSlot.luau:300`) — klucz czyta się jako „otwarte”, odwrotnie niż znaczy. `+N` ma jeden kolor dla +1 i +9 (`ItemSlot.luau:247`).
6. **Puste miejsca ekwipunku na glifach** do czasu załadowania grafik: ⛸ łyżwa jako buty, ⛑ hełm ratownika, 🥋 kimono (`CharacterWindow/Equipment.luau:42-52`).
7. **Ten sam znacznik „zaznaczone” w dwóch kopiach** (`ItemSlot.luau:270-295` i `SelectableSlot.luau:51-73`) — rozjadą się przy pierwszej zmianie.
8. Zestaw makiet `_kit/kit.css` ma złe kolory rzadkości (Unikatowy zielony) — do poprawy przez `hud.rodzina`; tu używam kolorów z gry.

## Propozycja
- **P1 (M) Stany na zewnątrz.** Zaznaczenie, najechanie, cel upuszczenia = obwód 5 px poza slotem (jasny / zielony / czerwony) + uniesienie o 2 px; ramka rzadkości zostaje zawsze.
- **P2 (M) Kształt rzadkości.** Zwykły bez ozdób · Unikatowy 2 ćwieki po przekątnej · Heroiczny 4 ćwieki + poświata · Legendarny złote okucia narożników + romb u góry + zewnętrzne światło · Mityczny okucia z koronką i klejnotem u dołu + oddech. Czytelne w szarości i przy 30–40 px (`zblizenie.png`). Jedna grafika 9‑slice na stopień w atlasie (5 × 128 px).
- **P3 (S) Gramatyka narożników:** ↖ `+N` · ↗ nowy ✦ albo kłódka · ↙ lepszy ▲ albo związany (ogniwo łańcucha zamiast klucza) · ↘ ilość albo żywioł. Najwyżej 2 znaczniki naraz, reszta w dymku.
- **P4 (S) Nowy i lepszy.** ✦ znika po najechaniu/otwarciu plecaka; ▲ gdy przedmiot ma wyższą „siłę” od założonego w tym miejscu (ta sama liczba co dymek).
- **P5 (S) Za wysoki poziom / nie ta klasa:** ikona w szarości + czerwona listwa „Lv 42” / „⊘” na dole slotu.
- **P6 (S) `+N` rośnie:** +1–3 kremowy, +4–6 złoty, +7–9 płonąca plakietka. Kafelek sklepu: cena na plakietce pod slotem, czerwona przy braku złota, przekreślona przy promocji.
Wariant B (`wariant_b.png`): jedna kuta oprawa + klejnot rzadkości u góry i barwna listwa u dołu — spokojniejszy, ale z daleka słabszy. Rekomenduję A.

## Co zostawić
- Jeden komponent i jedno miejsce rysowania ramki (`RarityFrame`), skalowanie do rozmiaru slotu, kolory z `Data/Rarities`.
- Przebłysk legendy i oddech mitu z jednym zegarem i zatrzymaniem przy niskiej grafice.
- Dotyk: stuknij = zaznacz, stuknij cel = przenieś, przytrzymaj = menu (`DragDrop.luau`); 56 px na telefonie.

## Pytania do właściciela
1. Ramki A (okucia i ćwieki, mocniejsze) czy B (klejnot u góry, spokojniejsze)? **Rekomendacja: A**, bo rzadkość ma być czytelna z daleka.
2. Czy „lepszy ▲” ma liczyć się automatycznie wg siły przedmiotu (jak dymek)? **Rekomendacja: tak**, bez ustawień.

## Wdrożenie
- Pliki: `Components/RarityFrame.luau` (okucia jako ImageLabel 9‑slice z atlasu UI, rysunek kodem do czasu wgrania), `Logic/RarityFrame.luau` (kształt per stopień), `Components/ItemSlot.luau` (stany na zewnątrz, nowe znaczniki, listwa poziomu), `SelectableSlot.luau` (użyć znacznika z ItemSlot), `CharacterWindow/Equipment.luau` (sylwetki zamiast glifów), `Data/UiPalette.luau` (kolory `+N`, ▲).
- Nowe: znacznik „nowy” wymaga pola „widziane” w stanie klienta (lista uid, nie zapis na serwerze); ▲ z tej samej funkcji co porównanie w `ItemTooltip`.
- Ryzyka: (1) obwód 5 px poza slotem potrzebuje odstępu ≥ 6 px w siatkach (plecak ma 6 — ok, sklep 6, sprawdzić handel i pocztę); (2) okucia poza krawędzią slotu przycinają się w `ClipsDescendants` list — trzymać je w 4 px wewnątrz albo wyłączyć przycinanie wiersza.

## Poprawki po krytyku
- Ikony przedmiotów: 30 rycinowych SVG w `sloty.js` (kremowy metal z konturem i grawerem; kolor tylko dla płynu, klejnotu, żywiołu, zieleni), `data-ic="sword"` zamiast emoji we wszystkich 5 planszach; kursor przeciągania to też SVG.
- Plecak (makieta_pc, wariant_b) w ramie `hud.okno` (dąb ze słojami, mosiężne okucia): zakładki Wszystko 26 / Broń / Zbroja / Zużywalne / Surowce, licznik 26/40 z paskiem, stopka Sortuj + Sprzedaj śmieci; zero pustych pigułek.
- Zwykły: ramka 2,5 px, o ~15% jaśniejsza. Heroiczny: wewnętrzny rant 1 px #9CC4FF i tło o ton jaśniejsze.
- Znaczniki ▲ i „związany” 0,3×slot, glif ~0,21×slot (≥12 px przy 56–64 px); listwa „Lv 42” 0,2×slot; podpisy ≥12 px.
- `zblizenie.png` renderowane 1280×800, `stany.png` 1280×640 (wysokość plansz).
