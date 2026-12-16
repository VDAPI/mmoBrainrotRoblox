# WPISY: czat (HUD R02 fala 3, pakiet 15, P8), gałąź `zespol/hud/czat-r02`

Własny czat na PC (panel w lewym dolnym rogu) na transporcie TextChatService; telefon zostaje przy oknie Robloxa.

## Net/Definitions
- Brak zmian. Wysyłka to `TextChannel:SendAsync` (Roblox: filtr, flood, prywatność, logi do zgłoszeń); komendy
  (`/w`, `/e`, admin) idą tym samym `SendAsync`, gdzie TextChatService uruchamia swoje TextChatCommands.
  Serwer daje tylko atrybut gracza `ChatAllowed` (`TextChatService:CanUserChatAsync`), bez remote.

## Config / Data/UiArtSheets
- Brak. Ikona pigułki: `UiArt.hudIcon("chat")` (już w F0c), zapas glif „≡”.

## Localization (dopisane w bloku `-- HUD R02 czat`, pl + en)
- `chat.channel.general`, `chat.tab.all`, `chat.pill.key`, `chat.pill.empty`, `chat.input.placeholder`,
  `chat.input.disabled`, `chat.input.whisperTo`, `chat.whisper.from`, `chat.whisper.to`, `chat.error.noChannel`,
  `chat.error.noReply`, `chat.status.{filter,flood,privacy,channel,long,unknown}`.

## Pliki poza listą pakietu (minimalne)
- `src/client/UI/Screens/Hud/init.luau`: 2 linie (require `ChatPanel`, dziecko `ChatPanel.new(scope, { OnPlayerMenu })`).
- `src/shared/Logic/ChatChannels.luau` (nowy, czysty) + `tests/chatchannels.spec.luau` (nowy).
- `tests/hudzones.spec.luau`: test „PC chat window stays under the bark slot” czytał źródło starego ChatDock
  (`HudStack.chatHeightScale`); teraz sprawdza, że ChatPanel stoi na dole `chatEstimate`. Liczby stref bez zmian.
  `HudStack.chatWidthScale/chatHeightScale` zostają (test je liczy), w kodzie gry już nieużywane → uklad-2 może je usunąć.

## DECYZJE (propozycje, 1–3 linie)
- 2026-12-16 HUD R02 czat (P8): na PC własny panel czatu (`Hud/ChatPanel`), okno, pasek wpisywania i zakładki Robloxa
  wyłączone (dymki nad głowami zostają); TextChatService nadal jedynym transportem i filtrem (MessageReceived /
  SendAsync), zgłaszanie przez Esc → Zgłoś Robloxa jak dotąd. Telefon i tablet dotykowy: okno Robloxa (gałka w lewym dole).
- 2026-12-16 HUD R02 czat: zwinięty = pigułka 304×28 (ostatnia linia, licznik, „Enter”), nowe linie nad nią gasną po
  6 s; rozwinięty (Enter, „/”, klik) 344×≤200, zakładki Wszystko/Ogólny/Handel/Grupa/Gildia/Szepty (tylko kanały, w
  których gracz jest), Tab/klik zmienia kanał wpisywania, pinezka; zwija się po 8 s bez myszy i na początku walki.
- 2026-12-16 HUD R02 czat: komendy wpisywane: `/s /o /mapa` ogólny, `/p /grupa` grupa, `/g /gildia` gildia,
  `/t /h /handel` handel (same = przełącz, z tekstem = jedna wiadomość), `/r` odpowiedź na ostatni szept (→ `/w imię`);
  reszta (`/w`, `/e`, admin) bez zmian do TextChatService. Linie systemowe tylko w „Wszystko” i w zakładce swojego kanału.

## SESJE (propozycja sekcji)
- HUD R02 czat: `Logic/ChatChannels` (rodzaje kanałów, zakładki, parse komend, clip 200 znaków, lista linii, nieprzeczytane,
  zanikanie), `Hud/ChatPanel` (model + widok, HudSlots „chat”), `Controllers/ChatController` (MessageReceived →
  panel, SendAsync, statusy odmowy, cel = `ChatInputBarConfiguration.TargetTextChannel`, Enter, „/”, Tab; usunięte
  ramki czatu S123), `Hud/ChatDock` (okno Robloxa: PC wyłączone, dotyk włączone), `Services/ChatService` (`ChatAllowed`);
  test `chatchannels.spec`.

## PROGRESS (niedokończone)
- Brak przeglądu w Studio (bez MCP). Do sprawdzenia przy integracji: że `SendAsync` z własnego pola uruchamia
  TextChatCommands (`/w`, `/e`, admin) jak pasek Robloxa (tak działa pasek Robloxa, który sam woła SendAsync);
  że `MessageReceived` daje linie systemowe (`DisplaySystemMessage`) i własne z tym samym MessageId co `SendingMessage`.
- Telefon: nadal okno Robloxa (u góry, z paska Robloxa); własny czat na telefonie to osobna praca (klawiatura ekranowa,
  miejsce poza gałką).
- Brak linii „gdzie” (kreska z nazwą mapy) z makiety; zgłoszenie gracza tylko przez menu Robloxa (Esc → Zgłoś).
