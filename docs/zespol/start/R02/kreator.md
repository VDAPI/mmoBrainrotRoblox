# start-R02 · kreator (audyt R01, P1–P9)

## Co zrobiono
- **P1 Scena klasy** (`CharacterSelect/ClassScene.luau`): duży podgląd w WorldModel na tle w kolorze klasy
  (`Data/ClassIntro.backdrop`), broń startowa w dłoni (`Items.startingGear`), oddech (`Anim/PreviewRig`), obrót tylko
  ręką; „▶ Pokaż atak” gra raz pierwszą umiejętność klasy (`PreviewRig.playOnce` + `VfxController.Preview`).
  Pod sceną 1 zdanie (`class.X.play`) i 3 paski Obrażenia/Przetrwanie/Trudność; 4 portrety bez zasłony.
- **P3 Układ** (`Logic/WorldLayout.characterSelect.creator`): PC 3 kolumny (klasy | scena | wygląd), stopka z imieniem,
  🎲, „Wróć”, „Utwórz i graj”; nic nie przewija strony (panel wyglądu przewija się w środku). Telefon: scena po lewej
  na całą wysokość, po prawej ikony klas + (i), panel i stopka. Kreator montowany na całej warstwie, tytuł ekranu chowa się.
- **P2**: 0 postaci → kreator otwiera się sam (pierwsze otwarte miejsce); „Utwórz i graj” po sukcesie od razu woła
  `PlayCharacter` (przy odmowie powrót do listy z toastem „utworzono”).
- **P4**: `Logic/NameGen` + `Data/NamePools`, remote `SuggestName` (serwer: reguły, filtr tekstu, wolne imię, 5 prób).
- **P5**: „Tank” → „Obrońca”, krótkie opisy klas po ludzku, „Kapłan” (już było w PL).
- **P6**: przełącznik „Strój gry | Mój awatar” (ustawienie konta `robloxAvatar`); figura awatara budowana na serwerze
  (`AvatarPreview`, `ReplicatedStorage.VaelCreatorAvatars`, usuwana przy wejściu do gry i wyjściu).
- **P7**: płatna opcja przy „Utwórz”: modal „Zdjąć płatne opcje i utworzyć?” [Tak] (podmiana na wygląd klasy) [Kup]
  (otwiera zakładkę tej opcji z wierszem zakupu).
- **P8**: karta postaci pokazuje nieruchomą figurę w jej wyglądzie (+ mały herb klasy); `SlotSummary.look`; kłódka 2× mniejsza.
- **P9**: domyślny wygląd klasy (`ClassIntro.look`), „Domyślny” w pickerze wraca do niego (`LookPicker.Default`).

## Pliki
CharacterSelect/{init,Creator,ClassScene,SlotCard}, Logic/WorldLayout, Logic/NameGen, Logic/CharacterFactory (summary),
Data/ClassIntro, Data/NamePools, Types (SlotSummary.look), Anim/PreviewRig (playOnce), Components/LookPicker (Default),
CharacterService (SuggestName, AvatarPreview), Net/Definitions (2 wpisy), ScreenController (1 prop), Localization (blok
`-- start-R02 kreator` + 6 zmienionych kluczy kreatora/klas), testy namegen, classintro, character.

## Decyzje
- Paski klas to opis dla nowego gracza (1–5), nie balans: leżą w `Data/ClassIntro`, walka ich nie czyta.
- Losowanie imienia tylko na serwerze (filtr Roblox + rezerwacje), klient dostaje gotowe wolne imię.
- Figurę „Mój awatar” buduje serwer (CreateHumanoidModelFromDescription jest tylko serwerowe), widoczna przez replikację.

## Co zostało
- Brak przeglądu w Studio (kadr kamery karty postaci, czas replikacji figury awatara, efekt ataku w podglądzie).
