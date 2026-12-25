--!strict
-- The working part of a held weapon, pure: what a weapon effect sits on. Everything is in the weapon's frame (Data/WeaponFx):
-- the palm at the origin, +Y to the tip, +X the edge, Z the sides; studs. Util/WeaponFxLook.hold measures a weapon once,
-- when it is put on; nothing here runs every frame.

local CosmeticStyles = require("../Data/CosmeticStyles")
local Data = require("../Data/WeaponWork")
local WeaponFx = require("../Data/WeaponFx")

local WeaponWork = {}

type Vec = { number }

-- Where particles are born: a box (`up` = its Y) or, with `rim`, the edge of a disc square to `up`, or the skin of a ball.
export type Place = { at: Vec, size: Vec, up: Vec, shape: string } -- "box" | "rim" | "ball"

local OFFHANDS: { [string]: string } = { shield = "shield", tome = "book", relic = "book", orb = "orb" }

-- `v` between two bounds, the first one when they cross or `v` is no number.
local function hold(v: number, least: number, most: number): number
	if v ~= v or most < least then
		return least
	end
	return math.clamp(v, least, most)
end

-- What an effect does on an off-hand of `itemType`: "shield" | "book" | "orb", nil for a quiver and for weapons.
function WeaponWork.offhand(itemType: string): string?
	return OFFHANDS[itemType]
end

-- Whether a part under a held weapon called `name` is the weapon itself: measured, and copied by the glow.
function WeaponWork.counts(name: string): boolean
	return name ~= Data.ORNAMENT
end

local function numbers(list: any, count: number): boolean
	if type(list) ~= "table" then
		return false
	end
	for i = 1, count do
		local v = list[i]
		if type(v) ~= "number" or v ~= v or math.abs(v) > 20 then
			return false
		end
	end
	return true
end

-- `work` if it is a whole, usable Data/WeaponWork.Work, else nil: the box is measured then.
local function sound(work: any): Data.Work?
	if
		type(work) ~= "table"
		or not numbers(work.from, 3)
		or not numbers(work.to, 3)
		or not numbers({ work.width }, 1)
	then
		return nil
	end
	local a, b = work.from, work.to
	local long = (a[1] - b[1]) ^ 2 + (a[2] - b[2]) ^ 2 + (a[3] - b[3]) ^ 2
	return if work.width > 0 and long > 0.01 then work else nil
end

-- The exact working parts in the rows of `tables` (Data/WeaponLooks.assets, Data/WeaponModels when the game has it), by the
-- name of the model: a row's own `model`, else its key. Rows may lie a table or two deep.
function WeaponWork.index(tables: { any }): { [string]: Data.Work }
	local out: { [string]: Data.Work } = {}
	local function walk(rows: any, depth: number)
		for key, row in rows do
			if type(row) ~= "table" then
				continue
			end
			local work = sound(row.work)
			if work then
				out[if type(row.model) == "string" then row.model else tostring(key)] = work
			elseif depth < 3 and row.model == nil then
				walk(row, depth + 1)
			end
		end
	end
	for _, rows in tables do
		if type(rows) == "table" then
			walk(rows, 1)
		end
	end
	return out
end

-- The working part of a weapon of `itemType` whose box goes from `lo` to `hi`, with the model's own `marks` if it has
-- any; `exact` = the working part its row gives (Data/WeaponWork.Work), instead of the one worked out from the box.
function WeaponWork.of(itemType: string, lo: Vec, hi: Vec, marks: Data.Marks?, exact: Data.Work?): WeaponFx.Seat
	local work = sound(exact)
	local across = if work then work.width else math.max(hi[1] - lo[1], hi[3] - lo[3])
	if itemType == "spear2h" and across > Data.HALBERD then
		itemType = "halberd"
	end
	local base = WeaponFx.seatOf(itemType)
	local rule = Data.RULES[itemType] or Data.RULES.sword1h
	local form = OFFHANDS[itemType] or base.form
	local m: Data.Marks = if work then {} else marks or {}
	local side: Vec = { math.max(0.02, hi[1] - lo[1]), math.max(0.1, hi[2] - lo[2]), math.max(0.02, hi[3] - lo[3]) }
	local whole = side[2]
	local widest = math.max(side[1], side[3])
	local mx, mz = (lo[1] + hi[1]) / 2, (lo[3] + hi[3]) / 2
	local two = form == "bow" or OFFHANDS[itemType] ~= nil

	-- its ends
	local to = lo[2] + whole * hold(m.to or 1, 0.3, 1)
	local from: number
	if m.from and not two then
		from = lo[2] + whole * m.from
	elseif form == "blade" then
		-- the palm holds the middle of the handle: the guard is about as far over it as the pommel under it
		from = hold(-lo[2] * 0.85, Data.HAND, 0.35 * to)
	elseif form == "crossbow" then
		from = to - 0.25 * whole
	elseif two then
		from = lo[2]
	else
		from = to - hold(rule.tall * widest, rule.least * whole, rule.most * whole)
	end
	-- the middle of the thing, from which an off-hand's row counts
	local low, x, z, sag = -lo[2], nil :: number?, nil :: number?, hi[1] - lo[1] - 0.12
	if work then
		local a, b = work.from, work.to
		local centre = if OFFHANDS[itemType] then { mx, (lo[2] + hi[2]) / 2, mz } else { 0, 0, 0 }
		from, to = centre[2] + math.min(a[2], b[2]), centre[2] + math.max(a[2], b[2])
		x, z = centre[1] + (a[1] + b[1]) / 2, centre[3] + (a[3] + b[3]) / 2
		if form == "bow" then
			low = -from
			sag = hold(hi[1], 0.06, 0.4) - (x :: number)
		end
	end
	if form == "crossbow" and to - from < 0.3 then
		from = to - 0.25 * whole -- (a row that goes along the prod)
	end
	if not two then
		to = math.max(to, Data.HAND + 0.3)
		from = hold(from, Data.HAND, to - 0.3)
	end

	-- its sides
	local wide, deep = side[1] / 2, side[3] / 2
	if form == "blade" then
		wide = hold(wide * 0.36, 0.07, 0.12 * (to - from)) -- the box is as wide as the guard
		deep = hold(deep * 0.35, 0.03, 0.12)
	elseif form == "bow" then
		wide = hold(hi[1], 0.06, 0.4) -- the riser's front
		deep = hold(deep, 0.05, 0.16)
	elseif form == "crossbow" then
		wide = hold(hi[1], 0.08, 0.5)
	end
	if work and not two and form ~= "crossbow" then -- (the sides of an off-hand are its own box's)
		wide = work.width / 2
		widest = math.max(work.width, side[3])
	end
	wide = hold(if m.wide then m.wide * whole else wide, 0.03, 1.5)
	deep = hold(if m.deep then m.deep * whole else deep, 0.03, 1.8)

	-- its size, by the measure of its form
	local measure = widest
	if form == "blade" then
		measure = to - from
	elseif form == "spear" or form == "bow" or form == "shield" then
		measure = whole
	elseif form == "crossbow" then
		measure = deep * 2
	end
	local G = Data.GROW
	local size = base.size * hold((measure / rule.usual) ^ G.power, G.least, G.most)

	return {
		form = form,
		size = hold(size, 0.45, 1.3),
		wide = wide,
		deep = deep,
		from = from,
		to = to,
		x = hold(
			if x then x elseif m.x then mx + m.x * whole elseif form == "blade" then hold(mx, -0.2, 0.2) else mx,
			-1.5,
			1.5
		),
		z = hold(if z then z elseif m.z then mz + m.z * whole else mz, -1.5, 1.5),
		low = math.max(0.3, low),
		-- the ends of a bow bend back to the string, the back of its box
		sag = hold(sag, 0.1, 0.8),
	}
end

-- Where the particles of an effect are born on the working part: along the blade or the head, on both limbs of a bow, on
-- the rim of a shield, round an orb.
function WeaponWork.places(seat: WeaponFx.Seat): { Place }
	local tip: Vec = { 0, 1, 0 }
	local long = seat.to - seat.from
	local middle = (seat.from + seat.to) / 2
	if seat.form == "bow" then
		local out: { Place } = {}
		for i, reach in { seat.to, seat.low } do
			local limb = if i == 1 then 1 else -1
			-- (from over the fist to short of the end: a straight box along a bent limb)
			local a, b = 0.3 * reach, 0.96 * reach
			local xa, xb = seat.wide - seat.sag * 0.09, seat.wide - seat.sag * 0.92
			local dx, dy = (xb - xa) * limb, b - a
			local n = math.sqrt(dx * dx + dy * dy)
			out[i] = {
				at = { (xa + xb) / 2 - 0.05, limb * (a + b) / 2, seat.z },
				size = { 0.16, n, seat.deep * 2 },
				up = { dx / n, dy / n, 0 },
				shape = "box",
			}
		end
		return out
	elseif seat.form == "crossbow" then
		return {
			{
				at = { seat.wide * 0.5, middle, seat.z },
				size = { 0.2, long, seat.deep * 1.9 },
				up = tip,
				shape = "box",
			},
		}
	elseif seat.form == "shield" then
		local at = { seat.x + seat.wide * 0.3, middle, seat.z }
		return { { at = at, size = { long * 0.96, 0.1, seat.deep * 1.92 }, up = { 1, 0, 0 }, shape = "rim" } }
	elseif seat.form == "orb" then
		local d = math.max(long, seat.deep * 2) * 1.15
		return { { at = { seat.x, middle, seat.z }, size = { d, d, d }, up = tip, shape = "ball" } }
	end
	-- a thick head would hide what is born inside it: its box stands a little out of it
	local round = if seat.form == "head" then 2.4 else 1.7
	return {
		{
			at = { seat.x, middle, seat.z },
			size = { seat.wide * round, long * 0.94, seat.deep * round },
			up = tip,
			shape = "box",
		},
	}
end

-- The size and the rate of the particles there against Data/CosmeticStyles; the rate is that of all the places together.
function WeaponWork.motes(seat: WeaponFx.Seat): (number, number)
	local M = Data.MOTES
	local span = if seat.form == "bow" then seat.to + seat.low else math.max(seat.to - seat.from, seat.deep * 2)
	return hold(seat.size / M.size, M.least, M.most), hold(span / M.span, M.few, 1)
end

-- A head at the end of a haft (an axe, a hammer, a spear, a staff).
local function hafted(seat: WeaponFx.Seat): boolean
	return seat.form == "head" or seat.form == "spear" or seat.form == "staff"
end

-- The layer `l` of an effect on this weapon: its size and speed against Data/CosmeticStyles, and studs per second squared
-- its particles rise more.
function WeaponWork.layer(seat: WeaponFx.Seat, l: CosmeticStyles.Layer): (number, number, number)
	local size = WeaponWork.motes(seat)
	local short = seat.form == "blade" and seat.to - seat.from < Data.SHORT
	if l.flare and (hafted(seat) or short) then
		local more = if seat.size < Data.SMALL.size then Data.SMALL.more else 1
		return size * l.flare * more, Data.TONGUE * more, 0
	elseif seat.size < Data.SMALL.size and l.light >= 1 and not l.sign and not l.locked then
		return size * Data.SMALL.lit, 1, Data.SMALL.lift
	end
	return size * (if seat.form == "bow" then l.bow or 1 else 1), 1, 0
end

-- How much of a glow is left on this weapon (Data/CosmeticStyles Glow.haft): one mesh has one glow, so a lit haft would be
-- as strong as the head.
function WeaponWork.veil(seat: WeaponFx.Seat, haft: number?): number
	return if hafted(seat) then haft or 1 else 1
end

-- The ends of the ribbon a swing leaves, across its way: along the blade or the head; on the upper limb of a bow.
function WeaponWork.sweep(seat: WeaponFx.Seat): (Vec, Vec)
	if seat.form == "bow" then
		return { seat.wide - seat.sag * 0.92, 0.96 * seat.to, seat.z }, { seat.wide, 0.35 * seat.to, seat.z }
	elseif seat.form == "crossbow" then
		return { seat.wide * 0.5, seat.to, seat.z }, { seat.wide * 0.5, seat.from, seat.z }
	end
	local foot = seat.from + (Data.SWEEP[seat.form] or 0) * (seat.to - seat.from)
	return { seat.x, seat.to, seat.z }, { seat.x, foot, seat.z }
end

-- The middle of the weapon's own ribbon, `width` studs wide, whose outer rim runs along the tip.
function WeaponWork.sheet(seat: WeaponFx.Seat, width: number): Vec
	local tip, foot = WeaponWork.sweep(seat)
	local back = math.min(0.7 * width, (tip[2] - foot[2]) / 2)
	local k = back / math.max(0.01, tip[2] - foot[2])
	return { tip[1] + (foot[1] - tip[1]) * k, tip[2] - back, tip[3] }
end

-- How much bigger a glowing copy of a thing `size` studs along one side is, for a style that says `grow`.
function WeaponWork.cover(size: number, grow: number): number
	local C = Data.COVER
	return 1 + math.min(C.most, 2 * C.margin * math.max(0, grow - 1) / math.max(0.02, size))
end

return WeaponWork
