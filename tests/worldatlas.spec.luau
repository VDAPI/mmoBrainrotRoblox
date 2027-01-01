--!strict
-- The one world map's marks (Logic/WorldAtlas, owner 2026-12-25: "czytelna i wiarygodna"): every mark lies on its
-- place in the game's data, a closer look shows more, and no icon or name covers another.

local AccountSchema = require("../src/shared/Logic/AccountSchema")
local Areas = require("../src/shared/Data/Areas")
local CharacterFactory = require("../src/shared/Logic/CharacterFactory")
local Maps = require("../src/shared/Data/Maps")
local Npcs = require("../src/shared/Data/Npcs")
local Outposts = require("../src/shared/Data/Outposts")
local T = require("./Test")
local WorldAtlas = require("../src/shared/Logic/WorldAtlas")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldMapView = require("../src/shared/Logic/WorldMapView")

local byKey: { [string]: WorldAtlas.Mark } = {}
for _, mark in WorldAtlas.marks() do
	byKey[mark.key] = mark
end

local function name(mark: WorldAtlas.Mark): (string, string?)
	return "Nazwa miejsca", if mark.lv then "10–20 lvl" else nil
end

local SCREENS = { { 1120, 700 }, { 780, 330 } }

T.describe("WorldAtlas", function()
	T.it("has one mark a key", function()
		local seen: { [string]: boolean } = {}
		for _, mark in WorldAtlas.marks() do
			T.expect(seen[mark.key] or mark.key).toBe(mark.key)
			seen[mark.key] = true
		end
	end)

	T.it("marks every place of the open world where the data has it", function()
		for _, id in WorldLayout.PROTO_OPEN do
			local at = Maps.origin(id) :: any
			if id ~= "city" then
				T.expect(byKey[`land:{id}`] ~= nil).toBe(true)
			end
			local data = Areas.byMap[id]
			if data then
				for _, area in data.areas do
					local mark = byKey[`area:{area.id}`]
					T.expect(if mark then area.id else `no mark: {area.id}`).toBe(area.id)
					T.expect((mark.lv :: any)[1]).toBe(area.lv[1])
					T.expect((mark.lv :: any)[2]).toBe(area.lv[2])
					-- its icon stands on its own ground
					local x, z = mark.x - at.x, mark.z - at.z
					local r = area.rect
					local on = x >= r[1] - 60 and x <= r[3] + 60 and z >= r[2] - 60 and z <= r[4] + 60
					T.expect(if on then area.id else `off its ground: {area.id}`).toBe(area.id)
				end
			end
			for _, npc in Npcs.list do
				if npc.map == id and not npc.decoration then
					local mark = byKey[`npc:{npc.id}`]
					T.expect(if mark then npc.id else `no mark: {npc.id}`).toBe(npc.id)
					T.expect(math.abs(mark.x - at.x - npc.position.x) < 0.01).toBe(true)
					T.expect(math.abs(mark.z - at.z - npc.position.z) < 0.01).toBe(true)
				end
			end
		end
		for _, post in Outposts.list do
			if post.map ~= "city" then
				local x, z = WorldMapView.toWorld(post.map, post.spot.x, post.spot.z)
				local mark = byKey[`village:{post.id}`]
				T.expect(if x then mark.x == x and mark.z == z else mark == nil).toBe(true)
			end
		end
	end)

	T.it("shows more the closer it is", function()
		T.expect(WorldAtlas.tierAt(0.05)).toBe(1)
		T.expect(WorldAtlas.tierAt(0.3)).toBe(2)
		T.expect(WorldAtlas.tierAt(1)).toBe(3)
		for _, mark in WorldAtlas.marks() do
			if mark.kind == "npc" or mark.kind == "building" then
				T.expect(mark.tier).toBe(3)
			elseif mark.kind == "city" or mark.kind == "land" then
				T.expect(mark.tier).toBe(1)
			end
		end
		local far = WorldAtlas.layout(WorldAtlas.marks(), { scale = 0.076, x = 700, z = -960, w = 1120, h = 700 }, name)
		local lands, icons = 0, 0
		for _, entry in far do
			lands += if entry.mark.kind == "land" then 1 else 0
			icons += if entry.icon then 1 else 0
		end
		T.expect(icons).toBe(1) -- the city alone
		T.expect(lands).toBe(#WorldLayout.PROTO_OPEN - 1)
	end)

	T.it("shows every level where to hunt: plates with levels, also from afar", function()
		for level = 1, 100 do
			local good: { [string]: boolean } = {}
			for _, mark in WorldAtlas.marks() do
				if WorldAtlas.good(mark, level) then
					good[mark.key] = true
				end
			end
			T.expect(next(good) ~= nil).toBe(true)
			local far = { scale = 0.076, x = 700, z = -960, w = 1120, h = 700, level = level }
			local seen = 0
			for _, entry in WorldAtlas.layout(WorldAtlas.marks(), far, name) do
				if entry.pill then
					local lv = entry.mark.lv :: { number }
					T.expect(entry.pill.text).toBe(`{lv[1]}–{lv[2]}`)
					T.expect(good[entry.mark.key]).toBe(true) -- from afar only these
					T.expect(entry.label ~= nil).toBe(entry.best == true) -- the one to go to first is named
					seen += 1
				end
			end
			T.expect(seen > 0).toBe(true)
			local r = WorldAtlas.goodGround(level, 0, 0, 1120, 700) :: { number }
			local held = 0
			for key in good do
				local g = byKey[key].rect :: { number }
				held += if g[1] >= r[1] and g[2] >= r[2] and g[3] <= r[3] and g[4] <= r[4] then 1 else 0
			end
			T.expect(held > 0).toBe(true)
			T.expect(WorldMapView.fit(r[3] - r[1], r[4] - r[2], 1120, 700) >= WorldAtlas.TIERS[2]).toBe(true)
		end
	end)

	T.it("lets no icon or name cover another, on a PC and a phone", function()
		for _, screen in SCREENS do
			for _, scale in { 0.09, 0.2, 0.34, 0.7, 1.2 } do
				for _, region in WorldMapView.regions() do
					local view =
						{ scale = scale, x = region.cx, z = region.cz, w = screen[1], h = screen[2], level = 5 }
					local boxes: { { number } } = {}
					for _, entry in WorldAtlas.layout(WorldAtlas.marks(), view, name) do
						local size, label = entry.icon, entry.label
						if size then
							table.insert(
								boxes,
								{ entry.x, entry.y, (if entry.pill then entry.pill.w else size) / 2, size / 2 }
							)
						end
						if label then
							table.insert(boxes, { label.x, label.y, label.w / 2, label.h / 2 })
						end
					end
					local clash = 0
					for i, a in boxes do
						for k = i + 1, #boxes do
							local b = boxes[k]
							if math.abs(a[1] - b[1]) < a[3] + b[3] and math.abs(a[2] - b[2]) < a[4] + b[4] then
								clash += 1
							end
						end
					end
					T.expect(clash).toBe(0)
				end
			end
		end
	end)

	T.it("puts no name under the window's panels, and still names the land", function()
		local panels = { { x0 = 634, y0 = 6, x1 = 720, y1 = 124 }, { x0 = 6, y0 = 6, x1 = 156, y1 = 44 } }
		for _, scale in { 0.2, 0.3, 0.55 } do
			for _, region in WorldMapView.regions() do
				local view = { scale = scale, x = region.cx, z = region.cz, w = 726, h = 348, panels = panels }
				local under, named = 0, false
				for _, entry in WorldAtlas.layout(WorldAtlas.marks(), view, name) do
					local label = entry.label
					named = named or label ~= nil and (entry.mark.kind == "land" or entry.mark.kind == "city")
					for _, p in (if label then panels else {}) :: { any } do
						local l = label :: WorldAtlas.Label
						if
							l.x - l.w / 2 < p.x1
							and l.x + l.w / 2 > p.x0
							and l.y - l.h / 2 < p.y1
							and l.y + l.h / 2 > p.y0
						then
							under += 1
						end
					end
				end
				T.expect(under).toBe(0)
				T.expect(named or region.id == "city").toBe(true)
			end
		end
	end)

	T.it("names the city from anywhere in it, also in a phone's low map under open filters", function()
		local panels = { { x0 = 540, y0 = 8, x1 = 728, y1 = 52 }, { x0 = 632, y0 = 150, x1 = 728, y1 = 194 } }
		for _, h in { 200, 275, 348 } do
			for _, at in { { 0, 0 }, { 0, 300 }, { 250, 380 }, { -380, 100 }, { 0, -400 } } do
				local view = { scale = 0.34, x = at[1], z = at[2], w = 736, h = h, panels = panels }
				local named = false
				for _, entry in WorldAtlas.layout(WorldAtlas.marks(), view, name) do
					named = named or entry.mark.kind == "city" and entry.label ~= nil
				end
				T.expect(named).toBe(true)
			end
		end
	end)
	T.it("lets the search show only places already found", function()
		local area = Areas.byMap.meadows.areas[1]
		local x, z = (area.rect[1] + area.rect[3]) / 2, (area.rect[2] + area.rect[4]) / 2
		-- owner 2026-12-29: hunting grounds and their monsters are never hidden
		T.expect(WorldAtlas.shows("area", area.id, "meadows", x, z, {})).toBe(true)
		T.expect(WorldAtlas.shows("monster", area.kinds[1], "meadows", x, z, {})).toBe(true)
		T.expect(WorldAtlas.shows("cave", "meadows_hideout", "meadows", 0, 0, {})).toBe(false)
		T.expect(WorldAtlas.shows("cave", "meadows_hideout", "meadows", 0, 0, { ["map:meadows"] = true })).toBe(true)
		T.expect(WorldAtlas.shows("npc", "any", "city", 0, 0, {})).toBe(true)
	end)

	T.it("hides exact places until they are found and keeps those of lands visited before", function()
		local area = byKey["cave:meadows_hideout"]
		T.expect(WorldAtlas.known(byKey["land:meadows"], {})).toBe(true)
		T.expect(WorldAtlas.known(byKey["area:meadows_banditroad"], {})).toBe(true)
		T.expect(WorldAtlas.known(area, {})).toBe(false)
		T.expect(WorldAtlas.known(area, { [area.key] = true })).toBe(true)
		T.expect(WorldAtlas.known(area, { ["map:meadows"] = true })).toBe(true)
		T.expect(WorldAtlas.known(area, { ["map:duskwood"] = true })).toBe(false)
		T.expect(table.find(WorldAtlas.finds(area.x, area.z, {}), area.key) ~= nil).toBe(true)
		T.expect(table.find(WorldAtlas.finds(area.x, area.z, { [area.key] = true }), area.key)).toBe(nil)
		T.expect(#WorldAtlas.finds(0, 0, {})).toBe(0)
	end)

	T.it("finds the same through the short list of places still to find", function()
		local found: { [string]: boolean } = { ["map:duskwood"] = true, ["cave:meadows_hideout"] = true }
		local left = WorldAtlas.unfound(found)
		T.expect(#left > 0 and #left < #WorldAtlas.unfound({})).toBe(true)
		for _, mark in WorldAtlas.marks() do
			T.expect(WorldAtlas.finds(mark.x, mark.z, found, left)).toEqual(WorldAtlas.finds(mark.x, mark.z, found))
		end
	end)

	T.it("finds a cave's way in from inside, by the key of its mark", function()
		for _, id in WorldLayout.PROTO_OPEN do
			local data = Areas.byMap[id]
			for _, entrance in if data then data.caves else {} do
				local key = WorldAtlas.caveFind(entrance.cave, {}) :: string
				T.expect(byKey[key].map).toBe(id)
				T.expect(byKey[key].secret).toBe(true)
				T.expect(WorldAtlas.caveFind(entrance.cave, { [key] = true })).toBe(nil)
				T.expect(WorldAtlas.caveFind(entrance.cave, { [`map:{id}`] = true })).toBe(nil)
			end
		end
		T.expect(WorldAtlas.caveFind("meadows_hideout", {})).toBe("cave:meadows_hideout")
		T.expect(string.sub(WorldAtlas.caveFind("meadows_cave", {}) :: string, 1, 5)).toBe("boss:")
		T.expect(WorldAtlas.caveFind("meadows", {})).toBe(nil)
		T.expect(WorldAtlas.caveFind("dungeon_meadows", {})).toBe(nil)
	end)

	T.it("an old save keeps the places of the lands it has been to, once", function()
		local visited = { city = true, meadows = true, meadows_hideout = true, duskwood_den = true, ashen = false }
		for _, schema in { 2, AccountSchema.CURRENT } do
			local data: any = {
				schema = schema,
				characters = { ["1"] = { id = "a", visitedMaps = table.clone(visited) } },
			}
			AccountSchema.migrate(data)
			local character = data.characters["1"]
			local expected = { ["map:city"] = true, ["map:meadows"] = true, ["cave:duskwood_den"] = true }
			T.expect(character.foundPlaces).toEqual(expected)
			T.expect(character.visitedMaps).toEqual(visited)
			-- a land visited since is found on the way, not at the next load
			character.visitedMaps.frostpeak = true
			AccountSchema.migrate(data)
			T.expect(character.foundPlaces).toEqual(expected)
		end
		local first: any = { characters = { ["1"] = { id = "a", visitedMaps = { meadows = true } } } } -- schema 1
		AccountSchema.migrate(first)
		T.expect(first.characters["1"].foundPlaces["map:meadows"]).toBe(true)
		for _, broken in { "none", "oops" } do
			local data: any = {
				schema = AccountSchema.CURRENT,
				characters = { ["1"] = { id = "a", visitedMaps = if broken == "oops" then broken else nil } },
			}
			AccountSchema.migrate(data)
			T.expect(data.characters["1"].foundPlaces).toEqual({})
		end
	end)

	T.it("a new character has found nothing, also after loads", function()
		local character = CharacterFactory.create("Warrior", "New", {
			newId = function()
				return "id"
			end,
			now = 0,
		})
		T.expect(character.foundPlaces).toEqual({})
		character.visitedMaps.meadows = true
		character.foundPlaces["cave:meadows_hideout"] = true
		local data: any = { schema = AccountSchema.CURRENT, characters = { ["1"] = character } }
		AccountSchema.migrate(data)
		T.expect(data.characters["1"].foundPlaces).toEqual({ ["cave:meadows_hideout"] = true })
	end)
end)
