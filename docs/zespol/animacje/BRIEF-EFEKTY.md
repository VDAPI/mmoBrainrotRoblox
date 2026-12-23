# Brief: efekt jednej umiejętności (etap 2)
Robisz efekt od nowa według projektu z E00. Umiejętność ma robić wrażenie z kamery gry. Wzorce do podejrzenia: `cleave` (cios) i `fireball` (pocisk i wybuch).

## Czytaj (tylko to)
1. `docs/zespol/animacje/EFEKTY.md`: sześć taktów, twarde zasady, rubryka.
2. Swoją sekcję i wnioski klasy w `docs/zespol/animacje/E00/efekty-<Klasa>.md`. Projekt to punkt wyjścia: gdy na klatkach nie działa, zmień i napisz dlaczego.
3. Nagłówek `src/shared/Data/SkillKeys/<id>.luau` (co robi ciało i kiedy), wpis w `Data/Skills` (typ, promień, fale) i stary wpis w `Data/SkillVfx`.
4. `src/client/Vfx/SkillFxKit.luau` w całości, nagłówek i typy opcji `src/client/Vfx/SgKit.luau`, oba pliki wzorca.

## Pisz (tylko te dwa pliki na umiejętność)
- `src/shared/Data/SkillFx/<id>.luau`: `entry` (jak w `SkillVfx`, zawsze `sg = true`; zastępuje stary wpis) i `pieces` (`spec(warstwa, faza, { emitery, wiązki, światła, obrazy })`).
- `src/client/Vfx/SkillFx/<id>.luau`: `return { pieces = pieces, flights = flights }` (`flights` tylko gdy jest własny lot). Każdy kawałek to `pieces.<id>_<nazwa> = function(ctx) ... end`.

Każdy kawałek: nazwa od `<id>_`, opisany w danych, użyty we wpisie i odwrotnie. Listy: `castFx` (faza `cast`), `releaseFx` (`release`), `impact` / `trigger` / `strike` / `allies` / `everyWave` /
`extras` (`impact`), `flight` (`flight`). W `impact` muszą być warstwy `core`, `body`, `trail`. `everyWave` to podzbiór `impact`. Bez `hitstop` (przytrzymanie, wstrząs i dźwięk są gdzie indziej), bez `lmOpts`
(liczby trzymaj w pliku), bez cudzych kawałków. `extras` ze starego wpisu (np. `furyConsume`) też przepisz na własne.
Nie edytuj `SkillVfx`, `SgVfx*`, `Sg<Klasa>`, `SgKit`, `SkillFxKit`, `VfxController`, testów ani `SkillFxIndex` (generuje go `film.sh` albo `lune run tools/vfx/skillfx_index.luau`). Stare kawałki zostają, sprzątnie je jedna osoba na końcu.
Brakuje klocka albo jest w nim błąd: zrób swoje lokalnie, propozycję wpisz w raporcie.

## Klocki
`Fx = require(script.Parent.Parent.SkillFxKit)`, `SgKit = require(script.Parent.Parent.SgKit)`. Koszt: E emitery / W wiązki / O obrazy.

| Klocek | Do czego | Koszt |
|---|---|---|
| `SgKit.strikePath(Fx.body(ctx), { V(1,4.9,0.8), V(0.6,2.7,-4), V(-2.3,-2.1,-2.4) }, 0.1, { body = c.STEEL_DEEP, edge = c.HOT, pre = 0.06 })` | łuk ostrza przez punkty z E00 (x prawo, y góra, minus z przód) | 0/2 na 100° łuku |
| `... grow = { 0.5, 1, 0.26 }` | łuk po zamachu biegnie dalej na zewnątrz | |
| `SgKit.standDisc(punkt lub funkcja, "swirl", 3, kolor, { normal = look, roll = 9, seconds = 0.5 })` | obraz stojący, widoczny z obu stron; bez `normal` patrzy w kamerę; `turn(t)` = obrót, który staje | 0/0/1 |
| `SgKit.plate(CFrame.lookAt(g, g + look), 5, 6, kolor, { sides = true })` | pionowa ściana światła rosnąca z ziemi | 0/1 lub 3/1 |
| `SgKit.shell(CFrame.new(g), SgKit.ribs(3, 5, 6), kolor, { step = 0.03 })` | klatka, kopuła, nici: jedna linia = jedna lista punktów | 0/liczba list |
| `SgKit.furrow(a, b, c.EMBER, { pieces = 3, seconds = 1.2 })` | pęknięcie z żarem biegnące po ziemi | 1/2 na odcinek |
| `SgKit.chain(function() return dlon(), cel() end, kolor, { sag = 0.8, throw = 0.15 })` | łańcuch; `key = ""` = lina | 1/1 |
| `local stop, at = SgKit.rollingBall(SgKit.line(a, b), 4, 1.6, kolor, { key = "snowflake" })` | jedna kula od fali 1 do końca (`if ctx.wave > 1 then` dokładaj tylko wyładowania) | 2/0/1 |
| `flights.<id>_flight = SgKit.flight(tor, { ride = function(at, seconds, color, size, simple) ... end })` | własny lot, czas jak dziś; `SgKit.arrowFlight(tor, {...})` = z ciałem strzały | co narysuje `ride` |
| `SgKit.ribbon(..., { beams = n, band = 0.35 })`, `disc(..., { fadeIn = 0.02 })`, `bolt`, `beam`, `helix`, `curve` | wstęgi, obrazy na ziemi, pioruny, tory | patrz nagłówek |

`tor` = `function(a, b) return SgKit.arc(a, b, 2) end` (albo inna funkcja `u → punkt`; musi zaczynać się w `a` i kończyć w `b`).
Pomocnicy `Fx`: `follow(ctx, "l" | "r" | "tip" | "foot" | "both" | "chest" | "head" | "feet")` (gaśnie z przerwanym rzuceniem), `point`, `body`, `look`, `cone`, `feetOf`, `polar`, `beat(ctx, 0.12, fn)` (tyle przed ciosem),
`pop` (jedna mocna klatka), `spray`, `stream`, `gather`, `ring`, `light`, `flames`, `smoke`, `dust`, `sparks`, `embers`, palety `Fx.colors`.

Pola `ctx`: `caster`, `target`, `at` (punkt trafienia lub wylotu), `aim`, `radius` (zawsze stąd, przełomy go powiększają), `seconds` (przy `cast` czas do ciosu), `wave`, `color`, `simple`, `data` (zdarzenie), `from` (poprzednie ogniwo).

## Podgląd i koszt
```
bash tools/vfx/film/film.sh /home/user/vfx/<id> --no-mp4 -- <id>        # klatki <id>_klatki.png, koszt i błędy w <id>.json
```
Obejrzyj PNG narzędziem Read i popraw co najmniej dwa razy. Potem raz `--low --label low` i raz `--night --label noc`, a gdy pasuje: `--hits 3`, `--ally`, `--extras`, `--weapon staff`.
Limit na uderzenie: 16 emiterów / 8 wiązek / 3 światła / 4 obrazy oraz wiązki + obrazy ≤ 10; cel to połowa. Zapowiedź i lot: do 8 emiterów. W danych wpisz zmierzony szczyt kawałka: każdy `spray` / `stream` / `pop` /
`ring` to emiter, dopóki żyją jego cząstki. `bledy` i `zostalo` w `.json` muszą być puste.

Klatkę oceniaj tak: czy w 0,1 s wiadomo, co to za umiejętność? Czy jest jeden kształt główny, najjaśniejsza jest klatka uderzenia, a po niej zostaje ślad? Czy łuk idzie tam, gdzie ostrze? Czy na obszarze widać prawdziwy promień?

## Testy
```
lune run tools/vfx/skillfx_index.luau
lune run tests/run.luau sgvfx.spec skillmotion.spec skilljuice.spec lmvfx.spec vfxtextures.spec
stylua <swoje dwa pliki>
```
Błąd o cudzym pliku zignoruj i wpisz do raportu. Nie uruchamiaj całego `check.sh`, nie commituj, nie używaj `git stash` / `checkout`.

## Najczęstsze błędy
- **Biała plama:** `glow` i `rays` w kilku warstwach. Biel tylko 1–2 klatki, jasność ≤ 1,4, szerokie warstwy `emission` ok. 0,5. Nie zaczynaj każdego ciosu gwiazdą.
- **Za drobne:** z kamery gry (27 studów) coś poniżej 0,4 studa znika. Kształt główny ≥ 3 study, 10–20 dużych cząstek zamiast 60 małych.
- **Zwykły pierścień i iskry na koniec:** krąg zasięgu gra już `telegraph`, własny `ring` tylko gdy projekt o to prosi.
- **`fadeIn` 0,1 s w klatce uderzenia:** ustaw 0,02. **Zapowiedź do samego ciosu:** zgaś ją 0,05 s wcześniej.
- **Czas:** kawałki `impact` startują w chwili ciosu, więc łuk musi mieć `pre`; opóźnienia tylko `SgKit.after` (nigdy `task.delay`), ruch tylko `SgKit.over`.
- **Ślad `Trail` w szybkim łuku:** w grze robi się wielokąt. Tylko wiązki (`strikePath`, `beams`).
- **Kolor:** żadnej ciemnej czerwieni (test liczy każdy `#hex`), kropli (`darkSpark`) ani słowa `Neon`. Tekstury tylko te z `id` w `Data/VfxTextures`. `runeCleric`, krzyże i aureole odpadają (EFEKTY, E00).
- **Stałe zamiast danych:** promień i kąt bierz z `ctx` / `Fx.cone`.
- **Zgaszona postać:** gdy `caster` znika, `Fx.follow` daje `nil`; własne funkcje punktów też muszą.

## Raport (krótko, na każdą umiejętność)
`<id>`: obraz jednym zdaniem · koszt zmierzony (E/W/Ś/O) · klatki (ścieżki) · co inaczej niż w E00 i dlaczego · co sprawdzić w Studio · braki w klockach.
