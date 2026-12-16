# WPISY hud grupa (fala 3) dla dyrektor-tech i innych pakietów

Gałąź `zespol/hud/grupa-r02`. Config, UiArtSheets, HudZones/PhoneHud/HudStack: bez zmian. `Hud/init.luau` nietknięty
(ramki grupy montuje dalej `PartyController`).

## Net/Definitions (tylko komentarz, typy bez zmian: zdarzenie s2c bez `args`)
```lua
	PartyInvited = { kind = "event", dir = "s2c" }, -- (fromName, seconds, userId, level, classId)
```
Serwer już wysyła 5 argumentów (dwa stare pierwsze, więc stary klient działa).

## Localization (dopisane w commicie, blok `-- HUD R02 grupa` na końcu pl i en)
`keys.party.1..4`, `party.row.dead`, `party.row.deadIn`, `party.row.studs`, `party.row.away`, `party.invitedFrom`.
Nieużywane od teraz (do usunięcia przy integracji): `party.far`, `party.chatGeneral`, `party.chatParty`.

## Wiki
`npm run data` przeliczone (nowe klawisze F1–F4 w `mechanics.json`, `meta.json`, `docs/PRZEDMIOTY.md`); przy scaleniu
fali przelicz jeszcze raz (meta.json zmieniają wszystkie pakiety).

## Nowe API
- `sh/Logic/PartyState` (czysta): `effects(list, now, max?)` (≤ 6, szkodliwe najpierw, potem najbliższy koniec,
  bez tarczy), `hotLeft`, `strongest`, `diff(old, new)` (ścieżki pól członka; cała gałąź przy zmianie składu/lidera),
  `copy`, `equal`, `ratio/percent/low` (LOW 0,35), `respawnLeft/clock`, `others/nth`, `place` (near/far/map, FAR 80),
  `distance`, `bearing`, `readyOf`, `HARMFUL` (= DEBUFFS StatusEffectService, test pilnuje).
- Stan `party.members[i]`: nowe pola `effects` ({ k, t, b? }), `shield`, `incomingHeal`, `respawnAt` (nil, gdy puste).
  `PartyService` wysyła tylko zmienione pola (PlayerStateService.Set na `{"party","members",i,pole}`).
- `PartyFrames(scope, onSelect, options?)`: `options.Target` (obwódka celu), `options.OpenMenu(userId, at)` (PPM).
  Rejestracja `HudSlots.bind(scope, "party", root)` (przesuwanie, skala, ukrycie).
- `PartyController.SelectMember(userId)`, `PartyController.Inviter` (Value `{ userId, name, level, class }?` na czas
  zaproszenia). **Dla `modal`**: gdy `Prompt.Spec` dostanie portret, w `PartyController.showInvite` podać go z `who`
  (userId do `GetUserThumbnailAsync`, klasa do herbu, poziom na tabliczkę). Dziś poziom i klasa są w linii zaproszenia.
- `Data/Keybinds`: `party_1..party_4` = F1–F4 (grupa „combat”, do zmiany w ustawieniach).

## Dla `uklad-2` (liczby w plikach `uklad`, nie zmieniałem)
- Telefon: ramki to 4 kafle po `floor((PARTY_WIDTH − 3·GAP)/4)` = 50×52 bez „+N” (P5). `PhoneHud.PARTY_TILES = 3` i
  `PARTY_MORE` nikt już nie czyta: proponuję `PARTY_TILES = 4`, `PARTY_MORE = 0` i opis w PhoneHud.
- Tablet: rzędy PC 312×72 ze skalą `HudStack.PARTY_ROW / PARTY_PC.row` (0,82 → 256×59 co 64), więc kolumna dotyku
  liczy się jak dziś. `HudZones.PARTY_FRAME` (260×58) zostaje tylko w testach i strefie tabletu.

## Decyzje w pakiecie (do DECYZJE)
- 2026-12-16 HUD R02 grupa: ramka członka 312×72 (kuty medalion z obręczą, poziom pod nim, korona nad nim; imię, do 3
  efektów + „+N”, życie 17 px z procentem / liczbami po najechaniu, tarcza i leczenie w drodze, mana 7 px). Stany
  kształtem: cel = bursztynowa obwódka + strzałka, < 35% = czerwona płytka, obręcz i oddychająca poświata, poległy =
  czaszka i „Poległ · 0:14”, daleko = przygaszony + strzałka i odległość, inna mapa = jej nazwa. PPM = menu gracza.
- 2026-12-16 HUD R02 grupa: gotowość przed bossem na medalionach (✓/×/…) z gałęzi `readyCheck` (już wysyłanej), bez
  pola `ready` w stanie grupy; komunikat bez listy „Więcej ›”, chyba że gracz ukrył ramki grupy.
- 2026-12-16 HUD R02 grupa: „leczenie w drodze” = to, co jeszcze dadzą leczenia w czasie (hot) członka; leczenia
  rzucane z czasem rzucania nie są liczone (serwer nie zna celu przed końcem rzutu). Zdejmowalne = DEBUFFS (Oczyszczenie
  zdejmuje każdy), fioletowa obwódka.
- 2026-12-16 HUD R02 grupa: wybór kanału czatu grupy wyjęty z okna Grupy (P6): kanał wybiera się w czacie (zakładki
  Robloxa dziś, panel czatu z pakietu `czat`).

## SESJE (propozycja)
- HUD R02 grupa: `sh/Logic/PartyState.luau` (nowy), `Services/PartyService.luau` (effects/shield/incomingHeal/respawnAt,
  wysyłka tylko zmian, zaproszenie z userId/poziomem/klasą), `Screens/PartyFrames.luau` (rząd 312×72, kafle telefonu,
  HudSlots), `Screens/ReadyCheck.luau` (odpowiedzi na ramkach), `Screens/PartyWindow.luau` (bez przycisku kanału),
  `Controllers/PartyController.luau` (F1–F4, PPM na ramce, Inviter), `Data/Keybinds.luau` (party_1..4), Localization;
  testy `party.spec` (PartyState), `keybinds.spec` (F1–F4), odczyty w `hudzones.spec`/`phonehud.spec`.

## PROGRESS (niedokończone)
- Brak przeglądu w Studio (ramki PC, kafle telefonu, tablet ze skalą, plakietka poległego, strzałka kierunku).
- Leczenie w drodze bez czarów z czasem rzucania; ramka kosmetyczna innych graczy nie jest w stanie grupy (medalion ma
  zawsze żelazną obręcz).
- Portret w zaproszeniu czeka na pole portretu w `Components/Prompt` (pakiet `modal`).
