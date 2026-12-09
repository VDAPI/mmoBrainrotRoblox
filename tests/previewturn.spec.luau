--!strict
-- Owner 2026-12-09 (the wardrobe: "the previews glitch and don't work; I should move the model left, right and round,
-- it turns by itself and I can do nothing"): the previews' camera in the player's hand (Logic/PreviewOrbit), the
-- stand-ins of the effects a viewport cannot draw (Logic/PreviewFxPlan from Data/CosmeticFx), and no 3D preview of a
-- window turning by itself.

local fs = require("@lune/fs")

local CosmeticFx = require("../src/shared/Data/CosmeticFx")
local CosmeticRules = require("../src/shared/Logic/CosmeticRules")
local Cosmetics = require("../src/shared/Data/Cosmetics")
local PreviewFxPlan = require("../src/shared/Logic/PreviewFxPlan")
local PreviewOrbit = require("../src/shared/Logic/PreviewOrbit")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local TAU = 2 * math.pi

-- Where the front of a model facing -Z shows on the screen: > 0 right of the middle, < 0 left. The camera looks from
-- its eye at the point, so the screen's right is (look x up) = (z, 0, -x) for an eye at (x, y, z); the front's share
-- of it is x.
local function frontOnScreen(s: PreviewOrbit.State): number
	local x = PreviewOrbit.eye(s, 10)
	return x
end

describe("PreviewOrbit", function()
	it("stands still until the player turns it", function()
		local s = PreviewOrbit.new(PreviewOrbit.THREE_QUARTER, PreviewOrbit.PITCH)
		for _ = 1, 600 do
			PreviewOrbit.step(s, 1 / 60)
		end
		expect(s.yaw).toBe(PreviewOrbit.THREE_QUARTER)
		expect(s.pitch).toBe(PreviewOrbit.PITCH)
		expect(s.zoom).toBe(1)
	end)

	it("at its front the camera stands in front of a figure facing -Z, at the distance asked", function()
		local s = PreviewOrbit.new(PreviewOrbit.FRONT, 0)
		local x, y, z = PreviewOrbit.eye(s, 11)
		expect(x).toBeNear(0, 1e-9)
		expect(y).toBeNear(0, 1e-9)
		expect(z).toBeNear(-11, 1e-9)
		local tilted = PreviewOrbit.new(PreviewOrbit.FRONT, PreviewOrbit.PITCH)
		local _, ty, tz = PreviewOrbit.eye(tilted, 11 / math.cos(PreviewOrbit.PITCH))
		expect(ty).toBeNear(1.3, 1e-9) -- the old previews' eye: 1.3 above the point at 11 studs
		expect(tz).toBeNear(-11, 1e-9)
	end)

	it("the starting views: a figure from its front and right hand, a mount mostly from its side", function()
		local figure = PreviewOrbit.new(PreviewOrbit.THREE_QUARTER, 0)
		local fx, _, fz = PreviewOrbit.eye(figure, 1)
		expect(fz < -0.8).toBe(true) -- in front
		expect(fx > 0.3).toBe(true) -- on its right (+X) side
		local mount = PreviewOrbit.new(PreviewOrbit.SIDE, 0)
		local mx, _, mz = PreviewOrbit.eye(mount, 1)
		expect(mx > 0.8).toBe(true)
		expect(mz < 0 and mz > -0.6).toBe(true)
	end)

	it("dragging right turns the model's front to the right, ◀ turns it to the left", function()
		local s = PreviewOrbit.new(PreviewOrbit.FRONT, 0)
		PreviewOrbit.drag(s, 40, 0)
		expect(frontOnScreen(s) > 0).toBe(true)
		expect(s.goal).toBe(s.yaw) -- a drag turns at once
		local b = PreviewOrbit.new(PreviewOrbit.FRONT, 0)
		PreviewOrbit.turn(b, PreviewOrbit.STEP) -- ◀ (PreviewTurn: -side * STEP with side -1)
		for _ = 1, 120 do
			PreviewOrbit.step(b, 1 / 60)
		end
		expect(frontOnScreen(b) < 0).toBe(true)
	end)

	it("a button turns an eighth of a turn, eased over a few frames", function()
		local s = PreviewOrbit.new(PreviewOrbit.FRONT, 0)
		PreviewOrbit.turn(s, PreviewOrbit.STEP)
		PreviewOrbit.step(s, 1 / 60)
		expect(s.yaw > PreviewOrbit.FRONT and s.yaw < PreviewOrbit.FRONT + PreviewOrbit.STEP / 2).toBe(true)
		PreviewOrbit.turn(s, PreviewOrbit.STEP) -- a second press while the first still eases adds to its goal
		for _ = 1, 120 do
			PreviewOrbit.step(s, 1 / 60)
		end
		expect(s.yaw).toBe(s.goal) -- settled exactly: a still preview is not drawn again
		expect(s.yaw).toBeNear(PreviewOrbit.FRONT + 2 * PreviewOrbit.STEP)
		expect(PreviewOrbit.STEP).toBeNear(math.pi / 4)
	end)

	it("the tilt and the zoom stay within their limits", function()
		local s = PreviewOrbit.new(PreviewOrbit.FRONT, PreviewOrbit.PITCH)
		PreviewOrbit.drag(s, 0, 100000)
		expect(s.pitch).toBe(PreviewOrbit.LIMITS.pitchMax)
		PreviewOrbit.drag(s, 0, -100000)
		expect(s.pitch).toBe(PreviewOrbit.LIMITS.pitchMin)
		expect(PreviewOrbit.LIMITS.pitchMax < math.pi / 2).toBe(true) -- never over the top
		PreviewOrbit.wheel(s, 40)
		expect(s.zoomGoal).toBe(PreviewOrbit.LIMITS.zoomMin)
		PreviewOrbit.wheel(s, -80)
		expect(s.zoomGoal).toBe(PreviewOrbit.LIMITS.zoomMax)
		PreviewOrbit.wheel(s, 1) -- a notch towards the model
		expect(s.zoomGoal).toBeNear(PreviewOrbit.LIMITS.zoomMax * PreviewOrbit.WHEEL)
		for _ = 1, 240 do
			PreviewOrbit.step(s, 1 / 60)
		end
		expect(s.zoom).toBe(s.zoomGoal)
	end)

	it("in a scrolling list a drag only turns and the wheel is left to the list", function()
		local s = PreviewOrbit.new(1, 0.2)
		PreviewOrbit.drag(s, 30, 400, PreviewOrbit.IN_LIST)
		expect(s.pitch).toBe(0.2)
		expect(s.yaw).toBeNear(1 - 30 * PreviewOrbit.DRAG)
		PreviewOrbit.wheel(s, 3, PreviewOrbit.IN_LIST)
		expect(s.zoomGoal).toBe(1)
	end)

	it("back to the start the short way round, at the starting zoom", function()
		local s = PreviewOrbit.new(PreviewOrbit.FRONT, 0)
		PreviewOrbit.drag(s, -2000, 0) -- several turns
		PreviewOrbit.wheel(s, 3)
		PreviewOrbit.front(s, PreviewOrbit.FRONT)
		expect(math.abs(s.goal - s.yaw) <= math.pi + 1e-9).toBe(true)
		local m = (s.goal - PreviewOrbit.FRONT) % TAU
		expect(m < 1e-9 or m > TAU - 1e-9).toBe(true)
		expect(s.zoomGoal).toBe(1)
	end)
end)

describe("PreviewFxPlan", function()
	it("lets out as many motes as an emitter's rate, carrying the fractions from frame to frame", function()
		for _, fx in { CosmeticFx.AURA, CosmeticFx.WEAPON } do
			local carry, total = 0, 0
			for _ = 1, 600 do
				local n
				n, carry = PreviewFxPlan.count(carry, fx.rate, 1 / 60)
				total += n
			end
			expect(total).toBeBetween(fx.rate * 10 - 1, fx.rate * 10)
			expect(carry).toBeBetween(0, 1)
		end
	end)

	it("a mote shrinks to nothing and fades as the emitter's particles do", function()
		local fx = CosmeticFx.AURA
		local size, alpha = PreviewFxPlan.look(fx.size, fx.alpha, 0)
		expect(size).toBe(fx.size)
		expect(alpha).toBe(fx.alpha[1])
		size, alpha = PreviewFxPlan.look(fx.size, fx.alpha, 0.5)
		expect(size).toBeNear(fx.size / 2)
		expect(alpha).toBeNear((fx.alpha[1] + fx.alpha[2]) / 2)
		size, alpha = PreviewFxPlan.look(fx.size, fx.alpha, 1.5)
		expect(size).toBe(0)
		expect(alpha).toBe(fx.alpha[2])
	end)

	it("the trail's ribbon runs behind the figure from its root and bends to one side", function()
		local p = PreviewFxPlan.TRAIL
		for clock = 0, 3, 0.5 do
			local x0, z0 = PreviewFxPlan.trailPoint(0, clock)
			expect(x0).toBeNear(0)
			expect(z0).toBeNear(p.start)
			local lastZ = z0
			for i = 1, p.segments do
				local x, z = PreviewFxPlan.trailPoint(i / p.segments, clock)
				expect(z > lastZ).toBe(true) -- +Z: behind a figure facing -Z
				expect(math.abs(x) <= p.bend + p.ripple + 1e-9).toBe(true)
				lastZ = z
			end
			local x1 = PreviewFxPlan.trailPoint(1, clock)
			expect(x1 > p.bend - p.ripple - 1e-9).toBe(true)
		end
	end)

	it("every level-up style plays the pieces of its effect in the world (EffectsController.levelUpFx)", function()
		local seen = 0
		for _, def in Cosmetics.list do
			if def.kind == "levelup" then
				seen += 1
				local style = CosmeticRules.levelUpStyle(def).style
				local b = PreviewFxPlan.burst(style)
				expect(b.flash and b.stars).toBe(true)
				if style == "rings" or style == "frost" then
					expect(b.rings).toBe(4) -- the opening wave and three more
					expect(b.pillar).toBe(false)
					expect(b.shards).toBe(style == "frost")
				else
					expect(b.rings).toBe(1)
					expect(b.pillar).toBe(true)
					expect(b.circle).toBe(style == "runes")
					expect(b.embers).toBe(style == "embers")
				end
			end
		end
		expect(seen > 0).toBe(true)
		-- the gold pillar of a character without a level-up cosmetic
		expect(PreviewFxPlan.burst(CosmeticRules.levelUpStyle(nil).style).pillar).toBe(true)
		expect(PreviewFxPlan.REPEAT > 2.2).toBe(true) -- one burst ends before the next
	end)
end)

describe("CosmeticFx", function()
	it("the effects in the world take their numbers from it (Util/CosmeticLook)", function()
		local source = fs.readFile("src/shared/Util/CosmeticLook.luau")
		for _, name in { "CosmeticFx.AURA", "CosmeticFx.TRAIL", "CosmeticFx.WEAPON", "CosmeticFx.WEAPON_SPARKS" } do
			expect({ name, string.find(source, name, 1, true) ~= nil }).toEqual({ name, true })
		end
		for _, fx in { CosmeticFx.AURA, CosmeticFx.WEAPON, CosmeticFx.WEAPON_SPARKS } do
			expect(fx.rate > 0 and fx.size > 0 and fx.speed > 0).toBe(true)
			expect(fx.life[1] <= fx.life[2]).toBe(true)
			expect(fx.alpha[1]).toBeBetween(0, 1)
			expect(fx.alpha[2]).toBeBetween(0, 1)
		end
		expect(CosmeticFx.TRAIL.life > 0).toBe(true)
	end)
end)

describe("3D previews of windows", function()
	-- every viewport preview a player sees in a window: turned by the hand (Components/PreviewTurn), never by itself
	local FILES = {
		"src/client/UI/Screens/Wardrobe.luau",
		"src/client/UI/Components/LookPreview.luau",
		"src/client/UI/Screens/MountWindow.luau",
		"src/client/UI/Screens/BlacksmithWindow/Transmog.luau",
	}

	it("turn only by the player's hand", function()
		for _, path in FILES do
			local source = fs.readFile(path)
			expect({ path, string.find(source, "PreviewTurn(scope, {", 1, true) ~= nil }).toEqual({ path, true })
			-- the old auto-turns: an angle growing with the frame time
			expect({ path, string.find(source, "angle%s*%+=%s*dt") ~= nil }).toEqual({ path, false })
		end
	end)

	it(
		"the wardrobe plays gestures and level-ups in its own preview, not on the character behind the window",
		function()
			local source = fs.readFile("src/client/UI/Screens/Wardrobe.luau")
			expect(string.find(source, "PreviewEmote", 1, true)).toBeNil()
			expect(string.find(source, "PreviewLevelUp", 1, true)).toBeNil()
			expect(string.find(source, "PreviewRig.start(", 1, true) ~= nil).toBe(true)
			expect(string.find(source, "PreviewFx.start(", 1, true) ~= nil).toBe(true)
		end
	)
end)
