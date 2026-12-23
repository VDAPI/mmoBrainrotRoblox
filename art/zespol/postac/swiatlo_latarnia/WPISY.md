# Wpisy: Latarnia Przewodnika (`light_latarnia`, postac.swiatlo_latarnia v5)

Nic z tego nie jest jeszcze w plikach wspólnych; dane światła leżą na gałęzi `zespol/postac/swiatla-v1`.

## Import (operator-studio)
- `v5_swiatlo_latarnia.glb` → Model `ReplicatedStorage.Assets.CosmeticLights.light_latarnia`, ze znacznikami
  `light_latarnia__ref` / `__up` / `__fwd` (zostają, najlepiej Transparency 1). `__ref` stoi w haku (góra kółka).
- Części i materiały:

| MeshPart | Material | Color | Uwagi |
|---|---|---|---|
| `latarnia_kuta` | Metal + SurfaceAppearance | biały | ColorMap `v5_atlas.png`, NormalMap `v5_normal.png`, MetalnessMap `v5_metal.png`, RoughnessMap `v5_rough.png` (512) |
| `latarnia_szyby` | Glass | #FFB35C | Transparency 0,6, Reflectance 0; jedna szyba pęknięta (tył), wypadł kawałek |
| `latarnia_zar` | Neon | #D2742A | Transparency 0 (Glass nie pokazuje za sobą części półprzezroczystych) |
| `latarnia_blask` | Neon | #F2A04A | Transparency 0 |
| `plomien_glow` | Neon | #FFE2A0 | „glow”: gaśnie i wraca z rytmem |

- `DoubleSided` zostaje wyłączone we wszystkich: `zar` i `blask` patrzą do środka i widać je tylko przez szybę naprzeciw.

## `Data/CosmeticLights.light_latarnia` (programista)
- `at = { -2.2, 2.45, 1.2 }` zamiast `{ -1.75, 2.9, 1.3 }`, `yaw = -15`. Na szkicowym miejscu latarnia wisiała nad kapeluszem
  Wędrowca i zlewała się z głową. Rendery v5 pokazują nowe miejsce.
- Odstępy v5 od 19 strojów (`v5_pomiary.json`, pełne kołysanie, `follow` 0,9, `tilt` 24): w spoczynku najmniej 0,31 (Pielgrzym),
  0,34 (Uczeń Akademii), 0,39 (Tropiciel); w biegu w przód najmniej 1,15. Pomiar jest ostrzejszy niż w v4 (liczy też
  wystające czubki stroju), dlatego Pielgrzym ma 0,31, a nie 0,40; ten sam pomiar daje v4 0,30.
- **Do poprawy w ruchu:** gdy gracz biegnie bokiem w lewo, nie obracając się (blokada kamery), `follow` 0,9 wpycha latarnię w
  bark: dotyka Pielgrzyma, Ucznia i Tropiciela, a Wydmowy Biegacz (0,03) i Wędrowiec (0,07) są na styk. Propozycja: przesunięcie
  w stronę ciała ograniczyć do 0,25 studa i pochył do 12 st.; wtedy nic nie dotyka (Pielgrzym 0,08, Tropiciel 0,17, Uczeń 0,15,
  Wydmowy Biegacz 0,42). Bieg w przód zostaje bez zmian.
- PointLight stoi teraz w haku, nad daszkiem. Lepiej w płomieniu: `{ 0, -0.59, 0 }` od haka (np. w `Attachment` pod środkiem
  bryły; `LightLook.glow` szuka PointLight tylko wśród dzieci środka, więc musi zajrzeć też do Attachment).
- To samo dotyczy iskier (`layersOn`): powinny wylatywać spod płomienia, nie z haka.
- Propozycja (jeśli `halos` zostaje w danych): `{ texture = "glow", size = 1.6, color = "#FFB35C", alpha = 0.55, toward = -0.4,
  flare = 0.5 }`, środek też przy płomieniu. Na renderach jej nie ma.

## Odbudowa
- `bpy-python -I build.py --variant v5 --out KATALOG`, potem `views.py --glb … --ver v5 --outfit STRÓJ.glb --tools
  tools/postac/swiatla` (narzędzia z `swiatla-v1`). Warianty v1a i v1b budują się tym samym skryptem.
