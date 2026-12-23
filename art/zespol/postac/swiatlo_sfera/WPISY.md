# postac.swiatlo_sfera v3: wpisy do plików wspólnych

Id w grze `light_sfera` (w DODATKI.md §4 rzecz ma nazwę `light_sphere`). Kontrakt: gałąź `zespol/postac/swiatla-v1`. Cena: do pytania właściciela.

## 0. Czy ruch osobnych pierścieni jest obsługiwany
**Tak, bez zmiany kodu.** Każdy pierścień jest osobną bryłą w tym samym miejscu, z ruchem `hover`. `sway` = 180 daje pełny obrót
wokół własnej poziomej osi (`yaw`) i miękkie zatrzymanie na końcu wahnięcia. Oba końce (+180 i -180) to to samo położenie, a model
jest tak obrócony, że wtedy wszystkie trzy leżą w jednej płaszczyźnie. Okres 10 s, więc spotykają się co 5 s; `phase` 0,19 stawia
to na szczyt błysku (0,6 s po starcie `beat`). Ruch renderów porównany z `Logic/LightMotion` przez Lune: różnica 0 (`ruch.luau`).

Czego `hover` nie umie (nie jest potrzebne w tej wersji):
- stały obrót w jedną stronę: pierścienie po każdym spotkaniu ruszają w drugą stronę;
- oś obrotu inna niż pozioma. Gdyby właściciel chciał obrotu ciągłego: pole `spin = { axis = { x, y, z }, turns = n }` w `Motion`,
  kąt = `360 * n * smooth(u)`, `u` = czas od końca `hold` do następnego `beat`; całkowite `n` samo daje spotkanie.

## 1. Import (operator-studio)
v3 zmienia tylko model i tekstury (dane z §2–§4 są te same co w v2). Model 4 ma teraz trzy części Neon: `glow` (jasne boki promieni),
`cien_glow` (ciemne boki) i `jadro` (ziarno; bez „glow” w nazwie, więc nie rośnie w błysku: promienie wychodzą zza niego).

`v3_light_sfera.glb` przez Import 3D do `workspace`, zaznaczyć wczytany model i wykonać w pasku poleceń. Skrypt robi cztery modele
`Assets.CosmeticLights.light_sfera_1..4`, każdy ze swoim kompletem znaczników, i ustawia Neon:

```lua
local src = game.Selection:Get()[1]
local assets = game.ReplicatedStorage.Assets
local dir = assets:FindFirstChild("CosmeticLights") or Instance.new("Folder")
dir.Name = "CosmeticLights"
dir.Parent = assets
local NEON = { zar = "#F0A850", glow = "#FFD08A", cien_glow = "#D9802B", jadro = "#FFF0CC" }
local all = src:GetDescendants()
for i = 1, 4 do
	local name = "light_sfera_" .. i
	local old = dir:FindFirstChild(name)
	if old then old:Destroy() end
	local m = Instance.new("Model")
	m.Name = name
	for _, p in all do
		if not p:IsA("BasePart") then continue end
		local base = string.gsub(p.Name, "%.%d+$", "")
		local marker = string.match(base, "^light_sfera(__%a+)$")
		if marker or base == name or string.sub(base, 1, #name + 1) == name .. "_" then
			local c = p:Clone()
			c.Name = if marker then name .. marker else base
			c.Anchored = true
			local color = NEON[string.sub(base, #name + 2)]
			if color and not marker then
				for _, x in c:GetChildren() do if x:IsA("SurfaceAppearance") then x:Destroy() end end
				c.TextureID = ""
				c.Material = Enum.Material.Neon
				c.Color = Color3.fromHex(color)
			end
			c.Parent = m
		end
	end
	m.Parent = dir
	print(name, #m:GetChildren()) -- 5, 5, 5, 6
end
```

- Pierścienie `light_sfera_1..3`: Material Metal, kolor biały, SurfaceAppearance: `v3_atlas.png`, `v3_normal.png`, `v3_metal.png`,
  `v3_rough.png` (jeden komplet 512 na wszystkie trzy). `DoubleSided` wyłączone wszędzie.

## 2. `src/shared/Data/CosmeticLights.luau`
Nad `local LIGHTS`:

```lua
-- One of the Star Sphere's rings (or, without `sway`, its seed), all at one place over the right shoulder. A ring turns about
-- its own level axis and stops at both ends of its swing, which are the same plane for all three: they meet every 5 s, at
-- the top of the seed's flare (`phase`). Its numbers come from art/zespol/postac/swiatlo_sfera/dane.py with the model.
local function sphere(i: number, yaw: number, sway: number): Piece
	return {
		model = `light_sfera_{i}`,
		motion = {
			kind = "hover",
			at = { 2.4, 2.3, -0.3 },
			yaw = yaw,
			sway = sway,
			period = 10,
			phase = 0.19,
			bob = 0.07,
			bobPeriod = 4.4,
			follow = 0.1,
			beat = { every = 5, hold = 1.2, glow = 1 },
		},
	}
end

-- The seed in the middle carries the soft light behind the rings: their near halves stand dark against it.
local function seed(): Piece
	local piece = sphere(4, 0, 0)
	piece.halos = {
		{ texture = "glow", size = 1.35, color = "#F2A650", alpha = 0.62, toward = -0.75, flare = 0.3 },
	}
	return piece
end
```

W tabeli `LIGHTS`:

```lua
	-- The Star Sphere (postac.swiatlo_sfera): a dial, a belt and a hoop of brass, each turning on its own round a seed of
	-- light over the right shoulder.
	light_sfera = {
		pieces = { sphere(1, 10, 180), sphere(2, 122, -180), sphere(3, 60, 180), seed() },
		light = { brightness = 0.8, range = 7, color = 1, on = 4 },
	},
```

`yaw`, `sway` i `phase` są związane z modelem: zmiana jednej liczby bez przebudowy GLB psuje spotkanie w jednej płaszczyźnie.
Bez `tilt` (pochyl w biegu też by je rozjechał).

## 3. `src/shared/Data/Cosmetics.luau` (pod innymi światłami)
```lua
add("light_sfera", "light", 0, "✽", "#FFD08A", { hidden = true, color2 = "#B4803A" })
```

## 4. `Localization`
- pl: `["cosmetic.light_sfera"] = "Sfera Gwiazd",`
- en: `["cosmetic.light_sfera"] = "Star Sphere",`

Definitions, Config, liczby balansu: brak zmian.

## Odtworzenie
`python -I build.py --ver v3 --out OUT`; `python -I chmury.py RENDER.py VIEWS.py OUT_CHMURY STRÓJ.glb …` i `python -I odstepy.py OUT_CHMURY
OUT/v3_pomiary.json`; `python -I widoki.py --glb OUT/v3_light_sfera.glb --ver v3 --out OUT --tools tools/postac/swiatla --outfits
A.glb,B.glb,C.glb`. `RENDER.py` = `tools/postac/swiatla/render.py`, `VIEWS.py` = `swiatlo_latarnia/views.py` (pozy biegu).
