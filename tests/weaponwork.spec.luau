--!strict
-- The working part of a held weapon (Logic/WeaponWork, Data/WeaponWork): where a weapon effect sits on any model.

local Test = require("./Test")
local WeaponFx = require("../src/shared/Data/WeaponFx")
local WeaponFxMotion = require("../src/shared/Logic/WeaponFxMotion")
local WeaponLooks = require("../src/shared/Data/WeaponLooks")
local WeaponMount = require("../src/shared/Logic/WeaponMount")
local WeaponWork = require("../src/shared/Logic/WeaponWork")
local WorkData = require("../src/shared/Data/WeaponWork")

local describe, it, expect = Test.describe, Test.it, Test.expect

-- The box of a weapon `length` long held at the share `grip`, `wide` and `deep` studs through, in its frame.
local function box(length: number, grip: number, wide: number, deep: number, x: number?): ({ number }, { number })
	local lo, hi = -grip * length, (1 - grip) * length
	local at = x or 0
	return { at - wide / 2, lo, -deep / 2 }, { at + wide / 2, hi, deep / 2 }
end

local function sane(seat: WeaponFx.Seat): boolean
	for _, value in { seat.size, seat.wide, seat.deep, seat.from, seat.to, seat.x, seat.z, seat.low, seat.sag } do
		if value ~= value or math.abs(value) > 12 then
			return false
		end
	end
	return seat.wide > 0 and seat.deep > 0 and seat.to > seat.from and seat.size >= 0.45 and seat.size <= 1.3
end

describe("WeaponWork", function()
	it("every held type has a rule, and its Part look a sane working part over the fist", function()
		for kind, mount in WeaponLooks.MOUNTS do
			if kind == "quiver" then
				expect(WeaponWork.offhand(kind)).toBe(nil)
				continue
			end
			expect({ kind, WorkData.RULES[kind] ~= nil }).toEqual({ kind, true })
			local span = WeaponMount.lookSpan(WeaponLooks.get(kind) :: any, mount)
			local seat = WeaponWork.of(kind, span.min, span.max)
			expect({ kind, sane(seat) }).toEqual({ kind, true })
			if not WeaponWork.offhand(kind) and seat.form ~= "bow" then
				expect({ kind, seat.from >= WorkData.HAND }).toEqual({ kind, true })
			end
			expect({ kind, seat.to <= span.max[2] + 1e-6 }).toEqual({ kind, true })
		end
	end)

	it("an effect keeps its type's size on the usual model, follows a longer one and stops at its limits", function()
		local usual = WeaponWork.of("sword1h", box(3.6, 0.19, 0.9, 0.3))
		expect(math.abs(usual.size - WeaponFx.SEATS.sword1h.size) < 0.05).toBe(true)
		local short = WeaponWork.of("sword1h", box(1.8, 0.24, 0.5, 0.2))
		local great = WeaponWork.of("sword1h", box(5.5, 0.19, 1.2, 0.3))
		expect(short.size < usual.size - 0.1 and great.size > usual.size + 0.1).toBe(true)
		expect(WeaponWork.of("sword1h", box(30, 0.2, 9, 9)).size <= 1.3).toBe(true)
	end)

	it("a head is found at the end of its haft, however long the haft is", function()
		for _, length in { 2, 2.6, 4, 6 } do
			local seat = WeaponWork.of("axe1h", box(length, 0.15, 1, 0.2))
			expect(math.abs(seat.to - 0.85 * length) < 1e-6).toBe(true)
			expect(seat.from > 0.3 * length and seat.to - seat.from >= 0.25 * length).toBe(true)
		end
		-- the head stands beside the haft: the effect goes with it
		expect(math.abs(WeaponWork.of("axe1h", box(2.6, 0.15, 1, 0.2, 0.2)).x - 0.2) < 1e-6).toBe(true)
	end)

	it("a model's own marks win, field by field", function()
		local lo, hi = box(5, 0.2, 1, 0.4)
		local plain = WeaponWork.of("sword2h", lo, hi)
		local seat = WeaponWork.of("sword2h", lo, hi, { from = 0.4, to = 0.9, wide = 0.05, x = 0.02 })
		expect(math.abs(seat.from - 1) < 1e-6 and math.abs(seat.to - 3.5) < 1e-6).toBe(true)
		expect(math.abs(seat.wide - 0.25) < 1e-6 and math.abs(seat.x - 0.1) < 1e-6).toBe(true)
		expect(seat.deep).toBe(plain.deep)
		for _, marks in WorkData.models do
			for _, share in marks :: any do
				expect(share >= -1 and share <= 1).toBe(true)
			end
		end
	end)

	it("broken sizes never make a broken seat", function()
		local nan = 0 / 0
		for kind in WorkData.RULES do
			for _, side in { 0, 1e-4, 0.05, 40 } do
				expect({ kind, sane(WeaponWork.of(kind, box(math.min(side, 12), 0.5, side, side))) }).toEqual({
					kind,
					true,
				})
			end
			local seat = WeaponWork.of(kind, { -1, -1, -1 }, { 1, 3, 1 }, { from = 5, to = -3, wide = nan, deep = -1 })
			expect({ kind, sane(seat) }).toEqual({ kind, true })
		end
	end)

	it("particles and ribbons stay on the working part and off the fist", function()
		for kind in WeaponFx.SEATS do
			local look, mount = WeaponLooks.get(kind) :: any, WeaponLooks.MOUNTS[kind]
			local span = WeaponMount.lookSpan(look, mount)
			local seat = WeaponWork.of(kind, span.min, span.max)
			for _, place in WeaponWork.places(seat) do
				local near = math.abs(place.at[2]) - place.size[2] / 2
				local far = math.abs(place.at[2]) + place.size[2] / 2
				expect({ kind, near >= WorkData.HAND - 1e-6 }).toEqual({ kind, true })
				expect({ kind, far <= math.max(seat.to, seat.low) + 1e-6 }).toEqual({ kind, true })
			end
			local tip, foot = WeaponWork.sweep(seat)
			expect({ kind, tip[2] <= seat.to + 1e-6 and foot[2] >= WorkData.HAND - 1e-6 }).toEqual({ kind, true })
			local sheet = WeaponWork.sheet(seat, WeaponFx.RIBBON.sheet.width)
			expect({ kind, sheet[2] < tip[2] and sheet[2] > foot[2] }).toEqual({ kind, true })
		end
	end)

	it("the signatures move with the head: a longer haft leaves them on it", function()
		for id, sign in WeaponFx.list do
			for _, kind in { "axe1h", "hammer2h", "staff", "spear2h", "mace1h" } do
				for _, length in { 2.6, 4, 6.4 } do
					local seat = WeaponWork.of(kind, box(length, 0.2, 0.9, 0.5))
					local heart = WeaponFxMotion.heart(sign, seat)
					local where = `{id} {kind} {length}`
					local ok = heart[2] > seat.from - 0.3 and heart[2] < seat.to + 1.1
					expect({ where, ok }).toEqual({ where, true })
				end
			end
		end
	end)

	it("a glowing copy stands off by the same margin on every side", function()
		expect(math.abs(4 * WeaponWork.cover(4, 1.06) - 4 - 0.06) < 1e-6).toBe(true)
		expect(math.abs(1 * WeaponWork.cover(1, 1.06) - 1 - 0.06) < 1e-6).toBe(true)
		expect(WeaponWork.cover(0.01, 1.1) <= 1 + WorkData.COVER.most).toBe(true)
	end)
end)
