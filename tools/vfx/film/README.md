# Film efektu umiejętności (bez Roblox Studio)

Pokazuje, jak wygląda efekt razem z ruchem postaci. Efekty gra prawdziwy kod gry (`VfxController` i `src/client/Vfx/*`)
na atrapie Robloxa w Lune, obraz rysuje Chromium (WebGL2 na procesorze). Zmiana w `src/` jest widoczna od razu; nowe pliki
`Data/SkillFx/<id>` + `Vfx/SkillFx/<id>` dopisuje do spisu samo polecenie (`tools/vfx/skillfx_index.luau`).

```
bash tools/vfx/film/film.sh OUT [opcje] -- id [id...]
bash tools/vfx/film/film.sh /tmp/proba --no-mp4 -- fireball        # same klatki, ok. 2-3 s
bash tools/vfx/film/film.sh /tmp/proba --night --label noc -- meteor
```

| Opcja | Co robi |
|---|---|
| `--dist N` | odległość celu w studach (domyślnie z zasięgu umiejętności, najwyżej ok. 16) |
| `--hits N` | liczba fal / strzałów |
| `--window` | podgląd z okna umiejętności zamiast świata: kamera i kopia postaci jak w `SkillsWindow/Preview`, obrazki 2D z `Vfx/ViewportFx`; tylko klatki |
| `--low` | niska grafika (gra sama ucina cząstki, film nie ma bloomu) |
| `--night` | chłodny zmierzch zamiast dnia |
| `--no-mp4` | tylko klatki i koszt: najszybsza pętla pracy |
| `--label L` | dopisek do nazw plików (`<id>_L.mp4`), żeby nie nadpisać poprzedniej wersji |
| `--weapon typ` | inna broń w ręku (np. `sword2h`) i jej wariant ruchu |
| `--motion plik.luau` | ruch z pliku zamiast z gry |
| `--ally` | wsparcie rzucone na sojusznika, nie na siebie |
| `--party N` | N sojuszników wokół postaci (do 6): dostają kawałki `allies` i wzmocnienia (zdarzenie z `al`) |
| `--el X` | żywioł rzucenia: `fire`, `ice`, `lightning`, `poison`, `arcane`; `none` = zdarzenie bez żywiołu |
| `--extras` | dogrywa zdarzenia dodatkowe z `SkillVfx.extras` (przełomy, wybuchy) co 1,2 s i dokłada ich klatki; do tego pełne wzmocnienie ciosu (3 bloki `bl`, dobicie `fin`) |
| `--full` | długie działanie w całości (bez opcji: buffy i aury skrócone do 6 s) |
| `--rank N`, `--seed N` | ranga umiejętności, inne losowanie |
| `--size SxW` | rozmiar jednego widoku (domyślnie 640x400) |
| `--keep` | zostawia nagranie `<id>.rec.json` |

## Wyniki
- `<id>.mp4`: po lewej kamera gry (za plecami, z góry, 27 studów; środek kadru powiększony), po prawej widok z boku.
- `<id>_klatki.png`: 10 klatek z czasem od rzucenia; złota ramka = cios, trafienie, działanie. U góry kamera gry.
- `<id>.json`: koszt (`szczyt`: emitery, wiązki, światła, obrazy na ziemi, części, cząstki naraz), `zgaslo_po` (sekundy od
  rzucenia do zniknięcia wszystkiego), `zostalo` (wyciek: co wisi po końcu), `czastki_urwane`, `bledy`, dźwięki i wstrząsy
  z czasem. To samo w skrócie wypisuje polecenie; kod wyjścia 1 = coś się nie nagrało.
- `!` przy liczbie: szczyt całej umiejętności (rzut + każde trafienie + aura + wspólne błyski trafień) jest wyższy niż
  budżet jednego rzucenia `perCast` (`Config`/`Logic/EffectStack`). To sygnał do sprawdzenia, nie zawsze przekroczenie: gra
  liczy budżet osobno dla każdego zdarzenia.
- Kratka na ziemi ma 8 studów, postać ok. 5,5 studa.

## Czego nie oddaje (w Studio może być inaczej)
- **Siatki `ReplicatedStorage.Assets.Vfx`** nie leżą w repo: efekty, które ich używają, pokazują swój wygląd zastępczy.
- **Zdarzenia serwera są ułożone przez narzędzie** (`HANDLE` w `dump.luau`) z danych umiejętności: kolejność i czasy jak w
  grze, ale bez opóźnień sieci. Trafienie wypada w chwili ciosu z danych, więc przy pocisku kukła bywa trafiona, zanim
  doleci smuga. Trafienia krytyczne, kombinacje i przełomy zmieniające kształt nie są pokazane.
- **Jasność i bloom** są dobrane na oko: biel i przepalenia porównuj między wersjami, nie traktuj ich jak pomiaru. Światła
  punktowe nie rzucają cieni. Mgła, `ColorCorrection` i niebo stref są pominięte.
- **Cząstki**: losowanie inne niż w Robloxie; `Squash` i `Disc` według opisu, nie pomiaru (ujemny
  `Squash` = cząstka wyższa i węższa). Cząstki sortowane razem z wiązkami, w Robloxie kolejność bywa inna.
- **Postać** to klocki R15 z ciałem mniej więcej jak B, broń z części z `WeaponLooks` (bez modeli). Kukły odchylają się po
  trafieniu, żeby było widać chwilę ciosu; tego odchylenia nie ma w grze.
- **Dźwięk** jest tylko na liście w `.json`. Napisy z obrażeniami, interfejs i efekty innych graczy pominięte.
- Pułapka leży tam, gdzie kładzie ją serwer (Frost Trap pod stopami, reszta w punkcie), a kukła wchodzi w nią z daleka i
  odpala ją po 1,2 s. Dive to jedno zdarzenie na celu w chwili ciosu, ptak krąży już wcześniej.
- Runa i sztandar stoją jako obiekty świata, tak jak stawia je serwer (`Vaelthorn_Runes`, `Vaelthorn_Banners`), więc widać
  też ich trwały krąg.
- Długie aury: na filmie początek i końcówka, środek wycięty (koszt liczony z całości).

## Pliki
`mock.luau` atrapa silnika · `dump.luau` rzuca umiejętność na zegarze 1/60 s i nagrywa scenę · `render.mjs` + `film.js`
rysują · `film.sh` spina całość. Błąd „is not a valid member of …” oznacza literówkę w efekcie albo brak w atrapie
(tabele na początku `mock.luau`). Lune 0.10.5 źle liczy `CFrame.lookAt`; atrapa ma własne.
