# Wpisy: Srebrny Nów (`light_now`, postac.swiatlo_now v3)

Nic z tego nie jest jeszcze w plikach wspólnych; dane świateł leżą na gałęzi `zespol/postac/swiatla-v1`. Nie wymaga zmian w kodzie:
`LightLook`, `LightMotion` i `PreviewFx` z tej gałęzi wystarczą. Cena: do pytania właściciela.

## 1. Import (operator-studio)
`v3_light_now.glb` przez Import 3D do `workspace`, zaznaczyć wczytany model i wykonać w pasku poleceń. Skrypt robi pięć modeli
`Assets.CosmeticLights.light_now_*` ze znacznikami i ustawia Neon (import tego nie robi):

```lua
local src = game.Selection:Get()[1]
local assets = game.ReplicatedStorage.Assets
local dir = assets:FindFirstChild("CosmeticLights") or Instance.new("Folder")
dir.Name = "CosmeticLights"
dir.Parent = assets
local all = src:GetDescendants()
for _, name in { "light_now_ksiezyc", "light_now_blask2", "light_now_blask3", "light_now_blask4", "light_now_dzwonki" } do
	local old = dir:FindFirstChild(name)
	if old then old:Destroy() end
	local m = Instance.new("Model")
	for _, p in all do
		if p:IsA("BasePart") and string.sub(p.Name, 1, #name) == name then
			p.Parent = m
			p.Anchored = true
			local neon = if string.find(p.Name, "glow") then "#FFFFFF" elseif string.find(p.Name, "rabek") then "#BCCDF4" else nil
			if neon then
				for _, c in p:GetChildren() do if c:IsA("SurfaceAppearance") then c:Destroy() end end
				p.TextureID = ""
				p.Material = Enum.Material.Neon
				p.Color = Color3.fromHex(neon)
			end
		end
	end
	m.Name = name
	m.Parent = dir
	print(name, #m:GetChildren()) -- ksiezyc 6, blask 4, dzwonki 4 (z 3 znacznikami)
end
```

- `..._srebro` i `..._mosiadz`: `SurfaceAppearance` ze wspólnymi mapami 512: `v3_atlas.png`, `v3_normal.png`, `v3_metal.png`,
  `v3_rough.png`. `DoubleSided` wyłączone wszędzie.
- Wszystkie znaczniki `__ref` leżą w jednym punkcie modelu: w haku dzwonków na dolnej krawędzi krótszego rogu. Nie przesuwać.

## 2. `src/shared/Data/CosmeticLights.luau`
Nad `local LIGHTS`:

```lua
-- The Silver Crescent: every piece is on the same point (the hook the bells hang from), so the moon, its glints and the
-- bells never part. The glints (the `glow` meshes) lie hidden inside the silver and come out of it when they swell in
-- their beat: one after another from horn to horn, once in six seconds.
local MOON_AT = { -1.62, 0.24, 2.31 }
local function crescent(model: string, turn: number): Piece
	return {
		model = model,
		flame = { 1.6, 0.8, 1.6 }, -- behind the moon's middle: it lights the silver and the wearer's back
		motion = {
			kind = "hover",
			at = MOON_AT,
			period = 7,
			sway = 4,
			bob = 0.1,
			bobPeriod = 4.6,
			follow = 0.25,
			tilt = 3,
			beat = { every = 0.6, of = 10, turn = turn, hold = 0.56, glow = 1 },
		},
	}
end
```

W tabeli `LIGHTS`:

```lua
	-- The Silver Crescent (postac.swiatlo_now): an old scratched moon behind the back, its horns round the shoulders.
	light_now = {
		pieces = {
			crescent("light_now_ksiezyc", 0),
			crescent("light_now_blask2", 1),
			crescent("light_now_blask3", 2),
			crescent("light_now_blask4", 3),
			{
				model = "light_now_dzwonki",
				motion = {
					kind = "swing",
					at = MOON_AT,
					period = 2.3,
					angle = 9,
					bob = 0.1,
					bobPeriod = 4.6,
					follow = 0.25,
					tilt = 14,
				},
			},
		},
		light = { brightness = 1, range = 9, color = 1, on = 1 },
	},
```

`at`, `bob`, `bobPeriod`, `follow` księżyca i dzwonków muszą być równe. `follow` nie powiększać: przesunięcie działa też w bok i do tyłu,
w stronę ciała.

## 3. `src/shared/Data/Cosmetics.luau` (pod `light_latarnia`)
```lua
add("light_now", "light", 0, "✽", "#D8E0F8", { hidden = true, color2 = "#BCCDF4" })
```

## 4. `Localization`
- pl: `["cosmetic.light_now"] = "Srebrny Nów",`
- en: `["cosmetic.light_now"] = "Silver Crescent",`

Definitions, Config, liczby balansu: brak zmian.

## Odtworzenie (`NOW_TOOLS` = `tools/postac/swiatla` z gałęzi `zespol/postac/swiatla-v1`)
`python -I build.py v3 KATALOG v3`; `python -I render.py widoki|postac|kamera|rytm|garderoba v3 KATALOG/v3_light_now.glb OUT.png STRÓJ.glb …`;
odstępy: `pozy_strojow.py KATALOG STRÓJ.glb …`, potem `render.py odstepy v3 GLB OUT.json KATALOG/*.npz`. Liczby kształtu i ruchu: `dane.py`
(zgodność z grą sprawdza `ruch.luau`), atlas: `farba.py`. Warianty `a` i `b` budują się tym samym skryptem (kształt i ruch z v1,
malowanie i przekrój z v3).
