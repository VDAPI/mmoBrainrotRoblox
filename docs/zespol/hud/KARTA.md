# Obszar: HUD i okna interfejsu (`hud`)

Wątek (Producent): „Ulepsz HUD i okna interfejsu” · start 2026-12-15 · stan: runda R01 (audyt + makiety)

## Cel
Cały interfejs w jednym, pięknym języku kierunku C „Chłodny zmierzch”: czytelny w walce, spokojny poza nią, na PC
i telefonie. Gracz od razu wie, ile ma życia, co może kliknąć i co się dzieje, a nic nie zasłania świata bez potrzeby.

## Odniesienia (słownie)
- WoW (Dragonflight): ciężkie, ale ciche ramki, bursztynowe akcenty, pasek akcji jako „podstawa” ekranu.
- Lost Ark: duże, czytelne ikony umiejętności z mocnym stanem gotowości i odnowienia.
- Albion na telefonie: jedno źródło przycisków pod kciukiem, reszta zwinięta.
- Margonem: wszystko blisko, mało okien naraz, gra „mieści się” w jednym ekranie.
- Dobre gry fantasy na Roblox: mocne kształty, mało cienkich linii, kolor stanu (zielony/czerwony/bursztyn).

## Biblia stylu (dyrektor-art)
- Świat: `docs/wyglad/STYL.md` (granat, łupek, ciepłe światła). UI: granat i łupek jako tło, bursztyn/złoto jako
  akcent i podświetlenie, kremowy tekst. HUD „żelazny”, okna „drewniane” (decyzja 2026-12-09) w chłodniejszym tonie.
- Trzy rodziny wyglądu do wyboru (runda R01, karta `hud.rodzina`): A „Żelazo i bursztyn”, B „Kamień i złoto”,
  C „Granat i latarnia”. Wszystkie makiety używają zestawu `art/zespol/hud/_kit/` (kit.css, render.sh ?r=A|B|C).
- Kolory stanu: życie czerwone, mana niebieska, energia złota, EXP fiolet; gotowe = bursztynowa poświata;
  rzadkości w kolorach nocnych gry.

## Świat i droga gracza (dyrektor-swiat)
- HUD nie przykrywa środka ekranu (postać i 30–40 studów przed nią). Okna NPC na środku, plecak obok.

## Budżety (dyrektor-tech)
| Typ | Limit |
|---|---|
| Elementy HUD stale widoczne | ≤ 9 grup na PC, ≤ 7 na telefonie |
| Obrazy UI | atlas 1024×1024, 9-slice dla ramek; ikony 128 px w atlasie |
| Tekst | limity `Logic/TextCaps` (UI-ZASADY §2) w pl i en |
| Dotyk | cele min. 44 px, kciuk prawy dolny róg |

## Gameplay i UI (dyrektor-gameplay)
- R01 nie zmienia kodu: audyt (co jest, co boli) + makiety. Wdrożenie (R02+) dopiero po ocenach właściciela.
- Treść okien (plecak, mapa, questy, sklepy) należy do innych wątków; ten obszar daje wspólny wygląd i komponenty.

## Rzeczy
| Id | Rola (agent) | Pliki (tylko te rusza) | Wersja | Ostatnia ocena | Stan |
|---|---|---|---|---|---|
| `hud.rodzina` | producent | `art/zespol/hud/rodzina/`, `art/zespol/hud/_kit/` | v1 | – | R01 |
| `hud.uklad` | projektant-ui | `art/zespol/hud/uklad/` | v1 | – | R01 |
| `hud.postac` | projektant-ui | `art/zespol/hud/postac/` | v1 | – | R01 |
| `hud.efekty` | projektant-ui | `art/zespol/hud/efekty/` | v1 | – | R01 |
| `hud.cel` | projektant-ui | `art/zespol/hud/cel/` | v1 | – | R01 |
| `hud.pasek` | projektant-ui | `art/zespol/hud/pasek/` | v1 | – | R01 |
| `hud.minimapa` | projektant-ui | `art/zespol/hud/minimapa/` | v1 | – | R01 |
| `hud.kolumna` | projektant-ui | `art/zespol/hud/kolumna/` | v1 | – | R01 |
| `hud.komunikaty` | projektant-ui | `art/zespol/hud/komunikaty/` | v1 | – | R01 |
| `hud.telefon` | projektant-ui | `art/zespol/hud/telefon/` | v1 | – | R01 |
| `hud.grupa` | projektant-ui | `art/zespol/hud/grupa/` | v1 | – | R01 |
| `hud.smierc` | projektant-ui | `art/zespol/hud/smierc/` | v1 | – | R01 |
| `hud.okno` | projektant-ui | `art/zespol/hud/okno/` | v1 | – | R01 |
| `hud.kontrolki` | projektant-ui | `art/zespol/hud/kontrolki/` | v1 | – | R01 |
| `hud.dymki` | projektant-ui | `art/zespol/hud/dymki/` | v1 | – | R01 |
| `hud.modal` | projektant-ui | `art/zespol/hud/modal/` | v1 | – | R01 |
| `hud.sloty` | projektant-ui | `art/zespol/hud/sloty/` | v1 | – | R01 |
| `hud.ikony` | grafik-2d | `art/zespol/hud/ikony/` | v1 | – | R01 |
