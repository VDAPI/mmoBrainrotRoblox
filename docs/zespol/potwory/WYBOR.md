# Ruch potworów: co weszło do gry (2026-12-23)

Wybór krytyka z wersji `a` i `b` (R01, R02), film kontrolny złożonych wersji obejrzany. Nie oglądane jeszcze w Studio.

| Potwór | Bieg / chód | Ciosy | Śmierć | Plik |
|---|---|---|---|---|
| lynx, snowLeopard | a | a | a | `MonsterStyles/Felid` |
| rabbit | a | cios 1 z b (boks), reszta a | a | `Hare` |
| swampToad | bieg z b | a | a | `Toad` |
| basilisk | a | a | a | `Basilisk` |
| salamander | a | a | a | `Salamander` |
| bogSerpent | a | a | a | `BogSerpent` |
| rotEnt | a | a | b (zapada się i wali) | `RotEnt` |
| brownBear, blackBear | bez zmian | bez zmian | b (staje i wali się na brzuch) | `Bear` |
| boar | bez zmian | cios 1 z a, cios 2 z b | nowa | `Boar` |
| iceMammoth | poprawiony chód | b (trąba, uderzenie z góry) | a | `Mammoth` |
| wyvern | b (skradanie), krok 2,3 / 2,7 | bez zmian | a (na bok) | `Wyvern` |
| frostWyrm | bez zmian | bez zmian | nowa (`RigidStyles.deathSink`, `deathWrithe`) | `RigidStyles` |
| forestWraith | mapa stóp w `BipedRigs` | | | |

## Import modeli (Studio)
7 plików FBX (`lynx`, `rabbit`, `swampToad`, `basilisk`, `salamander`, `bogSerpent`, `rotEnt`) z plików projektu
`zespol/potwory/R01/rigi/`; surowych siatek nie ma w repo. Import 3D ze szkieletem (Rig Type `Custom`), nazwy modeli jak plików.
Potem w trybie Edit `tools/studio/swap_rigs_2026_12_23.luau`: wymiana w `ReplicatedStorage.Assets.Monsters` (skala, tekstura,
kolizje ze starego modelu; stary do `ServerStorage.SwapRigsBackup`), zapis miejsca. Lampart używa modelu rysia. Import przed
publikacją: nowa śmierć `frostWyrm` zmienia też śmierć starego modelu `bogSerpent`. Przegląd: `/animlab mob <id> run`, `attack1`, `death`.
