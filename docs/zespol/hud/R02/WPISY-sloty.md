# HUD R02 fala 1: sloty — wpisy do plików wspólnych

## DECYZJE (do dopisania na końcu `docs/DECYZJE.md`)
- R02 sloty: znacznik „nowy” ✽ liczy klient (`UI/SeenItems`, tylko sesja, bez zapisu): wszystko, co postać ma przy
  wczytaniu i co nosi, jest widziane; przedmiot dochodzący później jest nowy do najechania / stuknięcia / zamknięcia plecaka.
- R02 sloty: „lepszy” ▲ na slocie plecaka = `ItemScore.isUpgrade` wobec `ItemScore.replaced` (ta sama funkcja co
  porównanie w dymku i karta „Lepszy przedmiot”), przez `UI/SlotMarks`; nigdy na założonym ani na przedmiocie nie tej klasy.
- R02 sloty: zaznaczenie w `SelectableSlot` (sprzedaż, rozbiórka) to obwód poza slotem + mosiężny ✓; ramka rzadkości zostaje.
- R02 sloty: cena kafelka sklepu na ciemnej plakietce nachodzącej 4 px na ikonę, czerwona, gdy portfel nie pokrywa 1 sztuki;
  główny przycisk paska to wariant `price` przycisku (cena × ilość), gdy etykieta i cena się mieszczą, inaczej cena w linii.
- R02 sloty: glify pustych miejsc ekwipunku bez emoji i bez krzyży: ▽ ∩ ☆ ↑ ■ ◊ ○ ∏ ○ ▣ ∟ (do wgrania sylwetek).

## SESJE (sekcja na końcu `docs/SESJE.md`)
### HUD R02 fala 1: sloty
Zaznaczenie na zewnątrz slotu (SelectableSlot), ✽ nowy i ▲ lepszy w plecaku, lista „widziane” po stronie klienta,
plakietka ceny i przycisk z ceną w VendorShop, glify ekwipunku bez emoji, margines siatki plecaka na obwód 5 px.
Pliki: `UI/Components/SelectableSlot.luau`, `UI/Components/VendorShop.luau`, `UI/Screens/BackpackPanel.luau`,
`UI/Screens/CharacterWindow/Equipment.luau`, `UI/State.luau`, nowe `UI/SeenItems.luau`, `UI/SlotMarks.luau`;
test `tests/gearlayout.spec.luau` (plakietka ceny mieści najdłuższą kwotę).

## PROGRESS (Niedokończone)
- R02 sloty: brak przeglądu w Studio (obwód zaznaczenia przy krawędzi przewijanej siatki, plakietka ceny na kafelku).
- `ShopWindow` (sklep NPC) i `Wardrobe` wołają `VendorShop.shelf` / `bar` bez nowego, opcjonalnego argumentu `wallet`:
  tam cena nie czerwienieje przy braku złota (pakiet właściciela tych okien: dopisać portfel jako ostatni argument).
- Znaczniki ✽/▲ są tylko w plecaku (`BackpackPanel`); handel, poczta, skrzynia mogą je dostać przez
  `ItemSlot { IsNew = …, Better = … }` z `UI/SlotMarks` (te same odpowiedzi w każdym oknie).

## JAK-DODAC (propozycja hasła „znacznik slotu”)
- Znacznik na slocie przedmiotu (R02 sloty): `ItemSlot` przyjmuje `IsNew` / `Better` (UsedAs<boolean>); wartości z
  `UI/SlotMarks.isNew(use, item)` / `SlotMarks.better(use, item)`; „widziane” oznacza `UI/SeenItems.mark(item)`.
