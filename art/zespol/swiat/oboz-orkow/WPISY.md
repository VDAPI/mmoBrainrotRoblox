# Wpisy do plików wspólnych: swiat.oboz-orkow v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry.

## Kit / import (Data/WorldModels, tools/kit, Data/KitColors.luau)
- Model `world_ashorc_camp_01` (propozycja), plik `v01.glb` (Y w górę, 1 j. = 1 stud), 19 965 trójkątów, 112 siatek
  `oboz_<grupa>_<materiał>`. Grupy (osobne obiekty): `palisada` (palisada + brama + czaszka), `jurty` (3 jurty),
  `namiot` (namiot wodza), `beben` (podest bębnów), `kuznia`, `trofea` (stojaki z bronią i tarczami, tyczki z hełmami),
  `rekwizyty` (sztandary, kosze ogniowe, ognisko, popiół, bazalt, skrzynie).
- Początek = środek obozu na poziomie gruntu. Brama (front, droga dojazdowa) patrzy w −Z gry (Blender −Y), tak jak
  `wieza-wawozu`; środek bramy 26.6 studów od środka obozu.
- Obrys: x −40.5…40.9, y(Blender) −36.4…34.4, wys. 25.8 (czubek rogów czaszki). Palisada = elipsa 66×56 studów,
  przejazd bramy 12.4 szer., prześwit pod nadprożem 10.8.
- Kolory (nowe do `KitColors`): pal #5A4636, pal2 #4A3A2E, grot #9A7E62, drewno #5E4430, deski #76563A, wegiel #1E1A18,
  skora #A27A52, skora2 #82603E, skora3 #C09A6A, skora_c #4A3426, skora_j #D8C49C, zelazo #3A3A40 (Metal), rdza #8A4A2A,
  rdza2 #6A3E2A, stal #A8AAB0 (Metal), kosc #DCD0B4, rog #5A4636, oczodol #16110E, flaga #211D22, flaga_r #A8432A,
  bazalt #3E3D44 / bazalt2 #55535C (Basalt), popiol #A49C92 (Slate), kamien #7A746C, lina #6E5A44, woda #1E4E56
  (Glass, przezr. 0.3), tarcza_n #2E4A7A, tarcza_z #3E6A3A, tarcza_b #D6CDB6, zloto #C09040.
- Neon (osobne siatki): `ogien` #FFB347 (płomienie), `zar` #FF5A14 (żar, oczy czaszki), `goraco` #FF8A2A (gorące ostrze,
  światło w wejściach jurt).

## Światła i dym (wstawić w Studio; współrzędne Blendera (x, y, z), oś pionowa = z)
- PointLight ogień #FF8A3A: ognisko (0, −4, 3.2) zasięg 30 jasn. duża; kuźnia (18.5, −2.6, 3.6) zasięg 26 + (18.5, −5.2, 2.6)
  zasięg 14; kosze: brama-wieże (±8.9, −25.6, 16.1), za bramą (±4.4, −21.6, 4.3), przed bramą (±10.8, −31.8, 4.9),
  przy namiocie (±5.0, −0.7, 3.9), na podeście bębnów (−16.2, −5.9, 6.5) — zasięg 22.
- PointLight ciepły #FFA857 słaby (zasięg 10): wejścia jurt (−26.8, 9.0, 1.6), (27.5, 8.8, 1.6), (−24.2, −13.1, 1.6),
  namiot wodza (0, 5.9, 1.6).
- Dym (ParticleEmitter, szary #8E868C, wolny, lekki wiatr w +X): jurty (−21.5, 12.0, 8.2), (21.8, 11.5, 8.4),
  (−19.0, −15.5, 7.8); namiot wodza (0, 15.5, 17.0); komin kuźni (18.5, −2.5, 12.6). Para nad korytem (13.3, −8.1, 0.9),
  jasna, mała. Dym jest tylko w renderze (nie ma go w GLB).
- Ogień w koszach/ognisku: w GLB są stożki Neon; w grze można dodać Fire/ParticleEmitter w tych samych miejscach.

## Kolizje (dla programisty / teren-kompozytora)
- Grunt: popiół z pęknięciami (teren Basalt/Ground ciemnoszary #54535A, jaśniejsze łaty popiołu #7A7678, kilka
  świecących szczelin poza obozem). Pęknięcia, drzewa i wulkan w renderze to tylko tło.
- Proste pudełka: palisada jako łańcuch pudełek po elipsie (grubość 2, wys. 9), wieże bramy 5×5×15 (x ±7.9),
  namiot wodza walec r 9 wys. 10, jurty walce r 5 wys. 7, podest bębnów 11×9×3.5 (−19, −2.5) ze schodami od +X,
  palenisko kuźni 5.6×4.2×2.4 (18.5, −2.5). Sztandary, dym, kolce, broń na stojakach — bez kolizji.
- Patrole orków: ścieżka brama → ognisko → namiot (oś x = 0), pętla wewnątrz palisady w odległości ~6 od pali.

## docs (PROGRESS / SESJE)
- 2026-12-17 swiat R06: Obóz Popielnych Orków v01 (Blender, 19 965 trójkątów, 70×60 studów), czeka na krytyka i kartę;
  montaż `zespol/swiat/R06/oboz-orkow/v01_montaz.png`.
