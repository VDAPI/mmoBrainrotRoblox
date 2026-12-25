--!strict
-- S6 density (PLAN §11): the monster budget (Logic/MonsterBudget) over the groups the server runs (Logic/SpawnerPlan).
-- The server is simulated the way MonsterService runs its spawner pass (1 s): plan, evict, spawn the most wanted
-- groups first within the cap less the reserve and spawnsPerTick, fixed places waiting hideWait s in a player's view.

local T = require("./Test")

local Config = require("../src/shared/Config")
local MonsterBudget = require("../src/shared/Logic/MonsterBudget")
local Rng = require("../src/shared/Logic/Rng")
local SpawnerPlan = require("../src/shared/Logic/SpawnerPlan")
local Spawns = require("../src/shared/Data/Spawns")

local RULES = Config.MonsterBudget :: any
local CAP = Config.MaxActiveMonsters

local function group(x: number, z: number, cost: number, opts: any?): MonsterBudget.Group
	local o = opts or {}
	return {
		x = x,
		y = 0,
		z = z,
		cost = cost,
		alive = o.alive or 0,
		busy = o.busy or false,
		awake = o.awake or false,
		asleep = o.asleep or 0,
	}
end

T.describe("Monster budget: one pass", function()
	T.it("wakes the nearest groups first and stops at the budget", function()
		local groups = {}
		for i = 1, 10 do
			table.insert(groups, group(i * 20, 0, 100))
		end
		local plan = MonsterBudget.plan(groups, { { x = 0, y = 0, z = 0 } }, RULES, 400 + RULES.reserve, 0)
		T.expect(plan.budget).toBe(400)
		T.expect(plan.order).toEqual({ 1, 2, 3, 4 })
		T.expect(plan.used).toBe(400)
	end)

	T.it("keeps a fighting group awake wherever it is, and never removes it", function()
		local groups = { group(5000, 0, 4, { alive = 4, busy = true }), group(10, 0, 4) }
		local plan = MonsterBudget.plan(groups, { { x = 0, y = 0, z = 0 } }, RULES, CAP, 0)
		T.expect(plan.awake[1]).toBe(true)
		T.expect(plan.order[1]).toBe(1)
		T.expect(#plan.evict).toBe(0)
	end)

	T.it("wakes within wakeRadius and keeps awake until keepRadius", function()
		local mid = (RULES.wakeRadius + RULES.keepRadius) / 2
		local players = { { x = 0, y = 0, z = 0 } }
		local cold = MonsterBudget.plan({ group(mid, 0, 4) }, players, RULES, CAP, 0)
		T.expect(cold.awake[1]).toBe(false)
		local warm = MonsterBudget.plan({ group(mid, 0, 4, { awake = true }) }, players, RULES, CAP, 0)
		T.expect(warm.awake[1]).toBe(true)
		local far = MonsterBudget.plan({ group(RULES.keepRadius + 1, 0, 4, { awake = true }) }, players, RULES, CAP, 0)
		T.expect(far.awake[1]).toBe(false)
	end)

	T.it("ignores players far above or below (a cave under a hill)", function()
		local plan = MonsterBudget.plan({ group(0, 0, 4) }, { { x = 0, y = RULES.maxRise + 1, z = 0 } }, RULES, CAP, 0)
		T.expect(plan.awake[1]).toBe(false)
	end)

	T.it("removes idle sleepers after sleepDespawn, at once (farthest first) when the awake need room", function()
		local players = { { x = 0, y = 0, z = 0 } }
		local idle = MonsterBudget.plan({ group(2000, 0, 4, { alive = 4, asleep = 10 }) }, players, RULES, CAP, 0)
		T.expect(#idle.evict).toBe(0)
		local stale = MonsterBudget.plan(
			{ group(2000, 0, 4, { alive = 4, asleep = RULES.sleepDespawn + 1 }) },
			players,
			RULES,
			CAP,
			0
		)
		T.expect(stale.evict).toEqual({ 1 })
		-- cap 100 + reserve: the near group brings 60, the two sleepers hold 30 each; one must go, the farther one
		local cap = 100 + RULES.reserve
		local groups = {
			group(10, 0, 60),
			group(3000, 0, 30, { alive = 30, asleep = 5 }),
			group(5000, 0, 30, { alive = 30, asleep = 5 }),
		}
		local tight = MonsterBudget.plan(groups, players, RULES, cap, 0)
		T.expect(tight.evict).toEqual({ 3 })
		-- a sleeper in a fight is never removed
		groups[3].busy = true
		T.expect(MonsterBudget.plan(groups, players, RULES, cap, 0).evict).toEqual({ 2 })
	end)

	T.it("counts the monsters without a group (world events, quests) against the budget", function()
		local plan = MonsterBudget.plan(
			{ group(10, 0, 50) },
			{ { x = 0, y = 0, z = 0 } },
			RULES,
			100,
			100 - RULES.reserve
		)
		T.expect(plan.budget).toBe(0)
		T.expect(plan.awake[1]).toBe(false)
	end)

	T.it("costs a living group what it rolled, an empty one its biggest spawn", function()
		T.expect(MonsterBudget.cost(2, 5, 8)).toBe(5)
		T.expect(MonsterBudget.cost(0, nil, 8)).toBe(8)
		T.expect(MonsterBudget.cost(6, 5, 8)).toBe(6)
	end)

	T.it("lowers the cap while the AI pass runs hot and brings it back when calm", function()
		local a = RULES.adapt
		T.expect(MonsterBudget.adapt(CAP, CAP, a.aiHotMs + 1, 60, RULES)).toBe(CAP - a.step)
		T.expect(MonsterBudget.adapt(a.floor, CAP, 99, 60, RULES)).toBe(a.floor)
		T.expect(MonsterBudget.adapt(CAP, CAP, 1, a.physicsHot - 1, RULES)).toBe(CAP - a.step)
		T.expect(MonsterBudget.adapt(CAP - a.step, CAP, a.aiCoolMs - 0.1, 60, RULES)).toBe(CAP)
		local between = (a.aiHotMs + a.aiCoolMs) / 2
		T.expect(MonsterBudget.adapt(CAP - a.step, CAP, between, 60, RULES)).toBe(CAP - a.step)
	end)
end)

T.describe("Monster budget: out of view", function()
	local viewer = { x = 0, y = 0, z = 0, fx = 1, fz = 0, arrived = false }
	T.it("a spot near and in front is seen; behind, far or just after arriving it is not", function()
		T.expect(#MonsterBudget.seen(100, 0, 0, { viewer }, RULES)).toBe(1)
		T.expect(#MonsterBudget.seen(-100, 0, 0, { viewer }, RULES)).toBe(0)
		T.expect(#MonsterBudget.seen(RULES.hideRadius + 1, 0, 0, { viewer }, RULES)).toBe(0)
		local arrived = table.clone(viewer)
		arrived.arrived = true
		T.expect(#MonsterBudget.seen(100, 0, 0, { arrived }, RULES)).toBe(0)
		-- right beside the player counts as seen whatever it faces
		T.expect(#MonsterBudget.seen(-10, 0, 0, { viewer }, RULES)).toBe(1)
	end)

	T.it("a player appears when it jumps farther than arriveJump in one pass (or has no last place)", function()
		local here = { x = 0, y = 0, z = 0 }
		T.expect(MonsterBudget.jumped(nil, here, RULES)).toBe(true)
		T.expect(MonsterBudget.jumped(here, { x = 30, y = 0, z = 0 }, RULES)).toBe(false)
		T.expect(MonsterBudget.jumped(here, { x = RULES.arriveJump + 1, y = 0, z = 0 }, RULES)).toBe(true)
	end)
end)

-- The server ------------------------------------------------------------------------------------------------------

local PLAN = SpawnerPlan.all(Spawns.byMap)
local FIELDS: { SpawnerPlan.Entry } = {}
for _, e in PLAN do
	if e.variant == "normal" then
		table.insert(FIELDS, e)
	end
end

type SimGroup = {
	e: SpawnerPlan.Entry,
	x: number,
	y: number,
	z: number,
	alive: number,
	rolled: number,
	spawned: boolean,
	respawnAt: number?,
	awake: boolean,
	asleepSince: number,
	hideSince: number?,
}
type SimPlayer = { x: number, y: number, z: number, fx: number, fz: number, arrivedAt: number }

local function newServer(): { groups: { SimGroup }, now: number, maxLive: number, rng: Rng.Rng }
	local groups = {}
	for _, e in PLAN do
		table.insert(groups, {
			e = e,
			x = e.origin.x,
			y = e.origin.y,
			z = e.origin.z,
			alive = 0,
			rolled = 0,
			spawned = false,
			respawnAt = nil,
			awake = false,
			asleepSince = 0,
			hideSince = nil,
		})
	end
	return { groups = groups, now = 0, maxLive = 0, rng = Rng.new(66) }
end

local function roams(e: SpawnerPlan.Entry): boolean
	return e.data.variant == "normal"
		and e.data.lair == nil
		and e.data.post == nil
		and e.data.route == nil
		and e.herdRoute == nil
		and e.patrol == nil
		and (e.area ~= nil or e.cave ~= nil)
end

-- One spawner pass of the server (MonsterService.updateSpawners) with `players`; `outside` monsters have no group.
local function pass(server: any, players: { SimPlayer }, outside: number?)
	local now = server.now
	local list: { MonsterBudget.Group } = {}
	local positions = {}
	local viewers = {}
	for _, p in players do
		table.insert(positions, { x = p.x, y = p.y, z = p.z })
		table.insert(viewers, {
			x = p.x,
			y = p.y,
			z = p.z,
			fx = p.fx,
			fz = p.fz,
			arrived = now - p.arrivedAt < RULES.arriveGrace,
		})
	end
	local live = outside or 0
	for i, g in server.groups do
		live += g.alive
		list[i] = {
			x = g.x,
			y = g.y,
			z = g.z,
			cost = MonsterBudget.cost(g.alive, if g.spawned and g.alive > 0 then g.rolled else nil, g.e.maxSize),
			alive = g.alive,
			busy = false,
			awake = g.awake,
			asleep = if g.awake then 0 else now - g.asleepSince,
		}
	end
	local plan = MonsterBudget.plan(list, positions, RULES, CAP, outside or 0)
	for _, i in plan.evict do
		local g = server.groups[i]
		live -= g.alive
		g.alive = 0
		g.spawned = false
	end
	for i, g in server.groups do
		if plan.awake[i] ~= g.awake then
			g.awake = plan.awake[i]
			g.asleepSince = now
		end
		if not g.awake then
			g.hideSince = nil
		end
	end
	local left = RULES.spawnsPerTick
	for _, i in plan.order do
		if left <= 0 then
			break
		end
		local g = server.groups[i]
		local action = nil
		if g.respawnAt and g.respawnAt <= now then
			action = if g.alive == 0 then "respawn" else "refill"
		elseif not g.spawned or (g.alive == 0 and g.respawnAt == nil) then
			action = "fresh"
		end
		if action then
			local cost = MonsterBudget.cost(g.alive, if g.spawned and g.alive > 0 then g.rolled else nil, g.e.maxSize)
			local need = math.max(1, cost - g.alive)
			if live + need <= CAP - RULES.reserve then
				local hidden = (action ~= "refill" and roams(g.e))
					or #MonsterBudget.seen(g.x, g.y, g.z, viewers, RULES) == 0
				local wait = false
				if not hidden then
					g.hideSince = g.hideSince or now
					wait = now - (g.hideSince :: number) < RULES.hideWait
				end
				if not wait then
					g.hideSince = nil
					if action ~= "refill" then
						g.rolled = server.rng:int(math.max(1, math.min(g.e.data.count, g.e.maxSize)), g.e.maxSize)
					end
					local made = g.rolled - g.alive
					g.alive = g.rolled
					g.spawned = true
					g.respawnAt = nil
					live += made
					left -= made
				end
			end
		end
	end
	server.maxLive = math.max(server.maxLive, live)
	server.now += 1
	return plan
end

-- Kills `share` of the awake groups' members near players this pass (their groups respawn in their window).
local function hunt(server: any, share: number)
	for _, g in server.groups do
		if g.awake and g.alive > 0 and server.rng:chance(share) then
			g.alive -= 1
			local r = g.e.data.respawn
			g.respawnAt = server.now + server.rng:float(r.min, r.max)
		end
	end
end

local function spreadPlayers(rng: Rng.Rng, n: number): { SimPlayer }
	local out = {}
	for _ = 1, n do
		local e = FIELDS[rng:int(1, #FIELDS)]
		local a = rng:float(0, math.pi * 2)
		table.insert(out, {
			x = e.origin.x + rng:float(-30, 30),
			y = e.origin.y,
			z = e.origin.z + rng:float(-30, 30),
			fx = math.cos(a),
			fz = math.sin(a),
			arrivedAt = -100,
		})
	end
	return out
end

-- Players walk on (16 studs/s, turning now and then).
local function walk(rng: Rng.Rng, players: { SimPlayer })
	for _, p in players do
		if rng:chance(0.1) then
			local a = rng:float(0, math.pi * 2)
			p.fx, p.fz = math.cos(a), math.sin(a)
		end
		p.x += p.fx * 16
		p.z += p.fz * 16
	end
end

local function within(g: SimGroup, p: SimPlayer, r: number): boolean
	local dx, dz = g.x - p.x, g.z - p.z
	return dx * dx + dz * dz <= r * r and math.abs(g.y - p.y) < RULES.maxRise
end

T.describe("Monster budget: the server", function()
	T.it("runs every group the plan holds, each one able to spawn", function()
		local ids: { [string]: boolean } = {}
		for _, e in PLAN do
			T.expect(e.maxSize >= math.max(1, e.data.count)).toBe(true)
			if e.indexed then
				T.expect({ e.data.id, ids[e.data.id] }).toEqual({ e.data.id, nil })
				ids[e.data.id] = true
			end
		end
		T.expect(#PLAN > 500).toBe(true)
	end)

	T.it("never holds more than the cap with players spread over every map", function()
		for _, n in { 1, 10, 30, 50 } do
			local server = newServer()
			local rng = Rng.new(n)
			local players = spreadPlayers(rng, n)
			for tick = 1, 240 do
				walk(rng, players)
				if tick % 60 == 0 then
					players = spreadPlayers(rng, n) -- everybody takes a wagon
					for _, p in players do
						p.arrivedAt = server.now
					end
				end
				pass(server, players, if tick % 50 < 20 then 40 else 0)
				hunt(server, 0.05)
			end
			T.expect({ n, server.maxLive <= CAP - RULES.reserve }).toEqual({ n, true })
		end
	end)

	-- 2026-12-25: over 12 seeds (one lucky seed passed before) and to FILLED studs: ten spread players use the whole cap,
	-- so on dense grounds the last ring before wakeRadius waits (before and after that day's packs alike: never < 259)
	local FILLED = 250
	T.it("fills a player's ground within 8 s of arriving while 9 others hunt elsewhere", function()
		for seed = 9, 20 do
			local server = newServer()
			local rng = Rng.new(seed)
			local others = spreadPlayers(rng, 9)
			for _ = 1, 60 do
				pass(server, others)
				hunt(server, 0.05)
			end
			-- a ground nobody hunts now (its groups wait on no respawn timer)
			local me = spreadPlayers(rng, 1)[1]
			local function lonely(p: SimPlayer): boolean
				for _, o in others do
					if MonsterBudget.nearest(p.x, p.y, p.z, { o }, math.huge) < RULES.wakeRadius + RULES.keepRadius then
						return false
					end
				end
				return true
			end
			while not lonely(me) do
				me = spreadPlayers(rng, 1)[1]
			end
			me.arrivedAt = server.now
			local all = table.clone(others)
			table.insert(all, me)
			local full = false
			for _ = 1, 8 do
				pass(server, all)
				full = true
				for _, g in server.groups do
					if within(g, me, FILLED) and (not g.spawned or g.alive < g.rolled) then
						full = false
					end
				end
				if full then
					break
				end
			end
			T.expect({ seed, full }).toEqual({ seed, true })
		end
	end)

	T.it("gives every one of 50 spread players its nearest groups first", function()
		local server = newServer()
		local rng = Rng.new(50)
		local players = spreadPlayers(rng, 50)
		local plan
		for _ = 1, 30 do
			plan = pass(server, players)
		end
		for k, p in players do
			local best, bestD = nil, math.huge
			for i, g in server.groups do
				local d = MonsterBudget.nearest(g.x, g.y, g.z, { p }, RULES.maxRise)
				if d < bestD then
					best, bestD = i, d
				end
			end
			if best and bestD <= RULES.wakeRadius then
				T.expect({ k, plan.awake[best] }).toEqual({ k, true })
				T.expect({ k, server.groups[best].alive > 0 }).toEqual({ k, true })
			end
		end
		T.expect(server.maxLive <= CAP - RULES.reserve).toBe(true)
	end)

	T.it("puts a ground to sleep once its player leaves, and removes its groups after sleepDespawn", function()
		local server = newServer()
		local rng = Rng.new(3)
		local me = spreadPlayers(rng, 1)[1]
		for _ = 1, RULES.hideWait + 3 do
			pass(server, { me })
		end
		local home: { SimGroup } = {}
		for _, g in server.groups do
			if within(g, me, RULES.wakeRadius) then
				T.expect(g.alive > 0).toBe(true)
				table.insert(home, g)
			end
		end
		T.expect(#home > 0).toBe(true)
		local away = table.clone(me)
		away.x += 5000
		away.arrivedAt = server.now
		pass(server, { away })
		for _, g in home do
			if not within(g, away, RULES.keepRadius) then
				T.expect(g.awake).toBe(false)
			end
		end
		for _ = 1, RULES.sleepDespawn + 2 do
			pass(server, { away })
		end
		for _, g in home do
			if not within(g, away, RULES.keepRadius) then
				T.expect(g.alive).toBe(0)
			end
		end
	end)
end)
