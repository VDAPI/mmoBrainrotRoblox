# Wpisy: Srebrny Nów (`light_now`, postac.swiatlo_now v4)

Nic z tego nie jest jeszcze w plikach wspólnych; dane świateł leżą na gałęzi `zespol/postac/swiatla-v1`. Nie wymaga zmian w kodzie:
`LightLook`, `LightMotion` i `PreviewFx` z tej gałęzi wystarczą. Cena: do pytania właściciela.

## 1. Import (operator-studio)
`v4_light_now.glb` przez Import 3D do `workspace`, zaznaczyć wczytany model i wykonać w pasku poleceń. Skrypt robi dwa modele
`Assets.CosmeticLights.light_now_*` ze znacznikami i ustawia Neon (import tego nie robi):

```lua
local src = game.Selection:Get()[1]
local assets = game.ReplicatedStorage.Assets
local dir = assets:FindFirstChild("CosmeticLights") or Instance.new("Folder")
dir.Name = "CosmeticLights"
dir.Parent = assets
local all = src:GetDescendants()
for _, name in { "light_now_ksiezyc", "light_now_dzwonki" } do
	local old = dir:FindFirstChild(name)
	if old then old:Destroy() end
	local m = Instance.new("Model")
	for _, p in all do
		if p:IsA("BasePart") and string.sub(p.Name, 1, #name) == name then
			p.Parent = m
			p.Anchored = true
			local neon = if string.find(p.Name, "glow") then "#EEF3FF"
				elseif string.find(p.Name, "rabek_cien") then "#7F8DB4"
				elseif string.find(p.Name, "rabek") then "#BCCDF4"
				else nil
			if neon then
				for _, c in p:GetChildren() do if c:IsA("SurfaceAppearance") then c:Destroy() end end
				p.TextureID = ""
				p.Material = Enum.Material.Neon
				p.Color = Color3.fromHex(neon)
				p.Transparency = if string.find(p.Name, "poswiata") then 0.5 else 0 -- the soft edge of the flash
			end
		end
	end
	m.Name = name
	m.Parent = dir
	print(name, #m:GetChildren()) -- ksiezyc 8, dzwonki 4 (z 3 znacznikami)
end
```

- `..._srebro` i `..._mosiadz`: `SurfaceAppearance` ze wspólnymi mapami 512: `v4_atlas.png`, `v4_normal.png`, `v4_metal.png`,
  `v4_rough.png`. `DoubleSided` wyłączone wszędzie.
- Wszystkie znaczniki `__ref` leżą w jednym punkcie modelu: w haku dzwonków na dolnej krawędzi krótszego rogu. Nie przesuwać.

## 2. `src/shared/Data/CosmeticLights.luau`
W tabeli `LIGHTS`:

```lua
	-- The Silver Crescent (postac.swiatlo_now): an old scratched moon behind the back, its horns round the shoulders. Both
	-- pieces are on the same point (the hook the bells hang from), so they never part. The streak of light (the `glow`
	-- meshes) lies hidden inside the silver and comes out of it when it swells in the beat, once in five seconds.
	light_now = {
		pieces = {
			{
				model = "light_now_ksiezyc",
				flame = { 1.6, 0.8, 1.6 }, -- behind the moon's middle: it lights the silver and the wearer's back
				motion = {
					kind = "hover",
					at = { -1.62, 0.24, 2.56 },
					period = 7,
					sway = 4,
					bob = 0.1,
					bobPeriod = 4.6,
					follow = 0.25,
					tilt = 3,
					inward = 0.08,
					inwardTilt = 1,
					beat = { every = 5, hold = 1.1, glow = 1 },
				},
			},
			{
				model = "light_now_dzwonki",
				motion = {
					kind = "swing",
					at = { -1.62, 0.24, 2.56 },
					period = 2.3,
					angle = 9,
					bob = 0.1,
					bobPeriod = 4.6,
					follow = 0.25,
					tilt = 14,
					inward = 0.08,
					inwardTilt = 4,
				},
			},
		},
		light = { brightness = 1, range = 9, color = 1, on = 1 },
	},
```

`at`, `bob`, `bobPeriod`, `follow`, `inward` księżyca i dzwonków muszą być równe. `inward` i `inwardTilt` są już w `LightMotion` na gałęzi świateł
(c955b1bfa): przy ruchu tyłem nie wpychają księżyca w strój.

## 3. `src/shared/Data/Cosmetics.luau` (pod `light_latarnia`)
```lua
add("light_now", "light", 0, "✽", "#E0E4EC", { hidden = true, color2 = "#BCCDF4" })
```

## 4. `Localization`
- pl: `["cosmetic.light_now"] = "Srebrny Nów",`
- en: `["cosmetic.light_now"] = "Silver Crescent",`

Definitions, Config, liczby balansu: brak zmian.

## Odtworzenie (`NOW_TOOLS` = `tools/postac/swiatla` z gałęzi `zespol/postac/swiatla-v1`)
`python -I build.py v4 KATALOG v4`; `python -I render.py widoki|postac|kamera|rytm|garderoba v4 KATALOG/v4_light_now.glb OUT.png STRÓJ.glb …`;
odstępy: `pozy_strojow.py KATALOG STRÓJ.glb …`, potem `render.py odstepy v4 GLB OUT.json KATALOG/*.npz`. Liczby kształtu i ruchu: `dane.py`
(zgodność z grą sprawdza `ruch.luau`), atlas: `farba.py`. Wersje v1–v3 są w historii gałęzi (4b7a5625e).
