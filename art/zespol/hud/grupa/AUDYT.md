# hud.grupa: ramki grupy i czat (R01, audyt)

Obrazy: `makieta_pc.png` (walka, kapłan leczy), `zblizenie.png` (8 stanów ramki, czat zwinięty i rozwinięty),
`makieta_tel.png`, `wariant_b.png` (tryb uzdrowiciela). Miejsce wg `hud.uklad`: grupa w lewym górnym rogu, czat
w lewym dolnym, życie gracza przy pasku akcji.

## Teraz
- PC: do 4 ramek 260×58 pod portretem (`PartyFrames.luau:35`, `HudStack.PARTY_TOP`): herb klasy, „Imię · poziom”,
  życie 12 px, mana 8 px, bez liczb. Lider = jaśniejsza obwódka i korona 14 px, poległy = czaszka, daleko (>80 st.
  albo inna mapa) = przezroczystość 0,45 i dopisek „· daleko” w linii imienia (`:196`).
- Klik w ramkę = cel (`PartyController.luau:292`), np. pod leczenie. Brak klawiszy na członków.
- Telefon: jedna linia stosu, 3 kafelki 52 px (herb + pasek życia 5 px) i „+N” (`PartyFrames.luau:60-115`).
- Gotowość na bossa: osobny komunikat (`ReadyCheck.luau`), odpowiedzi członków schowane pod „Więcej ›” (`:7`, `:162`).
- Czat: okno Robloxa. Na PC przesunięte do lewego dołu i ścieśnione do paska akcji (`ChatDock.luau:38`), na dotyku
  zostaje u góry na całą szerokość (`:33-34`). Zakładki kanałów Robloxa włączone (`ChatService.luau:38`), kolory
  kanałów i złote linie systemowe (`ChatController`). Kanał grupy przełącza przycisk w oknie Grupy
  (`PartyWindow.luau:295`).

## Problemy (od największego)
1. **Kapłan nie widzi, kogo leczy i ile brakuje.** Brak podświetlenia wybranego celu na ramce, brak liczb i procentów,
   brak „leczenia w drodze” i tarcz (`PartyFrames.luau:206-232` tylko proporcja). WoW/Lost Ark: cel ma ramkę,
   brakujące życie widać od razu.
2. **Brak efektów na członkach.** Stan grupy nie wysyła efektów (`PartyService.luau:189-203`), więc trucizny do zdjęcia
   ani tarczy na wojowniku nie widać nigdzie poza samym modelem.
3. **Nisko = tak samo jak pełno.** Ten sam czerwony pasek przy 90% i 10%; nic nie miga, nic nie świeci.
4. **Stany schowane w tekście.** „· daleko” i „☠” w linii imienia (32 znaki, ucina się przy długim nicku), lider to
   różnica odcienia obwódki (`:157`). Plakietka ścieżki 14 px (`:169`) wchodzi na herb, koronę i czaszkę.
5. **Telefon: 4. członek zawsze pod „+N”** (3 kafelki, `PhoneHud.PARTY_TILES`), a kafelek nie pokazuje śmierci ani
   odległości: poległy wygląda jak żywy z pustym paskiem.
6. **Gotowość pod „Więcej ›”.** Lider nie widzi, kto jeszcze nie kliknął, bez rozwijania komunikatu.
7. **Czat największy stały prostokąt** (467×250, `HudZones.CHAT`), nie zwija się w walce; na telefonie otwarty
   zakrywa portret i grupę (`ChatDock.luau:33`). Wybór kanału grupy schowany w oknie Grupy.
- Uwaga do zadania: `Components/ChannelBar` to pasek kanału bossa, a `UI/GroupColors` to kolory grup POTWORÓW
  (1–4 wilki); nie dotyczą grupy graczy ani czatu. Nic w nich nie zmieniam.

## Propozycja
- **P1 (M) Nowa ramka 393×90** (PC 1920; na makiecie 262×60): kuty medalion w kolorze klasy z poziomem, korona nad
  herbem, imię, do 3 efektów + „+N” (najpierw szkodliwe, fioletowa poświata = da się zdjąć), życie 20 px z procentem
  (najechane: liczby), mana 7 px. Bez „· daleko” w tekście.
- **P2 (S) Stany kształtem, nie słowem:** cel = bursztynowa obwódka i strzałka; poniżej 35% = czerwona poświata;
  leczenie w drodze = zielony odcinek; tarcza = jasne skośne paski; poległy = szary herb z czaszką i „Poległ · 0:14”;
  daleko = przygaszony + „↗ 96 st.” albo „🗺 Wilczy Jar”.
- **P3 (S) F1–F4 = cel członka** (klawisze wolne w `Data/Keybinds`, do zmiany w ustawieniach); PPM = menu gracza.
- **P4 (S) Gotowość na ramkach:** ✓ / × / … w rogu herbu, komunikat zostaje tylko z „Gotowy?” i czasem.
- **P5 (M) Telefon: 4 kafelki 46×52 bez „+N”** (196 px, mieści się w PARTY_WIDTH 209), herb, życie 6 px, mana 3 px,
  czaszka, przygaszenie, korona, ta sama poświata i obwódka celu.
- **P6 (L) Własny czat (ChatDock):** zwinięty = 1 linia (ostatnia wiadomość, licznik, Enter), nowe linie wypływają
  nad nią bez tła i gasną; rozwinięty = zakładki Wszystko/Grupa/Gildia/Handel/Szepty z licznikami, linie systemowe
  złote z kreską „gdzie”, pole „Grupa ▸” (Tab zmienia kanał), 📌 przypina. W walce sam się zwija (zgodnie z
  `hud.uklad` P4). Wysyłka i filtr dalej przez TextChatService (`TextChannel:SendAsync`).
- **Wariant B** (`wariant_b.png`): tryb uzdrowiciela: 4 karty nad paskiem akcji, cała karta to pasek życia, z lewej
  kolor klasy, liczba = ile brakuje, F1–F4 na karcie. Lepszy dla kapłana, ale zajmuje dół. Do wyboru w Ustawieniach.

## Co zostawić
- Klik = cel, zasięg 80 st. (ten sam co podział łupu i EXP), kolejność członków, ukrywanie pod oknem (`HudCover`).
- Herby klas (`UiArt.classEmblem`), korona i czaszka jako grafiki S119; kolory kanałów z `UiPalette.chat`.
- Na telefonie grupa jako linia stosu (pakiet A), czat otwierany przyciskiem Robloxa.

## Pytania do właściciela
1. Czat: własny, zwijany (P6, duża praca) czy okno Robloxa tylko węższe i niższe? **Rekomenduję P6**: tylko tak
   czat zwinie się w walce do 1 linii i będzie wyglądał jak reszta HUD.
2. Tryb uzdrowiciela (wariant B) jako opcja w Ustawieniach? **Rekomenduję tak**, domyślnie lewy róg.

## Wdrożenie
- Pliki: `UI/Screens/PartyFrames.luau` (nowa ramka, stany, kafelki telefonu), `Services/PartyService.luau` (pola
  `effects` (do 6, id+czas+szkodliwy+zdejmowalny), `shield`, `incomingHeal`, `respawnAt`, `ready`),
  `UI/Screens/ReadyCheck.luau` (odpowiedzi na ramkach), `Data/Keybinds.luau` (party1–4), `Controllers/PartyController`
  (F1–F4), `Logic/PhoneHud.luau` (PARTY_TILES 4, bez „+N”), `Logic/HudZones.luau` (PARTY_FRAME 393×90),
  `UI/Screens/Hud/ChatDock.luau` + nowy `Hud/ChatPanel` (P6, `ChatWindowConfiguration.Enabled=false`),
  `Controllers/ChatController` (kolory → nowy panel), `PartyWindow` (bez przycisku kanału).
- Wspólne: pasek zasobu (`hud.postac`), ikona efektu (`hud.efekty`), poświata „nisko” jak u gracza.
- Testy: `hudzones.spec` (4×102 = 408 px od PARTY_TOP + kwestia NPC + czat na 1280×720), `phonehud.spec` (4 kafelki).
- Ryzyka: stan grupy 2×/s puchnie o efekty (wysyłać tylko zmiany i max 6); „leczenie w drodze” wymaga znajomości
  rzucanych czarów innych graczy (można zacząć od własnych); własny czat musi obsłużyć szepty `/w`, komendy i zgłaszanie
  wiadomości tak jak okno Robloxa, inaczej zostaje okno Robloxa w trybie rozwiniętym.

## Poprawki po krytyku
- Tekst min. 12 px na PC (procent i „Poległ · 0:14” 12 px bold na ciemnej plakietce, poziom 12 px, „+2”, licznik
  czatu, „Enter”), 11 px na telefonie; pasek życia 17 px (było ~13), liczba siedzi w pasku.
- Ramka z kutego żelaza (profil 3 px, jasna górna krawędź, nity w rogach) i mały medalion jak `hud.postac`: młotkowana
  obręcz, wkładka w kolorze klasy, herb wystaje 8 px w lewo, tabliczka poziomu; nisko = czerwona płytka. Ramka 393×90 (1920).
- Zero emoji: herby z `ikony/svg/A` (it_sword, sk_arrow, sk_fire, sk_heal), efekty/korona/czaszka/gotowość jako
  rycinowe SVG, menu i czat ikonami A; postacie w świecie jako sylwetki.
- Telefon: kafel 56×64 z herbem 36 px, życie 7 px przez całą szerokość, „nisko” = czerwona obwódka całego kafla.
- Wariant B przerobiony: zamiast przezroczystych kart nad paskiem rząd 4 medalionów w lewym górnym rogu (300 px),
  życie jako łuk wokół herbu; środek ekranu wolny.
