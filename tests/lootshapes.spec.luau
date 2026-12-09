--!strict
-- Owner 2026-12-08 (POPRAWKI1 #1): the pouch and chest of a loot drop as primitives (Logic/LootShapes).

local LootLook = require("../src/shared/Logic/LootLook")
local LootShapes = require("../src/shared/Logic/LootShapes")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

type Prim = LootShapes.Prim

local SHAPES = { block = true, wedge = true, blob = true, ball = true, cyl = true }

local function dot(a: { number }, b: { number }): number
	return a[1] * b[1] + a[2] * b[2] + a[3] * b[3]
end

local function cross(a: { number }, b: { number }): { number }
	return { a[2] * b[3] - a[3] * b[2], a[3] * b[1] - a[1] * b[3], a[1] * b[2] - a[2] * b[1] }
end

-- Lowest and highest y of a primitive's box.
local function spanY(p: Prim): (number, number)
	local back = cross(p.right, p.up)
	local half = 0.5
		* (math.abs(p.right[2]) * p.size[1] + math.abs(p.up[2]) * p.size[2] + math.abs(back[2]) * p.size[3])
	return p.pos[2] - half, p.pos[2] + half
end

local function bounds(list: { Prim }): (number, number)
	local low, high = math.huge, -math.huge
	for _, p in list do
		local a, b = spanY(p)
		low, high = math.min(low, a), math.max(high, b)
	end
	return low, high
end

local function close(a: number, b: number, eps: number): boolean
	return math.abs(a - b) <= eps
end

local function wellFormed(list: { Prim })
	for _, p in list do
		local ok = SHAPES[p.shape] == true
			and (p.color == "accent" or LootShapes.PALETTE[p.color] ~= nil)
			and p.size[1] > 0
			and p.size[2] > 0
			and p.size[3] > 0
			and close(dot(p.right, p.right), 1, 1e-6)
			and close(dot(p.up, p.up), 1, 1e-6)
			and close(dot(p.right, p.up), 0, 1e-6)
		expect(`{p.name} {ok}`).toBe(`{p.name} true`)
	end
end

describe("LootShapes", function()
	it("every primitive has a known shape and colour and a proper frame", function()
		wellFormed(LootShapes.pouch())
		wellFormed(LootShapes.chest(0))
		wellFormed(LootShapes.chest(LootLook.LID.open))
	end)

	it("the pouch and the closed chest stand on the ground at their heights", function()
		local low, high = bounds(LootShapes.pouch())
		expect(low >= -0.01).toBe(true)
		expect(math.abs(high - LootShapes.POUCH_HEIGHT) < 0.1).toBe(true)
		low, high = bounds(LootShapes.chest(0))
		expect(low >= -0.01).toBe(true)
		expect(math.abs(high - LootShapes.CHEST_HEIGHT) < 0.01).toBe(true)
	end)

	it("only the lid turns, about its hinge, and lifts its front", function()
		local closed, open = LootShapes.chest(0), LootShapes.chest(LootLook.LID.open)
		expect(#open).toBe(#closed)
		local lids = 0
		for i, p in closed do
			local q = open[i]
			local moved = not close(p.pos[2], q.pos[2], 1e-9) or not close(p.pos[3], q.pos[3], 1e-9)
			expect(`{p.name} {moved}`).toBe(`{p.name} {p.lid == true}`)
			if p.lid then
				lids += 1
				-- the distance to the hinge axis stays
				local h = LootShapes.HINGE
				local d0 = (p.pos[2] - h[2]) ^ 2 + (p.pos[3] - h[3]) ^ 2
				local d1 = (q.pos[2] - h[2]) ^ 2 + (q.pos[3] - h[3]) ^ 2
				expect(close(d0, d1, 1e-9)).toBe(true)
			end
		end
		expect(lids > 10).toBe(true)
		local gem: Prim?, gemOpen: Prim? = nil, nil
		for i, p in closed do
			if p.name == "lidGem" then
				gem, gemOpen = p, open[i]
			end
		end
		expect(gem ~= nil and gemOpen ~= nil and gemOpen.pos[2] > gem.pos[2]).toBe(true)
	end)

	it("pieces in the rarity's colour take their material and light from ACCENT", function()
		for _, list in { LootShapes.pouch(), LootShapes.chest(LootLook.LID.open) } do
			for _, p in list do
				if p.color == "accent" then
					local spec = LootShapes.ACCENT[p.name]
					expect(`{p.name} {spec ~= nil and spec.mat == p.mat}`).toBe(`{p.name} true`)
				end
			end
		end
	end)

	it("low quality keeps the body, the beads, the gem and the glow", function()
		local function kept(list: { Prim }): { [string]: boolean }
			local out = {}
			for _, p in list do
				if not p.detail then
					out[p.name] = true
				end
			end
			return out
		end
		local pouch = kept(LootShapes.pouch())
		expect(pouch.belly and pouch.bead and pouch.neck or false).toBe(true)
		local chest = kept(LootShapes.chest(LootLook.LID.ajar))
		expect(
			chest.wall and chest.heap and chest.lidPlank and chest.lidEnd and chest.lidGem and chest.heapGem or false
		).toBe(true)
	end)
end)
