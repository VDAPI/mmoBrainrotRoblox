--!strict
-- Owner 2026-12-07: swinging kit pieces (Logic/ClothSway, Data/ClassKits.SWAY).

local ClassKitPieces = require("../src/shared/Data/ClassKitPieces")
local ClassKits = require("../src/shared/Data/ClassKits")
local ClothSway = require("../src/shared/Logic/ClothSway")
local Config = require("../src/shared/Config")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("ClothSway", function()
	it("a cape swings out backwards when running and further when falling", function()
		local still = ClothSway.target("back", 1, 0, 0, 0, 0, 0)
		local run = ClothSway.target("back", 1, 18, 0, 0, 0, 0)
		local fall = ClothSway.target("back", 1, 18, 0, -45, 0, 0)
		expect(run < still).toBe(true)
		expect(fall < run).toBe(true)
	end)

	it("front pieces swing less than back pieces", function()
		local back = ClothSway.target("back", 1, 18, 0, 0, 0, 0)
		local front = ClothSway.target("front", 1, 18, 0, 0, 0, 0)
		expect(front < 0).toBe(true)
		expect(math.abs(front) < math.abs(back)).toBe(true)
	end)

	it("trails a side move and springs towards the target", function()
		local _, roll = ClothSway.target("back", 1, 0, 10, 0, 0, 0)
		expect(roll < 0).toBe(true)
		local v = ClothSway.step(0, 1, 0.016)
		expect(v > 0 and v < 1).toBe(true)
		expect(ClothSway.step(0, 1, 10)).toBe(1)
	end)

	-- Owner 2026-12-08 ("stroje się bugują"): panels kept off the legs. Figures in the LowerTorso's frame of the block body:
	-- hips 0.2 below its centre, thighs and shins 1.2 long, 1 stud thick.
	local function leg(x: number, lift: number, knee: number?): { ClothSway.Limb }
		local a = math.rad(lift)
		local kx, ky, kz = x, -0.2 - 1.2 * math.cos(a), -1.2 * math.sin(a)
		local b = a - math.rad(knee or 0)
		return {
			{ ax = x, ay = -0.2, az = 0, bx = kx, by = ky, bz = kz, w = 0.5, r = 0.5 },
			{
				ax = kx,
				ay = ky,
				az = kz,
				bx = kx,
				by = ky - 1.2 * math.cos(b),
				bz = kz - 1.2 * math.sin(b),
				w = 0.5,
				r = 0.5,
			},
		}
	end
	local function both(left: { ClothSway.Limb }, right: { ClothSway.Limb }): { ClothSway.Limb }
		local out = table.clone(left)
		for _, limb in right do
			table.insert(out, limb)
		end
		return out
	end
	local TABARD = { y = 0, z = -0.89, hem = 1.6, inner = 0.05, x0 = -0.9, x1 = 0.9 }

	it("a front flap over straight legs may hang still, a thigh coming up pushes it out", function()
		local still = ClothSway.bound("front", TABARD, both(leg(-0.5, 0), leg(0.5, 0)))
		expect(still <= 0).toBe(true)
		local step = ClothSway.bound("front", TABARD, both(leg(-0.5, 0), leg(0.5, 25)))
		local stride = ClothSway.bound("front", TABARD, both(leg(-0.5, 0), leg(0.5, 45)))
		expect(step > 0).toBe(true)
		expect(stride > step).toBe(true)
		-- the spring's swing backwards (running) stops at the leg, a swing further out stays
		expect(ClothSway.keep("front", -0.3, step)).toBe(step)
		expect(ClothSway.keep("front", step + 0.2, step)).toBe(step + 0.2)
	end)

	it("a cape stops at the calves instead of passing through them", function()
		-- the cape in the UpperTorso's frame: hinge at the shoulders, hanging to the calves
		local cape = { y = 0.83, z = 0.76, hem = 4, inner = -0.05, x0 = -1, x1 = 1 }
		local trunk = { ax = 0, ay = 0.8, az = 0, bx = 0, by = -1.2, bz = 0, w = 1, r = 0.5 }
		local limbs = { trunk }
		for _, x in { -0.5, 0.5 } do
			table.insert(limbs, { ax = x, ay = -1.2, az = 0, bx = x, by = -2.4, bz = 0, w = 0.5, r = 0.5 })
			table.insert(limbs, { ax = x, ay = -2.4, az = 0, bx = x, by = -3.6, bz = 0, w = 0.5, r = 0.5 })
		end
		local bound = ClothSway.bound("back", cape, limbs)
		expect(bound >= 0 and bound < 0.1).toBe(true)
		-- walking backwards swings the cape forwards: it stops at the legs
		expect(ClothSway.keep("back", 0.25, bound)).toBe(bound)
		expect(ClothSway.keep("back", -0.4, bound)).toBe(-0.4)
		-- a heel kicked back pushes the cape out
		table.insert(limbs, { ax = 0.5, ay = -3.0, az = 1.1, bx = 0.5, by = -3.0, bz = 1.1, w = 0.5, r = 0.15 })
		expect(ClothSway.bound("back", cape, limbs) < 0).toBe(true)
	end)

	it("a limb beside the panel or below its hem does not move it", function()
		local sash = { y = 0, z = -0.89, hem = 1.6, inner = 0.05, x0 = -0.95, x1 = -0.75 }
		local free = ClothSway.bound("front", sash, leg(0.5, 45))
		expect(free).toBe(-Config.Cloth.maxSwing)
		local short = { y = 0, z = -0.89, hem = 0.3, inner = 0.05, x0 = -0.9, x1 = 0.9 }
		-- a short flap sits above the knee: the knee coming up only reaches it near the hips
		expect(ClothSway.bound("front", short, leg(0.5, 45)) < ClothSway.bound("front", TABARD, leg(0.5, 45))).toBe(
			true
		)
		-- nothing in the way: the widest swing
		expect(ClothSway.bound("back", TABARD, {})).toBe(Config.Cloth.maxSwing)
	end)

	it("Studio round 8 (2026-12-09): a front flap rides out over a robe's tube, not through it", function()
		local function robe(limbs: { ClothSway.Limb }): { ClothSway.Limb }
			local out = {}
			for i, limb in limbs do
				local tube = table.clone(limb)
				-- thigh: 0.69 round the hip to 0.785 at the knee; shin: 0.81 to 0.91
				tube.w, tube.r = if i % 2 == 1 then 0.75 else 0.81, if i % 2 == 1 then 0.69 else 0.81
				tube.wb, tube.rb = if i % 2 == 1 then 0.83 else 0.91, if i % 2 == 1 then 0.785 else 0.91
				out[i] = tube
			end
			return out
		end
		-- the warlock's tabard (face 0.85 in front of the hips' axis, 2.07 long) over the mage's robe
		local tabard = { y = 0, z = -0.89, hem = 2.07, inner = 0.04, x0 = -0.46, x1 = 0.46 }
		local still = ClothSway.bound("front", tabard, both(robe(leg(-0.5, 0)), robe(leg(0.5, 0))))
		expect(still < 0.03).toBe(true) -- standing it hangs as modelled
		local bare = ClothSway.bound("front", tabard, both(leg(-0.5, -24, 38), leg(0.5, 32, 8)))
		local robed = ClothSway.bound("front", tabard, both(robe(leg(-0.5, -24, 38)), robe(leg(0.5, 32, 8))))
		-- a walking stride: the bare thigh would let the tabard hang 0.28 inside the tube; the tube pushes it out
		expect(robed > bare + 0.15).toBe(true)
		expect(robed <= Config.Cloth.maxSwing).toBe(true)
	end)

	it("every swinging piece is a kit piece with a known side", function()
		for name, sway in ClassKits.SWAY do
			local found = false
			for _, pieces in ClassKitPieces do
				if pieces[name] then
					found = true
				end
			end
			expect(found).toBe(true)
			expect(sway.side == "back" or sway.side == "front").toBe(true)
			expect(#sway.hinge).toBe(3)
		end
	end)
end)
