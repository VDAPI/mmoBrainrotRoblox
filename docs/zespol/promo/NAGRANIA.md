# Nagrania do filmów: co nagrać w Roblox Player (2026-12-15)

> **2026-12-25: nagrywamy scenami `/film 1`-`/film 15`** (plan filmów: https://claude.ai/artifact/NA8CE48MuEZWmBqG8ArcGy). Jedna komenda
> ustawia wszystko; `/film r` = jeszcze raz, `/film next` = następna, Escape lub `/film stop` = koniec i powrót postaci. Nagrywać na
> głównym komputerze: ekran Windows pionowo, Roblox na pełnym ekranie, OBS 1080x1920, 60 kl./s. Lista ujęć niżej jest starsza.


Nagrywasz sam, w Roblox Player, po wejściu nowego wyglądu (miasto, HUD, otwarty świat). Montaż robi Claude.
Formaty i struktura: `docs/zespol/promo/R01/FORMATY.md`. Komenda `/film actors` jest na main (56eb026).

## Raz przed sesją (5 min)
1. Opublikuj miejsce z najnowszym main (albo poproś Claude, żeby to zrobił na PC).
2. Roblox Player: Ustawienia → Grafika ręcznie → suwak na **10**, pełny ekran (F11), 1920x1080.
3. Game Bar (Win+G) → Przechwytywanie: **60 kl./s**, jakość **Wysoka**, dźwięk gry włączony. Start/stop: **Win+Alt+R**.
4. Postać testowa poz. 100 (np. Aldric), w grze wpisz `/god` (boss bije tylko Ciebie).
5. Pliki z `Wideo\Przechwytywanie` wrzuć do `D:\Dev\Graphics\promo\surowe\2026-12-xx\` (nazwa = numer ujęcia z listy).

## Komendy
- `/film <ujęcie|zestaw>`: kamera filmowa bez interfejsu (zestawy: `world`, `rides`, `boss`; `/film skills` = Twoja klasa). Escape = stop.
- `/film actors`: 3 „aktorów” (wyglądają jak gracze: strój klasy, mityczna broń, „Lv 100”) walczy z najbliższym bossem, z prawdziwymi efektami umiejętności i liczbami obrażeń; łup jest Twój.
- `/film actors 4`: wszystkie 4 klasy (także Twoja). `/film actors line`: rząd z emotkami (do F6). `/film actors stop`: znikają.
- `/film stop`: kończy wszystko (też aktorów).

## Lista ujęć (każde nagranie 20–60 s, potem przerwa; lepiej 3 dobre podejścia niż 1 długie)
| Nr | Format | Co nagrać | Jak |
|---|---|---|---|
| 1 | F1 boss | Hrimvald: start walki z aktorami, kamera nisko przy twarzy bossa | `/worldboss start now`, podejdź, `/film actors`, potem `/film boss` |
| 2 | F1 boss | ta sama walka: Hrimvald pada + słup łupu | dokończ walkę z ujęcia 1, nie wyłączaj nagrywania do łupu |
| 3 | F1 boss | Vaelgrath (smok) to samo, osobny odcinek | jak 1–2 przy smoku |
| 4 | F2 świat | przelot przez nowe miasto i krainy | `/film world` (Claude najpierw ustawi ujęcia pod nowe miasto) |
| 5 | F2 świat | jazda na wierzchowcach o zachodzie | `/film rides` |
| 6 | F4 łup | drop mitycznego przedmiotu (słup światła), kilka razy | zabijaj potwory z łupem mitycznym, kamera z boku na słup |
| 7 | F6 klasy | 4 postacie w rzędzie, potem każda klasa osobno | `/film actors 4`, `/film actors line`; potem `/film skills` każdą klasą |
| 8 | F8 przed/po | te same ujęcia co w starym filmie 1, w nowym wyglądzie | `/film world` i `/film boss` (stare nagrania mamy jako „przed”) |
| 9 | F10 pętla | 7–10 s czegoś hipnotyzującego: brama miasta, latarnie, wodospad, portal | stań, kamera stoi, 20 s nagrania |

Tekstów, muzyki i napisów nie nagrywasz: to dochodzi w montażu. Kowala nie nagrywamy (bez ekranów z %).
Gdy aktor utknie albo stanie źle: `/film actors stop` i jeszcze raz `/film actors`.
