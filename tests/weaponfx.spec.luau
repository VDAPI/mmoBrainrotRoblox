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
			local tails: { number } = sign.tails
			expect(#names <= WeaponFx.MAX_PIECES and #tails <= WeaponFx.MAX_TAILS).toBe(true)
			for _, i in tails do
				expect(i <= WeaponFx.fixedOf(sign)).toBe(true)
			end
			local loose = sign.loose
			if loose then
				-- all of them are down again before the round ends
				expect(loose.step * (loose.count - 1) + loose.life < sign.every).toBe(true)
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

	it("at most 15 glowing parts, the weapon's own copies among them", function()
		for id, sign in WeaponFx.list do
			local glow = (CosmeticStyles.get(id, "weapon") :: any).glow
			local neon = (if glow.material == "Neon" then 1 else 0) + (if glow.edge then 1 else 0)
			for _, name in WeaponFx.modelsOf(sign) do
				for _, part in WeaponFx.models[name].parts do
					neon += if part.material == "Neon" then 1 else 0
				end
			end
			expect({ id, neon <= WeaponFx.MAX_NEON }).toEqual({ id, true })
		end
	end)

	it("the gladiator's great blades never close into a ring", function()
		local sign = WeaponFx.get("weapon_gladiator") :: any
		local seat, long = WeaponFx.seatOf("sword1h"), longOf("sword1h")
		for k = 0, 60 * sign.every do
			local a = WeaponFxMotion.pose(sign, seat, long, 1, k / 60)
			local b = WeaponFxMotion.pose(sign, seat, long, 2, k / 60)
			expect(far(a.at, b.at) > 0.3).toBe(true)
		end
	end)

	it("a trimmed ribbon ends where the weapon turned back", function()
		-- a blow along an arc after a wind-up the other way
		local points, ages = {}, {}
		for k = 0, 9 do
			local a = math.rad(if k < 6 then 60 - 15 * k else -15 + 12 * (k - 5))
			points[k + 1] = { 3 * math.cos(a), 3 * math.sin(a), if k < 6 then 0 else 0.2 * (k - 5) }
			ages[k + 1] = k / 60
		end
		local bows = WeaponFxMotion.arc(points, ages, 1, 9, true)
		expect(#bows).toBe(5)
		expect(bows[#bows].ub).toBe(1)
		expect(#WeaponFxMotion.arc(points, ages, 1, 9)).toBe(9)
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
							and far(pose.at, { 0, 0, 0 }) < long + (if i > WeaponFx.fixedOf(sign) then 5 else 2.4)
						-- a stub that grows back in its root may move while it is small
						if i > WeaponFx.fixedOf(sign) then
							last = nil -- (a loose one is born and gone in the air)
						end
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

	it("the broadhead's shards stay within 0.3 studs of a bow's limbs", function()
		local sign = WeaponFx.get("weapon_thorn_head") :: any
		local seat, long = WeaponFx.seatOf("bow"), longOf("bow")
		for i, limb in { 1, -1 } do
			for k = 0, 60 * 3 do
				local pose = WeaponFxMotion.pose(sign, seat, long, i, k / 60)
				local foot = sign.foot * pose.size
				local root = { pose.at[1] - pose.up[1] * foot, pose.at[2] - pose.up[2] * foot, pose.at[3] }
				expect(far(root, { seat.wide - 0.34 * seat.size, limb * long, 0 }) < 0.301).toBe(true)
			end
		end
	end)

	it("the wings fold to 15 degrees and beat open to 70", function()
		local sign = WeaponFx.get("weapon_holy") :: any
		local low, high = 1, 0
		for k = 0, 60 * sign.every do
			local spread = WeaponFxMotion.spread(sign, k / 60)
			low, high = math.min(low, spread), math.max(high, spread)
		end
		local last = #sign.open
		expect(sign.shut[last] + (sign.open[last] - sign.shut[last]) * low <= 15).toBe(true)
		expect(sign.shut[last] + (sign.open[last] - sign.shut[last]) * high >= 70).toBe(true)
	end)

	it("a swing's ribbon is round: few points of a circle give the circle back", function()
		local points, ages = {}, {}
		for k = 0, 5 do
			local a = math.rad(34 * k)
			points[k + 1] = { 3 * math.cos(a), 3 * math.sin(a), 1 }
			ages[k + 1] = k / 30
		end
		local bows = WeaponFxMotion.arc(points, ages, 1, 6)
		expect(#bows).toBe(5)
		for n, bow in bows do
			for j = 0, 10 do
				local u = j / 10
				local v = 1 - u
				local at = {}
				for x = 1, 3 do
					at[x] = bow.a[x] * v ^ 3
						+ (bow.a[x] + bow.da[x] * bow.reach) * 3 * u * v * v
						+ (bow.b[x] - bow.db[x] * bow.reach) * 3 * u * u * v
						+ bow.b[x] * u ^ 3
				end
				expect(math.abs(math.sqrt(at[1] ^ 2 + at[2] ^ 2) - 3) < 0.01).toBe(true)
			end
			if bows[n + 1] then
				expect(dot(bow.db, bows[n + 1].da) > 0.9999).toBe(true)
			end
		end
		expect(#WeaponFxMotion.arc({ { 0, 0, 0 } }, { 0 }, 1, 6)).toBe(0)
		expect(#WeaponFxMotion.arc({ { 0, 0, 0 }, { 0, 0, 0 } }, { 0, 0.1 }, 1, 6)).toBe(0)
	end)
end)
