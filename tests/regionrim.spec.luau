--!strict
-- 2026-12-08 (owner: "the maps are all square"): the free edge of every shaped region (Logic/MapRim through
-- Logic/RegionTerrain, Data/Terrain/<map> `rim`): everything the map holds stays inside the land, the portals stand
-- in their canyons with a road leading to them, the cave mouths at the foot of the cliffs, the map's size holds the
-- land and its mountains.

local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local Maps = require("../src/shared/Data/Maps")
local Portals = require("../src/shared/Data/Portals")
local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
local Shapes = require("../src/shared/Data/Terrain")
local Test = require("./Test")
local WorldGen = require("../src/shared/Logic/WorldGen")

local describe, it, expect = Test.describe, Test.it, Test.expect

local MAPS: { string } = {}
for id, shape in Shapes.byMap do
	if shape.rim then
		table.insert(MAPS, id)
	end
end
table.sort(MAPS)

-- every point that must lie inside the land, with its margin and a label
local function points(mapId: string): { { any } }
	local out: { { any } } = {}
	local areas = Areas.square[mapId] -- (what stands on the map's lands: tests/lands, landgrounds and the lands' own specs)
	local map = assert(Maps.get(mapId), mapId)
	for _, g in AreaSpawns.region(areas, map.size) do
		table.insert(out, { g.position.x, g.position.z, 8, `group {g.id or "?"}` })
	end
	for name, s in areas.sites or {} do
		table.insert(out, { s.x, s.z, 6, `site {name}` })
	end
	for name, s in areas.npcSpots or {} do
		table.insert(out, { s.x, s.z, 6, `npc {name}` })
	end
	for _, a in areas.questAnchors or {} do
		table.insert(out, { a.x, a.z, 6, `anchor {a.id}` })
	end
	for _, c in areas.caves do
		table.insert(out, { c.x, c.z, 0, `cave {c.cave}` })
	end
	for _, r in Shapes.byMap[mapId].respawns do
		table.insert(out, { r.x, r.z, 8, "respawn" })
	end
	local gen = assert(WorldGen.get(mapId), mapId)
	for _, n in gen.nodes() do
		if math.max(math.abs(n.x), math.abs(n.z)) < map.size.x / 2 then -- (else on one of the map's lands: Logic/LandNodes)
			table.insert(out, { n.x, n.z, 4, `node {n.kind}` })
		end
	end
	for _, b in gen.all() do
		-- (2026-12-08: the walk-in caves run into the rock of the free edge, WorldGen/Tunnel)
		if b.tag ~= "trees" and not b.under then
			table.insert(out, { b.at.x, b.at.z, 0, `build {b.name}` })
		end
	end
	for _, t in gen.trees() do
		table.insert(out, { t.x, t.z, -((Shapes.byMap[mapId].rimTrees or 0) + 1), `tree {t.kind}` })
	end
	return out
end

describe("Free edge of the shaped regions (MapRim)", function()
	it("is set on every shaped region", function()
		expect(#MAPS).toBe(4) -- + Wybrzeże Mgieł (coast)
	end)

	for _, mapId in MAPS do
		local T = assert(RegionTerrain.get(mapId), mapId)
		local rim = assert(T.rim, "rim")

		it(`{mapId}: keeps everything of the map inside the land`, function()
			local bad: { string } = {}
			for _, p in points(mapId) do
				if not rim.inside(p[1], p[2], p[3]) then
					table.insert(
						bad,
						string.format("%s at %.0f, %.0f (s %.1f)", p[4], p[1], p[2], rim.signed(p[1], p[2]))
					)
				end
			end
			if #bad > 0 then
				print(`{mapId} outside the land:\n  ` .. table.concat(bad, "\n  "))
			end
			expect(#bad).toBe(0)
		end)

		it(`{mapId}: keeps the roads on the land`, function()
			local bad = 0
			for i, road in Areas.byMap[mapId].roads do
				local pts = road.points
				for k = 1, #pts - 3, 2 do
					for t = 0, 1, 0.1 do
						local x = pts[k] + (pts[k + 2] - pts[k]) * t
						local z = pts[k + 1] + (pts[k + 3] - pts[k + 1]) * t
						if not rim.inside(x, z, 2) then
							bad += 1
							print(string.format("%s road %d at %.0f, %.0f (s %.1f)", mapId, i, x, z, rim.signed(x, z)))
						end
					end
				end
			end
			expect(bad).toBe(0)
		end)

		it(`{mapId}: stands every portal in its canyon at the end of a road`, function()
			for _, portal in Portals.onMap(mapId) do
				if portal.kind ~= "portal" then
					continue
				end
				expect(rim.inside(portal.x, portal.z, 3)).toBe(true)
				-- walls of rock close by on both sides (the canyon) and the cliff behind
				expect(rim.signed(portal.x, portal.z) > -30).toBe(true)
				local near = math.huge
				for _, road in Areas.byMap[mapId].roads do
					local pts = road.points
					near = math.min(near, (pts[1] - portal.x) ^ 2 + (pts[2] - portal.z) ^ 2)
					near = math.min(near, (pts[#pts - 1] - portal.x) ^ 2 + (pts[#pts] - portal.z) ^ 2)
				end
				if math.sqrt(near) >= 30 then
					print(`{portal.id}: no road ends by the arch ({math.sqrt(near)})`)
				end
				expect(math.sqrt(near) < 30).toBe(true)
			end
		end)

		it(`{mapId}: opens the cave mouths at the foot of the cliffs`, function()
			for _, c in Areas.byMap[mapId].caves do
				local s = rim.signed(c.x, c.z)
				if s < -40 then
					print(`{mapId} cave {c.cave} {s} from the edge`)
				end
				expect(s < 0 and s > -40).toBe(true)
			end
		end)

		it(`{mapId}: sizes the map to its land and walls`, function()
			local map = assert(Maps.get(mapId), mapId)
			expect(map.size.x).toBe(T.HALF * 2)
			expect(map.size.z).toBe(T.HALF * 2)
			expect(#rim.walls() > 50).toBe(true)
			-- (the coast was born in the one world: its square never grew, its groups roll in the map's own)
			-- 2026-12-25: the Meadows' and the Duskwood's (and the Frost Peaks') grounds take the whole land (the bigger regions)
			local whole = mapId == "coast" or mapId == "meadows" or mapId == "duskwood" or mapId == "frostpeak"
			expect(Areas.byMap[mapId].spawnFrame).toBe(if whole then nil else 1600)
		end)
	end
end)
