--!strict
-- 2026-12-16: whole Blender buildings in the city (Logic/ModelFrame, Logic/TownModels, Data/Town/models.luau).

local ModelFrame = require("../src/shared/Logic/ModelFrame")
local SignSpots = require("../src/shared/Logic/SignSpots")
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
			-- the node nearest the middle that the model shapes (2026-12-16 miasto-R03: NONE nodes are the plan's), with
			-- its four cells the model's own
			local i, j = math.floor(g.nx / 2), math.floor(g.ny / 2)
			local function own(a: number, b: number): boolean
				for di = -1, 0 do
					for dj = -1, 0 do
						local v = g.h[(b + dj) * g.nx + a + di + 1]
						if v == nil or v <= -900 then
							return false
						end
					end
				end
				return true
			end
			local best = math.huge
			for a = 1, g.nx - 1 do
				for b = 1, g.ny - 1 do
					local d = (a - g.nx / 2) ^ 2 + (b - g.ny / 2) ^ 2
					if own(a, b) and own(a + 1, b + 1) and d < best then
						best, i, j = d, a, b
					end
				end
			end
			local x, z = ModelFrame.point(model, g.x0 + i * g.step, g.y0 + j * g.step)
			local h, inGrid = TownModels.ground(x, z, -50)
			expect(inGrid).toBe(true)
			expect(near(h :: number, model.y + g.h[j * g.nx + i + 1])).toBe(true)
			-- past the blend this model no longer shapes the ground (a neighbour's blend may: the arena's reaches the
			-- Champions' Square, 2026-12-16)
			local fx, fz = ModelFrame.point(model, g.x0 - g.step - model.blend - 4, g.y0 + j * g.step)
			-- (unless another model's grid reaches there: miasto-R03 has neighbours)
			local other = false
			for _, m2 in Town.models do
				local g2 = m2.geo.grid
				local bx, by = ModelFrame.toLocal(m2, fx, fz)
				local pad = g2.step + m2.blend
				if
					m2 ~= model
					and bx >= g2.x0 - pad
					and bx <= g2.x0 + (g2.nx - 1) * g2.step + pad
					and by >= g2.y0 - pad
					and by <= g2.y0 + (g2.ny - 1) * g2.step + pad
				then
					other = true
				end
			end
			if not other then
				local fh = TownModels.ground(fx, fz, -50)
				expect(fh == nil or fh == -50).toBe(true)
			end
		end
	end)

	it("keep the NPCs of their building on its floor and its sign and arrival in front of it", function()
		for _, model in Town.models do
			-- a model stands for a special building of the plan, or (miasto-R03) for a place of its own
			if model.special then
				expect(Town.special(model.id) ~= nil).toBe(true)
			end
			local ax, az = TownModels.arrive(model)
			expect(TownModels.inCore(ax, az)).toBe(false)
			local sx, sz = TownModels.sign(model)
			expect(TownModels.inCore(sx, sz)).toBe(false)
			-- 2026-12-16 (Studio, plan B): the sign stands beside the stairs, its board never in the way in
			if not model.noSign then
				local p = (model :: any).sign or model.geo.sign
				local r = TownModels.entranceLane(model)
				local half = SignSpots.BOARD_W / 2
				local inLane = p[1] + half > r[1] - 0.5
					and p[1] - half < r[3] + 0.5
					and p[2] > r[2] - 0.5
					and p[2] < r[4] + 0.5
				expect({ model.id, "sign in the way in", inLane }).toEqual({ model.id, "sign in the way in", false })
			end
			for _, spot in Town.city.npcs do
				if spot.at == model.id then
					expect(TownModels.inCore(spot.x, spot.z)).toBe(true)
				end
			end
		end
	end)
end)
