--!strict
-- The one world map's marks (Logic/WorldAtlas, owner 2026-12-25: "czytelna i wiarygodna"): every mark lies on its
-- place in the game's data, a closer look shows more, and no icon or name covers another.

local Areas = require("../src/shared/Data/Areas")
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

	T.it("lets no icon or name cover another, on a PC and a phone", function()
		for _, screen in SCREENS do
			for _, scale in { 0.09, 0.2, 0.34, 0.7, 1.2 } do
				for _, region in WorldMapView.regions() do
					local view = { scale = scale, x = region.cx, z = region.cz, w = screen[1], h = screen[2] }
					local boxes: { { number } } = {}
					for _, entry in WorldAtlas.layout(WorldAtlas.marks(), view, name) do
						local size, label = entry.icon, entry.label
						if size then
							table.insert(boxes, { entry.x, entry.y, size / 2, size / 2 })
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

	T.it("hides exact places until they are found and keeps those of lands visited before", function()
		local area = byKey["area:meadows_banditroad"] or byKey[`area:{Areas.byMap.meadows.areas[1].id}`]
		T.expect(WorldAtlas.known(byKey["land:meadows"], {})).toBe(true)
		T.expect(WorldAtlas.known(area, {})).toBe(false)
		T.expect(WorldAtlas.known(area, { [area.key] = true })).toBe(true)
		T.expect(WorldAtlas.known(area, { ["map:meadows"] = true })).toBe(true)
		T.expect(WorldAtlas.known(area, { ["map:duskwood"] = true })).toBe(false)
		T.expect(table.find(WorldAtlas.finds(area.x, area.z, {}), area.key) ~= nil).toBe(true)
		T.expect(table.find(WorldAtlas.finds(area.x, area.z, { [area.key] = true }), area.key)).toBe(nil)
		T.expect(#WorldAtlas.finds(0, 0, {})).toBe(0)
	end)
end)
