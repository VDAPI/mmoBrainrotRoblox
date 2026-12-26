# Wpisy: postac.ikony-r24 v1

## docs/DECYZJE.md
- 2026-12-26 (kafelki R24): 26 nowych kafelków na `ui_shop_12.png` (pola 731–756): 14 strojów z nagród, 8 wierzchowców, 4 zwierzaki, wszystkie jako
  `<id>_b`. Pola 757–762 zarezerwowane w `ui_art.json` (`"h": ""`): `mountskin_drake_obsidian`, `mountskin_drake_rider`, `mountskin_s1_frost`,
  `mountskin_shade`, `pet_s1_snowfox`, `pet_frog`. Następne nowe od 763. Arkusz nadal bez id, nowego arkusza nie trzeba.
- Zarezerwowane id dopisać do `UiArt.REDRAWN` dopiero razem z obrazem: bez obrazu, a z wgranym arkuszem kafelek byłby pusty.
- Alfa, Tropiciel i Wilcza Noc nigdy nie miały obrazu: do wgrania arkusza pokazują strój, z którego są wycięte (`UiArt.STAND_IN`).
- Gladiator, Kruczy i Kość słoniowa: kafelek z przodu, jak inne wierzchowce (`ikony_koni.py`; ikony autorów były od tyłu, gladiator ucięty u góry).
  Lisek i ogar: `plansza_lis.py` / `plansza_ogar.py --mode ikona` z obrotem 38 zamiast 68, bo z boku były małe.

## docs/SESJE.md
- Kafelki R24: `tools/postac/okno/render_nagrod.py` (stroje z nagród: mapy z `nagrody.py maps`, kamera i światło `render_postaci.py`), `okno/ikony.py`,
  `art/ui/ui_shop_12.png`, `ui_art.json`, `Data/UiArt`, `Logic/UiArt`. Źródła 512 px i przegląd: `/mnt/project-files/zespol/postac/R24/ikony/`.

## Paczki
- `garderoba/do_importu/K02-kobiece-stroje/obrazy/ui_shop_12.png` (i zip) to stara wersja arkusza: podmienić po dojściu sześciu ostatnich kafelków.
