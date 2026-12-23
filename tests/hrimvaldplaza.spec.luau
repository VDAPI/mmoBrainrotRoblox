--!strict
-- kurhan R07 (2026-12-23): Hrimvald's fight on the wide plaza (Data/WorldBoss.spots r 135). Every hazard of his can be
-- dodged at a walk (16 studs/s, no sprint, no dash) from any place of the plaza by somebody who stood still for
-- REACTION s after its warning came up: a backward search over a grid ("from which places at which time is there still
-- a way out"). The low rings are jumped instead. Then: the blows reach the ranged fighters, the melee keep up with him.

local BossTuning = require("../src/shared/Data/BossTuning")
local Combat = require("../src/shared/Data/Combat")
local Config = require("../src/shared/Config")
local HazardPatterns = require("../src/shared/Data/HazardPatterns")
local Hazards = require("../src/shared/Logic/Hazards")
local MonsterAssets = require("../src/shared/Data/MonsterAssets")
local Stats = require("../src/shared/Data/Stats")
local T = require("./Test")
local WorldBoss = require("../src/shared/Logic/WorldBoss")

local WALK = Stats.Formula.walkSpeed
local R = WorldBoss.spot().r
local def = WorldBoss.def()
local REACTION = 0.6
local SEEDS = 2 -- (R07 ran 24: the same last calls)

local function attackOf(id: string): any
	for _, attack in def.attacks do
		if attack.id == id then
			return attack
		end
	end
	error(id)
end

-- the hitbox of the boss: half its width (what a fighter's reach is measured to)
local HALF = MonsterAssets.hrimvald.rootSize[1] * def.look.size / 2
local MELEE = Combat.meleeRange + Combat.rangeTolerance + HALF
local RANGED = Combat.rangedRange + Combat.rangeTolerance + HALF

-- One step of the search in cells: 3 straight or 2 + 2 across (2.8), never more than a walk of 3 cells.
local MOVES = { { 3, 0 }, { -3, 0 }, { 0, 3 }, { 0, -3 }, { 2, 2 }, { 2, -2 }, { -2, 2 }, { -2, -2 } }

-- The seconds after the cast up to which a player may stand still anywhere within `radius` of (0, 0) and still walk out
-- of every hit (nil: from somewhere there is no way out). `cell` studs of the grid; both ends of a
-- step must be free for its whole time, so the answer is on the safe side.
local function lastCall(insts: { Hazards.Inst }, radius: number, cell: number): number?
	local dt = 3 * cell / WALK
	local n = math.floor(radius / cell)
	local width = 2 * n + 1
	local inside: { boolean } = table.create(width * width, false)
	for i = -n, n do
		for j = -n, n do
			inside[(i + n) * width + j + n + 1] = i * i + j * j <= n * n
		end
	end
	local steps = math.ceil((Hazards.castEnds(insts) + 0.1) / dt)
	local list: { { inst: Hazards.Inst, states: { Hazards.State } } } = {}
	for _, inst in insts do
		local st = Hazards.newState(inst)
		local states = {}
		for k = 1, steps do
			local over = st.done
			Hazards.advance(inst, st, k * dt)
			states[k] = table.clone(st)
			if over then
				states[k].prevT = math.huge -- it was over before this step
			end
		end
		table.insert(list, { inst = inst, states = states })
	end
	local safe: { boolean } = table.create(width * width, true)
	for k = steps, 1, -1 do
		local free = table.clone(inside)
		for _, entry in list do
			local inst, st = entry.inst, entry.states[k]
			if st.prevT == math.huge or st.t < Hazards.liveFrom(inst) or Hazards.endsBy(inst) < st.prevT then
				continue
			end
			if inst.kind == "lob" and not (st.prevT < Hazards.liveFrom(inst)) then
				continue
			end
			for i = -n, n do
				for j = -n, n do
					local c = (i + n) * width + j + n + 1
					if free[c] and Hazards.hits(inst, st, i * cell, Hazards.ROOT_HEIGHT, j * cell, 0) then
						free[c] = false
					end
				end
			end
		end
		local before: { boolean } = table.create(width * width, false)
		local all = true
		for i = -n, n do
			for j = -n, n do
				local c = (i + n) * width + j + n + 1
				if free[c] then
					local out = safe[c]
					for _, step in MOVES do
						local a, b = i + step[1], j + step[2]
						if not out and math.abs(a) <= n and math.abs(b) <= n then
							local d = (a + n) * width + b + n + 1
							out = free[d] and safe[d]
						end
					end
					before[c] = out
				end
				if inside[c] and not before[c] then
					all = false
				end
			end
		end
		safe = before
		if all and (k - 1) * dt <= Hazards.liveFrom(insts[1]) then
			return (k - 1) * dt
		end
	end
	return nil
end

-- The worst last call of a pattern over some seeds; the targets stand round the boss at `spread` studs.
local function worst(
	patternId: string,
	warn: number,
	targets: number,
	spread: number,
	cell: number,
	only: number?
): number
	local pattern = assert(HazardPatterns.get(patternId), patternId)
	local least = math.huge
	for seed = 1, SEEDS do
		local points: { Hazards.Point } = {}
		for i = 1, targets do
			local a = seed + i * 2 * math.pi / targets
			table.insert(points, { x = math.cos(a) * spread, y = 0, z = math.sin(a) * spread })
		end
		local insts = Hazards.expand(pattern, {
			seed = seed * 101,
			origin = { x = 0, y = 0, z = 0 },
			yaw = seed,
			targets = points,
			delay = warn,
		})
		least = math.min(least, lastCall(insts, only or R, cell) or -1)
	end
	return least
end

T.describe("Hrimvald on the wide plaza (kurhan R07)", function()
	T.it("every hazard has a way out at a walk, from any place, after a reaction", function()
		local ambient: { [string]: any } = {}
		for _, entry in BossTuning.patterns.hrimvald.ambient do
			ambient[entry.pattern] = entry
		end
		local function warnOf(id: string): number
			return (HazardPatterns.get(id) :: any).emitters[1].delay
		end
		local rows = {
			{ "hv_boulder", attackOf("boulderToss").windup, 1, 40, 1, 60 },
			{ "hv_spikeWave", attackOf("iceSpikes").windup, 3, 40, 1, 90 },
			{ "hv_iceBlocks", attackOf("avalanche").windup, 5, 40, 2 },
			{ "hv_shardRain", warnOf("hv_shardRain"), ambient.hv_shardRain.count, 40, 1, 60 },
			{ "hv_frostBreath", warnOf("hv_frostBreath"), 1, 40, 1, 80 },
			{ "hv_iceVolley", warnOf("hv_iceVolley"), ambient.hv_iceVolley.count, 45, 0.5, 50 },
			{ "hv_glacierWalls", warnOf("hv_glacierWalls"), 1, 40, 2 },
		} :: { any }
		for _, row in rows do
			local call = worst(row[1], row[2], row[3], row[4], row[5], row[6])
			T.expect({ row[1], call >= REACTION }).toEqual({ row[1], true })
		end
	end)

	T.it("the areas under him are left at a walk, the stomp's rings jumped one by one", function()
		-- from his body's side to outside the stomp
		local stomp = attackOf("glacierStomp")
		T.expect(stomp.radius > MELEE).toBe(true) -- nobody in reach of him stands safe by chance
		T.expect(REACTION + (stomp.radius - HALF) / WALK <= stomp.windup).toBe(true)
		local rings = Hazards.expand(HazardPatterns.get("hv_stompRing") :: any, {
			seed = 1,
			origin = { x = 0, y = 0, z = 0 },
			yaw = 0,
			targets = {},
			delay = stomp.windup,
		})
		T.expect(#rings).toBe(2)
		-- Roblox's default jump (7.2 studs): seconds the root is over Hazards.JUMP_CLEAR and in the air at all
		local gravity, rise = 196.2, 7.2
		local clear = 2 * math.sqrt(2 * (rise - (Hazards.JUMP_CLEAR - Hazards.ROOT_HEIGHT)) / gravity)
		local air = 2 * math.sqrt(2 * rise / gravity)
		for _, ring in rings do
			T.expect(ring.low).toBe(true)
			-- a jump has at least 0.2 s of slack over the ring's own depth
			T.expect(clear - ring.thick / ring.speed >= 0.2).toBe(true)
		end
		-- a place both rings pass: time to land and jump again
		local first, second = rings[1], rings[2]
		for d = 5, first.maxRadius, 1 do
			local gap = (Hazards.liveFrom(second) + d / second.speed) - (Hazards.liveFrom(first) + d / first.speed)
			T.expect({ d, gap >= air + 0.2 }).toEqual({ d, true })
		end
	end)

	T.it("the ranged fighters have something to dodge, the plaza is used", function()
		local function emitter(id: string, i: number): any
			return (HazardPatterns.get(id) :: any).emitters[i]
		end
		T.expect(emitter("hv_stompRing", 2).maxRadius > RANGED).toBe(true)
		T.expect(emitter("hv_frostBreath", 1).radius > RANGED).toBe(true)
		T.expect(emitter("hv_spikeWave", 1).length > RANGED).toBe(true)
		T.expect(attackOf("iceSpikes").length).toBe(emitter("hv_spikeWave", 1).length)
		T.expect(emitter("hv_iceVolley", 1).range > RANGED).toBe(true)
		-- the walls cross the whole plaza, its full width
		local wall = emitter("hv_glacierWalls", 1)
		T.expect(wall.width >= 2 * R and wall.back >= R - 5 and wall.length >= 2 * wall.back).toBe(true)
		-- both are gone before the next pair
		local every = 0
		for _, entry in BossTuning.patterns.hrimvald.ambient do
			if entry.pattern == "hv_glacierWalls" then
				every = entry.every
			end
		end
		T.expect(wall.delay + wall.length / wall.speed < every).toBe(true)
		T.expect(BossTuning.arenaRadius.world < R).toBe(true)
		-- everybody in the fighters' circle sees his circles, also from its other edge
		T.expect(Combat.bossFxRadius >= 2 * (R + WorldBoss.Data.fighterReach)).toBe(true)
	end)

	T.it("a melee fighter keeps him in reach while he walks to somebody else", function()
		local fastest = 0
		for phase = 1, 3 do
			fastest = math.max(fastest, def.moveSpeed * ((def.haste or {})[phase] or 1))
		end
		T.expect(def.moveSpeed <= WALK and fastest < WALK * Config.SprintMultiplier).toBe(true)
		-- he walks at most the gap between two attacks, then stands for the next one: a walking fighter who stood at
		-- his stopping distance is still within reach at the end of it
		local reach = Combat.meleeRange
		local stop = (reach + MonsterAssets.hrimvald.rootSize[3] * def.look.size / 2) * Combat.meleeApproach
		T.expect(math.max(stop, HALF + 1) + BossTuning.globalGap * (fastest - WALK) <= MELEE).toBe(true)
	end)

	T.it("a wall's drawn blocks leave exactly its safe gaps open", function()
		for seed = 1, 5 do
			local walls = Hazards.expand(HazardPatterns.get("hv_glacierWalls") :: any, {
				seed = seed,
				origin = { x = 0, y = 0, z = 0 },
				yaw = 0,
				targets = {},
			})
			for _, wall in walls do
				local blocks = Hazards.waveBlocks(wall, 10)
				local open = 0
				for side = -wall.width / 2 + 0.25, wall.width / 2 - 0.25, 0.5 do
					local solid = false
					for _, b in blocks do
						solid = solid or math.abs(side - b.mid) < b.width / 2
					end
					T.expect({ seed, side, solid }).toEqual({ seed, side, not Hazards.inWaveGap(wall, side) })
					open += if solid then 0 else 0.5
				end
				T.expect(math.abs(open - wall.gaps * wall.gap) <= 2).toBe(true)
			end
		end
	end)
end)

return nil
