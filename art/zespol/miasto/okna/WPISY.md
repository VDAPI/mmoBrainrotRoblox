# okna (miasto R26, v1): okna bez krzyży, żuraw bez sylwetki szubienicy

Pliki do importu (nazwy z gry, mają znacznik `<nazwa>__ref`; siatki, materiały, pivot i pudełko całości jak dotąd):

| GLB | źródło (wersja) | siatki | trójkąty przed → po |
|---|---|---|---|
| `city_patrician_lt_01` | `dom-patrycjusza/build.py --ver v4`, potem `lzejsze/domy.py patrycjusz` | 10 | 3294 → 3268 |
| `city_corner_lt_01` | jw., `domy.py narozny` | 10 | 2484 → 2466 |
| `city_cathedral_01` | `swiatynia/build.py --variant A --version v04` | 39 | 34924 → 34456 |
| `city_quay_crane_01` | `nabrzeze/build.py --variant 8` | 16 | 1266 → 2500 |
| `city_tavern_01` | `karczma/build.py` (v03) | 61 | 23705 → 23613 |
| `city_pawnshop_01` | `lombard/build.py --variant A3` | 65 | 14870 → 14820 |

Pakowanie: `okna/pakuj.py <zbudowany.glb> <nazwa z gry>`. Porównanie liczbowe: `okna/porownaj_glb.py stary.glb nowy.glb`.
Stare wersje odbudowane tymi samymi skryptami wyszły identyczne z plikami z gry. Źródła katedry i karczmy pochodzą
z gałęzi `swiatynia-v1` i `karczma-v2` (nie było ich na main).

## Zmiany
- Patrycjusz, narożny: dwa pionowe słupki w oknach od 1,6 szerokości, węższe bez słupka, zero poprzeczek.
- Katedra: dwa słupki do łuku, sześcioboczne oczko między nimi, bez poprzeczek; bez ciemnego zacieku pod parapetami
  (to on wyglądał jak wystający słupek).
- Żuraw: domek na kamiennej podmurówce, koło deptakowe w otwartych bokach, podwójny wysięgnik na dwóch zastrzałach,
  siatka z trzema beczkami na podwójnej linie. Pudełko i miejsce latarni jak w v7.
- Karczma: okna i lukarny na dwa słupki; daszki lukarn były obrócone odwrotnie i krzyżowały się w X; zastrzały pod
  oknami frontu już się nie krzyżują.
- Lombard: pusta lina z kadru 04 należy do niego (`city_pawnshop_01`), nie do karczmy. Lina i skrzynia zdjęte, okna na
  dwa słupki, belki i tynk szczytów nie są już wywrócone na lewą stronę (front szczytu był przezroczysty).

## Dla integracji
- `Data/Kit` (wysokość, kotwica) i kolory: bez zmian.
- `Logic/TownGen/Quays`, `crane`: bryły zastępcze i kolizja opisują stary słup. Propozycja (układ `m(x0, x1, z0, z1, y0, y1)`):
  podmurówka `m(-2, 2.1, -4.85, 1.35, -0.5, 2.05)`, domek nad nią `m(-1.9, 2, -4.75, 1.25, 2.05, 6.35)`; bez słupa.
  Wysięgnik nadal bez kolizji. Bez tej zmiany gracz wejdzie w ściany domku. `lamp` zostaje.
- `tools/kit/town_models.py`: etykiety wersji (`dom-patrycjusza v4`, `nabrzeze v8_zuraw`, `swiatynia v04`, `karczma v03`,
  `lombard vA3`).

## Zostało
- Ukośne X z belek na bokach i tyle lombardu (sprzed tej rundy).
- Ten sam błąd odwróconych belek (`beam()` z `R = Matrix((s, n, t))`, `recalc=False`) jest w skryptach `nabrzeze` v1–v7
  (pomost, schody, barka), `meble-ulic`, `ogrody`, `szyldy`, `zapelniacze`; GLB tych czterech ostatnich niesprawdzone.
