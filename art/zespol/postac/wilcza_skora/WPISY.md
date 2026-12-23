# postac.wilcza_skora: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v2 (`v2_wilcza_skora.glb`, `v2_atlas.png`, `v2_normal.png`, `v2_mr.png`, `v2_maska.png` w
`/mnt/project-files/zespol/postac/R11/wilcza_skora/`). Źródło: `tools/postac/stroje/wilcza_skora.py --variant v2`.
Importuje `uczen_akademii*.py` i `zimowe_swieto.py` (muszą zostać w repo).
Zastępuje wygląd `outfit_hunter_wolfpelt` (Łowca, 500 odłamków); id, cena i nazwa bez zmian („Wilcza Skóra” / „Wolf Pelt”).

## Wybór wariantu
- v1a: skóra na obu barkach, szarfa mech. v1b: skóra na skos przez lewy bark, szarfa rdza. v2 = układ v1a z ciemną pręgą
  grzbietu z v1b, wygiętą do łba na lewym barku. Powód: z 35 studów cała skóra (ciemny grzbiet, jasny brzeg, łapy, ogon)
  czyta się lepiej niż skos, a rdza zbliżała strój do Najemnika Północy.

## Import (Roblox)
- 9 warstw, 11 851 trójkątów, największa `L3_Skora` 2414. Atlas 1024 + normal 1024 + MR 512 (G: roughness, B: metalness).
- `L1_Spodnia`, `L2_Kamizela`, `L3_Skora` (skóra i 4 łapy), `L4_Leb`, `L5_Ogon`, `L6_Kolczan`, `L7_Pas`, `L8_Rece`, `L9_Buty`.
- Wpis `OUTFITS` w `tools/postac/roblox_b.py`: `loose` = `L3_Skora`, `L4_Leb`; `rigid` = `L5_Ogon`, `L6_Kolczan`;
  `swing` = `{"Tail": {"with": ["TailEnd"], "amp": 1.6, "most": 0.7}}`.
- Dwie kości spoza R15: `Tail` (rodzic LowerTorso) i `TailEnd`; wychylenia w renderach w `v2_pomiary.json` → `kosci`.
- Kosmyki mają własne normalne wzięte z powierzchni skóry. Import ma je zachować (nie przeliczać), inaczej futro wygląda
  jak płatki. Kosmyki są jednostronne.
- Skóra wisi z wagami nóg; ClothSway: najwyżej ok. 12° w chodzie i 25° w biegu.
- Broń na plecach odsunąć od środka ciała: łuk 1,10, kusza 1,22 studa (`v2_wlosy_bron.png`). Głowa odkryta, włosy bez zmian.
- Maska barwienia `v2_maska.png`: wełniana koszula.

## Inne
- Brak nowych wpisów do Localization / Definitions / Config / Data.
- Do `docs/zespol/postac/KARTA.md`: `postac.wilcza_skora` | modelarz-postaci | `tools/postac/stroje/wilcza_skora.py`;
  `zespol/postac/wilcza_skora-v1` | v2 | – | do krytyka.
