--!strict
-- Owner 2026-12-07: ore veins and herbs are rock clusters and plants (Logic/GatherLayout, Data/GatherLooks), not boxes.

local GatherLayout = require("../src/shared/Logic/GatherLayout")
local GatherLooks = require("../src/shared/Data/GatherLooks")
local GatherNodes = require("../src/shared/Data/GatherNodes")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local SEEDS = { 1, 7, 1234567, 99991, 31337 }

local function count(parts: { GatherLayout.PartSpec }, name: string): number
	local n = 0
	for _, p in parts do
		if p.name == name then
			n += 1
		end
	end
	return n
end

local function near(a: { number }, b: { number }): boolean
	return math.abs(a[1] - b[1]) < 1e-6 and math.abs(a[2] - b[2]) < 1e-6 and math.abs(a[3] - b[3]) < 1e-6
end

describe("GatherLayout", function()
	it("rotates like CFrame.fromEulerAnglesYXZ", function()
		-- yaw 90 deg turns +Z into +X; pitch 90 deg turns +Y into +Z; roll 90 deg turns +X into +Y
		expect(near(GatherLayout.rotate({ 0, math.pi / 2, 0 }, { 0, 0, 1 }), { 1, 0, 0 })).toBe(true)
		expect(near(GatherLayout.rotate({ math.pi / 2, 0, 0 }, { 0, 1, 0 }), { 0, 0, 1 })).toBe(true)
		expect(near(GatherLayout.rotate({ 0, 0, math.pi / 2 }, { 1, 0, 0 }), { 0, 1, 0 })).toBe(true)
		-- Z first, then X, then Y
		expect(near(GatherLayout.rotate({ math.pi / 2, math.pi / 2, math.pi / 2 }, { 1, 0, 0 }), { 1, 0, 0 })).toBe(
			true
		)
	end)

	it("has a look for every ore and herb node and none for fishing", function()
		for _, kind in GatherNodes.list do
			local look = GatherLooks.get(kind.id)
			if kind.category == "fishing" then
				expect(look).toBe(nil)
			else
				expect(look ~= nil and look.kind == kind.category).toBe(true)
			end
		end
		for id in GatherLooks.looks do
			expect(GatherNodes.get(id) ~= nil).toBe(true)
		end
	end)

	it("is deterministic per seed and varies between seeds", function()
		for _, kind in GatherNodes.list do
			if kind.category ~= "fishing" then
				local a = GatherLayout.build(kind.id, 42) :: { GatherLayout.PartSpec }
				local b = GatherLayout.build(kind.id, 42) :: { GatherLayout.PartSpec }
				local c = GatherLayout.build(kind.id, 43) :: { GatherLayout.PartSpec }
				expect(a).toEqual(b)
				expect(near(a[1].rot, c[1].rot)).toBe(false)
			end
		end
	end)

	it("keeps part counts moderate with one primary part", function()
		for _, kind in GatherNodes.list do
			if kind.category ~= "fishing" then
				for _, seed in SEEDS do
					local parts = GatherLayout.build(kind.id, seed) :: { GatherLayout.PartSpec }
					local primaries = 0
					for _, p in parts do
						if p.primary then
							primaries += 1
						end
						for i = 1, 3 do
							expect(p.size[i] > 0).toBe(true)
						end
						if p.shape == "Ball" then
							expect(p.size[1] == p.size[2] and p.size[2] == p.size[3]).toBe(true)
						end
					end
					expect(primaries).toBe(1)
					if kind.category == "ore" then
						expect(#parts >= 8 and #parts <= 16).toBe(true)
					else
						expect(#parts >= 10 and #parts <= 20).toBe(true)
					end
				end
			end
		end
	end)

	it("sinks an ore's rocks into the ground and only the main rock is solid", function()
		for _, kind in GatherNodes.list do
			if kind.category == "ore" then
				local parts = GatherLayout.build(kind.id, 5) :: { GatherLayout.PartSpec }
				local main = parts[1]
				expect(main.name).toBe("Rock")
				expect(main.primary and main.solid).toBe(true)
				expect(main.pos[2] - main.size[2] / 2 < 0).toBe(true)
				expect(count(parts, "Ore") >= 4).toBe(true)
				expect(count(parts, "Stone") >= 2).toBe(true)
				for i = 2, #parts do
					expect(parts[i].solid).toBe(false)
				end
				for _, p in parts do
					if p.name == "Stone" then
						expect(p.grounded and p.pos[2] - p.size[2] / 2 < 0).toBe(true)
					end
				end
			end
		end
	end)

	it("puts the flower on top of the main stem with 5 to 8 petals", function()
		for _, kind in GatherNodes.list do
			if kind.category == "herb" then
				local parts = GatherLayout.build(kind.id, 9) :: { GatherLayout.PartSpec }
				local stem = parts[1]
				expect(stem.name == "Stem" and stem.primary and stem.shape == "Cylinder").toBe(true)
				local axis = GatherLayout.rotate(stem.rot, { stem.size[1] / 2, 0, 0 })
				local top = { stem.pos[1] + axis[1], stem.pos[2] + axis[2], stem.pos[3] + axis[3] }
				local petals = count(parts, "Petal")
				expect(petals >= 5 and petals <= 8).toBe(true)
				expect(count(parts, "Leaf") >= 3).toBe(true)
				for _, p in parts do
					expect(p.solid).toBe(false)
					if p.name == "Centre" then
						expect(math.abs(p.pos[1] - top[1]) < 1e-6 and math.abs(p.pos[3] - top[3]) < 1e-6).toBe(true)
						expect(p.pos[2] > 1).toBe(true)
					elseif p.name == "Petal" then
						local dx, dy, dz = p.pos[1] - top[1], p.pos[2] - top[2], p.pos[3] - top[3]
						expect(math.sqrt(dx * dx + dy * dy + dz * dz) < 1).toBe(true)
					end
				end
			end
		end
	end)

	it("gives every ore and herb its own colours", function()
		local seen: { [string]: string } = {}
		for id, look in GatherLooks.looks do
			local key = if look.kind == "ore"
				then `{look.ore.rock.color}/{look.ore.vein.color}`
				else `{look.herb.flower.color}/{look.herb.flower.style}`
			expect(seen[key]).toBe(nil)
			seen[key] = id
		end
	end)
end)
