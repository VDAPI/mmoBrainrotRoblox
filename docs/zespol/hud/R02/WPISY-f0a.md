# WPISY F0a + F0b-2 (tokeny rodziny A, kontrolki wspólne), gałąź `zespol/hud/f0a-r02`

Pliki wspólne, które wpisuje dyrektor-tech na końcu fali.

## Localization
- Brak nowych kluczy. Listwa „Lv 42” na slocie używa istniejącego `hud.level` („Lv {level}”, pl i en).

## DECYZJE (propozycje wpisów, 1–3 linie)
- R02 F0a: rodzina A „Żelazo i bursztyn” w `Data/UiPalette`: `paper` = granatowa deska (#1E2230), `iron` = granatowe
  żelazo HUD z bursztynowym rantem (#1B2230, rant #B98A4A), `wood` = ciemny dąb, `stone` = zimny kamień, główny
  przycisk bursztynowy (`accent` #C9862F, ciemny tekst) zamiast zielonego z 2026-12-09 (P3). Nowe role: `accent`,
  `brass.light/dark`, `itemTip.delta`, `upgrade` (+N), `badge` (▲, nowe, czeka, pilne, „Lv”), `glow`, `slot`,
  `resource.shield/heal`. `BarGhostHold` 0,35 → 0,6 s.
- R02 F0b-2: stany slotu (najechanie, zaznaczenie, cel upuszczenia) to obwód 5 px NA ZEWNĄTRZ slotu, ramka rzadkości
  zostaje zawsze; rzadkość ma własny kształt (`Logic/RarityFrame.shape`: zwykły gładki, unikatowy 2 ćwieki po
  przekątnej, heroiczny 4 ćwieki + rant, legendarny okucia + romb + światło, mityczny okucia z koronką + klejnot +
  oddech). „Związany” = pierścień ◎ zamiast klucza.

## JAK-DODAC (propozycja hasła „kontrolka ustawień”)
- 2–3 opcje → `Components/Segmented` (`Options`, `Selected`, `OnChange`); 4+ → `Select`; wł./wył. → `Toggle`;
  liczba → `Slider` z `ShowValue`, `Ticks`, `Format`, a zapis na serwer w `OnRelease` (raz po puszczeniu, limit
  `SetSetting`).
- Przycisk z powodem blokady: `Button{ Disabled, Reason }` (linia pod przyciskiem, zostaw ~19 px miejsca); z ceną:
  `Button{ Variant = "price", Price = Format.number(n), PriceCurrency = "gold", PriceShort = brak }`.
- Slot: `ItemSlot{ IsNew, Better }` (✽ prawy-górny, ▲ lewy-dolny); siatki slotów: odstęp ≥ `Theme.RarityFrame.Gap`
  (6 px), bo obwód stanu wychodzi 5 px poza slot.
- `IconButton{ Urgent | Count | Spark, KeyInTip }` (jeden znak w rogu; klawisz w dymku zamiast plakietki).
- `Bar{ Shield, Heal, Pill }`; `ArtIcon{ Disabled }`.

## Dla innych pakietów (nie moje pliki)
- `Hud/SprintButton`, `Hud/MountButton`, `Hud/AttackButton` kładą `Theme.Iron.Text`/glif na `Theme.Iron.Accent`:
  akcent jest teraz bursztynowy, jasny tekst na nim ma ~2,5:1 → użyć `Theme.Iron.AccentText` (pakiety pasek/telefon).
- `Screens/GameMenu` (pakiet kontrolki): Toggle/Segmented/Select/Slider są gotowe.
- `SelectableSlot` (pakiet sloty) ma własną kopię znacznika zaznaczenia; ItemSlot rysuje teraz obwód na zewnątrz.
