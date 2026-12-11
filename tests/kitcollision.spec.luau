--!strict
-- 2026-12-09 (owner: floating on invisible things in the city): who collides when a kit model replaces a Blueprint
-- slot (Logic/KitCollision, Util/BlueprintBuild.fitCollision), and the horizon's rocks are crags, not boxes.

local fs = require("@lune/fs")

local HorizonGen = require("../src/shared/Logic/HorizonGen")
local Horizons = require("../src/shared/Data/Horizons")
local Kit = require("../src/shared/Data/Kit")
local KitCollision = require("../src/shared/Logic/KitCollision")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local function box(x0: number, y0: number, z0: number, x1: number, y1: number, z1: number): KitCollision.Box
	return { min = { x0, y0, z0 }, max = { x1, y1, z1 } }
end

describe("KitCollision", function()
	it(
		"makes buildings and props collide through their model, trees, walls and bridges through their pieces",
		function()
			local houses = 0
			for key in Kit.slots do
				if string.sub(key, 1, 6) == "house:" then
					houses += 1
					expect(`{key} {KitCollision.modelCollides(key)}`).toBe(`{key} true`)
				end
			end
			expect(houses > 0).toBe(true)
			-- owner 2026-12-09: walked into the Blender post mill (the generator's mill was an open trestle)
			expect(KitCollision.modelCollides("prop:postMill")).toBe(true)
			expect(KitCollision.modelCollides("landmark:mageTower")).toBe(true)
			expect(KitCollision.modelCollides("rock")).toBe(true)
			-- a crown must not hold a player; walkways and openings are the generator's
			expect(KitCollision.modelCollides("tree:oak")).toBe(false)
			expect(KitCollision.modelCollides("under:bush")).toBe(false)
			expect(KitCollision.modelCollides("wall:segment")).toBe(false)
			expect(KitCollision.modelCollides("prop:woodBridge")).toBe(false)
			expect(KitCollision.modelCollides("landmark:meadowsGate")).toBe(false)
			for _, prefix in Kit.KEEP_PIECES do
				local found = false
				for key in Kit.slots do
					found = found or string.sub(key, 1, #prefix) == prefix
				end
				expect(`{prefix} {found}`).toBe(`{prefix} true`)
			end
		end
	)

	it("drops hidden pieces over the model's top or beside it, keeps those inside", function()
		local model = box(-5, 0, -5, 5, 12, 5)
		-- a wall inside the model
		expect(KitCollision.keepPiece(box(-4.5, 0, -4.5, 4.5, 9, -4), model)).toBe(true)
		-- a trunk at the foot
		expect(KitCollision.keepPiece(box(-0.5, -1, -0.5, 0.5, 6, 0.5), model)).toBe(true)
		-- the generator's third floor and roof over a two-floor model: players stood on it in mid-air
		expect(KitCollision.keepPiece(box(-5, 10, -5, 5, 20, 5), model)).toBe(false)
		expect(KitCollision.keepPiece(box(-1, 13, -1, 1, 14, 1), model)).toBe(false)
		-- a piece standing beside the model (an invisible wall in the street)
		expect(KitCollision.keepPiece(box(8, 0, -2, 10, 6, 2), model)).toBe(false)
		-- a long beam far past the side
		expect(KitCollision.keepPiece(box(-3, 4, -1, 14, 5, 1), model)).toBe(false)
		-- eaves just past the wall
		expect(KitCollision.keepPiece(box(-5.6, 9, -5.6, 5.6, 11.5, 5.6), model)).toBe(true)
	end)

	it("measures a turned piece's world box", function()
		-- 90 degrees around Y: the X and Z sides swap
		local r = { 0, 0, 1, 0, 1, 0, -1, 0, 0 }
		local b = KitCollision.aabb({ 10, 0, 0 }, r, { 4, 1, 0.5 })
		expect(math.abs(b.min[1] - 9.5) < 1e-9 and math.abs(b.max[1] - 10.5) < 1e-9).toBe(true)
		expect(math.abs(b.min[3] + 4) < 1e-9 and math.abs(b.max[3] - 4) < 1e-9).toBe(true)
	end)

	it("is wired into the Blueprint build and audited after the world is built", function()
		local build = fs.readFile("src/shared/Util/BlueprintBuild.luau")
		expect(string.find(build, "BlueprintBuild.fitCollision(placedModel", 1, true) ~= nil).toBe(true)
		expect(string.find(build, "KitCollision.keepPiece", 1, true) ~= nil).toBe(true)
		expect(string.find(build, "KitAssets.solidOk(placement.template)", 1, true) ~= nil).toBe(true)
		local world = fs.readFile("src/server/World/WorldBuilder.luau")
		expect(string.find(world, "WorldBuilder.auditInvisible(root)", 1, true) ~= nil).toBe(true)
		expect(string.find(world, "stashWorkFolders()", 1, true) ~= nil).toBe(true)
	end)
end)

describe("House doors", function()
	it("closes every whole-house model: a plan for its door block and core, measured on the model", function()
		for key, entry in Kit.slots do
			if string.sub(key, 1, 6) == "house:" then
				for biome, list in entry do
					if type(list) == "table" then
						for _, variant in list do
							local plan = variant.plan
							expect(`{key} {biome} {variant.model} {plan ~= nil}`).toBe(
								`{key} {biome} {variant.model} true`
							)
							if plan then
								-- the door's module is within the front's modules, the house deeper than its core inset
								expect(math.abs(plan.door) <= plan.w / 2 - 1 and plan.floors >= 1).toBe(true)
								expect(plan.d > 2 * Kit.doorLeaf.core.insetFront).toBe(true)
							end
						end
					end
				end
			end
		end
		local look = Kit.doorLeaf
		-- the door block's back is behind the core's front (no gap between them), the core inside the walls
		expect(look.inset + look.depth > look.core.insetFront).toBe(true)
		expect(look.core.inset > look.overhang and look.core.insetFront > look.overhang).toBe(true)
		local src = fs.readFile("src/shared/Util/KitAssets.luau")
		expect(string.find(src, "KitAssets.closeHouse(model, plan)", 1, true) ~= nil).toBe(true)
	end)
end)
