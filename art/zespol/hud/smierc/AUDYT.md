# hud.smierc: śmierć i powrót (audyt R01)

Pliki: `src/client/UI/Screens/Hud/DeathScreen.luau`, `Hud/LowHpVignette.luau`, `src/first/Loading.client.luau`,
`Logic/HudZones` (`DEATH`, `deathScale`), serwer `DeathService` (gałąź stanu `death`).

## Teraz
- Po śmierci świat przyciemniony czarnym gradientem z ciemną czerwienią (`deathGlow #3A0D0B`, DeathScreen.luau:404-409).
- Na środku wieża jednej kolumny (460×440): czerwony „Zginąłeś” 80 px, „Odrodzenie za 0:12”, „Nic nie tracisz.”,
  przyciski VIP / „Teraz za 5 ◆” / „Doładuj walutę ◆”, linia „Masz N Smoczej Waluty” (DeathScreen.luau:236-386).
- Dwie fazy: najpierw odliczanie, POTEM osobne okno „Gdzie chcesz się odrodzić?” z „Miasto (za darmo)” i „Tutaj (◉ N)”,
  60 s na decyzję, inaczej miasto (DeathScreen.luau:98-101, Config.DeathChoiceTimeout).
- Brak informacji, kto zabił: stan `death` ma tylko czasy, koszt, `dungeon`, `bloodMoon` (DeathService.luau:300-316).
- Wskrzeszenie kapłana działa (DECYZJE S22), ale martwy gracz nic o tym nie wie: brak linii „kapłan w pobliżu”.
- Niskie życie (<25%): 4 prostokątne czerwone pasy po 22% boku z pulsem i biciem serca (LowHpVignette.luau:26, 99-104).
- Ekran wczytywania: brązowo-złota paleta (`#120D08`, Loading.client.luau:27-36), tło „łąki w złote popołudnie”
  (BACKDROP, :24), pomarańczowe iskry, pasek w panelu z nitami, porady co 6 s, 3 etapy, nigdy się nie poddaje.

## Problemy (od najważniejszych)
1. **Podwójne czekanie i dwa kliknięcia.** Gracz czeka na licznik, a dopiero potem wybiera miejsce (DeathScreen.luau:98).
   W WoW/Lost Ark decyzja jest od razu. Tu najczęstsza akcja (miasto) zawsze kosztuje dodatkowy krok.
2. **Śmierć bez przyczyny.** Brak „kto i gdzie”; gracz nie uczy się, co go zabiło (Albion, Margonem pokazują zabójcę).
3. **Kapłan niewidoczny.** Gracz w grupie z kapłanem klika „Miasto”, bo nie wie, że za 3 s zostałby wskrzeszony.
4. **Kolor i nastrój poza stylem C.** Czerwony tytuł + wiśniowa poświata + czerwona winieta czytają się jak krew
   (zasada moderacji i GUST: bez krwi), a ekran wczytywania jest w ciepłym brązie popołudnia, nie w granatowym zmierzchu.
5. **Winieta z 4 pasów:** rogi nakładają się 2× (ciemniejsze kwadraty), krawędzie proste, czerwień przykrywa minimapę,
   pasek i portret (LowHpVignette.luau:99-104), a sam pasek życia nie reaguje.
6. **Za dużo linii na wierzchu:** odliczanie + nota + „Masz N waluty” + (i) ochrony; „Doładuj walutę” wypycha
   układ w dół (DeathScreen.luau:185-199). Płatne „Teraz” jest przyciskiem „primary”, równym wyborowi miejsca.
7. **Telefon:** ta sama wieża tylko skalowana `deathScale` (do 0,5), więc przyciski spadają pod 44 px na niskich ekranach.
8. **Moment odrodzenia** jest cichy: 1 HP i 10 s ochrony istnieją tylko jako linia z (i) przed wstaniem; potem nic.

## Propozycja
- **P1 (M)** Jeden etap: kafle „Miasto / Tutaj” od razu, wybrane podświetlone (domyślnie Miasto), wstajesz, gdy licznik
  dobiegnie końca; klawisze 1/2 zmieniają wybór. Zostaje limit 60 s po końcu licznika dla porzuconych.
- **P2 (S)** Linia „Pokonał cię X Lv N · miejsce” (nowe pola `death.killer`, `death.killerLv`, `death.mapId`; PvP: nick).
- **P3 (S)** Pas „Mirela może cię wskrzesić” (złota aureola), gdy żywy kapłan z grupy ma gotowe Wskrzeszenie w zasięgu.
- **P4 (M)** Nastrój C: tytuł „Poległeś” srebrno-kremowy, świat odbarwiony i granatowy, szron w rogach; licznik jako
  pierścień wokół gasnącej latarni (bez czerwieni na tym ekranie). Płatne „Teraz za 5 ◆” jako zwykły kamienny przycisk.
- **P5 (S)** Winieta: jedna owalna maska (1 obraz 9-slice albo `UIGradient` na owalnym obrazie), ciemna wiśnia w granat,
  środek czysty; puls dodatkowo na samym pasku życia. Bez czerwieni na minimapie i pasku akcji.
- **P6 (M)** Ekran wczytywania w stylu C: nocna brama, śnieg, srebrny tytuł z ciepłą poświatą, latarnia rozpalająca się
  z postępem, nazwane etapy pod paskiem (Połączenie · Świat · Postacie), porada w jednej linii (≤80).
- Dodatkowo: chwila odrodzenia = słup chłodnego światła 0,8 s + szklana kopuła i chip „Ochrona 9 s” przy pasku życia.
- Telefon: dwie kolumny (latarnia i tytuł po lewej, płyta wyboru po prawej), kafle 64 px, bez `deathScale` poniżej 0,8.

## Co zostawić
- Darmowe miasto, „Tutaj” za złoto, tanie pominięcie tylko za ◆, VIP raz dziennie, Krwawy Księżyc bez skrótów.
- `HudCover.SetDeath` (wiadomości nie wchodzą na ekran) i ukrycie winiety w czasie śmierci/widza.
- Ekran wczytywania: etapy, „nigdy się nie poddaje”, powrót przy zmianie postaci, porady z Locale, język z `VaelLang`.

## Pytania do właściciela
1. Wybór miejsca od razu (P1) zamiast po odliczaniu? Rekomendacja: **tak**, jedno kliknięcie albo zero.
2. Wariant A (środek: latarnia + płyta) czy B (świat widoczny, tablica nagrobna i drogowskazy na dole)?
   Rekomendacja: **A** na start (czytelniejszy na telefonie), z B wziąć słup światła nad kapłanem.

## Wdrożenie
- `Hud/DeathScreen.luau` (przebudowa układu, wybór wstępny: nowy remote `RespawnPick` albo `RespawnChoice` dozwolone
  w trakcie odliczania), `DeathService` (pola zabójcy, wybór przed końcem licznika, kapłan w zasięgu), `Logic/HudZones`
  (`DEATH` 468×~600 PC; osobny prostokąt telefonu w `PhoneHud`), `Hud/LowHpVignette.luau` (owal), `src/first/Loading`
  (paleta, tło nocnej bramy, latarnia, etapy), Localization pl/en (`death.killedBy`, `death.revive`, etapy).
- Wspólne: komponent „pierścień odliczania” (przyda się bramom i kanałom), latarnia jako obraz w atlasie UI (128 px, 3 stany).
- Ryzyka: wybór przed końcem licznika zmienia kontrakt `RespawnChoice` (testy `death`), pole zabójcy przy DoT/śmierci
  z otchłani wymaga zapasowego tekstu („Upadek”, „Trucizna”); `Loading` nie ma dostępu do Shared, więc latarnię i tło
  trzeba wgrać jako własne `rbxassetid` z preloadem.

## Poprawki po krytyku
- Panel wyboru (PC i telefon): płyta z kutego żelaza wg `hud.postac` (profil 3 px, jaśniejsza górna krawędź, 4 nity, brązowa żyłka); kafle wyboru też z żelaznym profilem, wybrany w jasnym bursztynie.
- „Teraz za 5” → „Wstań teraz za 5 ◆”: ciemny bursztyn z diamentem (drugi stopień akcentu), nie szary kamień.
- Emoji (🏰 🏮 🛡️ ✚, pasek akcji) → jednobarwne ikony rycinowe SVG (zamek, latarnia, tarcza, krzyż, nagrobek w `smierc.js`) i `ikony/svg/A/*` (pasek akcji, `st_info`).
- Stopka: 13 px (telefon 12 px), jaśniejszy tekst #CDD3E1, chip na ciemnej plakietce 90%, (i) jako `st_info.svg` 16 px; klawisze 1/2 i „wybrane” 12 px.
- Wariant B: tablica z łupku (faktura, faza 4 px, ryty napis); „Tu poległeś” i „Mirela · 14 m” na plakietkach 14 px ze słupem do punktu. Wczytywanie: latarnia 1,5× (111×165).
