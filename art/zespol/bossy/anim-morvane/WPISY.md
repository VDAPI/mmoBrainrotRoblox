# bossy.anim-morvane v2: wpisy do wspólnych plików

Ruchy: `src/shared/Data/MorvaneStyle.luau` (styl `morvane`; `Data/BossStyles` tylko go wymaga).
Filmy v2: `/mnt/project-files/zespol/bossy/R05-animacje/morvane/` (v1 w `R03-animacje/morvane/`, stare ruchy w `przed/`).

**Model nie ma berła ani kosy.** Na prawdziwej siatce Morvane ma puste dłonie ze szponami i długi tren. Ruchy są pisane
na dłonie, wysokość unoszenia i tren. Uwagi z audytu o berle dotyczyły manekina.

## 1. Śmierć: `Data/BossMotions` morvane

Zrobione w v2 (dotyczy tylko jej): `hold = 3.4, seconds = 2.4`.

## 2. Środek modelu: `Data/BipedRigs` morvane

Potwierdzone na siatce: ciało stoi ok. 4 studów (1,63 x 2,4) przed środkiem modelu, bo model jest wyśrodkowany razem z
trenem. Pierścień i requiem mają więc środek za jej plecami, a przy obrocie całego bossa zatacza łuk.
Propozycja: `centre = true` (jak Grimrok i Azgor). Do obejrzenia w Studiu: tren sięgnie wtedy ok. 11 studów za środek.

## 3. Komentarz `Data/BipedRigs` (pociski z prawej dłoni)

Oba zwykłe ciosy (`bolt`, `dismiss`) są teraz prawą dłonią, bo stamtąd wylatuje pocisk. `boltLeft` już nie istnieje.

## 4. Silnik (nie ruszane)

- Tren ma tylko obrót nóg liczony w `SpiritMotion` (zwis od bioder). Własny kanał trenu dałby mu bicz po obrocie.
- Dłonie nie mają kluczy palców: szpony się nie zaciskają.
- `procedural.alive` gaśnie z chodem (`1 - inst.move` w `Logic/BipedMotion`), więc w sunięciu ręce mają tylko oddech, a
  kołysanie idzie z `spirit`. Propozycja: opcjonalne pole `alive.moving` (waga fal w ruchu, np. 0,7 dla unoszących się).
- Drgnięcie (`flinch`) rusza tylko kręgosłupem, szyją i miednicą; ręce nie mają w nim kanału.
