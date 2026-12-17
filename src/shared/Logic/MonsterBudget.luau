--!strict
-- The server's monster budget (S6 density, docs/zespol/swiat/PLAN.md §11): which groups may live and think, so the
-- hunting grounds round the players are full while the server never runs more than its cap. Pure (MonsterService
-- feeds it every spawner pass; tests/monsterbudget.spec runs whole servers of players on it).
--   * a group wakes when a player stands within `wakeRadius` (flat distance, |dy| < maxRise) and stays awake until
--     every player is past `keepRadius` (no flapping at the edge);
--   * priority: groups in a fight first (they are never put to sleep), then the nearest to any player: the grounds
--     where players stand fill first, the far edge of a ring gives way when the server is full;
--   * a group costs its members (a pack is one group for its walk and its fight, its members for the cap): the
--     members it has now, or the most one spawn can bring while it is empty;
--   * the budget = the cap (lowered by `adapt` while the server runs hot) less `reserve` (world events, quest
--     monsters, lures) less the monsters without a group alive now;
--   * a sleeping idle group is removed after `sleepDespawn` s, at once (farthest first) when the awake ones need room;
--   * `seen`: whether a fresh group at a spot would pop up in a player's view (near, in front, `arriveGrace` s after
--     the player appeared the loading hides it); the service also casts a ray for cover.

local MonsterBudget = {}

export type Rules = {
	wakeRadius: number,
	keepRadius: number,
	maxRise: number,
	reserve: number,
	spawnsPerTick: number,
	sleepDespawn: number,
	hideRadius: number,
	hideCone: number,
	hideWait: number,
	arriveGrace: number,
	arriveJump: number,
	adapt: { aiHotMs: number, aiCoolMs: number, physicsHot: number, step: number, floor: number },
}

-- One group as the pass sees it.
export type Group = {
	x: number,
	y: number,
	z: number,
	cost: number, -- members it holds or will bring (MonsterBudget.cost)
	alive: number, -- members alive now
	busy: boolean, -- a member is not idle (fighting, going home): never asleep, never removed
	awake: boolean, -- awake after the last pass
	asleep: number, -- seconds asleep (0 while awake)
}

export type Player = { x: number, y: number, z: number }

export type Plan = {
	awake: { boolean }, -- per group: may spawn and think
	evict: { number }, -- group indices to remove now (sleeping, idle), farthest first
	order: { number }, -- the awake groups, most wanted first (spawn in this order)
	distance: { number }, -- per group: flat distance to the nearest player (math.huge: none in reach)
	budget: number, -- monsters the groups may hold
	used: number, -- monsters the awake groups hold or will bring
}

-- What a group costs: the members it holds now, or `maxSize` while it waits for a spawn; never less than it holds.
function MonsterBudget.cost(alive: number, rolled: number?, maxSize: number): number
	if rolled and rolled > 0 then
		return math.max(alive, rolled)
	end
	return math.max(alive, maxSize)
end

-- Flat distance from (x, y, z) to the nearest player within `maxRise` up or down; math.huge when none.
function MonsterBudget.nearest(x: number, y: number, z: number, players: { Player }, maxRise: number): number
	local best = math.huge
	for _, p in players do
		if math.abs(p.y - y) < maxRise then
			local dx, dz = p.x - x, p.z - z
			local d = dx * dx + dz * dz
			if d < best then
				best = d
			end
		end
	end
	return if best == math.huge then best else math.sqrt(best)
end

-- One pass: `cap` = the live monsters allowed now (after `adapt`), `outside` = monsters alive without a group.
function MonsterBudget.plan(groups: { Group }, players: { Player }, rules: Rules, cap: number, outside: number): Plan
	local n = #groups
	local distance = table.create(n, math.huge)
	local wanted: { number } = {}
	for i, g in groups do
		local d = MonsterBudget.nearest(g.x, g.y, g.z, players, rules.maxRise)
		distance[i] = d
		if g.busy or d <= rules.wakeRadius or (g.awake and d <= rules.keepRadius) then
			table.insert(wanted, i)
		end
	end
	table.sort(wanted, function(a, b)
		local ga, gb = groups[a], groups[b]
		if ga.busy ~= gb.busy then
			return ga.busy
		end
		if distance[a] ~= distance[b] then
			return distance[a] < distance[b]
		end
		return a < b
	end)
	local budget = math.max(0, cap - rules.reserve - outside)
	local awake = table.create(n, false)
	local order: { number } = {}
	local used = 0
	for _, i in wanted do
		local g = groups[i]
		if g.busy then
			awake[i] = true
			used += math.max(g.cost, g.alive)
			table.insert(order, i)
		elseif used + g.cost <= budget then
			awake[i] = true
			used += g.cost
			table.insert(order, i)
		end
	end
	-- sleeping idle groups: removed after sleepDespawn, or at once (farthest first) while the live monsters and the
	-- members the awake groups still bring do not fit under the cap
	local live, owed = outside, 0
	local sleepers: { number } = {}
	for i, g in groups do
		live += g.alive
		if awake[i] then
			owed += math.max(0, g.cost - g.alive)
		elseif g.alive > 0 and not g.busy then
			table.insert(sleepers, i)
		end
	end
	table.sort(sleepers, function(a, b)
		if distance[a] ~= distance[b] then
			return distance[a] > distance[b]
		end
		return a < b
	end)
	local evict: { number } = {}
	for _, i in sleepers do
		local g = groups[i]
		local stale = g.asleep > rules.sleepDespawn
		if stale or live + owed > cap - rules.reserve then
			table.insert(evict, i)
			live -= g.alive
		end
	end
	return { awake = awake, evict = evict, order = order, distance = distance, budget = budget, used = used }
end

-- The cap for the next minute: lowered by `step` (not under `floor`) while the AI pass takes more than aiHotMs per
-- frame or the physics runs under physicsHot FPS, raised back by `step` (up to `max`) while both are calm.
function MonsterBudget.adapt(current: number, max: number, aiMs: number, physicsFps: number, rules: Rules): number
	local a = rules.adapt
	if aiMs > a.aiHotMs or physicsFps < a.physicsHot then
		return math.max(a.floor, current - a.step)
	elseif aiMs < a.aiCoolMs then
		return math.min(max, current + a.step)
	end
	return math.min(max, current)
end

-- A viewer: a player's position, the flat direction it faces (unit) and whether it just appeared (join, teleport).
export type Viewer = { x: number, y: number, z: number, fx: number, fz: number, arrived: boolean }

-- The viewers that would see a fresh group appear at (x, y, z) (near, in front, not just arrived): the service casts
-- a ray from each for cover; none = the spot is hidden.
function MonsterBudget.seen(x: number, y: number, z: number, viewers: { Viewer }, rules: Rules): { Viewer }
	local out: { Viewer } = {}
	for _, v in viewers do
		if v.arrived or math.abs(v.y - y) >= rules.maxRise then
			continue
		end
		local dx, dz = x - v.x, z - v.z
		local d = math.sqrt(dx * dx + dz * dz)
		if d >= rules.hideRadius then
			continue
		end
		-- right beside the player counts as seen whatever it faces (the camera sits behind and above it)
		if d < 1 or (dx * v.fx + dz * v.fz) / d >= rules.hideCone or d < rules.hideRadius * 0.15 then
			table.insert(out, v)
		end
	end
	return out
end

-- Whether a player appeared this pass: no last position, or it moved farther than arriveJump since (a teleport, a
-- wagon, a respawn in the city).
function MonsterBudget.jumped(last: Player?, now: Player, rules: Rules): boolean
	if last == nil then
		return true
	end
	local dx, dy, dz = now.x - last.x, now.y - last.y, now.z - last.z
	return dx * dx + dy * dy + dz * dz > rules.arriveJump * rules.arriveJump
end

return MonsterBudget
