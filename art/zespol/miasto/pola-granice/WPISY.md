# miasto.pola-granice (R24): wpisy

`python3 build.py [v1 v2]` (GLB + `budzet.txt`), `python3 verify.py` (tylne ściany, prześwity, zgodność końców), `python3 scene.py v1 1,2,3 28`
(zboże w tle z rzeczy `pola-uprawy`), `python3 karta.py`. Siatki `gra_<model>_<kolor>__<Materiał>`; przód −Y, Z w górę, 1 = 1 stud, 0 świateł, bez tekstur.

- **v1**: żywopłot = jedna nierówna bryła gęstwiny (1,8–3 studa) z wystającymi krzakami głogu do ok. 4 studów i czerwonymi owocami, kolory krzaków R21;
  murek z polnych kamieni w dwóch warstwach, wyrwa i 2 spadłe kamienie, mech na kilku wierzchach; strach w szaroniebieskim płaszczu i filcowym kapeluszu; furtka z czterech żerdzi.
- **v2** (inny pomysł): żywopłot z wierzby: niska plecionka, z której rosną ulistnione pręty; murek z cienkich warstw łupku nakryty dużymi płytami,
  w jednym miejscu płyta spadła i stoją tam trzy małe na sztorc; strach w brązowym płaszczu i słomkowym kapeluszu, odbity w lustrze; furtka pleciona, przełaz z płyt.
- Można wziąć żywopłot z jednej wersji, a murek z drugiej; w jednym ciągu tylko moduły tej samej wersji (przekroje końców v1 i v2 są różne).

## Budżet i wymiary (`budzet.txt`)
| Model | v1 tris | v2 tris | Limit | Siatki | Wysokość nad ziemią v1 / v2 |
|---|---|---|---|---|---|
| furtka | 198 | 182 | 200 | 3/3 | 4.35 / 4.20 |
| murek_a | 244 | 256 | 260 | 3/3 | 2.09 / 2.08 |
| murek_b | 244 | 256 | 260 | 3/3 | 2.21 / 2.07 |
| przelaz | 102 | 116 | 200 | 3/3 | 4.23 / 4.31 |
| strach | 496 | 496 | 500 | 5/5 | 6.40 / 6.17 |
| zywoplot_a | 220 | 208 | 220 | 3/3 | 4.10 / 4.20 |
| zywoplot_b | 214 | 211 | 220 | 3/3 | 4.30 / 4.10 |

## Ustawianie
- **Żywopłot i murek: rozstaw 24** wzdłuż X, pivot w środku, spód 0,8 pod ziemią. Pudło ma ok. 24,6–25,6 długości, bo końce są zamknięte wypukłością,
  która chowa się w sąsiedzie (na wolnym końcu daje zaokrąglenie). Skala X = długość odcinka / 24, nie / długość pudła. Przekrój na x = ±12 jest identyczny
  w a i b, także po obrocie o 180°, więc warianty i obroty można losować. Pochylenie wzdłuż pasa jak w `bound` (belka od g0 do g1).
  `anchor`: spadłe kamienie przesuwają środek pudła murka w Y, a importer stawia pivot w środku obwiedni: przesunięcie = środek y z `budzet.txt`.
- Szerokość żywopłotu ok. 3, murka ok. 1,8–2,3 (bez spadłych kamieni).
- **Przełaz** kładzie się na gotowy murek (środek modelu = oś murka, przejście wzdłuż Y), bez robienia przerwy: na środku modułu murka, który przecina
  ścieżka między polami albo dojście do sioła. Schodki po obu stronach, szer. przejścia ok. 2,3, wierzch 2,1; słupek do trzymania z prawej.
- **Furtka** potrzebuje przerwy 6,8 studa (słupki na x = ±3) w żywopłocie albo murku, przy polnej drodze i przy siole; słupki wchodzą w końce modułów. Uchylona na −Y.
- **Strach** w środku łanu, twarz −Y do drogi. Wrona jest częścią modelu (siedzi na barku), osobna z `Scarecrow.TOP` niepotrzebna.

## Treść
Strach: stoi na snopie słomy sięgającym ziemi, oparty o tyczkę z tyłu, która kończy się pod barkami; jedna ręka zwisa, druga zgięta na brzuchu; żadnej
poziomej belki, żadnego sznura przy szyi (pas w talii). Twarz: worek, dwa różne guziki i jeden szew na policzku. Sprawdzony z 45 studów w 5 obrotach.
Furtka bez zastrzału: same poziome żerdzie między dwoma pionami.
