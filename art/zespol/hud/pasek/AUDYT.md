# hud.pasek: audyt (R01, 2026-12-15)

## Teraz
- PC: 10 slotów 56 px (1–9, 0), odstęp 6, przerwa, 3 mikstury, przerwa, wierzchowiec H. Razem ~906 px na 1280, czyli 71% szerokości
  (`HudZones.luau:144`, `:383-392`). Czat w lewym dolnym rogu kończy się przed paskiem, więc ma ~170 px (`HudZones.chat`).
- Slot: ikona, koszt w lewym górnym rogu (decyzja 2026-10-21), klawisz w prawym dolnym, odnowienie to ciemny pas rosnący od dołu
  z sekundami (`SkillBar.luau:265-297`), błysk po końcu prawdziwego odnowienia (`:121-138`).
- Brak zasobu: czerwona zasłona w kolorze życia; poza zasięgiem: szara zasłona i czerwony klawisz; zły żywioł: szara zasłona
  (`SkillBar.luau:201-239`, `:300-304`).
- Mikstury: 3 sloty (życie Z, mana X, energia X), klawisz wspólny dla many i energii (`PotionBar.luau:47-51`, `:261-263`,
  `Data/Keybinds.luau:45-49`). Uwaga: brief pisze Q/X, w grze jest Z/X (Q zdejmuje cel).
- Płaszcz Przynęty (V) stoi w lewym górnym rogu pod eliksirami, nie na pasku (`LureButton.luau:1-7`).
- Zestaw I/II przełącza się tylko w oknie Umiejętności i postaci (`BuildSetSwitch.luau:1-5`); na HUD nie widać, który działa.
- Linia rzucania: 360×26 nad paskiem, sam napis i niebieskie wypełnienie, czerwone przy celowaniu; bez ikony, czasu i stanu
  „przerwano” (`CastBar.luau:100-136`). Telefon: 220 px pod celem (`PhoneHud.luau:192`).
- EXP: 10 px na całą szerokość, procent tylko po najechaniu (decyzja 2026-10-31), dymek „Doświadczenie: x / y”
  (`init.luau:999-1050`). Awans: słup światła i toast (`EffectsController`), na pasku nic.

## Problemy (od najważniejszego)
1. **Globalne odnowienie prawie niewidoczne.** Ułamek = pozostało / pełne odnowienie umiejętności (`SkillBar.luau:105-118`), więc
   0,5 s na czarze 8 s to 6% wysokości slotu, bez sekund (`:283`). Gracz nie wie, czemu klawisz „nie działa”.
2. **Pionowy pas odnowienia** czyta się gorzej niż zegar (WoW, Lost Ark): przy 80–100% zasłania ikonę, nie widać „ile jeszcze”.
3. **Brak many wygląda jak obrażenia.** Czerwona zasłona w kolorze życia na całej ikonie; zasłony zasięgu, zasobu i żywiołu
   mogą leżeć jedna na drugiej (wszystkie ZIndex 2) i dają brudną szarość.
4. **Zawsze jeden martwy slot mikstury.** Klasa ma manę albo energię, nigdy obie, a pasek pokazuje 3 sloty z dwoma „X”.
5. **Płaszcz V daleko od palca i oka**, choć to akcja z klawiszem i odnowieniem.
6. **Pasek za szeroki** (71%): ściska czat; 10 slotów w jednym ciągu bez grup trudno policzyć wzrokiem (który to „7”?).
7. **Linia rzucania nie mówi, ile zostało** i znika bez śladu przy przerwaniu.
8. **EXP bez rytmu**: bez kresek nie da się ocenić „ile do poziomu”, zysk z potwora jest niewidoczny, awans nie ma chwili na pasku.

## Propozycja
- **P1 (M)** Odnowienie jako tarcza zegara (ciemny wycinek + jasna wskazówka) i sekundy; globalne jako cienki bursztynowy
  obwód wokół wszystkich gotowych slotów, bez cyfr. Błysk po końcu bez zmian.
- **P2 (S)** Jeden kanał na stan, bez nakładania: zasób = płytka kosztu na czerwono + ikona przygaszona; zasięg = czerwony
  klawisz + czerwona kreska u dołu; zła broń = szarość + znak w rogu. Kolejność: broń > zasięg > zasób.
- **P3 (M)** Grupy 1–5 i 6–0 z kutym rombem między nimi; przełącznik zestawu I/II przy lewym końcu paska (w walce szary
  z kłódką). Kute końce listwy, żelazo z bursztynowym rantem.
- **P4 (S)** Mikstury: 2 okrągłe flakony (Z życie, X zasób klasy w jego kolorze), licznik w rogu, „0” na czerwono.
  Płaszcz V jako trzeci flakon, gdy konto ma płaszcz (zmienia decyzję z 2026-12-11 o miejscu przycisku).
- **P5 (S)** Linia rzucania: ikona czaru w kółku, nazwa, sekundy po prawej, jasna krawędź postępu; „Przerwano” na czerwono 0,5 s.
- **P6 (M)** EXP: kreski co 10%, jasny odcinek ostatniego zysku (gaśnie po 2 s); po najechaniu jedna płytka
  „Lv 37 · 63,4% · 12 340 / 19 460”. Awans: pasek błyska złotem, nad paskiem herb „Poziom 38 · +1 punkt umiejętności” na 2,5 s
  (w kolejce `Notify` razem z hud.komunikaty, zamiast toastu).
- Wariant B (L): dwa rzędy (1–5 duże na dole, 6–0 mniejsze nad nimi), flakony-kule po bokach z poziomem płynu, poziom w herbie
  z pierścieniem EXP. ~560 px zamiast ~900, czat dostaje ~320 px.

## Co zostawić
Koszt w lewym górnym rogu i klawisz w prawym dolnym (decyzje), błysk gotowości, sekundy „2,5” z przecinkiem, krótki dymek
z resztą pod Alt (`SkillInfo`), czerwony kolor celowania, przeciąganie i prawy klik czyszczący, łuk umiejętności na telefonie.

## Pytania do właściciela
1. Jeden rząd (A, jak w WoW) czy dwa rzędy z flakonami (B, węższy, więcej miejsca na czat)? Rekomendacja: A teraz (mniej zmian,
   klawisze 1–0 w linii jak na klawiaturze), B wrócić, jeśli czat będzie za wąski.
2. Płaszcz V na pasku obok mikstur zamiast w lewym górnym rogu? Rekomendacja: tak, to akcja z klawiszem i odnowieniem.

## Wdrożenie
- `Screens/Hud/SkillBar.luau`: tarcza zegara (Roblox nie ma conic: dwa półkola z `ClipsDescendants` + `Rotation`, albo
  32 klatki w atlasie UI), osobny pierścień globalnego odnowienia (`state.gcd`), stany P2 zamiast trzech zasłon.
- `Components/CostBadge.luau`: stan „brak” (czerwona płytka). `Screens/Hud/PotionBar.luau`: `KINDS` → 2 sloty (zasób klasy).
  `Screens/Hud/LureButton.luau`: wariant slotu na pasek (`LureTouchButton` na telefonie bez zmian albo w pudełku mikstur).
- `Logic/HudZones.luau`: `ACTION_BAR.potions = 2` + slot płaszcza, `actionBarWidth`, specy układu; `Logic/PhoneHud` `potions`.
- `Screens/Hud/CastBar.luau`: ikona, czas, stan przerwania (gałąź zniknęła przed `endsAt` = przerwane).
- `Screens/Hud/init.luau` (expBar): kreski, odcinek zysku, chwila awansu; `Components/BuildSetSwitch.luau`: wariant „iron
  compact” I/II. Wspólne: `Theme` (kolor obwodu), nowe klucze `Localization` (`cast.interrupted`, `hud.expLine`, `hud.levelUp`)
  przez WPISY przy wdrożeniu.
- Ryzyka: wydajność tarczy zegara na 10 slotach co klatkę (aktualizować tylko trwające odnowienia); szerokość A na wąskich
  ekranach PC; znak 🚫 nie jest w czcionkach Roblox (`tests/glyphs.spec`), w grze ikona z atlasu.

## Poprawki po krytyku (R01, druga próba)
- Ikony umiejętności: rycinowe symbole SVG (`pasek.js`, 13 znaków: płomień, kometa, wybuch, wulkan, piorun, tarcza, śnieżynka, wir, świeca, aureola, łuk, zakaz, kaptur) w kolorze żywiołu na kaflu z ciemnym gradientem żywiołu, wewnętrzny cień 6 px, kontur 2 px. Płaszcz, wierzchowiec i atak z `ikony/svg/A`. Zero emoji.
- Klawisz i koszt 12 px na plakietkach (#0B0F18 ~90%, obrys 1 px), koszt przeniesiony na dolny lewy róg (zmienia decyzję z 2026-10-21: nic nie wisi nad ramką). Licznik ładunków i przełącznik I/II też 12 px. Kreska „poza zasięgiem” u góry slotu.
- Kule mikstur z wariantu B są teraz w wersji głównej (76 px), na zbliżeniu i na telefonie (52 px); liczba na plakietce nad płynem, odnowienie jako tarcza z „4 s”.
- Wariant B: dok podniesiony o 12 px, herb „37” i pierścień EXP w całości na ekranie, cyfra „9” nad płynem.
- Zbliżenie: sekcja EXP skrócona o ~120 px (dymek najechania obok paska, herb awansu w rzędzie), arkusz 780 px.
