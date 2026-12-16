# hud.cel: ramka celu, pasek bossa, czar celu (R01, audyt)

## Teraz
- Ramka celu 420×92 u góry na środku: nazwa w kolorze rangi + ★/★★, odległość, linia „Poziom N · Elita”, pasek życia
  z liczbami (gracz: %). Efekty celu pod ramką (PC) albo w swoim miejscu (telefon).
- Brak portretu i brak ramki rangi: elita różni się od zwykłego tylko kolorem nazwy i obrysu 1 px (`TargetFrame.luau:221-228`).
- Gracz jako cel: nazwa, „Poziom · klasa”, życie w %, przycisk „Akcje” 120×52 obok ramki (telefon „⋯” 44).
- Boss lochu: bez ramki celu (`TargetFrame.luau:164-168`), zamiast niej pasek u góry (`DungeonController.luau:70-232`):
  tytuł „Nazwa · Faza 2/3 · SZAŁ” goły na świecie, czerwony pasek 22 px, „Pozostały czas: 9:40”, pasek przerwania.
- Czar bossa/Elity II: tylko tabliczka nad głową w świecie (`Vfx/BossCastBar.luau`) + alarm w pasie wiadomości.
  `Hud/CastBar.luau` to pasek rzucania GRACZA, nie celu.
- Pomocnik bossa jako cel: zwykła ramka 420×92 pod paskiem bossa (`HudZones.luau:272-287`).

## Problemy (ranking)
1. **Gracz nie widzi szału ani furii.** Pasek liczy tylko twardy limit 15 min (`DungeonService.luau:599`,
   `DungeonController.luau:203-214`), a szał przychodzi po 8 min, furia minutę później (`Bosses.luau:195, 794`).
   Do stanu `boss` nie trafia `enrageAt` ani liczba impulsów furii (`DungeonService.luau:494-505`).
2. **Fazy są niewidoczne na pasku.** Progi 70 % i 35 % (`Bosses.luau:127`) są tylko w tekście „Faza 2/3”; gracz nie wie,
   kiedy przyjdą przywołania i tarcza.
3. **Czar celu nie ma miejsca w HUD.** Ramka celu nie pokazuje rzucania; jedyny pasek wisi nad głową bossa i znika
   z ekranu, gdy kamera patrzy gdzie indziej. WoW/Lost Ark: pasek czaru zawsze pod ramką celu.
4. **Tarcza z pomocników bez licznika.** Pasek robi się niebieski (`DungeonController.luau:164`) i napis „nietykalna”,
   ale nie mówi, ilu pomocników zostało (Grimrok: 8 zwiadowców, `Bosses.luau:191-192`).
5. **Elita nie wygląda na elitę.** Tylko kolor obrysu i gwiazdka w tekście; brak złotej ramki/medalionu jak w każdej
   dobrej grze. Boss świata wchodzi jako `normal` (`WorldBossService.luau:605`), więc w ramce wygląda jak zwykły potwór.
6. **Tytuł bossa bez tła** (`DungeonController.luau:121-150`, `BackgroundTransparency = 1`) na jasnym niebie/śniegu
   ginie; tagi SZAŁ/nietykalna/oszołomienie doklejane w jedną linię przekraczają limit HUD 32.
7. **Odległość zawsze na wierzchu** (`TargetFrame.luau:260-274`): szum; ważna tylko, gdy cel jest za daleko.
8. Drobne: przycisk „Akcje” 120×52 odstaje od ramki jak obcy klocek; menu gracza otwiera się w stałym punkcie
   ekranu (`TargetFrame.luau:211-213`); brak śladu obrażeń (pasek skacze, nie widać dużego trafienia); na telefonie
   pas bossa bez liczb, a ramki celu dla bossa nie ma (`DungeonController.luau:14-16`).

## Propozycja
- **P1 (M) Nowa ramka celu**: medalion 76 px z portretem i poziomem po lewej, nazwa + mała tabliczka rangi, pasek 20 px
  z liczbami po lewej i % po prawej, biały ślad obrażeń. Ranga = ramka: zwykły żelazo, Elita złoty rant + narożniki +
  poświata, Elita II to samo + fioletowy kamień, gracz wrogi czerwony rant + „PvP”. Za wysoki poziom: szary + kłódka.
- **P2 (M) Pasek czaru celu** pod ramką (i pod paskiem bossa): ikona, nazwa, sekundy; bursztyn = uciekaj z pola,
  fiolet + „PRZERWIJ” = kanał do przerwania (dzisiejszy ChannelBar), szary = nie da się. Tabliczka nad głową zostaje
  cieńsza, bez tekstu (pytanie 1).
- **P3 (M) Pasek bossa na płycie**: medalion bossa z 3 rombami faz, nazwa na płycie, progi faz na pasku (II, III),
  chip „🛡 N” = żywi pomocnicy z tarczą, ślad obrażeń. Tytuł zawsze na tle.
- **P4 (S kod + serwer) Zegar szału**: prawy medalion z pierścieniem „1:12 do szału”; po szale czerwona ramka, „×3
  furia 4 s”. Twardy limit 15 min pod (i)/Alt. Serwer dopisuje `enrageAt`, `furyPulses`, `nextFury`, `shieldAdds`.
- **P5 (S) Pomocnik pod paskiem** jako niska ramka 330×46 z „🛡 osłania”; nie spycha pasa wiadomości tak jak 92 px.
- **P6 (S) Mniej tekstu**: odległość tylko poza zasięgiem (czerwona); „Akcje ▾” jako język pod ramką gracza
  (PC też prawy klik), menu otwiera się przy ramce; boss świata dostaje ramkę rangi „boss”.
- Telefon: ramka 220×52 (medalion 46), pas bossa 28 px z progami, chipem 🛡 i zegarem, czar bossa 18 px pod pasem.
- Wariant B: fazy jako 3 osobne odcinki, herb bossa nad paskiem, czar jako lont z iskrą, cel jako medalion
  z pierścieniem życia (Lost Ark). Ładniejszy, ale słabiej czyta się % i liczby; polecam A.

## Co zostawić
- Miejsca z `HudZones`/`PhoneHud` (pasmo celu, addFrame pod paskiem, targetActions), kolory nazw z `UiPalette.plate`.
- Brak drugiej ramki dla bossa (jedna treść w jednym miejscu), ChannelBar jako wspólny komponent z bossem świata.
- Kolor czasu (żółty < 3 min, czerwony < 1 min) przenieść na zegar szału.

## Pytania do właściciela
1. Czar bossa: pasek w HUD pod paskiem bossa + cienka kreska nad głową bez napisu? **Rekomendacja: tak** (dziś nazwa
   jest i w świecie, i w alarmie; zostaje HUD + alarm dla dużych ataków).
2. Wygląd: A (płyta z medalionami) czy B (segmenty faz + herb)? **Rekomendacja: A**, B jako pomysł na bossa świata.

## Wdrożenie
- Pliki: `Screens/Hud/TargetFrame.luau` (medalion, rangi, ślad, czar, odległość warunkowa), `Controllers/DungeonController.luau`
  (bossBar → nowy komponent), nowy `Components/BossBar.luau` (dungeon + boss świata), `Components/CastLine.luau`
  (czar celu, wspólny z ChannelBar), `Vfx/BossCastBar.luau` (cieńsza tabliczka), `Logic/HudZones.luau` (TARGET h 78,
  addFrame 46, BOSS_BAR h 112 → ~120 z linią czaru), `Logic/PhoneHud.luau` (target h 52, pas 28),
  serwer `DungeonService.publish` (+`enrageAt`, `furyPulses`, `nextFury`, `shieldAdds`), czar celu: atrybut na modelu
  (`CastName`, `CastEndsAt`, `CastKind`) z `Logic/BossCast`. Teksty: „do szału”, „furia”, „PRZERWIJ”, „osłania” (pl/en).
- Wspólne z innymi rzeczami: pasek (`.bar` + ślad) z `hud.postac`, medalion z `hud.postac`/`hud.grupa`, ikony efektów z `hud.efekty`.
- Ryzyka: wyższe pasmo celu przesuwa pas wiadomości i HudBar (`specy hudzones`), portret potwora wymaga ikon/renderów
  (dziś brak; na start emoji/sylwetka rodziny potwora); medalion 92 px bossa musi zmieścić się w MARGIN na 1280.

## Poprawki po krytyku (R01, druga próba)
- Portrety: zamiast emoji jednobarwne herby SVG (`cel.js`: wódz goblinów, zwiadowca, wilk, lisz, łuk klasy, niedźwiedź, skorpion), kremowe na łupku z bursztynowym konturem 2 px, w pierścieniu medalionu skopiowanym z `hud.postac`. Ikony efektów, czarów, tarczy, szału, kłódki i slotów to też herby; menu z `ikony/svg/A`.
- Progi faz: zamiast podpisów „III/II” (8 px, odwrotna kolejność) romby na pasku: jasny = następny próg, ciemny = minięty. Życie i tarcza: gładki gradient z ciemniejszym dołem 30%, bez skośnych pasów.
- Pasek czaru: nazwa ucina się wielokropkiem, „PRZERWIJ” stoi przy czasie na prawym końcu. Tekst min. 12 px (tel. 11 px), czasy osłabień na ciemnej plakietce w rogu ikony; plakietka tarczy na telefonie wewnątrz pasa bossa.
- Płytki = kute żelazo (profil 3 px, jaśniejsza górna krawędź, nity), ramka postaci na makieta_pc to medalion z `hud.postac`.
