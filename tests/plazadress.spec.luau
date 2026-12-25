--!strict
-- miasto R21 (2026-12-23, art/zespol/miasto/rynek-dodatki v3): the Hall of Fame's pavilion by the town hall and the
-- Rynek's planters (Logic/TownGen/Props): the writing surfaces and the plinths where the game writes and stands its
-- statues, the collision inside the models, the planters off the plinths, the NPCs and the way of the first steps.

local FameStatue = require("../src/shared/Logic/FameStatue")
local Kit = require("../src/shared/Data/Kit")
local KitCollision = require("../src/shared/Logic/KitCollision")
local Test = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownGen = require("../src/shared/Logic/TownGen")
local TownGeom = require("../src/shared/Logic/TownGeom")
local TownTerrain = require("../src/shared/Logic/TownTerrain")

local describe, it, expect = Test.describe, Test.it, Test.expect

local city, fame = Town.city, Town.fame
local hall: any = nil
local planters: { any } = {}
for _, b in TownGen.Props.all(city, TownTerrain.heightAt) do
	if b.name == "FameHall" then
		hall = b
	elseif string.find(b.name, "_planter", 1, true) then
		table.insert(planters, b)
	end
end

-- the map box of an unturned piece of a Build facing 0 or 180: x1, x2, y1, y2, z1, z2
local function boxOf(b: any, p: any): { number }
	local sign = if b.at.rot == 180 then -1 else 1
	local x, y, z = b.at.x + sign * p.p[1], b.at.y + p.p[2], b.at.z + sign * p.p[3]
	local w, h, d = p.size[1] / 2, p.size[2] / 2, p.size[3] / 2
	if p.s == "cyl" then
		w, h = h, w -- standing on its end
	end
	return { x - w, x + w, y - h, y + h, z - d, z + d }
end

describe("The Hall of Fame's pavilion (miasto R21)", function()
	it("keeps the writing surfaces of the old hall, out of the kit slot", function()
		assert(hall, "no FameHall")
		expect(#hall.bp.kits).toBe(1)
		expect(hall.bp.kits[1].key).toBe("prop:fameHall")
		local boards, plaques = {}, {}
		for _, p in hall.bp.pieces do
			if p.tag == "fameBoard" then
				table.insert(boards, p)
			elseif p.tag == "famePlinth" then
				table.insert(plaques, p)
			end
		end
		expect({ #boards, #plaques }).toEqual({ 1, 4 })
		expect({ boards[1].size, boards[1].p, boards[1].lod, boards[1].k == nil } :: any).toEqual({
			{ 12, 6, 0.4 },
			{ 0, 5, 0 },
			"shell",
			true,
		} :: any)
		for i, p in plaques do
			local spot = fame.plinths[i]
			local at = boxOf(hall, p)
			expect(p.k == nil).toBe(true)
			expect(p.size).toEqual({ 2.6, 1.3, 0.12 })
			expect((at[1] + at[2]) / 2).toBeNear(spot.x, 1e-6)
			expect((at[5] + at[6]) / 2).toBeNear(spot.z - 1.46, 1e-6) -- its face to the square
			-- nothing of the stand-in hides the writing
			for _, q in hall.bp.pieces do
				if q ~= p and q.lod == "shell" then
					local v = boxOf(hall, q)
					local before = v[1] < at[2] and v[2] > at[1] and v[3] < at[4] and v[4] > at[3] and v[5] < at[5]
					expect({ i, before } :: any).toEqual({ i, false } :: any)
				end
			end
		end
	end)

	it("carries the statues at their old height and collides inside the model", function()
		local anchor = Kit.slots["prop:fameHall"].city[1].anchor
		expect(anchor).toEqual({ 0, -4.79 })
		expect(KitCollision.modelCollides("prop:fameHall")).toBe(false)
		for _, spot in fame.plinths do
			local top = 0
			for _, p in hall.bp.pieces do
				local v = boxOf(hall, p)
				if p.col and v[1] <= spot.x and v[2] >= spot.x and v[5] <= spot.z and v[6] >= spot.z then
					top = math.max(top, v[4] - hall.at.y)
				end
			end
			expect(top).toBeNear(FameStatue.TOP, 1e-6)
			-- the ground the model takes for level
			expect(math.abs(TownTerrain.heightAt(spot.x, spot.z) - hall.at.y) < 0.05).toBe(true)
		end
		-- the model on the map: x 123.8..156.2, z 109.8..124.6 (its front to the square)
		for _, p in hall.bp.pieces do
			if p.lod == "shell" then
				local v = boxOf(hall, p)
				local inside = v[1] >= fame.board.x - 16.25
					and v[2] <= fame.board.x + 16.25
					and v[4] <= hall.at.y + 22.75
					and v[6] <= fame.board.z + 2.62
					and v[5] >= fame.board.z - 12.25
				expect(inside).toBe(true)
			end
		end
	end)
end)

describe("The Rynek's planters (miasto R21)", function()
	it("are eleven, the two models in turn, bench and bowl solid", function()
		-- 2026-12-24: and two more by the arena's forecourt
		-- 2026-12-25 (R32): and two under the cathedral's terrace
		-- 2026-12-25: six round the roundabout, two of the old ones left
		expect(#planters).toBe(11)
		local count: { [string]: number } = {}
		for _, b in planters do
			expect(#b.bp.kits).toBe(1)
			local key = b.bp.kits[1].key
			count[key] = (count[key] or 0) + 1
			expect(KitCollision.modelCollides(key)).toBe(false)
			local solid = 0
			for _, p in b.bp.pieces do
				if p.col and p.lod == "shell" then
					solid += 1
					local v = boxOf(b, p)
					expect(v[2] - v[1] <= 6 and v[6] - v[5] <= 6).toBe(true)
				end
			end
			expect(solid).toBe(3)
		end
		expect(count).toEqual({ ["prop:plazaPlanterA"] = 6, ["prop:plazaPlanterB"] = 5 })
	end)

	it("leave room to walk by the plinths, the NPCs and on the way from the start to the gate", function()
		for _, b in planters do
			local x, z = b.at.x, b.at.z
			local poly = TownGeom.rect(x, z, 6, 6, 0)
			local function gap(px: number, pz: number): number
				return if TownGeom.inPoly(poly, px, pz) then 0 else TownGeom.edgeDist(poly, px, pz)
			end
			for _, spot in fame.plinths do
				local dx = math.max(0, math.abs(x - spot.x) - 5.2)
				local dz = math.max(0, math.abs(z - spot.z) - 5.2)
				expect({ b.name, math.sqrt(dx * dx + dz * dz) >= 2.5 }).toEqual({ b.name, true })
			end
			for id, spot in Town.allNpcSpots() do
				expect({ b.name, id, gap(spot.x, spot.z) >= 4 } :: any).toEqual({ b.name, id, true } :: any)
			end
			for px = 106, 262, 2 do -- the Rynek's walk east from the start (12 wide)
				expect({ b.name, px, gap(px, city.spawn.z) >= 6 } :: any).toEqual({ b.name, px, true } :: any)
			end
		end
	end)
end)
