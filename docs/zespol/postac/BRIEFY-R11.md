# Runda 11–13: dwanaście starych strojów na smukłym ciele (briefy)

Właściciel 2026-12-23: ze starych strojów zostają najciekawsze i najbardziej oryginalne, przerobione na nowe ciało, jako
tańsze skiny (400–600 Odłamków). Id kosmetyku i źródło zostają, zmienia się wygląd. Obraz starego stroju:
`/mnt/project-files/zespol/postac/STARE-R01/zrodla/{przod,tyl}/outfit_<id>.webp`.

Wspólne:
- **Zostaje pomysł, nie bryła.** Stary strój to gładkie pudełka z jedną barwą; po nowym ma być widać, że to ten sam skin, ale
  zrobiony jak stroje R01–R06 (100/100). Rozpoznawalne mają być: podpis i główne kolory.
- Ciało B v3 (`tools/postac/cialo_b.py`), wzór kodu: ostatnie stroje w `tools/postac/stroje/`. ≤ 12 000 trójkątów (cel 9–11
  tys.), warstwa ≤ 4000, 1 atlas 1024 + normal. 5+ drobiazgów, 3+ materiały, przetarcia i szwy.
- **Tańszy od nowych (1200–1800)**: bez świecenia, bez kości ruchomych ponad pelerynę / jeden ogon, jeden mocny podpis
  zamiast trzech. Tańszy nie znaczy gorzej wykonany.
- Podpis czytelny z 35 studów zza pleców. Nie powtarzaj podpisu z tabeli w `KARTA.md` ani z `BRIEFY-R10.md`.
- Nakrycie głowy modeluj na głowie 1,2 z zapasem 0,08 z przodu i 0,06 po bokach; napisz, co ma zostać widać z włosów.
- Miejsce na broń na plecach i w dłoni. Peleryna w biegu nie jest deską: fałdy w geometrii i łagodny łuk.
- Bez krwi, ran, czaszek z krwią. Szablonów Roblox, `lb_*`, `kb_*`, GLB i renderów nie commitować (repo publiczne).
- Dwa kierunki (v1a / v1b), własny wybór z uzasadnieniem, potem v2. Obejrzyj render z kamery gracza 1:1, zanim oddasz.
- Główna tkanina na osobnej masce (farbowanie): zapisz `vN_maska.png`.
- Oddanie w `/mnt/project-files/zespol/postac/R11/<id>/`: `vN_widoki.png` (przód, bok, tył, 3/4, chód, bieg),
  `vN_zblizenie.png`, `vN_kamera_gracza.png`, `vN_kamera_przod.png`, `vN_obok.png` (stary strój + nowy + jeden R01–R06),
  `vN_wlosy_bron.png`, `vN_roblox_mapy.png`, GLB, `vN_pomiary.json`, `WPISY.md`.

## R11
**`postac.pan_choragwi`** (`outfit_warrior_bannerlord`, Wojownik, 600)
1. Podpis: chorągiew rodu na krótkim drzewcu za prawym barkiem, granat ze złotą gwiazdą, postrzępiony brzeg.
2. Złocona zbroja płytowa, ale stare złoto #A8843C z rysami i ciemnymi szczelinami, nie żółty plastik; granat #26305A.
3. Tabard z szewronem i gwiazdą, przepasany; z tyłu krótka złotobrązowa peleryna do pół uda.
4. Drobiazgi: róg sygnałowy, zwinięty rozkaz z pieczęcią, sznury z chwostami, kółka na pasie.
5. Nie: hełm, druga chorągiew, latarnia (Zakon Lampy), rogi (Żelazny Lord).

**`postac.pogromca`** (`outfit_cleric_inquisitor`, Kapłan, 600)
1. Podpis: szeroki czarny kapelusz łowcy z klamrą i czerwona pelerynka z wysokim kołnierzem.
2. Czarny długi płaszcz z czerwoną podszewką #7A2428, na nim stalowy napierśnik z ośmioramiennym słońcem.
3. Drobiazgi: księga przypięta pasami na biodrze, łańcuch, fiolki ze święconą wodą, trzy drewniane kołki w pochwie.
4. Stal tylko na piersi i jednym barku. Sylwetka wąska i surowa, w kontrze do jasnych Kapłanów.
5. Nie: krzyże i symbole prawdziwych religii, maska, broń palna.

**`postac.straz_switu`** (`outfit_cleric_dawnguard`, Kapłan, 600)
1. Podpis: dwa skrzydełka z piór na barkach, uniesione ukośnie; kilka piór złamanych i związanych rzemykiem.
2. Złocony napierśnik i naramienniki (stare złoto), biała tunika do kolan z ochrowym pasem środkiem.
3. Pióra jak z orła: kremowe z ciemnym końcem, osadzone w złotej oprawie, nie blaszane.
4. Drobiazgi: lampka oliwna przy pasie (bez światła), sznur modlitewny, kolczuga pod pachami, owijki na dłoniach.
5. Nie: aureola (Kapłan Świtu), koło słońca (Pątnik Słońca), welon. Pióra nie wchodzą w głowę i broń na plecach.

**`postac.wilcza_skora`** (`outfit_hunter_wolfpelt`, Łowca, 500)
1. Podpis: cała skóra wilka przerzucona przez plecy, łapy związane na piersi, ogon zwisa z tyłu do kolan.
2. Łeb leży płasko na lewym barku, **nie na głowie** (to podpis Najemnika Północy). Bez ran i bez otwartych oczu.
3. Pod spodem szara wełniana koszula, skórzana kamizela, futrzane mankiety i cholewy.
4. Drobiazgi: naszyjnik z kłów, nóż z kości, kołczan w poprzek pleców pod skórą, rakiety śnieżne albo sidła przy pasie.
5. Futro jako bryły na krawędziach + malowane kosmyki; barwy #8E8A84, grzbiet #4E4A48. Zieleń albo rdza jako plama koloru
   na pasie, żeby strój nie był samym brązem.

## R12
**`postac.czarnoksieznik`** (`outfit_mage_warlock`, Mag, 600)
1. Podpis: kołnierz z krzywych czarnych cierni wokół karku i jeden naramiennik z kruczych piór.
2. Śliwkowa szata #3A2A42 z poszarpanym dołem, czarna pelerynka z tyłu, fiolet #7A4AA8 tylko w lamówce i chwostach.
3. Drobiazgi: talizmany z kości i sznurka, świeca przywiązana do pasa (bez światła), rękawice bez palców, pierścienie.
4. Nie: maska i rogi (Popielny Arcymag), kryształy, świecenie. Różny od Rycerza Zmierzchu także w szarości.

**`postac.druid_jesieni`** (`outfit_mage_autumn`, Mag, 500)
1. Podpis: płaszcz z zachodzących jesiennych liści (dębowe, klonowe) od barków do pasa, przechodzący w tkaną szatę.
2. Rdza #8A4A26, bursztyn #C8812E, brąz kory; zieleń mchu jako przeciwwaga na lamówkach i pasie.
3. Drobiazgi: pas z korzeni, żołędzie i jarzębina na sznurku, dwa grzybki na barku, torba na zioła.
4. Liście jako bryły tylko na krawędziach rzędów. Nie mylić ze Strażnikiem Lasu: tam zieleń i mech, tu opad i szata.

**`postac.gwiezdny_mag`** (`outfit_lc_wizard_star`, każda klasa, 600)
1. Podpis: spiczasty kapelusz z szerokim, pogniecionym rondem i złamanym czubem, na nim haftowane gwiazdy.
2. Granat #2A3566, kremowo-złoty haft w romby na rękawach i rąbku, szerokie rękawy.
3. Runda 0 pokazała takiego maga jako gładką bryłę i dostała ok. 30: tu decydują fałdy, łaty, haft i zagniecenia filcu.
4. Drobiazgi: mosiężny astrolab wielkości dłoni, zwój, sakiewka z gwiezdnym pyłem, guziki-księżyce.
5. Różny od Astrologa (mapa nieba na pelerynie): bez peleryny, cała uwaga na kapeluszu.

**`postac.cien`** (`outfit_lc_shade_night`, każda klasa, 500)
1. Podpis: głęboki kaptur i długi postrzępiony szal, którego dwa końce wiszą z tyłu do kolan (kołysane).
2. Czerń przełamana: grafit #2E2C34, śliwka #4A3A5A na owijkach, matowa stal. Trzy różne czernie z różną fakturą.
3. Skrzyżowane pasy z małymi nożami na piersi, owijki na przedramionach i łydkach, ciche buty z miękkiej skóry.
4. Kaptur odsłania twarz do brwi. Różny od Łowcy Nocy: bez chusty na twarzy i peleryny, sylwetka z owijek i szala.

## R13
**`postac.hrabia`** (`outfit_lc_tailcoat_count`, każda klasa, 500)
1. Podpis: frak z długimi, rozciętymi połami i wysokim białym żabotem.
2. Bordo #5E2430 z aksamitu, czarna kamizelka ze złotymi guzikami i łańcuszkiem, spodnie do kolan i wysokie buty.
3. Drobiazgi: zegarek, rękawiczki, laska albo monokl, pierścień, podszewka w drobny wzór widoczna w biegu.
4. Różny od Szlachcica (bufiaste rękawy, kreza): wąska, prosta linia.

**`postac.wladca_nocy`** (`outfit_lc_nightlord_black`, każda klasa, 600)
1. Podpis: ogromny stojący kołnierz z karminową podszewką i peleryna z dołem wyciętym jak skrzydło nietoperza.
2. Czarny mundur z karminową lamówką #8A2430, epolety ze starego złota, broszka z matowym granatem.
3. Drobiazgi: szarfa, klucz do krypty, pierścienie, haft nietoperzy w podszewce.
4. Bez krwi i kłów. Różny od Rycerza Zmierzchu: tkanina, nie zbroja.

**`postac.wedrowiec_zmierzchu`** (`outfit_lc_wanderer_indigo`, każda klasa, 500)
1. Podpis: szeroki słomkowy kapelusz z cieniem na twarzy i długi czerwony pas zawiązany z tyłu.
2. Indygo #2E3E6E farbowane nierówno, białe lamówki, wzór fal na rękawach i rąbku; warstwy przepasane.
3. Drobiazgi: zwinięta mata, drewniany pojemnik na lekarstwa na sznurku, owijki, słomiane sandały.
4. Kapelusz pleciony (splot w normalu, postrzępione rondo), nie gładki stożek.

**`postac.gwiezdna_suknia`** (`outfit_lc_rose_starry`, każda klasa, 600)
1. Podpis: suknia z trenem, na której haft gwiazd gęstnieje ku dołowi jak nocne niebo; fiolet w podszewce trenu.
2. Granat #2A2F66, kremowo-złoty panel z przodu, sznurowany gorset, krótkie bufki przy barkach.
3. Krój skromny, zakryty dekolt; pod rozcięciem spódnicy spodnie i buty, żeby postać mogła walczyć.
4. Drobiazgi: pas z gwiezdnych ogniw, rękawiczki, wachlarz przy pasie, spinka-gwiazda na ramieniu.
