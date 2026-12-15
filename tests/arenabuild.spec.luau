--!strict
-- 2026-12-15 arena_bryla (audit arena_wyglad P1-P6, P9): the new Ristalle (Logic/TownGen/Specials.arena) and the
-- arena server's land (Logic/ArenaPeaks, Specials.arenaLobby): the part budget of a tournament server, everything solid
-- inside the square of half + stands, the gate passages and the start spots free, the spectators' seats on a stone
-- row with room over them, the cover on the sand fair (point-symmetric) and of the agreed heights, the landmark
-- heights (towers, the Lantern's fire, the attic), the style C stone and the peaks off the layout.

local T = require("./Test")

local Arena = require("../src/shared/Data/Arena")
local ArenaPeaks = require("../src/shared/Logic/ArenaPeaks")
local ArenaPit = require("../src/shared/Data/ArenaPit")
local Maps = require("../src/shared/Data/Maps")
local Town = require("../src/shared/Data/Town")
local TownGen = require("../src/shared/Logic/TownGen")

local Specials = TownGen.Specials :: any
local ARENA = Specials.ARENA
local city = Town.city
local h, R = city.arena.half, city.arena.half + city.arena.stands
local SAND = 0.3

type Box = { lo: { number }, hi: { number } }

-- Axis-aligned bounds of a piece in the arena's frame (a box of its size: cylinders and balls fit inside).
local function bounds(piece: any): Box
	local lo, hi = { math.huge, math.huge, math.huge }, { -math.huge, -math.huge, -math.huge }
	local r, p, s = piece.r, piece.p, piece.size
	for _, cx in { -0.5, 0.5 } do
		for _, cy in { -0.5, 0.5 } do
			for _, cz in { -0.5, 0.5 } do
				local x, y, z = cx * s[1], cy * s[2], cz * s[3]
				local w = {
					r[1] * x + r[2] * y + r[3] * z + p[1],
					r[4] * x + r[5] * y + r[6] * z + p[2],
					r[7] * x + r[8] * y + r[9] * z + p[3],
				}
				for i = 1, 3 do
					lo[i] = math.min(lo[i], w[i])
					hi[i] = math.max(hi[i], w[i])
				end
			end
		end
	end
	return { lo = lo, hi = hi }
end

local function pitBuild(): any
	local plan = {
		arena = { x = 0, z = 0, half = 40, stands = 14, exit = { 0, 72 }, duel = { { -25, 0 }, { 25, 0 } } },
	}
	return Specials.arena({ id = "arena_test" }, plan, function(_x: number, _z: number): number
		return 0
	end)
end

local function cityBuild(): any
	for _, b in Specials.all(city, require("../src/shared/Logic/TownTerrain").heightAt) do
		if b.name == "arena" then
			return b
		end
	end
	error("no arena")
end

local pit = pitBuild()
local town = cityBuild()

-- Apothem of a point: its distance from the centre across the nearest face of the octagon.
local function apothem(x: number, z: number): number
	local best = 0
	for i = 0, 7 do
		local a = math.rad(i * 45)
		best = math.max(best, x * math.sin(a) + z * math.cos(a), -(x * math.sin(a) + z * math.cos(a)))
	end
	return best
end

T.describe("Ristalle octagon (2026-12-15 arena_bryla)", function()
	T.it(
		"fits the part budget: one arena <= 1400 pieces, four and the lobby under the arena server's maxParts",
		function()
			T.expect(#pit.bp.pieces <= 1400).toBe(true)
			T.expect(#town.bp.pieces).toBe(#pit.bp.pieces)
			local lobby = Specials.arenaLobby(ArenaPit.layout("tournament").lobby)
			local map = Maps.get("arena_pit") :: any
			-- headroom for the field signs, the spawn points and the kit models of the fire baskets
			T.expect(4 * #pit.bp.pieces + #lobby.bp.pieces <= map.maxParts - 600).toBe(true)
		end
	)

	T.it("keeps everything solid inside the square of half + stands", function()
		for _, piece in pit.bp.pieces do
			if piece.col then
				local b = bounds(piece)
				local inside = b.lo[1] >= -R - 0.05
					and b.hi[1] <= R + 0.05
					and b.lo[3] >= -R - 0.05
					and b.hi[3] <= R + 0.05
				T.expect({ piece.p, inside }).toEqual({ piece.p, true })
			end
		end
	end)

	T.it("leaves the 12-stud gate passages free up to 7.5 studs", function()
		for _, piece in pit.bp.pieces do
			if piece.col then
				local b = bounds(piece)
				for _, s in { -1, 1 } do
					local z0, z1 = if s < 0 then -R else h + 0.6, if s < 0 then -h - 0.6 else R
					local hit = b.hi[1] > -ARENA.GATE + 0.1
						and b.lo[1] < ARENA.GATE - 0.1
						and b.hi[2] > SAND + 0.05
						and b.lo[2] < 7.5
						and b.hi[3] > z0
						and b.lo[3] < z1
					T.expect({ piece.p, hit }).toEqual({ piece.p, false })
				end
			end
		end
	end)

	T.it("keeps the start spots of both venues free of anything solid", function()
		for _, venue in { Arena.venue("ristalle"), Arena.venue("pit") } :: { any } do
			local build = if venue.map == "city" then town else pit
			for _, side in venue.sides do
				for _, spot in side do
					local x, z = spot[1] - venue.center[1], spot[2] - venue.center[2]
					for _, piece in build.bp.pieces do
						if piece.col then
							local b = bounds(piece)
							local near = b.hi[1] > x - 2.5
								and b.lo[1] < x + 2.5
								and b.hi[3] > z - 2.5
								and b.lo[3] < z + 2.5
							local above = b.hi[2] > SAND + 0.05 and b.lo[2] < 8
							T.expect({ x, z, piece.p, near and above }).toEqual({ x, z, piece.p, false })
						end
					end
				end
			end
		end
	end)

	T.it("seats every spectator spot on a stone row with room above it", function()
		local venue = Arena.venue("pit") :: any
		for _, spot in venue.stands do
			local x, z = spot[1] - venue.center[1], spot[2] - venue.center[2]
			local top = -math.huge
			for _, piece in pit.bp.pieces do
				if piece.col then
					local b = bounds(piece)
					if b.lo[1] <= x and b.hi[1] >= x and b.lo[3] <= z and b.hi[3] >= z and b.hi[2] < 20 then
						top = math.max(top, b.hi[2])
					end
				end
			end
			T.expect(top >= ARENA.ROW0).toBe(true)
			for _, piece in pit.bp.pieces do
				if piece.col then
					local b = bounds(piece)
					local over = b.lo[1] < x + 1
						and b.hi[1] > x - 1
						and b.lo[3] < z + 1
						and b.hi[3] > z - 1
						and b.lo[2] > top + 0.01
						and b.lo[2] < top + 6
					T.expect({ x, z, piece.p, over }).toEqual({ x, z, piece.p, false })
				end
			end
		end
	end)

	T.it(
		"puts fair cover on the sand: whole columns over 6, broken ones to jump on, a 1.2 dais, knee-high walls",
		function()
			local function tallestAt(x: number, z: number): number
				local top = 0
				for _, piece in pit.bp.pieces do
					if piece.col and piece.lod == "shell" then
						local b = bounds(piece)
						if b.lo[1] <= x and b.hi[1] >= x and b.lo[3] <= z and b.hi[3] >= z then
							top = math.max(top, b.hi[2])
						end
					end
				end
				return top
			end
			for _, kind in { "whole", "broken" } do
				for _, c in ARENA.COLUMNS[kind] do
					-- point-symmetric round the centre: both sides get the same cover
					local twin = false
					for _, d in ARENA.COLUMNS[kind] do
						twin = twin or (d[1] == -c[1] and d[2] == -c[2])
					end
					T.expect(twin).toBe(true)
					local top = tallestAt(c[1], c[2]) - SAND
					if kind == "whole" then
						T.expect(top >= 6).toBe(true)
					else
						T.expect(top).toBeBetween(1.8, 3)
					end
					-- off the start spots and the centre line between them
					T.expect(math.abs(c[2]) >= 10).toBe(true)
				end
			end
			T.expect(tallestAt(0, 0) - SAND).toBeNear(ARENA.DAIS.h, 0.01)
			for _, s in { -1, 1 } do
				T.expect(tallestAt(0, s * ARENA.LOW_WALLS.z) - SAND).toBeNear(ARENA.LOW_WALLS.h, 0.01)
			end
		end
	)

	T.it("stands out: gate towers ~46, the Lantern's fire ~68 (shell), the attic ~34", function()
		local towers, fire, attic = 0, 0, 0
		for _, piece in pit.bp.pieces do
			if piece.lod == "shell" then
				local b = bounds(piece)
				local cx, cz = (b.lo[1] + b.hi[1]) / 2, (b.lo[3] + b.hi[3]) / 2
				if piece.tag == "fire" then
					fire = math.max(fire, b.hi[2])
				elseif math.abs(cx) > ARENA.GATE and math.abs(cx) < ARENA.TOWER.x1 + 1 and math.abs(cz) > h + 4 then
					towers = math.max(towers, b.hi[2])
				elseif apothem(cx, cz) > R - 3 and math.abs(cx) > ARENA.TOWER.x1 + 1 then
					attic = math.max(attic, b.hi[2])
				end
			end
		end
		T.expect(towers).toBeBetween(44, 48)
		T.expect(fire).toBeBetween(66, 70)
		T.expect(attic).toBeNear(ARENA.TOP, 0.05)
	end)

	T.it("lights the sand at night: eight fire baskets round the wall and a ring of fire over the dais", function()
		local wall, ring = 0, 0
		for _, l in pit.bp.lights do
			local a = apothem(l.p[1], l.p[3])
			if a > h - 1 and a < h + 3 and l.p[2] < 15 then
				wall += 1
			end
			if math.abs(l.p[1]) < 1 and math.abs(l.p[3]) < 1 and l.p[2] > 15 and l.range >= 40 then
				ring += 1
			end
		end
		T.expect(wall).toBe(8)
		T.expect(ring).toBe(1)
	end)

	T.it("uses the cool stone of style C and none of the old saturated cloth", function()
		local old = { ["#9A3A2C"] = true, ["#3E7A45"] = true, ["#35609E"] = true, ["#6B2A24"] = true }
		for _, piece in pit.bp.pieces do
			T.expect({ piece.c, old[piece.c] == true }).toEqual({ piece.c, false })
			T.expect({ piece.m, piece.m ~= "Limestone" }).toEqual({ piece.m, true })
			if piece.m == "Slate" and piece.c ~= "#C9A050" then
				local r = tonumber(string.sub(piece.c, 2, 3), 16) :: number
				local g = tonumber(string.sub(piece.c, 4, 5), 16) :: number
				local b = tonumber(string.sub(piece.c, 6, 7), 16) :: number
				-- jittered grey: no colour stands out (STYL.md: nothing but the warm lights is saturated)
				T.expect({ piece.c, math.max(r, g, b) - math.min(r, g, b) <= 24 }).toEqual({ piece.c, true })
			end
		end
	end)
end)

T.describe("arena server land (2026-12-15 arena_bryla)", function()
	for _, mode in { "arena", "tournament" } do
		T.it(`{mode}: peaks and foothills stand off the layout, the peaks tall and snowy`, function()
			local layout = ArenaPit.layout(mode)
			local edge = layout.size / 2 * math.sqrt(2) + ArenaPeaks.CLEAR
			local snowy = 0
			for _, peak in ArenaPeaks.peaks(layout.size) do
				T.expect(math.sqrt(peak.x ^ 2 + peak.z ^ 2) - peak.foot >= edge).toBe(true)
				T.expect(peak.height).toBeBetween(200, 400)
				local balls = ArenaPeaks.balls(peak)
				T.expect(#balls).toBe(ArenaPeaks.LAYERS)
				local top, snow = 0, false
				for _, ball in balls do
					top = math.max(top, ball.y + ball.r)
					-- no ball reaches the layout at the ground
					if ball.y - ball.r < 0 then
						local reach = math.sqrt(math.max(ball.r ^ 2 - ball.y ^ 2, 0))
						T.expect(math.sqrt(ball.x ^ 2 + ball.z ^ 2) - reach >= edge).toBe(true)
					end
					snow = snow or ball.material == "Snow"
				end
				T.expect(top >= peak.height * 0.85).toBe(true)
				if snow then
					snowy += 1
				end
			end
			T.expect(snowy >= 4).toBe(true)
			for _, hill in ArenaPeaks.hills(layout.size) do
				T.expect(math.sqrt(hill.x ^ 2 + hill.z ^ 2) - hill.radius >= edge - ArenaPeaks.CLEAR).toBe(true)
			end
		end)
	end

	T.it("builds the tournament lobby as a courtyard round its platform, the spawn spot free", function()
		local l = ArenaPit.layout("tournament").lobby :: any
		local lobby = Specials.arenaLobby(l)
		local platform = false
		for _, piece in lobby.bp.pieces do
			local b = bounds(piece)
			if piece.col and math.abs(b.hi[2] - l.height) < 0.01 and b.hi[1] - b.lo[1] >= 2 * l.half then
				platform = true
			end
			-- Layouts/arena_pit's spawn point (0, half - 4) and the way from it to the fire
			if piece.col and b.lo[2] >= l.height - 0.01 then
				local blocks = b.hi[1] > -1.5 and b.lo[1] < 1.5 and b.hi[3] > 3 and b.lo[3] < l.half - 2
				T.expect({ piece.p, blocks }).toEqual({ piece.p, false })
			end
		end
		T.expect(platform).toBe(true)
		T.expect(#lobby.bp.lights >= 5).toBe(true)
	end)
end)
