# postac.swiatlo_swiece v4: wpisy do plików wspólnych

Id kosmetyku `light_swiece` (konwencja z gałęzi `zespol/postac/swiatla-v1`; w DODATKI.md §4 rzecz ma nazwę `light_candles`).
Wpis z v2 sprawdzony na kopii tej gałęzi (99f523298): StyLua i testy `cosmetic`, `light`, `locali` przechodzą; v4 zmienia w nim tylko
miejsca świec i `follow`, teraz osobny dla każdej świecy (testów nie powtarzano). Cena: do pytania właściciela.

## 1. Import (operator-studio)
`v4_light_swiece.glb` przez Import 3D do `workspace`, zaznaczyć wczytany model i wykonać w pasku poleceń Studio. Skrypt robi pięć modeli
`Assets.CosmeticLights.light_swiece_1..5` i ustawia płomieniom Neon (import tego nie robi):

```lua
local src = game.Selection:Get()[1]
local assets = game.ReplicatedStorage.Assets
local dir = assets:FindFirstChild("CosmeticLights") or Instance.new("Folder")
dir.Name = "CosmeticLights"
dir.Parent = assets
local all = src:GetDescendants()
for i = 1, 5 do
	local name = "light_swiece_" .. i
	local old = dir:FindFirstChild(name)
	if old then old:Destroy() end
	local m = Instance.new("Model")
	for _, p in all do
		if p:IsA("BasePart") and string.sub(p.Name, 1, #name) == name then
			p.Parent = m
			p.Anchored = true
			if string.find(p.Name, "glow") then
				for _, c in p:GetChildren() do if c:IsA("SurfaceAppearance") then c:Destroy() end end
				p.TextureID = ""
				p.Material = Enum.Material.Neon
				p.Color = Color3.fromHex("#FFC070")
				p.Transparency = 0
			end
		end
	end
	m.Name = name
	m.Parent = dir
	print(name, #m:GetChildren()) -- 5: wosk, płomień, 3 znaczniki
end
```

Płomień z jasnym dołem (próba, bez dodatkowej części): płomień ma już w atlasie namalowane przejście. Na jednej świecy w Studio
pominąć w skrypcie tylko linię `p.TextureID = ""`. Jeśli Neon pokazuje teksturę i dalej świeci w nocy, zostawić tak wszystkie pięć;
jeśli nie, zostaje jednolity #FFC070 (tak są zrobione rendery, poza
ostatnim rzędem `v4_widoki.png`).

## 2. `src/shared/Data/CosmeticLights.luau`
Nad `local LIGHTS`:

```lua
-- One of the five candles: they rise and sink one after another, and once in six seconds a gust runs along the row and
-- lays the flames down in turn (the glowing meshes of the model shrink with the beat).
local function candle(i: number, at: { number }, follow: number): Piece
	return {
		model = `light_swiece_{i + 1}`,
		motion = {
			kind = "hover",
			at = at,
			period = 5.2,
			phase = -0.17 * i,
			sway = 3,
			bob = 0.12,
			bobPeriod = 3.6,
			follow = follow,
			tilt = 12,
			beat = { every = 0.5, of = 12, turn = i, hold = 0.48, glow = -0.9 },
		},
	}
end
```

W tabeli `LIGHTS`:

```lua
	-- The Wreath of Candles (postac.swiatlo_swiece): five candles in an arc from shoulder to shoulder over the head.
	light_swiece = {
		pieces = {
			candle(0, { -2.2, 1.03, 1.5 }, 0.4),
			candle(1, { -1.9, 3.14, 1.35 }, 0.25),
			candle(2, { 0.03, 4.07, 0.4 }, 0.15),
			candle(3, { 1.9, 3.16, 1.35 }, 0.25),
			candle(4, { 2.15, 1.01, 1.4 }, 0.4),
		},
		layers = CosmeticStyles.style({
			layers = {
				{
					at = "core",
					texture = "spark",
					rate = 0.5,
					life = { 0.6, 0.9 },
					speed = 0.3,
					dir = "down",
					spread = 10,
					size = { 0.12, 0 },
					rise = -3,
					color = 2,
				},
			} :: { any },
		}).layers,
		layersOn = 3,
		light = { brightness = 1.4, range = 10, color = 1, on = 3 },
	},
```

Podmuch: `every 0.5 / of 12` = co 6 s przygasają po kolei świece 1–5, potem 3,5 s spokoju. Falowanie: `phase` co 0,17 okresu.
`LightLook.glow` zmniejsza płomień wokół jego środka (nie pochyla go).

## 3. `src/shared/Data/Cosmetics.luau` (pod `light_latarnia`)
```lua
add("light_swiece", "light", 0, "✽", "#FFC878", { hidden = true, color2 = "#E6D8B8" })
```

## 4. `Localization`
- pl: `["cosmetic.light_swiece"] = "Wieniec Świec",`
- en: `["cosmetic.light_swiece"] = "Wreath of Candles",`

Definitions, Config, liczby balansu: brak zmian.

## Odtworzenie
`python -I build.py b OUT v4`, `python -I render.py widoki|postac|kamera|rytm|bieg|zaslona|odstepy OUT/v4_light_swiece.glb …`,
`python3 wpis.py OUT/v4_pomiary.json` (wpis z punktu 2). Liczby świec i łuku: `dane.py`; atlas: `farba.py`.
