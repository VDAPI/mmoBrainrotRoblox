# bossy.anim-vaelgrath v1: wpisy do wspólnych plików

Ruchy: `src/shared/Data/VaelgrathStyle.luau` (styl `wyvern` w `Data/BipedStyles`), śmierć: `Data/BossMotions`.
Filmy i pomiary: `/mnt/project-files/zespol/bossy/R02-animacje/vaelgrath/`.

**Bez wpisów 1 i 2 nowe ciosy grają z zamkniętym pyskiem i bez efektów ruchu.** Wcześniej iceComet, frostTomb i
absoluteZero brały pysk i fale ryku z akcji `roar`.

## 1. Pysk: `Data/BipedRigs`, JAWS `vaelgrath.keys` (obok `bite`, `breath`, `roar`)

```lua
iceComet = { key("A0.35", 0), key("A0.8", 26), key("S0.5", 40), key("W", 30), key("F1", 6), key("R0.5", 0) },
comets = { key("A0.3", 0), key("A1", 10), key("W", 30), key("F0.8", 12), key("R0.6", 0) },
frostTomb = { key("A0.6", 4), key("A1", 8), key("W", 30), key("F0.6", 22), key("R0.4", 0) },
absoluteZero = { key("A1", 0), key("S0.4", 6), key("W", 42), key("F0.8", 36), key("R0.5", 0) },
avalanche = { key("A0.6", 0), key("A1", 22), key("W", 34), key("F0.6", 8), key("R0.4", 0) },
frostOrbs = { key("A1", 4), key("W", 30), key("F1", 20), key("R0.6", 0) },
skyShards = { key("A0.6", 0), key("W", 24), key("F1", 6), key("R0.5", 0) },
rage = { key("A0.6", 0), key("W", 42), key("F1", 36), key("R0.6", 0) },
stagger = { key("A0.5", 10), key("W", 26), key("F1", 10), key("R1", 0) },
spawnDragon = { key("W", 0), key("F0.55", 4), key("F0.75", 40), key("F1", 20), key("R1", 0) },
```

## 2. Efekty: `Data/MotionFx`, osobna tabela dla `wyvern`

Wyvern regularny klonuje tabelę `WYVERN`, więc te wpisy dodać do kopii używanej tylko przez `wyvern`:

```lua
iceComet = { fx("charge", "mouth", "A0.4", "S0.8"), fx("dust", "feet", "W", nil, { size = 1.2 }) },
comets = { fx("screech", "mouth", "W", nil, { size = 0.8 }) },
frostTomb = { fx("charge", "mouth", "A0.3", "W", { size = 0.6 }), fx("screech", "mouth", "W", nil, { size = 0.6 }) },
absoluteZero = { fx("charge", "chest", "A0.1", "W", { size = 1.4 }), fx("screech", "mouth", "W", nil, { size = 1.6 }) },
avalanche = { fx("slam", "front", "W", nil, { size = 1.4 }) },
frostOrbs = { fx("charge", "mouth", "A0.2", "W", { size = 0.7 }), fx("spit", "mouth", "W") },
skyShards = { fx("dust", "feet", "W", nil, { size = 1.4 }) },
rage = { fx("screech", "mouth", "W", nil, { size = 1.5 }) },
```

`front` (miejsce uderzenia lawiny) trzeba potwierdzić na szkielecie dwunożnym; w razie braku użyć `feet`.

## 3. Braki w silniku i serwerze (nie ruszane)

- Ogon nie ma własnej kości: jest sztywny na biodrach. Opóźnienie ogona i jego bicz wymagają kanału ogona w
  `Logic/BipedMotion`. Opóźnienie szyi działa tylko przez `lag.head`.
- Kołysanie szyi w postawie bojowej nie jest ustawiane stylem (jest oddech; rozglądanie tylko poza walką).
- Wejście: chwila uderzenia jest stała (0,5 s w kliencie), a przejście 0,1 s sprawia, że pierwsze ok. 3 klatki to
  uniesienie z ziemi na wysokość zeskoku. Poprawka: `spawnHit` w stylu i start bez przejścia. Boss pojawia się na
  środku areny, nie przy gnieździe, więc to zeskok pionowy.
- vg_skyShards jest rzucany tylko z ziemi (w locie `onTick` zwraca prawdę, więc wzory tła nie lecą). Dlatego smok sam
  wzbija się na uderzenie skrzydeł; w narzędziu filmowym cast ma domyślnie `flying`.
- vg_frostOrbs wypuszcza 3 kule naraz w W. Kolejne dwa splunięcia (F) są tylko obrazem; równy rytm wymaga `every`.
- Stan `Fallen` trwa dłużej niż `stagger` (3 s): po nim wraca postawa. Potrzebne trzymanie pozy w kliencie.

## 4. Do sprawdzenia w Studio (szkielet w narzędziu jest przybliżony)

- Zrzut `rigs/vaelgrath.json` (55 kości) i powtórzenie filmów.
- Zasięg: pysk w `bite`, nadgarstek w `claw` / `clawL`, czubek ogona w `tail` (18 studów w narzędziu) i jego wysokość.
- Zgięcie łokci i błona w zamkniętych skrzydłach (`absoluteZero`, tarcza); czy skrzydła nie wchodzą w tułów i szyję.
- Dłonie na lodzie w `avalanche`, lądowaniu i `rage`; poza leżąca w `deathDragon` (tułów, dolne skrzydło, głowa).
- Śmierć: klon leży cały 5,2 s, potem rozpada się 2,8 s.
