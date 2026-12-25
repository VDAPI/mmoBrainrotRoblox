--!strict
-- The wilds' herds (Data/Wilds, Logic/WildHerds, the generated Data/WildRoutes): routes up to date with the land,
-- monsters on every side of the city, nobody's home or field walked over, the density a player meets.
local T = require("./Test")
local Lands = require("../src/shared/Data/Lands")
local Maps = require("../src/shared/Data/Maps")
local Monsters = require("../src/shared/Data/Monsters")
local Spawns = require("../src/shared/Data/Spawns")
local WildHerds = require("../src/shared/Logic/WildHerds")
local WildRoutes = require("../src/shared/Data/WildRoutes")
local Wilds = require("../src/shared/Data/Wilds")

local HINT = "run `lune run tools/wilds_gen.luau`"

T.describe("The wilds", function()
	T.it("every ground has herds of its level's kinds", function()
		for _, g in Wilds.grounds do
			T.expect({ g.id, #(WildRoutes[g.id] or {}) > 0 }).toEqual({ g.id, true })
			for _, id in g.kinds do
				local def = assert(Monsters.get(id), id)
				T.expect({ g.id, id, def.levels.min <= g.lv[2] and def.levels.max >= g.lv[1] })
					.toEqual({ g.id, id, true })
			end
		end
		for id in WildRoutes do
			local known = false
			for _, g in Wilds.grounds do
				known = known or g.id == id
			end
			T.expect({ id, known }).toEqual({ id, true })
		end
	end)

	T.it("every rest point still stands on free ground: " .. HINT, function()
		for _, g in Wilds.grounds do
			local ground = WildHerds.groundOf(g)
			for _, herd in WildRoutes[g.id] or {} do
				for _, p in herd.points do
					if not ground.rest(p[1], p[2]) then
						error(`{herd.id} at {p[1]}, {p[2]}: {HINT}`)
					end
				end
				local at = herd.points[1]
				T.expect({ herd.id, math.abs(ground.height(at[1], at[2]) - herd.y) <= 1.5 }).toEqual({ herd.id, true })
			end
		end
	end)

	T.it("has monsters on every side of the city, its herds in Data/Spawns once each", function()
		local side = { north = 0, west = 0, south = 0, southeast = 0 }
		local OF = { foothills = "north", sheepdowns = "west", millvale = "south", banditlands = "southeast" }
		local seen: { [string]: boolean } = {}
		for _, mapId in { "meadows", "coast" } do
			local o = assert(Maps.origin(mapId), mapId)
			for _, s in Spawns.byMap[mapId] do
				-- (2026-12-25: hunting grounds stand on the lands now, the herds walk between them)
				local land = Lands.at(o.x + s.position.x, o.z + s.position.z)
				if land and OF[land.id] then
					side[OF[land.id]] += 1
				end
				if string.sub(s.id, 1, 5) ~= "wild_" then
					continue
				end
				T.expect({ s.id, seen[s.id] }).toEqual({ s.id, nil })
				seen[s.id] = true
				T.expect({ s.id, s.herdRoute ~= nil, s.areaId }).toEqual({ s.id, true, nil })
			end
		end
		for name, n in side do
			T.expect({ name, n >= 10 }).toEqual({ name, true })
		end
	end)

	T.it("stays loose: at most 70 of its monsters within the wake radius of any herd", function()
		for _, mapId in { "meadows", "coast" } do
			local list = {}
			for _, s in Spawns.byMap[mapId] do
				if string.sub(s.id, 1, 5) == "wild_" then
					table.insert(list, s)
				end
			end
			for _, a in list do
				local n = 0
				for _, b in list do
					if (a.position.x - b.position.x) ^ 2 + (a.position.z - b.position.z) ^ 2 <= 300 ^ 2 then
						n += Wilds.size[2]
					end
				end
				T.expect({ a.id, n <= 70 }).toEqual({ a.id, true })
			end
		end
	end)
end)

return nil
