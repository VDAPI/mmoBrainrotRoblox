--!strict
-- 2026-12-23: the ribbons of an aura (Logic/RibbonMotion): they stay round the feet and under the knees with the outfit
-- free, clench every beat, move without a jump, and their halves meet in the middle.

local Test = require("./Test")
local CosmeticStyles = require("../src/shared/Data/CosmeticStyles")
local Cosmetics = require("../src/shared/Data/Cosmetics")
local RibbonMotion = require("../src/shared/Logic/RibbonMotion")

local describe, it, expect = Test.describe, Test.it, Test.expect

local KNEE = 1.6 -- studs over the ground
local REACH = 5 -- studs from the axis, a run's drag with it
local LEGS = 1.3 -- no nearer to the axis than this at rest

local function styles(): { [string]: RibbonMotion.Ribbons }
	local out = {}
	for id, style in CosmeticStyles.list do
		if style.ribbons then
			out[id] = style.ribbons
		end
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
						for _, n in RibbonMotion.nodes(spec, i, t, 0, vz) do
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
				local before = RibbonMotion.nodes(spec, i, 0)
				for t = step, spec.every * 2 + 0.5, step do
					local now = RibbonMotion.nodes(spec, i, t)
					for k, n in now do
						local b = before[k]
						local moved = math.sqrt((n.x - b.x) ^ 2 + (n.y - b.y) ^ 2 + (n.z - b.z) ^ 2)
						expect(moved < 0.35).toBe(true)
					end
					before = now
				end
			end
		end
	end)

	it("clenches once a beat: closer, higher and with a brighter rim, and shuts faster than it lets go", function()
		for _, spec in styles() do
			local shut, loose = spec.close + spec.hold / 2, spec.every - 0.05
			expect(RibbonMotion.clench(spec, shut)).toBe(1)
			expect(RibbonMotion.clench(spec, loose)).toBe(0)
			expect(spec.close * 3 <= spec.open).toBe(true)
			expect(spec.shut).toBeBetween(0.6, 0.8)
			expect(RibbonMotion.rim(spec, 1) > RibbonMotion.rim(spec, 0)).toBe(true)
			for i in spec.list do
				local a, b = RibbonMotion.nodes(spec, i, loose), RibbonMotion.nodes(spec, i, shut)
				local tip = RibbonMotion.NODES
				expect(b[tip].y > a[tip].y).toBe(true)
				expect(b[tip].x ^ 2 + b[tip].z ^ 2 < a[tip].x ^ 2 + a[tip].z ^ 2).toBe(true)
			end
		end
	end)

	it("both halves leave the middle, opposite ways, with their outer edge on the outside", function()
		for _, spec in styles() do
			for i in spec.list do
				for t = 0, spec.every, 0.25 do
					local halves = RibbonMotion.halves(RibbonMotion.nodes(spec, i, t))
					local down, up = halves[1], halves[2]
					local gap = math.sqrt((down.a.x - up.a.x) ^ 2 + (down.a.y - up.a.y) ^ 2 + (down.a.z - up.a.z) ^ 2)
					expect(gap).toBeBetween(0, 0.03)
					expect({ down.a.dx, down.a.dy, down.a.dz }).toEqual({ -up.a.dx, -up.a.dy, -up.a.dz })
					expect(down.side).toBe(-up.side)
					-- a curve stays off the legs between its nodes too
					for _, half in halves do
						for s = 0, 1, 0.1 do
							local x, y, z = RibbonMotion.between(half.a, half.b, s)
							expect(math.sqrt(x * x + z * z) > LEGS).toBe(true)
							expect(y).toBeBetween(0, KNEE)
						end
					end
				end
			end
		end
	end)

	it("the preview's strokes keep their number and lie on the ribbon", function()
		for _, spec in styles() do
			for i in spec.list do
				local n = #RibbonMotion.strokes(spec, i, 0)
				expect(n).toBeBetween(20, 60)
				for t = 0, spec.every, 0.5 do
					local strokes = RibbonMotion.strokes(spec, i, t)
					expect(#strokes).toBe(n)
					for _, s in strokes do
						expect(s.y).toBeBetween(-0.1, KNEE + 0.4)
						expect(s.seen).toBeBetween(0, 1)
						expect(s.long > 0 and s.wide > 0).toBe(true)
					end
				end
			end
		end
	end)
end)
