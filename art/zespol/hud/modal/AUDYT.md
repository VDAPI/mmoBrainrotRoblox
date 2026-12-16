# hud.modal: okna potwierdzeń, zaproszenia, menu gracza, rama rozmowy z NPC (R01)

## Teraz
- **Modal** (`Components/Modal`): drewniana rama, tytuł na tabliczce, ×, treść do 90, „Więcej ▸”, przyciski w stopce, pole „wpisz nazwę”, przełącznik „nie pytaj”. Porządny szkielet.
- **Zakup za ◆** (`PremiumConfirm`): ten sam modal; treść „Kupić „X”?” + „Po zakupie: ◆ N”, cena na przycisku „Kup za ◆ 500”, opis pod „Więcej ▸”.
- **Zaproszenia** (`Components/Prompt`): jeden wygląd dla grupy, handlu, gildii, pojedynku, areny, gotowości: glif, jedna linia, ✓ ×, pasek czasu 4 px; na telefonie linia HUD → arkusz.
- **Menu gracza** (`Screens/PlayerMenu`): portret w ramce, imię, poziom, klasa, PvP; pod spodem do 13 równych przycisków (`Social.menuEntries`), niedostępne szare z powodem.
- **Menu przedmiotu** (`Components/ActionMenu`): tytuł + lista przycisków + „Anuluj” na środku ekranu.
- **Rozmowa z NPC** (`Screens/NpcDialog`, `QuestDialog`): okno NPC 1080×700 na środku, portret 3D 120×140, linia, potem wiersze questów, wymiana odpowiedzi i usługi jako przyciski na całą szerokość.

## Problemy (od najważniejszego)
1. **Rozmowa zasłania świat i samego NPC.** Okno 1080×700 (`Logic/WindowFrame.luau:51`) to ~80% ekranu 1280×720 na zwykłą wymianę zdań; NPC odwraca się do gracza (W30), ale go nie widać. WoW/Lost Ark: mała ramka albo pas na dole.
2. **Rozmowa to lista równych przycisków.** Questy, odpowiedzi i usługi to wiersze 52 px na całą szerokość (`NpcDialog.luau:229-262, 380-430, 475-490`); nic nie mówi, co jest główne. Brak klawiszy 1–4 (WoW, Albion mają). Odpowiedź ma `TextTruncate` w rzędzie 52 (`NpcDialog.luau:254`).
3. **Zaproszenie nie mówi, kto zaprasza.** Tylko glif i imię w zdaniu (`PartyController.luau:70`, `SocialController.luau:331`); bez portretu, poziomu i klasy, a to decyduje o „tak” do grupy. Glify ⚖ ⚜ ☺ nie są na liście sprawdzonych w `tests/glyphs.spec.luau:7` (sprawdzić, czy się rysują).
4. **Menu gracza: płaska ściana 13 przycisków.** Rząd 38 (`PlayerMenu.luau:41`, poniżej 40 dla PC), bez ikon, „Zgłoś” i „Ignoruj” obok „Handluj”. Etykiety łamią limit przycisku 18: „Przestań iść za graczem” 23, „Wyzwij na pojedynek” 19 (`pl.luau:9689, 9699`).
5. **Zakup nie pokazuje, co kupujesz.** Brak ikony przedmiotu i rzadkości; saldo to zwykły tekst (`PremiumConfirm.luau:57-66`). Modal niebezpieczny różni się tylko kolorem ramy (`Modal.luau:303`), łatwo kliknąć z rozpędu.
6. **Menu przedmiotu na środku ekranu** (`ActionMenu.luau:79-81`), daleko od slotu, z osobnym wyglądem (S135), nie z rodziny okien/HUD.

## Propozycja
- **P1 (L) Rozmowa w dolnym pasie** (makieta_pc, telefon): rama 860×250 nad paskiem akcji, medalion portretu wychodzi poza ramę, imię na tabliczce, rola wersalikami. Kwestia NPC szeryfowa (140 zn.), pod nią odpowiedzi 1–4 z klawiszami, zadane gasną. Po prawej słupek „Sprawy”: questy (! nowy, ? gotowy) i usługi jako kafelki (główna bursztynowa). Usługa (sklep, kowal) otwiera się już jako okno NPC jak dziś. Telefon: arkusz od dołu, odpowiedzi 2×2 po 44, gałka i łuk chowają się na czas rozmowy. *(zmienia decyzję z 2026-12-07: rozmowa nie jest już oknem 1080×700; okna usług zostają)*
- **P2 (M) Zaproszenie z twarzą**: portret zapraszającego (ramka z kosmetyków jak w menu gracza) + znaczek rodzaju w rogu, imię i „Lv · klasa” w 1. linii, akcja w 2., ✓ zielony, × kamienny, „lont” z iskrą: bursztyn, ostatnie 5 s czerwony.
- **P3 (M) Menu gracza w trzech piętrach**: nagłówek; 4 szybkie akcje z ikonami (Szepnij, Grupa, Handel, Pojedynek); lista po 40 z ikonami; na dole osobno „Ignoruj” i „Zgłoś”. Niedostępne: szare z powodem w tym samym wierszu. Krótsze etykiety (≤18).
- **P4 (S) Zakup z towarem**: kafelek przedmiotu z kolorem rzadkości, linia „Masz ◆ 1 240 ➜ Po zakupie ◆ 740”, przycisk w kolorze ◆ (błękit), pieczęć ◆ nad ramą.
- **P5 (S) Nieodwracalne naprawdę inne**: czerwona pieczęć ⚠, czerwona poświata ramy, przycisk „Usuń na zawsze” szary, póki nie wpisze imienia; dla mniejszych rzeczy (zniszcz przedmiot) przytrzymanie 1 s zamiast wpisywania.
- **P6 (S) Menu przedmiotu przy slocie** (`Logic/Popover.place`), z nagłówkiem: ikona + nazwa w kolorze rzadkości; „Anuluj” tylko na dotyku.
- Wariant B (do wyboru): **kinowy pas** tylko dla rozmów fabularnych: HUD znika, czarne pasy, imię gotykiem, napis jak w filmie, odpowiedzi jako wstęgi po prawej.

## Co zostawić
- Jeden modal przez `WindowManager.ShowModal`, stopka przypięta, treść 90 + „Więcej ▸”, błąd w modalu, `MustMatch`.
- Cena na przycisku zakupu; jedna kolejka zaproszeń (`Notify`/`NoticeQueue`) i arkusz na telefonie.
- Kolejność wpisów menu gracza z `Social.menuEntries` i powód przy wyszarzonym; portret w ramce kosmetycznej.
- Limity rozmowy (140, odpowiedź 44, „Dalej ▸”) i `Logic/QuestTalk`.

## Pytania do właściciela
1. Rozmowa z NPC: dolny pas (A) czy dalej duże okno na środku? **Rekomendacja: A**; okno 1080×700 tylko dla usług (sklep, kowal).
2. Kinowy pas (B) dla rozmów fabularnych (quest główny)? **Rekomendacja: tak, ale w R03**, po wdrożeniu A.

## Wdrożenie
- Pliki: `Screens/NpcDialog.luau` (układ pasa), `Logic/WorldLayout.npcDialog` (nowe prostokąty), `Logic/WindowFrame` (+`TALK` rect, PC i telefon), `WindowRules.NPC` (rozmowa wypada z listy okien 1080×700), `Components/Prompt.luau` (portret, 2 linie, lont), kontrolery `Party`/`Social` (przekazać `userId`, poziom, klasę), `Screens/PlayerMenu.luau`, `Logic/Social` (grupy wpisów), `PremiumConfirm.luau` + `Modal.luau` (`Icon`, `Ledger`, `Variant="danger"` z pieczęcią, `Hold`), `Components/ActionMenu.luau` (kotwica). Teksty: krótsze etykiety menu w `pl`/`en`.
- Wspólne komponenty: `Medallion` (portret w ramie, też dla hud.postac), `KeyHint` (klawisz), `Seal` (pieczęć modala), `Fuse` (pasek czasu).
- Ryzyka: (1) rozmowa jako pas zmienia `HudCover` i kolejność okien (sklep z rozmowy musi płynnie przejść w okno NPC), testy `worldlayout.spec`/`uiframe.spec` do przepisania; (2) portret zapraszającego to `GetUserThumbnailAsync` (asynchroniczny, w kolejce zaproszeń potrzebny zastępczy glif).
- Ocena własna (rubryka §5): czytelność 4, styl 4, wykonanie 4 (portret NPC w makiecie to szkic SVG, w grze widok 3D), budżet 4 (pas nie dodaje stałych grup HUD), miejsce 4. Poprawione najsłabsze: odpowiedzi nie mieściły się w pasie (zmniejszone do 36, pas nie wchodzi na pasek akcji).

## Poprawki po krytyku
- Ramy okien (rozmowa, zakup, nieodwracalne) przeniesione na ramę z `hud.okno` (`rama.css`/`rama.js`, kopia), portrety NPC i graczy w kutym medalionie jak `hud.postac` (`medal.js`), ramka gracza w tle = komponent `hud.postac`.
- Zero emoji: menu, umiejętności, rodzaje zaproszeń, menu gracza z `ikony/svg/A`, usługi i przedmioty jako ryciny (`ryciny.js`), twarze graczy jako sylwetka (`sylw.svg`).
- Zbliżenie: ikona „Ostrze Szronu” we własnym kwadracie 28 px (nachodził na nią nadpisany nit `.hud::before`), kafelki szybkich akcji ~74 px, tekst 12 px, „ma gildię” 13 px.
- Makieta PC: pasek celu ukryty na czas rozmowy, podtytuł 13 px na ciemnej plakietce, tabliczka odsunięta od medalionu, objaśnienie 3 wyżej o 40 px.
- Telefon: „KOWAL” na ciemnej plakietce. Wariant B: imię krojem tytułów z kitu, bez czerwonego paska. Cały tekst ≥ 12 px (telefon ≥ 11).
