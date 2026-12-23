--!strict
-- The signatures of the weapon effects (Data/WeaponFx, Logic/WeaponFxMotion; docs/zespol/postac/DODATKI.md D5): the budget,
-- a seat for every weapon, and pieces that stay in one piece, near the weapon and without a jump.

local Test = require("./Test")
local CosmeticStyles = require("../src/shared/Data/CosmeticStyles")
local Cosmetics = require("../src/shared/Data/Cosmetics")
local VfxTextures = require("../src/shared/Data/VfxTextures")
local WeaponFx = require("../src/shared/Data/WeaponFx")
local WeaponFxMotion = require("../src/shared/Logic/WeaponFxMotion")
local WeaponLooks = require("../src/shared/Data/WeaponLooks")
local AttackMotions = require("../src/shared/Data/AttackMotions")

local describe, it, expect = Test.describe, Test.it, Test.expect

local function dot(a: { number }, b: { number }): number
	return a[1] * b[1] + a[2] * b[2] + a[3] * b[3]
end

local function far(a: { number }, b: { number }): number
	return math.sqrt((a[1] - b[1]) ^ 2 + (a[2] - b[2]) ^ 2 + (a[3] - b[3]) ^ 2)
end

local function longOf(kind: string): number
	local asset = (WeaponLooks.assets :: any)[`{kind}_1`]
	return asset.length * (1 - asset.grip)
end

describe("WeaponFx", function()
	it("every signature belongs to a weapon effect that keeps its old look until the models are in", function()
		for id, sign in WeaponFx.list do
			local def = Cosmetics.get(id) :: any
			expect({ id, def and def.kind }).toEqual({ id, "weapon" })
			expect({ id, CosmeticStyles.before[id] ~= nil }).toEqual({ id, true })
			local names = WeaponFx.modelsOf(sign)
			expect(#names <= WeaponFx.MAX_PIECES and #sign.tails <= WeaponFx.MAX_TAILS).toBe(true)
			for _, i in sign.tails do
				expect(names[i] ~= nil).toBe(true)
			end
			for _, name in names do
				expect({ name, WeaponFx.models[name] ~= nil }).toEqual({ name, true })
			end
		end
		for id, old in CosmeticStyles.before do
			expect({ id, WeaponFx.get(id) ~= nil }).toEqual({ id, true })
			for _, style in { old, CosmeticStyles.get(id, "weapon") :: any } do
				for _, l in style.layers do
					expect(VfxTextures.idOf(l.texture) ~= nil).toBe(true) -- no layer waits for an upload
				end
			end
		end
	end)

	it("at most 25 particles live at a time, whatever the emitters roll", function()
		for id in WeaponFx.list do
			local alive = 0
			for _, l in (CosmeticStyles.get(id, "weapon") :: any).layers do
				alive += math.ceil(l.rate * l.life[2])
			end
			expect({ id, alive <= WeaponFx.MAX_ALIVE }).toEqual({ id, true })
		end
	end)

	it("every weapon a player attacks with has its seat", function()
		for kind in AttackMotions.byWeapon do
			expect({ kind, WeaponFx.SEATS[kind] ~= nil }).toEqual({ kind, true })
		end
	end)

	it("the pieces keep square axes, stay by the weapon and never jump", function()
		local STEP = 1 / 60
		for id, sign in WeaponFx.list do
			for kind, seat in WeaponFx.SEATS do
				local long = longOf(kind)
				for i in WeaponFx.modelsOf(sign) do
					local last: WeaponFxMotion.Pose? = nil
					for k = 0, 60 * 9 do
						local pose = WeaponFxMotion.pose(sign, seat, long, i, k * STEP)
						local where = `{id} {kind} {i} {k}`
						local ok = math.abs(dot(pose.up, pose.up) - 1) < 1e-6
							and math.abs(dot(pose.face, pose.face) - 1) < 1e-6
							and math.abs(dot(pose.up, pose.face)) < 1e-6
							and pose.size > 0
							and pose.size < 1.6
							and far(pose.at, { 0, 0, 0 }) < long + 2.2
						-- a stub that grows back in its root may move while it is small
						if last and pose.size > 0.35 and last.size > 0.35 then
							ok = ok and far(pose.at, last.at) < 0.25 and math.abs(pose.size - last.size) < 0.25
						end
						if not ok then
							expect(where).toBe("steady")
						end
						last = pose
					end
				end
			end
		end
	end)

	it("a swing is felt only over its threshold and lets go slowly", function()
		expect(WeaponFxMotion.swing(0, WeaponFx.SWING.from, 0.1)).toBe(0)
		local up = WeaponFxMotion.swing(0, WeaponFx.SWING.full, 1 / 60)
		expect(up > 0.2 and up < 1).toBe(true)
		expect(WeaponFxMotion.swing(1, 0, 1 / 60) > 0.9).toBe(true)
	end)
end)
