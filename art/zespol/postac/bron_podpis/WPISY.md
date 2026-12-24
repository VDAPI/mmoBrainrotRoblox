# Wpisy: podpisy efektów broni (`postac.bron_podpis` v4)

Sześć efektów: Święta Broń, Cierń Vaela: Grot, Lodowe Ostrze, Lodowcowe Ostrze, Ostrze Gladiatora, Zamarznięta Broń.
Pliki do wgrania są w `v4/`; `v3/`, `v2/` i pliki v1 obok zostają tylko do porównania (**nie wgrywać**).

## Wgranie (właściciel, Studio w trybie Edit)
1. Import 3D (zwykły model, bez rigu) z `v4/`: `wfx_grot.glb`, `wfx_sople.glb`, `wfx_piora.glb`, `wfx_lodowiec.glb`,
   `wfx_gladiator.glb`, `wfx_platek.glb`. Tekstury są w plikach; `*_color.png` to kopie.
2. Cała treść `tools/studio/import_weapon_fx.luau` do paska poleceń, Enter. Ma napisać „made 20 weapon signature models". Zapisać miejsce.
3. Ikony `v4/weapon_*.png` (6) do folderu właściciela `tylko_2d/kosmetyki`, potem `import_ui.py --only kosmetyki` i wgranie atlasu `shop`.
4. Tekstura `art/vfx/mist.png` (mgła Lodowego Ostrza): wgrać jak pozostałe tekstury efektów, id wpisać w `Data/VfxTextures.mist`.
   Do tego czasu mgłę rysuje `dust` (miękkie krążki).

Bez modeli w `ReplicatedStorage.Assets.CosmeticWeapons` gra i garderoba rysują stary wygląd (`CosmeticStyles.before`), osobno dla każdego efektu.

## docs/DECYZJE.md
- 2026-12-23 postac.bron_podpis: efekt broni może mieć podpis z brył (`Data/WeaponFx`), poruszany jedną funkcją
  (`Logic/WeaponFxMotion`) w grze, garderobie i na renderach. Grot = trzy odłamki co 2,6 s pękają i się zatrzaskują; Lodowe
  Ostrze = grzebień kryształów na ostrzu; Święta Broń = para skrzydeł przy jelcu; Lodowcowe = bryły zamykające broń w kliny
  z jedną ciągłą szczeliną: biały rdzeń, niebieski brzeg, u góry zwężony w ostrze; Gladiator = pojedynek dwóch brązowych półksiężyców,
  które nigdy nie domykają się w koło, z jasnym odblaskiem na wewnętrznym łuku i błyskiem 0,12 s w uderzeniu; Zamarznięta = dwuwarstwowa śnieżynka, z której przy zatrzasku strzela pierścień szronu.
- Blask broni może mieć rozgrzany brzeg (`Glow.edge`, `WeaponFx.EDGE`): druga, nieprzezroczysta kopia Neon, cieńsza i szersza
  od broni, z której widać tylko obwódkę (Święta złota, Gladiator, Lodowcowe i Zamarznięta prawie białe). Rzeźba broni zostaje widoczna.
- Limit 15 części Neon na efekt liczy też kopie broni (`WeaponFx.MAX_NEON`, test).
- Smugę zamachu pod podpisem rysuje klient łukami Bezier przez poprzednie miejsca broni (`WeaponFxMotion.arc`), nie Trail:
  przy każdej liczbie klatek jest okrągła. Ma 0,5 studa przy czubku i nie zasłania hełmu; z `trim` kończy się
  zwężona do zera tam, gdzie broń zawróciła (wszystkie sześć od v4); słabe urządzenia rysują tylko ją.
- Kawałki odpadające (`loose`) lecą w świecie, nie za ręką.

## docs/MAPA-KODU.md (przy `Data/CosmeticStyles`)
- podpisy broni: `Data/WeaponFx`, `Logic/WeaponFxMotion`, `Util/WeaponFxLook`, `CosmeticFxController`; rendery `tools/postac/bron`.

## docs/PROGRESS.md
- Podpisy broni (6 efektów) czekają na import sześciu GLB i tekstury `mist`; w Studio niesprawdzone (wielkość na prawdziwych
  modelach broni, obwódka `edge` na prawdziwych siatkach, bloom, telefon, kolejność klatek łuków zamachu).

## Już zmienione poza plikami rzeczy
- `tools/balance_reasons.luau`: jedna linia `Data/WeaponFx` na liście „wygląd" (bez niej pada test Balance ledger).
- `tools/postac/aury/tlo.py`: `main()` tylko przy uruchomieniu, żeby dało się go zaimportować.
- `src/shared/Data/VfxTextures.luau`, `art/vfx/manifest.json`, `tools/vfx/make_textures.py`: tekstura `mist`.
