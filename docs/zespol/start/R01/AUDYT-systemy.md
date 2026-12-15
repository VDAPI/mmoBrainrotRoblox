# Audyt: jak gra odsłania swoje systemy nowemu graczowi (start_systemy, R01)

Werdykt: pierwsze minuty są spokojne i dobrze prowadzone, ale po samouczku gra wysypuje wszystko naraz i potem prawie nic nie zapowiada. Lista odblokowań ma tylko 3 pozycje, a ich jedyny sygnał (toast) w walce potrafi przepaść.

## Stan teraz
- Samouczek (6 kroków) odsłania HUD po kawałku. Na starcie są portret, paski, minimapa, Cele, czat i zębatka. Plecak i Umiejętności pojawiają się przy kroku „plecak”.
- W pierwszej minucie gracz widzi około 6–7 rzeczy, ale każda po jego ruchu: baner strefy, 2–3 karty samouczka, rozmowę z kapitanem, scenę rozdziału (2 kwestie), 1–2 toasty. Nagroda dnia czeka do końca samouczka. Jest dobrze.
- Koniec samouczka (5–10 min): naraz pojawiają się Mapa, Questy, Smoczy Sklep, Grupa, Gildia, „⋯” z około 12 kafelkami, grupy tropiciela (dzienne, zlecenia), panel Minutniki i ☆ nagrody dnia z toastem. Nic nie jest podświetlone ani opisane. Karta mówi tylko „Gotowe. Questy poprowadzą cię dalej.”
- Każdy awans to seria toastów: „Poziom N”, „+1 pkt umiejętności”, co drugi poziom „+1 punkt ścieżki”, na 2–10 „Prezent za poz.”, na 10 i 20 toast odblokowania. Razem do 5 komunikatów.
- Lista odblokowań (toast i „!”) ma 3 pozycje: loch 10, wierzchowce 20, arena 20.
- Usługi w mieście (lekarka, kowal, portal) przedstawia fabuła na 1. poziomie. To dobry pomysł.
- Telefon: wszystko siedzi za ≡ (9 miejsc), więc ekran jest czysty. Teksty odblokowań mówią jednak „menu ⋯”, a na telefonie droga to ≡, potem ⋯.

### Poziom → co się odblokowuje → skąd gracz to wie
| Lv | Co | Skąd wie |
|---|---|---|
| 1 | ruch, quest, plecak, mikstura, atak, umiejętność | karty samouczka (dobrze) |
| 1 | lekarka, kowal, portal | questy fabuły (dobrze) |
| ~2 (koniec samouczka) | Mapa, Questy, Sklep ◆, Grupa, Gildia, „⋯”, nagroda dnia, dzienne, zlecenia | nic, przyciski po prostu się pojawiają; toast ☆ |
| 2 | punkty kierunków | toast „+1 punkt ścieżki” (inne słowo niż w oknie) i „!” |
| 3 | pierwsze błogosławieństwo (prezent) | toast prezentu, bez słowa po co |
| 3, 4, 6, 10, 12, 15, 20 | nowe umiejętności w puli | ogólny „+1 pkt umiejętności”, bez nazwy umiejętności |
| 5 | wysyłanie poczty | nic (błąd przy próbie) |
| 8 | Kamień Mapy | toast prezentu |
| 10 | pierwszy loch, skrzynia łowów | toast odblokowania (może przepaść) |
| 15 | koniec złotej strzałki fabuły | nic |
| 20 | wierzchowce, arena, turniej, zakładanie gildii, płatny zwrot rang, Mroczny Bór | toast i „!” tylko dla wierzchowców i areny, reszta nic |
| 70 | nagroda bossa świata | nic |
| dowolny | łowienie (wędka u rybaka), Auto (po zakupie), pety (sklep) | trzeba samemu znaleźć |

## Problemy (od najważniejszego)
1. **Wybuch po samouczku.** Około 5 przycisków na pasku, 12 kafelków w „⋯”, 2 grupy tropiciela i panel pojawiają się jednocześnie bez słowa. Gracz nie wie, co jest nowe ani od czego zacząć. Dowód: `HudReveal.luau:19-24` (wszystko poza plecakiem i umiejętnościami czeka na „full”), `ScreenController.luau:227` (kafelki tylko według samouczka), `HudBar.luau:37`.
2. **Toast odblokowania może przepaść.** Awans prawie zawsze wypada w walce. Toast „success” czeka w walce najwyżej 10 s, potem znika, a w kolejce stoją już 2–4 inne toasty z tego samego awansu. Na telefonie widać 1 linię naraz. Dowód: `NoticeQueue.luau:172,176,267-271`, `UnlockController.luau:49`, `EffectsController.luau:315`.
3. **„!” nowej funkcji żyje tylko do końca sesji.** Gracz, który wyjdzie po awansie, traci znacznik. Dowód: `MenuAttention.luau:21` (zwykła wartość, bez zapisu na koncie).
4. **Lista odblokowań jest za krótka.** Brakuje kierunków (2), poczty (5), zakładania gildii (20), końca darmowego zwrotu rang (20, bez ostrzeżenia na 19), bossa świata (70) i łowienia. Dowód: `Unlocks.luau:32-36`.
5. **Przyciski do rzeczy niedostępnych.** Arena jest w „⋯” od 1. poziomu, a ruszy dopiero na 20. Gildia stoi na pasku domyślnym, a założyć ją można od 20. VIP i „Co nowego” też widać od startu. Wierzchowce chowają się do 20, więc zasady się nie zgadzają. Dowód: `ScreenController.luau:100-106` vs `118-127`.
6. **Nowe okno nie ma ani zdania wprowadzenia.** Jednorazową wskazówkę przy pierwszym otwarciu mają tylko Osiągnięcia (`AchievementController.luau:234`, `achHint`). Kierunki, arena, wierzchowce i loch otwierają się bez słowa.
7. **Dziura 11–19 i przepaść na 20.** Między 10 a 20 nic nowego poza umiejętnościami. Na 20 przychodzi naraz 6 rzeczy. Potem nic nie jest zapowiadane aż do 100.
8. **Różne słowa.** Toast mówi „punkt ścieżki” (`pl.luau:1364`), okno mówi „Punkty kierunków” (`pl.luau:1309`).

## Propozycje
- **P1 Karta „Nowe!” zamiast toastu** (M, programista + projektant-ui). Odblokowanie idzie jako karta w rogu: ikona, 1 linia, przycisk „Pokaż”, który otwiera okno albo zapala złotą strzałkę. Karty nie usuwa walka (jak kartę legendy). Znacznik „!” zapisuje się na koncie do pierwszego otwarcia. Efekt: żadna nowa funkcja nie przepada.
- **P2 Jedna karta awansu** (M, programista + pisarz). „Poziom 10 · +1 umiejętność · +1 kierunek · Prezent: 2× Kamień Powrotu · NOWE: Loch”. Zastępuje 3–5 toastów. Na telefonie to 1 karta zamiast kolejki.
- **P3 Odsłanianie rozłożone w czasie** (M, projektant-ui + programista). Na koniec samouczka tylko Mapa i Questy. Sklep ◆ i Grupa od 3, Gildia na pasku od 10 albo po zaproszeniu, „⋯” bez kafelków zablokowanych. Każdy nowy przycisk 3 s pulsuje i ma dymek z 1 zdaniem („Mapa: świat i portale”).
- **P4 Pełna lista odblokowań** (S, programista + pisarz). Dopisać do `Unlocks.LIST`: kierunki 2, pierwsze błogosławieństwo 3, poczta 5, zakładanie gildii 20, łowienie przy kupnie wędki, boss świata 70 oraz ostrzeżenie na 19: „Od 20. poziomu zwrot rang kosztuje złoto”.
- **P5 Zdanie przy pierwszym otwarciu okna** (M, pisarz + programista). Wzór z `achHint`, rozszerzony na około 10 okien. Pasek z 1 zdaniem i ✕, zapis na koncie, szczegóły pod (i).
- **P6 Zapowiedź „Wkrótce”** (S, projektant-ui). W karcie awansu linia „Za 2 poziomy: wierzchowce i arena”. Zablokowany kafelek w „⋯” jest szary z 🔒 Lv 20 dopiero od 18. poziomu. Zmiękcza przepaść 20.
- **P7 Słowa i telefon** (S, pisarz). „punkt kierunku” wszędzie. Teksty odblokowań w wersji `.touch` mówią „≡ → ⋯”.

## Co zostawić
- Samouczek, który odsłania HUD krok po kroku i wstrzymuje nagrodę dnia (decyzja S155b).
- Fabuła jako wycieczka po usługach miasta (lekarka, kowal, portal).
- Zasadę „żadnych martwych przycisków” dla Auto, Krwawego Księżyca i poczty (widać je tylko, gdy coś czeka).
- Jedną kolejkę komunikatów i scalanie tych samych tekstów.
- Poziomy brane z danych systemów (`Unlocks.luau`), więc lista nie kłamie.

## Pytania do właściciela
1. Czy chować przyciski rzeczy niedostępnych (arena <20, zakładanie gildii, VIP) tak jak wierzchowce, a od 18. poziomu pokazywać je szare z 🔒? **Rekomendacja: tak.**
2. Jedna karta awansu zamiast kilku toastów? **Rekomendacja: tak**, bo dziś na telefonie część z nich ginie.
3. Pasek domyślny nowego gracza: Gildia od 1. poziomu czy dopiero od 10 albo po dołączeniu? **Rekomendacja: od 10 albo po dołączeniu**, a jej miejsce na początek zajmują Osiągnięcia.

## Technicznie
`src/shared/Logic/Unlocks.luau`, `src/client/Controllers/UnlockController.luau`, `src/client/UI/MenuAttention.luau`, `src/shared/Logic/HudReveal.luau`, `src/shared/Logic/HudMenu.luau`, `src/shared/Logic/HudBar.luau`, `src/client/Controllers/ScreenController.luau` (MENU, TILE_DEFS, BAR_VIEWS), `src/client/Controllers/EffectsController.luau` (progressToasts), `src/shared/Logic/NoticeQueue.luau` (HOLD, WAIT), `src/client/Controllers/LoginRewardController.luau`, `src/shared/Data/Tutorial.luau` (GIFTS), `src/client/Controllers/AchievementController.luau` (achHint), `src/shared/Data/Localization/pl.luau` (unlock.*, paths.toast.*, tutorial.*). Inne poziomy: `Config.Mount.minLevel` 20, `Data/Arena` MIN_LEVEL 20, `Data/GuildSkills` createLevel 20, `Config.PlayerMail.minLevel` 5, `Config.Onboarding.guideMaxLevel` 15, `Data/Recipes` błogosławieństwa 1/15/35/60, `Data/Bosses` loch 20−10.
