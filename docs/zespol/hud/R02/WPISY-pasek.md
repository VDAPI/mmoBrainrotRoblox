# WPISY hud pasek (fala 2) dla dyrektor-tech i pakietów fali 3

Gałąź `zespol/hud/pasek-r02`. Definitions, Config, UiArtSheets, HudLayout: bez zmian (id `actionBar`, `potions`,
`castBar`, `expBar` już były; arkusze `ui_hudfx_01.png` i `ui_hudicons_01.png` z F0c).

## Lokalizacja (dopisane, blok `-- HUD R02 pasek` na końcu pl/en)
`hud.potion.wait` „{s} s”, `hud.cast.seconds` „{s} s”, `hud.cast.interrupted` „Przerwano” / „Interrupted”,
`hud.expLine` „Lv {level} · {pct}% · {exp} / {need}”. Klucze `hud.expPct`, `hud.expTooltip` nie są już czytane
(ExpBar ma jedną płytkę `hud.expLine`); do usunięcia przy porządkach.

## Logic/HudZones (liczby dla dyrektora, nie ruszałem)
- `ACTION_BAR`: pasek akcji na PC ma teraz na lewym końcu przełącznik zestawu 22 px i romb 10 px między 1–5 i 6–0
  (każdy + odstęp 6 listy). Propozycja: `ACTION_BAR.set = 22`, `ACTION_BAR.divider = 10`, w `actionBarWidth(false)`
  `+ set + gap + divider + gap` (PC 918 → 962; tablet/telefon bez zmian, bo grupa `Skills` jest tam ukryta). Do tego
  czasu pasek wystaje po 22 px poza strefę z każdej strony (pod portretem i celem, bez nakładania; ChatDock czyta
  prawdziwy pasek). Test `hudzones` (918) do poprawy razem z liczbą.
- `potions = 3` zostaje: grupa mikstur = 2 kule (życie + zasób klasy) + płaszcz jako trzecia, gdy konto ma czas
  płaszcza; bez płaszcza grupa ma `SIZE * 2 + 6`.
- `PhoneHud` mikstury 180×56: mieszczą 2 kule + płaszcz.

## API dla pakietu telefon (fala 3, MobileSkills)
- `Logic/SkillSlotState` (czysty, test `skillslotstate.spec`):
  `channel(element, range, resource) -> "weapon"|"range"|"resource"|nil` (jeden kanał: broń > zasięg > zasób);
  `remaining(state.skills, skillId, now) -> (own, gcd)`; `busyUntil(state) -> number` (zegar tylko do tej chwili);
  `total(char, skillId, state) -> number` (pełne odnowienie jak serwer, ≥ GCD); `view(hasSkill, own, gcd, total) ->
  { phase = "empty"|"ready"|"cooldown"|"global", left, fraction, globalFraction }`; `seconds(left, mark)` („6,2”, „39”);
  `dial(fraction) -> { hand, right, rightShown, left, leftShown }`; `cooling(own)` (błysk gotowości); `DIAL_ALPHA`.
- `Screens/Hud/CooldownDial (scope, { Fraction, Round?, Corner?, Hand?, ZIndex? })`: tarcza zegara wypełniająca
  rodzica (z atlasu `hudfx/clock_half`, do wgrania: UIGradient). Na okrągłym przycisku łuku `Round = true`.
- `Components/CostBadge.new(..., { Short = Computed<boolean> })`: czerwona płytka „brak zasobu”.
- `Components/BuildSetSwitch({ Compact = true, Height, ButtonWidth, Locked })`: kolumna I / II (kłódka w walce).
- Wzór użycia: `Hud/SkillBar.luau` (Heartbeat ustawia `now` tylko do `busyUntil + 0,1`, `total` bez `now`).

## Uwagi dla innych pakietów
- **postac** (`AutoGroup`): płaszcz jest teraz trzecią kulą na pasku akcji (`Hud/LureSlot`, PYTANIA 7); `LureButton`
  w popoverze Auto to duplikat — do usunięcia u Ciebie (testy `hudtips`, `hudzones` czytają `LureButton`: poprawić razem).
- **telefon**: `Hud/init` wiąże ramkę `ActionBar` jako `actionBar` (`hide = false`). Na telefonie ta ramka trzyma
  tylko mikstury, więc gdy `MobileSkills` zarejestruje się jako `actionBar`, zmień tę linię (np. wiązać tylko na PC)
  — inaczej obie rejestracje nadpisują `HudSlots.Bound`. Mikstury mają też własne `potions` (`place = false`: skala
  i ukrycie, miejsce w pasku).
- `CostBadge.OVERHANG` (czyta `Hud/PoolLabel`): płytki kosztu na pasku stoją już w dolnym rogu, nie nad slotem;
  PoolLabel może zejść o tę wartość niżej (plik nie mój).
- `Hud/LevelUpBanner` (komunikaty): pasek EXP sam błyska złotem przy awansie (1,2 s); medal z nagrodami jest Twój.

## DECYZJE (propozycja)
- 2026-12-15 HUD R02 pasek: odnowienie jako tarcza zegara (ciemny klin ~60% + jasna wskazówka, sekundy 20 px),
  globalne tylko cienkim bursztynowym obwodem bez cyfr; jeden kanał stanu: zła broń (szarość + znak) > zasięg
  (czerwony klawisz + kreska u góry) > zasób (czerwona płytka kosztu + przygaszenie).
- 2026-12-15 HUD R02 pasek: koszt na płytce 12 px w lewym dolnym rogu slotu, klawisz w prawym dolnym (zmienia
  2026-10-21: koszt w lewym górnym, pół nad ramką); grupy 1–5 / 6–0 z rombem, przełącznik zestawu I/II na lewym
  końcu paska (szary z kłódką w walce).
- 2026-12-15 HUD R02 pasek: mikstury = 2 okrągłe kule (Z życie, X zasób klasy), poziom płynu = ile zostało (pełna od
  10), liczba na płytce, „0” na czerwono, odnowienie tarczą z „4 s”; płaszcz V trzecią kulą na pasku (zmienia
  2026-12-11), cyfra jakości tylko w dymku.
- 2026-12-15 HUD R02 pasek: linia rzucania z ikoną w pierścieniu, sekundami i jasną krawędzią; „Przerwano” na czerwono
  0,5 s. EXP: kreski co 10%, jasny odcinek ostatniego zysku (2 s), jedna płytka na najechaniu, złoty błysk przy awansie;
  kostka lodu (emoji) zamieniona na płytkę z rombem.

## SESJE (propozycja)
- HUD R02 pasek: `Logic/SkillSlotState` (+ `tests/skillslotstate.spec`), `Screens/Hud/{SkillBar, CooldownDial (nowy),
  PotionBar, LureSlot (nowy), CastBar, ExpBar}`, `Components/{CostBadge (Short), BuildSetSwitch (Compact, Locked)}`,
  `Hud/init` (1 linia: `HudSlots.bind` paska akcji), Localization (4 klucze).

## PROGRESS (niedokończone)
- Brak przeglądu w Studio: tarcza zegara (obie ścieżki: obracany obraz w ramce z ClipsDescendants po wgraniu
  `ui_hudfx_01.png` i UIGradient do tego czasu), maska płynu kul, szerokość paska z przełącznikiem i rombem.
- Kłódka zestawu czyta `Notify.InCombat()` (trafienie w ostatnich sekundach), nie stan walki serwera; serwer i tak
  odmawia (`paths.error.combat`).
