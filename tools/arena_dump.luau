--!strict
-- 2026-12-15 arena_bryla: dumps the Ristalle (Logic/TownGen/Specials.arena) as JSON for the preview renders
-- (tools/arena_render.py): every piece in world space (position, size, the 3x3 rotation, colour, material, shape,
-- level, collision), the lights, and with `city` also the other Builds of the city within `radius` of the arena (houses,
-- walls, the temple) and a height grid of the ground, so the arena can be judged against the roofs round it.
--   lune run tools/arena_dump.luau arena out.json            the city arena alone
--   lune run tools/arena_dump.luau city out.json [radius]    the arena and the city round it
--   lune run tools/arena_dump.luau pit out.json              one field of the arena server (flat ground)
--   lune run tools/arena_dump.luau count                     pieces per level of the city arena and of a pit field

local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local Town = require("../src/shared/Data/Town")
local TownGen = require("../src/shared/Logic/TownGen")
local TownTerrain = require("../src/shared/Logic/TownTerrain")

local city = Town.city

local function world(build: any): { any }
	local at = build.at
	local a = math.rad(at.rot or 0)
	local c, s = math.cos(a), math.sin(a)
	-- CFrame.Angles(0, a, 0): x' = c x + s z, z' = -s x + c z
	local R = { c, 0, s, 0, 1, 0, -s, 0, c }
	local out = {}
	for _, piece in build.bp.pieces do
		local p, r = piece.p, piece.r
		local m = table.create(9, 0)
		for i = 0, 2 do
			for j = 0, 2 do
				m[i * 3 + j + 1] = R[i * 3 + 1] * r[j + 1] + R[i * 3 + 2] * r[j + 4] + R[i * 3 + 3] * r[j + 7]
			end
		end
		table.insert(out, {
			s = piece.s,
			size = piece.size,
			p = { at.x + c * p[1] + s * p[3], at.y + p[2], at.z - s * p[1] + c * p[3] },
			r = m,
			c = piece.c,
			m = piece.m,
			lod = piece.lod,
			col = piece.col,
			t = piece.t,
			tag = piece.tag,
		})
	end
	return out
end

local function lightsOf(build: any): { any }
	local at = build.at
	local a = math.rad(at.rot or 0)
	local c, s = math.cos(a), math.sin(a)
	local out = {}
	for _, l in build.bp.lights do
		local p = l.p
		table.insert(out, {
			p = { at.x + c * p[1] + s * p[3], at.y + p[2], at.z - s * p[1] + c * p[3] },
			color = l.color,
			range = l.range,
			brightness = l.brightness,
		})
	end
	return out
end

local function cityArena(): any
	for _, b in TownGen.Specials.all(city, TownTerrain.heightAt) do
		if b.name == "arena" then
			return b
		end
	end
	error("no arena in the city specials")
end

local function pitArena(): any
	local plan = {
		arena = { x = 0, z = 0, half = 40, stands = 14, exit = { 0, 72 }, duel = { { -25, 0 }, { 25, 0 } } },
	}
	return TownGen.Specials.arena({ id = "arena_pit1" }, plan, function(_x: number, _z: number): number
		return 0
	end)
end

local function counts(b: any): string
	return `{#b.bp.pieces} pieces (shell {b.bp.shell}, detail {b.bp.detail}, fine {b.bp.fine}), {#b.bp.lights} lights, {#b.bp.kits} kit slots`
end

local mode = process.args[1] or "count"
if mode == "count" then
	print("city arena: " .. counts(cityArena()))
	print("pit field:  " .. counts(pitArena()))
	process.exit(0)
end

local path = process.args[2] or "arena.json"
local out: any = { pieces = {}, lights = {}, ground = nil }
local main = if mode == "pit" then pitArena() else cityArena()
for _, p in world(main) do
	p.arena = true
	table.insert(out.pieces, p)
end
out.lights = lightsOf(main)
out.arena = { x = main.at.x, z = main.at.z, y0 = main.at.y, half = city.arena.half, stands = city.arena.stands }
if mode == "pit" then
	out.arena = { x = 0, z = 0, y0 = 0, half = 40, stands = 14 }
elseif mode == "city" then
	local radius = tonumber(process.args[3]) or 320
	local a = city.arena
	for _, b in TownGen.all(city, TownTerrain.heightAt) do
		if b.name ~= "arena" then
			local dx, dz = b.at.x - a.x, b.at.z - a.z
			if math.sqrt(dx * dx + dz * dz) - TownGen.radius(b) < radius then
				for _, p in world(b) do
					if p.lod ~= "fine" then
						table.insert(out.pieces, p)
					end
				end
			end
		end
	end
	-- the ground: a grid of heights round the arena (6 studs a cell)
	local step = 6
	local n = math.floor(radius / step)
	local grid, mats = {}, {}
	for j = -n, n do
		local row, mrow = {}, {}
		for i = -n, n do
			local x, z = a.x + i * step, a.z + j * step
			local y = TownTerrain.heightAt(x, z)
			table.insert(row, y)
			table.insert(mrow, TownTerrain.materialAt(x, z, y, 0))
		end
		table.insert(grid, row)
		table.insert(mats, mrow)
	end
	out.ground = { x0 = a.x - n * step, z0 = a.z - n * step, step = step, h = grid, m = mats }
	out.gates = city.gates
	out.spawn = city.spawn
end
fs.writeFile(path, serde.encode("json", out))
print(`{mode}: {#out.pieces} pieces -> {path}`)
