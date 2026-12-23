--!strict
-- 2026-12-23: the ribbons of an aura (Logic/RibbonMotion): they stay round the feet and under the knees with the outfit
-- free, clench every beat, move without a jump, and the look comes down to a small number of beams.

local Test = require("./Test")
local CosmeticStyles = require("../src/shared/Data/CosmeticStyles")
local Cosmetics = require("../src/shared/Data/Cosmetics")
local RibbonMotion = require("../src/shared/Logic/RibbonMotion")

local describe, it, expect = Test.describe, Test.it, Test.expect

local KNEE = 1.6 -- studs over the ground
local REACH = 5 -- studs from the axis, a run's drag with it
local LEGS = 0.95 -- no nearer to the axis than this at rest

local function styles(): { [string]: RibbonMotion.Ribbons }
	local out = {}
	for id, style in CosmeticStyles.list do
		if style.ribbons then
			out[id] = style.ribbons
		end
	end
	return out
end

-- Every node of a ribbon, its strands' ends with it.
local function all(spec: RibbonMotion.Ribbons, i: number, t: number, vz: number): { RibbonMotion.Node }
	local out = RibbonMotion.nodes(spec, i, t, 0, vz)
	for _, strand in RibbonMotion.forks(spec, i, t, 0, vz) do
		table.insert(out, strand[1])
		table.insert(out, strand[2])
	end
	return out
end

describe("RibbonMotion", function()
	it("only auras have ribbons, at most three, in the cosmetic's colours", function()
		expect(styles().aura_shadow ~= nil).toBe(true)
		for id, spec in styles() do
			expect({ id, (Cosmetics.get(id) :: any).kind }).toEqual({ id, "aura" })
			expect(#spec.list).toBeBetween(1, 3)
			expect((spec.core == 1 or spec.core == 2) and (spec.edge == 1 or spec.edge == 2)).toBe(true)
			expect(spec.close + spec.hold + spec.open <= spec.every).toBe(true)
		end
	end)

	it("stays on the ground and under the knees, off the legs and near the feet", function()
		for _, spec in styles() do
			for i in spec.list do
				for _, vz in { 0, -8, -40 } do
					for t = 0, spec.every * 4, 0.13 do
						for _, n in all(spec, i, t, vz) do
							expect(n.y).toBeBetween(RibbonMotion.LIE - 1e-6, KNEE)
							local far = math.sqrt(n.x * n.x + n.z * n.z)
							expect(far).toBeBetween(if vz == 0 then LEGS else 0, REACH)
							expect(math.abs(n.nx ^ 2 + n.ny ^ 2 + n.nz ^ 2 - 1) < 1e-6).toBe(true)
							expect(math.abs(n.nx * n.dx + n.ny * n.dy + n.nz * n.dz) < 1e-6).toBe(true)
							expect(n.dx * n.dx + n.dz * n.dz > 1e-3).toBe(true) -- a beam needs a direction
						end
					end
				end
			end
		end
	end)

	it("moves without a jump, over the end of a beat too", function()
		local step = 1 / 60
		for _, spec in styles() do
			for i in spec.list do
				local before = all(spec, i, 0, 0)
				for t = step, spec.every * 2 + 0.5, step do
					local now = all(spec, i, t, 0)
					for k, n in now do
						local b = before[k]
						local moved = math.sqrt((n.x - b.x) ^ 2 + (n.y - b.y) ^ 2 + (n.z - b.z) ^ 2)
						expect(moved < 0.3).toBe(true)
					end
					before = now
				end
			end
		end
	end)

	it("clenches once a beat: closer, higher and with a wider rim", function()
		for _, spec in styles() do
			local shut, loose = spec.close + spec.hold / 2, spec.every - 0.05
			expect(RibbonMotion.clench(spec, shut)).toBe(1)
			expect(RibbonMotion.clench(spec, loose)).toBe(0)
			expect(RibbonMotion.rim(spec, 1) > RibbonMotion.rim(spec, 0)).toBe(true)
			for i in spec.list do
				local a, b = RibbonMotion.nodes(spec, i, loose), RibbonMotion.nodes(spec, i, shut)
				local tip = RibbonMotion.SPANS + 1
				expect(b[tip].y > a[tip].y).toBe(true)
				expect(b[tip].x ^ 2 + b[tip].z ^ 2 < a[tip].x ^ 2 + a[tip].z ^ 2).toBe(true)
			end
		end
	end)

	it("a strand leaves its ribbon where the ribbon has a node, in the same direction", function()
		for _, spec in styles() do
			for i in spec.list do
				local nodes, forks = RibbonMotion.nodes(spec, i, 0.8), RibbonMotion.forks(spec, i, 0.8)
				for _, pair in { { nodes[2], forks[1][2] }, { nodes[RibbonMotion.SPANS], forks[2][1] } } do
					for _, key in { "x", "y", "z", "dx", "dy", "dz" } do
						local gap = math.abs((pair[1] :: any)[key] - (pair[2] :: any)[key])
						expect({ key, gap < 0.01 }).toEqual({ key, true })
					end
				end
			end
		end
	end)
end)
