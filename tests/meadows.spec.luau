--!strict
-- S26: Whispering Meadows data and generator: area ids and levels unchanged, decoration themes and moods, NPC places
-- and quest anchors for S27, monster groups on dry ground, the server part budget, gathering nodes by the areas'
-- character, bridges and fishing spots.

local Ambience = require("../src/shared/Data/Ambience")
local KitData = require("../src/shared/Data/Kit")
local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local Maps = require("../src/shared/Data/Maps")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local Dressing = require("../src/shared/Logic/MeadowsGen/Dressing")
local MeadowsGen = require("../src/shared/Logic/MeadowsGen")
local MeadowsTerrain = require("../src/shared/Logic/MeadowsTerrain")
local Portals = require("../src/shared/Data/Portals")
local SignSpots = require("../src/shared/Logic/SignSpots")
local Spawns = require("../src/shared/Data/Spawns")
local TerrainLayers = require("../src/shared/Logic/TerrainLayers")
local Test = require("./Test")
local WorldModels = require("../src/shared/Logic/WorldModels")

local describe, it, expect = Test.describe, Test.it, Test.expect

local DATA = Areas.byMap.meadows
local Lairs = require("../src/shared/Logic/WorldGen/Lairs")

-- The areas as the S26 brief lists them (ids and levels must not change: quests, maps and spawns use them).
local EXPECTED: { [string]: { number } } = {
	meadows_rabbitfields = { 1, 4 },
	-- 2026-12-25: moved to Mill Vale (Data/Lands/millvale), the owner's larger grounds and their levels
	meadows_wolfhills = { 4, 8 },
	-- 2026-12-29: toadmire, oldforest, foothills, wetmeads, diggings: the levels rise along the road from each gate
	meadows_toadmire = { 4, 8 },
	meadows_oldforest = { 6, 10 },
	meadows_crowfield = { 7, 11 },
	meadows_banditroad = { 10, 15 }, -- 2026-12-25: Zbójecki Kanion, on its own land (9-14 before)
	meadows_diggings = { 10, 14 },
	meadows_goblincamp = { 13, 18 },
	-- 2026-12-25: the grounds on the lands round the city (Data/Lands)
	meadows_sheepdowns = { 2, 6 },
	meadows_foothills = { 5, 9 },
	meadows_wetmeads = { 9, 13 }, -- 2026-12-25: Mokre Łęgi, west of the canyon
	meadows_bearridge = { 15, 20 },
}

local THEMES = {
	meadow = true,
	hills = true,
	marsh = true,
	forest = true,
	field = true,
	road = true,
	quarry = true,
	goblin = true,
	ravine = true,
}

local function inSpawnRect(x: number, z: number): boolean
	for _, area in DATA.areas do
		local r = area.rect
		if x >= r[1] and x <= r[3] and z >= r[2] and z <= r[4] then
			return true
		end
	end
	return false
end

local function inAvoid(x: number, z: number): boolean
	for _, c in DATA.avoid do
		if (x - c.x) ^ 2 + (z - c.z) ^ 2 < c.r * c.r then
			return true
		end
	end
	return false
end

describe("Meadows data (S26)", function()
	it("keeps the area ids and levels of the brief", function()
		local seen = 0
		for _, area in DATA.areas do
			local lv = EXPECTED[area.id]
			expect(lv ~= nil).toBe(true)
			expect(area.lv[1]).toBe(lv[1])
			expect(area.lv[2]).toBe(lv[2])
			seen += 1
		end
		expect(seen).toBe(12)
	end)

	it("gives every area a decoration theme and a mood with sounds to fill in", function()
		for _, area in DATA.areas do
			expect(THEMES[area.decor or ""]).toBe(true)
			local mood = Ambience.areas[area.id]
			expect(mood ~= nil).toBe(true)
			expect(#mood.sounds.day > 0).toBe(true)
			expect(#mood.sounds.night > 0).toBe(true)
		end
		for _, sound in Ambience.allSounds() do
			expect(#sound.hint > 5).toBe(true)
			expect(sound.volume > 0 and sound.volume <= 1).toBe(true)
			expect(sound.id == "" or string.match(sound.id, "^rbxassetid://%d+$") ~= nil).toBe(true)
		end
	end)

	it("prepares the NPC places of S27: inside the map, dry, outside the monster areas or kept free", function()
		local spots = assert(DATA.npcSpots, "npc spots")
		for _, name in { "farmer", "fisher", "woodcutter", "merchant", "miner", "hunter", "shrine" } do
			local s = spots[name]
			expect(s ~= nil).toBe(true)
			if Areas.groundAt(DATA, s.x, s.z) ~= DATA then
				-- 2026-12-25: on a land of the Meadows (Lucjan by his wagon, Zbójecki Kanion): its ground, kept free
				expect(MapTerrain.walkable("meadows", s.x, s.z)).toBe(true)
				local free = false
				for _, c in Areas.groundAt(DATA, s.x, s.z).avoid do
					free = free or (s.x - c.x) ^ 2 + (s.z - c.z) ^ 2 < c.r * c.r
				end
				expect(free).toBe(true)
				continue
			end
			expect(math.abs(s.x) <= 780 and math.abs(s.z) <= 780).toBe(true)
			expect(not MeadowsTerrain.isWater(s.x, s.z)).toBe(true)
			expect(not inSpawnRect(s.x, s.z) or inAvoid(s.x, s.z)).toBe(true)
			expect(s.facing >= 0 and s.facing < 360).toBe(true)
		end
	end)

	-- S102 (T7): the frosted crest of the story quest frostRuins by the tower ruins
	it("puts the story anchor tower_crest in the ruins' flat circle, on dry land, unique in the world", function()
		local crest, mapId = Areas.anchorById("tower_crest")
		local a = assert(crest, "tower_crest")
		expect(mapId).toBe("meadows")
		expect(a.wiki).toBeNil() -- S109: published on the wiki
		local ruins = { x = -150, z = -380 }
		expect(math.sqrt((a.x - ruins.x) ^ 2 + (a.z - ruins.z) ^ 2) <= 12).toBe(true)
		expect(MeadowsTerrain.isWater(a.x, a.z)).toBe(false)
		local seen: { [string]: boolean } = {}
		for _, data in Areas.byMap do
			for _, anchor in data.questAnchors or {} do
				expect(`{anchor.id} {seen[anchor.id] == nil}`).toBe(`{anchor.id} true`)
				seen[anchor.id] = true
			end
		end
		for _, cave in Areas.caves.list do
			for _, anchor in cave.questAnchors or {} do
				expect(`{anchor.id} {seen[anchor.id] == nil}`).toBe(`{anchor.id} true`)
				seen[anchor.id] = true
			end
		end
	end)

	it("prepares the quest anchors of S27", function()
		local want = {
			"shrine_candles",
			"fence_1",
			"fence_2",
			"fence_3",
			"fence_4",
			"net_shore",
			"logpile_1",
			"logpile_2",
			"logpile_3",
			"logpile_4",
			"logpile_5",
			"mill_ruin",
			"wagon_goods",
			"tunnel_1",
			"tunnel_2",
			"tunnel_3",
			"totem_goblin",
			"bear_den",
		}
		local byId: { [string]: Areas.QuestAnchor } = {}
		for _, a in assert(DATA.questAnchors, "anchors") do
			expect(byId[a.id]).toBeNil()
			byId[a.id] = a
		end
		for _, id in want do
			local a = byId[id]
			if not a then
				error(`missing anchor {id}`)
			end
			local onLand = Areas.groundAt(DATA, a.x, a.z) ~= DATA -- 2026-12-25: the merchant's goods in Zbójecki Kanion
			if onLand then
				expect(MapTerrain.walkable("meadows", a.x, a.z)).toBe(true)
			else
				expect(math.abs(a.x) <= 780 and math.abs(a.z) <= 780).toBe(true)
				if MeadowsTerrain.isWater(a.x, a.z) then
					error(`anchor {id} is in the water`)
				end
			end
			if inSpawnRect(a.x, a.z) and (onLand or not inAvoid(a.x, a.z)) then
				-- quest objects in a monster area keep 10 studs from every group
				for _, s in Spawns.byMap.meadows do
					local d = math.sqrt((s.position.x - a.x) ^ 2 + (s.position.z - a.z) ^ 2)
					if d < 10 then
						error(`anchor {id} sits on group {s.id}`)
					end
				end
			end
		end
	end)

	it("puts every monster group on dry, gentle ground at the ground's height", function()
		for _, s in Spawns.byMap.meadows do
			if s.under then
				continue -- 2026-12-17 (one world): the tunnel's guards stand on its floor (tests/tunnelway)
			end
			local x, z = s.position.x, s.position.z
			if not MapTerrain.walkable("meadows", x, z, AreaSpawns.CLIFF_CLEARANCE) then
				error(`group {s.id} at {x}, {z} is not on walkable ground`)
			end
			expect(math.abs(s.position.y - (MapTerrain.height("meadows", x, z) or 0)) <= 1).toBe(true)
			expect(AreaSpawns.nearStream(DATA.streams, x, z, AreaSpawns.STREAM_CLEARANCE)).toBe(false)
		end
	end)
end)

describe("Meadows generator (S26)", function()
	it("stays within the server part budget (S20 map ~2150 parts, +30%)", function()
		local counts = MeadowsGen.counts()
		local map = assert(Maps.get("meadows"))
		-- portals, cave mouths and signposts from Prefabs add ~300 more parts (2026-12-08: the road lanterns are
		-- MeadowsGen's, counted here)
		expect(counts.shell + 300 <= (map.maxParts or 0)).toBe(true)
		expect(counts.detail > counts.shell).toBe(true)
	end)

	it("builds every Build on the ground and inside the map", function()
		for _, b in MeadowsGen.all() do
			-- (tree tiles are framed on a 128-stud grid, their trees stay inside the map; 2026-12-08 the free edge)
			local half = MeadowsTerrain.HALF + 40
			expect(math.abs(b.at.x) <= half and math.abs(b.at.z) <= half).toBe(true)
			expect(b.at.y == b.at.y and b.at.y > -24 and b.at.y < 48).toBe(true)
			expect(#b.bp.pieces > 0).toBe(true)
		end
	end)

	it("owner 2026-12-08: lights the roads with Blender lanterns beside them, the lamp over the road", function()
		local signs = SignSpots.forMap("meadows", function(x: number, z: number): boolean
			return MeadowsTerrain.isWater(x, z) or MeadowsTerrain.streamDistance(x, z) < 5
		end)
		local lanterns = {}
		for _, b in MeadowsGen.all() do
			if string.match(b.name, "^RoadLantern_") then
				table.insert(lanterns, b)
			end
		end
		expect(#lanterns >= 25).toBe(true)
		for i, b in lanterns do
			local x, z = b.at.x, b.at.z
			-- on dry, even ground inside the land, on the road's verge
			expect(MeadowsTerrain.rim.inside(x, z, 30)).toBe(true)
			expect(MeadowsTerrain.isWater(x, z)).toBe(false)
			expect(MeadowsTerrain.streamDistance(x, z) > 5).toBe(true)
			-- off every road, LANTERN_OFF past the edge of the road it lights (near a junction another road may
			-- pass closer to its centre line)
			expect(MeadowsTerrain.roadDistance(x, z) > 1.5).toBe(true)
			local own, ownD = 0, math.huge
			for ri, road in DATA.roads do
				local d = TerrainLayers.nearest(MeadowsTerrain.roadLine(ri), x, z) - road.width / 2
				if math.abs(d - Dressing.LANTERN_OFF) < math.abs(ownD - Dressing.LANTERN_OFF) then
					own, ownD = ri, d
				end
			end
			expect(math.abs(ownD - Dressing.LANTERN_OFF) < 0.5).toBe(true)
			-- its arm (local +X) and lamp lean over that road
			local r = math.rad(b.at.rot)
			local lx, lz = x + math.cos(r) * 1.1, z - math.sin(r) * 1.1
			local lampD = TerrainLayers.nearest(MeadowsTerrain.roadLine(own), lx, lz) - DATA.roads[own].width / 2
			expect(lampD < ownD - 1).toBe(true)
			-- the Blender lantern around the lamp
			local slot, lamp = false, false
			for _, kit in b.bp.kits do
				slot = slot or kit.key == "prop:lantern"
			end
			for _, piece in b.bp.pieces do
				lamp = lamp or piece.tag == "lamp"
			end
			expect(slot and lamp).toBe(true)
			-- clear of the signs, the portals and each other
			for _, sign in signs do
				expect(SignSpots.distance(sign, x, z) >= 4).toBe(true)
			end
			for _, p in Portals.onMap("meadows") do
				expect((x - p.x) ^ 2 + (z - p.z) ^ 2 >= 18 * 18).toBe(true)
			end
			for k = i + 1, #lanterns do
				local o = lanterns[k].at
				expect((x - o.x) ^ 2 + (z - o.z) ^ 2 >= 40 * 40).toBe(true)
			end
		end
	end)

	it("places gathering nodes by the areas' character", function()
		local counts: { [string]: number } = {}
		local nodes = MeadowsGen.nodes()
		for i, n in nodes do
			-- S134i: a hideout's own nodes stand by the hideout, not by the areas' character (tests/lairs.spec)
			local inLair = Lairs.at(DATA, n.x, n.z) ~= nil
			if not inLair then
				counts[n.kind] = (counts[n.kind] or 0) + 1
			end
			if n.kind ~= "fishing_meadows" then
				expect(MeadowsTerrain.walkable(n.x, n.z)).toBe(true)
				expect(AreaSpawns.nearRoad(DATA.roads, n.x, n.z, 4)).toBe(false)
			end
			for k = i + 1, #nodes do
				local o = nodes[k]
				-- R09: the Fisher's Haven's four places stand side by side on its jetty (Data/WorldModels fishing)
				local decks = WorldModels.deckSpotAt("meadows", n.x, n.z)
					and WorldModels.deckSpotAt("meadows", o.x, o.z)
				expect(decks ~= nil or (n.x - o.x) ^ 2 + (n.z - o.z) ^ 2 >= 23 * 23).toBe(true)
			end
			if inLair then
				continue
			elseif n.kind == "bush_nightshade" then
				expect(MeadowsTerrain.themeAt(n.x, n.z)).toBe("forest")
			elseif n.kind == "bush_moonpetal" then
				local near = MeadowsTerrain.streamDistance(n.x, n.z) < 26 or MeadowsTerrain.lakeDistance(n.x, n.z) < 26
				expect(near).toBe(true)
			end
		end
		expect(counts.vein_copper or 0).toBe(14)
		expect(counts.vein_iron or 0).toBe(12)
		expect(counts.bush_meadowsweet or 0).toBe(14)
		expect(counts.bush_nightshade or 0).toBe(10)
		expect(counts.bush_moonpetal or 0).toBe(8)
		expect(counts.fishing_meadows or 0).toBe(6) -- R09: the jetty's one by the shore became the haven's four
	end)

	it("gives the client life to animate and the map a sketch", function()
		local kinds: { [string]: number } = {}
		for _, p in MeadowsGen.life() do
			kinds[p.kind] = (kinds[p.kind] or 0) + 1
		end
		expect((kinds.perch or 0) >= 5).toBe(true)
		expect((kinds.sheep or 0) >= 1).toBe(true)
		expect((kinds.ducks or 0) >= 1).toBe(true)
		local shapes: { [string]: number } = {}
		for _, shape in MeadowsGen.sketch() do
			shapes[shape.c] = (shapes[shape.c] or 0) + 1
		end
		expect((shapes.building or 0) >= 8).toBe(true)
		expect((shapes.bridge or 0) >= 3).toBe(true)
		-- (2026-12-25: the Crows' Field's three fields went to Mill Vale; the farm's vegetable garden stays)
		expect((shapes.garden or 0) >= 1).toBe(true)
		expect(#MeadowsGen.trees() > 200).toBe(true)
	end)
end)

-- W28 (owner 2026-10-20: "green unrendered blobs on the Meadows"): foliage comes in clusters, never one bare green ball.
local function greenish(hex: string): boolean
	local r, g, b =
		tonumber(string.sub(hex, 2, 3), 16), tonumber(string.sub(hex, 4, 5), 16), tonumber(string.sub(hex, 6, 7), 16)
	return r ~= nil and g ~= nil and b ~= nil and g > r + 6 and g > b + 6
end

describe("Meadows foliage (W28)", function()
	it(
		"draws no lone green ball of 2.5 studs or more: every leafy prop is a cluster of at least three lumps",
		function()
			local bad: { string } = {}
			for _, b in MeadowsGen.all() do
				-- group by kit slot (a tree, a bush), the pieces outside any slot by Build
				local groups: { [string]: { n: number, big: number } } = {}
				for _, piece in b.bp.pieces do
					if piece.s == "ball" and greenish(piece.c) then
						local key = if piece.k then `{b.name}#{piece.k}` else b.name
						local g = groups[key] or { n = 0, big = 0 }
						g.n += 1
						g.big = math.max(g.big, piece.size[1], piece.size[2], piece.size[3])
						groups[key] = g
					end
				end
				for key, g in groups do
					if g.big >= 2.5 and g.n < 3 then
						table.insert(bad, `{key} ({g.n} ball, {g.big})`)
					end
				end
			end
			expect(table.concat(bad, ", ")).toBe("")
		end
	)

	it("has an asset kit model for every leafy tree and undergrowth slot of the Meadows", function()
		local missing: { [string]: boolean } = {}
		for _, b in MeadowsGen.all() do
			local leafy: { [number]: boolean } = {}
			for _, piece in b.bp.pieces do
				if piece.k and piece.s == "ball" and piece.m == "LeafyGrass" then
					leafy[piece.k] = true
				end
			end
			for k in leafy do
				local key = b.bp.kits[k].key
				local entry = KitData.slots[key]
				if not (entry and (entry :: any).grass) then
					missing[key] = true
				end
			end
		end
		local list = {}
		for key in missing do
			table.insert(list, key)
		end
		table.sort(list)
		expect(table.concat(list, ", ")).toBe("")
	end)
end)
