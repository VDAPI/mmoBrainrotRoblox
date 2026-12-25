# postac.slady_ladowanie v1: wpisy do plików wspólnych

## docs/DECYZJE.md
- Tekstura efektu (Beam, Trail, ParticleEmitter) pokazuje się dopiero po załadowaniu: `client/Vfx/TextureLoad`. Własne instancje
  klienta: `hold` (LocalTransparencyModifier). Efekty zakładane przez serwer: tag `VfxTextures.TAG` i `watch` (Enabled), bo kamera
  Robloxa pisze LocalTransparencyModifier na postaci. Jedno ładowanie na obraz i sesję, przy błędzie 3 ponowienia, potem ukryte.
- Ślad Zorzy: tekstura `aurora` zamiast `auroraCurtain`, kolory kryjące zamiast świecących.

## docs/PROGRESS.md (nieobejrzane w Play)
- Brak kwadratów przy pierwszym założeniu śladu, aury, efektu broni i przy pierwszym awansie w nowej sesji.
- Ślad Zorzy: jasny brzeg na dole (`TOP_END` w `Vfx/TrailFx`).

## docs/JAK-DODAC.md
- Nowa tekstura efektu: na kliencie przez `Vfx/Textures` (albo `TextureLoad.hold` po ustawieniu `Texture`); instancja budowana na
  serwerze i noszona przez postać dostaje tag `VfxTextures.TAG`, a kod włączający ją pyta `TextureLoad.held`.
