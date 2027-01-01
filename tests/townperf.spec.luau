--!strict
-- 2026-12-23 (miasto-plynnosc): the static load of the city (tools/TownCells: every Blender model imported), its sums
-- and the heaviest of eight points at graphics level low (phones) and high, each with about 10% headroom. A city
-- session that needs more raises the number on purpose (docs/DECYZJE.md says why); `lune run tools/town_perf.luau co`
-- shows what costs. Triangles are full detail; no frame rate is claimed from any of these.
local fs = require("@lune/fs")
local serde = require("@lune/serde")

local Config = require("../src/shared/Config")
local Kit = require("../src/shared/Data/Kit")
local KitCollision = require("../src/shared/Logic/KitCollision")
local KitPaint = require("../src/shared/Logic/KitPaint")
local KitShadow = require("../src/shared/Logic/KitShadow")
local Town = require("../src/shared/Data/Town")
local TownCells = require("../tools/TownCells")
local T = require("./Test")

local FIELDS = { "parts", "meshes", "tris", "shadows", "collide", "lights" }

type Budget = { [string]: number }
local BUDGETS: { [string]: Budget } = {
	-- R23: the fences and flowers are measured now (0 triangles before, unknown meshes), hence tris 2.36M -> 2.42M
	-- R24: the fields' models: meshes 21.7K -> 24.7K, tris 2.42M -> 2.69M over the whole city (each only within the detail
	-- radius; `low` and `high` as before)
	-- R28: houses along four bare lanes and the Rynek's new groups, up to 3% more triangles; the models' collision boxes
	-- went down by 4500 (`collide` 13.7K -> 9K over the city, 7.6K round one point)
	-- R30: 350 clumps on the paving's edges, three small shadowless meshes each, only within the near radius
	-- R32: tris 2.83M -> 2.84M: flower clumps instead of blocks in the townhouses' window boxes, two more houses
	-- R33: tris 2.84M -> 2.85M: 26 signs on the townhouses; R34: the inn's second garden, one light and a dozen boxes
	-- 2026-12-24: the meadow beyond the Merchant Gate (Data/Town/merchantMeadow), about 10K triangles; no point's sum moves
	-- R35: tris 2.861M -> 2.88M: the merchants' goods on the main streets, about 1.1K each, only within the near radius
	-- R36: tris +0.8% (2.91M): stone frames, shutters and quoins on the sides and backs of the townhouses, no new mesh
	-- R37: +6.4K: the stone drawing in the Rynek's floor, one model of three meshes; four
	-- lamps and four banners at the Merchant Gate, the garden by the Cathedral's stairs (+0.3% triangles, +0.3% meshes)
	-- R40: 165 clumps in heaps along the paved ways out of the five gates, near radius only: meshes +1.6%, tris +0.6%; no point's sum moves
	-- 2026-12-25: the postern's path to the larger Meadows: three lamps and a signpost
	city = { parts = 39600, meshes = 27450, tris = 2950000, shadows = 14300, collide = 9000, lights = 501 },
	-- miasto R31 (2026-12-24): the new scenes on the Rynek and the sets by the doors, +200 bodies and +50 shadows round one
	-- point (the targ)
	-- R32: the terrace wall round the cathedral's hill (8 meshes a piece), +1% round the targ
	-- (2026-12-25, with the world package merged in: 9307 meshes and 6804 shadows round the targ)
	-- 2026-12-25: floors that had no solid and the plaza's north flight step by step (collide +26 round the targ)
	low = { parts = 20900, meshes = 9345, tris = 1588000, shadows = 6830, collide = 7970, lights = 245 },
	-- R32: the second barge's lantern on the canal (lights 306 -> 307)
	high = { parts = 22400, meshes = 11000, tris = 1708000, shadows = 7510, collide = 7970, lights = 309 },
}

local items = TownCells.items()

local function over(name: string, sum: any, budget: Budget): { string }
	local out = {}
	for _, f in FIELDS do
		if sum[f] > budget[f] then
			table.insert(out, `{name}: {f} {sum[f]} > {budget[f]}`)
		end
	end
	return out
end

T.describe("The city's static load (miasto-plynnosc)", function()
	T.it("the whole city stays within its budget", function()
		T.expect(over("city", TownCells.sum(items), BUDGETS.city)).toEqual({})
	end)

	T.it("no point holds more than its budget on a phone and on a computer", function()
		local bad = {}
		for _, quality in { "low", "high" } do
			for _, p in TownCells.POINTS do
				for _, line in over(`{quality} {p.name}`, TownCells.at(items, p.x, p.z, quality), BUDGETS[quality]) do
					table.insert(bad, line)
				end
			end
		end
		T.expect(bad).toEqual({})
	end)

	T.it("every kit slot of the city has a measured model or one of the library packs", function()
		for _, item in items do
			if item.unknown > 0 then
				local pack = string.match(item.model or "", "^(%a+)_")
				local old = item.model == "city_postmill_01"
					or item.model == "city_ruin_01"
					or item.model == "city_statue_01"
					or item.model == "city_questboard_01"
					or item.model == "city_landmark_01"
				if pack == "city" and not old then
					error(`{item.model} is not in tools/kit/town_model_costs.json (python3 tools/kit/model_costs.py)`)
				end
			end
		end
	end)
end)

T.describe("The joined buildings (tools/kit/merge_meshes.py)", function()
	T.it("stand in the data, with the same triangles in far fewer meshes", function()
		local costs = serde.decode("json", fs.readFile("tools/kit/town_model_costs.json")) :: any
		local lighter: { [string]: string } = {}
		for _, model in Town.models do
			if model.geo.lighter then
				lighter[model.geo.lighter] = model.geo.model
			end
		end
		local function namesOf(cost: any): { string }
			local out = {}
			for _, mesh in cost.meshes do
				table.insert(out, mesh[1])
			end
			return out
		end
		local function triangles(name: string): number
			local n = 0
			for _, mesh in costs[name].meshes do
				n += mesh[2]
			end
			return n
		end
		local seen = 0
		for name, cost in costs do
			if string.sub(name, -6) == "_01_lt" then
				seen += 1
				local first = string.sub(name, 1, -4)
				T.expect(lighter[name]).toBe(first) -- town_models.py writes the data without the line: put it back
				T.expect(#cost.meshes * 2 < #costs[first].meshes).toBe(true)
				-- (the first one's row may come from the art, before the export's small cuts)
				T.expect(math.abs(triangles(name) / triangles(first) - 1) < 0.02).toBe(true)
			end
		end
		T.expect(seen > 0).toBe(true)
		-- the kit's (Data/Kit `joined`): each names its whole model as the fallback, in the same size and place
		local kit = 0
		for key, entry in Kit.slots :: any do
			for _, variant in entry.city or {} do
				local whole = variant.fallback
				local of, number = string.match(variant.model, "^(.+)_lt(_%d+)$")
				local merged = of and costs[variant.model].src == `art/zespol/miasto/do_importu/{variant.model}.glb`
				if not merged or not whole or whole.model ~= of .. number then
					continue
				end
				if not string.find(table.concat(namesOf(costs[variant.model]), " "), KitPaint.MERGED, 1, true) then
					continue
				end
				kit += 1
				-- (a stall's row is the art's, without the import's marker cube: 12 triangles)
				T.expect({ key, (triangles(variant.model) - triangles(whole.model)) % 12 }).toEqual({ key, 0 })
				T.expect(triangles(variant.model) - triangles(whole.model) <= 12).toBe(true)
				T.expect({ key, costs[variant.model].h }).toEqual({ key, costs[whole.model].h })
				T.expect(#costs[variant.model].meshes * 2 < #costs[whole.model].meshes).toBe(true)
				T.expect({ variant.scale[1], variant.sink, variant.turn })
					.toEqual({ whole.scale[1], whole.sink, whole.turn })
				-- its meshes are one piece each: it must not collide by them
				T.expect({ key, KitCollision.modelCollides(key) }).toEqual({ key, false })
			end
		end
		T.expect(kit >= 12).toBe(true)
	end)
end)

T.describe("The city's small props (miasto-plynnosc)", function()
	T.it("wait for a radius between the ornaments' and the buildings' detail", function()
		for _, level in { "low", "mid", "high" } do
			local near = (Config.TownNearRadius :: any)[level]
			T.expect(near > (Config.TownFineRadius :: any)[level]).toBe(true)
			T.expect(near < (Config.TownDetailRadius :: any)[level]).toBe(true)
		end
		for key in Kit.NEAR do
			if not Kit.slots[key] then
				error(`Kit.NEAR: no slot {key}`)
			end
		end
	end)

	T.it("a skin casts no shadow and does not collide, a wall does both", function()
		T.expect(KitShadow.casts("mur_mech__Grass")).toBe(false)
		T.expect(KitShadow.casts("mur_k_mid__Slate")).toBe(true)
		T.expect(KitShadow.casts("Canopy")).toBe(true)
		T.expect(KitCollision.meshCollides("t3f_tynk_brud__Plaster")).toBe(false)
		T.expect(KitCollision.meshCollides("t3f_tynk__Plaster")).toBe(true)
		T.expect(KitCollision.meshCollides("well_woda__Glass")).toBe(true)
		T.expect(KitCollision.meshCollides("Wall")).toBe(true)
	end)
end)
