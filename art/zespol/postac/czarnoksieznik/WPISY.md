# postac.czarnoksieznik: wpisy do plików wspólnych i uwagi do integracji

Wersja do integracji: **v2** (`tools/postac/stroje/czarnoksieznik.py --variant v2` + `czarnoksieznik_kit.py`; fryzury i
kostur: `czarnoksieznik_wlosy.py`). Ciało: `tools/postac/cialo_b.py` v3. Rendery i GLB:
`/mnt/project-files/zespol/postac/R12/czarnoksieznik/`.

## Strój
Przerobiony stary skin `outfit_mage_warlock` (Mag, 600 Odłamków). Id, źródło i nazwy zostają (PL „Czarnoksiężnik”, EN
„Warlock”). Podpis: kołnierz z krzywych czarnych cierni wokół szyi i jeden naramiennik z kruczych piór (lewy bark). Ze
starego stroju zostają: ciemna śliwka z fioletem, czarna peleryna, jasny pas z przodu z ośmioramienną gwiazdą, czarne
strzępy na biodrach.

## Warianty
- **v1a** ciernie równo po obu stronach głowy, pióra spływają na ramię, krótka pelerynka. Wybrany.
- **v1b** krzak cierni zza lewego barku, pióra uniesione w wachlarz, peleryna do łydek. Pióra zlewają się z cierniami i
  sięgają głowy, a długa peleryna zakrywa śliwkową szatę. Odpadł.
- **v2** = v1a dopracowany: ciernie poza strefą długich włosów, pióra przed bronią na plecach, płaszcz bliżej karku, szew
  karczku i łata. Dziś `--variant v1a` daje te same bryły co v2.

## Import (Roblox)
- 7 warstw: L1_Spodnia, L2_Szata, L3_Ciernie, L4_Piora, L5_Peleryna, L6_Pas, L7_Buty. Jeden atlas 1024 + normal 1024 +
  MR 512 (G szorstkość, B metal). Bez świecenia.
- **L3_Ciernie: cała warstwa sztywna** (`rigid`), wszystkie wagi `UpperTorso`.
- **L5_Peleryna: kości `Cape1`, `Cape2`** jak w innych strojach z peleryną; wychylenie w chodzie 6 i 13 stopni, w biegu
  11 i 36 stopni.
- L4_Piora: wagi `UpperTorso` + `LeftUpperArm`; pióra wychodzą ok. 1 stud poza klatkę, w razie obcięcia `extract.box`.
- L6_Pas: świeca, talizmany i mieszek mają wagi biodro + udo.
- Głowa odkryta. Długie włosy (straight, long, mane, sidetail) opadają na kołnierz i pelerynę i przecinają gałęzie; z
  zewnątrz widać tylko końce cierni po bokach. Fryzury krótkie, kok, loki, kucyk: bez styku.
- Broń na plecach: najdalsze pióro y 0,80, kostur zaczyna się od y 0,85.

## Barwienia (`v2_maska.png`, 1024)
Białe = śliwkowa szata (baza #47384B), czarne = bez zmian. Peleryna, pióra, ciernie i fiolet zostają.

## Rejestry
- `Data/Cosmetics`: `outfit_mage_warlock` dostaje `{ bodyB = "czarnoksieznik" }`, cena 900 -> 600.
- `OUTFITS` w `tools/postac/roblox_b.py`: `glb`, `maps`, `layers` jak wyżej, `rigid = {L3_Ciernie}`, peleryna L5_Peleryna.
- Localization: bez nowych kluczy. Ikona `kosmetyki/outfit_mage_warlock` do ponownego renderu.
- Neon / PointLight: brak.

## v3 (szlif przy integracji R12, 2026-12-23; wariant domyślny, v2 odtwarza `--variant v2`)
- 5 cierni na karku, dwa najdłuższe krótsze o 15%, pióra ostre i obrócone o 25–33°, fioletowa lamówka węższa o 1/3 i mniej nasycona
  (#764F9C), świeca z knotem i zaciekami. Szata i jasny pas odsunięte od nóg w chodzie i w biegu (przecięcia szaty z nogawkami 72 -> 28,
  zostają pod szatą po prawej). 10 966 trójkątów (v2: 11 461).
- Pióra: 28 punktów poza klatką, do 0,26 studa (najdłuższe pióra); przy skrajnych suwakach budowy mogą się ruszyć inaczej niż bark.
- Maska: `v3_maska.png`. Włosy: `hair = "all"`.
