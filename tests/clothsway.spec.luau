--!strict
-- Owner 2026-12-07: swinging kit pieces (Logic/ClothSway, Data/ClassKits.SWAY).

local ClassKit = require("../src/shared/Logic/ClassKit")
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
		expect(robed <= ClothSway.widest()).toBe(true)
	end)

	-- 2026-12-09 (capes and tabards "like boards"): panels cut at their folds bend as a chain (ClothSway.chain).
	-- The warlock's cape in the UpperTorso's frame: the hinge at the shoulders, folds at the waist and the knees.
	local function cape(): { ClothSway.Seg }
		return {
			{ y = 0.83, z = 0.76, hem = 1.79, inner = -0.02, x0 = -1.3, x1 = 1.3 },
			{ y = -0.9, z = 0.87, hem = 1.26, inner = 0, x0 = -1.3, x1 = 1.3 },
			{ y = -2.1, z = 1.01, hem = 1.39, inner = 0, x0 = -1.3, x1 = 1.3 },
		}
	end

	it("a lower segment of a cape trails further out when running, a front flap's lower segment less", function()
		-- over one whole wave
		local function mean(side: string, k: number): number
			local sum, n = 0, 64
			for i = 1, n do
				local t = (i / n) / Config.Cloth.flutterHz
				sum += ClothSway.target(side, 1, 18, 0, 0, t, 0, k)
			end
			return sum / n
		end
		local top, low = mean("back", 0), mean("back", 2)
		expect(low < top and top < 0).toBe(true)
		expect(math.abs(mean("front", 1)) < math.abs(mean("front", 0))).toBe(true)
		local top0 = ClothSway.target("back", 1, 18, 0, 0, 0, 0, 0)
		-- no segment = the top one
		expect(ClothSway.target("back", 1, 18, 0, 0, 0, 0)).toBe(top0)
		expect(ClothSway.most(0)).toBe(Config.Cloth.maxSwing)
		expect(ClothSway.most(2) > ClothSway.most(1) and ClothSway.most(1) > ClothSway.most()).toBe(true)
	end)

	it("each segment hangs from where the one above left its fold", function()
		local segs = cape()
		local angles = { -0.3, -0.5, -0.6 }
		local y, z = ClothSway.pivot(segs, angles, 2)
		-- the first fold turned with the top segment about the hinge
		local dy, dz = -0.9 - 0.83, 0.87 - 0.76
		expect(math.abs(y - (0.83 + dy * math.cos(-0.3) - dz * math.sin(-0.3))) < 1e-9).toBe(true)
		expect(math.abs(z - (0.76 + dy * math.sin(-0.3) + dz * math.cos(-0.3))) < 1e-9).toBe(true)
		-- the second fold also turned by the middle segment's bend about the first fold
		local y3, z3 = ClothSway.pivot(segs, angles, 3)
		local by, bz = -2.1 - -0.9, 1.01 - 0.87
		local my, mz =
			-0.9 + by * math.cos(-0.2) - bz * math.sin(-0.2), 0.87 + by * math.sin(-0.2) + bz * math.cos(-0.2)
		local ey, ez = my - 0.83, mz - 0.76
		expect(math.abs(y3 - (0.83 + ey * math.cos(-0.3) - ez * math.sin(-0.3))) < 1e-9).toBe(true)
		expect(math.abs(z3 - (0.76 + ey * math.sin(-0.3) + ez * math.cos(-0.3))) < 1e-9).toBe(true)
		-- the top segment hangs from the hinge
		local hy, hz = ClothSway.pivot(segs, angles, 1)
		expect(hy == 0.83 and hz == 0.76).toBe(true)
	end)

	it("with nothing in the way every segment takes its spring pitch, a floor keeps a cape over a tabard", function()
		local springs = { -0.2, -0.3, -0.4 }
		local free = ClothSway.chain("back", cape(), {}, springs)
		expect(free[1] == -0.2 and free[2] == -0.3 and free[3] == -0.4).toBe(true)
		local over = ClothSway.chain("back", cape(), {}, springs, { [2] = -0.55 })
		expect(over[1]).toBe(-0.2)
		expect(over[2]).toBe(-0.55)
		-- by itself never past a segment's widest swing; a leg pushes the top one further, up to Config.Cloth.push
		-- times as far
		local wild = ClothSway.chain("back", cape(), {}, { -2, -2, -2 })
		expect(wild[1]).toBe(-ClothSway.most(0))
		expect(wild[3]).toBe(-ClothSway.most(2))
		expect(ClothSway.widest(0)).toBe(ClothSway.most(0) * Config.Cloth.push)
		expect(ClothSway.widest(1)).toBe(ClothSway.most(1))
		local heel = { ax = 0, ay = -0.6, az = 2.2, bx = 0, by = -0.6, bz = 2.2, w = 0.5, r = 0.2 }
		local pushed = ClothSway.chain("back", cape(), { heel }, { 0, 0, 0 })
		expect(pushed[1] < -ClothSway.most(0) and pushed[1] >= -ClothSway.widest(0)).toBe(true)
	end)

	it("a robe's tube kicked back right under the cape's fold swings the top segment out", function()
		-- a sprint in the warlock's robe: the left shin level behind the hips, its tube 0.92 thick reaching past the
		-- ankle (UpperTorso's frame, the torso leaning forward)
		local limbs: { ClothSway.Limb } = {
			{
				ax = -0.5,
				ay = -2.27,
				az = 0.49,
				bx = -0.5,
				by = -2.1,
				bz = 2.0,
				w = 0.86,
				r = 0.81,
				wb = 0.98,
				rb = 0.92,
			},
		}
		local springs = { -0.31, -0.41, -0.53 }
		local angles = ClothSway.chain("back", cape(), limbs, springs)
		expect(angles[1] < springs[1] - 0.03).toBe(true)
		-- the top of the tube's end is behind the middle segment's face
		local segs = cape()
		local py, pz = ClothSway.pivot(segs, angles, 2)
		local len = math.sqrt(0.17 * 0.17 + 1.51 * 1.51)
		local ty, tz = -2.1 + 0.92 * 1.51 / len, 2.0 - 0.92 * 0.17 / len
		local face = pz + (py - ty) * math.tan(-angles[2])
		expect(face >= tz + Config.Cloth.margin - 0.01).toBe(true)
		-- standing, the cape hangs as modelled over a bare leg and nearly so over the robe's tube (0.92 behind the leg's
		-- axis, the cape's face 0.87 at the waist)
		local leg = { ax = -0.5, ay = -1.2, az = 0, bx = -0.5, by = -2.4, bz = 0, w = 0.5, r = 0.5 }
		local still = ClothSway.chain("back", cape(), { leg }, { 0, 0, 0 })
		expect(still[1] == 0 and still[2] == 0 and still[3] == 0).toBe(true)
		local tube = table.clone(leg)
		tube.w, tube.r, tube.wb, tube.rb = 0.86, 0.81, 0.98, 0.92
		local robed = ClothSway.chain("back", cape(), { tube }, { 0, 0, 0 })
		expect(robed[1] == 0 and robed[2] > -0.1 and robed[3] > -0.1).toBe(true)
	end)

	it("a level limb is as tall as its tube: it reaches a panel hung just above its axis", function()
		local panel = { y = 0, z = 0.6, hem = 0.6, inner = 0, x0 = -1, x1 = 1 }
		-- a shin level behind the panel 0.3 below its hem, 0.5 thick: its top edge comes up inside the panel's reach
		local shin = { ax = 0, ay = -0.9, az = 0.2, bx = 0, by = -0.9, bz = 1.4, w = 0.5, r = 0.5 }
		expect(ClothSway.bound("back", panel, { shin }) < 0).toBe(true)
		-- a thin one at the same place does not
		local thin = table.clone(shin)
		thin.r = 0.1
		expect(ClothSway.bound("back", panel, { thin })).toBe(Config.Cloth.maxSwing)
	end)

	it("every swinging piece is a kit piece with a known side", function()
		for name, sway in ClassKits.SWAY do
			-- 2026-12-12: a layered outfit's cape lives only as its fold segments (Data/LayeredKitSway)
			local found = false
			for _, pieces in ClassKitPieces do
				if pieces[name] then
					found = true
				end
				for piece in pieces do
					if ClassKit.foldOf(piece) == name then
						found = true
					end
				end
			end
			expect(`{name} {found}`).toBe(`{name} true`)
			expect(sway.side == "back" or sway.side == "front").toBe(true)
			expect(#sway.hinge).toBe(3)
			-- folds go down from the hinge
			local last = sway.hinge[2]
			for _, y in sway.folds or {} do
				expect(`{name} {y < last}`).toBe(`{name} true`)
				last = y
			end
		end
	end)

	it("every fold segment of the parts kit hangs from a fold of its piece", function()
		local parts = ClassKitPieces[ClassKits.PARTS]
		local count = 0
		for name, piece in parts do
			local base, k = ClassKit.foldOf(name)
			if k then
				count += 1
				local sway = ClassKits.SWAY[base]
				expect(`{name} {sway ~= nil}`).toBe(`{name} true`)
				-- the kit whose group it is has the piece
				local group = string.match(name, "^(.-)%-")
				local owner = nil
				for kit, pieces in ClassKitPieces do
					if kit ~= ClassKits.PARTS and ClassKit.foldGroup(kit) == group and pieces[base] then
						owner = kit
					end
				end
				expect(`{name} {owner ~= nil}`).toBe(`{name} true`)
				if sway and k > 0 then
					local folds = sway.folds or {}
					local fold = piece.fold
					expect(`{name} {fold ~= nil and folds[k] ~= nil and math.abs(fold[1] - folds[k]) < 1e-3}`).toBe(
						`{name} true`
					)
				end
			end
		end
		expect(count > 100).toBe(true)
	end)

	it(
		"2026-12-12: a leg deep only in front (a tasset) leaves a cape behind it alone, a leg deep behind pushes it",
		function()
			-- the plate cape's middle segment in the UpperTorso's frame (its face 0.72 behind the torso's centre) over a thigh
			local seg = { y = -0.9, z = 0.75, hem = 1.15, inner = -0.03, x0 = -1.2, x1 = 1.2 }
			local thigh =
				{ ax = 0.5, ay = -1.2, az = 0, bx = 0.5, by = -2.4, bz = 0, w = 0.6, r = 0.75, k = 0.5, kb = 0.5 }
			expect(ClothSway.bound("back", seg, { thigh }) >= 0).toBe(true)
			local deep = table.clone(thigh)
			deep.k, deep.kb = 0.9, 0.9
			expect(ClothSway.bound("back", seg, { deep }) < -0.05).toBe(true)
			-- no back depth given: as deep behind as in front (a robe's tube)
			local tube = table.clone(thigh)
			tube.k, tube.kb = nil, nil
			expect(ClothSway.bound("back", seg, { tube }) < -0.05).toBe(true)
		end
	)

	it("2026-12-12: a cape hangs plumb as the torso leans, at most its widest swing", function()
		-- leaning forward (the torso's up vector tips forward: a negative pitch) swings the cape's hem in towards it
		expect(ClothSway.hang(-0.3)).toBe(0.3 * Config.Cloth.gravity)
		expect(ClothSway.hang(0)).toBe(0)
		expect(ClothSway.hang(-2)).toBe(Config.Cloth.maxSwing)
		expect(ClothSway.hang(2)).toBe(-Config.Cloth.maxSwing)
	end)

	it("2026-12-12: the layered outfits' capes give the face below the hinge, behind the torso", function()
		-- their tops lie forward over the shoulders: the box would put the face inside the torso (0.08) and push
		-- the cape out to its widest push for good
		for _, name in
			{ "lplate_cape", "ldread_cape", "lnightlord_cape", "lrose_cape", "lranger_cloak", "lshade_mantle" }
		do
			local sway = ClassKits.SWAY[name]
			assert(sway, name)
			local face = sway.face
			expect(`{name} {face ~= nil and face > ClassKits.REST.UpperTorso.size[3] / 2 + Config.Cloth.margin}`).toBe(
				`{name} true`
			)
			expect(`{name} {face ~= nil and face <= sway.hinge[3]}`).toBe(`{name} true`)
		end
	end)
end)
