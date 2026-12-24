--!strict
-- Cleric tree, drzewka 2.0 (docs/zespol/drzewka/KONTRAKT.md; design: zespol/drzewka/kaplan/A, PROJEKT v2 + SPEC).
-- Three directions, each a trunk (10 / 15 / 20, cost 1 / 2 / 2) and three roads (branches): rows 26 / 33 / 40 (a side
-- road too, side.maxRows = 3), 48 (choice), 60 (the keystone) and the crown 70 / 80 / 90 (polish, choice, cost 3).
--   healer  (Uzdrowiciel): Bastion (shields), Spring (healing over time, fields), Front Line (heals by melee blows)
--   slayer  (Pogromca, was the Inquisitor): Hammer (melee area), Judge (one target, duels), Sun (light from afar)
--   fortune (Kapłan Fortuny): Party Luck (dice faces), Foe's Bad Luck (misfortune), Golden Loot (coins, boss loot)
-- Every node has one rank; numbers are constants in `values` (B3 shape: passive / luck name the field, modify.bp a
-- number as { ref = "<field>" }). A road's own nodes need its weapon (LIGHT / HAMMER; Fortune: any weapon); the trunk
-- and the crown work with any weapon. The crown is the same three rows in every road of a direction (ids
-- `<dir>_<road>_<name>`, shared texts `path.<dir>.<name>.*`): only the main road's crown can be bought.
-- Nodes of the mechanics packages still in work already name their field (hooks / breakpoint fields of SPEC §2):
-- B (Sun, Halo), J (Foe's Bad Luck), H (Front Line), G2 (crown), D (Judge), M2 (slayer movement), J2 (dodges); until
-- their code lands those fields do nothing (tests/paths.spec PENDING lists them).
-- Points (pointsEvery 2): direction 5 + 22 + 9 = 36, side road 11, touch 4: 51 > 50 at level 100, so never everything;
-- trunk + main road = 27 <= 30 at level 60 (the keystone). `reference` and `itemWeights` never reach the wiki.

local SkillData = require("../Skills")
local Types = require("./Types")

type PathNode = Types.PathNode
type TreeRow = Types.TreeRow
type ReferenceBuild = Types.ReferenceBuild

-- A road's weapon (KONTRAKT §1.1: bought without it = inactive); weaponLabel only describes it
local LIGHT: Types.WeaponReq = { main = { "scepter", "holystaff" } }
local HAMMER: Types.WeaponReq = { main = { "mace1h", "flail1h" } }

local LAYOUT: Types.Layout = {
	chooseLevel = 10,
	directionPick = "firstPoint",
	branchPick = "firstPoint",
	side = { max = 1, maxRows = 3 }, -- a second road: rows 26 / 33 / 40
	touch = { rows = 2, fromRow = 2, maxPoints = 4 }, -- touch: rows 15-20 of one other direction
	keystoneMax = 1,
}

-- level, need (trunk points), kind, cost
local TRUNK_ROWS: { { any } } = { { 10, 0, "normal", 1 }, { 15, 1, "choice", 2 }, { 20, 3, "choice", 2 } }
-- level, need, needScope, kind, cost
local BRANCH_ROWS: { { any } } = {
	{ 26, 5, "trunk", "normal", 3 },
	{ 33, 3, "branch", "choice", 4 },
	{ 40, 7, "branch", "normal", 4 },
	{ 48, 11, "branch", "choice", 5 },
	{ 60, 16, "branch", "keystone", 6 },
	{ 70, 22, "branch", "polish", 3 },
	{ 80, 25, "branch", "polish", 3 },
	{ 90, 28, "branch", "polish", 3 },
}

local function node(dir: string, name: string, kind: string, glyph: string, fields: { [string]: any }?): any
	local out: { [string]: any } = {
		id = `{dir}_{name}`,
		kind = kind,
		maxRank = 1,
		glyph = glyph,
		nameKey = `path.{dir}.{name}.name`,
		descKey = `path.{dir}.{name}.desc`,
	}
	for key, value in (fields or {}) :: { [string]: any } do
		out[key] = value
	end
	return out
end

-- A skill node: the skill's own glyph and texts (id `<dir>_<skillId>`); `fields` adds e.g. luck.
local function skill(dir: string, skillId: string, fields: { [string]: any }?): any
	local def = SkillData.get(skillId)
	assert(def, `Paths/Cleric: unknown skill {skillId}`)
	local out: { [string]: any } = {
		id = `{dir}_{skillId}`,
		kind = "skill",
		maxRank = 1,
		skill = skillId,
		glyph = def.glyph,
		nameKey = def.nameKey,
		descKey = def.descKey,
	}
	for key, value in (fields or {}) :: { [string]: any } do
		out[key] = value
	end
	return out
end

local function keystone(dir: string, name: string, glyph: string, fields: { [string]: any }): any
	fields.drawbackKey = `path.{dir}.{name}.drawback`
	return node(dir, name, "keystone", glyph, fields)
end

local function ref(field: string): any
	return { ref = field }
end

local function hooks(map: { [string]: string }): any
	return { hooks = map }
end

local function withCost(nodes: { any }, cost: number, weapon: Types.WeaponReq?): { PathNode }
	for _, n in nodes do
		n.cost = cost
		if weapon then
			n.weapon = weapon
		end
	end
	return nodes :: { PathNode }
end

-- The trunk; `kinds` overrides a row's kind (Fortune's row 10 is the skill row).
local function trunk(rows: { { any } }, kinds: { [number]: string }?): { TreeRow }
	local out: { TreeRow } = {}
	for i, spec in TRUNK_ROWS do
		table.insert(out, {
			level = spec[1],
			need = spec[2],
			kind = ((kinds and kinds[i]) or spec[3]) :: any,
			nodes = withCost(rows[i], spec[4]),
		})
	end
	return out
end

-- The crown of a direction: three choice rows, built anew for every road (unique ids, shared texts).
type CrownEntry = { name: string, glyph: string, kind: string, fields: { [string]: any } }
local function crownOf(dir: string, road: string, spec: { { CrownEntry } }): { { any } }
	local out: { { any } } = {}
	for _, row in spec do
		local nodes: { any } = {}
		for _, entry in row do
			local n = node(dir, `{road}_{entry.name}`, entry.kind, entry.glyph, table.clone(entry.fields))
			n.nameKey = `path.{dir}.{entry.name}.name`
			n.descKey = `path.{dir}.{entry.name}.desc`
			table.insert(nodes, n)
		end
		table.insert(out, nodes)
	end
	return out
end

-- A road: its five own rows (26-60, with its weapon) and the direction's crown (70-90, any weapon). `kinds`
-- overrides a row's kind (the Party road's skill row 40).
local function branch(
	dir: string,
	id: string,
	glyph: string,
	label: string,
	weapon: Types.WeaponReq?,
	own: { { any } },
	crown: { { CrownEntry } },
	reference: { ReferenceBuild },
	kinds: { [number]: string }?
): Types.BranchDef
	local all = table.clone(own)
	for _, nodes in crownOf(dir, id, crown) do
		table.insert(all, nodes)
	end
	local rows: { TreeRow } = {}
	for i, spec in BRANCH_ROWS do
		table.insert(rows, {
			level = spec[1],
			need = spec[2],
			needScope = spec[3] :: any,
			kind = ((kinds and kinds[i]) or spec[4]) :: any,
			choice = if i >= 6 then true else nil, -- the crown: 1 of 2 in every row
			nodes = withCost(all[i], spec[5], if i <= 5 then weapon else nil),
		})
	end
	return {
		id = id,
		nameKey = `path.{dir}.{id}.name`,
		descKey = `path.{dir}.{id}.desc`,
		glyph = glyph,
		weaponLabel = label,
		rows = rows,
		reference = reference,
	}
end

-- Model builds (Data/Paths/Types ReferenceBuild; tests and the balance model only): one per road, the main road with
-- its keystone and crown, a side road's three rows and (Slayer, Fortune) a touch of the Healer's row 15. Nodes in
-- purchase order, one rank each; 47-49 of the 50 points of level 100.
local function build(
	id: string,
	main: string,
	offhand: string?,
	stats: { [string]: number },
	nodes: { string },
	bp: { [string]: "a" | "b" },
	rotation: { { [string]: any } },
	ranks: { string },
	bar: { string }?
): ReferenceBuild
	local list: { { any } } = {}
	for _, nodeId in nodes do
		table.insert(list, { nodeId, 1 } :: { any })
	end
	return {
		id = id,
		weapon = { main = main, offhand = offhand },
		nodes = list,
		bp = bp,
		stats = stats,
		rotation = rotation,
		ranks = ranks,
		bar = bar,
	}
end

local H, S, F = "healer", "slayer", "fortune"

local HEALER_STATS = { int = 1, vit = 1 }
local SLAYER_STATS = { int = 1, vit = 2 } -- the Inquisitor's plan (balance; SPEC proposed int + str)
local FORTUNE_STATS = { int = 1, vit = 1 }

-- Healer ---------------------------------------------------------------------------------------------------------------

local HEALER_CROWN: { { CrownEntry } } = {
	{
		{
			name = "secondBreath", -- pakiet G2
			glyph = "✓",
			kind = "passive",
			fields = { values = { resetOnce = 100 }, passive = hooks({ resetOnce = "resetOnce" }) },
		},
		{
			name = "cleanTouch",
			glyph = "♧",
			kind = "modify",
			fields = { modify = { skill = "heal", bp = { cleanse = 1 } } },
		},
	},
	{
		{
			name = "halo", -- pakiet B (centerOnTarget, shared with Flare)
			glyph = "◎",
			kind = "modify",
			fields = { values = { halo = 20 }, modify = { skill = "circleOfLight", bp = { centerOnTarget = 20 } } },
		},
		{
			name = "bond", -- pakiet G2
			glyph = "♡",
			kind = "passive",
			fields = { values = { selfShare = 20 }, passive = hooks({ selfShare = "selfShare" }) },
		},
	},
	{
		{
			name = "rescueFlash", -- pakiet G2
			glyph = "※",
			kind = "passive",
			fields = { values = { nextHealBoost = 100 }, passive = hooks({ nextHealBoost = "nextHealBoost" }) },
		},
		{
			name = "tireless", -- pakiet G2
			glyph = "⊙",
			kind = "passive",
			fields = { values = { freeOpen = 10 }, passive = hooks({ freeOpen = "freeOpen" }) },
		},
	},
}

-- the light pool's heals and shields first, then its damage and utility, the hammer pool's for the other weapon
local HEALER_RANKS = {
	"heal",
	"shieldOfFaith",
	"renew",
	"circleOfLight",
	"grace",
	"lightRay",
	"radiance",
	"sanctuary",
	"miracle",
	"guardianAngel",
	"guidingLight",
	"devotion",
	"blindingLight",
	"purify",
	"resurrection",
	"prayer",
	"divineIntervention",
	"holyStrike",
	"brandOfLight",
	"consecrate",
	"holyChains",
	"auraOfEndurance",
	"divineWrath",
	"judgement",
	"holyNova",
	"zeal",
	"rebuke",
	"hammerOfHeaven",
}
-- the light pool's damage first (Light Ray, Radiance, Blinding Light), then the heals a lone caster lives on
local LIGHT_SOLO_RANKS = {
	"lightRay",
	"heal",
	"radiance",
	"blindingLight",
	"grace",
	"renew",
	"shieldOfFaith",
	"circleOfLight",
	"miracle",
	"guidingLight",
	"devotion",
	"sanctuary",
	"purify",
	"guardianAngel",
	"resurrection",
	"prayer",
	"divineIntervention",
	"holyStrike",
	"brandOfLight",
	"consecrate",
	"holyChains",
	"auraOfEndurance",
	"divineWrath",
	"judgement",
	"holyNova",
	"zeal",
	"rebuke",
	"hammerOfHeaven",
}
local HEALER_BP: { [string]: "a" | "b" } = {
	["heal:10"] = "b",
	["circleOfLight:10"] = "b",
	["radiance:5"] = "b",
	["sanctuary:10"] = "b",
	["divineIntervention:10"] = "b",
	["resurrection:5"] = "b",
	["lightRay:5"] = "a",
	["lightRay:10"] = "a",
	["blindingLight:5"] = "a",
	["blindingLight:10"] = "a",
	["miracle:5"] = "a",
	["miracle:10"] = "b",
	["holyStrike:10"] = "b",
}
-- the light pool's choices without the Bastion's Veil of Light (the Spring, the Sun)
local LIGHT_BP: { [string]: "a" | "b" } = table.clone(HEALER_BP)
LIGHT_BP["divineIntervention:10"] = nil
-- the bar in priority (the first 8 the character can cast at a level); Living Fortress: no Renew, no Sanctuary
local BASTION_BAR =
	{ "heal", "lightRay", "shieldOfFaith", "circleOfLight", "miracle", "guardianAngel", "divineIntervention", "grace" }
local LIGHT_SOLO_BAR = { "lightRay", "radiance", "blindingLight", "heal" }

-- the hammer pool: its actives of the bar at 100, the pool's passives, then the light pool's for the other weapon
local HAMMER_BP: { [string]: "a" | "b" } = {
	["holyStrike:5"] = "b",
	["judgement:5"] = "b",
	["judgement:10"] = "b",
	["hammerOfHeaven:10"] = "b",
	["heal:5"] = "b",
	["auraOfEndurance:10"] = "b",
	["resurrection:5"] = "b",
	["consecrate:5"] = "b",
	["consecrate:10"] = "b",
	["holyChains:5"] = "b",
	["holyChains:10"] = "b",
	["holyNova:10"] = "b",
	["radiance:5"] = "b",
	["radiance:10"] = "b",
	["purify:5"] = "b",
	["purify:10"] = "b",
}
local HAMMER_ROTATION: { { [string]: any } } = {
	{ skill = "heal", target = "self", belowHp = 50 },
	{ skill = "purify", target = "self", belowHp = 50 },
	{ skill = "auraOfEndurance" },
	{ skill = "brandOfLight" },
	{ skill = "judgement" },
	{ skill = "holyChains", elite = true },
	{ skill = "holyStrike" },
	{ skill = "hammerOfHeaven", minEnemies = 3 },
	{ skill = "holyNova", minEnemies = 2 },
	{ skill = "rebuke", minEnemies = 2 },
	{ skill = "consecrate", minEnemies = 2 },
	{ skill = "radiance", minEnemies = 2 },
	{ skill = "lightRay" },
}
local HAMMER_RANKS = {
	"holyStrike",
	"consecrate",
	"holyChains",
	"heal",
	"brandOfLight",
	"divineWrath",
	"judgement",
	"auraOfEndurance",
	"holyNova",
	"hammerOfHeaven",
	"zeal",
	"devotion",
	"rebuke",
	"circleOfLight",
	"resurrection",
	"lightRay",
	"radiance",
	"purify",
	"blindingLight",
	"shieldOfFaith",
	"renew",
	"grace",
	"sanctuary",
	"miracle",
	"guidingLight",
	"guardianAngel",
}
-- Consecrate leaves the bar for Hammer of Heaven at 60 (the area burst of a boss build within areaCap)
local HAMMER_BAR = {
	"holyStrike",
	"heal",
	"brandOfLight",
	"judgement",
	"holyNova",
	"auraOfEndurance",
	"holyChains",
	"hammerOfHeaven",
	"consecrate",
	"rebuke",
}
-- Poured Light: no Heal, no Circle of Light (the keystone switches them off)
local FRONTLINE_ROTATION: { { [string]: any } } = {
	{ skill = "purify", target = "self", belowHp = 50 },
	{ skill = "auraOfEndurance" },
	{ skill = "brandOfLight" },
	{ skill = "judgement" },
	{ skill = "holyChains", elite = true },
	{ skill = "holyStrike" },
	{ skill = "hammerOfHeaven", minEnemies = 3 },
	{ skill = "holyNova", minEnemies = 2 },
	{ skill = "consecrate", minEnemies = 2 },
	{ skill = "lightRay" },
}

local healer: Types.DirectionDef = {
	id = H,
	class = "Cleric",
	order = 1,
	role = "healer",
	nameKey = "path.healer.name",
	descKey = "path.healer.desc",
	titleId = "path_healer",
	weapon = { main = { "scepter", "holystaff" } }, -- the tab icon only
	statPlan = HEALER_STATS,
	itemWeights = {
		axes = { support = 1.5, dmg = 0.7 },
		stats = { healPower = 1.5, manaRegen = 1.3, maxMana = 1.2, costReduce = 1.2, vit = 1.2, maxHp = 1.2 },
		traits = { anointment = 1.3, savingBlow = 1.3, prosperity = 0.5 },
	},
	trunk = trunk({
		{
			node(H, "soothingHand", "passive", "♡", {
				values = { relief = 15 },
				passive = hooks({ reliefHeal = "relief" }),
			}),
		},
		{
			skill(H, "prayer"),
			node(H, "calmBreath", "passive", "♧", {
				values = { idle = 100 },
				passive = hooks({ idleRegen = "idle" }),
			}),
		},
		{
			node(H, "keeper", "modify", "❖", {
				values = { keeper = 8 },
				modify = {
					skill = "heal",
					bp = {
						values = { keeper = ref("keeper") },
						allyEffect = {
							kind = "statBuff",
							duration = 4,
							stats = { physAtk = "keeper", magAtk = "keeper" },
							pct = true,
							target = "allies",
							category = "allyAttack",
						},
					},
				},
			}),
			node(H, "steadyHand", "passive", "⬢", {
				values = { steady = 1 },
				passive = hooks({ uninterruptible = "steady" }),
			}),
		},
	}),
	branches = {
		branch(
			H,
			"bastion",
			"⬢",
			"path.weapon.light",
			LIGHT,
			{
				{
					node(H, "twinShield", "modify", "⬢", {
						modify = { skill = "shieldOfFaith", bp = { extraTargets = 1 } },
					}),
				},
				{
					node(H, "shatter", "modify", "◆", {
						values = { shieldBurst = 45 },
						modify = {
							skill = "shieldOfFaith",
							bp = { shieldBurst = { radius = 10 }, values = { shieldBurst = ref("shieldBurst") } },
						},
					}),
					node(H, "passingShield", "modify", "⇄", {
						modify = { skill = "shieldOfFaith", bp = { shieldPass = true } },
					}),
				},
				{
					node(H, "warden", "passive", "☆", {
						values = { warden = 20 },
						passive = hooks({ wardenSave = "warden" }),
					}),
				},
				{
					skill(H, "divineIntervention"),
					node(H, "lastWard", "passive", "⬢", {
						values = { lastWard = 20 },
						passive = hooks({ autoShield = "lastWard" }),
					}),
				},
				{
					keystone(H, "livingFortress", "⬢", {
						values = { fortress = 50 },
						passive = hooks({ fortressShield = "fortress" }),
						modify = { skill = "circleOfLight", bp = { scale = { healHp = 0.5, healMag = 0.5 } } },
						disables = { skills = { "renew", "sanctuary" } },
					}),
				},
			},
			HEALER_CROWN,
			{
				-- the dungeon healer (Bastion): shields before the blow
				build(
					"dungeon",
					"scepter",
					"shield",
					HEALER_STATS,
					{
						"healer_soothingHand",
						"healer_calmBreath",
						"healer_keeper",
						"healer_twinShield",
						"healer_shatter",
						"healer_warden",
						"healer_divineIntervention",
						"healer_livingFortress",
						"healer_stream",
						"healer_wanderingSpring",
						"healer_dew",
						"healer_bastion_cleanTouch",
						"healer_bastion_bond",
						"healer_bastion_rescueFlash",
					},
					HEALER_BP,
					{
						{ skill = "guardianAngel", beforeRedZone = true },
						{ skill = "shieldOfFaith", target = "tank" },
						{ skill = "circleOfLight", minWounded = 3 },
						{ skill = "miracle", target = "tank" },
						{ skill = "heal", target = "mostWounded" },
						{ skill = "lightRay" },
						{ skill = "holyStrike" },
					},
					HEALER_RANKS,
					BASTION_BAR
				),
			}
		),
		branch(
			H,
			"spring",
			"♧",
			"path.weapon.light",
			LIGHT,
			{
				{
					node(H, "stream", "modify", "♧", {
						modify = { skill = "heal", bp = { renewRefresh = true } },
					}),
				},
				{
					node(H, "twinSprings", "modify", "◎", {
						values = { twinSprings = -3 }, -- half of Sanctuary's 6 s
						modify = {
							skill = "sanctuary",
							bp = { zoneLimit = 2, add = { duration = ref("twinSprings") } },
						},
					}),
					node(H, "wanderingSpring", "modify", "→", {
						modify = { skill = "sanctuary", bp = { followZone = true } },
					}),
				},
				{
					node(H, "dew", "passive", "♧", {
						values = { dew = 0.4 },
						passive = hooks({ hotManaBack = "dew" }),
					}),
				},
				{
					node(H, "bloom", "modify", "✽", {
						modify = { skill = "circleOfLight", bp = { healZone = { duration = 4, pct = 6 } } },
					}),
					node(H, "dormantRenew", "modify", "◊", {
						modify = { skill = "renew", bp = { dormantHot = true } },
					}),
				},
				{
					keystone(H, "eternalSpring", "♧", {
						values = { noHealCrit = 1, uncappedZone = 1 },
						passive = hooks({ noHealCrit = "noHealCrit", uncappedZone = "uncappedZone" }),
						modify = { skill = "renew", bp = { renewHop = true } },
						modifies = {
							{ skill = "heal", bp = { scale = { healHp = 0.6, healMag = 0.6 } } },
							{ skill = "miracle", bp = { scale = { healHp = 0.6, healMag = 0.6 } } },
							{ skill = "circleOfLight", bp = { scale = { healHp = 0.6, healMag = 0.6 } } },
						},
					}),
				},
			},
			HEALER_CROWN,
			{
				-- the lone healer with the holy staff (the light pool's damage, heals over time)
				build(
					"solo",
					"holystaff",
					nil,
					HEALER_STATS,
					{
						"healer_soothingHand",
						"healer_calmBreath",
						"healer_keeper",
						"healer_stream",
						"healer_twinSprings",
						"healer_dew",
						"healer_bloom",
						"healer_eternalSpring",
						"healer_twinShield",
						"healer_shatter",
						"healer_warden",
						"healer_spring_cleanTouch",
						"healer_spring_bond",
						"healer_spring_tireless",
					},
					LIGHT_BP,
					{
						{ skill = "heal", target = "self", belowHp = 50 },
						{ skill = "radiance", minEnemies = 2 },
						{ skill = "blindingLight" },
						{ skill = "lightRay" },
						{ skill = "judgement" },
						{ skill = "holyStrike" },
					},
					LIGHT_SOLO_RANKS,
					LIGHT_SOLO_BAR
				),
			}
		),
		branch(
			H,
			"frontline",
			"┳",
			"path.weapon.hammer",
			HAMMER,
			{
				{
					node(H, "transfer", "modify", "┳", {
						values = { transfer = 40 },
						modify = { skill = "holyStrike", bp = { healWounded = ref("transfer") } },
					}),
				},
				{
					node(H, "hallowedGround", "modify", "●", { -- pakiet H (healZone in the consecrate type)
						modify = { skill = "consecrate", bp = { healZone = { duration = 2, pct = 3 } } },
					}),
					node(H, "leapToAlly", "modify", "↑", { -- pakiet H
						modify = { skill = "holyStrike", bp = { allyLeap = { range = 15, pct = 120 } } },
					}),
				},
				{
					node(H, "bodyGuard", "aura", "⬢", {
						values = { bodyGuard = 20 },
						aura = { category = "allyGuard", stats = { value = "bodyGuard" }, radius = 15 },
					}),
				},
				{
					node(H, "sacrifice", "passive", "♡", { -- pakiet H
						values = { hpCost = 1.5 },
						passive = hooks({ hpCost = "hpCost" }),
					}),
					node(H, "rhythm", "modify", "≡", { -- pakiet H
						values = { rhythm = 8 },
						modify = { skill = "holyStrike", bp = { strikeCount = { every = 3, hpPct = 8, radius = 15 } } },
					}),
				},
				{
					keystone(H, "pouredLight", "⊙", { -- pakiet H
						values = { pouredLight = 25 },
						passive = hooks({ damageHealsParty = "pouredLight" }),
						disables = { skills = { "heal", "circleOfLight" } },
					}),
				},
			},
			HEALER_CROWN,
			{
				-- the healer who fights: the hammer pool, solo and small parties
				build("frontline", "mace1h", "shield", HEALER_STATS, {
					"healer_soothingHand",
					"healer_calmBreath",
					"healer_steadyHand",
					"healer_transfer",
					"healer_hallowedGround",
					"healer_bodyGuard",
					"healer_rhythm",
					"healer_pouredLight",
					"healer_twinShield",
					"healer_shatter",
					"healer_warden",
					"healer_frontline_secondBreath",
					"healer_frontline_bond",
					"healer_frontline_tireless",
				}, HAMMER_BP, FRONTLINE_ROTATION, HAMMER_RANKS, HAMMER_BAR),
			}
		),
	},
}

-- Slayer ---------------------------------------------------------------------------------------------------------------

local SLAYER_CROWN: { { CrownEntry } } = {
	{
		{
			name = "lastMark",
			glyph = "▲",
			kind = "passive",
			fields = { values = { lastMark = 40 }, passive = hooks({ lastMark = "lastMark" }) },
		},
		{
			name = "unyielding", -- pakiet D
			glyph = "⬢",
			kind = "passive",
			fields = { values = { stunImmune = 2 }, passive = hooks({ stunImmuneAfter = "stunImmune" }) },
		},
	},
	{
		{
			name = "momentum", -- pakiet M2
			glyph = "»",
			kind = "passive",
			fields = { values = { momentum = 15 }, passive = hooks({ killMomentum = "momentum" }) },
		},
		{
			name = "ironStance", -- the Warrior's stillStance
			glyph = "■",
			kind = "passive",
			fields = { values = { still = 2 }, passive = hooks({ stillStance = "still" }) },
		},
	},
	{
		{
			name = "lastWord", -- pakiet M2 with the Warrior's lastStandShared lock
			glyph = "★",
			kind = "passive",
			fields = { values = { lastWord = 20 }, passive = hooks({ lastWord = "lastWord" }) },
		},
		{
			name = "torch",
			glyph = "⊙",
			kind = "passive",
			fields = { values = { torch = 5 }, passive = hooks({ markTorch = "torch" }) },
		},
	},
}

local slayer: Types.DirectionDef = {
	id = S,
	class = "Cleric",
	order = 2,
	role = "damage",
	nameKey = "path.slayer.name",
	descKey = "path.slayer.desc",
	titleId = "path_slayer",
	weapon = { main = { "mace1h", "flail1h" } }, -- the tab icon only
	statPlan = SLAYER_STATS,
	itemWeights = {
		axes = { dmg = 1.3, surv = 1.1, support = 0.6 },
		stats = {
			int = 1.2,
			magAtk = 1.2,
			critChance = 1.2,
			critDmg = 1.2,
			skillDmg = 1.2,
			magicPierce = 1.2,
			healPower = 0.4,
		},
		traits = { concussion = 1.2, bonebreaker = 1.2 },
	},
	trunk = trunk({
		{
			node(S, "mark", "passive", "◉", {
				values = { mark = 10, markMana = 5 },
				passive = hooks({ mark = "mark", markMana = "markMana" }),
			}),
		},
		{
			node(S, "pursuit", "passive", "»", { -- pakiet M2
				values = { pursuit = 12 },
				passive = hooks({ markDash = "pursuit" }),
			}),
			node(S, "patientMark", "passive", "◎", {
				values = { patient = 3 },
				passive = hooks({ markRefresh = "patient" }),
			}),
		},
		{
			node(S, "retaliation", "passive", "⇄", {
				values = { retaliation = 12 },
				passive = hooks({ riposte = "retaliation" }),
			}),
			node(S, "uplift", "passive", "♡", {
				values = { uplift = 6, upliftAll = 100 },
				passive = hooks({ holyStrikeHeal = "uplift", holyHealAll = "upliftAll" }),
			}),
		},
	}),
	branches = {
		branch(
			S,
			"hammer",
			"┳",
			"path.weapon.hammer",
			HAMMER,
			{
				{
					node(S, "wave", "passive", "※", {
						values = { wave = 50 },
						passive = hooks({ stunSpread = "wave" }),
					}),
				},
				{
					node(S, "wanderingBrand", "passive", "▲", {
						values = { brandJump = 60 },
						passive = hooks({ brandJump = "brandJump" }),
					}),
					node(S, "burningTrail", "modify", "▲", {
						modify = { skill = "consecrate", bp = { followZone = true } },
					}),
				},
				{
					node(S, "embers", "passive", "▲", {
						values = { embers = 5 },
						passive = hooks({ emberStacks = "embers" }),
					}),
				},
				{
					node(S, "pull", "modify", "◎", {
						modify = { skill = "holyNova", bp = { pullReach = 4 } },
					}),
					node(S, "heavyStep", "modify", "▼", {
						values = { heavyStep = 30 },
						modify = {
							skill = "holyNova",
							bp = {
								values = { heavyStep = ref("heavyStep") },
								effect = { kind = "slow", duration = 2, value = "heavyStep", category = "enemySlow" },
							},
						},
					}),
				},
				{
					keystone(S, "forgeOfWrath", "▲", {
						values = { uncapped = 1, every = 3, single = -35 },
						passive = hooks({ uncappedArea = "uncapped", cdrEveryN = "every", singleDamage = "single" }),
					}),
				},
			},
			SLAYER_CROWN,
			{
				-- the lone slayer with a mace (packs; was the Inquisitor's solo build)
				build("solo", "mace1h", "relic", SLAYER_STATS, {
					"slayer_mark",
					"slayer_patientMark",
					"slayer_uplift",
					"slayer_wave",
					"slayer_wanderingBrand",
					"slayer_embers",
					"slayer_heavyStep",
					"slayer_forgeOfWrath",
					"slayer_execution",
					"slayer_interrupt",
					"slayer_weaken",
					"healer_calmBreath",
					"slayer_hammer_lastMark",
					"slayer_hammer_ironStance",
					"slayer_hammer_torch",
				}, HAMMER_BP, HAMMER_ROTATION, HAMMER_RANKS, HAMMER_BAR),
			}
		),
		branch(
			S,
			"judge",
			"±",
			"path.weapon.hammer",
			HAMMER,
			{
				{
					node(S, "execution", "passive", "⇔", {
						values = { execute = 30 },
						passive = hooks({ markExecute = "execute" }),
					}),
				},
				{
					node(S, "interrupt", "passive", "□", { -- pakiet D
						values = { silence = 3 },
						passive = hooks({ silence = "silence" }),
					}),
					node(S, "chainOfLaw", "passive", "〓", { -- pakiet D
						values = { noDash = 1 },
						passive = hooks({ noDash = "noDash" }),
					}),
				},
				{
					node(S, "weaken", "passive", "▼", { -- pakiet D
						values = { healCut = 30 },
						passive = hooks({ healCut = "healCut" }),
					}),
				},
				{
					node(S, "duel", "passive", "⇔", { -- pakiet D (the Warrior's arena)
						values = { arena = 5 },
						passive = hooks({ soloArena = "arena" }),
					}),
					node(S, "lawWarden", "passive", "⬢", { -- pakiet D
						values = { wardenMark = 4 },
						passive = hooks({ wardenMark = "wardenMark" }),
					}),
				},
				{
					keystone(S, "verdict", "±", { -- pakiet M2
						values = { verdict = 0.3, offTarget = -50 },
						passive = hooks({ verdict = "verdict", offTargetDamage = "offTarget" }),
					}),
				},
			},
			SLAYER_CROWN,
			{
				-- one target, duels (was the Inquisitor's shield build)
				build("bulwark", "mace1h", "shield", SLAYER_STATS, {
					"slayer_mark",
					"slayer_patientMark",
					"slayer_retaliation",
					"slayer_execution",
					"slayer_chainOfLaw",
					"slayer_weaken",
					"slayer_lawWarden",
					"slayer_verdict",
					"slayer_wave",
					"slayer_wanderingBrand",
					"slayer_embers",
					"healer_calmBreath",
					"slayer_judge_unyielding",
					"slayer_judge_ironStance",
					"slayer_judge_lastWord",
				}, HAMMER_BP, HAMMER_ROTATION, HAMMER_RANKS, HAMMER_BAR),
			}
		),
		branch(
			S,
			"sun",
			"⊙",
			"path.weapon.light",
			LIGHT,
			{
				{
					node(S, "pierce", "modify", "→", { -- pakiet B
						values = { pierce = 60 },
						modify = { skill = "lightRay", bp = { pierceMarked = { pct = 60, reach = 8 } } },
					}),
				},
				{
					node(S, "flare", "modify", "⊙", { -- pakiet B
						modify = { skill = "radiance", bp = { centerOnTarget = 25 } },
					}),
					node(S, "blindingRing", "modify", "○", { -- pakiet B
						modify = { skill = "blindingLight", bp = { selfRing = { radius = 8, duration = 0.6 } } },
					}),
				},
				{
					node(S, "scorch", "modify", "⊙", { -- pakiet B
						modify = { skill = "lightRay", bp = { rampSameTarget = { step = 8, max = 40 } } },
					}),
				},
				{
					node(S, "leapBack", "modify", "←", { -- pakiet M2
						modify = { skill = "blindingLight", bp = { dash = -6 } },
					}),
					node(S, "searing", "modify", "▲", {
						modify = { skill = "radiance", bp = { lingering = { pct = 20, duration = 3, kind = "holy" } } },
					}),
				},
				{
					keystone(S, "zenith", "⊙", { -- pakiet B
						modify = {
							skill = "lightRay",
							bp = { beam = { growth = 10, max = 60, jumps = 2, radius = 8, silence = 3 } },
						},
					}),
				},
			},
			SLAYER_CROWN,
			{
				-- light from afar with the holy staff
				build(
					"sun",
					"holystaff",
					nil,
					SLAYER_STATS,
					{
						"slayer_mark",
						"slayer_patientMark",
						"slayer_uplift",
						"slayer_pierce",
						"slayer_flare",
						"slayer_scorch",
						"slayer_searing",
						"slayer_zenith",
						"slayer_execution",
						"slayer_interrupt",
						"slayer_weaken",
						"healer_calmBreath",
						"slayer_sun_lastMark",
						"slayer_sun_momentum",
						"slayer_sun_torch",
					},
					LIGHT_BP,
					{
						{ skill = "heal", target = "self", belowHp = 50 },
						{ skill = "radiance", minEnemies = 2 },
						{ skill = "blindingLight" },
						{ skill = "lightRay" },
						{ skill = "judgement" },
						{ skill = "holyStrike" },
					},
					LIGHT_SOLO_RANKS,
					LIGHT_SOLO_BAR
				),
			}
		),
	},
}

-- Fortune --------------------------------------------------------------------------------------------------------------

local FORTUNE_CROWN: { { CrownEntry } } = {
	{
		{
			name = "secondChance", -- pakiet G2 (resetOnce = chance %)
			glyph = "⁂",
			kind = "passive",
			fields = { values = { resetOnce = 33 }, passive = hooks({ resetOnce = "resetOnce" }) },
		},
		{
			name = "nimbleDice", -- pakiet J2
			glyph = "»",
			kind = "passive",
			fields = { values = { onDodge = 10 }, passive = hooks({ onDodge = "onDodge" }) },
		},
	},
	{
		{
			name = "rollAfterRoll",
			glyph = "⇄",
			kind = "modify",
			fields = { modify = { skill = "fortuneDice", bp = { cdCharges = 2 } } },
		},
		{
			name = "sureFate",
			glyph = "✓",
			kind = "modify",
			fields = { modify = { skill = "fortuneDice", bp = { rollSureFate = true } } },
		},
	},
	{
		{
			name = "boldFortune",
			glyph = "▲",
			kind = "modify",
			fields = { modify = { skill = "fortuneDice", bp = { rollBold = { hp = 30, mul = 2 } } } },
		},
		{
			name = "lastRoll", -- pakiet J2
			glyph = "⁂",
			kind = "passive",
			fields = { values = { lastRoll = 120 }, passive = hooks({ lastRoll = "lastRoll" }) },
		},
	},
}

-- the hammer pool's damage first (support as a fifth attacker), the dice and the wheel, the light pool's last
local FORTUNE_RANKS = {
	"holyStrike",
	"heal",
	"consecrate",
	"brandOfLight",
	"circleOfLight",
	"holyChains",
	"divineWrath",
	"fortuneDice",
	"wheelOfFortune",
	"judgement",
	"devotion",
	"zeal",
	"auraOfEndurance",
	"resurrection",
	"holyNova",
	"hammerOfHeaven",
	"rebuke",
	"lightRay",
	"radiance",
	"shieldOfFaith",
	"renew",
	"blindingLight",
	"grace",
	"sanctuary",
	"purify",
	"miracle",
	"guidingLight",
	"guardianAngel",
}
local FORTUNE_BAR = {
	"wheelOfFortune",
	"fortuneDice",
	"heal",
	"circleOfLight",
	"holyStrike",
	"brandOfLight",
	"judgement",
	"consecrate",
	"holyChains",
	"holyNova",
}
local FORTUNE_BP: { [string]: "a" | "b" } = {
	["radiance:10"] = "b",
	["shieldOfFaith:5"] = "b",
	["resurrection:5"] = "b",
	["fortuneDice:10"] = "b",
	["wheelOfFortune:10"] = "b",
	["consecrate:5"] = "b",
	["consecrate:10"] = "b",
	["holyChains:5"] = "b",
	["holyChains:10"] = "b",
}
local FORTUNE_ROTATION: { { [string]: any } } = {
	{ skill = "wheelOfFortune", opener = true, elite = true },
	{ skill = "fortuneDice" },
	{ skill = "circleOfLight", minWounded = 3 },
	{ skill = "heal", target = "mostWounded" },
	{ skill = "brandOfLight" },
	{ skill = "judgement" },
	{ skill = "holyChains", elite = true },
	{ skill = "consecrate", minEnemies = 2 },
	{ skill = "holyStrike" },
	{ skill = "radiance", minEnemies = 2 },
	{ skill = "lightRay" },
}
-- Eternal Wheel switches Roll of the Dice off (the wheel of the keystone rolls by itself)
local PARTY_ROTATION: { { [string]: any } } = {
	{ skill = "wheelOfFortune", opener = true, elite = true },
	{ skill = "circleOfLight", minWounded = 3 },
	{ skill = "heal", target = "mostWounded" },
	{ skill = "brandOfLight" },
	{ skill = "judgement" },
	{ skill = "holyChains", elite = true },
	{ skill = "consecrate", minEnemies = 2 },
	{ skill = "holyStrike" },
	{ skill = "radiance", minEnemies = 2 },
	{ skill = "lightRay" },
}

local fortune: Types.DirectionDef = {
	id = F,
	class = "Cleric",
	order = 3,
	role = "luck",
	nameKey = "path.fortune.name",
	descKey = "path.fortune.desc",
	titleId = "path_fortune",
	weapon = {}, -- any weapon (the tab shows the die)
	statPlan = FORTUNE_STATS,
	itemWeights = {
		axes = { util = 1.5, support = 1.1, dmg = 0.9 },
		stats = { dropBonus = 1.5, goldBonus = 1.3, dodge = 1.2, critChance = 1.1 },
		traits = { prosperity = 1.5, anointment = 1.1 },
	},
	trunk = trunk({
		{
			-- Roll of the Dice with the sign of luck (x1.06 boss Legendary chance, Data/Luck caps the party)
			skill(F, "fortuneDice", { values = { sign = 6 }, luck = { bossLegendary = "sign" } }),
		},
		{
			node(F, "streak", "modify", "≡", {
				modify = { skill = "fortuneDice", bp = { rollStreak = { after = 2, mul = 2 } } },
			}),
			node(F, "coin", "modify", "◉", {
				modify = { skill = "fortuneDice", bp = { rollPreroll = true } },
			}),
		},
		{
			node(F, "luckySmile", "passive", "★", { -- pakiet J2
				values = { dodgeCrit = 6 },
				passive = hooks({ dodgeCrit = "dodgeCrit" }),
			}),
			node(F, "luckyHeal", "modify", "⁂", {
				modify = { skill = "heal", bp = { healDie = { sides = 6, on = 6 } } },
			}),
		},
	}, { [1] = "skill" }),
	branches = {
		branch(
			F,
			"party",
			"♡",
			"path.weapon.any",
			nil,
			{
				{
					node(F, "diceForAll", "modify", "⁂", {
						values = { shieldFace = 6 },
						modify = {
							skill = "fortuneDice",
							bp = {
								values = { shieldFace = ref("shieldFace") },
								effect = {
									kind = "shield",
									face = "shield",
									value = "shieldFace",
									target = "allies",
									duration = 15,
								},
							},
						},
					}),
				},
				{
					node(F, "loadedDice", "modify", "⁂", {
						modify = { skill = "fortuneDice", bp = { rollFavorite = 2 } },
					}),
					node(F, "diceInHand", "modify", "□", {
						modify = { skill = "fortuneDice", bp = { rollReroll = true } },
					}),
				},
				{ skill(F, "wheelOfFortune") },
				{
					node(F, "longStreak", "modify", "≡", {
						modify = { skill = "fortuneDice", bp = { rollExtend = { seconds = 2, max = 6 } } },
					}),
					node(F, "sharedChance", "modify", "◆", {
						modify = { skill = "fortuneDice", bp = { rollSharedCrit = { pct = 0.5, every = 1 } } },
					}),
				},
				{
					keystone(F, "eternalWheel", "◎", {
						values = { autoRoll = 8 },
						passive = hooks({ autoRoll = "autoRoll" }),
						disables = { skills = { "fortuneDice" } },
					}),
				},
			},
			FORTUNE_CROWN,
			{
				-- faces for the whole party (Eternal Wheel)
				build("party", "mace1h", "shield", FORTUNE_STATS, {
					"fortune_fortuneDice",
					"fortune_streak",
					"fortune_luckyHeal",
					"fortune_diceForAll",
					"fortune_loadedDice",
					"fortune_wheelOfFortune",
					"fortune_longStreak",
					"fortune_eternalWheel",
					"fortune_goldRush",
					"fortune_purse",
					"fortune_bossRoll",
					"healer_calmBreath",
					"fortune_party_nimbleDice",
					"fortune_party_rollAfterRoll",
					"fortune_party_boldFortune",
				}, FORTUNE_BP, PARTY_ROTATION, FORTUNE_RANKS, FORTUNE_BAR),
			},
			{ [3] = "skill" }
		),
		branch(
			F,
			"hex",
			"◐",
			"path.weapon.any",
			nil,
			{
				{
					node(F, "evilEye", "passive", "※", { -- pakiet J
						values = { evilEye = 5 },
						passive = hooks({ misfortuneOnSkill = "evilEye" }),
					}),
				},
				{
					node(F, "blackCat", "passive", "◐", { -- pakiet J
						values = { blackCat = 8 },
						passive = hooks({ blackCat = "blackCat" }),
					}),
					node(F, "illOmen", "passive", "※", { -- pakiet J
						values = { illOmen = 0.5 },
						passive = hooks({ illOmen = "illOmen" }),
					}),
				},
				{
					node(F, "reversedDice", "modify", "⁂", { -- pakiet J2
						modify = { skill = "fortuneDice", bp = { holdCast = 6 } },
					}),
				},
				{
					node(F, "doom", "passive", "▼", { -- pakiet J
						values = { doom = 10 },
						passive = hooks({ exposedCrit = "doom" }),
					}),
					node(F, "helpfulMiss", "passive", "⬢", { -- pakiet J2
						values = { helpfulMiss = 5 },
						passive = hooks({ helpfulMiss = "helpfulMiss" }),
					}),
				},
				{
					keystone(F, "cursedChance", "◐", { -- pakiet J (noCrit: pakiet Z)
						values = { cursed = 3, noCrit = 1 },
						passive = hooks({ cursedChance = "cursed", noCrit = "noCrit" }),
					}),
				},
			},
			FORTUNE_CROWN,
			{
				-- misfortune on bosses and players
				build("hex", "mace1h", "relic", FORTUNE_STATS, {
					"fortune_fortuneDice",
					"fortune_coin",
					"fortune_luckySmile",
					"fortune_evilEye",
					"fortune_illOmen",
					"fortune_reversedDice",
					"fortune_doom",
					"fortune_cursedChance",
					"fortune_diceForAll",
					"fortune_loadedDice",
					"fortune_wheelOfFortune",
					"healer_calmBreath",
					"fortune_hex_secondChance",
					"fortune_hex_sureFate",
					"fortune_hex_boldFortune",
				}, FORTUNE_BP, FORTUNE_ROTATION, FORTUNE_RANKS, FORTUNE_BAR),
			}
		),
		branch(
			F,
			"loot",
			"◉",
			"path.weapon.any",
			nil,
			{
				{
					node(F, "goldRush", "luck", "◉", {
						values = { goldRush = 7, coinDrop = 10, coinLuck = 30, coinMove = 15 }, -- with the sign: 13 (the cap)
						luck = { bossLegendary = "goldRush" },
						passive = hooks({ coinDrop = "coinDrop", coinLuck = "coinLuck", coinMove = "coinMove" }),
					}),
				},
				{
					node(F, "purse", "luck", "◉", {
						values = { purse = 5, elite2 = 20 },
						luck = { elite2 = "elite2" },
						passive = hooks({ coinPurse = "purse" }),
					}),
					node(F, "magnet", "luck", "◎", {
						values = { magnet = 15, elite2 = 20 },
						luck = { elite2 = "elite2" },
						passive = hooks({ coinMagnet = "magnet" }),
					}),
				},
				{
					node(F, "bossRoll", "luck", "⁂", {
						values = { bossRoll = 17 },
						luck = { bossExtra = "bossRoll" },
					}),
				},
				{
					node(F, "favored", "passive", "★", { -- pakiet J2 (the Warrior's lastStandShared lock)
						values = { favored = 60 },
						passive = hooks({ favored = "favored" }),
					}),
					node(F, "refine", "luck", "❖", {
						values = { refine = 35 },
						luck = { bossUpgrade = "refine" },
					}),
				},
				{
					keystone(F, "goldenTouch", "◉", {
						values = { bossExtra = 8, gold = 15, coinHeal = 8, noSelfHeal = 1, selfOnlyDice = 1 }, -- with Boss's Fate: 25 (the cap)
						luck = { bossExtra = "bossExtra", gold = "gold" },
						passive = hooks({
							coinHeal = "coinHeal",
							noSelfHeal = "noSelfHeal",
							selfOnlyDice = "selfOnlyDice",
						}),
					}),
				},
			},
			FORTUNE_CROWN,
			{
				-- solo, gold and boss loot for the party (was "plunder")
				build("plunder", "mace1h", "relic", FORTUNE_STATS, {
					"fortune_fortuneDice",
					"fortune_coin",
					"fortune_luckyHeal",
					"fortune_goldRush",
					"fortune_purse",
					"fortune_bossRoll",
					"fortune_refine",
					"fortune_goldenTouch",
					"fortune_diceForAll",
					"fortune_loadedDice",
					"fortune_wheelOfFortune",
					"healer_calmBreath",
					"fortune_loot_secondChance",
					"fortune_loot_sureFate",
					"fortune_loot_boldFortune",
				}, FORTUNE_BP, FORTUNE_ROTATION, FORTUNE_RANKS, FORTUNE_BAR),
			}
		),
	},
}

return {
	version = 1,
	layout = LAYOUT,
	directions = { healer, slayer, fortune },
} :: Types.TreeDef
