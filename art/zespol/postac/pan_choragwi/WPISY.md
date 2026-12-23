# postac.pan_choragwi: wpisy do plików wspólnych i uwagi do integracji

Wersja do integracji: v2. Źródło: `tools/postac/stroje/pan_choragwi.py --variant v2` (importuje zestaw `uczen_akademii*`
i `zelazny_lord_*`). Ciało: `tools/postac/cialo_b.py` v3. Rendery, GLB i mapy v1a, v1b, v2:
`/mnt/project-files/zespol/postac/R11/pan_choragwi/`.

## Strój
Zastępuje wygląd kosmetyku `outfit_warrior_bannerlord` (Wojownik, 600). Nazwa: PL „Pan Chorągwi”, EN „Bannerlord”.
Podpis: granatowa chorągiew ze złotą gwiazdą i postrzępionym dołem na drzewcu za prawym barkiem.

## Wybór wariantu
- v1a „Gonfalon”: płótno na poprzeczce, przodem do tyłu postaci, dwa naramienniki. Wybrany.
- v1b „Proporzec”: flaga z boku drzewca, jeden duży naramiennik. Odpadł: z kamery gracza gwiazda się skraca i zlewa.
- v2 = v1a z chorągwią szerszą o 12% i głębiej cieniowanymi żłobkami naramienników.
- v1a i v1b renderowano z węższym płótnem v1a (połowa szerokości 0,60); obecny skrypt da im wartości v2 (0,67).

## Import (Roblox)
- Warstwy ubrania: L1_Spod, L2_Napiersnik, L3_Naramienniki, L3_Rece, L4_Tabard, L5_Pas, L5_Peleryna, L6_Buty.
- L7_Choragiew lepiej jako sztywny dodatek na UpperTorso: ubranie warstwowe rozciągnęłoby drzewce, klatka zewnętrzna
  tej warstwy nie może rozdymać innych.
- Kości: peleryna Cape1-3 (rest 0/0/0, chód 12/4/-4, bieg 36/4/-26 stopni) i Banner (chód 9, bieg 24 stopni; zawias na
  poprzeczce, x -1,15, z 3,80). Bez kości Banner chorągiew wisi nieruchomo i dalej wygląda poprawnie: decyzja integratora.
- Chorągiew sięga ok. 1,1 studa nad głowę: sprawdzić tabliczkę z imieniem nad postacią.
- Broń na plecach: rękojeść nad LEWYM barkiem, prawy zajmuje drzewce (render `v2_wlosy_bron.png`).
- Atlas 1024, normal 1024, MR 512 (G roughness, B metalness).
- Neon / PointLight: brak. GLB bez głowy-szablonu.

## Barwienia (`v2_maska.png`, 1024)
R = granat (chorągiew, tabard, nogawice, rąbek peleryny), G = złotobrązowa peleryna, czarne = bez zmian.
Baza: granat #272F54, peleryna #74522A.

## v3 (szlif przy integracji R11, 2026-12-23; wariant domyślny, v2 odtwarza `--variant v2`)
- Granat #222A4E (atlas był już blisko #26305A, jaśniły go przetarcia; teraz ciemniejsze i one), peleryna #5A3F26, rąbek 0,29 zamiast
  0,20, smugi naramienników słabsze o 31%, płótno i poprzeczka 0,15 dalej od głowy (drzewce pochylone o tyle samo).
- Szpara przy pięcie zamknięta kołnierzykiem od tylnej folgi trzewika do buta; jego ukryte punkty liczą się w teście przebić (dlatego
  więcej niż w v2). 11 916 trójkątów.
- Chorągiew: płótno, pętle i chwosty mają teraz pełną wagę kości `Banner`; w grze jedna sztywna część z zawiasem na poprzeczce
  (`roblox_b.py`: `swing`), drzewce z gniazdem i paskiem na UpperTorso. Peleryna w Roblox bez kości (jedna płyta z tułowiem).
- Włosy: wszystkie (`hair = "all"`). Maska do barwników: `v3_maska.png`.
