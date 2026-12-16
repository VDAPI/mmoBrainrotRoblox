--!strict
-- R06 (2026-12-16): the Blender bridges (Data/Town/BridgeModels, tools/kit/bridge_models.py) fit the plan's bridges:
-- every bridge has a model with colours, the model spans the bridge, its deck meets the banks at the plan's y1 / y2,
-- the slabs carry the whole deck and the frame turns the model's east end onto the plan's +Z end.
local T = require("./Test")
local KitColors = require("../src/shared/Data/KitColors")
local ModelFrame = require("../src/shared/Logic/ModelFrame")
local Town = require("../src/shared/Data/Town")
local TownTerrain = require("../src/shared/Logic/TownTerrain")

local function deckAt(deck: { { number } }, x: number): number
	if x <= deck[1][1] then
		return deck[1][2]
	end
	for i = 2, #deck do
		local a, b = deck[i - 1], deck[i]
		if x <= b[1] then
			return a[2] + (b[2] - a[2]) * (x - a[1]) / (b[1] - a[1])
		end
	end
	return deck[#deck][2]
end

T.describe("BridgeModels", function()
	local city = Town.city

	T.it("gives every bridge of the plan a model with colours, and no model to a bridge that is not there", function()
		local ids: { [string]: boolean } = {}
		for _, b in city.bridges do
			ids[b.id] = true
			local m = Town.bridgeModels[b.id]
			T.expect(m ~= nil).toBe(true)
			T.expect(KitColors[m.model] ~= nil).toBe(true)
			T.expect(string.match(m.model, "^city_bridge_%l+_%d%d$") ~= nil).toBe(true)
		end
		for id in Town.bridgeModels do
			T.expect(ids[id]).toBe(true)
		end
	end)

	T.it("spans the bridge: the model's length is the plan's, its deck at least the plan's width wide", function()
		for _, b in city.bridges do
			local m = Town.bridgeModels[b.id]
			local lo, hi = m.box.min, m.box.max
			T.expect(math.abs((hi[1] - lo[1]) - b.len) <= 0.6).toBe(true)
			T.expect(math.abs(lo[1] + b.len / 2) <= 0.6 and math.abs(hi[1] - b.len / 2) <= 0.6).toBe(true)
			T.expect(hi[2] - lo[2] >= b.w - 0.1).toBe(true)
			-- the pivot on the water: the masonry reaches under it
			T.expect(lo[3] < 0).toBe(true)
			T.expect(m.half >= 1.5 and m.half <= b.w / 2).toBe(true)
		end
	end)

	T.it("meets the banks: the deck's ends lie at y1 / y2, the ground past them at the deck", function()
		for _, b in city.bridges do
			local m = Town.bridgeModels[b.id]
			local deck = m.deck
			T.expect(math.abs(deck[1][1] + b.len / 2) <= 0.6).toBe(true)
			T.expect(math.abs(deck[#deck][1] - b.len / 2) <= 0.6).toBe(true)
			T.expect(math.abs(deck[1][2] - (b.y1 :: number)) <= 0.15).toBe(true)
			T.expect(math.abs(deck[#deck][2] - (b.y2 :: number)) <= 0.15).toBe(true)
			for i = 2, #deck do
				T.expect(deck[i][1] > deck[i - 1][1]).toBe(true)
			end
			-- a step off either end onto the plan's ground (Logic/TownTerrain) is a step, not a climb or a drop
			local place = ModelFrame.bridge(b)
			for _, e in { -1, 1 } do
				local bx = e * (b.len / 2 + 1)
				local x, z = ModelFrame.point(place, bx, 0)
				T.expect(math.abs(TownTerrain.heightAt(x, z) - deckAt(deck, bx)) <= 1).toBe(true)
			end
		end
	end)

	T.it("carries the whole deck on slabs that follow the profile over the walkable strip", function()
		for _, b in city.bridges do
			local m = Town.bridgeModels[b.id]
			local slabs = {}
			for _, c in m.collide do
				if c.kind == "slab" then
					table.insert(slabs, c)
				else
					T.expect(c.kind).toBe("box")
					T.expect(c.x[2] > c.x[1] and c.y[2] > c.y[1] and c.z[2] > c.z[1]).toBe(true)
				end
			end
			T.expect(#slabs).toBe(#m.deck - 1)
			for i, s in slabs do
				T.expect(s.a[1]).toBe(m.deck[i][1])
				T.expect(s.b[1]).toBe(m.deck[i + 1][1])
				T.expect(math.abs(s.a[2] - deckAt(m.deck, s.a[1])) < 1e-6).toBe(true)
				T.expect(s.y[1] <= -m.half and s.y[2] >= m.half).toBe(true)
				-- walkable: no slab steeper than 40 degrees
				T.expect(math.abs(s.b[2] - s.a[2]) <= math.tan(math.rad(40)) * (s.b[1] - s.a[1])).toBe(true)
			end
		end
	end)

	T.it("turns the model's east end onto the plan bridge's local +Z end", function()
		for _, b in city.bridges do
			local place = ModelFrame.bridge(b)
			local r = math.rad(b.rot)
			local x, z = ModelFrame.point(place, b.len / 2, 0)
			T.expect(math.abs(x - (b.x + b.len / 2 * math.sin(r))) < 1e-6).toBe(true)
			T.expect(math.abs(z - (b.z + b.len / 2 * math.cos(r))) < 1e-6).toBe(true)
			-- Blender +y is north of the bridge axis (90 degrees counter-clockwise from the east end, seen from above)
			local nx, nz = ModelFrame.point(place, 0, 10)
			local ex, ez = b.len / 2 * math.sin(r), b.len / 2 * math.cos(r)
			T.expect(ex * (nz - b.z) - ez * (nx - b.x) < 0).toBe(true)
		end
	end)

	T.it("has a water wheel only on the Mill Bridge, turning about the bridge's cross axis", function()
		for id, m in Town.bridgeModels do
			T.expect(m.wheel ~= nil).toBe(id == "mostMlynski")
		end
		local wheel = Town.bridgeModels.mostMlynski.wheel :: any
		T.expect(wheel.r > 5 and wheel.r < 8).toBe(true)
	end)
end)
