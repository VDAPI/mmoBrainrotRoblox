# Obszar: Miasto Vaelthorn (`miasto`)

Wątek (Producent): „Zbuduj miasto z miejscami klas” · start 2026-12-15 · stan: R01 na stronie odbioru (styl C z docs/wyglad/STYL.md)

## Cel
Gracz chodzi po mieście i co kilka kroków mówi „wow”: każda klasa ma swoje charakterystyczne miejsce widoczne z daleka
(sylwetka nad dachami + własny kolor światła), a rzemiosło skupia się w jednej Wielkiej Kuźni. Właściciel 2026-12-15:
„ma być coś charakterystycznego, że chodzisz po mapie i mówisz: wow, ale fajna gierka”.

## Odniesienia (słownie)
- Scena od innego twórcy: brama z dwiema wieżami, chata z muru pruskiego z ciepłymi oknami, bruk, latarnie, ciemne sosny,
  ośnieżone góry, niebieska mgła w dali. Mocne, proste bryły, ciepłe światło na chłodnej scenie.
- Wieże magów z gier fantasy: smukła iglica, unoszące się kamienie z runami, kryształ na szczycie.
- Średniowieczna strzelnica: tarcze ze słomy, wieża strażnicza z drewna, trofea myśliwskie (bez krwi).
- Koszary: kamienny dziedziniec, manekiny do ćwiczeń, stojaki z bronią, chorągwie.
- Kuźnia: wielki komin z żarem, kowadła, beczka z parą, wielki młot jako szyld.

## Koncepcje v1 (śmiałe; właściciel 12:28: „poddaj się fantazji”, przykłady są tylko podpowiedzią)
- **Iglica Maga: Obserwatorium Rozbitego Nieba.** Wieża ok. 60 studów, której górna część unosi się 8 studów nad dolną,
  spięta słupem fioletowego światła; wokół szczytu wielkie mosiężne pierścienie (sfera armilarna), krążące kamienie
  z runami, u stóp okrągły staw z pływającymi lampionami i kryształy wyrastające z bruku.
- **Strzelnica Łowcy: Gniazdo Sokolników.** Prastare drzewo wrośnięte w mur, w koronie domek i platforma z wielką
  rzeźbioną głową sokoła, kładki linowe; pod nim strzelnica z tarczami ze słomy i brama z poroży.
- **Koszary Wojownika: Dziedziniec Żelaznej Przysięgi.** Kamienne koszary z dziedzińcem, a nad nimi posąg klęczącego
  rycerza (ok. 25 studów) z mieczem wbitym ostrzem w ziemię; manekiny, stojaki z bronią, krąg z piasku, kosze ognia.
- **Sanktuarium Kapłana: Ogród Świtu.** Złoty pierścień słońca zawieszony między dwiema kolumnami, z którego pada snop
  światła na sadzawkę uzdrowień z jasnymi liliami; dzwonnica, białe drzewa ze złotymi liśćmi, unoszące się świece.
- **Wielka Kuźnia: Kuźnia Trzech Młotów.** Hala z kamienia wokół skały w kształcie kowadła, trzy ogromne kominy (po
  jednym na mistrza), kanał żaru w posadzce, koło wodne napędzające młot, olbrzymi młot jako szyld, parująca kadź.
  Trzy stanowiska: ulepszacz (kowadło z runami), płatnerz (szlifierka, stojaki z bronią), zbrojmistrz (manekiny w zbroi).

## Biblia stylu (dyrektor-art; tymczasowa do czasu przewodnika stylu `docs/zespol/styl/`)
- Bryły proste i przesadzone (wysokie dachy, grube belki, duże okna), faktura tylko tam, gdzie widać.
- Paleta miasta: kamień #8A8070 / #B9AE96, ciemne drewno #4A3426, tynk #D8CBB0, dachówka #8E3A2A, łupek #3E4652.
- Kolor znaku każdej klasy (światło, chorągwie, szkło): Mag fiolet-błękit #7A6CFF / #4FC3FF, Łowca zieleń #5FAF4A,
  Wojownik czerwień #C8402E + żelazo, Kapłan złoto-biel #FFD27A, Wielka Kuźnia pomarańcz żaru #FF7A30.
- Skala: drzwi 8 studów, postać ok. 5,5. Bez krwi, ran, trupów (trofea = poroża, skóry, pióra).

## Świat i droga gracza (dyrektor-swiat)
- Gracz startuje przy fontannie rynku (-30, -4). Z rynku widać nad dachami: Iglicę Maga (NW), dzwonnicę Sanktuarium (N),
  wieżę Strzelnicy (E), komin Wielkiej Kuźni z dymem (W). Każde miejsce stoi przy ulicy z rynku, nie w zaułku.
- Miejsca (środek, obszar ok.):
  - Iglica Maga: (-245, -175), 50×50, przy Donżonie (dziś „wieza” 14×14).
  - Koszary Wojownika: (-200, -225), 60×50, przy Donżonie (dziś „donzon” keep).
  - Sanktuarium Kapłana: (-110, -176), temple + ogród 40×40 od wschodu.
  - Strzelnica Łowcy: (250, 60), 70×60, przy bramie na Łąki (dziś „loza”).
  - Wielka Kuźnia: (-150, 50), 80×40, dzielnica rzemieślnicza (dziś „kuznia” + „zbrojownia”).
- Plan świata (`docs/zespol/swiat/PLAN.md`): środek miasta zostaje, bramy i okolice robi S1.

## Budżety (dyrektor-tech)
| Typ | Trójkąty (GLB) | Części w grze | Tekstury | Uwagi |
|---|---|---|---|---|
| Budynek-znak (wieża, kuźnia, koszary) | ≤ 20 000 | model + ≤ 30 klocków efektów | brak lub ≤ 1024 | kolizja z klocków gry |
| Propy placu (tarcza, manekin, stojak) | ≤ 2 000 / szt. | – | brak | instancje |
| Światła | ≤ 6 PointLight na miejsce | – | – | przez LightBudget |

## Gameplay i UI (dyrektor-gameplay)
- Kupcy klas stoją w swoim miejscu (vendor_mage/hunter/warrior/cleric). Wielka Kuźnia ma trzech mistrzów:
  ulepszacz (ulepszanie +0..+9), płatnerz (craft broni Unikat/Heroik/Legenda), zbrojmistrz (craft zbroi). Kupno
  zwykłych rzeczy zostaje u kupców klas. Podział mechaniki robi osobny wątek; tu tylko miejsca i NPC-y.

## Rzeczy
| Id | Rola (agent) | Pliki (tylko te rusza) | Wersja | Ostatnia ocena | Stan |
|---|---|---|---|---|---|
| `miasto.iglica-maga` | modelarz-blender | `art/zespol/miasto/iglica-maga/` | v2 | krytyk 4.0 | na stronie R01 |
| `miasto.strzelnica` | modelarz-blender | `art/zespol/miasto/strzelnica/` | v2→v3 | krytyk 3.6 | popraw |
| `miasto.koszary` | modelarz-blender | `art/zespol/miasto/koszary/` | v2→v3 | krytyk 3.8 | popraw |
| `miasto.sanktuarium` | modelarz-blender | `art/zespol/miasto/sanktuarium/` | v2 | krytyk 4.0 | na stronie R01 |
| `miasto.wielka-kuznia` | modelarz-blender | `art/zespol/miasto/wielka-kuznia/` | v2→v3 | krytyk 2.8 (budżet) | popraw; wnętrze, w górze |
| `miasto.latarnia` | modelarz-blender | `art/zespol/miasto/latarnia/` | v1 | krytyk 4.8 | na stronie R01 |
| `miasto.sosny` | modelarz-blender | `art/zespol/miasto/sosny/` | v1 | – | w pracy |
| `miasto.mur-brama` | modelarz-blender | `art/zespol/miasto/mur-brama/` | v1 | – | w pracy |
| `miasto.karczma` | modelarz-blender | `art/zespol/miasto/karczma/` | v1 | – | w pracy (z wnętrzem) |
| `miasto.dom-alchemikow` | modelarz-blender | `art/zespol/miasto/dom-alchemikow/` | – | – | czeka na wariant A/B/C (wątek alchemików), działka „apteka” (-200, 6) |
| `miasto.uklad` | teren-kompozytor | `src/shared/Data/Town/city.luau`, `docs/miasto/tools/` | – | – | teren z wysokościami, tarasy, tunel; po S1 świata |
| `miasto.npc-kuznia` | programista | `src/shared/Data/Town/city.luau` (npcs) | – | – | 4 NPC w kuźni (blacksmith, weaponsmith, armorer, jeweler; main 41814b8) |

## Wnętrza (właściciel 12:36: „opcja wejścia do niektórych budynków… karczma… kuźnia, do której się da wejść”)
- Wchodzi się pieszo, bez ekranu ładowania (wnętrze jest częścią modelu, drzwi otwarte): Wielka Kuźnia (w górze),
  Karczma, Dom Alchemików. Kamera w środku: przybliżona, okluzja dachu (dach/strop chowa się, gdy gracz jest w środku).
- Pozostałe domy: zamknięte drzwi z liściem (Kit.doorLeaf), bez wnętrz.
