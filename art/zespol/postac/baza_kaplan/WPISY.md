# postac.baza_kaplan „Nowicjusz”: wpisy do plików wspólnych i uwagi do integracji

Źródło: `tools/postac/stroje/baza_kaplan.py`. Zestaw (geometria, malowanie, rendery) i pomocnicze warstwy bierze wprost
z plików Pielgrzyma v7 (`pielgrzym.py`, `pielgrzym_kit.py`, `pielgrzym_geo.py`, `pielgrzym_paint.py`), bez kopii.
Ciało: `tools/postac/cialo_b.py` v3.

Uruchomienie: `/tmp/bpyenv/bin/python -I tools/postac/stroje/baza_kaplan.py --templates <szablony> --out <dir>
--variant v2` (też `v1a`, `v1b`; `--no-render --fast` = liczby, `--shots front,back,runf` = szybkie ujęcia,
`--obok "etykieta=plik.png|glb,…"` = plansza porównawcza).

## Strój
Podstawowy strój Kapłana (dziś `kit_cleric`). Bez Neonu, światła, kości dodatkowych i ozdoby głowy. Włosy widoczne.

## Warstwy (layered clothing)
- L1_Tunika: szaroniebieska tunika (kołnierz, wąskie rękawy, spód spódnicy), bandaż na lewym przedramieniu, owijki.
- L2_Szata: kremowa wełna; spódnica z trzech płatów (przód rozcięty na środku i zachodzący na zakładkę, rozcięcia po
  bokach), rękawy 3/4.
- L3_Pelerynka: pelerynka do pół ramienia, płaski kaptur na plecach, zapinka.
- L4_Stula: stuła skrzyżowana na plecach, frędzle, mosiężny medalion.
- L5_Pas: podwójny sznur z węzłami, dzwonek, księga w płótnie, trzy rolki bandaża.
- L6_Sandaly: sandały na owijkach.

## Do integracji (`tools/postac/roblox_b.py`)
- Przód spódnicy (`robe_front_L`, `robe_front_R`) i tunika pod nią są rozcięte na środku: każda połowa ma wagi tylko
  swojej nogi. Automatyczne zgadywanie wag nie może ich połączyć, bo noga znów przejdzie przez materiał.
- Czworokąty spódnic są już pocięte na trójkąty tą samą przekątną na wierzchu, podszewce i tunice (`split_quads`).
  Eksport nie powinien ich łączyć.
- Dzwonek, księga i rolki mają wagi sztywne (LowerTorso 0.80–0.85 + udo). Mogą zostać w L5.

## Do rejestrów (dyrektor-tech)
- Garderoba: id `baza_kaplan`, klasa Kapłan, darmowy od poziomu 1, nazwa PL „Nowicjusz”, EN „Novice” (klucze
  Localization do nadania); zastępuje wygląd `kit_cleric` w `Data/ClassLooks` (Cleric) dla ciała B.

## Paleta
Krem #DBD0B6 (rozjaśnienia do #E8E2D0, cień #BDB08F), szarobłękit #707D8B, ochra #BE8A33, mosiądz #B08A4A, konopie
#A98F62, skóra #5A3F2A.

## Kierunki
- v1a: kremowa pelerynka, stuła w V z przodu, krzyż na plecach, dwa końce do kolan z tyłu.
- v1b: szaroniebieska pelerynka, stuła owinięta w pasie, końce z przodu.
- v2 = trasa stuły z v1a na szaroniebieskiej pelerynce z v1b.
