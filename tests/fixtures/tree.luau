--!strict
-- Drzewka 2.0 (docs/zespol/drzewka/KONTRAKT.md): a small test class in the new format, the shape every class copies
-- (Data/Paths/<Class> returning a TreeDef). Never in the game or on the wiki: only tests/tree.spec reads it, through
-- Paths.withSource(Fixture.source) (Paths.sourceOfTree expands it as Data/Paths would).
-- Class "Warrior" (so its pools and base skills are real), three directions: tGuard (3 branches), tFury and tDuel
-- (2 each). Per direction: a trunk of 3 rows (10 / 15 / 20: normal, choice, skill) = 9 points; per branch 4 rows
-- (30 / 40 / 50 / 60: normal, choice, keystone, polish) = 5 + 3 + 3 + 15 = 26 points (keystone cost 3, polish 5 ranks
-- x cost 3). At 100 (50 points): trunk + main branch = 35 fits; with a side branch (2 rows, 8) and a touch (2 rows, 8)
-- the legal maximum is 51, so not everything.
-- Special nodes: tGuard_wall1 has weapon variants (shield: more block, two-handed sword: parry); the tGuard_wallKs
-- keystone switches off tGuard_t1b and the base skill "charge"; tFury_bridge and tDuel_bridge are bridges open to tGuard
-- (layout.bridgeMax default 1: one of them).
-- tDuel (the shape extras): a second skill node tDuel_txSoon whose skill does not exist (inactive, paths.error.skillSoon;
-- its trunk is 10 points), the slayer branch's first row holds one node of each effect (hooks, modify, aura, luck), the
-- arena branch's first row is a romb by `choice = true`, and both polish rows have a second node (a romb, 2+ nodes) that
-- shares its name and description keys with the other ("the crown": keys may repeat, ids never).

local Build = require("../../src/shared/Data/Skills/Build")
local Paths = require("../../src/shared/Logic/Paths")
local PathTypes = require("../../src/shared/Data/Paths/Types")

local skills = Build.class("Warrior", "energy", "phys", {
	{
		id = "txBulwark",
		path = "tGuard",
		unlock = 20,
		maxLevel = 10,
		type = "circleSelf",
		cost = 10,
		cooldown = 8,
		radius = 8,
		values = { dmg = { 100, 200 } },
		glyph = "*",
	},
	{
		id = "txFrenzy",
		path = "tFury",
		unlock = 20,
		maxLevel = 10,
		type = "circleSelf",
		cost = 10,
		cooldown = 8,
		radius = 8,
		values = { dmg = { 100, 200 } },
		glyph = "*",
	},
	{
		id = "txDuel",
		path = "tDuel",
		unlock = 20,
		maxLevel = 10,
		type = "circleSelf",
		cost = 10,
		cooldown = 8,
		radius = 8,
		values = { dmg = { 100, 200 } },
		glyph = "*",
	},
})

local function node(dirId: string, name: string, kind: string, maxRank: number, fields: { [string]: any }?): any
	local out: { [string]: any } = {
		id = `{dirId}_{name}`,
		kind = kind,
		maxRank = maxRank,
		glyph = "*",
		nameKey = `path.{dirId}.{name}.name`,
		descKey = `path.{dirId}.{name}.desc`,
	}
	for key, value in fields or {} do
		out[key] = value
	end
	return out
end

local function passive(dirId: string, name: string, maxRank: number, stat: string, extra: { [string]: any }?): any
	local fields: { [string]: any } = { values = { v = { 1, 3 } }, passive = { flat = { [stat] = "v" } } }
	for key, value in extra or {} do
		fields[key] = value
	end
	return node(dirId, name, "passive", maxRank, fields)
end

local function skillNode(dirId: string, skillId: string): any
	return {
		id = `{dirId}_{skillId}`,
		kind = "skill",
		maxRank = 1,
		skill = skillId,
		glyph = "*",
		nameKey = `skill.{skillId}.name`,
		descKey = `skill.{skillId}.desc`,
	}
end

-- A branch: 30 normal (5), 40 choice (3), 50 keystone (cost 3), 60 polish (5 ranks x cost 3). `first` adds nodes to
-- the first row, `keystone` fields to the keystone.
local function branch(dirId: string, id: string, first: { any }?, keystone: { [string]: any }?): any
	local row1 = { passive(dirId, `{id}1`, 3, "str"), passive(dirId, `{id}1x`, 2, "vit") }
	for _, extra in first or {} do
		table.insert(row1, extra)
	end
	local ksFields: { [string]: any } = {
		cost = 3,
		drawbackKey = `path.{dirId}.{id}Ks.drawback`,
		values = { v = 10 },
		passive = { pct = { atk = "v" } },
	}
	for key, value in keystone or {} do
		ksFields[key] = value
	end
	return {
		id = id,
		nameKey = `path.{dirId}.{id}.name`,
		descKey = `path.{dirId}.{id}.desc`,
		glyph = "*",
		rows = {
			{ level = 30, need = 6, kind = "normal", nodes = row1 },
			{
				level = 40,
				need = 2,
				kind = "choice",
				nodes = { passive(dirId, `{id}2a`, 3, "str"), passive(dirId, `{id}2b`, 3, "dex") },
			},
			{ level = 50, need = 4, kind = "keystone", nodes = { node(dirId, `{id}Ks`, "keystone", 1, ksFields) } },
			{ level = 60, need = 6, kind = "polish", nodes = { passive(dirId, `{id}4`, 5, "str", { cost = 3 }) } },
		},
	}
end

local function direction(
	id: string,
	order: number,
	role: string,
	skillId: string,
	branches: { any },
	fields: { [string]: any }?
): any
	local skillRow = { skillNode(id, skillId) }
	for _, extra in (fields and fields.skillRow or {}) :: { any } do
		table.insert(skillRow, extra)
	end
	return {
		id = id,
		class = "Warrior",
		order = order,
		role = role,
		nameKey = `path.{id}.name`,
		descKey = `path.{id}.desc`,
		titleId = `path_{id}`,
		weapon = {},
		statPlan = { str = 1 },
		trunk = {
			{
				level = 10,
				need = 0,
				kind = "normal",
				nodes = { passive(id, "t1a", 3, "str"), passive(id, "t1b", 2, "vit") },
			},
			{
				level = 15,
				need = 2,
				kind = "choice",
				nodes = { passive(id, "t2a", 3, "str"), passive(id, "t2b", 3, "dex") },
			},
			{ level = 20, need = 4, kind = "skill", nodes = skillRow },
		},
		branches = branches,
		color = fields and fields.color,
	}
end

-- tGuard_wall1: Block with a shield, Parry with a two-handed sword, plain without either.
local block = node("tGuard", "block", "passive", 2, {
	values = { v = { 5, 10 } },
	passive = { hooks = { blockPct = "v" } },
	variants = {
		{ weapon = { offhand = { "shield" } }, values = { v = { 10, 20 } } },
		{ weapon = { main = { "sword2h" } }, passive = { hooks = { parry = "v" } } },
	},
})
local bridge = node("tFury", "bridge", "passive", 1, {
	values = { v = 5 },
	passive = { pct = { atk = "v" } },
	bridge = { ["for"] = { "tGuard" } },
})

local duelBridge = node("tDuel", "bridge", "passive", 1, {
	values = { v = 3 },
	passive = { pct = { atk = "v" } },
	bridge = { ["for"] = { "tGuard" } },
})
-- one node of each effect kind, for the shared aggregation (passiveTotals, skillMods, auras, luck)
local effects = {
	node("tDuel", "hook", "passive", 2, { values = { v = { 2, 4 } }, passive = { hooks = { damagePerEnemy = "v" } } }),
	node("tDuel", "mod", "modify", 2, {
		values = { dmg = { 10, 20 } },
		modify = { skill = "txDuel", bp = { values = { dmg = { ref = "dmg" } } } },
	}),
	node("tDuel", "aura", "aura", 2, {
		values = { atk = { 3, 6 } },
		aura = { category = "allyAttack", stats = { physAtk = "atk" } },
	}),
	node("tDuel", "luck", "luck", 2, { values = { g = { 1, 2 } }, luck = { gold = "g" } }),
}
-- a skill node of a skill that is not in the game yet
local soon = skillNode("tDuel", "txSoon")
-- the crown: the second node of a polish row (a romb), with keys shared by both branches
local function crown(branchId: string): any
	return node("tDuel", `{branchId}Crown`, "passive", 5, {
		cost = 3,
		values = { v = { 1, 5 } },
		passive = { flat = { dex = "v" } },
		nameKey = "path.tDuel.crown.name",
		descKey = "path.tDuel.crown.desc",
	})
end
local slayer = branch("tDuel", "slayer", { duelBridge, table.unpack(effects) })
local arena = branch("tDuel", "arena")
arena.weaponLabel = "path.tDuel.arena.weapon"
arena.rows[1].choice = true
for _, own in { slayer, arena } do
	table.insert(own.rows[4].nodes, crown(own.id))
end

local def: PathTypes.TreeDef = {
	version = 1,
	layout = {
		chooseLevel = 10,
		directionPick = "firstPoint",
		branchPick = "firstPoint",
		side = { max = 1, maxRows = 2 },
		touch = { rows = 2 },
		keystoneMax = 1,
	},
	directions = {
		direction("tGuard", 1, "tank", "txBulwark", {
			branch("tGuard", "wall", { block }, { disables = { nodes = { "tGuard_t1b" }, skills = { "charge" } } }),
			branch("tGuard", "ward"),
			branch("tGuard", "banner"),
		}, { color = "#C8A040" }),
		direction("tFury", 2, "damage", "txFrenzy", {
			branch("tFury", "storm", { bridge }),
			branch("tFury", "butcher"),
		}),
		direction("tDuel", 3, "damage", "txDuel", { slayer, arena }, { skillRow = { soon } }),
	},
} :: any

-- The same tree with other layout fields (a test changes one rule at a time; false = remove the field).
local function withLayout(patch: { [string]: any }): any
	local copy = table.clone(def :: any)
	local layout = table.clone(copy.layout)
	for key, value in patch do
		layout[key] = if value == false then nil else value
	end
	copy.layout = layout
	return copy
end

return {
	skills = skills,
	def = def,
	withLayout = withLayout,
	source = Paths.sourceOfTree("Warrior", def, skills),
	sourceWith = function(patch: { [string]: any }): any
		return Paths.sourceOfTree("Warrior", withLayout(patch), skills)
	end,
}
