# postac.druid_jesieni: wpisy do plików wspólnych i uwagi do integracji

Wersja do integracji: **v2** (`tools/postac/stroje/druid_jesieni.py --variant v2` + `druid_jesieni_kit.py`,
`druid_jesieni_liscie.py`; fryzury i kostur: `druid_jesieni_wlosy.py`). Ciało: `tools/postac/cialo_b.py` v3. Rendery i GLB:
`/mnt/project-files/zespol/postac/R13/druid_jesieni/`.

## Strój
Przerobiony stary skin `outfit_mage_autumn` (Mag, 500 Odłamków). Id, źródło i nazwy zostają. Podpis: płaszcz z zachodzących
liści dębu i klonu od barków do pasa. Ze starego stroju zostają: rdzawa szata z szerokimi rękawami, kołnierz z liści, brązowy
pas z przodu, żołędzie na sznurkach.

## Warianty
- **v1a** płaszcz do pasa. Wybrany: czytelna plama bursztynu nad rdzawą szatą, plecy wolne na broń, inny obrys niż Strażnik Lasu.
- **v1b** ogon z liści do łydek i stojący kołnierz z liści klonu. Długie liście czytały się jak pióra, kołnierz wchodził w
  głowę i włosy, ogon zakrywał szatę. Odpadł.
- **v2** = v1a z dłuższym środkiem pleców, większymi liśćmi na brzegu i więcej liśćmi na barkach. Liście trzymają rozmiar także na
  barkach, dwa pasy z przodu chodzą każdy ze swoją nogą. Rendery v1a / v1b są sprzed tych poprawek.

## Import (Roblox)
- 6 warstw: L1_Spodnia, L2_Szata, L3_Liscie, L4_Barki, L5_Pas, L6_Buty. Atlas 1024 + normal 1024 + MR 512 (G szorstkość, B metal).
  Bez świecenia i bez części sztywnych.
- **L3_Liscie: kości `Cape1`, `Cape2`**; wychylenie w chodzie 5 i 8 stopni, w biegu 12 i 22. Boki płaszcza idą z `UpperArm`.
- Liście w górnych rzędach mają tylko przód (brzeg płaszcza ma też tył): włączyć `DoubleSided`, jeśli import je wyłącza.
- L4_Barki: grzyby na wagach barku (`LeftUpperArm` + `UpperTorso`), wystają ok. 0,3 nad bark; w razie obcięcia `extract.box`.
- Głowa odkryta. Długie włosy (straight, long, mane, braid) leżą na liściach i miejscami je przecinają; krótkie bez styku.
- Broń na plecach: w biegu końce dolnych liści dotykają kostura.

## Barwienia (`v2_maska.png`, 1024)
Białe = rdzawa szata (baza #6C4535), czarne = bez zmian. Liście, mech i korzenie zostają.

## Rejestry
- `Data/Cosmetics`: `outfit_mage_autumn` dostaje `{ bodyB = "druid_jesieni" }`, cena 500.
- `OUTFITS` w `tools/postac/roblox_b.py`: `glb`, `maps`, `layers` jak wyżej, `rigid` puste, peleryna L3_Liscie.
- Localization: bez nowych kluczy. Ikona `kosmetyki/outfit_mage_autumn` do ponownego renderu.
- Neon / PointLight: brak.

## v3 (szlif przy integracji R13, 2026-12-23; wariant domyślny, v2 odtwarza `--variant v2`)
- Barwy rzędami (wino i rdza u góry, bursztyn i jasne złoto na brzegu), 12 liści na środku pleców i jaśniejsza malowana ściółka, klon na
  dolnym brzegu 0,60 -> 0,40. Tkanina i liście kończą się na y 0,80 (kostur zaczyna się na 0,85); liście przy rękach odsunięte od
  rękawów (prawy rękaw w biegu 128 -> 57 par trójkątów). Torba z klapą, szwem, kołkiem i rzemykiem. 10 982 trójkątów (jak v2).
- Wszystkie liście L3 mają tylko przód: potrzebny `DoubleSided` (włącza go `sort_imports.luau`). Maska: `v3_maska.png`. Włosy: `hair = "all"`.
