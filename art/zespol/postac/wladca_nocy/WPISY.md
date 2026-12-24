# postac.wladca_nocy: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: **v2** (`v2_wladca_nocy.glb`, `v2_atlas.png`, `v2_normal.png`, `v2_mr.png`, `v2_maska.png`), rendery w
`/mnt/project-files/zespol/postac/R13/wladca_nocy/`. Źródło: `tools/postac/stroje/wladca_nocy.py --variant v2`, `wladca_nocy_kit.py`,
`wladca_nocy_wlosy.py` (część malowania importowana z `uczen_akademii*`, `wedrowiec.py`, `zelazny_lord_kit.py`).
Zastępuje skórkę `outfit_lc_nightlord_black` (każda klasa, id i nazwy bez zmian).

## Wybór wariantu
- **v1a** (wybrany): kołnierz wycięty w łuki na złotych żebrach, szczyty obok głowy; jedna peleryna na sześciu żebrach z pięcioma
  łukami u dołu. Zza pleców widać karminowe wnętrze skrzydeł kołnierza i zarys nietoperza.
- **v1b**: gładki okrągły kołnierz, peleryna rozcięta pośrodku. Dół czyta się jak paski, a rozcięcie rozbija skrzydło. Odpadł.
- **v2** = v1a dopracowany: czerń bez granatu, zgaszony karmin, złote okucia szpiców, haft dołu, nietoperze w podszewce, warstwy
  rozsunięte. Dziś `--variant v1a` daje te same bryły co v2.

## Import (Roblox)
- Wspólny atlas 1024 + normal 1024 + MR 512. GLB zawiera części ciała poglądowego `Body_*` (bez głowy): nie importować.
- Warstwy: `L1_Spodnie` 328 tr., `L2_Mundur` 3306, `L3_Peleryna` 2162, `L4_Kolnierz` 1277, `L5_Ozdoby` 1764, `L6_Buty` 1221. Razem 10058.
- `L4_Kolnierz`: cała warstwa sztywna (`rigid`), wagi `UpperTorso`; wychodzi ok. 1 stud poza klatkę (szczyty x ±1,4, z 2,9).
- `L3_Peleryna`: luźna (`loose`), kości `Cape1`..`Cape3` na `UpperTorso`; wychylenie w chodzie 9/10/9 stopni, w biegu 20/24/17.
- `L5_Ozdoby`: epolety `UpperTorso` + `UpperArm`, klucz i końce szarfy biodro + udo.
- Tylna część pół munduru ma udział `Cape1`, więc `L2_Mundur` też potrzebuje tej kości (albo przepisać ją na `UpperTorso`).

## Włosy, głowa, kamera
- Kołnierz z tyłu kończy się na wysokości ust / dołu uszu; szczyty są obok głowy, nie za nią.
- Obrót głowy o 40 stopni w obie strony: powyżej szwu kołnierza (z 1,95) żadna fryzura go nie dotyka, poza `hair_sidetail` i
  `hair_twinbraids` (warkocze na bokach przecinają bok kołnierza także na wprost). Długie włosy wiszą wewnątrz kołnierza; ich końce
  chowają się pod peleryną. Bez ukrywania fryzur.
- Broń na plecach: kostur w odległości 0,98 studa leży na pelerynie i w spoczynku ociera się o prawy bok kołnierza; w biegu dół
  peleryny przecina dolny koniec broni, jak w innych strojach z peleryną.

## Barwienia
- `v2_maska.png` (biały = kolor główny): czerń munduru, peleryny i zewnętrznej strony kołnierza. Karmin i złoto bez zmian.
  Przeliczenie: `atlas * (1 - m) + atlas * (nowy / #3B3738) * m`.
- Stare warianty `outfit_lc_nightlord_ash` i `_violet` da się odtworzyć tą maską (popiel, fiolet).

## Inne
- Bez Neon i PointLight.
- Cena: brief 600, w `src/shared/Data/Cosmetics.luau` jest 1400.
- `docs/zespol/postac/KARTA.md`: `postac.wladca_nocy` | modelarz-postaci | `tools/postac/stroje/wladca_nocy*.py`;
  `zespol/postac/wladca_nocy-v1` | v2 | – | do krytyka.

## v3 (szlif przy integracji R14, 2026-12-23; wariant domyślny, v2 odtwarza `--variant v2`)
- Podszewka: nietoperze 1,5–2 razy większe, po jednym w polu między żebrami, bez rozciągnięcia, złoty kontur. Karminowa lamówka
  0,1 ze złotym sznurkiem na styku kołnierza i peleryny. Plecy: o połowę słabsze przetarcia i fałdy, nietoperz z półksiężycem ton w ton
  w górnej jednej trzeciej.
- Epolety 0,057 od kołnierza (było przecięcie). Środkowe łuki rąbka głębsze o ok. 20%. Tył pół krótszy: w biegu 0,039 od buta, zero przecięć.
- 10 266 trójkątów (`L4_Kolnierz` 1485 przez lamówkę). 3 punkty munduru poza klatką, do 0,015.
- Włosy: `hair = "all"`, ale `HeadB.OUTFIT_STYLES` chowa sidetail, twinbraids i mane. Kucyk i warkocz dotykają kołnierza (do 0,10 i 0,04).
