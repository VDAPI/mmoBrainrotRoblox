# E00: uderzenie i dźwięk wszystkich 113 umiejętności (audyt wspólnej warstwy, 2026-12-23)
Źródło: sam kod, bez Studio i bez odsłuchu. Długości plików z `docs/ASSETS.md`. Zakres: dźwięk, siła ciosu, kamera, hitstop, reakcja wroga, błysk, liczby.
Obrażenia, `hit` / `release` / `land` i serwer bez zmian.

## 1. Wnioski
1. **Mamy dobre pliki broni i trafień, a umiejętności ich nie używają.** Atak podstawowy gra paczkę `vs_*` (świst miecza, cięcie, cięciwa, kusza). Uderzenie wszystkich 113
   umiejętności składa się z ok. 20 krótkich plików Roblox, w tym dźwięków interfejsu (wybór po nazwie, „nieodsłuchane”): `bass` w 26 umiejętnościach, `snap` w 21.
   Dlatego Potężny Cios może brzmieć słabiej niż zwykły atak.
2. **Trafiony wróg nie zna wagi umiejętności.** Odchylenie i błysk zależą tylko od „zwykły / kryt / zabójstwo” (`HitFx.tiers`). Trzęsienie Ziemi i Ognisty Pocisk ruszają potworem tak samo.
3. **Hitstop potwora nie zatrzymuje potwora.** `AnimationController.Hitstop` przesuwa `attackStart` i zaczyna drgnięcie od nowa; poza cofa się o ułamek sekundy zamiast stać. Szkielety
   z `bipedAction` nie stają wcale. Naprawdę zastyga tylko postać gracza.
4. **Hitstop bez kryta ma 18 z 113** (15 Wojownika, 3 Kapłana), Łowca i Mag 0. Przy obszarach i stożkach dostaje go sam rzucający, bo zdarzenie nie ma jednego celu `t`.
5. **Wstrząs umiejętności nie ma kierunku**, choć `CameraShake.Kick(siła, kierunek)` go umie (`SetShake` przekazuje samą siłę). 51 umiejętności trzęsie kamerą, a 26 „średnich” nie robi nic.
6. **Ogon dźwięku nie istnieje** poza trzema falami (`firewall`, `meteorStorm`, `cataclysm`). 10 wielofalowych ma fale 2+ bez własnego dźwięku; zatrzask `huntersSnare` też jest niemy.
7. **Zapowiedź startuje zawsze w 0 s**, a nowe ruchy mają najpierw zamach. W 24 zapowiedź cichnie co najmniej 0,1 s przed ciosem, w 17 wchodzi ponad 0,35 s w cios, w 25 to ten sam plik co cios.

## 2. Jak jest dziś

### Dźwięk
- Kolejność: `skill.<id>.cast` (14 umiejętności) albo `skill.<id>.voice` (96), potem `skill.<id>` w chwili zdarzenia (wszystkie 113 mają ID, zapas `skill.default.*` nie gra nigdy).
- Bez zapowiedzi: `resurrection`, `disengage`, `blink` (cios przed 0,12 s, więc słusznie).
- Pocisk: `skill.<id>` gra przy **wylocie**. Przy dolocie `skill.impact.<żywioł>`, a u Łowcy (6 pocisków bez żywiołu) tylko materiał celu.
- Na każdym trafieniu: `hit.<materiał>`, do tego `hit.crit` albo (zabójstwo) `skill.execute`. Warstwa broni `weapon.<grupa>.hit` jest wyłączona dla umiejętności (`hitWeapon` kończy przy `event.sk`).
- Zdarzenia ruchów się nie zmieniły, więc dźwięk **ciosu** jest na czas. Zły bywa czas **zapowiedzi** i **przerwy**: `miracle` 0,67 s ciszy, `pyroblast` 0,59, `glacialSpike` 0,46, `advanceOrder` 0,35,
  `snarefield` 0,31, `heavyBolt` 0,27, `tempest` 0,26, `earthquake` 0,25. Świst Wojownika (`swoosh` 0,2 s) mija, zanim ostrze ruszy.
- Czary, które lądują później (`landsAfter`: `meteor`, `hammerOfHeaven`, `cataclysm`, `fireball`, `elementalBurst`, `thunderStrike`), spadają w ciszy.

### Wstrząs i hitstop
| Rzecz | Dziś |
|---|---|
| Waga | `Logic/SkillJuice.weightOf`: lista `LIGHT` → `HEAVY` albo finiszer → `shake` ≥ 0,45 → jakikolwiek `shake` lub `hitstop` = średnia → pomoc, pułapka, doskok = lekka. Wynik: 21 ciężkich, 56 średnich, 36 lekkich |
| Wstrząs własny | `max(SkillVfx.shake, waga)`: lekka 0, średnia 0, ciężka 0,45; najwyżej 0,75 st. × siła, 0,16–0,38 s; fale 2+ połowa; co najmniej 60% siły z daleka |
| Wstrząs cudzy | połowa, gaśnie na 40 st. |
| Kryt / zabójstwo | dokładają drugi, kierunkowy wstrząs 0,18 / 0,28 do wstrząsu umiejętności |
| Hitstop | wpis `SkillVfx.hitstop` 0,04–0,08 s albo kryt / zabójstwo 0,09 s; co najmniej 2 klatki (telefon 0,067 s), najwyżej 0,16 s |
| Wielofalowe | każda fala zatrzymuje postać i przesuwa ruch: przy 30 klatkach trzecia fala `bladeWhirl` i `titansWrath` wypada w ruchu ok. 0,13 s za serwerem |
| Czary i strzały | kryt zatrzymuje też maga lub łucznika, choć pocisk trafia, gdy on robi już coś innego |

### Reakcja wroga
| Zdarzenie | Zwykły potwór | Boss |
|---|---|---|
| Cios bez kryta (lekki i ciężki) | odchylenie ×1 od rzucającego, biały błysk 0,6 na 0,15 s | odchylenie ×0,35 (szkielety: ok. 1/3 bandyty, w dużym ataku jeszcze −80 do −92%), ten sam błysk |
| Kryt / zabójstwo | ×1,5 / ×1,6, błysk złoty / pełny biały, gwiazda, huk kryta, wstrząs | jak wyżej; śmierć: wstrząs 0,5 |
| Rzut (`knockback`, `pull`) | serwer przesuwa ciało przez 0,22 s; brak pozy rzutu, zwykłe odchylenie; przy przyciąganiu ciało chyli się w złą stronę | nie rusza się wcale |
| Zamrożenie | zastyga poza (biped, czworonóg, latacz, sztywne); stare modele z klocków i klipy szkieletowe ruszają się dalej; aura szronu | poza nie zastyga, zostaje aura |
| Porażenie / ogłuszenie | oszołomiona poza i gwiazdki, ale sam cios pioruna wygląda jak każdy inny | czas ×0,5, bez pozy oszołomienia |
| Podpalenie | tylko aura; tik nie daje błysku ani drgnięcia (słusznie) | jak obok |

- Drgnięcie najwyżej co 0,1 s, silniejsze przebija słabsze. W zamachu z telegrafem ciało tylko lekko drży: **tak ma zostać**, telegraf musi być czytelny.
- Błysk: jeden `Highlight` na cel, najwyżej 20, na telefonie 8. Kolor nie zna żywiołu.
- Liczby: umiejętność +6 px, obrys w kolorze umiejętności, kryt 40 px. Dobre, **bez zmian**.

### Ustawienia gracza
- „Odczucie trafień” 0–150% skaluje błysk, iskry, hitstop i wstrząs; 0 wyłącza wszystko. Nowe rzeczy idą pod ten sam suwak, **bez nowej opcji**.
- Grafika: wstrząs ×0,6 / 0,85 / 1. Dźwięk: 16 głosów, telefon 10; cudze ×0,6, na niskiej jeszcze ×0,5.

## 3. Propozycja: jedna waga, pięć małych zmian
Jedna tabela w `Data/SkillJuice.WEIGHTS` steruje wszystkim. Cztery wagi, przypisane jawnie (sekcja 4), zamiast zgadywania.

| Waga | Hitstop celu | Odchylenie | Wstrząs | Zbliżenie | Ogon | Co gracz poczuje |
|---|---|---|---|---|---|---|
| lekka | 0,035 s | ×1 | 0 | – | – | szybkie „pyk”, nie męczy |
| średnia | 0,06 s | ×1,25 | 0,15 | – | – | cios ma opór |
| ciężka | 0,085 s | ×1,6 | 0,45 | – | tak | ciało wroga leci w bok, kamera idzie za ciosem |
| popisowa | 0,12 s | ×1,9 | 0,65 | 3° na 0,3 s | tak, dłuższy | świat na chwilę staje |

Wstrząs = `max(SkillVfx.shake, waga)` jak dziś. Pomoc (leczenie, wzmocnienia) bez hitstopu i odchylenia, wstrząs tylko z wpisu; wagę czują przez ogon i zbliżenie.
Kryt i zabójstwo biorą większą wartość z obu tabel, wstrząsy się nie dodają.

### P1. Waga trafia do wroga i jest jednym źródłem hitstopu (najpierw)
- **Pliki:** `Data/SkillJuice` (pola `stop`, `lean`; listy wag), `Logic/SkillJuice.weightOf`, `CombatFxController.onDamage`, `VfxController.onImpact` (usunąć blok hitstopu), `Data/SkillVfx` (usunąć 18 pól `hitstop`).
- **Zarys:** `onDamage` zna `event.sk`, więc bierze wagę i podaje `stop` do `HitFeel.hitstop(…, skillHitstop, …)`; ten parametr **już jest, nikt go nie używa**. Odchylenie = `max(tier.lean, waga.lean)`.
  Dzięki zdarzeniu „dmg” zatrzymanie dostaje każdy trafiony cel, dokładnie z liczbą, a unik nie daje nic. Rzucający staje raz na rzut i tylko, gdy ruch ma `hit` (nie `release`), a cel stoi do 12 st. od niego
  (samo `delivery = "melee"` nie wystarczy: Święty Cios i Osąd mają w danych `ranged`).
- **Ryzyko:** małe. Obszary co 0,4–0,5 s szarpałyby wrogiem, więc hitstop celu najwyżej raz na 0,25 s (z wyjątkiem krytu). Test wag i test `hitstop ≤ 0,08` do poprawy.
- **Koszt:** ok. 60 linii, mniej danych niż dziś, wydajność bez zmian.

### P2. Prawdziwe zatrzymanie potwora
- **Pliki:** `AnimationController` (`Hitstop`, `MonsterHit`, pętla `step`, `renderStep` dla czworonogów z przypiętymi stopami).
- **Zarys:** `s.holdUntil = now + sekundy`; do tej chwili pętla pomija pozowanie (poza zostaje), potem drgnięcie rusza od końca zatrzymania. `attackStart` przesunięty jak dziś, a `bipedAction.start` razem z nim.
  Nie w zamachu z telegrafem i nie po śmierci. Modele z `AnimationTrack` zostają jak dziś.
- **Boss:** nie zastyga (jego ciosy muszą być na czas). W zamian przy wadze ciężkiej i popisowej błysk 0,22 s zamiast 0,15.
- **Ryzyko:** średnie, trzy ścieżki rysowania; do obejrzenia w Studio na wilku, bandycie i Grimroku. **Koszt:** ok. 25 linii; w trakcie zatrzymania mniej pracy procesora niż teraz.

### P3. Kamera: kierunek i krótkie zbliżenie
- **Pliki:** `VfxController.shakeNear` i `SetShake` (drugi argument), `Vfx/CameraShake`, `Data/SkillJuice` (`zoom`), `Config.Vfx.shake`.
- **Zarys:** `toward` = od rzucającego do miejsca ciosu; obszar wokół siebie bez kierunku (szarpnięcie w pionie jak dziś). Zbliżenie: ten sam krok renderu odejmuje do 3° od `FieldOfView` (0,05 s w dół, 0,25 s powrót).
  Tylko nasza popisowa, raz na rzut (pierwsze pełne `momentPunch`), przy ciosie, nie przy rzuceniu.
- **Ryzyko:** małe. Działa tylko przy `CameraType.Custom` i bez aktywnego `FilmController`; `FieldOfView` wraca do zapamiętanej wartości także po śmierci i zmianie mapy. Suwak 0 wyłącza. **Koszt:** ok. 35 linii, tylko w trakcie szarpnięcia.

### P4. Wróg reaguje na żywioł i rzut
- **Pliki:** `Data/HitFx` (tabela `byElement`), `CombatFxController.onDamage`, `AnimationController.MonsterHit` (kierunek z mnożnikiem −1).
- **Zarys:** żadnych nowych emiterów, tylko błysk i odchylenie, które już grają:

| Żywioł / efekt | Błysk | Ciało |
|---|---|---|
| ogień | `#FF9A3C`, gaśnie 0,28 s | jak waga |
| lód | `#BFE8FF`, 0,22 s | hitstop ×1,4 (sztywnieje), odchylenie ×0,7 |
| piorun | `#C9B8FF`, dwa krótkie błyski co 0,06 s | odchylenie ×1,2 |
| trucizna | `#B6F27A`, 0,2 s | jak waga |
| światło | `#FFE7A0`, 0,2 s | jak waga |
| rzut / przyciągnięcie | biały | ×1,5 / kierunek odwrócony |

- **Ryzyko:** małe; gracze dalej dostają ciepły błysk (`tiers.hurt`), kryt dalej złoty. Barwne błyski mniej jaskrawe niż biały (0,5 zamiast 0,6). Podwójny błysk najwyżej raz na 0,4 s na cel (wrażliwość na migotanie).
  Rzut i przyciągnięcie z rangi 5 / 10 nie są w danych bazowych; klient zna tylko `skill.knockback` i `skill.pull`, reszta zostaje przy wadze.
  Zdarzenie „dmg” nie niesie żywiołu, więc bierzemy `skill.element` (u Kapłana światło); umiejętności z żywiołem broni zostają białe. **Koszt:** ok. 40 linii.

### P5. Dźwięk: prawdziwe pliki, dobry moment, ogon
- **Pliki:** `Data/Sfx` (ID, klucze `skill.tail.<styl>`, `.wave`, `huntersSnare.trigger`), `Data/SkillJuice` (`lead` stylu), `VfxController` (zapowiedź przez `Clock.after`), `CombatFxController.hitWeapon`.
- **Zarys:**
  1. *Zapowiedź na czas:* fizyczne klasy grają świst **broni w ręce** (`SfxRules.weaponKey(typ, "swing")`, już jest) w chwili `cios − 0,12 s`, a nie w 0. Łowca gra naciąg łuku lub korbę kuszy od 0.
     Czary zostają od 0, a długie skupienia (`miracle`, `pyroblast`, `glacialSpike`) powtarzają głos co 0,35 s do końca `ct`; przerwany rzut ucisza resztę (`castTokens`).
  2. *Uderzenie:* fizyczne umiejętności Wojownika i Łowcy dostają na trafieniu `weapon.<grupa>.hit` (zdjęty warunek `event.sk`), a wylot strzału `vs_w_bow_release` / `vs_w_crossbow_release` zamiast `snap`.
     Dolot arkany i światła: `vs_hit_magic_1` jako druga warstwa.
  3. *Ogon* (ciężka i popisowa): jeden cichy głos 0,12 s po ciosie, ten sam styl niżej (wysokość 0,85, głośność 0,25): stal `vs_hit_armor`, ogień i piorun `bass`, lód `vs_hit_bone_1`, światło `stinger`, łowca `whoosh3`.
     Popisowa ma drugi po 0,3 s.
  4. *Fale 2+:* 10 niemych umiejętności dostaje klucz `.wave` z istniejącego pliku, głośność 0,35, naprzemiennie dwie wysokości.
- **Ryzyko:** średnie, bo nikt tych plików nie odsłuchał w tych rolach; właściciel musi posłuchać. Testy pilnują wysokości 0,85–1,15 i listy w `docs/ASSETS.md`.
  Uwaga: dźwięk zabójstwa to `skill.execute`, więc zmiana Egzekucji zmienia każde zabójstwo. Zmiana `ids` w `UPLOADS` kasuje własną wysokość klucza (`applyUploads`), więc nowe ID wpisać w `OWN`.
- **Koszt:** ok. 60 linii, głównie dane. Ogon tylko dla nas i z najniższym priorytetem; na telefonie bez drugiego ogona (10 głosów).

### Kolejność i czego nie robić
- Kolejność: **P1 + P2** (najwięcej czucia), **P5** (najwięcej „fajnie”), **P3**, **P4**.
- Pierwsze 5 minut: Potężny Cios i Celny Strzał od razu brzmią jak broń w ręce, wilk zatrzymuje się na ostrzu i odchyla od ciosu, a Ognisty Pocisk błyska na nim żarem.
- Nie: zwalnianie czasu gry, nowe cząstki, nowe ustawienie, większe liczby, hitstop w telegrafie bossa, wstrząs od cudzych popisowych mocniejszy niż dziś, 113 osobnych dźwięków.
- Do zrobienia później przez właściciela: prawdziwe pliki ognia, lodu, pioruna i światła (paczka `vs_*` ma tylko ogólną magię).

## 4. Wszystkie 113: dźwięk dziś i waga
Pliki: `slash`, `lunge`, `swoosh`, `whoosh1–4`, `unsheath`, `collide` (tępe), `bass` (niski huk), `snap` (trzask), `switch` (klik), `ping`, `sweep`, `select1/2` (dzwonek UI), `stinger` (akord), `cute`, `whistle`, `paper`, `splat`.
**Pogrubiona zapowiedź** = własny klucz `.cast`, reszta = wspólny głos stylu. `łuk*` = naciąg z paczki, długość nieznana. „Moment” = cios, wylot albo koniec skupienia. Hitstop i wstrząs: wartości z danych, bez kryta.
Nowe wagi: 30 lekkich, 36 średnich, 33 ciężkie, 14 popisowych. `meteor` jest popisowy mimo odnowienia 20 s, bo ma dziś najmocniejszy wstrząs w grze (0,8).

**Wojownik**

| Umiejętność | Moment (s) | Zapowiedź | Uderzenie / wylot | Dolot / fale | Uwaga do czasu | Hitstop dziś | Wstrząs dziś | Waga dziś → nowa |
|---|---|---|---|---|---|---|---|---|
| mightyStrike | 0,3 | unsheath | slash/lunge | – | – | 0,07 | 0,25 | średnia |
| charge | 0,15 | swoosh | collide | – | – | 0,06 | 0,35 | średnia → **ciężka** |
| bladeWhirl | 0,18 | whoosh1 | swoosh/whoosh1 | fale 2+ **nieme** | zapowiedź trwa 0,65 s po ciosie; ten sam plik co cios | 0,04 | – | średnia |
| taunt | 0,2 | unsheath | unsheath | – | zapowiedź trwa 0,41 s po ciosie; ten sam plik co cios | – | – | średnia → **lekka** |
| bloodlust | 0,4 | swoosh | bass | – | cisza 0,21 s przed ciosem | – | – | lekka → **średnia** |
| earthquake | 0,48 | **swoosh** | bass | – | cisza 0,25 s przed ciosem | 0,08 | 0,6 | ciężka |
| intercept | 0,15 | unsheath | whoosh2/unsheath | – | zapowiedź trwa 0,52 s po ciosie; ten sam plik co cios | – | – | lekka |
| lastBastion | 0,18 | swoosh | unsheath | – | – | – | – | lekka → **ciężka** |
| shieldWall | 0,46 | whoosh1 | unsheath/bass | – | zapowiedź trwa 0,42 s po ciosie | – | 0,35 | średnia → **popisowa** |
| cleave | 0,27 | unsheath | slash/swoosh | – | – | 0,06 | – | średnia |
| rend | 0,32 | swoosh | slash | – | cisza 0,14 s przed ciosem | 0,08 | 0,45 | ciężka |
| titansWrath | 0,3 | **swoosh** | bass | fale 2+ **nieme** | – | 0,06 | 0,7 | ciężka → **popisowa** |
| carnage | 0,4 | unsheath | bass/collide | – | – | – | – | lekka → **ciężka** |
| battleCry | 0,3 | swoosh | unsheath/bass | – | – | – | 0,2 | średnia |
| warBanner | 0,4 | whoosh1 | collide | – | zapowiedź trwa 0,52 s po ciosie | – | 0,25 | średnia → **ciężka** |
| crushingBlow | 0,4 | unsheath | bass/collide | – | – | 0,08 | 0,5 | ciężka |
| advanceOrder | 0,54 | swoosh | bass/unsheath | – | cisza 0,35 s przed ciosem | – | 0,4 | średnia → **popisowa** |
| shieldSweep | 0,24 | whoosh1 | swoosh/unsheath | – | zapowiedź trwa 0,57 s po ciosie | 0,05 | 0,2 | średnia |
| shieldBash | 0,22 | unsheath | collide/unsheath | – | zapowiedź trwa 0,43 s po ciosie; ten sam plik co cios | 0,08 | 0,3 | średnia → **ciężka** |
| vindicate | 0,3 | swoosh | slash/select2 | – | – | 0,08 | 0,35 | średnia → **ciężka** |
| brutalStrike | 0,3 | whoosh1 | lunge/collide | – | zapowiedź trwa 0,55 s po ciosie | 0,08 | 0,3 | średnia |
| sunder | 0,32 | unsheath | slash/collide | – | – | 0,07 | 0,3 | średnia |
| warStomp | 0,3 | swoosh | bass | – | cisza 0,12 s przed ciosem | 0,06 | 0,5 | ciężka |
| execute | 0,4 | whoosh1 | lunge/bass | – | zapowiedź trwa 0,38 s po ciosie | 0,08 | 0,45 | ciężka |
| duel | 0,22 | unsheath | unsheath | – | zapowiedź trwa 0,47 s po ciosie; ten sam plik co cios | – | – | lekka |

**Kapłan**

| Umiejętność | Moment (s) | Zapowiedź | Uderzenie / wylot | Dolot / fale | Uwaga do czasu | Hitstop dziś | Wstrząs dziś | Waga dziś → nowa |
|---|---|---|---|---|---|---|---|---|
| holyStrike | 0,25 | select2 | select2 | – | ten sam plik co cios | 0,06 | – | średnia |
| heal | 0,25 | select1 | cute | – | – | – | – | lekka |
| radiance | 0,3 | select1 | stinger | – | – | – | – | średnia |
| circleOfLight | 0,5 | cute | select1 | – | cisza 0,22 s przed ciosem | – | – | lekka → **średnia** |
| shieldOfFaith | 0,2 | sweep | select2 | – | zapowiedź trwa 0,39 s po ciosie | – | – | lekka |
| judgement | 0,36 | **whoosh4** | bass | – | – | 0,08 | 0,5 | ciężka |
| renew | 0,35 | select1 | cute | – | – | – | – | lekka |
| sanctuary | 0,4 | cute | select1 | – | cisza 0,13 s przed ciosem | – | – | lekka → **średnia** |
| divineIntervention | 0,45 | select1 | stinger | – | – | – | 0,3 | średnia → **popisowa** |
| guardianAngel | 0,45 | **stinger** | stinger | – | zapowiedź trwa 1,22 s po ciosie; ten sam plik co cios | – | – | lekka → **popisowa** |
| resurrection | 0 | brak (cios od razu) | stinger | – | – | – | – | lekka → **ciężka** |
| fortuneDice | 0,25 | select2 | snap | – | – | – | – | lekka |
| prayer | 0,4 | select1 | select1 | – | ten sam plik co cios | – | – | lekka |
| wheelOfFortune | 0,5 | sweep | snap/stinger | – | – | – | 0,3 | średnia → **popisowa** |
| purify | 0,3 | cute | sweep | – | – | – | – | lekka |
| brandOfLight | 0,25 | select2 | select2/sweep | – | ten sam plik co cios | – | – | lekka |
| auraOfEndurance | 0,4 | select1 | select1 | – | ten sam plik co cios | – | – | lekka → **średnia** |
| hammerOfHeaven | 0,5 | **whoosh4** | bass | – | – | 0,08 | 0,6 | ciężka → **popisowa** |
| lightRay | 0,25 | select2 | sweep | impact.holy | – | – | – | średnia → **lekka** |
| blindingLight | 0,3 | select1 | stinger | – | – | – | – | średnia |
| miracle | 1,2 | select1 | stinger | – | cisza 0,67 s przed ciosem | – | – | lekka → **ciężka** |
| consecrate | 0,25 | sweep | bass/select1 | fale 2+ **nieme** | zapowiedź trwa 0,41 s po ciosie | – | – | średnia |
| holyChains | 0,25 | select2 | switch/select2 | – | ten sam plik co cios | – | – | lekka → **średnia** |
| holyNova | 0,3 | select1 | bass/stinger | – | – | – | 0,2 | średnia → **ciężka** |
| rebuke | 0,2 | sweep | whoosh1/collide | – | zapowiedź trwa 0,38 s po ciosie | – | 0,2 | średnia → **ciężka** |

**Łowca**

| Umiejętność | Moment (s) | Zapowiedź | Uderzenie / wylot | Dolot / fale | Uwaga do czasu | Hitstop dziś | Wstrząs dziś | Waga dziś → nowa |
|---|---|---|---|---|---|---|---|---|
| aimedShot | 0,58 | **łuk*** | snap | tylko materiał celu | – | – | – | średnia |
| doubleShot | 0,16 | whoosh2 | snap | tylko materiał celu | – | – | – | średnia → **lekka** |
| disengage | 0,05 | brak (cios od razu) | whoosh2 | – | – | – | – | lekka |
| arrowRain | 0,3 | switch | whoosh3/swoosh | fale 2+ **nieme** | cisza 0,16 s przed ciosem | – | – | średnia |
| venomArrow | 0,36 | switch | snap | impact.venom | cisza 0,21 s przed ciosem | – | – | średnia |
| volley | 0,22 | whoosh2 | snap/swoosh | – | – | – | – | średnia |
| piercingArrow | 0,4 | paper | snap | – | – | – | 0,2 | średnia → **ciężka** |
| drawBead | 0,25 | switch | switch | – | ten sam plik co cios | – | – | lekka |
| stormArrow | 0,58 | **bass** | bass | impact.lightning | ten sam plik co cios | – | 0,45 | ciężka |
| heartseeker | 1,5 | **łuk*** | snap | tylko materiał celu | – | – | 0,45 | ciężka → **popisowa** |
| frostTrap | 0,35 | whoosh4 | switch | zatrzask: ma | – | – | – | lekka → **średnia** |
| venomSnare | 0,34 | splat | splat | zatrzask: ma | cisza 0,11 s przed ciosem; ten sam plik co cios | – | – | lekka |
| camouflage | 0,2 | paper | paper | – | zapowiedź trwa 0,45 s po ciosie; ten sam plik co cios | – | – | lekka |
| snarefield | 0,45 | switch | switch | zatrzask: ma | cisza 0,31 s przed ciosem; ten sam plik co cios | – | – | lekka → **ciężka** |
| falcon | 0,35 | whoosh2 | whistle | cios ptaka: ma | – | – | – | lekka → **średnia** |
| huntersMark | 0,22 | paper | whistle | – | – | – | – | lekka |
| drive | 0,38 | switch | whoosh1/swoosh | – | cisza 0,21 s przed ciosem | – | 0,25 | średnia → **popisowa** |
| pinningShot | 0,28 | whoosh2 | snap | tylko materiał celu | – | – | – | średnia |
| windstep | 0,15 | paper | whoosh2 | – | zapowiedź trwa 0,54 s po ciosie | – | – | lekka |
| heavyBolt | 0,42 | switch | snap | tylko materiał celu | cisza 0,27 s przed ciosem | – | 0,15 | średnia |
| netShot | 0,3 | whoosh2 | snap/swoosh | – | – | – | 0,1 | średnia |
| deadlyBolt | 0,5 | paper | snap | tylko materiał celu | – | – | 0,45 | ciężka |
| huntersSnare | 0,34 | switch | switch | zatrzask **niemy** | cisza 0,19 s przed ciosem; ten sam plik co cios | – | – | lekka |
| falconDive | 0,35 | whoosh2 | whistle | – | – | – | – | średnia |

**Mag**

| Umiejętność | Moment (s) | Zapowiedź | Uderzenie / wylot | Dolot / fale | Uwaga do czasu | Hitstop dziś | Wstrząs dziś | Waga dziś → nowa |
|---|---|---|---|---|---|---|---|---|
| firebolt | 0,16 | whoosh4 | sweep | impact.fire | – | – | – | średnia → **lekka** |
| fireball | 0,38 | **whoosh4** | bass | – | – | – | 0,35 | średnia → **ciężka** |
| iceShard | 0,26 | whoosh4 | snap | impact.ice | – | – | – | średnia → **lekka** |
| chainLightning | 0,26 | snap | ping/snap | – | ten sam plik co cios | – | – | średnia |
| blink | 0,1 | brak (cios od razu) | whoosh4 | – | – | – | – | lekka |
| frostNova | 0,34 | snap | snap | – | ten sam plik co cios | – | 0,3 | średnia → **ciężka** |
| meteor | 0,6 | **whoosh4** | bass | – | cisza 0,19 s przed ciosem | – | 0,8 | ciężka → **popisowa** |
| firewall | 0,42 | ping | bass | fale: snap | – | – | – | średnia → **ciężka** |
| flameWave | 0,26 | sweep | whoosh3 | – | – | – | 0,2 | średnia → **ciężka** |
| emberShield | 0,28 | whoosh4 | whoosh4 | – | ten sam plik co cios | – | – | lekka |
| pyroblast | 1 | **whoosh4** | bass | impact.fire | cisza 0,59 s przed ciosem | – | 0,45 | ciężka |
| combustion | 0,26 | whoosh4 | bass | – | – | – | 0,3 | średnia → **ciężka** |
| immolate | 0,16 | sweep | sweep | – | zapowiedź trwa 0,41 s po ciosie; ten sam plik co cios | – | 0,45 | ciężka |
| meteorStorm | 0,55 | **whoosh4** | bass | fale: bass | cisza 0,14 s przed ciosem | – | 0,5 | ciężka → **popisowa** |
| elementalVortex | 0,3 | whoosh4 | swoosh/whoosh1 | fale 2+ **nieme** | – | – | – | średnia |
| cataclysm | 0,6 | **whoosh4** | bass | fale: bass | cisza 0,19 s przed ciosem | – | 0,7 | ciężka → **popisowa** |
| manaShield | 0,28 | whoosh4 | select2 | – | – | – | – | lekka |
| evocation | 0,4 | sweep | select1 | – | – | – | – | lekka → **średnia** |
| arcaneDischarge | 0,4 | whoosh4 | bass | impact.arcane | – | – | – | średnia |
| arcaneTorrent | 0,25 | sweep | sweep | – | ten sam plik co cios | – | – | średnia |
| hailstorm | 0,42 | whoosh4 | snap | fale 2+ **nieme** | – | – | 0,15 | średnia |
| iceBarrier | 0,28 | snap | select2 | – | – | – | – | lekka |
| glacialSpike | 0,8 | **whoosh4** | snap | impact.ice | cisza 0,46 s przed ciosem | – | 0,45 | ciężka |
| frozenOrb | 0,38 | snap | whoosh4 | fale 2+ **nieme** | cisza 0,11 s przed ciosem | – | – | średnia |
| deepFreeze | 0,34 | whoosh4 | snap | – | – | – | 0,2 | średnia → **ciężka** |
| shatter | 0,26 | snap | snap/collide | – | ten sam plik co cios | – | 0,45 | ciężka |
| blizzard | 0,55 | whoosh4 | whoosh3 | fale 2+ **nieme** | cisza 0,17 s przed ciosem | – | 0,4 | średnia → **popisowa** |
| lightningBolt | 0,16 | snap | ping | impact.lightning | – | – | – | średnia → **lekka** |
| staticShock | 0,26 | ping | ping | – | ten sam plik co cios | – | 0,15 | średnia |
| stormArmor | 0,28 | snap | select2 | – | – | – | – | lekka |
| thunderStrike | 0,42 | ping | bass | – | – | – | 0,45 | ciężka |
| ballLightning | 0,38 | snap | ping | fale 2+ **nieme** | cisza 0,14 s przed ciosem | – | – | średnia |
| lightningLance | 0,26 | ping | snap/ping | – | ten sam plik co cios | – | 0,45 | ciężka |
| tempest | 0,55 | snap | bass | fale 2+ **nieme** | cisza 0,26 s przed ciosem | – | 0,5 | ciężka → **popisowa** |
| counterspell | 0,16 | whoosh4 | snap | impact.arcane | – | – | – | średnia → **lekka** |
| elementalBurst | 0,38 | sweep | bass | – | – | – | 0,2 | średnia |
| weaveRune | 0,34 | whoosh4 | select1 | – | – | – | 0,1 | średnia → **lekka** |
| wovenShields | 0,28 | sweep | select2 | – | – | – | – | lekka |
| sealCage | 0,34 | whoosh4 | collide | – | – | – | 0,3 | średnia → **ciężka** |
