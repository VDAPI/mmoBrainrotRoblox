--!strict
-- Boss films (bossy.film): which action every attack, pattern, regular blow and state of a boss plays, and its server
-- timing, as the client plays it (CombatFxController "tele" / "hz" / "aw" -> AnimationController.MonsterAttack; the same
-- table as tests/bossstyles.spec `castsOf`), with the areas on the ground. A replaced attack is only its pattern.

local BasicBlow = require("../../../src/shared/Logic/BasicBlow")
local BipedMotion = require("../../../src/shared/Logic/BipedMotion")
local BipedStyles = require("../../../src/shared/Data/BipedStyles")
local BossMotions = require("../../../src/shared/Data/BossMotions")
local BossTuning: any = require("../../../src/shared/Data/BossTuning")
local Bosses = require("../../../src/shared/Data/Bosses")
local HazardGesture = require("../../../src/shared/Logic/HazardGesture")
local HazardPatterns: any = require("../../../src/shared/Data/HazardPatterns")
local MonsterAssets = require("../../../src/shared/Data/MonsterAssets")
local Telegraph = require("../../../src/shared/Logic/Telegraph")

local Casts = {}

-- (AnimationController BOSS_WINDUP_MAX; Config.MonsterLook.leapArc)
local BOSS_WINDUP_MAX = 8
local LEAP_FLY = 0.35

-- an area: x, z its origin in the root's frame (front -Z), yaw degrees to the left
export type Area = {
	shape: string,
	x: number,
	z: number,
	yaw: number,
	r: number?,
	ir: number?,
	an: number?,
	l: number?,
	w: number?,
}
export type Cast = {
	name: string, -- the action of the style
	what: string, -- the attack / pattern / state
	windup: number, -- the server's blow (seconds from the start)
	hit: number, -- the hit the action is given (not the same for Vaelgrath's held patterns)
	hold: number?,
	turn: { number }?,
	arc: { number }?,
	dist: number, -- the player's distance ahead
	reach: { number }?,
	areas: { Area },
	state: string?, -- a looped state instead of an action
	flying: boolean?,
	note: string?,
}

local function patternAreas(p: any, dist: number): { Area }
	local out: { Area } = {}
	for _, e in p.emitters do
		local n = math.max(1, e.count or 1)
		if e.kind == "lob" then
			if e.aim ~= "scatter" then
				table.insert(out, { shape = "circle", x = 0, z = -dist, yaw = 0, r = e.radius })
				for k = 2, n do
					local a = k * 2.4
					local s = (e.scatter or 0) * 0.8
					table.insert(
						out,
						{ shape = "circle", x = math.cos(a) * s, z = -dist + math.sin(a) * s, yaw = 0, r = e.radius }
					)
				end
			end
		elseif e.kind == "ring" then
			table.insert(out, { shape = "ring", x = 0, z = 0, yaw = 0, r = e.maxRadius, ir = e.maxRadius - e.thick })
		elseif e.kind == "sweep" then
			local span = math.abs(e.to - e.from) + e.cone
			table.insert(out, { shape = "cone", x = 0, z = 0, yaw = 0, r = e.radius, an = span })
		elseif e.kind == "wave" then
			local arms = if e.aim == "around" then e.arms or 1 else 1
			for k = 1, arms do
				table.insert(out, {
					shape = "line",
					x = 0,
					z = 0,
					yaw = 360 * (k - 1) / arms,
					l = math.min(e.length, 60),
					w = e.width,
				})
			end
		else
			local arms = if e.aim == "around" then e.arms or 1 else n
			for k = 1, arms do
				local yaw = if e.aim == "around"
					then 360 * (k - 1) / arms
					elseif n > 1 then (e.spread or 0) * ((k - 1) / (n - 1) - 0.5)
					else 0
				table.insert(out, {
					shape = "line",
					x = 0,
					z = 0,
					yaw = yaw,
					l = math.min(e.range or 40, 40),
					w = e.radius * 2,
				})
			end
		end
	end
	return out
end

-- Every cast of boss `id`, the attacks first.
function Casts.of(id: string): { Cast }
	local def = Bosses.byId[id]
	local styleId = MonsterAssets[id].motion :: string
	local style = BipedStyles.get(styleId) :: any
	local boss = style.boss
	local motions = BossMotions.get(id) :: any
	local tuning = BossTuning.patterns[id] or {}
	local extra = BossTuning.extra[id] or {}
	local out: { Cast } = {}
	-- (nil: a boss's blow lands at its raw windup up to 8 s; Vaelgrath is no `boss` style: the telegraph's 5 s cap, and a
	-- held pattern strikes only after its hold)
	local function timing(windup: number, hold: number): (number, number?)
		if boss then
			return math.clamp(windup, Telegraph.WINDUP_MIN, BOSS_WINDUP_MAX), if hold > 0 then hold else nil
		end
		return Telegraph.windup(windup) + hold, if hold > 0 then hold else nil
	end
	local function actionOf(what: string): (string, string?)
		local name = BipedMotion.pick(style, what, nil, 1, 1)
		return name, if style.abilities[what] then nil else "brak wpisu w abilities: gra ruch zapasowy"
	end
	local patternWind: { [string]: number } = {}
	for _, a in def.attacks do
		local swap = tuning.replace and tuning.replace[a.id]
		if swap then
			patternWind[swap] = a.windup
			continue
		end
		local name, note = actionOf(a.id)
		-- (a mark's gesture is its own windup; the circle runs on)
		local hit = timing(a.windup, 0)
		local action = style.actions[name]
		local far = if a.target == "threat" then 10 elseif a.target == "self" then 12 else 22
		if def.look.size >= 5 and far < 20 then
			far = 14
		end
		local onSpot = a.target ~= "self" and (a.shape == "circle" or a.shape == "ring")
		local list: { Area } = {
			{
				shape = a.shape,
				x = 0,
				z = if onSpot then -far else 0,
				yaw = 0,
				r = a.radius,
				ir = a.inner,
				an = a.angle,
				l = a.length,
				w = a.width,
			},
		}
		local add = tuning.add and tuning.add[a.id]
		if add then
			for _, area in patternAreas(HazardPatterns.get(add.pattern), far) do
				if add.at == "area" and onSpot then
					area.z -= far
				end
				table.insert(list, area)
			end
		end
		local leap = action.leap == true
		table.insert(out, {
			name = name,
			what = a.id,
			windup = a.windup,
			hit = hit,
			hold = nil,
			turn = nil,
			arc = if leap then { motions.attacks[a.id].arc or 6, LEAP_FLY } else nil,
			dist = if leap then far + 11 else far,
			reach = if onSpot or leap then { 0, 0, -far } else { 0, 0, 0 },
			areas = list,
			note = note,
		})
	end
	for _, kind in { "shield", "far" } do
		local e = extra[kind]
		if e and e.pattern then
			patternWind[e.pattern] = patternWind[e.pattern] or e.windup
		end
	end
	local ids = {}
	for patternId, gesture in motions.patterns do
		if not gesture.rides then
			table.insert(ids, patternId)
		end
	end
	table.sort(ids)
	for _, patternId in ids do
		local p = HazardPatterns.get(patternId)
		local t = HazardGesture.timing(p, patternWind[patternId])
		local hit, hold = timing(t.windup, t.hold)
		local name, note = actionOf(patternId)
		local insts: any = {}
		for _, e in p.emitters do
			if e.kind == "sweep" then
				table.insert(insts, { kind = "sweep", a = 0, from = math.rad(e.from), to = math.rad(e.to) })
			end
		end
		local from, to = HazardGesture.turnOf(p, insts, 0)
		local action = style.actions[name]
		table.insert(out, {
			name = name,
			what = patternId,
			windup = t.windup,
			hit = hit,
			hold = hold,
			turn = if action.channel and from and to then { from, to } else nil,
			arc = nil,
			dist = 22,
			reach = nil,
			areas = patternAreas(p, 22),
			flying = if patternId == "vg_skyShards" then true else nil,
			note = note,
		})
	end
	local wind = BasicBlow.wind(def.attack, "boss")
	local seen: { [string]: boolean } = {}
	local near = if def.attack == "ranged" then 20 elseif def.look.size >= 5 then 12 else 9
	for _, name in style.basic do
		if not seen[name] then
			seen[name] = true
			table.insert(
				out,
				{ name = name, what = "zwykły cios", windup = wind, hit = wind, dist = near, areas = {} } :: any
			)
		end
	end
	local function own(name: string, hit: number): number
		return BipedMotion.ownHit(style.actions[name]) or hit
	end
	local function extraState(name: string?, what: string, hit: number?)
		local action = name and style.actions[name]
		if name and action then
			local h = own(name, hit or action.strike)
			table.insert(out, { name = name, what = what, windup = h, hit = h, dist = 16, areas = {} } :: any)
		end
	end
	if boss then
		extraState(boss.roar, "ryk fazy", boss.roarHit)
		extraState(boss.rageRoar, "ryk szału", boss.roarHit)
		extraState(boss.stagger, "ogłuszenie", nil)
	else
		extraState(style.aggro, "ryk", 0.45)
	end
	extraState(style.spawn, "wejście", 0.5)
	for _, name in style.death do
		extraState(name, "śmierć", nil)
	end
	return out
end

-- The looped states filmed besides the actions.
function Casts.states(id: string): { Cast }
	local boss = (BipedStyles.get(MonsterAssets[id].motion :: string) :: any).boss
	local list = { "guard", "idle", "walk", "flinch" }
	if boss then
		table.insert(list, "enraged")
		if boss.shield then
			table.insert(list, "shielded")
		end
	else
		table.insert(list, "flight")
	end
	local out: { Cast } = {}
	for _, s in list do
		table.insert(out, { name = s, what = "stan", windup = 0, hit = 0, dist = 16, areas = {}, state = s } :: any)
	end
	return out
end

return Casts
