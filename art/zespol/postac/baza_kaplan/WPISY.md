# postac.baza_kaplan „Nowicjusz”: wpisy do plików wspólnych i uwagi do integracji

Źródło: `tools/postac/stroje/baza_kaplan.py`. Zestaw (geometria, malowanie, rendery) i pomocnicze warstwy bierze wprost
z plików Pielgrzyma v7 (`pielgrzym.py`, `pielgrzym_kit.py`, `pielgrzym_geo.py`, `pielgrzym_paint.py`), bez kopii.
Ciało: `tools/postac/cialo_b.py` v3.

Uruchomienie: `/tmp/bpyenv/bin/python -I tools/postac/stroje/baza_kaplan.py --templates <szablony> --out <dir>
--variant v4` (też `v1a`–`v3`, ale na geometrii v4; wersje takie, jak je pokazano, to commity 30132d43f i 826337c5d; `--no-render --fast` = liczby, `--shots front,back,runf` = szybkie ujęcia,
`--hair` = próba długich włosów i broni, `--obok "etykieta=plik.png|glb,…"` = plansza porównawcza).

## Strój
Podstawowy strój Kapłana (dziś `kit_cleric`). Bez Neonu, światła, kości dodatkowych i ozdoby głowy. Włosy widoczne.

## Warstwy (layered clothing)
- L1_Tunika: szaroniebieska tunika (kołnierz, wąskie rękawy, spód spódnicy), bandaż na lewym przedramieniu, owijki.
- L2_Szata: kremowa wełna; spódnica z trzech płatów (przód rozcięty na środku, połowy stykają się krawędzią, rozcięcia
  po bokach), rękawy 3/4.
- L3_Pelerynka: pelerynka do pół ramienia, zrzucony kaptur jako jeden udrapowany płat (`hood_cowl`), dwie
  mosiężne zapinki i sznurek.
- L4_Stula: stuła skrzyżowana na plecach, frędzle, mosiężny medalion.
- L5_Pas: podwójny sznur z węzłami, dzwonek, księga w płótnie, trzy rolki bandaża.
- L6_Sandaly: sandały na owijkach.

## Do integracji (`tools/postac/roblox_b.py`)
- Przód spódnicy (`robe_front_L`, `robe_front_R`) i tunika pod nią są rozcięte na środku: pod pasem obie połowy
  mają wspólne wagi, od połowy uda każda przechodzi na wagi swojej nogi (`skirt_w`). Automatyczne zgadywanie wag nie może ich połączyć, bo noga znów przejdzie przez materiał.
- Czworokąty spódnic są już pocięte na trójkąty tą samą przekątną na wierzchu, podszewce i tunice (`split_quads`).
  Eksport nie powinien ich łączyć.
- Dzwonek, księga i rolki mają wagi sztywne (LowerTorso 0.80–0.85 + udo). Mogą zostać w L5.

## Do rejestrów (dyrektor-tech)
- Garderoba: id `baza_kaplan`, klasa Kapłan, darmowy od poziomu 1, nazwa PL „Nowicjusz”, EN „Novice” (klucze
  Localization do nadania); zastępuje wygląd `kit_cleric` w `Data/ClassLooks` (Cleric) dla ciała B.

## Paleta
Krem #DBD0B6 (rozjaśnienia do #E8E2D0, cień #BDB08F), szarobłękit #7E868E (w renderze ok. #708196), lamówka
#434A52, ochra #B28944, haft #E6D8B4, mosiądz medalionu #C49C52, zapinki i dzwonek #9A7A42 z patyną #4E4A34, konopie
#A98F62, skóra #5A3F2A.

## Kierunki
- v1a: kremowa pelerynka, stuła w V z przodu, krzyż na plecach, dwa końce do kolan z tyłu.
- v1b: szaroniebieska pelerynka, stuła owinięta w pasie, końce z przodu.
- v2 = trasa stuły z v1a na szaroniebieskiej pelerynce z v1b.
- v3 = v2 po uwagach krytyka: kaptur, zapinki, haft, kolory, miękko rozchylany przód, medalion o 18% większy.
- v4 = v3 po uwagach krytyka: tunika trzymana pod szatą także w biegu (`tuck_under`), miękki rąbek (`hem_lift`, wagi z
  dłuższym przejściem, dodatkowa pętla), słońca na stule, końce stuły dłuższe o 0,2, okrągłe barki pelerynki, stary
  mosiądz, spokojniejsze owijki i dwa szerokie rzemienie sandałów.

## Pomiar warstwa w warstwę
`check_layers` (w `v4_pomiary.json`, pole `warstwa_w_warstwe`) liczy pary przecinających się trójkątów różnych części w
spoczynku, chodzie i biegu. Zostają miejsca ukryte: rękaw w barku, podwinięcie kaptura, tunika pod szatą w biegu.

## v5 (szlif przy integracji R10, 2026-12-23; wariant domyślny, v4 odtwarza `--variant v4`)
- Rąbek tuniki to równy pas 0,15 pod szatą, przy dole #6E7F92 z lżejszym błotem; punkty spódnicy tuniki wypchnięte z ud:
  spoczynek 3, chód 5 → 3, bieg 11 → 8 wierzchołków w ciele (z tego spódnica: 0 / 0 / 5, schowane pod szatą). Trójkąty 10 080.
