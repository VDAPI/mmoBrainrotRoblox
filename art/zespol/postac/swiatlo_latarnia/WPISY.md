# Wpisy: Latarnia Przewodnika (`light_latarnia`, postac.swiatlo_latarnia v4)

Nic z tego nie jest jeszcze w plikach wspólnych; dane światła leżą na gałęzi `zespol/postac/swiatla-v1`.

## Import (operator-studio)
- `v4_swiatlo_latarnia.glb` → Model `ReplicatedStorage.Assets.CosmeticLights.light_latarnia`, ze znacznikami
  `light_latarnia__ref` / `__up` / `__fwd` (zostają, najlepiej Transparency 1). `__ref` stoi w haku (góra kółka).
- Części i materiały:

| MeshPart | Material | Color | Uwagi |
|---|---|---|---|
| `latarnia_kuta` | Metal + SurfaceAppearance | biały | ColorMap `v4_atlas.png`, NormalMap `v4_normal.png`, MetalnessMap `v4_metal.png`, RoughnessMap `v4_rough.png` (512) |
| `latarnia_szyby` | Glass | #FFB35C | Transparency 0,6, Reflectance 0; jedna szyba pęknięta (tył), wypadł kawałek |
| `latarnia_zar` | Neon | #D2742A | Transparency 0 (Glass nie pokazuje za sobą części półprzezroczystych) |
| `latarnia_blask` | Neon | #F2A04A | Transparency 0 |
| `plomien_glow` | Neon | #FFE2A0 | „glow”: gaśnie i wraca z rytmem |

- `DoubleSided` zostaje wyłączone we wszystkich: `zar` i `blask` patrzą do środka i widać je tylko przez szybę naprzeciw.

## `Data/CosmeticLights.light_latarnia` (programista)
- `at = { -2.2, 2.45, 1.2 }` zamiast `{ -1.75, 2.9, 1.3 }`, `yaw = -15`. Na szkicowym miejscu latarnia wisiała nad kapeluszem
  Wędrowca, z kamery zlewała się z głową, a do Pielgrzyma było tylko 0,09 studa. Na nowym najbliżej jest 0,40 (Pielgrzym).
  Rendery v4 pokazują nowe miejsce.
- PointLight stoi teraz w haku, nad daszkiem. Lepiej w płomieniu: `{ 0, -0.59, 0 }` od haka (np. w `Attachment` pod środkiem
  bryły; `LightLook.glow` szuka PointLight tylko wśród dzieci środka, więc musi zajrzeć też do Attachment).
- To samo dotyczy iskier (`layersOn`): powinny wylatywać spod płomienia, nie z haka.
- Propozycja (jeśli `halos` zostaje w danych): `{ texture = "glow", size = 1.6, color = "#FFB35C", alpha = 0.55, toward = -0.4,
  flare = 0.5 }`, środek też przy płomieniu. Na renderach jej nie ma.

## Odbudowa
- `bpy-python -I build.py --variant v4 --out KATALOG`, potem `views.py --glb … --ver v4 --outfit STRÓJ.glb --tools
  tools/postac/swiatla` (narzędzia z `swiatla-v1`). Warianty v1a i v1b budują się tym samym skryptem.
