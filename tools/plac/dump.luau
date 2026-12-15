--!strict
-- 2026-12-15 plac_czempionow: dumps the Champions' Square and its surroundings (every TownGen piece and light in a box,
-- the terrain heights and materials, stand-ins for the statues) to JSON for a preview render without Studio
-- (tools/plac/render.py, Blender's bpy). Run from the repo root:
--   lune run tools/plac/dump.luau [out.json]   (default /tmp/plac/plac.json)

local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local FameStatue = require("../../src/shared/Logic/FameStatue")
local MapLooks = require("../../src/shared/Data/MapLooks")
local Town = require("../../src/shared/Data/Town")
local TownGen = require("../../src/shared/Logic/TownGen")
local TownTerrain = require("../../src/shared/Logic/TownTerrain")

local OUT = process.args[1] or "/tmp/plac/plac.json"
local X1, X2, Z1, Z2 = 96, 290, -300, -70

local function inBox(x: number, z: number, pad: number): boolean
	return x >= X1 - pad and x <= X2 + pad and z >= Z1 - pad and z <= Z2 + pad
end

local pieces = {}
local lights = {}
for _, b in TownGen.all(Town.city, TownTerrain.heightAt) do
	local at = b.at
	if not inBox(at.x, at.z, 120) then
		continue
	end
	local r = math.rad(at.rot)
	local c, s = math.cos(r), math.sin(r)
	-- RotY(at.rot) (CFrame.Angles(0, r, 0)): rows (c, 0, s), (0, 1, 0), (-s, 0, c)
	local function world(p: { number }): (number, number, number)
		return at.x + c * p[1] + s * p[3], at.y + p[2], at.z - s * p[1] + c * p[3]
	end
	for _, p in b.bp.pieces do
		local x, y, z = world(p.p)
		if inBox(x, z, 0) then
			local m = p.r
			-- world rotation = RotY * r (row-major)
			local w = {
				c * m[1] + s * m[7],
				c * m[2] + s * m[8],
				c * m[3] + s * m[9],
				m[4],
				m[5],
				m[6],
				-s * m[1] + c * m[7],
				-s * m[2] + c * m[8],
				-s * m[3] + c * m[9],
			}
			table.insert(pieces, {
				s = p.s,
				size = p.size,
				p = { x, y, z },
				r = w,
				c = p.c,
				m = p.m,
				t = p.t or 0,
				tag = p.tag,
				lod = p.lod,
				build = b.name,
			})
		end
	end
	for _, l in b.bp.lights do
		local x, y, z = world(l.p)
		if inBox(x, z, 0) then
			table.insert(lights, { p = { x, y, z }, c = l.color, range = l.range, b = l.brightness, tag = l.tag })
		end
	end
end

-- the terrain: heights on a 2-stud grid and the surface material of each cell
local STEP = 2
local colors = MapLooks.terrainColorsOf("city")
local heights, mats = {}, {}
local nx, nz = math.floor((X2 - X1) / STEP) + 1, math.floor((Z2 - Z1) / STEP) + 1
for j = 0, nz - 1 do
	for i = 0, nx - 1 do
		local x, z = X1 + i * STEP, Z1 + j * STEP
		table.insert(heights, TownTerrain.heightAt(x, z))
		if i < nx - 1 and j < nz - 1 then
			local cx, cz = x + STEP / 2, z + STEP / 2
			local name = TownTerrain.materialAt(cx, cz, TownTerrain.heightAt(cx, cz), 0)
			table.insert(mats, colors[name] or "#808080")
		end
	end
end

-- stand-ins for the statues (built by the server from the characters, World/FameStatues): the class figure of each
-- plinth until the first season, scale and plinth top as in the game
local statues = {}
for _, hall in { { "ArenaFame", Town.fame.arena }, { "TourneyFame", Town.fame.tourney } } do
	local size = FameStatue.size(hall[1])
	for i, spot in (hall[2] :: any).plinths do
		local statue = FameStatue.of(hall[1], i)
		table.insert(statues, {
			x = spot.x,
			z = spot.z,
			y = TownTerrain.heightAt(spot.x, spot.z) + size.top,
			facing = spot.facing,
			scale = size.scale,
			class = statue.class,
			weapon = statue.weapon,
			offhand = statue.offhand,
		})
	end
end

fs.writeDir(string.match(OUT, "^(.*)/[^/]*$") or ".")
fs.writeFile(
	OUT,
	serde.encode("json", {
		box = { X1, X2, Z1, Z2 },
		step = STEP,
		nx = nx,
		nz = nz,
		heights = heights,
		mats = mats,
		pieces = pieces,
		lights = lights,
		statues = statues,
		square = Town.fame.square,
	})
)
print(`{#pieces} pieces, {#lights} lights, {#statues} statues -> {OUT}`)
