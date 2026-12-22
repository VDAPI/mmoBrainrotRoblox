# postac.wedrowiec: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v3 (`v3_wedrowiec.glb`, `v3_atlas.png`, `v3_normal.png`, `v3_mr.png`, `v3_maska.png`).
Źródło: `tools/postac/stroje/wedrowiec.py --variant v3` (zestaw geometrii i malowania importowany z `uczen_akademii*`,
więc zmiana tamtych plików zmienia też ten strój). Strój wspólny dla wszystkich klas, bez znaków klasy.

## Wybór wariantu
- v1a (filcowy kapelusz, płaszcz morski, ochra) wybrany zamiast v1b (słomkowy kapelusz, dwupiętrowa peleryna, rdza):
  słoma z kamery czyta się jak kapelusz plażowy, a podpięte i załamane rondo v1a daje asymetrię czytelną w 1x.
- v2: krzywa, zapadnięta główka, rozdarte i zszyte rondo, większy wyszyty szlak, kurz na dole płaszcza, kieszenie.
- v3: koszula nie przebija rękawa, pasek torby i kieszenie leżą na płaszczu, widoczna łata ronda, kompas pod paskiem.

## Import (Roblox)
- 7 obiektów w GLB (bez głowy-szablonu), kości R15 bez dodatkowych, jeden materiał na warstwę, wspólny atlas 1024 +
  normal 1024 + MR 512 (G: roughness, B: metalness; R puste).
- Warstwowe: `L1_Spodnia` 792 tr., `L2_Kamizelka` 934, `L3_Plaszcz` 3308, `L4_Peleryna` 2260, `L5_Bagaz` 1254,
  `L7_Buty` 952. Razem z kapeluszem 10954 (limit 11700).
- **`L6_Kapelusz` (1454, limit ozdoby 1500) jest sztywną ozdobą głowy**: Accessory na `HatAttachment`, wagi tylko
  `Head`. Pióra, odznaki, wstążka i brosza są częścią tej samej siatki (nic nie wisi osobno).
- **Kapelusz chowa włosy na czubku głowy** jak zawój Wydmowego Biegacza: główka przylega do głowy (ok. 0,05 studa luzu),
  więc przy założonym kapeluszu fryzurę ukryć. Włosy poniżej ronda (boki, kark) w tej wersji też znikają. Ukryć też
  inne ozdoby głowy; ozdoby twarzy mogą zostać, rondo z przodu jest nad oczami.
- Suwaki ciała (szerokość 1,1 / głębokość 1,2): kapelusz skaluje się tylko z `HeadScale` i nie dotyka warstw. Szal
  jest w tej samej warstwie co pelerynka, koc, tuba i torba są w warstwie `L5_Bagaz` (nie robić z nich sztywnych).
  `v3_suwaki.png` to rozciągnięcie całej siatki w Blenderze, nie prawdziwa klatka Roblox: sprawdzić w Studio.
- Warstwy luźne (`loose` w `tools/postac/roblox_b.py`): `L3_Plaszcz` (dwie poły, każda idzie ze swoją nogą:
  udo i 72% łydki, rozcięcie z tyłu i otwarcie z przodu) i `L4_Peleryna` (boki z wagą ramion).
- Broń na plecach: koc i tuba leżą nisko, na wysokości pasa (z 0,24–0,79, ok. 0,4 studa za płaszczem). Długa broń na
  plecach może się z nimi przecinać; w razie potrzeby odsunąć broń o tyle samo co przy torbie Ucznia Akademii.

## Barwienia
- `v3_maska.png` (biały = kolor główny): płaszcz, mankiety, kieszenie, pelerynka. Szal, podszewka, kapelusz, skóra i
  haft bez zmian. Przeliczenie: `atlas * (1 - m) + atlas * (nowy / #475B5C) * m`.
- morski #475B5C (domyślny), rdzawy #7A4630, leśny #53603A, grafit #4C4945 (podgląd: `v3_barwy.png`).

## Świecenie
- Brak (bez Neon i PointLight).

## Inne
- Nazwa w katalogu: pl „Wędrowiec”, en „Wanderer”. W grze jest już stary strój o tej nazwie: przy integracji go zastąpić.
- `docs/zespol/postac/KARTA.md`: `postac.wedrowiec` | modelarz-postaci | `tools/postac/stroje/wedrowiec.py`;
  `zespol/postac/wedrowiec-v1` | v3 | – | do krytyka.
