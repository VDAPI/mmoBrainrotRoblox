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
-- `only` = the layers it is for: "fire" the ones that flare, "rest" the others; "held" the ones that flare or are locked to
-- the weapon, "free" the others; "lead", "calm", "few" and "prod" the ones marked so, which have no other place then; nil = all.
export type Place = { at: Vec, size: Vec, up: Vec, shape: string, only: string? } -- shape "box" | "rim" | "ball"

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
	-- a crossbow's row goes along its prod, from one horn to the other: Y is the prod's place on the stock
	local prod = if work and form == "crossbow" then math.abs(work.to[3] - work.from[3]) else 0
	if work and prod <= math.abs(work.to[2] - work.from[2]) then
		prod = 0
	end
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
	if prod > 0 then
		local half = math.max(0.15, across / 2)
		from, to = from - half, to + half
	elseif form == "crossbow" and (to - from < 0.3 or to - from > 0.35 * whole) then
		from = to - 0.25 * whole -- (a row along the whole stock)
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
		deep = if prod > 0 then prod / 2 else deep
		x = if prod > 0 then (x :: number) + Data.PROD.over else 0.5 * wide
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
		kind = itemType,
		out = if (form == "blade" or form == "head") and to < Data.HIDDEN.reach
			then (if Data.HIDDEN.back[itemType] then -1 else 1)
			else nil,
	}
end

-- Where the particles of an effect are born on the working part: along the blade or the head, on both limbs of a bow, on
-- the rim of a shield, round an orb.
local function plainPlaces(seat: WeaponFx.Seat): { Place }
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
		local out: { Place } = {
			{
				at = { seat.x, middle, seat.z },
				size = { 0.2, long, seat.deep * 1.9 },
				up = tip,
				shape = "box",
			},
		}
		for _, spot in Data.PROD.spots do
			table.insert(out, {
				at = {
					seat.wide + spot[1],
					math.max(Data.HAND + 0.05, seat.to + spot[2]), -- (a prod may lie half a stud over the fist)
					seat.z + spot[3] * seat.deep,
				},
				size = { 0.1, 0.1, 0.1 },
				up = tip,
				shape = "box",
				only = "prod",
			})
		end
		return out
	elseif seat.form == "shield" then
		local at = { seat.x + seat.wide * 0.3, middle, seat.z }
		return { { at = at, size = { long * 0.96, 0.1, seat.deep * 1.92 }, up = { 1, 0, 0 }, shape = "rim" } }
	elseif seat.form == "orb" then
		local d = math.max(long, seat.deep * 2) * 1.15
		return { { at = { seat.x, middle, seat.z }, size = { d, d, d }, up = tip, shape = "ball" } }
	end
	-- a thick head would hide what is born inside it: its box stands a little out of it
	local round = if seat.form == "head" then 2.4 else 1.7
	local whole: Place = {
		at = { seat.x, middle, seat.z },
		size = { seat.wide * round, long * 0.94, seat.deep * round },
		up = tip,
		shape = "box",
	}
	if seat.kind == "halberd" then
		-- flames on the point and on the cutting edge, on both edges of a double one
		whole.only = "rest"
		local out: { Place } = { whole }
		local function edge(x: number, y: number, wide: number, high: number)
			table.insert(out, {
				at = { x, y, seat.z },
				size = { wide, high, seat.deep },
				up = tip,
				shape = "box",
				only = "fire",
			})
		end
		edge(seat.x + 0.78 * seat.wide, seat.from + 0.45 * long, 0.3 * seat.wide, 0.5 * long)
		if math.abs(seat.x) < 0.25 * seat.wide then
			edge(seat.x - 0.78 * seat.wide, seat.from + 0.45 * long, 0.3 * seat.wide, 0.5 * long)
		end
		edge(0, seat.to - 0.17 * long, 0.1, 0.3 * long)
		return out
	elseif seat.out then
		local side = seat.out
		-- behind the pauldron: past the tip and out from the body, the flames nearer to the metal
		local H = Data.HIDDEN
		whole.only = "held"
		whole.at = { seat.x, middle + H.past / 2, seat.z + seat.out * H.out / 2 }
		local from, to = seat.from + H.from * long, seat.to + H.past
		local out: { Place } = {
			whole,
			{
				at = { seat.x, (from + to) / 2, seat.z + seat.out * H.out },
				size = { math.max(0.3, seat.wide * round), to - from, 0.3 },
				up = tip,
				shape = "box",
				only = "free",
			},
		}
		for _, spot in Data.FEW do
			table.insert(out, {
				at = { seat.x, seat.to + spot[1] * math.max(1, long), seat.z + side * spot[2] },
				size = { 0.1, 0.1, 0.1 },
				up = tip,
				shape = "box",
				only = "few",
			})
		end
		return out
	elseif seat.form == "blade" then
		-- fire in two halves, each with its share: from the guard to the tip, never all in one spot
		whole.only = "rest"
		local out: { Place } = { whole }
		for _, share in { 0.265, 0.735 } do
			table.insert(out, {
				at = { seat.x, seat.from + share * long, seat.z },
				size = { whole.size[1], long * 0.47, whole.size[3] },
				up = tip,
				shape = "box",
				only = "fire",
			})
		end
		return out
	end
	return { whole }
end

function WeaponWork.places(seat: WeaponFx.Seat): { Place }
	local out = plainPlaces(seat)
	local lead = if seat.out then nil else Data.LEAD[seat.kind]
	if lead then
		local long = seat.to - seat.from
		local thick = if seat.form == "head" then 2.4 else 1.7
		table.insert(out, {
			at = {
				if seat.form == "head" then 0 else seat.x,
				seat.from + (lead.from + lead.to) / 2 * long + lead.past,
				seat.z + lead.out,
			},
			size = { seat.wide * thick, (lead.to - lead.from) * long, seat.deep * 1.7 },
			up = { 0, 1, 0 },
			shape = "box",
			only = "lead",
		})
		local calm = Data.CALM[seat.kind]
		if calm then
			local place = table.clone(out[#out])
			place.at = { place.at[1], place.at[2] - calm.drop, place.at[3] }
			place.only = "calm"
			table.insert(out, place)
		end
	end
	return out
end

-- Whether the layer `l` of an effect is born on `place`.
function WeaponWork.takes(place: Place, l: CosmeticStyles.Layer): boolean
	local fire = l.flare ~= nil
	local held = fire or l.locked == true or l.hidden == 0
	local only = place.only
	return only == nil
		or (only == "lead" and l.lead == true)
		or (only == "calm" and l.lead == true and l.calm == true)
		or (only == "few" and l.few ~= nil)
		or (only == "prod" and l.prod ~= nil)
		or (only == "fire" and fire)
		or (only == "rest" and not fire)
		or (only == "held" and held)
		or (only == "free" and not held)
end

-- the places for the layers marked so alone
local OWN: { [string]: boolean } = { lead = true, calm = true, few = true, prod = true }

-- The places of `places` for the layer `l`.
function WeaponWork.placesOf(places: { Place }, l: CosmeticStyles.Layer): { number }
	local out: { number }, own: { number } = {}, {}
	for i, place in places do
		if WeaponWork.takes(place, l) then
			table.insert(if OWN[place.only or ""] then own else out, i)
		end
	end
	for _, i in own do
		if places[i].only == "calm" then
			return { i } -- in the place of the other layers that lead
		end
	end
	return if #own > 0 then own else out
end

-- Where the marks of an effect sit on the edge of an off-hand (Data/CosmeticStyles `marks`), and how fast each one beats.
-- `count` = how many of them (all without it; two stand across from each other).
function WeaponWork.spots(seat: WeaponFx.Seat, count: number?): { { at: Vec, beat: number } }
	local out = {}
	local every = if count then math.max(1, #Data.SPOTS // count) else 1
	local middle, half = (seat.from + seat.to) / 2, (seat.to - seat.from) / 2
	for i = 1, #Data.SPOTS, every do
		local spot = Data.SPOTS[i]
		local a = math.rad(spot[1])
		local c, s = math.cos(a), math.sin(a)
		local at: Vec
		if seat.form == "shield" then
			-- (a shield narrows to its foot)
			local corner = if s > 0 then { 0.95, 0.84 } else { 0.62, -0.62 }
			local across = (if c > 0 then 1 else -1) * corner[1] * seat.deep
			at = { seat.x + seat.wide * 0.4, middle + corner[2] * half, seat.z + across }
		elseif seat.form == "book" then
			-- the corners of its cover
			at = { seat.x + (if c > 0 then 1 else -1) * seat.wide, middle + (if s > 0 then 1 else -1) * half, seat.z }
		else
			at = { seat.x - 0.3 * seat.wide, middle + s * half, seat.z + c * seat.deep }
		end
		table.insert(out, { at = at, beat = spot[2] })
	end
	return out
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
	local H = Data.HIDDEN
	if l.flare and seat.form == "blade" then
		if l.locked then
			return size * (if seat.out then H.haze else Data.HAZE), 1, 0
		end
		if seat.out then
			return size * H.flame, H.high, H.fall
		end
		return size * Data.BLADE, 1, 0
	elseif l.flare and seat.kind == "halberd" then
		if l.locked then
			return size, 1, 0
		end
		local C = Data.CLING
		return math.min(size, C.share * (seat.to - seat.from) / math.max(l.size[1], l.size[2])), C.high, C.lift
	elseif l.flare and hafted(seat) then
		local more = if seat.out then H.more else 1
		return size * l.flare * more, Data.TONGUE * more, 0
	elseif seat.out and not l.sign and not l.locked and l.light >= 0.9 then
		local own = l.hidden or 1
		local grown = size * (if own == 0 then 1.6 else H.lit * own)
		return math.max(size, math.min(grown, H.most / math.max(l.size[1], l.size[2]))),
			1,
			if own == 0 then 0 else H.lift
	elseif l.behind and Data.BEHIND[seat.kind] then
		size *= l.behind
	end
	local lead = if l.lead then Data.LEAD[seat.kind] else nil
	if lead then
		size *= lead.more
	end
	return size * (if seat.form == "bow" then l.bow or 1 elseif seat.form == "crossbow" then l.prod or 1 else 1), 1, 0
end

-- The size of the particles of `l` here at birth and at the end, `scale` (WeaponWork.layer) times the layer's. One that
-- leads and would grow over the limit is born bigger instead.
function WeaponWork.sizes(seat: WeaponFx.Seat, l: CosmeticStyles.Layer, scale: number): { number }
	local from, to = l.size[1] * scale, l.size[2] * scale
	if l.lead and Data.LEAD[seat.kind] then
		local most, calm = Data.LEAD_MOST, if l.calm then Data.CALM[seat.kind] else nil
		local share = if calm then calm.share else 1
		return { share * math.min(most, from + 0.35 * math.max(0, to - most)), share * math.min(most, to) }
	end
	return { from, to }
end

-- How many particles of `l` are born here a second, before the share of the length (WeaponWork.motes).
function WeaponWork.rate(seat: WeaponFx.Seat, l: CosmeticStyles.Layer): number
	if seat.out then
		return l.few or l.rate
	end
	if l.prod and seat.form == "crossbow" then
		return l.rate * Data.PROD.rate
	end
	return if l.few and l.lead and Data.LEAD[seat.kind] then l.few * Data.FEW_LEAD else l.rate
end

-- How far off upright its particles are born, degrees (nil = turned any way): flames stand up on a blade.
function WeaponWork.tilt(seat: WeaponFx.Seat, l: CosmeticStyles.Layer): number?
	return if seat.form == "blade" then l.lean or l.tilt else l.tilt
end

-- The same layer as this weapon wears it.
function WeaponWork.fitted(seat: WeaponFx.Seat, l: CosmeticStyles.Layer): CosmeticStyles.Layer
	local scale, high, lift = WeaponWork.layer(seat, l)
	local own = table.clone(l) :: any
	own.size, own.speed = WeaponWork.sizes(seat, l, scale), l.speed * high
	own.rate = WeaponWork.rate(seat, l)
	own.rise = l.rise + lift
	own.tilt = WeaponWork.tilt(seat, l)
	return own
end

-- How much of a glow is left on this weapon (Data/CosmeticStyles Glow.haft, .bare): one mesh has one glow, so a lit haft
-- would be as strong as the head, and a lit blade hides its own steel under the flames.
function WeaponWork.veil(seat: WeaponFx.Seat, haft: number?, bare: number?): number
	return if hafted(seat) then haft or 1 elseif seat.form == "blade" then bare or 1 else 1
end

-- How far from the butt the glow of this weapon ends, studs.
function WeaponWork.butt(seat: WeaponFx.Seat): number
	return if seat.kind == "spear2h" or seat.kind == "halberd" then Data.BUTT else 0
end

-- A weapon whose tip flies by the wearer's helmet in a swing.
function WeaponWork.beside(seat: WeaponFx.Seat): boolean
	return seat.form == "staff" or seat.out ~= nil
end

-- The ends of the ribbon a swing leaves, across its way: along the blade or the head; on the upper limb of a bow.
function WeaponWork.sweep(seat: WeaponFx.Seat): (Vec, Vec)
	if seat.form == "bow" then
		return { seat.wide - seat.sag * 0.92, 0.96 * seat.to, seat.z }, { seat.wide, 0.35 * seat.to, seat.z }
	elseif seat.form == "crossbow" then
		return { seat.wide * 0.5, seat.to, seat.z }, { seat.wide * 0.5, seat.from, seat.z }
	end
	local past = if WeaponWork.beside(seat) then Data.PAST else 0
	local foot = seat.from + (if seat.out then 0.9 else Data.SWEEP[seat.form] or 0) * (seat.to - seat.from)
	return { seat.x, seat.to + past, seat.z }, { seat.x, foot, seat.z }
end

-- The middle of the weapon's own ribbon, usually `usual` studs wide, whose outer rim runs along the tip, and its width here.
function WeaponWork.sheet(seat: WeaponFx.Seat, usual: number): (Vec, number)
	local width = usual * (if WeaponWork.beside(seat) then Data.NARROW else 1)
	local tip, foot = WeaponWork.sweep(seat)
	local back = math.min(0.7 * width, (tip[2] - foot[2]) / 2)
	local k = back / math.max(0.01, tip[2] - foot[2])
	return { tip[1] + (foot[1] - tip[1]) * k, tip[2] - back, tip[3] }, width
end

-- How far the outer rim of the weapon's own ribbon, `width` studs wide, lies from its middle: where the bright line of an
-- effect without a signature runs (`line` studs wide), in the weapon's frame.
function WeaponWork.rim(seat: WeaponFx.Seat, width: number, line: number): Vec
	local tip, foot = WeaponWork.sweep(seat)
	local d = { tip[1] - foot[1], tip[2] - foot[2], tip[3] - foot[3] }
	local k = (width - line) / 2 / math.max(0.01, math.sqrt(d[1] ^ 2 + d[2] ^ 2 + d[3] ^ 2))
	return { d[1] * k, d[2] * k, d[3] * k }
end

-- Whether a ribbon's end at `x` studs to the side and `y` studs over the middle of the wearer's root would lie over the
-- helmet: only a weapon as short as a dagger swings that near to it.
function WeaponWork.overHelmet(seat: WeaponFx.Seat, x: number, y: number): boolean
	return seat.out ~= nil and math.abs(x) < Data.HELMET.side and y > Data.HELMET.high
end

-- How much bigger a glowing copy of a thing `size` studs along one side is, for a style that says `grow`.
function WeaponWork.cover(size: number, grow: number): number
	local C = Data.COVER
	return 1 + math.min(C.most, 2 * C.margin * math.max(0, grow - 1) / math.max(0.02, size))
end

return WeaponWork
