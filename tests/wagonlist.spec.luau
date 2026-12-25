--!strict
-- Map thread (audit R01 teleporty P1 + P4): the travel window's list (Logic/WagonList): regions in order, the row
-- states and reasons, the default choice (★ for the level), the route strip's geometry and the map symbols.

local Maps = require("../src/shared/Data/Maps")
local Outposts = require("../src/shared/Data/Outposts")
local T = require("./Test")
local WagonList = require("../src/shared/Logic/WagonList")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local function done(ids: { string }): any
	local out: { [string]: boolean } = {}
	for _, id in ids do
		out[id] = true
	end
	return { side = { active = {}, done = out } }
end

local ALL = done({
	"wagon_meadows",
	"wagon_haven",
	"wagon_mill",
	"wagon_duskwood",
	"wagon_ashen",
	"wagon_frostpeak",
	"wagon_coast",
	"wagon_canyon",
	"wagon_lumber",
	"wagon_ember",
	"wagon_hunters",
})

local function rowOf(groups: { WagonList.Group }, id: string): WagonList.Row?
	for _, group in groups do
		for _, row in group.rows do
			if row.id == id then
				return row
			end
		end
	end
	return nil
end

T.describe("WagonList: groups", function()
	T.it("lists every outpost once, grouped by region in Data/Outposts order", function()
		local groups = WagonList.build("city_stable", ALL, 1000, 50, true)
		local seen, order = 0, {}
		for _, group in groups do
			table.insert(order, group.map)
			seen += #group.rows
		end
		T.expect(seen).toBe(#Outposts.list)
		T.expect(order[1]).toBe("city")
		local maps: { [string]: boolean } = {}
		for _, map in order do
			T.expect(maps[map]).toBeNil()
			maps[map] = true
		end
	end)

	T.it("gives regions their level range, the city none", function()
		local groups = WagonList.build("city_stable", ALL, 1000, 50, true)
		for _, group in groups do
			local map = Maps.get(group.map) :: Maps.MapDef
			if group.map == "city" then
				T.expect(group.min).toBeNil()
			else
				T.expect(group.min).toBe(map.minLevel)
				T.expect(group.max).toBe(map.maxLevel)
			end
		end
	end)
end)

T.describe("WagonList: rows", function()
	T.it("marks the current outpost and never offers it", function()
		local groups = WagonList.build("meadows_post", ALL, 1000, 50, true)
		local here = rowOf(groups, "meadows_post") :: WagonList.Row
		T.expect(here.here).toBe(true)
		T.expect(here.ok).toBe(false)
		T.expect(here.reason).toBe("here")
	end)

	T.it("greys a road not cleared yet with its reason", function()
		local groups = WagonList.build("city_stable", done({ "wagon_meadows" }), 1000, 50, true)
		local closed = rowOf(groups, "duskwood_settlement") :: WagonList.Row
		T.expect(closed.open).toBe(false)
		T.expect(closed.ok).toBe(false)
		T.expect(closed.reason).toBe("closed")
		T.expect((rowOf(groups, "meadows_post") :: WagonList.Row).ok).toBe(true)
	end)

	T.it("says when the gold is short but keeps the row open", function()
		local groups = WagonList.build("city_stable", ALL, 0, 50, true)
		local row = rowOf(groups, "meadows_post") :: WagonList.Row
		T.expect(row.ok).toBe(false)
		T.expect(row.reason).toBe("gold")
		T.expect(row.price >= Outposts.PRICE.min).toBe(true)
	end)

	T.it("has a locale key for every reason", function()
		for _, key in WagonList.REASON_KEYS do
			T.expect((pl :: any)[key] ~= nil and (en :: any)[key] ~= nil).toBe(true)
		end
	end)
end)

T.describe("WagonList: default choice", function()
	T.it("stars the open outpost of the level's region", function()
		local groups, default = WagonList.build("city_stable", ALL, 1000, 50, true)
		local row = rowOf(groups, default or "") :: WagonList.Row
		T.expect(row ~= nil).toBe(true)
		T.expect(row.star).toBe(true)
		local map = Maps.get(row.map) :: Maps.MapDef
		T.expect(50 >= map.minLevel and 50 <= map.maxLevel).toBe(true)
	end)

	T.it("falls back to the first ride that can be taken", function()
		local _, default = WagonList.build("meadows_post", done({ "wagon_meadows" }), 1000, 99, true)
		T.expect(default).toBe("city_stable")
	end)

	T.it("chooses nothing when no ride can be taken", function()
		local _, default = WagonList.build("city_stable", done({}), 1000, 5, true)
		T.expect(default).toBeNil()
	end)

	T.it("never stars the current outpost", function()
		local groups = WagonList.build("ashen_oasis", ALL, 1000, 50, true)
		T.expect((rowOf(groups, "ashen_oasis") :: WagonList.Row).star).toBe(false)
	end)
end)

T.describe("WagonList: surroundings, route strip, symbols", function()
	T.it("knows the levels round a region outpost, none in the city", function()
		T.expect(WagonList.nearby("city_stable")).toBeNil()
		local near = WagonList.nearby("meadows_post")
		T.expect(near ~= nil).toBe(true)
		if near then
			T.expect(near.min <= near.max).toBe(true)
			T.expect((pl :: any)[near.nearKey] ~= nil).toBe(true)
		end
	end)

	T.it("puts every outpost inside the strip's box", function()
		local view = WagonList.view(true)
		T.expect(view.aspect > 0).toBe(true)
		T.expect(#view.maps >= 2).toBe(true)
		for _, outpost in Outposts.list do
			local p = view.points[outpost.id]
			T.expect(p ~= nil).toBe(true)
			if p then
				T.expect(p.u).toBeBetween(0, 1)
				T.expect(p.v).toBeBetween(0, 1)
			end
		end
	end)

	T.it("shows outposts on their maps", function()
		local marks = WagonList.markers("meadows", done({}), true)
		T.expect(#marks).toBe(4) -- the merchant post, the Fisher's Haven, the Mill Village and the canyon's hamlet
		T.expect(marks[1].id).toBe("meadows_post")
		T.expect(marks[1].open).toBe(false)
		T.expect(marks[2].id).toBe("fisher_haven")
		T.expect(marks[2].open).toBe(false)
		T.expect(WagonList.markers("meadows", done({ "wagon_haven" }), true)[2].open).toBe(true)
		T.expect(marks[3].id).toBe("mill_village")
		T.expect(marks[4].id).toBe("canyon_hamlet")
		for map, id in { duskwood = "lumber_hamlet", ashen = "ember_caravanserai", frostpeak = "hunters_camp" } do
			local own = WagonList.markers(map, done({}), true)
			T.expect({ #own, own[2].id }).toEqual({ 2 :: any, id })
		end
		T.expect(WagonList.markers("city", done({}), true)[1].open).toBe(true)
	end)
end)
