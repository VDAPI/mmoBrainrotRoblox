# Płynność: limity i pomiar

Limity dotyczą klienta, mierzone w Studio na laptopie właściciela (słabszy niż komputer gracza), po zbudowaniu świata w tle.
To punkt startu z 2026-12-24; po poprawce, która je wyraźnie obniża, zmniejsz liczbę.

| Co | Miasto | Łąki, 10–15 potworów |
|---|---|---|
| Skrypty klienta (`script_profile`) | do 250 ms/s | do 400 ms/s |
| Klatki powyżej 50 ms na 10 s stania (`client_stats`) | 0–2 | 0–5 |
| Jedna funkcja lub pętla | do 60 ms/s | do 150 ms/s |

Zasady:
- `Computed`, który oddaje świeżą tabelę, zawsze znaczy „zmiana”. Oddawaj liczbę, napis, kolor albo tę samą zamrożoną tabelę.
- Moduł, który długo liczy przy wczytaniu (duże tabele, generator), woła `Pace.tick()` przed `return`, a w długiej pętli także w niej (`Util/Pace`).
- Zegar w UI nie bije, gdy nie ma czego odliczać.
- Ruch, którego nie widać (za kamerą, daleko), liczy się rzadziej: `Config.MonsterLook.beat`, `Config.Graphics.levels.*.npcRate`.
- Fusion w `Packages/` ma trzy nasze łatki (`Memory/whichLivesLonger`, `Animation/Spring`, `Animation/ExternalTime` ze `Stopwatch`). Po `wally install` padnie `fusionpatch.spec`: przywróć je
  z gita. Przy ręcznym przenoszeniu kodu do Studio przenoś też `Packages/`.

Pomiar w Play: `tools/diag/client_stats.luau` (klient), `script_profile.luau` (serwer), `physics_ab.luau` (klient), `physics_server.luau` (serwer).
Statyczny ciężar miasta pilnuje `tests/townperf.spec.luau`.
