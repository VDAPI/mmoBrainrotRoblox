# WPISY hud.smierc (R02 fala 1), gałąź `zespol/hud/smierc-r02`

## Net/Definitions (bez nowego remote; zmiana zakresu, komentarz do poprawienia)
```
	RespawnChoice = { kind = "function", dir = "c2s", rate = 2, args = { "string" } }, -- ("city" | "here"), S22; R02: during the countdown it picks the place (death.pick), afterwards it respawns at once
```
Typy i limit bez zmian (2/s, jeden string sprawdzany na serwerze). Klient nie wysyła wyboru równego obecnemu.

## Types.luau (`DeathState`, nowe pola opcjonalne; kod czyta je dziś jako `any`)
```
	pick: string?, -- R02: "city" | "here", where the character rises when the countdown ends (the city until a pick)
	picked: boolean?, -- R02: the player picked or paid to rise now (no waiting for a cleric)
	killer: string?, -- R02: a monster's Locale name key, a player's display name or a "death.cause.*" key
	killerKind: string?, -- R02: "monster" | "player" | "cause"
	killerLv: number?,
	mapId: string?, -- R02: where the character died
	reviver: { name: string, dist: number }?, -- R02: the nearest ally cleric with a ready resurrection (studs)
```

## Localization
Dopisane w pl/en (blok `-- HUD R02 smierc` na końcu): `death.fallen`, `death.killedBy`, `death.cause`,
`death.cause.{fall,poison,burn,wounds,admin,unknown}`, `death.revive`, `death.reviveNear`, `death.where`,
`death.tile.{city,here,entrance,free,gold,picked}`, `death.riseNow`, `death.protectionShort`, `death.owned`.
Nieużywane po tej zmianie (do usunięcia przy sprzątaniu, jeśli nic innego ich nie woła): `death.title`,
`death.countdown`, `death.nothingLost`, `death.respawnNow`, `death.topUp`, `death.shardsOwned`, `death.choose`,
`death.respawnCity`, `death.respawnHere`, `death.respawnHereCost`, `death.goldOwned`, `death.respawnEntrance`,
`death.protectionNote`, `death.error.wait`.

## Data/UiArtSheets (po wgraniu paczki F0c)
- `ui_hudfx_01.png`: latarnia (`hudfx/lantern_lit|dim|out`) i owal winiety (`hudfx/vignette`) wchodzą same.
- `src/first/Loading.client.luau` NIE czyta Shared: po wgraniu wpisać ręcznie `GATE_IMAGE` (= id
  `loading__brama.jpg`) i `LANTERN_SHEET` (= id `ui_hudfx_01.png`) na górze pliku. Puste = stary obraz łąki
  przyciemniony do zmierzchu i latarnia rysowana kodem.

## DECYZJE (propozycje)
- 2026-12-15 HUD R02 smierc (P1): miejsce odrodzenia wybiera się od razu, w trakcie licznika (`RespawnChoice` tylko
  zapisuje `death.pick`); po końcu licznika postać wstaje w wybranym miejscu (domyślnie miasto). Wyjątek: żywy
  kapłan z grupy z gotowym Wskrzeszeniem w 2× zasięgu i brak wyboru gracza: wybór czeka do `deadline`
  (Config.DeathChoiceTimeout) albo do chwili, gdy kapłan przestaje móc pomóc. Płatne / VIP pominięcie = wstanie od
  razu w wybranym miejscu.
- 2026-12-15 HUD R02 smierc (P2): ekran śmierci mówi, kto zabił (ostatni atakujący z ostatnich 15 s: potwór = klucz
  nazwy i poziom z atrybutów modelu, gracz = nick i poziom), gdzie (`mapId`); upadek, admin i śmierć bez atakującego =
  przyczyna (`Logic/Respawn.causeKey`; krwawienie czytane jako „głębokie rany”, bez krwi).
- 2026-12-15 HUD R02 smierc (P4–P6): ekran śmierci w granacie (bez czerwieni), winieta niskiego HP jedną owalną
  maską, ekran wczytywania jako nocna brama ze śniegiem i latarnią rozpalaną postępem.

## SESJE (propozycja)
- HUD R02 smierc: `Hud/DeathScreen` (karta 400×~510: latarnia w pierścieniu, „Poległeś”, linia zabójcy, pas kapłana,
  kafle Miasto/Tutaj od razu, „Wstań teraz” wariant price, stopka; telefon poziomy: głowa obok płyty),
  `Hud/LowHpVignette` (owal: atlas albo 4 zaokrąglone pierścienie), `src/first/Loading.client.luau` (brama, śnieg,
  latarnia, nazwane etapy, porada w jednej linii), `DeathService` (pick/picked, killer/killerKind/killerLv/mapId,
  reviver co 1 s, PartyService leniwie), `Logic/Respawn` (`atCountdownEnd`, `causeKey`, `causeOnly`),
  `tests/respawn.spec`.

## Dla innych pakietów
- `uklad`: `HudZones.DEATH` (dziś 460×440, `least` 0,5) nie odpowiada nowej karcie (400×510 w pionie, 708×270 obok
  siebie na niskim ekranie). DeathScreen liczy swoją skalę sam (`fitScale`); `HudZones.death()` do aktualizacji
  (np. `{ w = 400, h = 510 }`), żeby testy stref widziały prawdziwy prostokąt.
- `postac`: P5 chce też pulsu na samym pasku życia przy niskim HP (Portrait), tego pliku nie ruszałem.
- Chwila odrodzenia (słup światła + chip „Ochrona 9 s” przy pasku życia) z AUDYT „Dodatkowo” nie zrobiona: należy do
  `postac` / `efekty`.
