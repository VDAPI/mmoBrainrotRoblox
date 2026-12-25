# Wpisy do plików wspólnych: swiat.wrak-przemytnikow v03 (2026-12-25, po ocenie 83)

- **Smok** wyrasta z dziobnicy: gięta stewa, szyja wpuszczona w nią na skośny zamek, dwie żelazne opaski z klinami, złota obręcz na
  przejściu, łuski na gardle i rzeźbione wstęgi schodzące na burty. Głowa wyżej o 2,1.
- **Żagle** mają fałdy, lik i ciężar: fok zwisa i leży zmięty u stopy, żagiel zarzucony na burtę układa się w fałdach na piasku,
  płachta kapitana ma zwisy i marszczoną falbanę.
- **Wejście:** oba wysokie żebra stoją po prawej (47, −59) i (54,5, −55); po lewej tylko niski pniak z latarnią.
- **Miejsce Elity:** jeden równy krąg desek (r 16,6 w sztuce) z ciemną stępką i obwódką. Bez własnej kolizji: chodzi się po gruncie.
- Ścianki, których nikt nie widzi, wycina `../zbedne.py`.

31 923 trójkąty (limit 32 000), 53 siatki (największa 3 206). Dane: pad Elity (−19, −31) jest ostatni na liście i ma rIn 18,5, żeby
grunt był równy pod całym kręgiem; `teren.json` odświeżony. Rendery: `v03_gracz.jpg`, `v03_przed_po.jpg` (przed: `v02_gracz.jpg`).

---

# Wpisy do plików wspólnych: swiat.wrak-przemytnikow v02

## v02 (2026-12-25): przebudowa po krytyce (v01: 82, powalony maszt z reją czytał się z góry jak krzyż)
- **Żadnych krzyży:** grotmaszt w kawałkach pod różnymi kątami (kikut na pokładzie rufy, dolny odcinek oparty o morską burtę
  dziobu, stenga przy wodzie), reja leży osobno pod żaglem zarzuconym na burtę; żaden stojący maszt nie ma rei; kotwica bez
  poprzeczki; latarnie stoją na słupkach albo wiszą wprost na wręgach i belkach (bez ramion).
- **Do środka:** burta dziobu od lądu rozdarta od piasku po reling (v01 miała tam próg niski na pół postaci), w ładowni obóz
  przemytników (hamaki, stół z mapą, kontrabanda, latarnie), nad nim dziura w pokładzie; na rufie otwarta kajuta kapitana
  pod podniesionym pokładem rufowym, luk ze schodami, dwie drabinki linowe na burty (z podestem).
- **Miejsce Elity:** środek kadłuba rozłupany na plaży: poszycie dna w piasku, dwa rzędy wielkich wręg z resztą klepek,
  latarnie, od strony klifu płachta kapitana z rzeźbionym krzesłem i skarbem. Krąg wolny r 18 (sztuka) = 20,7 w grze.
- **Rzeźbiony smok morski** na dziobnicy, przy wejściu brama z dwóch wręg i chodnik z desek do wyrwy, łodzie na brzegu placu.
- **Klif** to jedna zamknięta bryła do dna morza (v01: sterta cegieł z zielonymi pokrywkami, bez tyłu, nad wodą), z trawiastym
  podejściem od lądu na czatownię; jaskinia jaśniejsza, 5 latarń.
- **Grunt:** `teren.json` = teren z gry (zrzut `tools/world_audit.luau` / 1,15), wszystko stoi na nim (v01 liczyła własną plażę
  i część rzeczy wisiała lub tonęła).
- Cztery słabości poza zgłoszonymi (poprawione): pusta plaża na wejściu i u Elity; klif z klocków z otwartym tyłem;
  „wyrwa” w burcie za niska, by wejść; rzeczy wiszące nad dnem lub zasypane (skały rafy, kałuże, skrytka, żagiel).

31 759 trójkątów, 53 siatki w grze (największa 3 492), obrys x −79,9…69,5, y −63,5…55,4, z −10…35,6. Ten sam początek, obrót i
wysokość co v01. Kolizje i światła pisze sam `build.py` (`SOLIDS`, `WALKS`, `FLIGHTS`, `LADDERS`, `LIGHTS`), czyta je
`tools/kit/world_models.py` (`wreck_collision`).

Dane w grze: `pads` {29, −14}: h 1,6 → 1,1 (piasek nie wchodzi na podłogę ładowni); `Dressing.luau`: bez ozdób przy wraku
(−1 miejsce, −3 sztuki: `lodz`, `muszla`, `lup`); `camp`, `at`, `rot`, `scale`, `clear`, `sites` bez zmian.

---
(niżej: opis v01, nieaktualny tam, gdzie v02 mówi inaczej)

# Wpisy do plików wspólnych: swiat.wrak-przemytnikow v01

Nie edytowałem żadnego pliku wspólnego. Poniżej to, co trzeba dopisać przy wstawianiu do gry (Wybrzeże Mgieł,
expowisko Wrak Przemytników lvl 14–20, PLAN.md §2, §9, §10).

## Co to jest
- Duży dwumasztowy statek przemytników (~70 st.) wyrzucony na skały i przełamany na pół. **Dziób** leży w piasku plaży,
  przechylony ku lądowi (12°), z wyrwą w burcie od strony lądu (wejście z piasku) i otwartym złomem: długa ładownia
  pod szkieletem belek pokładu, schody na pokład dziobowy, stojący przechylony fokmaszt z bocianim gniazdem, złamany
  bukszpryt, galion-wąż morski, łańcuch kotwicy wyciągnięty na piasek do zakopanej kotwicy. **Rufa** stoi na rafie
  w płyciźnie (przechył 16°): zalana ładownia, schody przez luk na pokład główny, kasztel rufowy z oświetlonymi oknami
  galerii (przemytnicy tu mieszkają), schody na pokład rufowy. Nad szczeliną między połówkami kładka z desek.
- Złamany grotmaszt leży w poprzek plaży z reją i podartym żaglem. Kontrabanda wysypana z ładowni na piasek: skrzynie
  (część otwarta: butelki, jedwab, przyprawy), beczki rumu, bele jedwabiu (3 kolory), worki przypraw i herbaty, butelki,
  okuty kufer; w ładowniach i na pokładzie rufy kolejne skrzynie, beczki, otwarty kufer z monetami.
- Na zachodzie klif warstwowy (kamienne pokłady z darnią) z **jaskinią** na poziomie morza (wylot 24 st. szeroki,
  15 st. wysoki, na wschód): ukryta przystań przemytników (pomost na palach, łódź z ładunkiem pod plandeką, towary,
  3 latarnie, sieć), schody na drewniany **podest** u wylotu (z 9, wciągarka do ładunku), z podestu **most linowy**
  na pokład rufowy wraku i schody w dół na plażę. Na szczycie klifu **czatownia** z dużą latarnią sygnałową
  (punkt orientacyjny od morza), drabina z podestu na szczyt. Pod klifem na plaży skrytka pod plandeką.
- Sieci i glony zwisają z burt, kępy glonów i pąkle na skałach; 5 kałuż pływowych (rozgwiazdy, jeżowce, muszle)
  wzdłuż linii wody. Bez krwi, bez symboli religijnych.

## Kit / import (tools/kit, Data/WorldModels, Data/KitColors.luau)
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **28 862 trójkątów** (limit ~30 000), 13 siatek + znacznik
  `world_smuggler_wreck_01__ref` (sześcian 1 studa na plaży przed złomem, Blender (10, −16, 2.9), do
  `tools/studio/sort_imports.luau` → `Assets.Kit.world`). Proponowana nazwa: `world_smuggler_wreck_01.glb`.
- Jeden układ: **wszystkie siatki mają wspólny początek** (0, 0, 0) = poziom wody przy złomie. Ląd = −Y Blendera
  (+Z gry), morze = +Y Blendera (−Z gry). Blender (x, y, z) → gra (x, z, −y).
- Obrys x −75.3…58.5, y −47.2…52.8 (gra z −52.8…47.2), z −4…36.1 = **ok. 134 × 100 studów**, wys. 36 (czatownia).
- Siatki (trójkąty): `wrak_rufa` 6 788, `wrak_dziob` 6 528, `wrak_przystan` 4 226 (pomost, schody, podest, most linowy,
  łodzie w jaskini, towary), `wrak_jaskinia` 4 072 (klif i jaskinia), `wrak_skaly` 3 554 (rafa, skały, kałuże, skrytka,
  łódź do góry dnem, wyrzucone drewno), `wrak_ladunek` 2 546 (kładka, rampy, kotwica z łańcuchem, kontrabanda na
  piasku, szczątki), `wrak_czatownia` 758, `wrak_maszt` 222 (grotmaszt z reją i żaglem); do tego `*_swiatlo`
  (latarnie, okna kasztelu).
- Kolory płaskie, jeden materiał na kolor (`PAL` w `build.py`). Nowe do `KitColors`: `kadlub` #5A4130, `kadlub2`
  #4A3526, `mokry` #2F2F28, `pas` #3E5560, `rdza` #6E4632, `zagiel` #A39A84, `zagiel2` #8A8270, `siec` #4A574F,
  `glony` #3A4526, `glony2` #5A6330, `pakla` #B5AE9C, `kaluza` #2B6670, `rozgwiazda` #C9663A, `rozgwiazda2` #B8463A,
  `jezowiec` #3E2A44, `muszla` #E2D6BE, `skala` #7E7A72, `skala2` #6C6962, `skala3` #8E897E, `skala_m` #3A3F45,
  `jaskinia` #24282D, `trawa` #4F6B42, `jedwab` #6B3E7A, `jedwab2` #2F6E6E, `jedwab3` #A8443A, `butelka` #2E5A3C,
  `butelka2` #6E3A22, `przyprawa` #C9822E, `herbata` #7A5A3A, `beczka` #6E4A30, `plachta` #55604E (reszta jak port).
- Neon: `ogien` #FFB35C (latarnie), `okno` #F4B862 (okna kasztelu).
- Uwaga: żagle i sieci to cienkie płachty z dwiema ścianami (działa bez DoubleSided).

## Teren (teren-kompozytor)
- Woda z 0. Plaża (w modelu jej nie ma, tylko na renderach, `sand_z()` w `build.py`): **z 3 dla y < −22** (gra z > 22),
  potem łagodnie 1:10 w dół do z −0.6 przy y 14; linia wody ok. y 8 (gra z −8); dalej dno 1:8 w dół.
- Dziób jest zakopany: kil przy złomie ok. z −1.3, przy dziobie z ~1.5; piasek wchodzi lekko do ładowni od strony
  lądu (zamierzone: nawiany piasek). Rufa: kil na rafie ok. z −1.5…+0.5, rafa jest w modelu.
- Klif: wschodnie lico ok. x −44…−47, wierzch z 24 (darń) dla y > −4, schodzi do z 5 przy y −46; od zachodu (x < −74)
  teren ma zamknąć klif wyżej (krawędź mapy / dalszy cypel). Jaskinia: y 20…44, x −68…−44, strop z 15, dno = morze.

## Ścieżki (wszystko połączone w pętlę)
plaża → rampa z desek do złomu dziobu (Blender ok. (6, −2)) albo rampa w wyrwę burty (ok. (15, −18)) → ładownia dziobu
→ schody na pokład dziobowy; ładownia dziobu → kładka nad szczeliną → zalana ładownia rufy → schody przez luk na pokład
główny → schody na pokład rufowy → most linowy → podest u jaskini (z 9) → schody w dół do pomostu w jaskini (z 1.8)
albo schody w dół na plażę (Blender (−40.5, 1)). Drabina z podestu na szczyt klifu do czatowni (potrzebny TrussPart).

## Powierzchnie chodzenia (pod niewidoczne Party kolizji), narożniki w układzie GRY (x, y, z)
- ładownia rufy: (−25.3, 1.2, −5.0) (1.4, −0.7, 1.1) (4.2, 2.7, −10.1) (−22.5, 4.5, −16.3) – róg przy złomie od lądu
  pod wodą (zalana, zamierzone).
- pokład główny rufy: (−17.6, 7.2, −0.7) (−1.1, 6.0, 3.1) (1.9, 9.7, −9.3) (−14.5, 10.8, −13.0), z lukiem pośrodku.
- pokład rufowy: (−26.1, 12.5, −2.1) (−17.5, 11.9, −0.1) (−14.8, 15.1, −11.0) (−23.4, 15.7, −12.9).
- ładownia dziobu: (9.1, −0.3, 5.0) (30.4, 1.5, 20.9) (37.1, 3.9, 11.8) (15.7, 2.1, −4.2).
- pokład dziobowy: (24.6, 9.0, 16.9) (31.4, 9.6, 22.0) (36.5, 11.4, 15.1) (29.7, 10.8, 10.0).
- pomost w jaskini (Blender) x −61…−39, y 29…33 + x −61…−57, y 22.5…29, wierzch z 1.8; podest x −45…−36, y 14…25.4,
  wierzch z 9; schody: jaskinia (−57, 23.8, 1.8) → (−44.5, 23.8, 9), plaża (−40.5, 14.2, 9) → (−40.5, 1, ~0.9).
- Most linowy: podest (−36.4, 19, 9) → pokład rufowy (−25.1, 7.6, 14.1) (Blender), szer. 2.5, zwis 1.4.
- Kadłuby: burty jako cienkie pudełka wzdłuż burt obu połówek (wysokość do relingu), wyrwa w burcie dziobu od lądu
  (lokalnie x 45…54) i złomy otwarte. Klif = kilka dużych pudełek, jaskinia pusta pod z 15. Skały, kałuże i
  kontrabanda bez kolizji poza dużymi skałami rafy. Sieci, liny, glony, żagle bez kolizji.

## Place na potwory (PLAN §11), Blender (x, y) → gra (x, −y)
- **A plaża środek** x 10…50, y −45…−22 (z 3): największy otwarty plac, grupa przemytników / topielców.
- **B plaża zachód** x −32…−16, y −45…−26 (z 3), za leżącym masztem i łodzią do góry dnem.
- **C mokry piasek i kałuże** x 32…58, y −4…12 (z ~0…1.5): kraby.
- **D ładownia dziobu** (narożniki wyżej), ok. 27 × 11: topielcy wśród skrzyń.
- **E rufa**: pokład główny + ładownia, przemytnicy; **herszt przemytników** na pokładzie rufowym przy drzwiach kasztelu
  albo na podeście u jaskini; łucznik/obserwator w czatowni (Blender (−55, 6, 30), niedostępna bez drabiny).
- Jaskinia (pomost) = miejsce na skrzynię z łupem / zadanie „ukryty towar” (otwarty kufer przy (−59, 26.5)).

## Światła (PointLight #FFA857), Blender (x, y, z); pełna lista: `build.py --no-render`, linie `LIGHT` (11)
- Latarnia sygnałowa czatowni (−50.8, 10.6, 33.8), zasięg 60, mocna (punkt orientacyjny od morza).
- Rufa: latarnia na pokładzie rufowym (−25.2, 5.2, 16.1), w ładowni (−10.5, 3.2, 5.7); okna galerii kasztelu (neon).
- Dziób, ładownia: (13.9, −2.7, 5.6), (21.6, −8.7, 6.9), (30.8, −15.6, 7.9), zasięg 18–20.
- Jaskinia: pomost (−58.2, 32.6, 6.3), (−45.2, 32.6, 6.3), tylna ściana (−63, 26, 6.5); podest (−37.3, 21.2, 14.5)
  zasięg 22; skrytka na plaży (−35.4, −9.1, 5.6).

## docs (PROGRESS / SESJE)
- 2026-12-18 swiat R10: Wrak Przemytników v01 (Blender, 28 862 trójkątów, 13 siatek, obrys ok. 134 × 100 st.),
  montaż `zespol/swiat/R10/wrak-przemytnikow/v01_montaz.png`.
