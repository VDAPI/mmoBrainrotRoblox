# Miejsca zadań: ile jest w nich miejsca (2026-12-24)

Właściciel: zbudowane miejsca mają być prawdziwymi siedzibami misji, z miejscem na ruch i walkę.

**Pomiar:** `lune run tools/quest_room.luau [mapa …] [only=<część id>] [all] [md] [draw]` (ok. 40 s na wszystkie mapy).
Nowe miejsce próbuje się przed wpisaniem do danych: `at=<mapa>,<x>,<z>`. Obejmuje pięć otwartych map bez miasta i jaskiń:
kotwice zadań (`Data/Areas`), nazwane miejsca (`Data/QuestPlaces`), postacie dające, odbierające i wspominane w zadaniach,
miejsca nazwanych wrogów i zasadzek. Grupy, które wychodzą na gracza gdziekolwiek w obszarze, nie mają stałego miejsca.

- **r**: największe wolne koło, którego środek leży do 20 studów od miejsca (mierzone do 24). To pomiar środka ciała, więc
  wolnego miejsca jest o ok. 0,9 studa więcej.
- **r przy rzeczy**: to samo, środek do 8 studów. Cel go nie wymaga, ale pokazuje ciasnotę przy samej rzeczy.
- **Cel:** rozmowa, użycie, podniesienie r ≥ 8; walka albo przyzwany potwór r ≥ 16.

## Wynik

| mapa | miejsc | poniżej celu przed | po |
| --- | --- | --- | --- |
| Szepczące Łąki | 41 | 2 | 1 |
| Mroczna Puszcza | 65 | 1 | 0 |
| Popielne Pustkowia | 54 | 0 | 0 |
| Lodowe Szczyty | 73 (przed: 71) | 3 | 0 |
| Wybrzeże | 1 | 0 | 0 |
| **razem** | **234** | **6** | **1** |

Do każdego miejsca da się dojść od drogi pieszo, bez skoku i bez wody (przed: do Apostaty nie dało się dojść). Żadna
postać nie stoi na placu obozu potworów. Żadne miejsce nie leży w bryle.

### Poniżej celu

| miejsce | co | x, z | cel | r | r przy rzeczy | dojście od drogi | uwagi |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `tunnel_2` | kotwica, walka | 584, -125 | 16 | 15,6 | 6,7 | pieszo | ogranicza ściana `old_quarry` |

(2026-12-26, model v03: `tunnel_2` ma już r 18,0, a deski zastąpiły drzwi nor w samym modelu. Poniżej stan sprzed v03.)

Zostaje: brakuje 0,4 (ciało ma swoje 0,9), a deski sztolni stoją 3 study za kotwicą, więc jej odsunięcie odkleiłoby je od
ściany wyrobiska.

## Co poprawiono

| miejsce | przed | po | jak |
| --- | --- | --- | --- |
| Apostata, `duskwood_cultvillage` | 10,6, pod dachem, bez dojścia | 24,0 | `foe` na dziedzińcu wioski (549, -554) |
| obrona Strażnicy, `frostpeak.keep` | 10,6 | 19,0 | nowe `frostpeak.keepYard`, południowa część dziedzińca |
| Brat Ilvar, `frostpeak.summit` | 11,2 (przy rzeczy 3,2) | 24,0 | nowe `frostpeak.riteField` przed wejściem do kręgu |
| wróg w `frostpeak_wyrmspire` | 13,9 | 24,0 | `foe` na śniegu na wschód od szkieletu (598, -520) |
| wróg w `meadows_wolfhills` | 14,0 | 24,0 | `foe` przed bramą Kręgu Szeptów (-344, -104) |
| Krąg Rytuału (kamienie) | promień 9, przejście 3,2 | promień 13, przejście 5,8 | `Rite.RADIUS`, `Rite.CLEAR` |
| Pogrzebany Król, `ashen.buriedKing` | szczyt wydmy, 18 nad ziemią | 24,0, u stóp wydmy | przesunięcie o (-22, -26) |
| `duskwood.trollVillage` | 12,7 (przy rzeczy 2,8, między ścianami chat) | 20,2 (13,0), na placu | przesunięcie o (10, -13) |
| `frostpeak.howlRock` | 15,6 (przy rzeczy 4,1, w skale) | 24,0 (20,0) | 18 studów przed skałę |

`foe` w `Data/Areas` to miejsce nazwanego wroga obszaru, gdy `landmark` jest za ciasny (`Logic/QuestSpawns.point`, czyli
także strzałka zadania). Test `questspawns` pilnuje, że leży w obszarze i poza placem obozu.

## Do większej przebudowy

Cel spełniony, ale ciasno przy samej rzeczy albo na styk. Propozycje, nic z tego nie jest zrobione:

| miejsce | r / przy rzeczy | propozycja |
| --- | --- | --- |
| Przydrożna kapliczka i Jorund (`duskwood.wayShrine`, `defector_jorund`) | 8,1 / 8,1 | kapliczka stoi na tarasie otoczonym kamieniami: poszerzyć taras w modelu `misty_crossroads` o 4–5 studów albo postawić Jorunda na nowym placu za tarasem |
| `frostpeak.summit`, `summit_thorn`, `summit_rite` | 9,0 / 5,8 | przy ołtarzu więcej da tylko szerszy krąg (promień 17), a na wschodzie zaczyna się zbocze rogu: trzeba je cofnąć; walka jest już przed kręgiem |
| Halgrim (`ghost_halgrim`, `frostpeak.keep`) | 10,6 / 9,0 | odsunąć postać o ok. 8 studów od muru donżonu |
| `duskwood.chapel`, `chapel_window` | 13,0 / 4,0 | wnętrze kaplicy ma ok. 10 szerokości: skala ok. 1,5 (zadanie prowadzi do środka, walki tam nie ma) |
| `meadows.stonecircle` | 14,0 / 7,0 | walki już tam nie ma; koło 18 w kręgu wymaga skali ok. 1,9, a nasyp wchodzi wtedy w strumień |
