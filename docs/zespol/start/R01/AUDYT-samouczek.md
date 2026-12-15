# Audyt: samouczek „Pierwsze kroki” (start_samouczek, R01, 2026-12-15)

Werdykt: solidny, „robiony rękami” szkielet (każdy krok to czynność, nie „Dalej”), ale kolejność jest odwrócona: walka przychodzi po kilku minutach chodzenia po mieście, a łup i ekwipunek, czyli najfajniejsze rzeczy, w ogóle nie są częścią samouczka.

## Stan teraz
- Gracz wchodzi do miasta bez żadnego wstępu: od razu ma sterowanie i żelazną kartę „PIERWSZE KROKI · 1/6” przy lewym dolnym rogu.
- 6 kroków po kolei: 1 ruch (8 kratek), 2 rozmowa z kapitanem i przyjęcie questa, 3 otwarcie plecaka, 4 wypicie mikstury, 5 atak potwora, 6 umiejętność. Potem „Gotowe. Questy poprowadzą cię dalej.” na 6 s.
- Każdy krok to jedno zdanie (do 80 znaków), na PC z klawiszem gracza na tabliczce, na telefonie ze słowami „dotknij”. Pulsująca ramka wskazuje prawdziwy przycisk HUD.
- Złota strzałka nad głową, szewrony na ziemi i romb z odległością prowadzą do kapitana, a potem na Łąki. Do tego ścieżka nawigacji i jej pasek.
- Krok zrobiony wcześniej liczy się z góry; da się pominąć w każdej chwili („Pomiń samouczek” → „Na pewno?”), a weteran widzi „Znam grę, pomiń”.
- Pierwszy przerywnik („Vaelthorn”, karta rozdziału nad miastem) gra dopiero po przyjęciu pierwszego questa.
- Krok 5 czeka, aż gracz zrobi questy Lekarki, Kowala i portalu i dojdzie na Łąki. Szacunek z kodu (bez Studio): pierwsze uderzenie po 5–10 minutach.
- Pierwszy potwór zostawia osobny, świecący worek z Heroiczną bronią. Samouczek go nie wskazuje (robi to toast i quest „gearUp”).
- Nagroda (tytuł i 10 mikstur) przychodzi na 5. poziomie, a prezenty na poziomach 2–10. Samouczek o nich nie mówi.

## Problemy (od najważniejszego)
1. **Walka za późno.** Przez kroki 1–4 gracz chodzi i klika okna, a krok 5 wisi na ekranie przez całe miasto. Pierwsze „wow” (cios, liczby, łup) przychodzi po kilku minutach. Dowód: `Logic/Tutorial.luau:71` (atak jako `travel`), łańcuch questów `Quests/Main.luau:140-188` (arrival → healer → smith → portal → firstHunt).
2. **Tekst kłamie w mieście.** Karta mówi „Idź za złotą strzałką na Łąki”, a strzałka prowadzi do Lekarki, a potem do Kowala, bo idzie za celem questa. Dowód: `pl.luau:11498`, `TutorialController.luau:316` (cel = śledzony quest).
3. **Mikstura bez sensu.** Gracz pije ją przy pełnym zdrowiu w mieście, więc nie widzi, że mikstura leczy. To samo każe quest Lekarki, czyli dubel. Dowód: `Tutorial.luau:70`, `Quests/Main.luau:155`, `PotionService.luau:10`.
4. **Łup i ekwipunek poza samouczkiem.** Krok „plecak” to tylko otwarcie okna: nic w nim nie robisz. Najlepszy moment, czyli Heroiczna broń z pierwszego potwora, nie ma kroku „podnieś i załóż”. Dowód: `Tutorial.luau:69`, `Data/Tutorial.luau:44-46`.
5. **Brak wejścia „wow”.** Gracz nie dostaje przelotu nad miastem ani słowa „gdzie jestem i po co”. Wielki napis „Vaelthorn” jest gotowy, ale gra dopiero po dwóch stronach dialogu. Dowód: `Cutscenes.luau:152-160` (`on = "accept"`).
6. **Telefon nie uczy kamery.** Tekst ruchu na dotyku mówi tylko o chodzeniu, a na PC o kamerze wspomina pół zdania. Dowód: `pl.luau:11487-11488`.
7. **Za dużo strzałek naraz.** Do kapitana prowadzą jednocześnie ścieżka nawigacji z paskiem, złota strzałka z szewronami i rombem, wpis w tropicielu i karta samouczka. Dowód: `TutorialController.luau:345` (GuideToNpc) obok `GuidePointer.Set`.
8. **Trzy „Pierwsze kroki”.** Tak nazywają się samouczek, tytuł z 5. poziomu i osiągnięcie za 10. poziom. Dowód: `pl.luau:11057`, `11485`, `11520`.
9. **Cichy koniec.** „Gotowe” na 6 s, bez dźwięku i bez celu („do 5. poziomu czeka tytuł”). Gracz nie wie, że coś zdobył. Dowód: `pl.luau:11502`, `Data/Tutorial.luau:57`.

## Propozycje
- **P1 Pierwsza walka w 2. minucie.** Przy kapitanie stoi plac ćwiczeń z manekinem albo 3 szczurami w piwnicy obok, a krok „atak” i „umiejętność” dzieje się tam. Efekt: cios, liczby i łup zaraz po wejściu. **M**, programista + projektant poziomów (uzgodnić z `start_godzina`, bo zmienia łańcuch questów).
- **P2 Nowa kolejność kroków:** ruch i kamera → kapitan → atak → umiejętność → podnieś łup → załóż (plecak) → mikstura, gdy HP spadnie poniżej 60%. Efekt: każdy krok ma sens w chwili, w której się pojawia. **S–M**, programista.
- **P3 Krok „Załóż nową broń”.** Pierwszy worek z Heroiczną bronią staje się krokiem samouczka: ramka na worku, potem na „Załóż”. Efekt: najfajniejszy moment pierwszej godziny dostaje scenę. **S**, programista + projektant-ui.
- **P4 Tekst idzie za strzałką.** W kroku podróży karta mówi, dokąd naprawdę prowadzi strzałka („Idź za złotą strzałką: Lekarka Mirela”) i dodaje test zgodności tekstu z celem. **S**, programista + pisarz.
- **P5 Wejście „wow”.** Przy pierwszym wejściu leci 6–8 s przelotu nad miastem (ujęcie `ch1_open`) z jednym zdaniem kapitana, do pominięcia, a potem krok 1. **M**, programista + pisarz.
- **P6 Jeden przewodnik naraz.** W samouczku tylko złota strzałka, bez drugiej ścieżki nawigacji i jej paska. **S**, programista.
- **P7 Kamera na telefonie.** Krok 1 ma dwie części: „lewy kciuk: idź” i „przeciągnij prawą stronę: obróć kamerę”. **S**, pisarz + programista.
- **P8 Koniec ze świętem.** Karta „6/6 ✓” z krótką fanfarą i jedną linią celu: „Na 5. poziomie: tytuł i 10 mikstur”. **S**, projektant-ui + vfx-artysta.
- **P9 Nazwy.** Osiągnięcie za 10. poziom dostaje inną nazwę, np. „Na szlaku”. **S**, pisarz.

## Co zostawić
- Zasadę „każdy krok kończy czynność”, liczenie kroków z góry i pominięcie w każdej chwili (także „Znam grę, pomiń”).
- Krótkie teksty z własnym klawiszem gracza, osobne teksty na telefon (`.phone`, menu ≡), limit 80 znaków w teście.
- Kartę na żelazie przy prawdziwym elemencie HUD, pilnowanie, by nic nie zasłaniała, i chowanie jej przy oknach i przerywnikach.
- Złotą strzałkę świata (W28) i pierwszy cenny łup, bo to mocne pomysły, tylko źle wpięte w kolejność.
- Nagrodę bez EXP i złota, której pominięcie samouczka nie zabiera.

## Porównanie
WoW stawia pierwszego potwora w zasięgu wzroku: pierwsze zabójstwo jest po 1–2 minutach, a podpowiedzi o łupie i torbie wyskakują dopiero wtedy, gdy łup leży na ziemi. Lost Ark zaczyna od filmu i od razu daje mocną walkę, a umiejętności odkrywa po jednej. Dobre RPG na Roblox mają manekin albo słabego wroga w pierwszych 30 sekundach. Vaelthorn ma lepsze niż one teksty i obsługę telefonu, ale gorszą kolejność.

## Pytania do właściciela
1. Czy pierwsza walka może być w mieście (plac ćwiczeń przy kapitanie), zanim gracz pójdzie na Łąki? **Rekomendacja: tak**, to największy zysk na „wow”.
2. Czy przy pierwszym wejściu ma lecieć krótki (6–8 s) przelot nad miastem, do pominięcia? **Rekomendacja: tak**, z ujęcia, które już jest.
3. Czy mikstura w samouczku ma czekać, aż gracz straci zdrowie, zamiast picia przy pełnym? **Rekomendacja: tak.** Zasada z 2026-11-10 („pije się też przy pełnym”) zostaje dla gry, zmienia się tylko moment podpowiedzi.

## Technicznie
`src/shared/Logic/Tutorial.luau` (STEPS 67-73, guide 288-298), `src/shared/Data/Tutorial.luau`, `src/client/Controllers/TutorialController.luau` (guideSpec 300-322, tick 333-363, BLOCKING 83), `src/server/Services/TutorialService.luau` (sygnały: MainAccepted, Drank, BasicHit, Casted; pierwszy worek: MonsterKilled/FirstPicked), `UI/Screens/Hud/TutorialHint.luau`, `Logic/TutorialTile.luau`, `Controllers/GuidePointerController.luau`, `Controllers/NavController.luau` (GuideToNpc), `Data/Cutscenes.luau:152` (ch1_open), `Data/Quests/Main.luau:140-200`, `Data/Localization/pl.luau:11485-11512`, testy `tests/tutorial.spec.luau` (limit karty 80 znaków: `textcaps.spec.luau:125`; teksty ze strzałką tylko przy krokach z celem), `tests/onboarding.spec.luau`. Do P2/P3 potrzebne nowe sygnały: podniesienie łupu (jest `LootService.FirstPicked`), założenie (EquipmentService) i HP < 60% (klient).
