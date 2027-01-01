--!strict
-- W02: the asset kit (Data/Kit, Logic/KitPick) and the kit slots of the generators (Logic/TownGen/Blueprint).

local Blueprint = require("../src/shared/Logic/TownGen/Blueprint")
local Horizons = require("../src/shared/Data/Horizons")
local CauldronShape = require("../src/shared/Logic/CauldronShape")
local Kit = require("../src/shared/Data/Kit")
local KitColors = require("../src/shared/Data/KitColors")
local KitPick = require("../src/shared/Logic/KitPick")
local KitSeat = require("../src/shared/Logic/KitSeat")
local LandGen = require("../src/shared/Logic/LandGen")
local Lands = require("../src/shared/Data/Lands")
local LotPads = require("../src/shared/Logic/LotPads")
local Maps = require("../src/shared/Data/Maps")
local Props = require("../src/shared/Logic/TownGen/Props")
local Spring = require("../src/shared/Logic/TownGen/Spring")
local Test = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownGen = require("../src/shared/Logic/TownGen")
local TownTerrain = require("../src/shared/Logic/TownTerrain")
local WorldGen = require("../src/shared/Logic/WorldGen")

local describe, it, expect = Test.describe, Test.it, Test.expect

local FOLDERS = { common = true }
for _, map in Maps.byId do
	FOLDERS[map.biome] = true
end

-- Every slot key the generators draw (W02 inventory; W12 the city), collected once.
local generated: { [string]: number } = {}
for _, b in TownGen.all(Town.city, TownTerrain.heightAt) do
	for _, slot in (b.bp :: any).kits do
		generated[slot.key] = (generated[slot.key] or 0) + 1
	end
end
-- 2026-12-08: the spring dressing (the maypole) is built apart from TownGen.all
for _, b in Spring.all(Town.city, TownTerrain.heightAt, false) do
	for _, slot in (b.bp :: any).kits do
		generated[slot.key] = (generated[slot.key] or 0) + 1
	end
end
-- 2026-12-16 (miasto R05): the market props stand where the city plan puts them (TownGen/Props.marketProp)
do
	local bp = Blueprint.new(1)
	for i, kind in Props.MARKET_KINDS do
		Props.marketProp(bp, kind, i * 12, 0, 0, 30)
	end
	for _, slot in bp.kits do
		generated[slot.key] = (generated[slot.key] or 0) + 1
	end
	-- and a stall of every kind the plan may list (Kit.stallKind: a `stall_herbs` before the plan has one)
	for id in Kit.stallKind do
		local key = assert(Props.stallKey(id), id)
		generated[key] = (generated[key] or 0) + 1
	end
end
for _, mapId in WorldGen.maps() do
	local gen = assert(WorldGen.get(mapId))
	for _, b in gen.all() do
		for _, slot in b.bp.kits do
			generated[slot.key] = (generated[slot.key] or 0) + 1
		end
	end
end

-- 2026-12-25: the lands round the city (the Crows' Field and its stubble stand on Mill Vale)
for _, land in Lands.list do
	for _, b in assert(LandGen.get(land.id), land.id).builds do
		for _, slot in (b.bp :: any).kits do
			generated[slot.key] = (generated[slot.key] or 0) + 1
		end
	end
end

describe("Asset kit data (W02)", function()
	it("names only slot keys the generators draw, fits and sizes in range", function()
		for key, entry in Kit.slots do
			expect(`{key} {generated[key] ~= nil}`).toBe(`{key} true`)
			expect(`{key} {entry.fit == "height" or entry.fit == "width"}`).toBe(`{key} true`)
			-- landmarks (W15: the Old Tree, 80) are the tallest models
			-- (miasto R37: the Rynek's floor is one flat model of the whole square)
			local most = if key == "prop:floorRynek" then 180 else 100
			expect(`{key} {entry.size > 0 and entry.size <= most}`).toBe(`{key} true`)
		end
	end)

	it("keeps every variant list on a biome of Data/Maps with sane weights, scales and names", function()
		for key, entry in Kit.slots do
			for biome, list in entry :: any do
				if biome == "fit" or biome == "size" then
					continue
				end
				local label = `{key}/{biome}`
				expect(`{label} {biome == "default" or biome == "town" or FOLDERS[biome] == true}`).toBe(`{label} true`)
				expect(`{label} {#list > 0}`).toBe(`{label} true`)
				for _, v in list :: { Kit.Variant } do
					local folder, prefab = string.match(v.model, "^(%l+)_([%l_]+)_%d%db?$") -- R05: city_stall_bread_01, R23: 04b
					if not folder then
						-- miasto R10: the art's names (tools/studio/sort_imports routes them to Kit.city)
						folder, prefab = string.match(v.model, "^(city)_(townhouse_[%w_]+)$")
					end
					if not folder then
						folder, prefab = string.match(v.model, "^(city)_(fill_%l+)$")
					end
					local ok = folder ~= nil
						and FOLDERS[folder] == true
						and prefab ~= nil
						and v.weight > 0
						and v.scale[1] >= 0.5
						and v.scale[2] <= 2
						and v.scale[1] <= v.scale[2]
						and (v.sink == nil or (v.sink > -0.1 and v.sink < 0.75)) -- R23: lilies afloat, boulders down to the pond's bed
						and (v.tint == nil or string.match(v.tint, "^#%x%x%x%x%x%x$") ~= nil)
					expect(`{label} {v.model} {ok}`).toBe(`{label} {v.model} true`)
				end
			end
		end
	end)
end)

describe("Blender kit models (miasto R03)", function()
	it("colours only models a slot uses, with hex colours, and keeps anchors small", function()
		local used: { [string]: boolean } = {}
		for key, entry in Kit.slots do
			for biome, list in entry :: any do
				if biome == "fit" or biome == "size" then
					continue
				end
				for _, v in list :: { Kit.Variant } do
					used[v.model] = true
					-- miasto R13: a model standing in for a variant until its import (city_tower_02, city_gate_02)
					local stand = v.fallback
					while stand do
						used[stand.model] = true
						stand = stand.fallback
					end
					if v.anchor then
						-- miasto R19: the Healing Stairs stand on their lowest step's edge, 14.2 off their middle
						local most = if key == "ramp:stairs" then 15 else 5
						local ok = #v.anchor == 2 and math.abs(v.anchor[1]) < most and math.abs(v.anchor[2]) < most
						expect(`{key} {v.model} anchor {ok}`).toBe(`{key} {v.model} anchor true`)
					end
				end
			end
		end
		-- R06 (2026-12-16): the Blender bridges are kit models placed by the plan (Data/Town/BridgeModels), not slots
		for _, bridge in Town.bridgeModels do
			used[bridge.model] = true
		end
		for _, h in Horizons.byMap do -- 2026-12-24: the horizon's mountains
			for _, mark in h.landmarks do
				used[mark.model] = true
			end
		end
		used[CauldronShape.MODEL] = true -- miasto R22: World/Cauldron
		used.city_signpost_04 = true -- miasto R23: World/Prefabs.signpost
		for model, colors in KitColors do
			expect(`{model} {used[model] == true}`).toBe(`{model} true`)
			for part, hex in colors do
				expect(`{model}.{part} {string.match(hex, "^#%x%x%x%x%x%x$") ~= nil}`).toBe(`{model}.{part} true`)
			end
		end
	end)
end)

describe("Market stalls of the Blender set (miasto R05)", function()
	it("maps a stall id to its kind's slot, the id's own word as a fallback, else none", function()
		expect(Props.stallKey("stall_bread")).toBe("prop:stallBread")
		expect(Props.stallKey("stall_merchant")).toBe("prop:stallGeneral")
		expect(Props.stallKey("stall_fish")).toBe("prop:stallFish")
		expect(Props.stallKey("stall_herbs")).toBe("prop:stallHerbs")
		expect(Props.stallKey("stall_pottery")).toBe("prop:stallPottery")
		expect(Props.stallKey("stall_bread_2")).toBe("prop:stallBread") -- R06: several stalls of a kind
		expect(Props.stallKey("stall_jewels")).toBe(nil)
		expect(Props.stallKey("hala")).toBe(nil)
	end)
end)

describe("Kit pick (W02)", function()
	it("is deterministic and depends on the position", function()
		local a = assert(KitPick.pick("tree:oak", "grass", 120.3, -455.7, 1.1))
		local b = assert(KitPick.pick("tree:oak", "grass", 120.3, -455.7, 1.1))
		expect(a.variant.model).toBe(b.variant.model)
		expect(a.size).toBe(b.size)
		expect(a.yaw).toBe(b.yaw)
		local models: { [string]: boolean } = {}
		for i = 1, 60 do
			local c = assert(KitPick.pick("tree:oak", "grass", i * 37.1, i * -13.3, 1))
			models[c.variant.model] = true
			expect(c.yaw >= 0 and c.yaw < 360).toBe(true)
		end
		local n = 0
		for _ in models do
			n += 1
		end
		expect(n >= 3).toBe(true)
	end)

	it("scales with the slot and stays inside the variant's range", function()
		local entry = Kit.slots["tree:pine"]
		for i = 1, 40 do
			local s = 0.8 + i * 0.01
			local c = assert(KitPick.pick("tree:pine", "grass", i * 11, i * 7, s))
			local extra = c.size / (entry.size * s)
			expect(extra >= c.variant.scale[1] - 1e-9 and extra <= c.variant.scale[2] + 1e-9).toBe(true)
		end
	end)

	it("leaves unknown keys and biomes without a list to the generator", function()
		expect(KitPick.pick("tree:nothing", "grass", 0, 0, 1) == nil).toBe(true)
		expect(KitPick.pick("tree:oak", "desert", 0, 0, 1) == nil).toBe(true)
	end)

	it("hashes into [0, 1) the same way for negative coordinates", function()
		for i = -20, 20 do
			local h = KitPick.hash("rock", i * 13.7, i * -9.1)
			expect(h >= 0 and h < 1).toBe(true)
		end
	end)
end)

describe("Kit slots of the generators (W02)", function()
	it("does not change the pieces a Blueprint draws", function()
		local function draw(slotted: boolean): { any }
			local bp = Blueprint.new(42)
			for i = 1, 5 do
				if slotted then
					bp:beginKit("rock", i, 0, 0, 1, "shell")
				end
				bp:box(1 + bp.rng:float(0, 1), 1, 1, i, 0.5, 0, { c = "#808080", m = "Slate", lod = "shell" })
				if slotted then
					bp:endKit()
				end
			end
			return bp.pieces
		end
		local plain, slotted = draw(false), draw(true)
		expect(#plain).toBe(#slotted)
		for i, p in plain do
			local q = slotted[i]
			expect(p.size[1]).toBe(q.size[1])
			expect(p.c).toBe(q.c)
			expect(p.k == nil).toBe(true)
			expect(q.k).toBe(i)
		end
	end)

	it("keeps nested slots in the outer one", function()
		local bp = Blueprint.new(1)
		bp:beginKit("tree:oak", 0, 0, 0, 1, "shell")
		bp:box(1, 1, 1, 0, 0, 0, { c = "#808080", m = "Wood" })
		bp:beginKit("rock", 0, 0, 0, 1, "shell")
		bp:box(1, 1, 1, 0, 0, 0, { c = "#808080", m = "Slate" })
		bp:endKit()
		bp:box(1, 1, 1, 0, 0, 0, { c = "#808080", m = "Wood" })
		bp:endKit()
		bp:box(1, 1, 1, 0, 0, 0, { c = "#808080", m = "Wood" })
		expect(#bp.kits).toBe(1)
		expect(bp.pieces[1].k).toBe(1)
		expect(bp.pieces[2].k).toBe(1)
		expect(bp.pieces[3].k).toBe(1)
		expect(bp.pieces[4].k == nil).toBe(true)
	end)

	it("marks the trees, bushes and rocks of every region", function()
		for _, key in { "tree:oak", "tree:pine", "rock", "under:bush", "tree:darkPine", "tree:snowPine" } do
			expect(`{key} {(generated[key] or 0) > 0}`).toBe(`{key} true`)
		end
	end)
end)

describe("Blender houses (miasto R10)", function()
	it("fits a footprint whole into the slot, stretches the front within its cap and keeps the street line", function()
		-- a 12 x 16 townhouse on a 14.7 x 17.4 lot: the depth limits the scale, the front stretches the rest
		local scale, stretch, back = KitSeat.houseFit({ 12, 16, 30 }, 14.7, 17.4, false, 1.35)
		expect(math.abs(scale - 17.4 / 16) < 1e-9).toBe(true)
		expect(math.abs(12 * scale * stretch - 14.7) < 1e-9).toBe(true)
		expect(back).toBe(0)
		-- an 8 x 12 cottage on a wide lot: the stretch stops at its cap, the yard stays at the sides
		local s2, t2 = KitSeat.houseFit({ 8, 12, 13 }, 15.4, 15.4, false, 1.2)
		expect(t2).toBe(1.2)
		expect(8 * s2 * t2 < 15.4).toBe(true)
		-- a square corner house a quarter turned on a deep lot: its front on the slot's front, the rest behind
		local s3, t3, b3 = KitSeat.houseFit({ 14, 14, 31.9 }, 12, 19, true, 1.1)
		expect(math.abs(s3 - 12 / 14) < 1e-9 and t3 == 1).toBe(true)
		-- the slot's front is its -Z: the house's front edge lies on it (2026-12-27: it stood back, its sign in the air)
		expect(math.abs(b3 - 14 * s3 / 2 - -19 / 2) < 1e-9).toBe(true)
	end)

	it("puts the narrow townhouse only on narrow fronts and the corner house on every corner lot", function()
		local narrow, wide = 0, 0
		for i = 1, 200 do
			local a = assert(KitPick.pick("house:burgher:2", "city", i * 7.3, i * -3.1, 17, 16.7))
			if a.variant.model == "city_townhouse_narrow_lt_01" then
				wide += 1
			end
			local b = assert(KitPick.pick("house:burgher:2", "city", i * 7.3, i * -3.1, 17, 11.7))
			if b.variant.model == "city_townhouse_narrow_lt_01" then
				narrow += 1
			end
		end
		expect(wide).toBe(0)
		expect(narrow > 30).toBe(true)
		local corners = 0
		for _, lot in Town.city.lots do
			local key = LotPads.kitKey(lot)
			if lot.corner then
				corners += 1
				expect(key).toBe(`house:corner:{lot.corner}`)
				expect(lot.style ~= "cottage").toBe(true)
			end
			local entry = assert(Kit.slots[key], key)
			for _, v in entry.city :: { Kit.Variant } do
				-- every Blender house closed by itself, its last (Quaternius) fallback closed by the plank core
				local old = assert(v.fallback, v.model)
				expect(v.closed == true and v.foot ~= nil and old.foot ~= nil and old.anchor ~= nil).toBe(true)
				local last = old -- miasto R29: until a new house is imported it is the older one of its kind, itself with a fallback
				while last.fallback do
					last = last.fallback
				end
				expect(last.plan ~= nil).toBe(true)
			end
		end
		expect(corners >= 4).toBe(true)
	end)
end)

describe("Data/Kit.importTurned (2026-12-24)", function()
	it("turns the city's Blender models, not the older packs with the turns read off the game", function()
		for _, id in { "city_gate_03", "city_wall_03", "city_streetlamp_01", "city_townhouse_3f" } do
			expect({ id, Kit.importTurned(id) }).toEqual({ id, true })
		end
		for _, id in { "city_house_01", "city_castle_01", "common_lantern_01", "common_spruce_01" } do
			expect({ id, Kit.importTurned(id) }).toEqual({ id, false })
		end
	end)
end)
