# Filmy ruchów bossów

Każdy ruch bossa policzony modułami gry (`Logic/BipedMotion`, `Logic/SpiritMotion`) i nagrany na manekinie z kości.
Bez Roblox Studio. Potrzebne: `lune`, `python3` z `bpy`, `ffmpeg`.

```
bash tools/anim/bossfilm/film.sh OUT [--no-mp4] [--size 480] -- grimrok:sweep grimrok:sweep=art/zespol/bossy/anim/grimrok/sweep/v1.luau
bash tools/anim/bossfilm/film.sh OUT -- azgor            # wszystkie ruchy bossa
lune run tools/anim/bossfilm/dump.luau /tmp/x.json grimrok:sweep=v1.luau   # same liczby, kilka sekund
```

Ścieżki od korzenia repo. Po dwukropku: akcja z `Data/BossStyles`, atak z `Data/Bosses`, wzór z `Data/HazardPatterns`
albo stan (`stan-walk`, `stan-guard`...). Wychodzi `<boss>_<ruch>.mp4`, `<boss>_<ruch>_klatki.png` i `pomiary.txt`.

## Własna wersja akcji

```lua
return function(kit)
	return {
		strike = 0.2, follow = 0.4, recover = 0.6, legs = true,
		keys = {
			kit.key("A", 1, "inout", kit.pose({ py = -0.3, pyaw = -0.6 })), -- zapowiedź
			kit.key("S", 1, "in", kit.pose({ py = -0.4, pyaw = 0.5 })), -- cios
			kit.key("R", 1, "inout", kit.guard), -- powrót
		},
	}
end
```

- Może to być też zwykła tabela Action. `kit.old` to obecna akcja z gry, `kit.mocap(...)` jak w `BossStyles`.
- **Pole `clip`**: wtedy gra mocap, a klucze są tylko zapasem. Chcesz widzieć klucze, nie podawaj `clip`.
- **Grimrok** ma cały styl odbity (tasak w lewej ręce). Pisz jak w `BossStyles`, dla prawej ręki; narzędzie odbije samo.
  `mirrored = true` w tabeli wyłącza odbicie.
- Długości zapowiedzi plik nie zmienia: to czas serwera.

## Co znaczą liczby

- **zamach**: jak daleko broń odchodzi od pozy walki (w długościach nogi); **widać od**: kiedy ruch staje się czytelny.
- **ślizg**: przesunięcie stopy, która stoi, w studach; **skok stawu**: największy obrót na klatkę 1/60 s (powyżej ok. 35° szarpie).
- **w ciosie broń**: gdzie jest czubek w chwili obrażeń (przód, bok, wysokość, w studach).
- **najbliższy ruch**: poniżej 0,05 to praktycznie kopia.

## Czego film nie pokazuje

- Siatek (nie ma ich w repo). Kierunek i długość broni są oszacowane z obrysu modelu, więc czubek i kolizje są przybliżone.
- **Vaelgrath**: nie ma zrzutu jego szkieletu (`rigs/vaelgrath.json`), pozycje kości są oszacowane. Kąty i czasy są z gry.
  Potrzebne ze Studia: pozycje i osie spoczynkowe jego 55 kości.
- Efektów, dźwięku, wstrząsów kamery, obrotu za graczem i biegu w trakcie ciosu.
- Kamera „z oczu gracza” odsuwa się przy wysokich bossach, żeby zmieścić sylwetkę.
