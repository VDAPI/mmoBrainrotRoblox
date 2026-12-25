# postac.wiedzma_ksiezyca: wpisy do plików wspólnych i uwagi do integracji

Wersja do integracji: **v2** (`tools/postac/stroje/wiedzma_ksiezyca.py --variant v2`, pomocnik `wiedzma_ksiezyca_kit.py`).
Modelowane i skinowane na ciele B v3, oceniane na kobiecie `k3`. Rendery i GLB:
`/mnt/project-files/zespol/postac/K02/wiedzma_ksiezyca/` (nie w repo).

## Strój
Nowy skin Maga, kobiecy. PL „Wiedźma Księżyca”, EN „Moon Witch”. Podpis zza pleców: kapelusz z czubem opadającym na lewy
bok, z którego zwisa na sznurkach pięć srebrnych faz księżyca, i szal w kształcie ćmy z czterema oczami.

## Warianty
- **v1a** czub na lewy bok, fazy poza sylwetką, skrzydła rozłożone. Wybrany: ćmę i księżyce widać od razu zza pleców.
- **v1b** czub do tyłu, fazy wzdłuż tylnego ronda, skrzydła złożone. Odpadł: skrzydła czytają się jak zwykła peleryna,
  a fazy giną na tle szala i wchodzą w długie włosy oraz broń.
- **v2** = v1a z dłuższym czubem, przygaszoną zielenią, większymi jasnymi księżycami i bez przebić.

## Import (Roblox)
- 6 warstw, atlas 1024 + normal 1024 + MR 512 (G szorstkość, B metal). GLB zawiera `Body_*` (bez głowy): nie importować.
- `L7_Kapelusz`: sztywna ozdoba głowy (`rigid`, wagi tylko `Head`), 1490 trójkątów. Włosy: `hair: "low"`.
- Warstwy luźne (`loose`): `L2_Suknia`, `L3_Szal`. Bez `cage_skip`, bez wycinania „box”, bez dodatkowych kości i świecenia.
- `L3_Szal`: przednie skrzydła na barkach, tylne tylko na `UpperTorso` / `LowerTorso` (nie idą za ręką).
- Fazy księżyca nie są metaliczne w mapie MR: metal odbijał niebo i z 35 studów robił się szary.

## Włosy (`v2_wlosy.png`)
- Czysto: bob, warkocz-korona, niski kucyk, kok niski, pixie. Drobne styki z szalem: grzywka, dwa warkocze, fale, warkocz na bok.
- **Kolidują**: `hair_k_curls` (loki wchodzą w kołnierz), `hair_k_halfup` (pasma w szalu), `hair_k_highpony` (kapelusz ucina
  nasadę kitki i widać krawędź cięcia). Przy tych trzech lepiej pokazać inną fryzurę albo ukryć górę włosów niżej.
- Fale, grzywka i półupięcie zasłaniają część górnych oczu ćmy; dolna para zostaje widoczna.

## Broń (`v2_bron.png`)
Na plecach środek broni w y: buzdygan 0,85, kostur 0,91, topór 1,11; nie wchodzi w ciało ani szal. Kostur trzymany pionowo w prawej
dłoni przechodzi przez brzeg ronda; do oceny w grze.

## Barwienia (`v2_maska.png`, 1024)
Białe = szałwiowa suknia i filc kapelusza (baza #7C8674, filc #666E5C). Bez zmian: szal, liliowe tkaniny, atrament, len, skóra.

## Rejestry (propozycja)
- `OUTFITS` (eksport): `glb`, `maps`, `layers`, `rigid = L7_Kapelusz`, `loose = L2_Suknia, L3_Szal`, `hair = "low"`.
- `Data/Cosmetics`: nowy wpis Maga, tylko kobieta; cena do decyzji. Localization: nazwa i opis jak wyżej w obu językach.
- `docs/zespol/postac/KARTA.md`: `postac.wiedzma_ksiezyca` | modelarz-postaci | `tools/postac/stroje/wiedzma_ksiezyca.py`;
  `zespol/postac/wiedzma_ksiezyca-v1` | v2 | do krytyka. Podpis: kapelusz z fazami księżyca + szal-ćma.
