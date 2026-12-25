--!strict
-- Open world prototype (docs/zespol/swiat/PLAN.md §10-§11): the homes of the Frost Peaks' monsters (Logic/FrostpeakGen/
-- Homes) and the packs and patrols of its hunting grounds (Data/Packs/frostpeak, Logic/FrostPacks), part of the one
-- world since 2026-12-17.

local AreaProfiles = require("../src/shared/Data/AreaProfiles")
local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local FrostpeakGen = require("../src/shared/Logic/FrostpeakGen")
local Homes = require("../src/shared/Logic/FrostpeakGen/Homes")
local Maps = require("../src/shared/Data/Maps")
local Monsters = require("../src/shared/Data/Monsters")
local FrostPacks = require("../src/shared/Logic/FrostPacks")
local Packs = require("../src/shared/Data/Packs")
local Spawns = require("../src/shared/Data/Spawns")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local DATA = Areas.square.frostpeak -- (2026-12-25: its land in the west: tests/rimewilds.spec)
local MAP = assert(Maps.get("frostpeak"))
local PACKS = assert(Packs.byMap.frostpeak, "frostpeak packs")

local planCache: Homes.Plan? = nil
local function plan(): Homes.Plan
	if not planCache then
		planCache = FrostpeakGen.homePlan()
	end
	return planCache :: Homes.Plan
end

local function areaOf(id: string): any
	for _, area in DATA.areas do
		if area.id == id then
			return area
		end
	end
	return nil
end

describe("Frost Peaks packs (PLAN §11)", function()
	-- (2026-12-25: the square's own; the land's walk theirs, tests/landgrounds.spec, rimewilds.spec)
	local function herds(): { any }
		local out = {}
		for _, s in Spawns.herds("frostpeak", true) do
			if areaOf(s.areaId :: string) then
				table.insert(out, s)
			end
		end
		return out
	end
	local packs = herds()

	it("gives every hunting ground 2-7 packs of 4-8 of its own kinds", function()
		for _, area in DATA.areas do
			local n = 0
			for _, s in packs do
				if s.areaId == area.id then
					n += 1
					local pack = assert(s.herd, "s.herd missing")
					expect(pack.size[1] >= 4 and pack.size[2] <= 8 and pack.size[1] <= pack.size[2]).toBe(true)
					expect(s.count >= pack.size[1] and s.count <= pack.size[2]).toBe(true)
					for _, kind in pack.kinds do
						if not table.find(area.kinds, kind) then
							error(`{s.id}: {kind} is not a kind of {area.id}`)
						end
						expect(Monsters.get(kind) ~= nil).toBe(true)
					end
					for _, kind in assert(s.members, "s.members missing") do
						expect(table.find(pack.kinds, kind) ~= nil).toBe(true)
					end
				end
			end
			if n < 2 or n > 7 then -- 2026-12-25: more on the grounds that grew
				error(`{area.id}: {n} packs`)
			end
		end
	end)

	it("raises the monsters of every hunting ground about 1.4-2x", function()
		for _, area in DATA.areas do
			local profile = AreaProfiles.get(area.profile)
			local weights = if profile then profile.sizeWeights else AreaSpawns.GROUP_SIZE_WEIGHTS
			local total, sum = 0, 0
			for size, w in weights do
				total += w
				sum += size * w
			end
			local groups = 0
			for _, s in Spawns.byMap.frostpeak do
				-- (2026-12-17, one world: the packs stand in the live list too; only the roaming groups count here)
				if s.areaId == area.id and s.variant == "normal" and s.lair == nil and s.herd == nil then
					groups += 1
				end
			end
			local today = (groups + AreaSpawns.extraGroups(groups)) * sum / total
			local more = 0
			for _, s in packs do
				if s.areaId == area.id then
					local pack = assert(s.herd, "s.herd missing")
					more += (pack.size[1] + pack.size[2]) / 2
				end
			end
			local ratio = (today + more) / today
			if ratio < 1.35 or ratio > 2.05 then
				error(`{area.id}: x{ratio}`)
			end
		end
	end)

	it("walks routes of rest points inside its area, on ground where a group may stand", function()
		local g = FrostPacks.ground(DATA)
		local moving = 0
		for _, s in packs do
			local area = areaOf((assert(s.areaId, "s.areaId missing")))
			local route = assert(s.herdRoute, "s.herdRoute missing")
			expect(#route >= 1).toBe(true)
			if #route >= 2 then
				moving += 1
			end
			for _, p in route do
				local inside = p[1] >= area.rect[1]
					and p[1] <= area.rect[3]
					and p[2] >= area.rect[2]
					and p[2] <= area.rect[4]
				if not inside or not g.rest(p[1], p[2]) then
					error(`{s.id}: rest point {p[1]}, {p[2]}`)
				end
			end
			expect(s.position.x).toBe(route[1][1])
			expect(s.position.z).toBe(route[1][2])
		end
		-- nearly every pack walks (a pack hemmed in by cliffs keeps to its home)
		expect(moving >= #packs - 2).toBe(true)
	end)

	it("is deterministic and keeps the area groups as they are", function()
		local again = herds()
		expect(#again).toBe(#packs)
		for i, s in packs do
			expect(again[i].id).toBe(s.id)
			expect(again[i].position.x).toBe(s.position.x)
			expect(again[i].position.z).toBe(s.position.z)
		end
		local before = AreaSpawns.region(DATA, MAP.size)
		expect(#before).toBe(#AreaSpawns.region(DATA, MAP.size))
	end)

	it("pack numbers come from Data/Packs (a pace under every kind's idle walk)", function()
		expect(PACKS.speed > 0).toBe(true)
		for _, s in packs do
			for _, kind in assert(s.herd).kinds do
				local def = assert(Monsters.get(kind))
				expect(PACKS.speed < def.moveSpeed * 0.4).toBe(true)
			end
		end
	end)
end)

describe("Frost Peaks packs beside the standing groups (2026-12-25)", function()
	it("begin their loops START_GAP off every group, so one shout never brings two", function()
		local list = Spawns.byMap.frostpeak
		for i, s in list do
			if s.herd == nil or s.areaId == nil then
				continue
			end
			for k, o in list do
				if k ~= i and (k < i or o.herd == nil) and o.variant ~= "elite" then
					local d = math.sqrt((s.position.x - o.position.x) ^ 2 + (s.position.z - o.position.z) ^ 2)
					if d < FrostPacks.START_GAP then
						error(`{s.id} starts {math.floor(d)} studs from {o.id}`)
					end
				end
			end
		end
	end)
end)

describe("FrostPacks (pure stepping)", function()
	local route = FrostPacks.fromPoints({ { 0, 0 }, { 40, 0 }, { 40, 40 }, { 0, 40 } })

	it("measures the loop and finds points along it", function()
		expect(route.length).toBe(160)
		local x, z, leg = FrostPacks.at(route, 50)
		expect(x).toBe(40)
		expect(z).toBe(10)
		expect(leg).toBe(2)
		local wx, wz = FrostPacks.at(route, 170)
		expect(wx).toBe(10)
		expect(wz).toBe(0)
	end)

	it("walks at its speed, stops and rests on every rest point, wraps round the loop", function()
		local state = { s = 0, wait = 0 }
		expect(FrostPacks.advance(route, state, 0, 5, 4, 10)).toBe(true)
		expect(state.s).toBe(20)
		expect(FrostPacks.advance(route, state, 1, 10, 4, 10)).toBe(true) -- 40 studs: stops on the corner at 40
		expect(state.s).toBe(40)
		expect(state.wait).toBe(11)
		expect(FrostPacks.advance(route, state, 5, 1, 4, 10)).toBe(false) -- resting
		expect(state.s).toBe(40)
		expect(FrostPacks.advance(route, state, 11, 1, 4, 10)).toBe(true)
		expect(state.s).toBe(44)
		state.s = 150
		state.wait = 0
		expect(FrostPacks.advance(route, state, 20, 5, 4, 10)).toBe(true) -- back on the first rest point
		expect(state.s).toBe(0)
		local still = FrostPacks.fromPoints({ { 5, 5 } })
		local s2 = { s = 0, wait = 0 }
		expect(FrostPacks.advance(still, s2, 0, 5, 4, 10)).toBe(false)
	end)

	it("spreads a pack's members round its centre, the leader in the middle", function()
		local x1, z1 = FrostPacks.slot(1, 4)
		expect(x1).toBe(0)
		expect(z1).toBe(0)
		local seen: { { number } } = {}
		for i = 1, 8 do
			local x, z = FrostPacks.slot(i, 4)
			for _, p in seen do
				expect((x - p[1]) ^ 2 + (z - p[2]) ^ 2 > 3 * 3).toBe(true)
			end
			expect(x * x + z * z <= (4 * math.sqrt(7) + 0.01) ^ 2).toBe(true)
			table.insert(seen, { x, z })
		end
	end)
end)

describe("Frost Peaks homes (PLAN §10)", function()
	it("dresses every hunting ground in its monsters' style", function()
		local p = plan()
		for _, area in DATA.areas do
			local theme = assert(Homes.THEMES[area.id], area.id)
			local kinds: { [string]: number } = {}
			local n = 0
			for _, s in p.spots do
				if s.area == area.id then
					kinds[s.kind] = (kinds[s.kind] or 0) + 1
					n += 1
				end
			end
			-- the most telling piece (a den, a cave, nests, giant furniture...) stands, and most of the list
			if not kinds[theme[1].kind] then
				error(`{area.id}: no {theme[1].kind}`)
			end
			local wanted = 0
			for _, entry in theme do
				wanted += entry.n
				expect(Homes.KINDS[entry.kind] ~= nil).toBe(true)
			end
			if n < wanted * 0.6 then
				error(`{area.id}: {n} of {wanted} placed`)
			end
		end
	end)

	it("keeps every hunting ground within its part budget and the map within maxParts", function()
		local p = plan()
		local shell = 0
		for area, parts in p.parts do
			if parts.shell > Homes.budget(area).shell then
				error(`{area}: {parts.shell} shell parts`)
			end
			if parts.shell + parts.detail + parts.fine > Homes.budget(area).total then
				error(`{area}: {parts.shell + parts.detail + parts.fine} parts`)
			end
			expect(parts.lights <= Homes.budget(area).lights).toBe(true)
			shell += parts.shell
		end
		local counted = 0
		for _, b in p.builds do
			for _, piece in b.bp.pieces do
				if piece.lod == "shell" then
					counted += 1
				end
			end
		end
		expect(counted).toBe(shell)
		local c = FrostpeakGen.counts()
		if c.shell + shell + 300 > assert(MAP.maxParts, "MAP.maxParts missing") then
			error(`shell {c.shell} + homes {shell} + 300 > {MAP.maxParts}`)
		end
	end)

	it("stands inside its area, off the roads, off every spawn point and NPC place, on the ground", function()
		local p = plan()
		local env = FrostpeakGen.env()
		local spawns: { { number } } = {}
		for _, s in AreaSpawns.region(DATA, MAP.size) do
			table.insert(spawns, { s.position.x, s.position.z })
		end
		for _, s in AreaSpawns.lairs(DATA) do
			table.insert(spawns, { s.position.x, s.position.z })
		end
		for _, s in Spawns.herds("frostpeak", true) do
			for _, q in assert(s.herdRoute, "s.herdRoute missing") do
				table.insert(spawns, q)
			end
		end
		local byName: { [string]: any } = {}
		for _, b in p.builds do
			byName[b.name] = b
		end
		for i, s in p.spots do
			if s.kind == "herdPath" then
				continue
			end
			local area = areaOf(s.area)
			local m = s.r + Homes.AREA_MARGIN
			local inside = s.x >= area.rect[1] + m
				and s.x <= area.rect[3] - m
				and s.z >= area.rect[2] + m
				and s.z <= area.rect[4] - m
			if not inside then
				error(`{s.name} outside {s.area}`)
			end
			if AreaSpawns.nearRoad(DATA.roads, s.x, s.z, s.r + Homes.ROAD_GAP) then
				error(`{s.name} on a road`)
			end
			for _, q in spawns do
				if (s.x - q[1]) ^ 2 + (s.z - q[2]) ^ 2 < (s.r + Homes.SPAWN_GAP) ^ 2 then
					error(`{s.name} on a spawn point {q[1]}, {q[2]}`)
				end
			end
			for _, spot in (DATA.npcSpots or {}) :: { [string]: any } do
				expect((s.x - spot.x) ^ 2 + (s.z - spot.z) ^ 2 >= (s.r + Homes.SPOT_GAP) ^ 2).toBe(true)
			end
			for j, other in p.spots do
				if j ~= i and other.kind ~= "herdPath" then
					expect((s.x - other.x) ^ 2 + (s.z - other.z) ^ 2 >= (s.r + other.r) ^ 2).toBe(true)
				end
			end
			-- on the ground: the frame at the ground's height, gentle ground under the footprint
			local b = byName[s.name]
			expect(math.abs(b.at.y - env.ctx.ground(s.x, s.z)) < 0.01).toBe(true)
			for _, d in { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } } do
				local h = env.ctx.ground(s.x + d[1] * s.r, s.z + d[2] * s.r)
				expect(math.abs(h - b.at.y) <= Homes.FLAT_RISE + 0.01).toBe(true)
			end
		end
	end)

	it("fits every piece's solid body in its footprint", function()
		for _, b in plan().builds do
			if b.tag ~= "home" then
				continue
			end
			local kind = string.match(b.name, "^Home_(%w+)_") :: string
			local r = assert(Homes.KINDS[kind], kind).r
			for _, piece in b.bp.pieces do
				if piece.lod ~= "fine" then
					local d = math.sqrt(piece.p[1] ^ 2 + piece.p[3] ^ 2)
					local half = math.max(piece.size[1], piece.size[3]) / 2
					if d + half * 0.7 > r + 2 then
						error(`{b.name}: a piece reaches {d + half} > {r}`)
					end
				end
			end
		end
	end)

	it("is deterministic", function()
		local a = plan()
		-- (2026-12-17, one world: `all` ends with the homes; plan again over the Builds before them)
		local all = FrostpeakGen.all()
		local b = Homes.plan(FrostpeakGen.env(), table.move(all, 1, #all - #a.builds, 1, {}), true)
		expect(#b.spots).toBe(#a.spots)
		for i, s in a.spots do
			expect(b.spots[i].name).toBe(s.name)
			expect(b.spots[i].x).toBe(s.x)
			expect(b.spots[i].z).toBe(s.z)
		end
	end)
end)
