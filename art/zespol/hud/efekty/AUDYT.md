# hud.efekty: audyt R01 (efekty na postaci i na celu)

## Teraz
- Pod portretem jeden rząd: ★ błogosławieństwa z zegarem „mm:ss”, eliksiry odporności (do 4, 1 h), bonus powrotu,
  potem ikony efektów 30 px (max 9, telefon 3) i „+N” (Hud/init.luau:1240-1270, HudZones.EFFECTS_CAP=9).
- Ikona: kwadrat, kolor dobre/złe tylko w cienkiej ramce 1 px i w kolorze emoji (EffectIcons.luau:241-250).
- Pod każdą ikoną linia sekund (14 px), poniżej 10 s z ułamkiem „4,3” (EffectIcons.luau:219-223).
- Stosy: mała liczba 14×12 px w rogu; Furia jako tekst „7/10” w linii sekund (EffectIcons.luau:219-220, 253-266).
- Cel: ten sam komponent 26 px pod ramką celu, telefon 22 px, przy pasku bossa 20 px bez sekund (TargetFrame.luau:309-340).
- Dymek: nazwa (+ wartość); „+N” daje listę samych nazw. Telefon: przytrzymanie.
- Uwaga: StackChip.luau to „+N” kolumny HUD, PoolLabel.luau to nazwa puli broni: to nie efekty (do `hud.kolumna`/`hud.pasek`).

## Problemy (od najgorszego)
1. **Dobre i złe nie do odróżnienia z daleka.** Po wczytaniu obrazka znika kolorowy glif, zostaje ramka 1 px
   (EffectIcons.luau:241-250). Te same symbole dla dobrych i złych: 🛡 armorBreak/damageReduction, 🔥 burn/emberShield,
   ❄ freeze/chill (EffectIcons.luau:47-79). Brak różnicy kształtu (daltoniści).
2. **Kolejność alfabetyczna** po `kind` (EffectStack.luau:363 „sorted by kind”): dobre i złe pomieszane, ikony skaczą,
   gdy dojdzie nowy efekt. Ogłuszenie może wpaść za „+N”.
3. **Telefon: 3 ikony** (init.luau:145 EFFECTS_PHONE=3), bo błogosławieństwo i eliksiry zjadają rząd 220 px.
   Przy 12 efektach 9 schowanych, także złe.
4. **Rząd za szeroki na PC:** ★ ~70 + eliksiry 4×36 + 10×34 = ~550 px, strefa Z1 ma 392 px
   (HudStack.luau:151-156, MARGIN..EXTRAS). Wychodzi za przycisk Auto.
5. **Za dużo cyfr:** sekundy pod każdą ikoną, ułamki, błogosławieństwo tyka co sekundę przez 30 min; puls zmienia
   TextSize (skacze układ, BlessingBadge.luau:132-133). Brak kółka odliczania jak na pasku umiejętności.
6. **Na celu nie widać, które efekty są moje** (WoW/Lost Ark: własne większe). Wszystkie równe 26 px.
7. Stosy i Furia mikroskopijne (Caption, bez tła).

## Propozycja
- **P1 (M) Kształt + kolor.** Dobre: zaokrąglony kwadrat, zielono‑turkusowa ramka 2 px. Złe: ścięte rogi (ośmiokąt),
  gruba czerwona ramka, ciemnoczerwone tło. Działa z obrazkiem i bez koloru. Ramka w 9‑slice z atlasu.
- **P2 (S) Kolejność:** złe najpierw (od najkrótszego), potem dobre; separator. Złe 34 px, dobre 28 px.
  Max PC: 9 miejsc + „+N” (złe zawsze mają pierwszeństwo). Przy 12: 5 złych, 3 dobre, „+4”.
- **P3 (S) Czas:** ciemniejący wycinek (jak cooldown slotu, kit `.cd`). Liczba tylko w ostatnich 10 s (całe sekundy),
  ostatnie 3 s błysk ramki. Trwałe znaczniki: przerywana ramka, bez wycinka.
- **P4 (M) Długie buffy w kapsule:** błogosławieństwo, eliksiry i bonus powrotu = jeden złoty medalion z pierścieniem
  (ubywa przez 30 min), napis w minutach „24m”, „+3” = ile jeszcze. Najechanie/dotyk: lista z minutami.
  2 min przed końcem napis jaśnieje (bez pulsowania rozmiaru). Osobna grupa, bo to nie walka.
- **P5 (M) Telefon:** kapsuła 42 + max 3 złe 40 px + jeden zielony licznik dobrych („7 ▲”). Dotyk licznika rozwija
  listę dobrych nad drużyną (zamyka się po 4 s). Przytrzymanie ikony = nazwa i czas.
- **P6 (M) Cel:** moje złe pierwsze, 32 px, bursztynowa kreska nad nimi; cudze 26 px przygaszone; dobre celu na końcu.
  Stosy: złota pigułka w rogu; Furia jako 10 kresek pod ikoną zamiast „7/10”.

## Co zostawić
- Jeden wpis na rodzaj (serwer już łączy), dymek z wartością, „+N” z listą (dopisać czas), stały rozmiar ramki
  (nic nie skacze), brak sekund w ramce celu przy pasku bossa, obrazki UiArt.effect.

## Pytania do właściciela
1. Długie buffy: kapsuła w rzędzie (makieta_pc) czy klejnoty w ramie portretu (wariant_b)? **Rekomendacja: kapsuła**
   (działa też na telefonie, nie przykrywa portretu).
2. Telefon: dobre schowane w licznik „7 ▲”? **Rekomendacja: tak**, w walce liczą się złe.

## Wdrożenie
- Pliki: `Hud/EffectIcons.luau` (kształt, sortowanie, wycinek, licznik dobrych), `Hud/BlessingBadge.luau` +
  `Hud/BlessingIcon.luau` → nowy `Hud/LongBuffs.luau` (kapsuła), `Hud/init.luau:1240-1270`, `HudZones.EFFECTS_CAP`,
  `PhoneHud` (effects, TARGET_ICONS), `TargetFrame.luau:309-340`. Ikony: GLYPHS → osobne symbole dla 🛡/🔥/❄.
- Wspólne: ramki „buff/debuff” w atlasie (hud.ikony), wycinek odliczania jak `.cd` slotu (hud.pasek).
- Ryzyka: P6 wymaga, by serwer pisał źródło efektu (dziś `EffectSources` ma tylko skillId, EffectStack.luau:390);
  wycinek co 0,25 s na 20 ikonach = UIGradient/obrazek, nie przebudowa (dziś `all:set` co 0,25 s odbudowuje ForValues).

## Poprawki po krytyku
- Ramka postaci = medalion + klin z `hud.postac` (podpięte `../postac/postac.css/js`), bez przygaszenia; rząd efektów stoi na kutej listwie (profil 3 px, nity) tuż pod klinem, efekty celu na takiej samej listwie pod ramką celu.
- Jedna lista naraz: „Dobre · 4 więcej” otwarta pod „+4” (szer. 220, do y ≈ 337), bez przerywanej linii; kapsuła i lista telefonu bez osobnego dymka. Telefon: lista dobrych ma „×” 44 px.
- Zero emoji: symbole rycinowe `ikony/svg/A/sk_*.svg` + 4 własne w tym samym stylu (`efekty.js`: gwiazda, siła, furia, pęta). Złe 34 px, dobre 28 px; wszystkie liczby min. 12 px na ciemnej plakietce z obrysem.
- Pasek czasu pod złym efektem przeniesiony z wariantu B do wersji głównej (dobre zostają przy wycinku); Furia jako liczba „7/10” zamiast kresek.
