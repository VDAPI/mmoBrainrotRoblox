# Układ expowisk po powiększeniu krain (2026-12-25)

Zasady właściciela (2026-12-25): Bór, Pustkowia i Szczyty ok. 2 razy większe; expowiska jednego potwora większe, bo gatunki
zmieniały się zbyt gęsto; na expowisku kilka pasujących gatunków; małe łowiska powiększamy, a sąsiednie z tymi samymi
potworami łączymy; bez pustych pasów między nimi; potwory z każdej strony, wolne tylko tereny użytkowe; 1–2 nowe gatunki
na krainę; po jednym expowisku dla drużyny na krainę, wyraźnie oznaczonym jako trudniejsze.

Podział: teren, siedziby i wejścia robi wątek świata; gatunki, poziomy, liczby i limit żywych robi wątek potworów.
To propozycja do uzgodnienia; współrzędne wpisuje świat.

## Łączenie

| Kraina | Nowe expowisko (id, które zostaje) | Wchłania | Poziomy | Gatunki (gospodarz pierwszy) |
|---|---|---|---|---|
| Bór | `duskwood_werethicket` | bearhollow | 20–27 | wilkołak, czarny niedźwiedź, nowy: widmowy jeleń |
| Bór | `duskwood_heart` | ruins | 24–33 | ghul, leśne widmo (ruiny), spróchniały ent (serce) |
| Bór | `duskwood_cultvillage` | crossroads | 29–37 | kultysta, wąż bagienny, widmo |
| Bór | `duskwood_swamp` | witchmarsh | 32–44 | troll, wiedźma, wąż bagienny |
| Bór | `duskwood_bloodcliffs` (większe) | – | 38–45 | krwawy nietoperz, nowy: gargulec |
| Pustkowia | `ashen_flats` | oasis | 45–52 | salamandra, hiena, sęp (oaza) |
| Pustkowia | `ashen_warcamp` (większe) | – | 48–56 | ork, sęp |
| Pustkowia | `ashen_golemfields` | burntruins | 52–61 | golem, imp |
| Pustkowia | `ashen_dunes` | tombs | 55–70 | skorpion (55–63), mumia (66–70), nowy: skarabeusz grobowy (60–70) |
| Pustkowia | `ashen_crags` | ashroad | 58–69 | wywerna, bazyliszek |
| Szczyty | `frostpeak_slopes` | valley | 70–80 | yeti, lodowy wilk, pantera |
| Szczyty | `frostpeak_harpyrocks` (większe) | – | 76–83 | harpia, yeti |
| Szczyty | `frostpeak_pass` | tundra | 78–89 | olbrzym, mamut |
| Szczyty | `frostpeak_lake` (większe) | – | 82–92 | żywiołak, mamut |
| Szczyty | `frostpeak_icewatch` | temple | 85–100 | rycerz, smokowiec, nowy: lodowa zjawa |
| Szczyty | `frostpeak_wyrmspire` (większe) | – | 94–100 | żmij, smokowiec |

27 łowisk schodzi do 16. W dużym łowisku poziom rośnie w głąb, a gatunek trzyma się swojej części (siedziby), więc
wchłonięte miejsca zostają jako siedziby. Łąki: do połączenia `meadows_diggings` + `meadows_goblincamp` (te same dwa gatunki).

## Czego trzeba pilnować

- Stare id zostają w zadaniach, zleceniach, zapisach graczy i testach (10–16 plików na łowisko): `Areas.areaById` dostaje
  tabelę zamienników, zamiast kasowania wpisów.
- Zasada S93/S94 (na każdym poziomie dwa łowiska) po łączeniu nie trzyma się na 20–23, 45–47, 70 i 71–75. Zastępuje ją
  druga siedziba w tym samym dużym łowisku; test poziomów trzeba przepisać świadomie.
- Gęstość zostaje dzisiejsza: w zasięgu 300 studów najwyżej ok. 120 potworów. Limit 700 żywych dzieli `Logic/MonsterBudget`.

## Expowisko dla drużyny: Bór

- Twierdza Kultu, poziomy 35–40, dla 2–4 osób; solo dla postaci o 5–10 poziomów wyżej.
- Grupy po 5–6 z rolami, z gotowych modeli: strażnik szkielet (obrońca), kultysta (strzelec), nekromanta (leczy grupę).
- Ok. 2 razy więcej życia. Dziedzińce po kolei, Elita po wyczyszczeniu dziedzińców.
- Premia drużynowa już jest (`Progression.partyPoolPerMember`: 2 osoby 150% puli, 3 osoby 200%, 4 osoby 250%, do tego +5% za każdą
  inną klasę) i zostaje bez zmian. Nowe są tylko: leczący potwór, osobny rzut łupu dla każdego i zegar dziedzińców.
- Oznaczenie: czerwona czaszka i „Dla drużyny 2–4” na mapie, ostrzeżenie przy wejściu, znacznik przy nazwach potworów,
  groźne wejście (świat).
