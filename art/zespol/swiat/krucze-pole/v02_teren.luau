-- Zrzut terenu Szepczących Łąk pod Krucze Pole v02 (wysokość, odległość od drogi i wody co 6 studów, drzewa, budowle):
-- lune run v02_teren.luau <katalog repo względem tego pliku> > v02_teren.json. Czyta kod gry, niczego nie zmienia.
local process = require("@lune/process")
local serde = require("@lune/serde")
local root = process.args[1] or "../../../.."
local G = require(root .. "/src/shared/Logic/MeadowsGen")
local T = require(root .. "/src/shared/Logic/MeadowsTerrain")
local X0, Z0, N, STEP = -294, -316, 101, 6
local out = { x0 = X0, z0 = Z0, n = N, step = STEP, h = {}, road = {}, water = {}, trees = {}, builds = {} }
local function r1(v: number): number
	return math.round(v * 10) / 10
end
for j = 0, N - 1 do
	for i = 0, N - 1 do
		local x, z = X0 + i * STEP, Z0 + j * STEP
		table.insert(out.h, math.round(T.height(x, z) * 100) / 100)
		table.insert(out.road, r1(math.clamp(T.roadDistance(x, z), -9, 99)))
		table.insert(out.water, r1(math.clamp(T.streamDistance(x, z), -9, 99)))
	end
end
for _, t in G.trees() :: any do
	if math.abs(t.x) < 330 and math.abs(t.z) < 330 then
		table.insert(out.trees, { r1(t.x), r1(t.z), t.kind or "", r1(t.s or t.scale or 1) })
	end
end
for _, b in G.all() do
	if math.abs(b.at.x) < 250 and math.abs(b.at.z) < 250 then
		table.insert(out.builds, { b.name, r1(b.at.x), r1(b.at.z) })
	end
end
print(serde.encode("json", out))
