--!strict
-- The working part of a held weapon (Logic/WeaponWork, Data/WeaponWork): where a weapon effect sits on any model.

local Test = require("./Test")
local CosmeticStyles = require("../src/shared/Data/CosmeticStyles")
local WeaponFx = require("../src/shared/Data/WeaponFx")
local WeaponFxMotion = require("../src/shared/Logic/WeaponFxMotion")
local WeaponLooks = require("../src/shared/Data/WeaponLooks")
local WeaponModels = require("../src/shared/Data/WeaponModels")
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
		-- never too small for the game's camera
		expect(short.size >= 0.8 * WeaponFx.SEATS.sword1h.size - 1e-6 and WeaponWork.motes(short) >= 0.85).toBe(true)
		local great = WeaponWork.of("sword1h", box(5.5, 0.19, 1.2, 0.3))
		expect(short.size < usual.size - 0.05 and great.size > usual.size + 0.1).toBe(true)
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
			local lo, hi = box(1.75, 0.24, 0.62, 0.3) -- (no dagger has a look yet)
			if look then
				local span = WeaponMount.lookSpan(look, mount)
				lo, hi = span.min, span.max
			end
			local seat = WeaponWork.of(kind, lo, hi)
			for _, place in WeaponWork.places(seat) do
				local near = math.abs(place.at[2]) - place.size[2] / 2
				local far = math.abs(place.at[2]) + place.size[2] / 2
				expect({ kind, near >= WorkData.HAND - 1e-6 }).toEqual({ kind, true })
				-- (on a weapon the pauldron hides a little past the tip)
				local lead = WorkData.LEAD[seat.kind]
				local past = if seat.out
					then WorkData.HIDDEN.past
					elseif place.only == "lead" or place.only == "calm" then lead.past
					elseif place.only == "prod" then 0.31
					else 0
				expect({ kind, far <= math.max(seat.to, seat.low) + past + 1e-6 }).toEqual({ kind, true })
			end
			local tip, foot = WeaponWork.sweep(seat)
			local over = if WeaponWork.beside(seat) then WorkData.PAST else 0
			expect({ kind, tip[2] <= seat.to + over + 1e-6 and foot[2] >= WorkData.HAND - 1e-6 }).toEqual({ kind, true })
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

	it("a model's row gives its exact working part, in studs from the palm", function()
		local lo, hi = box(4, 0.2, 0.9, 0.3)
		local sword =
			WeaponWork.of("sword1h", lo, hi, nil, { from = { 0.02, 0.6, 0 }, to = { 0.06, 3, 0 }, width = 0.3 })
		expect(math.abs(sword.from - 0.6) < 1e-6 and math.abs(sword.to - 3) < 1e-6).toBe(true)
		expect(math.abs(sword.wide - 0.15) < 1e-6 and math.abs(sword.x - 0.04) < 1e-6).toBe(true)
		-- it wins over the shares, but never lets an effect onto the fist
		local held = WeaponWork.of("sword1h", lo, hi, { from = 0.9, wide = 0.2 }, {
			from = { 0, 0.1, 0 },
			to = { 0, 3, 0 },
			width = 0.3,
		})
		expect(math.abs(held.from - WorkData.HAND) < 1e-6 and math.abs(held.wide - 0.15) < 1e-6).toBe(true)
		-- a bow: from the end of the lower limb to the end of the upper one
		local bow = WeaponWork.of("bow", { -0.6, -2, -0.1 }, { 0.2, 2.2, 0.1 }, nil, {
			from = { -0.4, -1.8, 0 },
			to = { -0.4, 2.1, 0 },
			width = 0.2,
		})
		expect(math.abs(bow.low - 1.8) < 1e-6 and math.abs(bow.to - 2.1) < 1e-6).toBe(true)
		expect(math.abs(bow.sag - 0.6) < 1e-6).toBe(true)
		-- an off-hand counts from its own middle, wherever the arm holds it; its sides stay its box's
		local rim = { from = { 0, -0.9, 0 }, to = { 0, 1, 0 }, width = 1.6 }
		local shield = WeaponWork.of("shield", { 0.1, 0.5, -0.8 }, { 0.3, 2.7, 0.8 }, nil, rim)
		expect(math.abs(shield.from - 0.7) < 1e-6 and math.abs(shield.to - 2.6) < 1e-6).toBe(true)
		expect(math.abs(shield.x - 0.2) < 1e-6 and math.abs(shield.wide - 0.1) < 1e-6).toBe(true)
		for kind in WorkData.RULES do
			local seat = WeaponWork.of(kind, lo, hi, nil, { from = { 0, 1, 0 }, to = { 0, 2.5, 0.2 }, width = 0.5 })
			expect({ kind, sane(seat) }).toEqual({ kind, true })
		end
	end)

	it("a broken or missing row leaves the measured box", function()
		local lo, hi = box(4, 0.2, 0.9, 0.3)
		local plain = WeaponWork.of("axe1h", lo, hi)
		for _, work in
			{
				{},
				{ from = { 0, 1, 0 }, to = { 0, 3, 0 } },
				{ from = { 0, 1 }, to = { 0, 3, 0 }, width = 1 },
				{ from = { 0, 1, 0 }, to = { 0, 1, 0 }, width = 1 },
				{ from = { 0, 0 / 0, 0 }, to = { 0, 3, 0 }, width = 1 },
				{ from = { 0, 1, 0 }, to = { 0, 3, 0 }, width = -1 },
			} :: { any }
		do
			expect(WeaponWork.of("axe1h", lo, hi, nil, work)).toEqual(plain)
			expect(next(WeaponWork.index({ { some_axe = { model = "some_axe", work = work } } }))).toBe(nil)
		end
	end)

	it("the rows of the models are found by their name, whatever table they come in", function()
		local work = { from = { 0, 1, 0 }, to = { 0, 3, 0 }, width = 1 }
		local known = WeaponWork.index({
			{ sword1h_20 = { model = "sword1h_20", length = 3.6, grip = 0.2 }, a = { model = "axe_a", work = work } },
			{ list = { axe_b = { work = work } }, get = function() end },
			nil :: any,
		})
		expect(known.axe_a == work and known.axe_b == work and known.sword1h_20 == nil).toBe(true)
		local real = WeaponWork.index({ WeaponLooks.assets, nil :: any })
		expect(real.sword1h_25 ~= nil and real.sword1h_20 ~= nil).toBe(true)
		expect(WeaponWork.counts("Ornament")).toBe(false)
		expect(WeaponWork.counts("Blade")).toBe(true)
	end)

	it("a halberd's effect sits on its head as on a great axe, a spear's on its point", function()
		local lo, hi = box(6.4, 0.3, 1.3, 0.2)
		expect(WeaponWork.of("spear2h", lo, hi).form).toBe("head")
		expect(WeaponWork.of("spear2h", box(6.4, 0.3, 0.45, 0.2)).form).toBe("spear")
	end)

	it("flames flare round a head and on a short blade, a swing's ribbon leaves the lower blade out", function()
		local fire = (CosmeticStyles.get("weapon_flame", "weapon") :: any).layers[1]
		local long = WeaponWork.of("sword1h", box(3.6, 0.19, 0.9, 0.3))
		local dagger = WeaponWork.of("dagger", box(1.75, 0.24, 0.6, 0.3))
		local staff = WeaponWork.of("staff", box(5.8, 0.35, 0.85, 0.85))
		local function flame(seat: WeaponFx.Seat): (number, number)
			local size, high = WeaponWork.layer(seat, fire)
			return size / WeaponWork.motes(seat), high
		end
		expect({ flame(long) }).toEqual({ WorkData.BLADE, 1 })
		local size0, high0 = flame(staff)
		expect(size0 >= 1.4 - 1e-6 and high0 > 2).toBe(true)
		expect((flame(dagger))).toBe(WorkData.HIDDEN.flame)
		-- the stars of the other effects grow and rise off a dagger, and stay as they are on a long blade
		local star = (CosmeticStyles.get("weapon_vip_starlight", "weapon") :: any).layers[1]
		expect(dagger.out == 1 and long.out == nil and staff.out == nil).toBe(true)
		expect(WeaponWork.of("wand", box(1.9, 0.24, 0.5, 0.3)).out).toBe(-1) -- (held the other way round)
		local size, _, lift = WeaponWork.layer(dagger, star)
		expect(size > WeaponWork.motes(dagger) and lift > 0).toBe(true)
		expect(select(3, WeaponWork.layer(long, star))).toBe(0)
		expect(WeaponWork.veil(staff, 0.6)).toBe(0.6)
		expect(WeaponWork.veil(long, 0.6)).toBe(1)
		local _, foot = WeaponWork.sweep(long)
		expect(foot[2] > long.from + 0.5 * (long.to - long.from)).toBe(true)
	end)

	it("every layer of every effect has a place on every weapon", function()
		for id in WeaponFx.SEATS do
			local seat = WeaponWork.of(id, box(if id == "spear2h" then 6.2 else 2.2, 0.25, 1.2, 0.3))
			local places = WeaponWork.places(seat)
			for _, effect in { "weapon_flame", "weapon_holy", "weapon_s1_rime", "weapon_gladiator" } do
				for _, l in (CosmeticStyles.get(effect, "weapon") :: any).layers do
					expect({ id, effect, #WeaponWork.placesOf(places, l) > 0 }).toEqual({ id, effect, true })
				end
			end
		end
	end)

	it("on a halberd no flame is bigger than half the head, and none flies off it", function()
		local seat = WeaponWork.of("spear2h", box(6.3, 0.34, 1.5, 0.4))
		expect(seat.kind).toBe("halberd")
		for _, l in (CosmeticStyles.get("weapon_flame", "weapon") :: any).layers do
			if not l.locked then
				local own = WeaponWork.fitted(seat, l)
				expect(math.max(own.size[1], own.size[2]) <= 0.5 * (seat.to - seat.from)).toBe(true)
			end
		end
		local fire = WeaponWork.fitted(seat, (CosmeticStyles.get("weapon_flame", "weapon") :: any).layers[1])
		expect(fire.speed * fire.life[2] + fire.rise * fire.life[2] ^ 2 / 2 <= 0.4).toBe(true)
	end)

	it("a crossbow's row along its whole stock still puts the effect on the prod", function()
		local lo, hi = { -0.3, -0.75, -1.05 }, { 0.22, 1.67, 1.05 }
		local seat =
			WeaponWork.of("crossbow", lo, hi, nil, { from = { 0.05, 0, 0 }, to = { 0.05, 1.5, 0 }, width = 0.66 })
		expect(seat.from > 0.8 and math.abs(seat.to - 1.5) < 1e-6).toBe(true)
	end)

	it("a crossbow's row along its prod lays the effect along it, to both horns, off the hand", function()
		local rows, seen = WeaponWork.index({ WeaponModels }), 0
		for key, row in WeaponModels :: any do
			local kind = string.match(key, "^(%a*crossbow)_")
			-- (the Meadows heavy crossbows have next to no prod: their row is the muzzle)
			if not kind or (kind == "heavycrossbow" and not row.model) then
				continue
			end
			local asset = WeaponLooks.assets[key]
			seen += 1
			local work = asset.work
			expect({ key, rows[asset.model] == work, work.from[2] == work.to[2] }).toEqual({ key, true, true })
			local prod, y = work.to[3] - work.from[3], work.to[2]
			local lo = { -0.3, -asset.grip * asset.length, -prod / 2 }
			local seat = WeaponWork.of(kind, lo, { 0.3, lo[2] + asset.length, prod / 2 }, nil, work)
			expect({
				key,
				sane(seat),
				seat.from < y and seat.to > y and seat.to - seat.from <= math.max(0.3, work.width) + 1e-6,
			}).toEqual({
				key,
				true,
				true,
			})
			local left, right = false, false
			for _, place in WeaponWork.places(seat) do
				expect({ key, place.at[2] - place.size[2] / 2 >= WorkData.HAND - 1e-6 }).toEqual({ key, true })
				if place.only == "prod" then
					left = left or place.at[3] < -0.35 * prod
					right = right or place.at[3] > 0.35 * prod
				else
					expect({ key, place.size[3] > 0.9 * prod and place.size[3] <= prod }).toEqual({ key, true })
				end
			end
			expect({ key, left and right }).toEqual({ key, true })
		end
		expect(seen).toBe(37)
	end)

	it("the swirl of the Grandmaster is lower and smaller on a halberd only", function()
		local l = (CosmeticStyles.get("weapon_arena_grandmaster", "weapon") :: any).layers[1]
		local plain = table.clone(l)
		plain.calm = nil
		for kind, seat in
			{
				halberd = WeaponWork.of("spear2h", box(6.3, 0.34, 1.5, 0.4)),
				spear2h = WeaponWork.of("spear2h", box(6, 0.3, 0.5, 0.3)),
				sword1h = WeaponWork.of("sword1h", box(3.9, 0.21, 0.9, 0.3)),
			}
		do
			local places = WeaponWork.places(seat)
			local on, usual = WeaponWork.placesOf(places, l), WeaponWork.placesOf(places, plain)
			expect({ kind, #on, #usual }).toEqual({ kind, 1, 1 })
			local drop = places[usual[1]].at[2] - places[on[1]].at[2]
			local share = WeaponWork.fitted(seat, l).size[2] / WeaponWork.fitted(seat, plain).size[2]
			local calm = kind == "halberd"
			expect({ kind, math.abs(drop - (if calm then 0.25 else 0)) < 1e-6 }).toEqual({ kind, true })
			expect({ kind, math.abs(share - (if calm then 0.85 else 1)) < 1e-6 }).toEqual({ kind, true })
		end
	end)

	it("the bright line of a plain ribbon runs inside its outer rim and closes up with it", function()
		local R = WeaponFx.RIBBON.plain
		for kind in WeaponFx.SEATS do
			local seat = WeaponWork.of(kind, box(3.6, 0.25, 0.6, 0.3))
			local middle, width = WeaponWork.sheet(seat, R.width)
			local rim = WeaponWork.rim(seat, width, R.line.width)
			local long = math.sqrt(rim[1] ^ 2 + rim[2] ^ 2 + rim[3] ^ 2)
			expect({ kind, rim[2] > 0, math.abs(long + (R.line.width - width) / 2) < 1e-6 }).toEqual({
				kind,
				true,
				true,
			})
			expect({ kind, WeaponWork.sweep(seat)[2] >= middle[2] }).toEqual({ kind, true })
		end
		local line = WeaponFxMotion.rim({ { 0, 0, 0 }, { 1, 0, 0 } }, { { 0, 1, 0 }, { 0, 1, 0 } }, { 0, 0.1 }, 0.2)
		expect(line).toEqual({ { 0, 1, 0 }, { 1, 0, 0 } })
		-- the weapon went out and came back: the line has the ribbon's own end, at the turn
		local points, rims, ages = {}, {}, {}
		for k = 1, 9 do
			points[k], rims[k], ages[k] = { math.abs(k - 5), 0, 0 }, { 0, 0.18, 0 }, (k - 1) / 60
		end
		local own, times = WeaponFxMotion.rim(points, rims, ages, WeaponFx.RIBBON.life, true)
		local bows = WeaponFxMotion.arc(points, ages, WeaponFx.RIBBON.life, 6, true)
		expect(own[#own]).toEqual(bows[#bows].b)
		expect(times[#times] < ages[9] and own[1][2] == 0.18).toBe(true)
	end)

	it("the marks stand on the edge of an off-hand, never in its middle", function()
		for _, kind in { "shield", "tome", "orb" } do
			local seat = WeaponWork.of(kind, { -0.2, -1.1, -0.8 }, { 0.2, 1.1, 0.8 })
			local spots = WeaponWork.spots(seat)
			expect(#spots).toBe(4)
			for _, spot in spots do
				expect({ kind, math.abs(spot.at[2]) >= 0.6 }).toEqual({ kind, true })
			end
		end
	end)

	it("the ribbon is narrower where the tip flies by the helmet, a spear's glow leaves its butt dark", function()
		local W = WeaponFx.RIBBON.sheet.width
		local _, usual = WeaponWork.sheet(WeaponWork.of("sword1h", box(3.6, 0.19, 0.9, 0.3)), W)
		expect(usual).toBe(W)
		for _, seat in
			{ WeaponWork.of("dagger", box(1.75, 0.24, 0.6, 0.3)), WeaponWork.of("staff", box(5.8, 0.35, 0.85, 0.85)) }
		do
			local _, width = WeaponWork.sheet(seat, W)
			expect(width <= 0.75 * W).toBe(true)
			expect(WeaponWork.butt(seat)).toBe(0)
		end
		expect(WeaponWork.butt(WeaponWork.of("spear2h", box(6, 0.3, 0.5, 0.3))) > 0).toBe(true)
	end)

	local PLAIN = {
		"weapon_flame",
		"weapon_thorn_shaft",
		"weapon_thorn_whole",
		"weapon_s1_rime",
		"weapon_arenastar",
		"weapon_arena_grandmaster",
		"weapon_vip_starlight",
	}

	it("a layer that leads is bigger and by the tip on a spear, a halberd and a sword, never over the limit", function()
		local seats = {
			WeaponWork.of("spear2h", box(6, 0.3, 0.5, 0.3)),
			WeaponWork.of("spear2h", box(6.3, 0.34, 1.5, 0.4)),
			WeaponWork.of("sword1h", box(3.9, 0.21, 0.9, 0.3)),
		}
		local led = 0
		for _, seat in seats do
			local places = WeaponWork.places(seat)
			for _, id in PLAIN do
				for _, l in (CosmeticStyles.get(id, "weapon") :: any).layers do
					local on = WeaponWork.placesOf(places, l)
					if not l.lead then
						for _, i in on do
							expect(places[i].only ~= "lead").toBe(true)
						end
						continue
					end
					led += 1
					expect(#on).toBe(1)
					expect(places[on[1]].at[2] > (seat.from + seat.to) / 2 + 0.1).toBe(true)
					local own = WeaponWork.fitted(seat, l)
					expect(math.max(own.size[1], own.size[2]) <= WorkData.LEAD_MOST).toBe(true)
				end
			end
		end
		expect(led).toBe(3 * 10)
	end)

	it("rime on a dagger is a few flakes on spots of their own, on a long blade as many as the style says", function()
		local flake = (CosmeticStyles.get("weapon_s1_rime", "weapon") :: any).layers[1]
		local dagger = WeaponWork.of("dagger", box(1.75, 0.24, 0.6, 0.3))
		local on = WeaponWork.placesOf(WeaponWork.places(dagger), flake)
		expect(#on).toBe(#WorkData.FEW)
		local _, share = WeaponWork.motes(dagger)
		local alive = WeaponWork.fitted(dagger, flake).rate * share * (flake.life[1] + flake.life[2]) / 2
		expect(alive >= 3 and alive <= 5).toBe(true)
		expect(WeaponWork.rate(WeaponWork.of("axe1h", box(2.6, 0.15, 1, 0.2)), flake)).toBe(flake.rate)
	end)

	it("only the ribbon of a short weapon ends before the helmet", function()
		local dagger = WeaponWork.of("dagger", box(1.75, 0.24, 0.6, 0.3))
		expect(WeaponWork.overHelmet(dagger, 0.5, 1.6)).toBe(true)
		expect(WeaponWork.overHelmet(dagger, 0.5, 0)).toBe(false)
		expect(WeaponWork.overHelmet(dagger, 2, 1.6)).toBe(false)
		expect(WeaponWork.overHelmet(WeaponWork.of("sword1h", box(3.6, 0.19, 0.9, 0.3)), 0.5, 1.6)).toBe(false)
	end)

	it("every effect without a signature has at most 25 particles, on any weapon", function()
		for kind in WeaponFx.SEATS do
			local seat = WeaponWork.of(kind, box(if kind == "spear2h" then 6 else 3, 0.25, 0.6, 0.3))
			local _, share = WeaponWork.motes(seat)
			for _, id in PLAIN do
				local alive = 0
				for _, l in (CosmeticStyles.get(id, "weapon") :: any).layers do
					alive += WeaponWork.rate(seat, l) * (if l.keep then 1 else share) * l.life[2]
				end
				expect({ kind, id, alive <= WeaponFx.MAX_ALIVE }).toEqual({ kind, id, true })
			end
		end
	end)

	it("two marks stand across from each other", function()
		local spots = WeaponWork.spots(WeaponWork.of("shield", { -0.2, -1.1, -0.8 }, { 0.2, 1.1, 0.8 }), 2)
		expect(#spots).toBe(2)
		expect(spots[1].at[2] * spots[2].at[2] < 0 and spots[1].at[3] * spots[2].at[3] < 0).toBe(true)
	end)

	it("a glowing copy stands off by the same margin on every side", function()
		expect(math.abs(4 * WeaponWork.cover(4, 1.06) - 4 - 0.06) < 1e-6).toBe(true)
		expect(math.abs(1 * WeaponWork.cover(1, 1.06) - 1 - 0.06) < 1e-6).toBe(true)
		expect(WeaponWork.cover(0.01, 1.1) <= 1 + WorkData.COVER.most).toBe(true)
	end)
end)
