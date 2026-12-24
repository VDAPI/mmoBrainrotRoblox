--!strict
-- Hunter A (docs/zespol/drzewka/lowca/A/PROJEKT.md, KONTRAKT §1-§2): the Hunter's tree in the Drzewka 2.0 model. From
-- level 10 the first trunk point picks one of three directions for good (marksman / trapper / scout; each works with
-- the bow and the crossbow: the direction is "how I play", the weapon "what I fight with"). A trunk of 5 rows (10 / 16
-- / 22 / 28 / 34) teaches the rule; from 40 two branches of 6 rows (40 / 46 / 52 / 60 / 68 / 76) and a keystone (82).
-- No ranks: a node or a diamond (choice row) costs 3, a keystone 8, its numbers are in its effect. Points as before
-- (floor(level / 2), 50 at 100): trunk 15 + a full branch 26 + any 3 nodes of the other branch 9 = 50 (two full
-- branches would be 59). Branch rows open by level and the whole trunk (any rows of the side branch, e.g. 40 + 60 +
-- 76); the keystone needs the 6 nodes of its own branch (18 branch points), so never in the side branch; at most one.
-- Every node is passive.hooks = { <hook> = <values field> }; the hooks and the package that reads each are listed in
-- Data/HunterRules.HOOKS (a hook > 0 switches its rule on, the fixed numbers live in Data/HunterRules/*; the
-- Marksman's marks* hooks are switches of value 1). Texts:
-- tree.hunter.node.<nodeId>.name / .desc / .drawback (P0; P7 polishes them). `reference` and `itemWeights` never reach
-- the wiki.

local SkillData = require("../Skills")
local Types = require("./Types")

type PathNode = Types.PathNode
type TreeRow = Types.TreeRow

local NODE_COST = 3 -- PROJEKT §4: a node or a diamond
local KEYSTONE_COST = 8 -- PROJEKT §4: a keystone
local TRUNK_POINTS = 15 -- 5 trunk rows x NODE_COST: every branch row needs the whole trunk
local KEYSTONE_NEED = 18 -- 6 nodes of its own branch x NODE_COST

-- Crossbow variants (PROJEKT: "kusza ..."): the Hunter's crossbow types
local CROSSBOW = { main = { "crossbow", "heavycrossbow" } }

-- values / passive.hooks of `hooks` (one values field per hook, named like the hook)
local function hooked(out: any, hooks: { [string]: number })
	local values: { [string]: any } = {}
	local fields: { [string]: string } = {}
	for hook, value in hooks do
		values[hook] = value
		fields[hook] = hook
	end
	out.values = values
	out.passive = { hooks = fields }
end

-- A node of one rank, cost 3.
local function node(id: string, glyph: string, hooks: { [string]: number }, extra: { [string]: any }?): PathNode
	local out: any = {
		id = id,
		kind = "passive",
		maxRank = 1,
		cost = NODE_COST,
		glyph = glyph,
		nameKey = `tree.hunter.node.{id}.name`,
		descKey = `tree.hunter.node.{id}.desc`,
	}
	hooked(out, hooks)
	for key, value in (extra or {}) :: { [string]: any } do
		out[key] = value
	end
	return out :: PathNode
end

-- A keystone: cost 8, a drawback text, optionally `disables`.
local function keystone(id: string, glyph: string, hooks: { [string]: number }, extra: { [string]: any }?): PathNode
	local fields: { [string]: any } =
		{ kind = "keystone", cost = KEYSTONE_COST, drawbackKey = `tree.hunter.node.{id}.drawback` }
	for key, value in (extra or {}) :: { [string]: any } do
		fields[key] = value
	end
	return node(id, glyph, hooks, fields)
end

-- A direction skill node (id <direction>_<skillId>, cost 3, the skill's glyph); `textId` = the node id of its texts
-- (tree.hunter.node.*), `hooks` = hooks it switches on with the skill.
local function skill(dirId: string, skillId: string, textId: string?, hooks: { [string]: number }?): PathNode
	local def = SkillData.get(skillId)
	assert(def, `Paths/Hunter: unknown skill {skillId}`)
	assert(def.path == dirId, `Paths/Hunter: {skillId} needs path {dirId}`)
	local id = `{dirId}_{skillId}`
	local texts = textId or id
	local out: any = {
		id = id,
		kind = "skill",
		maxRank = 1,
		cost = NODE_COST,
		skill = skillId,
		glyph = def.glyph,
		nameKey = `tree.hunter.node.{texts}.name`,
		descKey = `tree.hunter.node.{texts}.desc`,
	}
	if hooks then
		hooked(out, hooks)
	end
	return out :: PathNode
end

-- Trunk rows: 10 / 16 / 22 / 28 / 34, need 0 / 3 / 6 / 9 / 12 trunk points.
local TRUNK_LEVELS = { 10, 16, 22, 28, 34 }
local function trunk(rows: { { any } }): { TreeRow }
	local out: { TreeRow } = {}
	for i, spec in rows do
		table.insert(out, { level = TRUNK_LEVELS[i], need = (i - 1) * NODE_COST, kind = spec[1], nodes = spec[2] })
	end
	return out
end

-- Branch rows: 40 / 46 / 52 / 60 / 68 / 76 open by level and the whole trunk (scope "trunk": free order in the side
-- branch, PROJEKT §4), then the keystone at 82 with the 6 nodes of its own branch (scope "branch").
local BRANCH_LEVELS = { 40, 46, 52, 60, 68, 76 }
local function branch(dirId: string, id: string, glyph: string, rows: { { any } }, ks: PathNode): Types.BranchDef
	local out: { TreeRow } = {}
	for i, spec in rows do
		table.insert(out, {
			level = BRANCH_LEVELS[i],
			need = TRUNK_POINTS,
			needScope = "trunk",
			kind = spec[1],
			nodes = spec[2],
		})
	end
	table.insert(out, { level = 82, need = KEYSTONE_NEED, needScope = "branch", kind = "keystone", nodes = { ks } })
	return {
		id = id,
		nameKey = `tree.hunter.branch.{dirId}.{id}.name`,
		descKey = `tree.hunter.branch.{dirId}.{id}.desc`,
		glyph = glyph,
		rows = out,
	}
end

local M, T, S = "marksman", "trapper", "scout"

-- 1. Marksman (gold, one target / boss): Focus ----------------------------------------------------------------------
local marksman: Types.DirectionDef = {
	id = M,
	class = "Hunter",
	order = 1,
	role = "damage",
	nameKey = "tree.hunter.dir.marksman.name",
	descKey = "tree.hunter.dir.marksman.desc",
	titleId = "path_marksman",
	-- the direction's signature weapons (S138: PathDef.weapon blocks nothing; every node works with a bow and a
	-- crossbow): item weights, the balance model's weapon spread (R5) and the icon
	weapon = { main = { "longbow", "heavycrossbow" } },
	statPlan = { dex = 4, vit = 1 },
	itemWeights = {
		stats = {
			critChance = 1.3,
			critDmg = 1.3,
			pierce = 1.3,
			skillDmg = 1.3,
			atkSpeed = 0.9,
			basicDmg = 0.8,
			poisonChance = 0.8,
			dotPower = 0.8,
		},
		traits = {
			criticalForce = 1.3,
			bodkinBolt = 1.3,
			fullDraw = 1,
			toxicBarbs = 0.3,
			easyPrey = 0.3,
			harrying = 0.3,
		},
	},
	trunk = trunk({
		-- Focus: the value is the bow's bonus %, the crossbow's in its variant (HunterRules/Focus reads its own numbers)
		{
			"normal",
			{
				node(
					"marksman_focus",
					"◎",
					{ focus = 30 },
					{ variants = { { weapon = CROSSBOW, values = { focus = 50 } } } }
				),
			},
		},
		-- Dead Eye: the hook is the health threshold % of a sure crit (Logic/DeadEye): a target at full health
		{ "normal", { node("marksman_deadEye", "◉", { deadEye = 100 }) } },
		{
			"choice",
			{
				node("marksman_patience", "○", { marksPatience = 1 }),
				node("marksman_quickHand", "□", { focusOnDisengage = 1 }),
			},
		},
		{ "normal", { node("marksman_weakSpot", "⊙", { marksWeakSpot = 1 }) } },
		{
			"choice",
			{
				node("marksman_slayer", "❖", { focusBoss = 2 }),
				node("marksman_executioner", "∅", { marksExecutioner = 1 }),
			},
		},
	}),
	branches = {
		branch(
			M,
			"kingslayer",
			"❖",
			{
				{ "normal", { node("marksman_kingsHead", "↗", { marksKingsArrow = 1 }) } },
				{
					"choice",
					{
						node("marksman_deadlyHead", "☆", { marksDeadlyArrow = 1 }),
						node("marksman_longBreath", "≈", { focusCharges = 3 }),
					},
				},
				{ "normal", { node("marksman_splitArmor", "┳", { marksSplitArmor = 1 }) } },
				{
					"choice",
					{
						node("marksman_countdown", "∞", { marksCountdown = 1 }),
						node("marksman_verdict", "±", { marksVerdict = 1 }),
					},
				},
				{ "normal", { node("marksman_unshaken", "△", { marksUnmoved = 1 }) } },
				{
					"choice",
					{
						node("marksman_sharedTarget", "∞", { marksSharedTarget = 1 }),
						node("marksman_loneWolf", "◐", { marksLoneWolf = 1 }),
					},
				},
			},
			keystone(
				"marksman_oneShot",
				"◉",
				{ marksOneShot = 1 },
				{ disables = { nodes = { "marksman_countdown" } } }
			)
		),
		branch(M, "bountyHunter", "❖", {
			{ "normal", { node("marksman_quarryTrail", "◉", { focusOnEliteHit = 1 }) } },
			{
				"choice",
				{
					node("marksman_finisher", "↘", { marksFinisher = 1 }),
					node("marksman_pursuit", "»", { pursuit = 40 }),
				},
			},
			{ "normal", { node("marksman_trophies", "❖", { trophies = 1 }) } },
			{
				"choice",
				{
					node("marksman_sighting", "!", { spotRare = 1 }),
					node("marksman_partySpoils", "±", { trophyParty = 1 }),
				},
			},
			{ "normal", { node("marksman_hunterEye", "⊙", { hunterEye = 1 }) } },
			{
				"choice",
				{
					node("marksman_headhunter", "☆", { eliteHunt = 5 }),
					node("marksman_trophySeal", "▣", { trophySeal = 15 }),
				},
			},
		}, keystone("marksman_contract", "≡", { contract = 40 })),
	},
}

-- 2. Trapper (green, area / traps / poison): Hunter's Snare --------------------------------------------------------
local trapper: Types.DirectionDef = {
	id = T,
	class = "Hunter",
	order = 2,
	role = "damage",
	nameKey = "tree.hunter.dir.trapper.name",
	descKey = "tree.hunter.dir.trapper.desc",
	titleId = "path_trapper",
	weapon = { main = { "crossbow", "bow" } }, -- signature weapons (see the Marksman)
	statPlan = { dex = 3, vit = 1 },
	itemWeights = {
		stats = {
			poisonChance = 1.5,
			dotPower = 1.5,
			skillDmg = 1.2,
			critChance = 0.8,
			critDmg = 0.8,
		},
		traits = {
			toxicBarbs = 1.3,
			easyPrey = 1.3,
			fullDraw = 1,
			criticalForce = 0.3,
			bodkinBolt = 0.3,
			harrying = 0.3,
		},
	},
	trunk = trunk({
		-- Venom Tips: poison stacks per hit (the crossbow 2)
		{
			"normal",
			{
				node(
					"trapper_venomTips",
					"∅",
					{ venomTips = 1 },
					{ variants = { { weapon = CROSSBOW, values = { venomTips = 2 } } } }
				),
			},
		},
		{ "skill", { skill(T, "huntersSnare", nil, { huntersSnare = 1 }) } },
		{
			"choice",
			{
				node("trapper_huntingGround", "∧", { huntingGround = 30 }),
				node("trapper_lure", "♧", { snareLure = 6 }),
			},
		},
		{ "normal", { node("trapper_contagion", "◉", { contagion = 1 }) } },
		{
			"choice",
			{
				node("trapper_thrift", "±", { thrift = 5 }),
				node("trapper_toxicologist", "♡", { toxicologist = 15 }),
			},
		},
	}),
	branches = {
		branch(T, "snarer", "〓", {
			{ "normal", { node("trapper_blastSnares", "✽", { snareBlast = 30 }) } },
			{
				"choice",
				{
					node("trapper_denseSnares", "⁜", { snareTriple = 3 }),
					node("trapper_snareChain", "〓", { snareChain = 1 }),
				},
			},
			{ "normal", { node("trapper_thornRain", "∷", { thornRain = 30 }) } },
			{
				"choice",
				{
					-- Entrapment: the old trap hook (Skills/Types/Movement.trap): + seconds of every trap's hold
					node("trapper_entrapment", "〓", { trapRootDuration = 1 }),
					node("trapper_exposed", "◎", { snareExposed = 15 }),
				},
			},
			-- Snare Master: Hunter's Snare 2 charges (the value = extra charges, as disengageCharges: an entry of
			-- Logic/SkillCharges' charge hooks, P3 / P9)
			{ "normal", { node("trapper_snareMaster", "※", { huntersSnareCharges = 1 }) } },
			{
				"choice",
				{
					node("trapper_fortress", "⬢", { snareFortress = 20 }),
					node("trapper_mobileSnares", "⇐", { snareMobile = 1 }),
				},
			},
		}, keystone("trapper_killingField", "◆", { snareRing = 1 })),
		branch(T, "poisoner", "∅", {
			{ "normal", { node("trapper_virulence", "◊", { poisonCap = 8 }) } },
			{
				"choice",
				{
					node("trapper_venomBurst", "✽", { venomBurst = 1 }),
					node("trapper_paralysis", "≈", { paralysis = 30 }),
				},
			},
			{ "normal", { node("trapper_toxicCloud", "〜", { toxicCloud = 1 }) } },
			{
				"choice",
				{
					node("trapper_epidemic", "◉", { epidemic = 3 }),
					node("trapper_basilisk", "∽", { basilisk = 1 }),
				},
			},
			{ "normal", { node("trapper_corrosive", "◊", { corrosive = 15 }) } },
			{
				"choice",
				{
					node("trapper_reaper", "∅", { reaper = 2 }),
					node("trapper_forestRemedy", "♤", { forestCure = 3 }),
				},
			},
		}, keystone("trapper_plague", "◉", { plague = 2 })),
	},
}

-- 3. Falconer (blue, support / control / PvP): the falcon and Dive --------------------------------------------------
local scout: Types.DirectionDef = {
	id = S,
	class = "Hunter",
	order = 3,
	role = "support",
	nameKey = "tree.hunter.dir.scout.name",
	descKey = "tree.hunter.dir.scout.desc",
	titleId = "path_scout",
	weapon = { main = { "shortbow", "bow", "crossbow" } }, -- signature weapons; the crossbow of "Cień Areny" (PROJEKT §5)
	statPlan = { dex = 3, vit = 2 },
	itemWeights = {
		stats = {
			atkSpeed = 1.3,
			basicDmg = 1.3,
			dodge = 1.2,
			vit = 1.2,
			maxHp = 1.2,
		},
		traits = {
			harrying = 1.3,
			fullDraw = 1.2,
			toxicBarbs = 1,
			criticalForce = 0.3,
			bodkinBolt = 0.3,
			easyPrey = 0.3,
		},
	},
	trunk = trunk({
		-- Falcon Companion: the permanent falcon (hook falconCompanion) and the direction skill Dive
		{ "skill", { skill(S, "falconDive", "scout_companion", { falconCompanion = 1 }) } },
		{ "normal", { node("scout_marked", "◎", { falconMark = 6 }) } },
		{
			"choice",
			{
				node("scout_vigilance", "!", { vigilance = 15 }),
				node("scout_warning", "⬢", { warning = 15 }),
			},
		},
		{ "skill", { skill(S, "drive") } },
		{
			"choice",
			{
				node("scout_blinding", "○", { diveBlind = 20 }),
				node("scout_talons", "∨", { falconTalons = 2 }),
			},
		},
	}),
	branches = {
		branch(S, "guide", "⌒", {
			{ "normal", { node("scout_woundedTrail", "→", { woundedTrail = 20 }) } },
			{
				"choice",
				{
					node("scout_whistle", "♬", { diveInterrupt = 1 }),
					node("scout_guardFalcon", "⬢", { falconGuard = 15 }),
				},
			},
			{ "normal", { node("scout_rallyingCry", "▲", { nagCry = 15 }) } },
			{
				"choice",
				{
					node("scout_quickMark", "∞", { markFast = 50 }),
					node("scout_deepMark", "◉", { markDeep = 4 }),
				},
			},
			{ "normal", { node("scout_falconShield", "▣", { diveShield = 10 }) } },
			{
				"choice",
				{
					node("scout_tandem", "∞", { duetDive = 1 }),
					node("scout_commander", "☆", { commander = 10 }),
				},
			},
		}, keystone("scout_lordOfHunt", "❖", { sovereign = 15 })),
		branch(S, "skirmisher", "〜", {
			{ "normal", { node("scout_momentum", "»", { momentum = 40 }) } },
			{
				"choice",
				{
					-- Retreat: Disengage 2 charges (P6d, Scout.CHARGE_HOOKS: the value = extra charges; with Elusive 3)
					node("scout_retreat", "⇐", { disengageCharges = 1 }),
					node("scout_shadowStep", "◐", { shadowStep = 1 }),
				},
			},
			{ "normal", { node("scout_bindingShot", "〓", { momentumRoot = 1 }) } },
			{
				"choice",
				{
					node("scout_decoy", "◇", { decoy = 2 }),
					node("scout_torment", "♡", { diveHealCut = 20 }),
				},
			},
			{ "normal", { node("scout_lightFoot", "〜", { momentumOnDodge = 3 }) } },
			{
				"choice",
				{
					node("scout_duel", "⇔", { duel = 15 }),
					node("scout_harassment", "≈", { harass = 50 }),
				},
			},
		}, keystone("scout_elusive", "※", { momentumElusive = 1, disengageCharges = 2, frailty = 25 })),
	},
}

-- Model builds (ROZWOJ 7.5; shape in Data/Paths/Types): each spends exactly pointsFor(100) = 50 points: the trunk (15),
-- the main branch with its keystone (26) and three nodes of the other branch (9), bought in that order. Two per
-- direction (ids kept from the old tree for the balance model's targets); r7Exempt (the Trapper, 15.4.2) and
-- notInZone are read by the balance model, never by the game. A rotation lists the skills of both pools (a skill of the
-- other pool has no rank and is skipped), so the model measures a build with the other weapon too (S90).
local function build(
	id: string,
	main: string,
	stats: { [string]: number },
	nodes: { string },
	bp: { [string]: "a" | "b" },
	rotation: { { [string]: any } },
	ranks: { string },
	r7Exempt: boolean?
): Types.ReferenceBuild
	local list: { { any } } = {}
	for _, nodeId in nodes do
		table.insert(list, { nodeId :: any, 1 })
	end
	return {
		id = id,
		r7Exempt = r7Exempt,
		weapon = { main = main, offhand = "quiver" },
		nodes = list,
		bp = bp,
		stats = stats,
		rotation = rotation,
		ranks = ranks,
	}
end

-- Marksman ------------------------------------------------------------------------------------------------------
-- the one target skills of both pools first (Bow: Aimed Shot, Heartseeker, Storm Arrow; Crossbow: Heavy Bolt, the
-- Executioner's Bolt, Venom Arrow); Pinning Shot as a filler
local MARKSMAN_RANKS = {
	"aimedShot",
	"heavyBolt",
	"doubleShot",
	"venomArrow",
	"hawkEye",
	"toxicTips",
	"arrowRain",
	"piercingArrow",
	"pinningShot",
	"frostTrap",
	"drawBead",
	"heartseeker",
	"deadlyBolt",
	"stormArrow",
	"snarefield",
	"predatorInstinct",
	"agility",
	"quickReload",
	"volley",
	"venomSnare",
	"huntersMark",
	"falcon",
	"netShot",
	"disengage",
	"windstep",
	"camouflage",
}

marksman.reference = {
	-- Kingslayer (boss): One Shot, so Verdict instead of Countdown; Quarry Trail, Finisher and the Hunter's Eye of the
	-- Bounty Hunter
	build(
		"kingslayer",
		"longbow", -- the balance model also runs it with the heavy crossbow
		marksman.statPlan :: any,
		{
			"marksman_focus",
			"marksman_deadEye",
			"marksman_patience",
			"marksman_weakSpot",
			"marksman_slayer",
			"marksman_kingsHead",
			"marksman_deadlyHead",
			"marksman_splitArmor",
			"marksman_verdict",
			"marksman_unshaken",
			"marksman_loneWolf",
			"marksman_oneShot",
			"marksman_quarryTrail",
			"marksman_finisher",
			"marksman_hunterEye",
		},
		{
			["aimedShot:5"] = "b",
			["drawBead:5"] = "b",
			["drawBead:10"] = "b",
			["stormArrow:5"] = "b",
			["stormArrow:10"] = "b",
			["heavyBolt:5"] = "b",
			["heavyBolt:10"] = "b",
			["deadlyBolt:5"] = "b",
			["deadlyBolt:10"] = "b",
			["pinningShot:5"] = "b",
			["pinningShot:10"] = "b",
		},
		{
			{ skill = "drawBead" },
			{ skill = "heartseeker", notInZone = true },
			{ skill = "stormArrow" },
			{ skill = "deadlyBolt" },
			{ skill = "aimedShot" },
			{ skill = "heavyBolt" },
			{ skill = "venomArrow" },
			{ skill = "piercingArrow" },
			{ skill = "doubleShot" },
			{ skill = "pinningShot" },
			{ skill = "volley" },
			{ skill = "arrowRain" },
		},
		MARKSMAN_RANKS
	),
	-- Bounty Hunter (Elites): Contract; King's Head, Long Breath and Split Armor of the Kingslayer
	build("eliteHunter", "longbow", marksman.statPlan :: any, {
		"marksman_focus",
		"marksman_deadEye",
		"marksman_quickHand",
		"marksman_weakSpot",
		"marksman_executioner",
		"marksman_quarryTrail",
		"marksman_pursuit",
		"marksman_trophies",
		"marksman_sighting",
		"marksman_hunterEye",
		"marksman_headhunter",
		"marksman_contract",
		"marksman_kingsHead",
		"marksman_longBreath",
		"marksman_splitArmor",
	}, {
		["drawBead:5"] = "b",
		["drawBead:10"] = "b",
		["stormArrow:5"] = "b",
		["stormArrow:10"] = "b",
		["heartseeker:5"] = "b",
		["heartseeker:10"] = "b",
		["heavyBolt:5"] = "a",
		["heavyBolt:10"] = "a",
		["deadlyBolt:5"] = "b",
		["deadlyBolt:10"] = "b",
		["pinningShot:5"] = "b",
		["pinningShot:10"] = "b",
	}, {
		{ skill = "drawBead" },
		{ skill = "heartseeker", notInZone = true },
		{ skill = "stormArrow" },
		{ skill = "volley", minEnemies = 3 },
		{ skill = "arrowRain", minEnemies = 3 },
		{ skill = "piercingArrow", minEnemies = 3 },
		{ skill = "deadlyBolt" },
		{ skill = "aimedShot" },
		{ skill = "heavyBolt" },
		{ skill = "venomArrow" },
		{ skill = "doubleShot" },
		{ skill = "pinningShot" },
	}, MARKSMAN_RANKS),
}

-- Trapper -------------------------------------------------------------------------------------------------------
-- the Crossbow's area, traps and poison first, then the Bow's; Hunter's Snare (both weapons, the direction's own button)
-- right after the first skill (P8: the trunk's skill is the Trapper's identity)
local TRAPPER_RANKS = {
	"heavyBolt",
	"huntersSnare",
	"piercingArrow",
	"venomArrow",
	"toxicTips",
	"frostTrap",
	"aimedShot",
	"arrowRain",
	"doubleShot",
	"hawkEye",
	"venomSnare",
	"volley",
	"netShot",
	"deadlyBolt",
	"snarefield",
	"predatorInstinct",
	"quickReload",
	"agility",
	"pinningShot",
	"camouflage",
	"drawBead",
	"huntersMark",
	"heartseeker",
	"stormArrow",
	"falcon",
	"disengage",
	"windstep",
}

trapper.reference = {
	-- Poacher (Snarer, crossbow): Killing Field; Virulence, the Toxic Cloud and Corrosive of the Poisoner (Hunter A P8:
	-- Venom Burst out, it spends the poisons)
	build(
		"poacher",
		"crossbow", -- the balance model also runs it with the bow (S90)
		trapper.statPlan :: any,
		{
			"trapper_venomTips",
			"trapper_huntersSnare",
			"trapper_huntingGround",
			"trapper_contagion",
			"trapper_thrift",
			"trapper_blastSnares",
			"trapper_denseSnares",
			"trapper_thornRain",
			"trapper_entrapment",
			"trapper_snareMaster",
			"trapper_fortress",
			"trapper_killingField",
			"trapper_virulence",
			"trapper_toxicCloud",
			"trapper_corrosive",
		},
		{
			["frostTrap:5"] = "b",
			["frostTrap:10"] = "b",
			["venomSnare:5"] = "b",
			["snarefield:10"] = "b",
			["arrowRain:10"] = "b",
			["heavyBolt:5"] = "a",
			["heavyBolt:10"] = "a",
			["netShot:5"] = "b",
			["netShot:10"] = "b",
			["deadlyBolt:5"] = "a",
			["deadlyBolt:10"] = "a",
		},
		{
			{ skill = "snarefield", opener = true },
			{ skill = "huntersSnare" },
			{ skill = "venomSnare" },
			{ skill = "arrowRain" },
			{ skill = "volley" },
			{ skill = "piercingArrow" },
			{ skill = "netShot" },
			{ skill = "venomArrow" },
			{ skill = "deadlyBolt" },
			{ skill = "frostTrap" },
			{ skill = "heavyBolt" },
			{ skill = "aimedShot" },
			{ skill = "doubleShot" },
		},
		TRAPPER_RANKS,
		true
	),
	-- PROJEKT §5 "Plaga z łuku" (Poisoner, bow): Hunter's Snare -> Arrow Rain with the cloud -> Volley, the poison
	-- jumps through the pack by itself; Lure, Toxicologist, Venom Burst, Epidemic, Reaper, Plague; Blast Snares, Snare
	-- Chain and Snare Master of the Snarer (40 / 46 / 68)
	build("poisoner", "bow", trapper.statPlan :: any, {
		"trapper_venomTips",
		"trapper_huntersSnare",
		"trapper_lure",
		"trapper_contagion",
		"trapper_toxicologist",
		"trapper_virulence",
		"trapper_venomBurst",
		"trapper_toxicCloud",
		"trapper_epidemic",
		"trapper_corrosive",
		"trapper_reaper",
		"trapper_plague",
		"trapper_blastSnares",
		"trapper_snareChain",
		"trapper_snareMaster",
	}, {
		["arrowRain:5"] = "b",
		["arrowRain:10"] = "b",
		["volley:5"] = "b",
		["volley:10"] = "b",
		["heartseeker:5"] = "b",
	}, {
		{ skill = "huntersSnare" },
		{ skill = "arrowRain" },
		{ skill = "volley" },
		{ skill = "heartseeker" },
		{ skill = "doubleShot" },
		{ skill = "aimedShot" },
		{ skill = "venomSnare" },
		{ skill = "venomArrow" },
		{ skill = "deadlyBolt" },
		{ skill = "heavyBolt" },
		{ skill = "piercingArrow" },
		{ skill = "pinningShot" },
	}, TRAPPER_RANKS, true),
}

-- Falconer ------------------------------------------------------------------------------------------------------
-- the Bow's falcon and marks first (as the old builds); Dive (both weapons, the direction's own button) right after the
-- first skills (P8: the trunk's skill is the Falconer's identity)
local SCOUT_RANKS = {
	"aimedShot",
	"heavyBolt",
	"falconDive",
	"huntersMark",
	"doubleShot",
	"venomArrow",
	"hawkEye",
	"toxicTips",
	"arrowRain",
	"piercingArrow",
	"disengage",
	"pinningShot",
	"windstep",
	"falcon",
	"drive",
	"volley",
	"deadlyBolt",
	"predatorInstinct",
	"agility",
	"quickReload",
	"drawBead",
	"heartseeker",
	"stormArrow",
	"frostTrap",
	"venomSnare",
	"netShot",
	"snarefield",
	"camouflage",
}

scout.reference = {
	-- the model build of ROZWOJ 7.5 for the Hunter (support), the Guide with a bow: Lord of the Hunt; Momentum,
	-- Retreat and Binding Shot of the Skirmisher
	build("partyHunter", "bow", scout.statPlan :: any, {
		"scout_falconDive",
		"scout_marked",
		"scout_vigilance",
		"scout_drive",
		"scout_talons",
		"scout_woundedTrail",
		"scout_guardFalcon",
		"scout_rallyingCry",
		"scout_quickMark",
		"scout_falconShield",
		"scout_commander",
		"scout_lordOfHunt",
		"scout_momentum",
		"scout_retreat",
		"scout_bindingShot",
	}, {
		["huntersMark:10"] = "b",
		["drive:5"] = "b",
		["disengage:5"] = "b",
		["disengage:10"] = "b",
		["pinningShot:5"] = "b",
		["pinningShot:10"] = "b",
		["windstep:5"] = "b",
		["windstep:10"] = "b",
	}, {
		{ skill = "huntersMark" },
		{ skill = "falcon", opener = true },
		{ skill = "falconDive" },
		{ skill = "drive", minEnemies = 3 },
		{ skill = "aimedShot" },
		{ skill = "heavyBolt" },
		{ skill = "venomArrow" },
		{ skill = "doubleShot" },
		{ skill = "deadlyBolt" },
		{ skill = "piercingArrow" },
		{ skill = "pinningShot" },
		{ skill = "arrowRain", minEnemies = 3 },
		{ skill = "volley", minEnemies = 3 },
	}, SCOUT_RANKS),
	-- PROJEKT §5 "Cień Areny" (Skirmisher, crossbow): Disengage -> a full-Momentum shot (roots) -> Dive with Torment on
	-- the healer -> Camouflage and sure crits; Blinding, Shadow Step, Torment (not the Decoy), Harassment, Elusive;
	-- Wounded Trail, Whistle and Quick Mark of the Guide (40 / 46 / 60)
	build("tracker", "crossbow", scout.statPlan :: any, {
		"scout_falconDive",
		"scout_marked",
		"scout_vigilance",
		"scout_drive",
		"scout_blinding",
		"scout_momentum",
		"scout_shadowStep",
		"scout_bindingShot",
		"scout_torment",
		"scout_lightFoot",
		"scout_harassment",
		"scout_elusive",
		"scout_woundedTrail",
		"scout_whistle",
		"scout_quickMark",
	}, {
		["huntersMark:5"] = "b",
		["huntersMark:10"] = "b",
		["drive:5"] = "b",
		["camouflage:5"] = "b",
		["camouflage:10"] = "b",
		["heavyBolt:5"] = "b",
		["heavyBolt:10"] = "b",
	}, {
		{ skill = "huntersMark" },
		{ skill = "falconDive" },
		{ skill = "camouflage" },
		{ skill = "heavyBolt" },
		{ skill = "deadlyBolt" },
		{ skill = "venomArrow" },
		{ skill = "piercingArrow" },
		{ skill = "drive", minEnemies = 3 },
		{ skill = "aimedShot" },
		{ skill = "doubleShot" },
		{ skill = "pinningShot" },
	}, SCOUT_RANKS),
}

local tree: Types.TreeDef = {
	-- 1: Hunter A, the first TreeDef of the class (the old 11-row paths' nodes go back with a free reset, KONTRAKT §5)
	version = 1,
	layout = {
		chooseLevel = 10,
		directionPick = "firstPoint",
		branchPick = "firstPoint",
		side = { max = 1 }, -- any rows of the side branch, only the budget limits it (PROJEKT §4)
		keystoneMax = 1,
	},
	directions = { marksman, trapper, scout },
}

return tree
