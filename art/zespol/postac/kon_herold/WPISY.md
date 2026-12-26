# postac.kon_herold (Barwy herolda): wpięcie w grę

Wersja: v2. Kosmetyk `mountskin_herald` („Barwy herolda”, wierzchowiec `mount_horse`, 900 odłamków). Id, cena, nazwa, kolory maści i sposób zdobycia bez zmian.
Źródło: `tools/mountgear/kon_herold.py --variant v2` (baza `kon_baza.py`, derka z `kon_kupiec.py`, haft z `kon_laki.py`; tych trzech nie zmieniano).
Pliki: `/mnt/project-files/zespol/postac/R22/kon_herold/`.

## Co importuje właściciel (Studio)
Tylko folder `do_wgrania/` (kroki w `IMPORT.txt`). Cel: `ReplicatedStorage.Assets.MountGear`, model o nazwie dokładnie `gear_mountskin_herald`.

## Co robi integrator (repo)
- GLB już podmieniony w `art/mounts/gear/gear_mountskin_herald.glb`.
- Ikona: `tools/icons/import_ui.py --only kosmetyki` (potem przywrócić MAP_FRAMES, `tools/mountgear/README.md`).
- Kod: nic nie jest konieczne. Efektu (`OLD_FX`) nie dodawać.
- Do decyzji: **koń w grze jest gniady, nie biały.** `Mounts.coatTint` tylko mnoży kolor, więc `base = "#E8E4DA"` nie rozjaśni brązowej tekstury
  (tak było też przed tą zmianą). Biała maść wymaga jasnej wersji tekstury konia, zakładanej z tym rzędem. Podgląd: `v2_na_bialym_koniu.png`.

## Wersje
- v1a / v1b (`v1_warianty_podpisu.png`): promienie od słońca z trąbą na całym zadzie albo pola karmazyn / kość słoniowa z herbem na udach.
  Wybrany v1a: z kamery gracza promienie wychodzą spod każdej peleryny, a pola v1b rozpadały się na plamy.
- v2: głębsze fałdy, pas haftu z kości słoniowej nad zębami, pełniejszy pióropusz, wstęgi i kokarda na ogonie, guzy na paskach trąby i tuby,
  przednia krawędź derki kończy się w łokciu konia (wcześniej wystawała za nogą), kapa na szyi dalej od butów jeźdźca.

## Nowe w narzędziach
- `lux_board.py`: opcjonalne klucze CFG `mid` i `big` (środek i zapas kadru dla rzędów z wysokim pióropuszem); domyślnie bez zmian.
- `kon_herold.py`: `hind_rows` / `hind_bind` (kapa na zad idąca za udami i podudziami), `dags` (brzeg w zęby), `feather`, `tail_ribbon`.

## Uwagi
- Strażnik Lasu i Władca Nocy: ich peleryny w siodle wchodzą w grzbiet konia i siodło, także bez rzędu.
- Nie sprawdzone w Studio: ruch liczony tym samym `QuadMotion` poza grą.
