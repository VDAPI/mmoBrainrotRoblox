# Szyldy straganów (miasto.szyldy) v1, v2 i v3: wpisy dla integracji

Brief R14 #3: cztery duże rzeźbione szyldy nad daszkami straganów targu (NPC-MIEJSCA: merchant, backpacker, barber,
fishwife). Źródło: `python3 art/zespol/miasto/szyldy/build.py --variant 1|2|3 [--render 1,2,3,cells] [--samples 24]
[--breakdown]`, montaż `python3 art/zespol/miasto/szyldy/karta.py 1|2|3`.

## Wersje
- **v1: rzeźbione figury na kozłach.** Niski kozioł z ciemnego drewna stoi na kalenicy: podwalina na dwóch siodłowych
  stopach, dwa słupki, dwa zastrzały na zewnątrz (trójkąty), pomost z malowaną (niebieską) listwą czołową ze złoconą
  ramką i motywem, dwie małe latarenki Neon stojące na końcach pomostu. Na pomoście pełna figura 3D przypięta żelaznymi
  okuciami: sakiewka (czerwonobrązowa skóra, złoty sznurek z frędzlami, stos monet w otworze, złoty medal z przodu
  i z tyłu), plecak (brązowa skóra, klapa z jednym paskiem i sprzączką, kieszeń, czerwony koc w rolce, miedziany kubek),
  lustro ręczne w złotej ramie na rączce w gnieździe + stojące obok duże nożyce (ostrza rozwarte ok. 22°, złote ucha,
  w drewnianym klocku), srebrna ryba wyskakująca z rzeźbionej fali, złoty haczyk w pysku, żyłka napięta w dół do
  kółka na pomoście.
- **v2: malowane tablice-wycinanki w kutej ramie.** Na kalenicy belka na siodłach z żelaznymi okuciami, dwie rozchylone
  kute nogi z esownicami (wsporniki) niosą ramę z łukiem u góry (czarne żelazo, złota kula na szczycie). W ramie
  deska wycięta w sylwetkę przedmiotu: złota obwódka (płyta tylna), granatowy grunt, malowane płaty (kolor
  przedmiotu, cienie, złote detale). Deska trzymana krótkimi spinkami do boków i dolnej poprzeczki ramy, nic nie wisi
  z góry. Nożyce i lustro to dwie osobne deski.
- **v3: figury v1 po krytyce (zalecana).** Niższy kozioł (pomost na z = 1.3 zamiast 1.75, szerokość dobrana do
  figury: 5.1–6.1), tablica czołowa o 2 tony ciemniejsza (#1E2C34) z jaśniejszymi zaciekami spływającymi spod górnej
  złoconej listwy i ciemnym pasem u dołu; złocenia jako materiał Roblox `Metal` (lustro zostaje SmoothPlastic, bo
  faktura Metal na lustrze wygląda jak blacha; w Studio Reflectance 0.25). Każda figura ma 4.5–5.0 studa nad pomostem.
  Sakiewka: skórzany worek spłaszczony przód-tył, najszerszy nisko i obwisły (płaskie dno), szyja węższa o ok. 45%
  (1.03 wobec 1.92 promienia) ściągnięta złotym sznurkiem z węzłem i dwoma frędzlami, nad nią marszczona falbana,
  w wylocie kopiec złota, 7 monet wysypuje się przez prawy brzeg po boku na deskę. Plecak: jak v1, powiększony
  1.27×. Cyrulik: lustro 1.1× v1, obok niego (ta sama płaszczyzna, nie za nim) nożyce do wysokości lustra (ok. 4
  studa, ok. 1.4× dłuższe i 2× większe powierzchnią niż v1), jasne stalowe ostrza złożone w jeden kolec (rozwarcie
  6°, żadnego X), trzonki rozchodzą się pod nitem do złotych uch w klocku. Ryba: pozioma srebrna ryba ok. 4.7 studa
  (jasny grzbiet #8794A0, blady brzuch #D9DEE2, złota linia boczna), bez fali, zawieszona za pyszczek na żelaznym
  haku (J pod brodą, grot przez szczękę), hak na złotym kółku na poprzeczce prostokątnej ramy: dwa słupki, górna
  poprzeczka z zastrzałami w narożach, dolny rygiel, złote gałki.
- Bez szubienic: żadnego pojedynczego ramienia z wiszącym przedmiotem (v1 figury stoją na pomoście, v2 deska w zamkniętej
  ramie na dwóch nogach). Bez krzyży: listwa czołowa ma romby/monety/falę, nożyce lekko rozwarte (wąskie V), żadnych
  X ani + z listew; sprawdzone na zbliżeniach (`--render cells`).

## Układ GLB
- 12 plików: `v1_*.glb`, `v2_*.glb`, `v3_{purse,backpack,barber,fish}.glb`. Każdy ma jeden węzeł-rodzic
  `city_stallsign_<key>_01` (prefab z briefu) w (0, 0, 0) i siatki-dzieci `szy_<key>_<materiał>__<MateriałRoblox>`
  (jedna siatka = jeden materiał, kolor w materiale, 0 tekstur). Y w górę, 1 jednostka = 1 stud.
- **Pivot = wierzchołek kalenicy daszku** (dół mocowania). Stopy-siodła schodzą po obu połaciach do y = −0.46 (v1)
  / −0.35 (v2) przy spadku daszku 1.6 / 2.8 (ok. 30°); przy innym spadku stopy lekko wchodzą w płótno albo wiszą nad nim
  (do 0.1 studa). Front = −Z w Roblox (do drogi / gracza), kalenica wzdłuż X.
- Importer Roblox ustawia pivot w środku obwiedni: ustaw `WorldPivot` na pozycję rodzica.
- 0 PointLight. Neon: v1 dwie latarenki `szy_<key>_lampa__Neon` na pomoście, lokalnie (±1.83, −0.10, 2.07) w Blenderze,
  czyli Roblox (±1.83, 2.07, 0.10); v3 lokalnie (±(szer./2 − 0.32), 0.05, 1.60), Roblox (±2.23 / ±2.18 / ±2.23 / ±2.63, 1.60, −0.05); v2 nie ma własnego światła (oświetla go latarnia straganu). Materiał `zloto`
  (SmoothPlastic #C9A050, metal) i `lustro` warto w Studio podbić Reflectance 0.2–0.3.

## Wymiary i budżet (zmierzone; limit 1200 trójkątów na szyld)
| v | szyld | trójkąty | siatki | szer. X × gł. × wys. (studa) |
|---|---|---|---|---|
| 1 | purse (sakiewka) | 1192 | 11 | 4.3 × 2.6 × 5.6 |
| 1 | backpack (plecak) | 1118 | 14 | 4.3 × 1.9 × 5.8 |
| 1 | barber (nożyce i lustro) | 1128 | 13 | 4.3 × 1.6 × 6.1 |
| 1 | fish (ryba na haku) | 1196 | 16 | 4.8 × 1.7 × 5.9 |
| 2 | purse | 1163 | 9 | 4.6 × 1.2 × 6.3 |
| 2 | backpack | 1015 | 12 | 4.6 × 1.2 × 6.3 |
| 2 | barber | 1186 | 10 | 4.6 × 1.2 × 6.3 |
| 2 | fish | 1061 | 12 | 4.6 × 1.2 × 6.3 |
| 3 | purse | 1140 | 12 | 5.1 × 2.8 × 6.6 (figura 4.8 nad pomostem) |
| 3 | backpack | 1142 | 15 | 5.2 × 2.5 × 6.4 (figura 4.55) |
| 3 | barber | 1176 | 16 | 5.1 × 1.8 × 6.5 (figura 4.65) |
| 3 | fish | 1176 | 15 | 6.2 × 1.8 × 6.8 (rama 4.98) |

Wysokość liczona od najniższego punktu stóp (−0.48 / −0.35 / −0.51) do szczytu.

## Rendery
`v1_1..3.png`, `v2_1..3.png`, `v3_1..3.png` (1: 3/4 z przodu z oczu gracza ok. 30 st. od środka rzędu, 2: z boku i z tyłu, 3: zbliżenie
nożyc i ryby), `v1_karta.jpg`, `v2_karta.jpg`, `v3_karta.jpg` (1280 × 1080). Tło (4 stragany z pasiastym płótnem, domy, góry) tylko
w renderze. Kopie w `/mnt/project-files/zespol/miasto/R14/szyldy/`. Kadry `cells/` (zbliżenia każdego szyldu) nie są
commitowane.

