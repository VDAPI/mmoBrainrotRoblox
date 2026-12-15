-- Style-guide test scene: the three style directions (A clear alpine, B golden hour, C cool dusk). Sets Lighting,
-- Atmosphere, ColorCorrection, bloom, sun rays, clouds, terrain colours + water and colours every part of
-- workspace._StylTest by its Role attribute. Run with DIR set ("A" | "B" | "C").
local DIR = "A"
local function hex(s: string): Color3
	return Color3.fromHex(s)
end
local function rgb(r: number, g: number, b: number): Color3
	return Color3.fromRGB(r, g, b)
end
local M = Enum.Material
local D = {
	A = {
		parts = {
			plaster = { "#EFE6D2", M.SmoothPlastic }, timber = { "#5B3B26", M.Wood }, roof = { "#3F587A", M.SmoothPlastic },
			roofAlt = { "#A2442F", M.SmoothPlastic }, stone = { "#B3AEA4", M.SmoothPlastic }, stoneDark = { "#85817A", M.SmoothPlastic },
			stoneTrim = { "#D6D1C6", M.SmoothPlastic }, door = { "#4A2F1E", M.Wood }, glass = { "#F4C36A", M.Neon },
			metal = { "#2B2B2E", M.SmoothPlastic }, shutter = { "#3F6B5A", M.SmoothPlastic }, flowerA = { "#D9534F", M.SmoothPlastic },
			flowerB = { "#F2C14E", M.SmoothPlastic }, dark = { "#1C1C22", M.SmoothPlastic }, banner = { "#22305A", M.Fabric },
			gold = { "#E0B04A", M.SmoothPlastic }, trunk = { "#5A3F2C", M.Wood }, leaves0 = { "#2F5B3C", M.SmoothPlastic },
			leaves1 = { "#29513A", M.SmoothPlastic }, leaves2 = { "#386846", M.SmoothPlastic },
		},
		terrain = { Grass = "#7DA64B", LeafyGrass = "#5D8C3E", Rock = "#707680", Slate = "#646B73", Snow = "#F4F7FB",
			Cobblestone = "#9A958A", Ground = "#7E6B50", Sand = "#CDBF97" },
		water = { "#2A9FAE", 0.5, 0.4, 0.08 },
		light = { clock = 13.8, lat = 38, bright = 3.2, amb = rgb(95, 100, 115), out = rgb(140, 150, 170), top = rgb(255, 244, 225), exp = 0.15, envD = 0.7, envS = 0.35 },
		atm = { density = 0.24, offset = 0.08, color = rgb(210, 228, 245), decay = rgb(120, 150, 190), glare = 0.25, haze = 0.9 },
		cc = { bright = 0.02, contrast = 0.1, sat = 0.15, tint = rgb(255, 253, 248) },
		bloom = { 0.7, 24, 1.3 }, rays = { 0.05, 0.2 }, clouds = { 0.45, 0.55, rgb(255, 255, 255) }, lamp = 0.8,
	},
	B = {
		parts = {
			plaster = { "#E6D3AE", M.Plaster }, timber = { "#4A2D1B", M.Wood }, roof = { "#8E4A2E", M.Slate },
			roofAlt = { "#6E4A3A", M.Slate }, stone = { "#A89A86", M.Slate }, stoneDark = { "#7A6E60", M.Slate },
			stoneTrim = { "#CBBCA4", M.Limestone }, door = { "#3E2616", M.WoodPlanks }, glass = { "#FFB347", M.Neon },
			metal = { "#2A2522", M.SmoothPlastic }, shutter = { "#7A3B2A", M.WoodPlanks }, flowerA = { "#C8443C", M.SmoothPlastic },
			flowerB = { "#F0B23E", M.SmoothPlastic }, dark = { "#1E1812", M.SmoothPlastic }, banner = { "#6B1F24", M.Fabric },
			gold = { "#D9A441", M.SmoothPlastic }, trunk = { "#5A3B26", M.Wood }, leaves0 = { "#3D5A33", M.Grass },
			leaves1 = { "#35502E", M.Grass }, leaves2 = { "#46673A", M.Grass },
		},
		terrain = { Grass = "#8FA34E", LeafyGrass = "#6F8238", Rock = "#7A7166", Slate = "#6B6258", Snow = "#FBF3E6",
			Cobblestone = "#9C8E7A", Ground = "#806445", Sand = "#D4BE8E" },
		water = { "#2E9AA0", 0.5, 0.45, 0.1 },
		light = { clock = 16.8, lat = 30, bright = 2.8, amb = rgb(110, 95, 85), out = rgb(150, 130, 115), top = rgb(255, 205, 150), exp = 0.1, envD = 0.6, envS = 0.3 },
		atm = { density = 0.33, offset = 0.1, color = rgb(232, 205, 175), decay = rgb(160, 120, 100), glare = 0.7, haze = 2.0 },
		cc = { bright = 0, contrast = 0.12, sat = 0.18, tint = rgb(255, 243, 228) },
		bloom = { 0.8, 28, 1.2 }, rays = { 0.12, 0.3 }, clouds = { 0.35, 0.5, rgb(255, 235, 215) }, lamp = 1.0,
	},
	C = {
		parts = {
			plaster = { "#CFC7B6", M.Plaster }, timber = { "#3B2A1F", M.Wood }, roof = { "#343B47", M.Slate },
			roofAlt = { "#4B3A35", M.Slate }, stone = { "#8E8C88", M.Slate }, stoneDark = { "#5E5C59", M.Slate },
			stoneTrim = { "#A7A49D", M.Slate }, door = { "#2E2017", M.WoodPlanks }, glass = { "#FFB35C", M.Neon },
			metal = { "#1E1E22", M.SmoothPlastic }, shutter = { "#2F4652", M.WoodPlanks }, flowerA = { "#B5524A", M.SmoothPlastic },
			flowerB = { "#D9B44A", M.SmoothPlastic }, dark = { "#121216", M.SmoothPlastic }, banner = { "#1E2A44", M.Fabric },
			gold = { "#C9A050", M.SmoothPlastic }, trunk = { "#3F2E22", M.Wood }, leaves0 = { "#24442F", M.SmoothPlastic },
			leaves1 = { "#203C2A", M.SmoothPlastic }, leaves2 = { "#2B4C35", M.SmoothPlastic },
		},
		terrain = { Grass = "#557A45", LeafyGrass = "#3F6136", Rock = "#5C6168", Slate = "#4E545B", Snow = "#DCE5F0",
			Cobblestone = "#7E7B76", Ground = "#5F5242", Sand = "#A79E86" },
		water = { "#1F6F7E", 0.4, 0.6, 0.06 },
		light = { clock = 18.2, lat = 30, bright = 1.8, amb = rgb(70, 78, 95), out = rgb(95, 105, 130), top = rgb(255, 170, 120), exp = 0.25, envD = 0.6, envS = 0.4 },
		atm = { density = 0.4, offset = 0.15, color = rgb(140, 155, 185), decay = rgb(70, 80, 115), glare = 0.4, haze = 2.6 },
		cc = { bright = 0, contrast = 0.16, sat = -0.05, tint = rgb(228, 234, 255) },
		bloom = { 1.1, 30, 0.95 }, rays = { 0.08, 0.25 }, clouds = { 0.6, 0.7, rgb(170, 180, 205) }, lamp = 1.4,
	},
}
local d = D[DIR]
local L = game.Lighting
L.ClockTime = d.light.clock
L.GeographicLatitude = d.light.lat
L.Brightness = d.light.bright
L.Ambient = d.light.amb
L.OutdoorAmbient = d.light.out
L.ColorShift_Top = d.light.top
L.ExposureCompensation = d.light.exp
L.EnvironmentDiffuseScale = d.light.envD
L.EnvironmentSpecularScale = d.light.envS
local a = L:FindFirstChildOfClass("Atmosphere") :: Atmosphere
a.Density, a.Offset, a.Color, a.Decay, a.Glare, a.Haze = d.atm.density, d.atm.offset, d.atm.color, d.atm.decay, d.atm.glare, d.atm.haze
local cc = L:FindFirstChild("StylCC") :: ColorCorrectionEffect?
if not cc then
	cc = Instance.new("ColorCorrectionEffect")
	cc.Name = "StylCC"
	cc.Parent = L
end
cc.Brightness, cc.Contrast, cc.Saturation, cc.TintColor = d.cc.bright, d.cc.contrast, d.cc.sat, d.cc.tint
local bl = L:FindFirstChildOfClass("BloomEffect") :: BloomEffect
bl.Intensity, bl.Size, bl.Threshold = d.bloom[1], d.bloom[2], d.bloom[3]
local sr = L:FindFirstChildOfClass("SunRaysEffect") :: SunRaysEffect
sr.Intensity, sr.Spread = d.rays[1], d.rays[2]
local T = workspace.Terrain
local cl = T:FindFirstChildOfClass("Clouds")
if not cl then
	cl = Instance.new("Clouds")
	cl.Parent = T
end
cl.Cover, cl.Density, cl.Color = d.clouds[1], d.clouds[2], d.clouds[3]
for name, h in d.terrain do
	T:SetMaterialColor((M :: any)[name], hex(h))
end
T.WaterColor = hex(d.water[1])
T.WaterTransparency = d.water[2]
T.WaterReflectance = d.water[3]
T.WaterWaveSize = d.water[4]
pcall(function()
	(T :: any).Decoration = true
end)
local root = workspace:FindFirstChild("_StylTest")
local n = 0
if root then
	for _, p in root:GetDescendants() do
		if p:IsA("BasePart") then
			local role = p:GetAttribute("Role")
			local spec = role and d.parts[role]
			if role == "roofTrim" then
				-- darker shade of this house's roof
				local m = p:FindFirstAncestorOfClass("Model")
				local useAlt = false
				if m then
					for _, q in m:GetChildren() do
						if q:IsA("BasePart") and q:GetAttribute("Role") == "roofAlt" then
							useAlt = true
							break
						end
					end
				end
				local base = d.parts[useAlt and "roofAlt" or "roof"]
				local c = hex(base[1])
				local hh, ss, vv = c:ToHSV()
				p.Color = Color3.fromHSV(hh, ss, vv * 0.72)
				p.Material = base[2]
				n += 1
			elseif spec then
				p.Color = hex(spec[1])
				p.Material = spec[2]
				n += 1
			end
		elseif p:IsA("PointLight") then
			p.Brightness = (p.Range >= 18 and 1.6 or p.Range >= 14 and 1.2 or 0.8) * d.lamp
		end
	end
end
return DIR .. " applied to " .. n .. " parts"
