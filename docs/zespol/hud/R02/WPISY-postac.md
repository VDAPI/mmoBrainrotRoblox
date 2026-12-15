# WPISY hud postac (fala 2) dla dyrektor-tech i innych pakietów

Gałąź `zespol/hud/postac-r02`. Definitions, Config, UiArtSheets: bez zmian (bez nowego remote: tarcza z atrybutu
`Effects` postaci po stronie klienta). `Hud/init.luau` nietknięty (Portrait i AutoGroup wołane jak dotąd).

## Localization (dopisane w commicie, blok `-- HUD R02 postac` na końcu pl i en)
`hud.vip`, `hud.portrait.hp`, `hud.portrait.shield`, `hud.auto.part.lure|grind|potion`, `hud.auto.running`,
`hud.auto.idle`, `pvp.shield.toggle` (zastępuje w dymku `pvp.dot.toggle`; stary klucz zostaje, nikt go już nie czyta,
do usunięcia przy integracji).

## Nowe API
- `Components/PortraitFrame`: opcjonalne `Ring: boolean?` (żelazna obręcz medalionu wokół kafla: atlas
  `hudframes/medallion` 128 px z otworem 70, czyli kafel × 128/70; rysunek kodem, dopóki arkusz bez id) i
  `Warn: UsedAs<boolean>?` (obręcz czerwienieje). Ramka kosmetyczna chowa obręcz i rysuje się w tym samym otworze.
  Do użycia w `cel` (ramka celu z medalionem) i `grupa`.
- `Hud/Portrait` rejestruje `HudSlots.bind(scope, "portrait", root)`, `Hud/AutoGroup` `HudSlots.bind(scope, "auto",
  button)`; przycisk Auto idzie za przesuniętym portretem, dopóki gracz nie przesunie go osobno; panel Auto wisi na
  przycisku (przesuwa się z nim). `AutoGroup` zwraca teraz `{ button }` (jeden korzeń; panel jest jego dzieckiem).

## Dla `uklad-2` (liczby w plikach `uklad`, nie zmieniałem)
- `HudStack.EXTRAS` (kafel Auto obok portretu) na PC nie jest już rysowany (Auto w medalionie); zostaje dla tabletu.
- Telefon: `PhoneHud.PLACES.portrait` 238×77 ze `scale = 0.7` liczone od 340×110. Portret ma teraz 300×94 i bierze
  skalę `min(w/300, h/77)` = 0,79 (paski większe niż dziś). Pigułki many/energii mają 13 px × 0,79 ≈ 10 px wirtualnych:
  dla zasady „telefon ≥ 11” proponuję miejsce 270×85 (skala 0,9) albo `PORTRAIT_SCALE` liczony od 300×94.
- Tablet: strefa portretu 340×110, portret rysuje się 300×94 bez skali (min(1, …)) w jej lewym górnym rogu.

## Dla `Components/Bar` (fundament; nie mój plik)
- Tarcza ponad maksimum „nachodzi od prawej z blaskiem” (AUDYT P3) i skośne srebrne pasy: dziś `Shield` jest
  przycinany do reszty paska. Proponowany prop `ShieldOver: boolean?`.
- `Heal` (leczenie w drodze, strzałki ››› przy regeneracji): portret go nie podaje, bo klient nie zna leczenia w drodze;
  potrzebne pole stanu z serwera (np. `character.incomingHeal`), wtedy jedna linia w Portrait.

## DECYZJE (propozycja)
- 2026-12-15 HUD R02 postac: portret = kuty medalion (obręcz z atlasu, ramka ze sklepu zastępuje tylko obręcz) + żelazny
  klin 300×94; życie 22 px z liczbą na pigułce bez słowa „HP”, mana i energia 14 px; tarcza absorpcji jako odcinek za
  życiem (efekt `shield` z atrybutu `Effects`, bez remote); niskie życie: klin i obręcz czerwienieją, czerwona poświata
  oddycha wokół paska życia; PvP = tarczka 32 px na medalionie; Auto okrągłe 36 px w medalionie z 3 kropkami (co działa);
  VIP = plakietka przy nicku.

## SESJE (propozycja)
- HUD R02 postac: `Screens/Hud/Portrait.luau` (medalion, klin z atlasu + grot kodem, pigułka życia, tarcza z
  `EffectStack`, poświata niskiego HP, tarczka PvP, plakietka VIP, `HudSlots.bind`), `Screens/Hud/AutoGroup.luau`
  (okrągły przycisk w medalionie, kropki, panel jako dziecko przycisku, podążanie za portretem, `HudSlots.bind`),
  `Components/PortraitFrame.luau` (`Ring`, `Warn`), `UI/PvpSwitch.luau` (komentarz), Localization (9 kluczy).
  Podgląd geometrii: `art/zespol/hud/postac/r02_podglad.png` (Pillow z atlasem, nie zrzut z gry).

## PROGRESS (niedokończone)
- Brak przeglądu w Studio (portret 300×94 w konsoli, obręcz i klin z atlasu po wgraniu id, telefon 0,79).
- Tarcza tylko najsilniejsza (EffectStack.encode grupuje po rodzaju, bierze największą wartość), nie suma kilku.
- Brak „leczenia w drodze” i chipu „Ochrona 9 s” po odrodzeniu (AUDYT smierc „Dodatkowo”).
