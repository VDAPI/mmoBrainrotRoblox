--!strict
-- bosses.json (S34): Data/Bosses with HP and attack (MonsterStats.compute on the kind the server's Entities/Boss
-- builds: hpMul = BossScaling.hpMultiplier() x def.hpMul; `stats` = the base, `party` = the HP against 1-5 players), attacks with damage min-max like an
-- Elite II ability, summons, phases, enrage, the loot (FIX 2026-10-09: one item per winner, Monte Carlo of
-- Loot.rollBossItem; Legendary / Mythic chances by kills that day, Loot.bossChances) and the dungeon. Fills ctx.bossDrops for items.json.
-- WIKI-3 (2026-10-21): `world` = the world bosses (Data/Bosses.world, Data/WorldBoss, Logic/WorldBoss): the same fight
-- fields as a dungeon boss plus the schedule in Polish time, the place, the contribution rule and the reward table
-- (rarities for a token / even / top contribution factor, the named items with their pity); never Data/Products.

local Areas = require("../../src/shared/Data/Areas")
local Binding = require("../../src/shared/Logic/Binding")
local WorldBossData = require("../../src/shared/Data/WorldBoss")
local WorldBossLogic = require("../../src/shared/Logic/WorldBoss")
local BossData = require("../../src/shared/Data/Bosses")
local BossTuning = require("../../src/shared/Data/BossTuning")
local HazardPatterns = require("../../src/shared/Data/HazardPatterns")
local Hazards = require("../../src/shared/Logic/Hazards")
local BossScaling = require("../../src/shared/Logic/BossScaling")
local Classes = require("../../src/shared/Data/Classes")
local Clean = require("./Clean")
local Config = require("../../src/shared/Config")
local DropChance = require("./DropChance")
local Exp = require("../../src/shared/Logic/Exp")
local ItemRoll = require("../../src/shared/Logic/ItemRoll")
local Items = require("../../src/shared/Data/Items")
local Loot = require("../../src/shared/Logic/Loot")
local LevelLock = require("../../src/shared/Logic/LevelLock")
local LootTables = require("../../src/shared/Data/LootTables")
local MonsterStats = require("../../src/shared/Logic/MonsterStats")
local Monsters = require("./Monsters")
local Names = require("./Names")
local Rarities = require("../../src/shared/Data/Rarities")
local Rng = require("../../src/shared/Logic/Rng")
local Schema = require("./Schema")
local StubRng = require("./StubRng")

local S = Schema
local arr, map, rec, enum = S.arr, S.map, S.rec, S.enum

local Bosses = {}

local PityLine = rec("PityLine", {
	chance = "number",
	step = "number",
	hard = "int",
	sureAt = "int",
	byMisses = arr("number"),
	expectedKills = "number",
})

-- 2026-12-28: what a dodgeable pattern (Data/HazardPatterns) does, reduced to what a player sees: `mode` = lob (falls
-- into circles), wave (runs along a strip), walls (with gaps), homing, fan, boomerang, whirl, spiral, bounce, ring, sweep.
local BossHazard = rec("BossHazard", {
	mode = "string",
	["count?"] = "int", -- pieces for each target (or arms / walls round the boss)
	["scattered?"] = "int", -- more circles all over the field
	["radius?"] = "number", -- circle, ring reach or cone reach
	["farRadius?"] = "number", -- the second ring
	["length?"] = "number",
	["width?"] = "number",
	["range?"] = "number",
	["seconds?"] = "number", -- how long it flies or turns
	["cone?"] = "number",
	["gaps?"] = "int",
	["gap?"] = "number",
})

-- A pattern the boss casts outside its attack list (Data/BossTuning): `when` = shield (behind the helpers' shield),
-- far (nobody near him), timer, after (follows the attack `attack`).
local BossCastRec = rec("BossCast", {
	id = "string",
	name = "name",
	when = "string",
	["attack?"] = "string",
	phases = arr("int"),
	["every?"] = "number",
	windup = "number",
	["targets?"] = "int", -- random fighters aimed at (none = round the boss or the middle of the hall)
	["element?"] = enum("ElementId"),
	["damageKind?"] = "string",
	dmgMin = "int",
	dmgMax = "int",
	hazard = BossHazard,
})

local BossAttack = rec("BossAttack", {
	id = "string",
	["name?"] = "name",
	shape = "string",
	target = "string",
	["radius?"] = "number",
	["inner?"] = "number",
	["angle?"] = "number",
	["length?"] = "number",
	["width?"] = "number",
	windup = "number",
	damage = "number",
	cooldown = "number",
	["count?"] = "int",
	phases = arr("int"),
	["element?"] = enum("ElementId"),
	["damageKind?"] = "string",
	["leap?"] = "bool",
	["hazard?"] = BossHazard, -- 2026-12-28: it comes as this instead of the area (BossTuning.patterns.replace)
	["grave?"] = "bool", -- it comes out of a sarcophagus by the wall (BossTuning.sarcophagi)
	-- S134: a big blow to dodge and the party mechanics (text from Locale boss.mechanic.<kind>.about)
	["avoid?"] = "bool",
	["mechanic?"] = "string",
	["mechanicText?"] = "name",
	["split?"] = rec("BossSplit", { missAll = "number" }),
	["mark?"] = rec("BossMark", { seconds = "number", self = "number", ["count?"] = "int" }),
	["delivery?"] = "string", -- S149: "ranged" = thrown from afar
	["channel?"] = rec("BossChannel", {
		seconds = "number",
		breakPct = "number",
		stagger = "number",
		need = arr("int"), -- damage that breaks it, by party size (a world boss: one number)
		-- lochy-R01: broken in `phase` = a longer stagger with more damage taken (Morvane's name)
		["finale?"] = rec("BossFinale", { phase = "int", stagger = "number", taken = "number", ["quest?"] = "string" }),
	}),
	["linger?"] = "number", -- lochy-R01: seconds the area stays as a ground hazard after the blow
	dmgMin = "int",
	dmgMax = "int",
})

local BossSummon = rec("BossSummon", {
	phase = "int",
	monster = "ref:monsters",
	level = "int",
	count = "int",
	["every?"] = "number",
	["shield?"] = "bool",
	-- lochy-R01: helpers by the party ([1] solo, [2] a pair), a bigger named helper and where it rises
	["byParty?"] = arr("int"),
	["variant?"] = "string",
	["name?"] = "name", -- its own name (the Locale text of nameKey)
	["anchors?"] = arr(arr("number")),
	["drums?"] = "bool", -- bossy.pomysly B4: called by war drums until a player silences them
})

local BossMaterial = rec("BossMaterial", { id = "ref:items", chance = "number", min = "int", max = "int" })

S.file(
	"bosses",
	rec("BossesFile", {
		bosses = arr(rec("Boss", {
			id = "string",
			name = "name",
			region = "string",
			level = "int",
			requiredLevel = "int",
			-- S157 (Logic/LevelLock): above this level a player cannot enter nor fight the boss
			maxLevel = "int",
			dungeon = "ref:maps",
			["gateCave?"] = "ref:caves",
			attack = "string",
			damageKind = "string",
			range = "number",
			moveSpeed = "number",
			aura = "color",
			size = "number",
			phases = arr("number"),
			phaseTexts = arr("name"),
			["enrageText?"] = "name",
			-- S134: one HP for every party (bosses never scale with the party)
			stats = rec("BossStats", {
				hp = "int",
				armor = "number",
				mres = "number",
				dmgMin = "int",
				dmgMax = "int",
			}),
			-- 2026-12-28: the HP the boss really has against a party of 1-5 (Data/Bosses.FEW x partyHp) and the damage
			-- multiplier of a small party (stats.hp is the base neither fight shows)
			party = arr(rec("BossParty", { players = "int", hp = "int", damage = "number" })),
			attacks = arr(BossAttack),
			casts = arr(BossCastRec),
			summons = arr(BossSummon),
			["haste?"] = map("number"),
			enrageAfter = "number",
			enrageDamage = "number",
			timeLimit = "number",
			scriptConsts = map("number"),
			exp = "int",
			goldMin = "int",
			goldMax = "int",
			loot = rec("BossLoot", {
				itemMin = "int",
				itemMax = "int",
				rarities = map("number"),
				items = arr(rec("BossItemChance", { id = "ref:items", chance = "number" })),
				materials = arr(BossMaterial),
				named = arr("ref:items"),
				legends = arr("ref:items"), -- the Legendary weapon of each class
				legendaryBlessingChance = "number",
				rolls = "int",
			}),
			personal = rec("BossPersonal", { legendary = PityLine, mythic = PityLine }),
		})),
		-- WIKI-3: world bosses (no dungeon, no party scaling, no level lock; Data/WorldBoss)
		world = arr(rec("WorldBoss", {
			id = "string",
			name = "name",
			map = "ref:maps",
			level = "int",
			minLevel = "int", -- the lowest character level that gets the reward
			attack = "string",
			damageKind = "string",
			range = "number",
			moveSpeed = "number",
			aura = "color",
			size = "number",
			phases = arr("number"),
			phaseTexts = arr("name"),
			["enrageText?"] = "name",
			stats = rec(
				"WorldBossStats",
				{ hp = "int", armor = "number", mres = "number", dmgMin = "int", dmgMax = "int" }
			),
			attacks = arr(BossAttack),
			casts = arr(BossCastRec),
			summons = arr(BossSummon),
			["haste?"] = map("number"),
			enrageAfter = "number",
			enrageDamage = "number",
			timeLimit = "number",
			scriptConsts = map("number"),
			-- local times of day in Polish time ("10:00") and the same in UTC in winter (CET) and summer (CEST)
			schedule = rec("WorldBossSchedule", {
				times = arr("string"),
				utcWinter = arr("string"),
				utcSummer = arr("string"),
				warn = arr("int"), -- announcements, seconds before the start
			}),
			place = rec("WorldBossPlace", { name = "name", x = "number", z = "number", r = "number" }),
			players = arr("int"),
			pvpSafe = "bool",
			sharePct = "number", -- share of all points needed for the reward ...
			-- ... or this many normal monsters' HP of the boss level, the lower (audit lochy R01 P4: none, the share alone)
			["shareMonsters?"] = "number",
			reward = rec("WorldBossReward", {
				expKills = "int",
				goldKills = "int",
				materials = arr(BossMaterial),
				-- the item's rarity shares by contribution factor (`f` = 0.5 token, 1 even, 2 top)
				rarities = arr(rec("WorldBossRarityRow", { factor = "number", shares = map("number") })),
				factorLo = "number",
				factorHi = "number",
				factorSlope = "number",
				itemBound = "bool",
				named = rec("WorldBossNamed", {
					chance = "number",
					step = "number",
					pityAt = "int",
					expectedFights = "number", -- at an even contribution (f = 1)
					items = arr(rec("WorldBossNamedItem", { class = "string", id = "ref:items" })),
				}),
			}),
		})),
		dailyRuns = "int",
		-- the share of a boss's Mythics that are its named items, of its Legendaries that are the class's own weapon
		namedShare = "number",
		legendShare = "number",
		entryRange = "number",
		-- owner 2026-12-09 (Data/Bosses FEW / FURY / STILL): a party of 1 / 2, the fury after the enrage, standing still
		small = arr(rec("BossSmallParty", { players = "int", hp = "number", damage = "number" })),
		-- the golden circle (Data/Bosses.SPLIT): the share of its own max HP a fighter inside loses; an empty circle
		split = rec("BossSplitRule", { inside = "number", empty = "number" }),
		fury = rec("BossFury", { after = "number", every = "number", pct = "number", grow = "number" }),
		still = rec("BossStill", { seconds = "number", radius = "number", damage = "number" }),
		farRange = "number", -- "far" casts: nobody within this many studs
		countdown = "number",
		releaseAfter = "number",
	})
)

-- Numeric constants of the server boss script (S39), read as text (never required): lines "local NAME = 12.5".
function Bosses.scriptConsts(text: string?): { [string]: number }
	local out = {}
	for line in string.gmatch(text or "", "[^\r\n]+") do
		local key, value = string.match(line, "^local ([A-Z_]+) = ([%d%.]+)$")
		if key and value and tonumber(value) then
			out[key] = tonumber(value) :: number
		end
	end
	return out
end

local function kindFor(def: BossData.BossDef): any
	return {
		hpMul = BossScaling.hpMultiplier() * (def.hpMul or 1),
		atkMul = def.atkMul,
		defMul = def.defMul,
		mresMul = def.mresMul, -- S66: magic resistance like in the game
		speed = def.speed,
		attack = def.attack,
		damageKind = def.damageKind,
		range = def.range,
	}
end

-- The Legendary / Mythic chance of a winner (Loot.bossChances with the character's pity). `byMisses`: the Legendary by
-- kills without one (the last entry is the certain kill), the Mythic by kills of that boss earlier the same day, at
-- most `hard` (the daily limit); `sureAt` = the kill without one that gives it for certain; `expectedKills` = the mean
-- number of kills to one, at the daily limit every day.
local function chanceLine(bossId: string, field: "legendary" | "mythic"): any
	local runs = Config.Boss.dailyRuns
	local goal = Loot.pityGoal(bossId)
	local sureAt = if field == "legendary" then goal.leg else goal.myth
	local function chanceAt(misses: number): number
		return Loot.bossChances(bossId, misses % runs, nil, { leg = misses, myth = misses })[field]
	end
	local chances = {}
	for misses = 0, (if field == "legendary" then sureAt else runs) - 1 do
		table.insert(chances, chanceAt(misses))
	end
	local expected, left = 0, 1
	for misses = 0, sureAt - 1 do
		expected += left
		left *= 1 - chanceAt(misses)
	end
	return {
		chance = chances[1],
		step = chances[2] - chances[1],
		hard = runs,
		sureAt = sureAt,
		byMisses = chances,
		expectedKills = expected,
	}
end

-- What an item page lists as this boss's drops: every reward material with its chance.
local function addMaterialSources(ctx: any, bossId: string, materials: { any })
	for _, m in materials do
		ctx.bossDrops[m.id] = ctx.bossDrops[m.id] or {}
		table.insert(ctx.bossDrops[m.id], { boss = bossId, chance = m.chance, personal = false })
	end
end

local function hazardOf(patternId: string): any
	local pattern = HazardPatterns.get(patternId) :: any
	local e = pattern.emitters[1]
	local second = pattern.emitters[2]
	local out: any = {}
	if e.kind == "lob" then
		out.mode, out.radius, out.count = "lob", e.radius, e.count or 1
		out.scattered = if second and second.aim == "scatter" then second.count else nil
	elseif e.kind == "wave" and e.gap then
		out.mode, out.count, out.gaps, out.gap = "walls", e.arms or 1, e.gaps or 1, e.gap
	elseif e.kind == "wave" then
		out.mode, out.length, out.width = "wave", e.length, e.width
	elseif e.kind == "ring" then
		out.mode, out.radius = "ring", e.maxRadius
		out.farRadius = if second then second.maxRadius else nil
	elseif e.kind == "sweep" then
		out.mode, out.radius, out.cone, out.seconds = "sweep", e.radius, e.cone, e.seconds
	elseif e.homing then
		out.mode, out.count, out.seconds = "homing", e.count or 1, e.life
	elseif e.bounce then
		out.mode, out.count, out.seconds = "bounce", e.arms or 1, e.life
	elseif e.aim == "around" and (e.shots or 1) > 1 then
		out.mode, out.count = "spiral", e.arms or 1
	elseif e.aim == "around" then
		out.mode, out.count, out.range = "whirl", e.arms or 1, e.range
	else
		out.mode, out.count, out.range = if e.returns then "boomerang" else "fan", e.count or 1, e.range
	end
	return out
end

local function warnOf(patternId: string, least: number?): number
	local e = (HazardPatterns.get(patternId) :: any).emitters[1]
	return math.max(least or 0, e.delay or Hazards.MIN_WARN)
end

-- The attacks of a boss with their names, the mechanic's rule and the damage range on a defender without armour, as the
-- fight runs them (Entities/Boss.cast): one replaced by a dodgeable pattern carries that pattern and its name.
local function attacksOf(def: BossData.BossDef, stats: any): { any }
	local attacks = {}
	local tuning = (BossTuning.patterns :: any)[def.id]
	for _, a in def.attacks do
		local entry = Clean.clean(a)
		entry.name = Names.opt(`boss.{def.id}.attack.{a.id}`)
		local kind = a.mechanic or (if a.avoid then "avoid" else nil)
		entry.mechanicText = if kind then Names.opt(`boss.mechanic.{kind}.about`) else nil
		entry.dmgMin, entry.dmgMax = Monsters.damageRange(stats, a.damage, a.element, a.damageKind or stats.damageKind)
		local replaced = tuning and tuning.replace and tuning.replace[a.id]
		if replaced and not a.mechanic then
			entry.hazard = hazardOf(replaced)
			entry.windup = warnOf(replaced, a.windup)
			entry.name = Names.opt(`hazard.{replaced}.name`) or entry.name
		end
		if a.channel then
			local need = {}
			for players = 1, if def.world then 1 else #BossData.FEW do
				local hp = stats.maxHp * BossScaling.fewMul(def, players) * BossScaling.channelShare(def, players)
				table.insert(need, math.ceil(hp * a.channel.breakPct))
			end
			entry.channel.need = need
		end
		table.insert(attacks, entry)
		-- Morvane's reap leaves the sarcophagus from phase `from` on, with its own shape
		local graves = BossTuning.sarcophagi
		if def.id == "morvane" and a.id == "soulReap" then
			local grave = table.clone(entry)
			grave.id, grave.grave, grave.radius, grave.angle = "soulReapGrave", true, graves.radius, graves.angle
			entry.phases, grave.phases = {}, {}
			for _, p in a.phases do
				table.insert(if p >= graves.from then grave.phases else entry.phases, p)
			end
			table.insert(attacks, grave)
		end
	end
	return attacks
end

-- The patterns outside the attack list (Data/BossTuning), with the phases they come in.
local function castsOf(def: BossData.BossDef, stats: any): { any }
	local out = {}
	local tuning = (BossTuning.patterns :: any)[def.id] or {}
	local extra = (BossTuning.extra :: any)[def.id] or {}
	local function add(id: string, when: string, phases: { number }, spec: any, more: any)
		local entry = {
			id = id,
			name = Names.of(`hazard.{id}.name`),
			when = when,
			phases = phases,
			windup = warnOf(id, spec.windup),
			element = more.element,
			damageKind = more.kind,
			every = spec.every or spec.cooldown,
			attack = more.attack,
			targets = more.targets,
			hazard = hazardOf(id),
		} :: any
		entry.dmgMin, entry.dmgMax =
			Monsters.damageRange(stats, spec.damage, more.element, more.kind or stats.damageKind)
		table.insert(out, entry)
	end
	for _, a in def.attacks do
		local follow = tuning.add and tuning.add[a.id]
		if follow then
			local spec = { damage = follow.damage, windup = a.windup }
			add(follow.pattern, "after", Clean.clean(a.phases), spec, {
				attack = a.id,
				element = a.element,
				kind = a.damageKind,
			})
		end
	end
	if extra.shield then
		local phases = {}
		for _, s in def.summons do
			if s.shield and not table.find(phases, s.phase) then
				table.insert(phases, s.phase)
			end
		end
		local mode = hazardOf(extra.shield.pattern).mode
		add(extra.shield.pattern, "shield", phases, extra.shield, { targets = if mode == "spiral" then nil else 1 })
	end
	if extra.far then
		local phases = {}
		for p = def.farFrom or 1, #def.phases + 1 do
			table.insert(phases, p)
		end
		add(extra.far.pattern, "far", phases, extra.far, {})
	end
	-- an ambient pattern takes the element of the boss's first attack that has one (Entities/Boss.castAmbient)
	local element = nil
	for _, a in def.attacks do
		element = element or a.element
	end
	for _, entry in tuning.ambient or {} do
		add(entry.pattern, "timer", Clean.clean(entry.phases), entry, {
			targets = if entry.centre then nil else entry.count,
			element = element,
			kind = def.damageKind,
		})
	end
	return out
end

-- Numbers of the scripts' own rules that live in Data/BossTuning, for the notes ({RUNES_WINDOW} ...).
local function noteConsts(def: BossData.BossDef, consts: { [string]: number }): { [string]: number }
	if def.id == "azgor" then
		local c = BossTuning.chains
		consts.RUNES_EVERY, consts.RUNES_LIFE, consts.RUNES_WINDOW, consts.RUNES_BOUND = c.every, c.life, c.window, c.seconds
		consts.RUNES_TAKEN = math.floor((c.damageTaken - 1) * 100 + 0.5)
	elseif def.id == "vaelgrath" then
		consts.FIRE_EVERY = BossTuning.braziers.every
		consts.FINISH_PCT = math.floor((consts.FINISH_AT or 0) * 100 + 0.5)
	end
	return consts
end

-- What the boss has against each party size (Entities/Boss: the kind's HP multiplier x BossScaling.fewMul).
local function partyOf(def: BossData.BossDef): { any }
	local out = {}
	for players = 1, #BossData.FEW do
		local hp, damage = BossScaling.fewMul(def, players)
		local kind = kindFor(def)
		kind.hpMul *= hp
		table.insert(
			out,
			{ players = players, hp = MonsterStats.compute(kind, def.level, "boss").maxHp, damage = damage }
		)
	end
	return out
end

local function summonsOf(def: BossData.BossDef): { any }
	local out = Clean.clean(def.summons) :: { any }
	for i, s in out do
		local key = (def.summons[i] :: any).nameKey
		s.nameKey = nil
		s.name = if key then Names.opt(key) else nil
	end
	return out
end

local function phaseTextsOf(def: BossData.BossDef): { any }
	local out = {}
	for phase = 1, #def.phases + 1 do
		local key = `boss.{def.id}.phase{phase}`
		if Names.has(key) then
			table.insert(out, Names.of(key))
		end
	end
	return out
end

local function hhmm(h: number, m: number): string
	return string.format("%02d:%02d", h % 24, m)
end

-- WIKI-3: the expected rewarded fights until a named item at contribution factor `f` (Logic/WorldBoss.namedChance:
-- the chance grows with every dry fight and is certain at pityAt).
function Bosses.expectedNamedFights(f: number): number
	local stillDry, expected = 1, 0
	for dry = 0, 1000 do
		expected += stillDry
		local p = WorldBossLogic.namedChance(f, dry)
		stillDry *= 1 - p
		if stillDry <= 0 then
			break
		end
	end
	return math.floor(expected * 10 + 0.5) / 10
end

-- WIKI-3: one world boss (Data/Bosses.world + Data/WorldBoss).
function Bosses.worldBoss(def: BossData.BossDef, ctx: any): any
	local stats = MonsterStats.compute(kindFor(def), def.level, "boss")
	local low, high = Monsters.damageRange(stats, nil, nil)
	local D = WorldBossData
	local schedule = D.schedule
	local times, winter, summer = {}, {}, {}
	for _, t in schedule.times do
		table.insert(times, hhmm(t.h, t.m))
		table.insert(winter, hhmm(t.h - schedule.tz.std, t.m))
		table.insert(summer, hhmm(t.h - schedule.tz.dst, t.m))
	end
	local spot = D.spots[1]
	local rows = {}
	for _, f in { D.reward.factor.lo, 1, D.reward.factor.hi } do
		local weights = WorldBossLogic.rarityWeights(f)
		local total = 0
		for _, w in weights do
			total += w
		end
		local shares = {}
		for rarity, w in weights do
			shares[Rarities.get(rarity).key] = w / total
		end
		table.insert(rows, { factor = f, shares = shares })
	end
	local named = {}
	local classes = {}
	for class in D.reward.named.byClass :: any do
		table.insert(classes, class)
	end
	table.sort(classes)
	for _, class in classes do
		for _, id in (D.reward.named.byClass :: any)[class] do
			if not ctx.hidden[id] then
				table.insert(named, { class = class, id = id })
				-- a chest armour is only forged (WorldBoss.namedOf leaves it out)
				local droppable = WorldBossLogic.namedOf(class)
				if table.find(droppable, id) then
					local first = WorldBossLogic.namedChance(1, 0) / #droppable * 100
					local entry = nil
					for _, e in ctx.bossDrops[id] or {} do
						entry = if e.boss == def.id then e else entry
					end
					if entry then
						local range = entry.byRarity.mythic
						range[1], range[2] = math.min(range[1], first), math.max(range[2], first)
					else
						ctx.bossDrops[id] = ctx.bossDrops[id] or {}
						table.insert(
							ctx.bossDrops[id],
							{ boss = def.id, chance = 0, personal = true, byRarity = { mythic = { first, first } } }
						)
					end
				end
			end
		end
	end
	-- its rolled item: any base of a level the reward can have (no chance: it depends on the character's level)
	local tiers: { [number]: boolean } = {}
	for level = WorldBossLogic.minLevel(), def.level do
		local a, b = ItemRoll.dropLevelRange(level)
		for ilvl = a, b do
			tiers[Items.generate.tierFor(ilvl)] = true
		end
	end
	for id, base in Items.byId :: { [string]: any } do
		if base.slot and base.tier and tiers[base.tier] and not base.fixedBonuses and not base.bossLegend and not ctx.hidden[id] then
			local keys = {}
			for _, r in Rarities.list do
				if (WorldBossLogic.rarityWeights(1)[r.id] or 0) > 0 and not Loot.isCraftOnly(id, r.id) then
					table.insert(keys, r.key)
				end
			end
			ctx.bossDrops[id] = ctx.bossDrops[id] or {}
			table.insert(ctx.bossDrops[id], { boss = def.id, chance = 0, personal = false, rarities = keys })
		end
	end
	local materials = {}
	for _, m in D.reward.materials do
		table.insert(materials, { id = m.id, chance = m.chance, min = m.min, max = m.max })
	end
	addMaterialSources(ctx, def.id, materials)
	local warn = {}
	for _, w in schedule.warn do
		table.insert(warn, w)
	end
	return {
		id = def.id,
		name = Names.of(def.nameKey),
		map = D.map,
		level = def.level,
		minLevel = WorldBossLogic.minLevel(),
		attack = def.attack,
		damageKind = def.damageKind,
		range = stats.range,
		moveSpeed = def.moveSpeed,
		aura = def.look.aura,
		size = def.look.size,
		phases = Clean.clean(def.phases),
		phaseTexts = phaseTextsOf(def),
		enrageText = Names.opt(`boss.{def.id}.enrage`),
		stats = { hp = stats.maxHp, armor = stats.armor, mres = stats.mres, dmgMin = low, dmgMax = high },
		attacks = attacksOf(def, stats),
		casts = castsOf(def, stats),
		summons = summonsOf(def),
		haste = if def.haste then Clean.clean(def.haste) else nil,
		enrageAfter = def.enrageAfter,
		enrageDamage = def.enrageDamage,
		timeLimit = def.timeLimit,
		scriptConsts = Bosses.scriptConsts(
			if ctx.readText then ctx.readText(`src/server/Entities/BossScripts/{def.id}.luau`) else nil
		),
		schedule = { times = times, utcWinter = winter, utcSummer = summer, warn = warn },
		place = { name = Names.of(spot.nameKey), x = spot.x, z = spot.z, r = spot.r },
		players = Clean.clean(D.players),
		pvpSafe = D.pvpSafe == true,
		sharePct = D.share.min * 100,
		shareMonsters = D.share.hpEquivalent,
		reward = {
			expKills = D.reward.expKills,
			goldKills = D.reward.goldKills,
			materials = Clean.dropRefs(materials, ctx.hidden, "id"),
			rarities = rows,
			factorLo = D.reward.factor.lo,
			factorHi = D.reward.factor.hi,
			factorSlope = D.reward.factor.slope,
			-- owner 2026-10-31: whether a Heroic binds on pickup (it binds on equip, Legendary too; Mythic on pickup)
			itemBound = Binding.bindsFrom("sword1h_1", "boss", Rarities.HEROIC),
			named = {
				chance = D.reward.named.chance,
				step = D.reward.named.step,
				pityAt = D.reward.named.pityAt,
				expectedFights = Bosses.expectedNamedFights(1),
				items = named,
			},
		},
	}
end

function Bosses.build(ctx: any): any
	ctx.bossDrops = ctx.bossDrops or {}
	local list = {}
	for _, def in BossData.list do
		if not ctx.hidden[def.id] then
			local tableDef = LootTables.bosses[def.id]
			local stats = MonsterStats.compute(kindFor(def), def.level, "boss")
			local low, high = Monsters.damageRange(stats, nil, nil)
			local attacks = attacksOf(def, stats)
			-- The winner's item: Monte Carlo of the first kill of the day (Unique / Heroic bases; Legendary / Mythic
			-- are shown by their chances).
			local rng = Rng.new(StubRng.seedOf(`boss:{def.id}`))
			local rolls = math.max(1, math.floor(ctx.rolls / 10))
			local kills: { [string]: number } = {}
			for _ = 1, rolls do
				local drop = if tableDef then Loot.rollBossItem(tableDef, 0, nil, rng) else nil
				if drop and drop.rarity < Rarities.LEGENDARY then
					kills[drop.defId] = (kills[drop.defId] or 0) + 1
				end
			end
			local items = {}
			for _, id in Clean.keys(kills) do
				if not ctx.hidden[id] then
					table.insert(items, { id = id, chance = kills[id] / rolls })
					ctx.bossDrops[id] = ctx.bossDrops[id] or {}
					table.insert(ctx.bossDrops[id], {
						boss = def.id,
						chance = kills[id] / rolls,
						personal = false,
						byRarity = DropChance.table(id, function(class, rarity)
							return DropChance.boss(id, def.id, class, rarity)
						end),
					})
				end
			end
			local named = Clean.dropRefs(tableDef and tableDef.named or {}, ctx.hidden)
			local legends = {}
			local function own(id: string)
				ctx.bossDrops[id] = ctx.bossDrops[id] or {}
				table.insert(ctx.bossDrops[id], {
					boss = def.id,
					chance = 0,
					personal = true,
					byRarity = DropChance.table(id, function(class, rarity)
						return DropChance.boss(id, def.id, class, rarity)
					end),
				})
			end
			-- (its chest armours only come from the smith: Loot.droppableNamed)
			for _, id in Loot.droppableNamed(named, Rarities.MYTHIC) do
				own(id)
			end
			-- its Legendary class weapons (Items/BossLegends): a Legendary of this boss may be the winner's one
			for _, class in Classes.order do
				local id = tableDef and tableDef.legends and tableDef.legends[class]
				if id and not ctx.hidden[id] then
					own(id)
					table.insert(legends, id)
				end
			end
			local weights = Rarities.dropWeights.boss
			local wTotal = 0
			for _, w in weights do
				wTotal += w
			end
			local shares = {}
			for rarity, w in weights do
				shares[Rarities.get(rarity).key] = w / wTotal
			end
			local drops = Rarities.itemDrops.boss
			local materials = {}
			for _, m in tableDef and tableDef.materials or {} do
				table.insert(materials, { id = m.id, chance = m.chance, min = m.min, max = m.max })
			end
			addMaterialSources(ctx, def.id, materials)
			local gate = nil
			for _, cave in Areas.caves.list do
				if cave.boss and cave.region == def.region then
					gate = cave.id
				end
			end
			local phaseTexts = phaseTextsOf(def)
			table.insert(list, {
				id = def.id,
				name = Names.of(def.nameKey),
				region = def.region,
				level = def.level,
				requiredLevel = BossScaling.requiredLevel(def.level),
				maxLevel = LevelLock.maxLevel(def.level),
				dungeon = `dungeon_{def.region}`,
				gateCave = gate,
				attack = def.attack,
				damageKind = def.damageKind,
				range = stats.range,
				moveSpeed = def.moveSpeed,
				aura = def.look.aura,
				size = def.look.size,
				phases = Clean.clean(def.phases),
				phaseTexts = phaseTexts,
				enrageText = Names.opt(`boss.{def.id}.enrage`),
				stats = {
					hp = stats.maxHp,
					armor = stats.armor,
					mres = stats.mres,
					dmgMin = low,
					dmgMax = high,
				},
				party = partyOf(def),
				attacks = attacks,
				casts = castsOf(def, stats),
				summons = summonsOf(def),
				haste = if def.haste then Clean.clean(def.haste) else nil,
				enrageAfter = def.enrageAfter,
				enrageDamage = def.enrageDamage,
				timeLimit = def.timeLimit,
				scriptConsts = noteConsts(
					def,
					Bosses.scriptConsts(
						if ctx.readText then ctx.readText(`src/server/Entities/BossScripts/{def.id}.luau`) else nil
					)
				),
				exp = math.floor(Exp.monsterExp(def.level, "boss") + 0.5),
				goldMin = MonsterStats.gold(def.level, "boss", 0),
				goldMax = MonsterStats.gold(def.level, "boss", 1),
				loot = {
					itemMin = drops.min,
					itemMax = drops.max,
					rarities = shares,
					items = items,
					materials = Clean.dropRefs(materials, ctx.hidden, "id"),
					named = named,
					legends = legends,
					legendaryBlessingChance = BossData.LEGENDARY_BLESSING_CHANCE,
					rolls = rolls,
				},
				personal = {
					legendary = chanceLine(def.id, "legendary"),
					mythic = chanceLine(def.id, "mythic"),
				},
			})
		end
	end
	local world = {}
	for _, def in BossData.world do
		if not ctx.hidden[def.id] then
			table.insert(world, Bosses.worldBoss(def, ctx))
		end
	end
	return {
		bosses = list,
		world = world,
		namedShare = Config.BossLoot.mythicNamedShare,
		legendShare = LootTables.BOSS_LEGEND_SHARE,
		dailyRuns = (Config :: any).Boss and (Config :: any).Boss.dailyRuns or 1,
		entryRange = BossData.ENTRY_RANGE,
		small = (function()
			local out = {}
			for players = 1, 2 do
				local few = BossData.FEW[players]
				if few then
					table.insert(out, { players = players, hp = few.hp, damage = few.damage })
				end
			end
			return out
		end)(),
		split = { inside = BossData.SPLIT.inside, empty = BossData.SPLIT.empty },
		fury = {
			after = BossData.FURY.after,
			every = BossData.FURY.every,
			pct = BossData.FURY.pct,
			grow = BossData.FURY.grow,
		},
		still = { seconds = BossData.STILL.seconds, radius = BossData.STILL.radius, damage = BossData.STILL.damage },
		farRange = BossTuning.farRange,
		countdown = BossData.COUNTDOWN,
		releaseAfter = BossData.RELEASE_AFTER,
	}
end

return Bosses
