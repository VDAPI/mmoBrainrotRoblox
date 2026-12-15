# Audyt: Potwory Elite (Elita I i Elita II)

Runda lochy-R01, 2026-12-15. Audyt z kodu i danych (bez Studio). Werdykt: **liczby i łup są przemyślane, ale elity
w świecie prawie nie różnią się od zwykłych potworów: wyglądają i walczą tak samo, a oznaczenia mówią czterema językami.**

## Stan teraz (co gracz robi i widzi)
1. Elita I stoi tylko w jaskiniach (12 jaskiń, 4–5 grup po 1–2 elity na jaskinię), wraca po 1,5–2,5 min. W otwartych
   łowiskach nie ma elit, chyba że trwa Krwawy Księżyc (15% szans, że wracająca grupa wróci jako jedna elita).
2. Elita II: dwie w każdej jaskini (każda swój rodzaj i swój łup) i 2–3 kryjówki na mapie regionu (czaszka na mapie).
   Wraca po ok. 6 min (lvl 20) do 10 min (lvl 100), w kryjówce 1,5× dłużej. Kto ją bił, dostaje własny licznik powrotu w HUD.
3. Siła wobec zwykłego potwora tego samego poziomu: Elita I ok. 3,5× życia, 1,36× obrażeń, +2 poziomy; Elita II
   11–16× życia, 1,4–1,7× obrażeń, +4 poziomy (Elita II jest na 2–3 graczy).
4. Rozpoznanie: model 1,25× (Elita II 1,5×) większy, imię innym kolorem (Elita łososiowo‑czerwona, Elita II fioletowa),
   własna nazwa (np. „Wilk Wataha”, „Alfa Watahy”), w ramce celu ★ / ★★, na minimapie większa kropka ze złotym rantem.
5. Walka: każda Elita I ma ten sam „Ciężki Cios” (stożek, 1,8 s ostrzeżenia). Każda Elita II ma ten sam zestaw
   „Druzgocący Cios” + „Doskok” + rzut w uciekającego, plus jedną umiejętność swojego gatunku.
6. Nagroda: Elita I daje przedmiot w 75% (+25% na drugi, Heroik 6%), rzadki materiał regionu 4%, esencje; Elita II
   1–2 przedmioty z własnych 2–3 grup miejsc (Legenda ok. 1,7% na przedmiot), rzadki materiał 30%, Gwiezdny Metal 2%.
   EXP celowo niski (za HP ok. 0,45× i 0,38× zwykłego potwora: elity są „po łup”).
7. Blokada poziomu: od 10 poziomów ponad Elitę I nie zadajesz obrażeń, przy Elicie II dopiero od 25.
   Ogłuszenia od graczy działają na Elitę II o połowę krócej (na Elitę I w pełni).
8. Autopolowanie zatrzymuje się, gdy w pobliżu żyje Elita II; zwykłych elit nigdy nie atakuje (z kodu; zachowanie przy bijącej Elicie I do sprawdzenia w Studio).

## Problemy (od najważniejszego)
1. **Elita wygląda jak zwykły potwór.** Ozdoby elit (rogi, runy, świecące oczy, fioletowa poświata) dokłada tylko
   generator klockowych modeli. 116 potworów ma już modele Tripo i one tych ozdób nie dostają: zostaje sama skala
   1,25× i kolor imienia. Gatunki różnią się wielkością, więc duży zwykły potwór bywa większy od małej elity.
   Gracz z daleka nie wie, w co się pakuje. *Dowód:* `MonsterViewController.cloneAsset` nie czyta wariantu;
   ozdoby tylko w `Anatomy.build` (l. 177–212); `Data/MonsterAssets` 116 wpisów.
2. **Cztery języki oznaczeń.** Tabliczka: Elita czerwona, Elita II fioletowa. Minimapa: obie złote. Ramka celu: ★ / ★★,
   a 👑 = boss. Karta na mapie świata: Elita II = 👑 (czyli to samo co boss w ramce celu). Brzeg minimapy: mosiężny ▲.
   *Dowód:* `TargetFrame.luau:70`, `WorldMap/CreatureCards.luau:298`, `Minimap.luau:290,834`, `UiPalette.plate` l. 239–240.
3. **Wszystkie elity walczą identycznie.** 49 rodzajów Elity I ma jeden i ten sam cios; umiejętność gatunku (skok
   wilka, szarża dzika, oddech wywerny) dostaje tylko Elita II. Elita II też ma wspólny zestaw, a „Uderzenie” (slam)
   dzieli 10 gatunków. Po trzeciej elicie gracz zna je wszystkie. *Dowód:* `Monster.luau:274`
   (`variant == "elite2" and def.ability`), `MonsterAbilities.KITS` l. 286–299.
4. **Elita I tylko w czerwonej strefie PvP.** Elita I jest zaprojektowana jako walka solo, ale stoi wyłącznie w
   jaskiniach (czerwone strefy). Gracz, który nie chce PvP, nie ma elit wcale; gracz poniżej ok. 9 poziomu też nie.
   Brakuje „przywódcy stada” w zwykłym łowisku. *Dowód:* `Data/Monsters` nagłówek; `AreaSpawns` (elity tylko w `cave`).
5. **Autopolowanie a Elita I w jaskini: prawdopodobnie (z kodu), do sprawdzenia w Studio.** Elita ma zasięg wykrycia 20 (zwykły 12) i atakuje
   autopolującego, a autopolowanie bierze tylko zwykłe potwory i nie zatrzymuje się przy Elicie I. Grozi to śmiercią
   „bez powodu”. *Dowód:* `AutoGrind.eligible` (`variant == "normal"`), `AutoGrindService.luau:130` (stop tylko Elita II/boss).
6. **Powód do polowania jest schowany.** Łup Elity II (grupy miejsc, rzadki materiał) widać tylko w karcie mapy świata.
   Ramka celu nie mówi nic o łupie, umiejętnościach, krótszych ogłuszeniach ani blokadzie (10 vs 25). Elita II na karcie
   mapy nie ma obrazka, tylko znak. *Dowód:* `CreatureCards.luau:300`, `Config.BossStunMultiplier`, `LevelLock.gapOf`.
7. **Elita II pojawia się bez sceny.** Tylko linijka w czacie („W okolicy pojawił się …!”). Bossy mają kartę wejścia,
   a Elita II, cel na kilka minut dla drużyny, nie ma nawet krótkiego banera przy pierwszym kontakcie.

## Propozycje
(Wielkość zmiany: S = mała, M = średnia, L = duża.)
- **P1 Znak elity na każdym modelu** (S–M; vfx-artysta + programista). Ozdoby niezależne od modelu: pierścień pod
  stopami (Elita: złoto, Elita II: fiolet z powolnymi runami), delikatne iskry u stóp, lekki zimny obrys.
  Kolory chłodne, bez czerwieni. Efekt: elitę rozpoznajesz z 40 m, także na telefonie.
- **P2 Jeden język oznaczeń** (S; projektant-ui). ★ Elita, ★★ Elita II, 👑 tylko boss, wszędzie tak samo (tabliczka,
  ramka celu, minimapa, karta mapy). Kolor Elity: złoto zamiast czerwieni, Elita II fiolet, boss pomarańcz.
  Gwiazdki także na tabliczce przed imieniem. *(Zmienia zapis DESIGN §15.1 „elita czerwona”.)*
- **P3 Elita I walczy jak swój gatunek** (M; balansista + programista). Elita I dostaje umiejętność swojego gatunku w
  słabszej wersji (ok. 0,7× obrażeń, dłuższe ostrzeżenie), Ciężki Cios zostaje jako drugi. Elita II zamiast wspólnego
  „Doskoku” ma ruch zależny od rodziny (bestia: doskok, nieumarły: przyzwanie 2 sług, mag: teleport). Efekt: każda
  elita to inna mała łamigłówka.
- **P4 Przywódcy stad w otwartych łowiskach** (M; projektant + balansista). Jedna Elita I na łowisko jako przywódca
  grupy (zgodnie z planem świata z 12-15: „wilki: przywódca + 3–5”), powrót 3–5 min, łup elity. Efekt: cel solo bez PvP,
  od pierwszych poziomów. *(Zmienia założenie DESIGN: „elity tylko w jaskiniach”.)*
- **P5 „Więcej ▸” w ramce celu elity** (S; projektant-ui). Pod (i): ikony umiejętności z nazwą, łup (grupy miejsc,
  najlepsza rzadkość, rzadki materiał), „Ogłuszenia ×½”, blokada z prawdziwą liczbą: „Bijesz do lvl N”, gdzie N = poziom Elity I + 9, Elity II + 24 (np. Elita II lvl 22: do lvl 46). Na wierzchu nic więcej niż dziś.
- **P6 Autopolowanie odpowiada elicie** (S; programista; po potwierdzeniu problemu 5 w Studio). Gdy Elita I bije autopolującego: walczy z nią do końca albo
  zatrzymuje się z komunikatem „Elita w pobliżu” (wybór w ustawieniach, domyślnie: zatrzymaj).
- **P7 Baner Elity II** (S; projektant-ui + pisarz). Przy pierwszym kontakcie 2 s: imię, „Elita II”, jedna linijka
  klimatu, ikony 2–3 ciosów. Licznik powrotu w HUD zostaje.
- **P8 Obrazek Elity II na karcie mapy** (S; grafik-2d). Portret z modelu Tripo z fioletowym pierścieniem zamiast glifu.

## Co zostawić
- Liczby siły i łupu (Elita solo 20–35 s, Elita II na 2–3 osoby, łup przypisany do rodzaju Elity II, pasma poziomów).
- Dwie Elity II na jaskinię z osobnymi powrotami i osobisty licznik powrotu w HUD.
- Kryjówki Elity II na mapie regionu (czaszka, nie zdradza, czy żyje) i osobne nazwy elit.
- Druzgocący Cios z długim ostrzeżeniem (2,2 s) i rzut w uciekającego: zakaz bezkarnego kitingu jest dobry.
- Blokada poziomu, krótsze ogłuszenia na Elicie II, Krwawy Księżyc z elitami: decyzje z 12-11 zostają.

## Pytania do właściciela
1. Czy w zwykłych łowiskach ma stać jedna Elita I jako przywódca stada (P4)? **Rekomendacja: tak**, cel solo bez PvP.
2. Czy kolor Elity zmienić z czerwonego na złoty, żeby wszędzie był jeden znak (P2)? **Rekomendacja: tak.**
3. Czy Elita I ma dostać umiejętność swojego gatunku (P3)? **Rekomendacja: tak**, w słabszej wersji niż Elita II.

## Technicznie
- Warianty i siła: `src/shared/Data/Combat.luau` (variants l. 139–147, goldVariantMultiplier, elite2Respawn*),
  `src/shared/Data/LevelCurves.luau` (eliteHp/Dmg, elitePairChance), `src/shared/Logic/MonsterStats.luau`.
- EXP: `src/shared/Data/Progression.luau` (variantMultiplier 1,5 / 4). Łup: `src/shared/Data/Rarities.luau` l. 250–269,
  `src/shared/Data/LootTables.luau` (ELITE2_SLOTS, RARE_DROPS, VARIANT_MATERIALS), `src/server/Services/LootService.luau:386`.
- Umiejętności: `src/shared/Data/MonsterAbilities.luau` (KITS), `src/shared/Logic/MonsterCast.luau`,
  `src/server/Entities/Monster.luau:274`.
- Rozmieszczenie: `src/shared/Logic/AreaSpawns.luau` (ELITE_RESPAWN 90–150, cave, lair), `src/shared/Data/Areas/*`.
- Wygląd: `src/client/Controllers/MonsterViewController.luau` (cloneAsset), `src/shared/Logic/Anatomy/init.luau`,
  `src/client/Controllers/MonsterPlateController.luau`, `src/client/UI/Screens/Hud/{TargetFrame,Minimap,Elite2Timer}.luau`,
  `src/client/UI/Screens/WorldMap/CreatureCards.luau`, `src/shared/Data/UiPalette.luau` (plate).
- Blokada / ogłuszenia: `src/shared/Logic/LevelLock.luau`, `src/shared/Config.luau` (LevelLock, BossStunMultiplier),
  `src/server/Services/StatusEffectService.luau:716` (IsBossLike: boss i elite2).
- Autopolowanie: `src/shared/Logic/AutoGrind.luau` (eligible), `src/server/Services/AutoGrindService.luau:123–131`.
- Krwawy Księżyc: `src/server/Services/BloodMoonService.luau:633`, `src/shared/Logic/BloodMoon.luau` (rollElite, punkty).
- Liczby siły policzone skryptem Lune `/tmp/audyt/lochy-elity/stats.luau` (MonsterStats + Exp z repo).
