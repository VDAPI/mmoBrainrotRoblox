--!strict
-- 2026-12-16: whole Blender buildings in the city (Logic/ModelFrame, Logic/TownModels, Data/Town/models.luau).

local ModelFrame = require("../src/shared/Logic/ModelFrame")
local Town = require("../src/shared/Data/Town")
local TownModels = require("../src/shared/Logic/TownModels")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local function near(a: number, b: number): boolean
	return math.abs(a - b) < 1e-6
end

describe("Town models", function()
	it("turn Blender points into map points and back, the front facing the city's way", function()
		for _, rot in { 0, 90, 135, 180, 270 } do
			local place = { x = -100, z = 40, y = 5, rot = rot }
			local x, z = ModelFrame.point(place, 7, -12)
			local bx, by = ModelFrame.toLocal(place, x, z)
			expect(near(bx, 7) and near(by, -12)).toBe(true)
			-- Blender -Y is the front: a point ahead of the origin lies along (-sin rot, -cos rot)
			local fx, fz = ModelFrame.point(place, 0, -10)
			local r = math.rad(rot)
			expect(near(fx, place.x - 10 * math.sin(r)) and near(fz, place.z - 10 * math.cos(r))).toBe(true)
		end
	end)

	it("shape the ground: the grid's height inside, the plan's height again past the blend", function()
		for _, model in Town.models do
			local g = model.geo.grid
			local i, j = math.floor(g.nx / 2), math.floor(g.ny / 2)
			local x, z = ModelFrame.point(model, g.x0 + i * g.step, g.y0 + j * g.step)
			local h, inGrid = TownModels.ground(x, z, -50)
			expect(inGrid).toBe(true)
			expect(near(h :: number, model.y + g.h[j * g.nx + i + 1])).toBe(true)
			-- past the blend this model no longer shapes the ground (a neighbour's blend may: the arena's reaches the
			-- Champions' Square, 2026-12-16)
			local fx, fz = ModelFrame.point(model, g.x0 - g.step - model.blend - 4, g.y0 + j * g.step)
			local other = false
			for _, m in Town.models do
				if m ~= model then
					local og = m.geo.grid
					local bx, by = ModelFrame.toLocal(m, fx, fz)
					local dx = math.max(og.x0 - og.step - bx, 0, bx - og.x0 - og.nx * og.step)
					local dy = math.max(og.y0 - og.step - by, 0, by - og.y0 - og.ny * og.step)
					other = other or math.sqrt(dx * dx + dy * dy) < m.blend
				end
			end
			if not other then
				expect(TownModels.ground(fx, fz, -50) == nil or select(1, TownModels.ground(fx, fz, -50)) == -50).toBe(
					true
				)
			end
		end
	end)

	it("keep the NPCs of their building on its floor and its sign and arrival in front of it", function()
		for _, model in Town.models do
			-- a model stands for a generator's building (`special`) or for generated props (`props`)
			local special = Town.special(model.id)
			expect(special ~= nil or (model.special == nil and model.props ~= nil and #model.props > 0)).toBe(true)
			local ax, az = TownModels.arrive(model)
			expect(TownModels.inCore(ax, az)).toBe(false)
			local sx, sz = TownModels.sign(model)
			expect(TownModels.inCore(sx, sz)).toBe(false)
			for _, spot in Town.city.npcs do
				if spot.at == model.id then
					expect(TownModels.inCore(spot.x, spot.z)).toBe(true)
				end
			end
		end
	end)
end)
