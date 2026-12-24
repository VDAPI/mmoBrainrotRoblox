# miasto.strzelnica v06: wpisy dla integracji (R25, 2026-12-24)

- Model `v06.glb`: te same 75 siatek, nazwy i kolory co v05 (żadnego koloru nie trzeba zmieniać poza wpisem `beak` z v05,
  jeśli jeszcze nie wszedł). Trójkąty: 21 061 → 22 711 (limit 22 900). Pudło bez zmian: min (-50, -44, -8.9),
  max (52, 40, 66.5).
- Szyja orła osadzona na drzewie: narośl pod spodem i 4 konary (grubość ok. 2,5 studa, z cieńszymi odnogami) z pnia, w siatce
  `strzelnica_drzewo_bark` (`#4A3A2E`), mech na wierzchu w `strzelnica_drzewo_moss`; trzy proste podpory z v05 usunięte.
  Dolne konary wychodzą z pnia na z ok. 18 (pod schodami spiralnymi), górne na z ok. 31 (min. 6 studów nad stopniami).
- Pióra szyi nierówne, dolny rząd krótszy o 25%; skrzydła z wąskich wygiętych piór z piórami barkowymi; tęczówka mniejsza
  (Neon `eye`, promień 1,8 studa) w ciemnym pierścieniu (`falcon_dark`), powieka ścina górę oka; ciemię w `falcon_mid`, dolna
  szyja w `falcon_dark`.
- W `tools/kit/town_models.py` tylko `glb` na `v06.glb` i `label` na v6, potem wygenerować dane. Reszta jak w v05 i v04 niżej.

# miasto.strzelnica v05: wpisy dla integracji (R25, 2026-12-24)

- Model `v05.glb`: te same 75 siatek i te same nazwy co v04 (żadnej nowej, żadna nie znikła; nazwa siatki = nazwa obiektu).
  Trójkąty: 19 967 → 21 061 (+5,5%). Pudło: min (-50, -44, -8.9), max (52, 40, 66.5); v04 miało max z = 69.0
  (stercząca korona piór; teraz najwyższe są liście).
- **Kolor do zmiany**: `strzelnica_sokol_beak` `#2F2B28` → `#C9A35A` (jasny róg). Reszta kolorów bez zmian. Źrenice, nozdrza,
  ciemna maska wokół oka i linia dzioba są teraz w `strzelnica_sokol_carved_dark` (`#2A1E16`), nie w `beak`.
- Głowa orła: w tym samym miejscu, obrócona z -140° na -124° i pochylona o 13° ku bramie; od bramy z poroża widać dziób i oko
  w trzech czwartych. Skrzydła obrócone razem z głową, lotki ostrzej zakończone.
- Tarcza przy (-36, -3, -3): **stoi na trójnogu, nie wisi**. Oś obrotu z v04 (z = 4.1) nieaktualna, nie huśtać jej.
  Wysokość ok. 6 studów nad strzelnicą, obrys nóg x ±1.9, y od -0.75 do +3 od punktu.
- Naprawione normalne (były do środka): sylwetki dzika, jelenia i wilka na Torze Łowieckim, granatowe chorągwie na podeście,
  proporce na wieży i baszcie.
- W `tools/kit/town_models.py` zmienić tylko `glb` na `v05.glb` i `label` na v5, potem wygenerować dane. Światła, NPC, kolizje,
  poziomy, `sign`, `arrive`, `core` jak w v04 (opis niżej).

# miasto.strzelnica v04: wpisy dla integracji (dyrektor-tech)

- Model `v04.glb`: 75 siatek, każda z jednym materiałem i kolorem, nazwa `strzelnica_<strefa>_<kolor>__<MateriałRoblox>`
  (strefy: `drzewo`, `sokol`, `taras`, `plac`, `teren`, nowa `tor` = Tor Łowiecki; np. `strzelnica_teren_grass__Grass`,
  `strzelnica_plac_glow__Neon`, `strzelnica_taras_cobble__Cobblestone`). Razem 19 967 trójkątów (limit 20 000). Skala 1 = 1 stud; wejście (brama z poroży)
  w kierunku Roblox +Z (Blender -Y). Proponowany środek w mieście: (250, 60) z karty.
- Poziomy (study Blendera, z = wysokość): plac kupca z bramą z = 0 (x od -11.5 do 42, y od -30 do 2); strzelnica
  (tarcze, linia strzału, stojak z łukami, wieża) z = -3 (x od -40 do -11.5, y od -24 do 19); taras z drzewem z = 7.
  Mur oporowy między placem a strzelnicą wzdłuż x = -11.5 (y od -24 do 2), schodki w dół przy y od -21 do -17.
  v04: południowa krawędź placu (y = -30, x od -11.5 do 24) to murek oporowy, grunt pod nim z ≈ -4.6; pod bramą
  schody w dół (x od -3.4 do 3.4, y od -30.4 do -36.1). Wschodnia krawędź (x > 42) opada skalistą skarpą o ok. 5.
  Tor Łowiecki: deskowe sylwetki (dzik, jeleń, wilk) na zachodnim zboczu x ≈ -46, y = -19 / -7 / 5; tarcza
  na strzelnicy przy (-36, -3, -3) (od v05 na trójnogu, patrz wyżej).
- Teren działki jest w modelu (`strzelnica_teren_*`, 104 × 84 studów, x od -50 do 54, y od -44 do 40): opada na
  południe i zachód do ok. -5…-8, za tarasem wznosi się do ok. +16. Teren miasta wokół powinien dochodzić do krawędzi
  tej siatki na jej wysokości (albo siatkę wyłączyć i odtworzyć zbocze Terrain'em, poziomy jak wyżej).
- Światła (≤ 6 PointLight, kolor 255,186,110, przez LightBudget), pozycje w studach Blendera (x, y, z → Roblox x, z, -y):
  brama (±4.6, -27.3, 8.4), lada (20.2, -7.7, 4.2), stopa schodów tarasu (-9.1, -9.7, 3.1), linia strzału
  (-19.9, -16.5, 0.1), schody spiralne (13.9, 8.8, 29.7). Pozostałe latarnie świecą tylko Neonem.
- Kolizja z klocków gry: plac (z = 0) i strzelnica (z = -3) jak wyżej + mur oporowy i schodki między nimi; taras
  (blok 53 × 24, wys. 7, front y = 2, po lewej sięga do z = -3) + schody tarasu; pień (cylinder r≈4, od z = 7, h 45);
  schody spiralne (+7); platforma 16-kąt r 12 na wys. 35.4; mur 4 grubości wzdłuż y = 15.5 (wys. 10.5–14.5) i baszta
  r≈4.2, wys. 21 przy (33.8, 15.1) na tarasie; kładka i wieża (pomost wieży na wys. 30); zbocza z siatki `teren`
  (albo CanCollide na siatce terenu, jeśli w grze nie ma Terrain); v04: murek południowy i schody pod bramą jak wyżej;
  reszta (w tym `tor`) CanCollide=false.
- NPC `vendor_hunter` za ladą: ok. (25, -3.0, 0) w studach Blendera, twarzą do -Y.
