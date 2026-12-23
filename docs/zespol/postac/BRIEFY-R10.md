# Runda 10: podstawowe stroje klas na smukłym ciele (briefy)

Te stroje nosi za darmo każda postać od pierwszej minuty (dziś `kit_warrior`, `kit_cleric`, `kit_hunter`, `kit_mage` na
kwadratowym ciele). Robią pierwsze wrażenie i widać je w tłumie, więc poziom wykonania jest ten sam co R01–R05
(100/100), ale **ranga niższa**: człowiek z fachem, nie bohater. Bogactwo z warstw, szwów i drobiazgów, nie z rozmiaru,
złota, świecenia i trofeów. Strój sklepowy ma nadal wyglądać na awans.

Wspólne:
- Ciało B v3 (`tools/postac/cialo_b.py`), wzór kodu i budżetu: ostatnie stroje w `tools/postac/stroje/`. ≤ 12 000
  trójkątów (cel 9–10 tys., bo to najczęstszy strój w grze), warstwa ≤ 4000, 1 atlas 1024 + normal, bez światła i Neonu.
- **Klasa ma być czytelna z 35 studów od tyłu i od przodu** po sylwetce i jednej dużej plamie koloru klasy.
- Głowa odkryta (nowy gracz ma widzieć twarz i fryzurę z kreatora). Kaptur tylko zrzucony na plecy.
- Miejsce na broń na plecach i w dłoni; miejsce na wszystkie fryzury (długie włosy na plecach).
- Nie powtarzaj podpisu żadnego istniejącego stroju tej klasy (tabela w `KARTA.md`).
- Najpierw dwa kierunki (v1a / v1b), wybór własny z uzasadnieniem, potem v2. Oceń sam swój render z kamery gracza
  (zza pleców, 35 studów, 35 stopni) w skali 1:1, zanim oddasz.
- Oddanie w `/mnt/project-files/zespol/postac/R10/<id>/`: `vN_widoki.png` (przód, bok, tył, 3/4, bieg),
  `vN_zblizenie.png`, `vN_kamera_gracza.png`, `vN_obok.png` (obok dzisiejszego stroju klasy i jednego stroju R01–R05
  tej klasy), `vN_roblox_mapy.png`, GLB, `vN_pomiary.json`, `WPISY.md`. Szablonów Roblox ani plików z klatkami nie
  commitować (repo jest publiczne).

## `postac.baza_wojownik` „Rekrut Straży”
1. Podpis: krótka czerwona peleryna na jednym barku, spięta kutą klamrą, i jeden duży stalowy naramiennik po drugiej
   stronie. Asymetria czytelna z tyłu i z przodu.
2. Pikowana przeszywanica (kremowo-szara #8A8478) do pół uda, na niej prosty napierśnik z nitami i wgnieceniem.
3. Czerwień #8E2F2A przygaszona, wypłowiała na zgięciach; stal #8C9298; skóra #5A3F2A.
4. Drobiazgi: szeroki pas z kółkiem na broń, sakwa, bukłak, karwasze skórzane, obszyta łata na pelerynie, żeton rekruta.
5. Nie: rogi, futro, kolce, pełna płyta. Różny od Strażnika Bramy i Żelaznego Lorda także w szarości.

## `postac.baza_mag` „Adept”
1. Podpis: szata w kolorze wina z szerokim, stojącym kołnierzem i długą błękitną szarfą, której koniec z runicznym
   haftem wisi z tyłu do łydek.
2. Szata #5A1E1E z rozcięciem z przodu, pod nią grafitowa tunika i spodnie; rękawy szerokie od łokcia, fiolet #5B4E8C
   tylko na podszewce i mankietach.
3. Błękit #4A8FE7 przygaszony do #5F86B8, mosiądz #B8A060.
4. Drobiazgi: księga na łańcuszku przy pasie, dwie fiolki, plamy atramentu na mankiecie, kreda w pętelce, zakładka.
5. Nie: mapa nieba, kryształy, zwoje na plecach, spiczasty kapelusz. Rąbek kończy się nad kostką.

## `postac.baza_kaplan` „Nowicjusz”
1. Podpis: jasna szata z szeroką złoto-ochrową stułą, która krzyżuje się na plecach i schodzi dwoma końcami do kolan;
   na skrzyżowaniu prosty słoneczny medalion z mosiądzu (mały, nie aureola).
2. Kremowa wełna #E8E2D0 z cieniem #BDB39B i przybrudzonym rąbkiem; pod nią szarobłękitna tunika #6E7F92.
3. Krótka pelerynka na barkach z ciemniejszą lamówką; kaptur zrzucony na plecy, płaski.
4. Drobiazgi: sznur z węzłami zamiast pasa, dzwonek modlitewny, mała księga w płótnie, bandaże w rolce, sandały z owijkami.
5. Nie: koło słońca na plecach, welony, latarnia, kij, zieleń. Biel nie może być przepalona ani plastikowa.

## `postac.baza_lowca` „Gajowy”
1. Podpis: krótka zielona pelerynka z ząbkowanym brzegiem i niski kołczan w poprzek lędźwi, z lotkami wystającymi z
   jednej strony poza obrys.
2. Skórzany kaftan #7A5232 sznurowany z boku, koszula lniana, zielone spodnie #4A5A34 (uwaga właściciela: sam brąz
   wygląda jak gołe ciało), wysokie miękkie buty z owijkami.
3. Zieleń #4A5A34 / #3E4A2C, akcent #4FA35A tylko na lotkach i lamówce, mosiądz stary.
4. Drobiazgi: rękawica łucznika na jednej dłoni, karwasz na drugiej, nóż w pochwie, zwinięta linka, wabik na ptaki, pióro
   przy zapince.
5. Nie: chusta na twarzy, liście i mech, kołczan na plecach w pionie. Różny od Tropiciela i Strażnika Lasu.
