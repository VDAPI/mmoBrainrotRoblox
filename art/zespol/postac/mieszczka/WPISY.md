# postac.mieszczka: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v2 (`v2_mieszczka.glb`, `v2_atlas.png`, `v2_normal.png`, `v2_mr.png`, `v2_maska.png`).
Źródło: `tools/postac/stroje/mieszczka.py --variant v2`, `mieszczka_kit.py` (sylwetka kobiety, włosy, sprawdziany, plansze).
Paleta, barwienia, pas, sakiewka i nadgarstki importowane z `mieszczanin.py`, buty z `uczen_akademii.py`: ich zmiana zmienia ten strój.

## Wybór wariantu
- v1a: wielka ochrowa chusta ze znakiem cechu, związana z tyłu w kokardę. v1b: wiklinowy kosz z belami sukna na chuście.
- Wybrano v1a: z kamery gracza widać biało-petrolowy znak na ochrze i kokardę na petrolowej spódnicy; kosz zlewał się z chustą
  w brązową plamę, a na plecach zderzał się z bronią i kołczanem.
- v2: większy, okrągły na sylwetce kobiety znak z nożycami, frędzle z nitek zamiast ząbków, spokojniejsza ochra, wszystkie
  warstwy spódnicy na wspólnej siatce i wagach (nic nie przebija w biegu), kieszeń leży na fartuchu, luz dla dłoni i pasa.
- Kod buduje też v1a i v1b (`--variant`), ale już z poprawkami v2; obrazy `v1a_*`, `v1b_*` są sprzed nich.

## Import (Roblox)
- Model i wagi na `cialo_b`, kobieta przez `roblox_k.py` (k3) z tego samego GLB. Bez `cage_skip` i bez wycinania „box”.
- Wspólny atlas 1024 + normal 1024 + MR 512. GLB zawiera części ciała poglądowego `Body_*` (bez głowy): nie importować.
- Warstwy: `L1_Koszula` 1636, `L2_Suknia` 2884, `L3_Chusta` 3210, `L4_Fartuch` 1778, `L5_Dodatki` 342, `L6_Buty` 952.
  Razem 10802 (limit 11700, warstwa 4000).
- Warstwy luźne (`loose`): brak. Spódnica, halka, fartuch i końce kokardy idą za udami tymi samymi wagami.
- Sztywne (`rigid`): `L5_Dodatki` (nadgarstki, tylko `LeftLowerArm` / `RightLowerArm`). Sztywne części wewnątrz warstw miękkich,
  nie do wydzielania: zapięcia chusty (`clasp_*`), medalion z łańcuchem, klamra, sakiewka, szatelena.
- Broń: poglądowe miecz, kostur, buzdygan i kusza leżą na plecach za kokardą, kołczan z gry obok znaku (`v2_bron.png`).
  Miecz i kołczan zasłaniają ok. połowy znaku. Siodło: `v2_siodlo.png`.

## Fryzury kobiece (sprawdzone wszystkie 12, `v2_wlosy.png`)
- Zamiana potrzebna: żadna. 9 fryzur ma 0 przecięć.
- `hair_k_curls` (68 par), `hair_k_halfup` (35), `hair_k_waves` (3): końcówki pasm wchodzą w chustę, wyglądają jak włosy leżące na niej.
- `hair_k_fringe` i `hair_k_waves` zakrywają większość znaku cechu, `hair_k_halfup`, `hair_k_lowpony` i `hair_k_highpony` jego część.
  To kwestia podpisu, nie błąd. Podgląd w sklepie pokazywać z `hair_k_crown` albo `hair_k_chignon`.

## Barwienia
- `v2_maska.png`: R = petrol (spódnica, tło znaku, paski), G = cegła (gorset, halka, bordiury, sakiewka). Układ jak u Mieszczanina.
- Cztery barwienia Mieszczanina: petrol, śliwka, oliwka, tytoń (`v2_atlas_<nazwa>.png`, `v2_barwienia.png`). Ochra chusty stała.

## Świecenie
- Brak (bez Neon i PointLight).

## Inne
- Nazwa: pl „Mieszczka”, en „Burgher Woman”. Wszystkie klasy, kobieta; para dla `mieszczanin` (zakup jednego daje oba).
- `docs/zespol/postac/KARTA.md`: `postac.mieszczka` | modelarz-postaci | `tools/postac/stroje/mieszczka.py`;
  `zespol/postac/mieszczka-v1` | v2 | podpis: ochrowa chusta z nożycami cechu w petrolowym kole i kokarda z frędzlami | do krytyka.
- Znane styki na kobiecie: 1 wierzchołek rękawa na stronę w ramieniu (pod pachą, pod chustą), w drugim kroku biegu 1 punkt gorsetu.
  Ciało przez spódnicę: 0. Dłonie w spoczynku, chodzie i biegu: 0 par. Warstwy o siebie: spoczynek 64 pary (głównie fartuch przy
  pasie, zakryte), chód 90 (w tym cholewa tylnego buta z halką i spódnicą, 37), bieg 427 i 492 (fałda między nogami).
