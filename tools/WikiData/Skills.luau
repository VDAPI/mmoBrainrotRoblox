--!strict
-- skills.json (S34): every skill (Data/Skills without `vfx`) with its ranks 1..maxLevel (S56: the character level of
-- each rank from Skills.rankLevel, also as `rankLevels`; cost from Skills.cost at that level (S54: Mage mana grows with
-- the level), cooldown from Skills.cooldown, values and description in both languages from Skills.formatDescription at
-- that level) and the breakpoints in the S55 shape, plus the rank rules (RANKS). Level curves only through
-- Logic/Skills, never the curve data.
-- S82 (ROZWOJ 3.5, docs/WIKI.md §5): the skill planner.
-- * Skills: `path` (published paths only; skills of hidden paths are left out through ctx.hidden), breakpoints with
--   their unlock level and options A and B, ranks computed as UI/SkillInfo does (Skills.effective with the choices,
--   Skills.cost on the effective def, Skills.cooldown with its behaviour) for A/A plus `variants` for every other
--   choice pair ("ba", "ab", "bb": first letter = rank 5, second = rank 10). Modify nodes are never folded in.
-- * `paths`: only paths with PathDef.wiki ~= false (ctx.hiddenPaths), built by the pure Skills.pathEntry.
-- * `rules`: the path rules (pathPointsEvery, pathPointsByLevel, rows, dipRows, dipScale); the planner vectors of
--   Logic/Paths.canBuy / canRefund for published paths (Skills.pathVectors, seed 8282) moved to the test file in S148.
-- S138 (DESIGN-18 §7, §14): no main path (no mainPathLevel, no `main` in the vectors); rules add capstonesMax,
--   mainMinPoints, teamFullPoints, skillPointsByLevel, freeRespecLevel and the shared ladder of the weapon pools;
--   every skill has `pool` / `role` (Data/Skills, empty when none) and `classPools` lists the pools of every class
--   (id, name, weapon types, element, members).
-- S148 (DESIGN-18 §14, planner v3): every skill has its `short` text (skill.<id>.short at rank 1); a pool has a glyph
--   and `skills` in the build-code order (school by LADDER, common by COMMON_LADDER, then the path skills of the
--   published directions by order and rows; never the pool's `plan`, the "spend as the pool suggests" order); paths
--   lose `weapon` (it no longer blocks, DESIGN-18 §7); rules add barSlots; path vector states carry `leading`
--   (Paths.mainOf). The planner test file adds `skills` = vectors of Logic/SkillPoints.canBuy / apply on the game data
--   (published directions only) and `game` = the path vectors of the published directions.
-- * wiki/test-fixtures/planner.json (Skills.plannerFixture): the same records for the test paths of
--   tests/fixtures/paths.luau, so the TypeScript rules are checked before any path is published. Never in
--   wiki/src/data.
-- 2026-12-27 (drzewka 2.0, docs/zespol/drzewka/KONTRAKT.md): every class is a tree now, so the wiki has only the tree
--   model: a direction has `branches`, a row its `branch` / `at` / `scope`, a node its `cost`, `bridge`, `drawback` and
--   weapon `variants` (only those with their own text); `rules.trees` = the layout and the direction points of every
--   class. The old rules (capstonesMax, mainMinPoints, teamFullPoints, rows, dipRows, dipScale) and the test paths of
--   tests/fixtures/paths.luau are gone from the export; the planner test file uses tests/fixtures/tree.luau.
-- Never exported: PathDef.reference, itemWeights, statPlan.

local AccountSchema = require("../../src/shared/Logic/AccountSchema")
local Classes = require("../../src/shared/Data/Classes")
local Clean = require("./Clean")
local Config = require("../../src/shared/Config")
local Json = require("./Json")
local Names = require("./Names")
local PathData = require("../../src/shared/Data/Paths")
local PathLogic = require("../../src/shared/Logic/Paths")
local Progression = require("../../src/shared/Data/Progression")
local Rng = require("../../src/shared/Logic/Rng")
local PoolData = require("../../src/shared/Data/SkillPools")
local Schema = require("./Schema")
local SkillData = require("../../src/shared/Data/Skills")
local SkillPoolLogic = require("../../src/shared/Logic/SkillPools")
local SkillLogic = require("../../src/shared/Logic/Skills")
local Titles = require("../../src/shared/Data/Titles")
local Visibility = require("./Visibility")

local S = Schema
local arr, map, rec, enum = S.arr, S.map, S.rec, S.enum

local Skills = {}

Skills.VECTOR_SEED = 8282
Skills.RANDOM_STATES = 24
Skills.RANDOM_BUILDS = 16

-- Records (each defined once: Schema.records rejects two different tables with one name) --------------------------

local SkillOption = rec("SkillOption", { text = "name", change = "data" })
local SkillPathWeapon = rec("SkillPathWeapon", { ["main?"] = arr("string"), ["offhand?"] = arr("string") })
local SkillPathNodeRank = rec("SkillPathNodeRank", {
	rank = "int",
	values = map("number"),
	desc = "name",
})
local SkillPathNode = rec("SkillPathNode", {
	id = "string",
	kind = "string",
	maxRank = "int",
	glyph = "string",
	name = "name",
	["skill?"] = "ref:skills",
	["skillB?"] = arr("int"),
	["weapon?"] = SkillPathWeapon,
	["modify?"] = rec("SkillPathModify", { skill = "ref:skills", ["at?"] = "int", ["option?"] = "string" }),
	cost = "int", -- direction points per rank
	["bridge?"] = arr("string"), -- directions that may buy this node of another direction
	["drawback?"] = "name", -- keystone
	-- another text with these weapons (one per rank)
	["variants?"] = arr(rec("SkillPathNodeVariant", { weapon = SkillPathWeapon, descs = arr("name") })),
	ranks = arr(SkillPathNodeRank),
})
local SkillPathRow = rec("SkillPathRow", {
	row = "int",
	level = "int",
	required = "int",
	kind = "string",
	choice = "bool",
	["branch?"] = "string", -- nil = the trunk
	at = "int", -- index inside the trunk / the branch
	scope = "string", -- "trunk" | "branch": where `required` points are counted
	nodes = arr(SkillPathNode),
})
local SkillPath = rec("SkillPath", {
	id = "string",
	class = enum("ClassId"),
	order = "int",
	role = "string",
	name = "name",
	desc = "name",
	["title?"] = "ref:titles",
	branches = arr(rec("SkillPathBranch", {
		id = "string",
		name = "name",
		desc = "name",
		glyph = "string",
		["weaponLabel?"] = "name",
	})),
	rows = arr(SkillPathRow),
})
-- Data/Paths Layout: the rules of a class's tree and its direction points per level
local SkillTreeRules = rec("SkillTreeRules", {
	class = enum("ClassId"),
	chooseLevel = "int",
	keystoneMax = "int",
	sideMax = "int",
	["sideRows?"] = "int",
	["touch?"] = rec("SkillTreeTouch", { rows = "int", fromRow = "int", ["maxPoints?"] = "int" }),
	bridgeMax = "int",
	pointsEvery = "int",
	pathPointsByLevel = arr("int"),
})
local SkillPathVectorState = rec("SkillPathVectorState", {
	class = enum("ClassId"),
	level = "int",
	nodes = map("int"),
	free = "int",
	["leading?"] = "string", -- S148: Paths.mainOf (the leading direction)
	results = arr(rec("SkillPathVectorResult", {
		node = "string",
		ok = "bool",
		["reason?"] = "string",
		refund = "bool",
		["refundReason?"] = "string",
	})),
})
local SkillPathVectorBuild = rec("SkillPathVectorBuild", {
	class = enum("ClassId"),
	level = "int",
	nodes = map("int"),
	achievable = "bool",
})
local SkillPathVectors = rec("SkillPathVectors", {
	states = arr(SkillPathVectorState),
	builds = arr(SkillPathVectorBuild),
})

-- S148: Logic/SkillPoints.canBuy for every skill of the class in one pool of a state, and apply of a reservation.
local SkillPointVectors = rec("SkillPointVectors", {
	states = arr(rec("SkillPointState", {
		class = enum("ClassId"),
		level = "int",
		pool = "string",
		ranks = map(map("int")),
		nodes = map("int"),
		free = "int",
		results = arr(rec("SkillPointResult", { skill = "string", ok = "bool", ["reason?"] = "string" })),
	})),
	plans = arr(rec("SkillPointPlan", {
		class = enum("ClassId"),
		level = "int",
		pool = "string",
		ranks = map(map("int")),
		nodes = map("int"),
		plan = map("int"),
		ok = "bool",
		["reason?"] = "string",
	})),
})

Skills.PlannerFixture = rec("SkillPlannerFixture", {
	tree = SkillTreeRules,
	paths = arr(SkillPath),
	vectors = SkillPathVectors,
	game = SkillPathVectors, -- S148: the published directions of the game (was skills.json rules.vectors)
	skills = SkillPointVectors,
})

S.file(
	"skills",
	rec("SkillsFile", {
		skills = arr(rec("Skill", {
			id = "string",
			class = enum("ClassId"),
			order = "int",
			name = "name",
			short = "name", -- S148: skill.<id>.short at rank 1 (one sentence, DESIGN-18 §12)
			["path?"] = "string", -- S82: id of a published path (base skills have none)
			["pool?"] = "string", -- S138: DESIGN-18 §4.2 pool id or "common" (Data/Skills `pool`)
			["role?"] = "string", -- S138: DESIGN-18 §5 role (filled by the class sessions S140-S145)
			unlock = "int",
			maxLevel = "int",
			type = "string",
			target = "string",
			shape = "string",
			["resource?"] = "string",
			["range?"] = "number",
			["radius?"] = "number",
			["angle?"] = "number",
			["length?"] = "number",
			["width?"] = "number",
			["delay?"] = "number",
			["hits?"] = "int",
			["interval?"] = "number",
			["element?"] = enum("ElementId"),
			["requiredElement?"] = enum("ElementId"),
			-- S41: the weapon element line of the game's skill window (skill.requiresElement / skill.adaptive).
			["elementNote?"] = "name",
			["adaptive?"] = "bool",
			["damageKind?"] = "string",
			["holy?"] = "bool",
			passiveSkill = "bool",
			glyph = "string",
			rankLevels = arr("int"), -- S56 (ROZWOJ 2.5): character level of ranks 1..maxLevel
			values = "data",
			["effects?"] = "data",
			["passive?"] = "data",
			-- S55 (ROZWOJ 2.7): one entry per breakpoint rank; S82: the level it can be chosen from and option B
			breakpoints = arr(rec("SkillBreakpoint", {
				rank = "int",
				level = "int",
				a = SkillOption,
				["b?"] = SkillOption,
			})),
			ranks = arr(rec("SkillRank", {
				rank = "int",
				requiredLevel = "int",
				cost = "number",
				cooldown = "number",
				values = map("number"),
				desc = "name",
				-- S82: the rank with other breakpoint choices; key = choice at rank 5 + choice at rank 10 ("ba", "ab", "bb")
				["variants?"] = map(rec("SkillRankVariant", {
					cost = "number",
					cooldown = "number",
					values = map("number"),
					desc = "name",
				})),
			})),
		})),
		paths = arr(SkillPath), -- S82: published paths only
		-- S138 (DESIGN-18 §4.2, §14): the weapon pools of every class
		classPools = arr(rec("SkillClassPools", {
			class = enum("ClassId"),
			defaultPool = "string",
			pools = arr(rec("SkillPool", {
				id = "string",
				name = "name",
				glyph = "string",
				weapons = arr("string"),
				["element?"] = enum("ElementId"),
				skills = arr("ref:skills"), -- S148: the build-code order (Skills.poolOrder)
			})),
		})),
		rules = rec("SkillRules", {
			maxLevel = "int",
			ranks = rec("SkillRankRules", { step = "int", capLevel = "int" }),
			breakpointsEnabled = "bool",
			breakpointLevels = arr("int"),
			pathPointsEvery = "int",
			trees = arr(SkillTreeRules),
			skillPointsByLevel = arr("int"),
			freeRespecLevel = "int",
			ladder = arr(
				rec("SkillLadderRung", { code = "string", level = "int", common = "bool", ["passive?"] = "bool" })
			),
			barSlots = "int", -- S148: Data/Skills.HOTBAR_SLOTS (one bar per pool)
		}),
	})
)

local function sortedSkills(): { any }
	local list = {}
	for _, skill in SkillData.byId do
		table.insert(list, skill)
	end
	table.sort(list, function(a, b)
		if a.class ~= b.class then
			return a.class < b.class
		end
		return a.order < b.order
	end)
	return list
end

local function elementNote(skill: any): any
	local required = SkillLogic.requiredElement(skill)
	if required then
		return Names.combine(function(lang: string): string
			return Names.T("skill.requiresElement", { element = Names.T(`element.{required}`, nil, lang) }, lang)
		end)
	elseif skill.adaptive then
		return Names.of("skill.adaptive")
	end
	return nil
end

-- Ranks with option B, in rank order (5, 10).
function Skills.ranksWithB(skill: any): { number }
	local out = {}
	for _, at in SkillLogic.BREAKPOINT_LEVELS do
		local pair = skill.breakpoints and skill.breakpoints[at]
		if pair and pair.b then
			table.insert(out, at)
		end
	end
	return out
end

-- Numbers of `skill` at rank `rank` with the breakpoint `choices` (Skills.Choices), as UI/SkillInfo computes them:
-- the effective def (no modify nodes), Skills.cost on it at the rank's level, Skills.cooldown without item reduction.
function Skills.rankNumbers(skill: any, rank: number, choices: any): any
	local def, behaviour = SkillLogic.effective(skill, rank, choices, nil)
	local level = SkillLogic.rankLevel(skill, rank)
	local values = Json.object({})
	for _, field in Clean.keys(def.values) do
		values[field] = SkillLogic.valueAt(def, field, rank)
	end
	return {
		cost = SkillLogic.cost(def, rank, level, skill.class, nil),
		cooldown = SkillLogic.cooldown(def, rank, 0, behaviour),
		values = values,
		desc = Names.combine(function(lang: string): string
			return SkillLogic.formatDescription(skill, rank, lang, { level = level, choices = choices })
		end),
	}
end

-- Choice pairs that differ from A/A at `rank`: { key, choices } ("ba" = B at 5, "ab" = B at 10, "bb" = both).
function Skills.variantKeys(skill: any, rank: number): { { key: string, choices: { [string]: string } } }
	local out = {}
	local with = Skills.ranksWithB(skill)
	local b5 = rank >= 5 and table.find(with, 5) ~= nil
	local b10 = rank >= 10 and table.find(with, 10) ~= nil
	local five = SkillLogic.choiceKey(skill.id, 5)
	local ten = SkillLogic.choiceKey(skill.id, 10)
	if b5 then
		table.insert(out, { key = "ba", choices = { [five] = "b" } })
	end
	if b10 then
		table.insert(out, { key = "ab", choices = { [ten] = "b" } })
	end
	if b5 and b10 then
		table.insert(out, { key = "bb", choices = { [five] = "b", [ten] = "b" } })
	end
	return out
end

local function skillEntry(skill: any): any
	local ranks = {}
	for n = 1, skill.maxLevel do
		local numbers = Skills.rankNumbers(skill, n, nil)
		local variants = nil
		for _, v in Skills.variantKeys(skill, n) do
			variants = variants or {}
			variants[v.key] = Skills.rankNumbers(skill, n, v.choices)
		end
		table.insert(ranks, {
			rank = n,
			requiredLevel = SkillLogic.rankLevel(skill, n),
			cost = numbers.cost,
			cooldown = numbers.cooldown,
			values = numbers.values,
			desc = numbers.desc,
			variants = variants,
		})
	end
	local rankLevels = {}
	for r = 1, skill.maxLevel do
		table.insert(rankLevels, SkillLogic.rankLevel(skill, r))
	end
	local breakpoints = {}
	for _, at in SkillLogic.BREAKPOINT_LEVELS do
		local pair = skill.breakpoints and skill.breakpoints[at]
		if pair then
			table.insert(breakpoints, {
				rank = at,
				level = SkillLogic.rankLevel(skill, at),
				a = {
					text = Names.of(SkillLogic.breakpointKey(skill.id, at, "a")),
					change = Clean.clean(pair.a),
				},
				b = if pair.b
					then {
						text = Names.of(SkillLogic.breakpointKey(skill.id, at, "b")),
						change = Clean.clean(pair.b),
					}
					else nil,
			})
		end
	end
	return {
		id = skill.id,
		class = skill.class,
		order = skill.order,
		name = Names.of(skill.nameKey),
		short = Names.of(`skill.{skill.id}.short`, SkillLogic.descriptionArgs(skill, 1, nil)),
		path = skill.path,
		pool = skill.pool,
		role = skill.role,
		unlock = skill.unlock,
		maxLevel = skill.maxLevel,
		type = skill.type,
		target = skill.target,
		shape = SkillLogic.shape(skill),
		resource = skill.resource,
		range = skill.range,
		radius = skill.radius,
		angle = skill.angle,
		length = skill.length,
		width = skill.width,
		delay = skill.delay,
		hits = skill.hits,
		interval = skill.interval,
		element = skill.element,
		requiredElement = SkillLogic.requiredElement(skill),
		elementNote = elementNote(skill),
		adaptive = skill.adaptive,
		damageKind = skill.damageKind,
		holy = skill.holy,
		passiveSkill = skill.type == "passive",
		glyph = skill.glyph,
		rankLevels = rankLevels,
		values = Clean.clean(skill.values),
		effects = if skill.effects then Clean.clean(skill.effects) else nil,
		passive = if skill.passive then Clean.clean(skill.passive) else nil,
		breakpoints = breakpoints,
		ranks = ranks,
	}
end

-- Paths -------------------------------------------------------------------------------------------------------------

-- Weapon requirement as base type ids ({} = any weapon of the class).
local function weaponOf(req: any): any
	local out = Json.object({})
	if type(req) == "table" then
		if req.main then
			out.main = table.clone(req.main)
		end
		if req.offhand then
			out.offhand = table.clone(req.offhand)
		end
	end
	return out
end

-- One direction as the wiki shows it (pure; publication is the caller's choice). `api` = Logic/Paths or
-- Paths.withSource(...); `text(key, args)` gives a { pl, en } text; `skillDesc(skillId)` the description of a skill at
-- rank 1. Rows (trunk, then every branch): level, requirement and kind from api.rowsFor. Node values from
-- api.nodeValues, descriptions from api.nodeArgs (the skill window's way). Never `reference`, `itemWeights` or
-- `statPlan`; `title` is set by the caller.
function Skills.pathEntry(
	api: any,
	path: any,
	text: (key: string, args: { [string]: any }?) -> any,
	skillDesc: (skillId: string) -> any
): any
	assert(path.tree, `Skills.pathEntry: {path.id} is not a tree direction`)
	-- node arguments come as numbers already written with a dot; Polish texts use the decimal comma
	local rawText = text
	text = function(key: string, args: { [string]: any }?): any
		local out = rawText(key, args)
		if type(out) == "table" and args and type(out.pl) == "string" then
			return { pl = (string.gsub(out.pl, "(%d)%.(%d)", "%1,%2")), en = out.en }
		end
		return out
	end
	local info = api.rowsFor(path.class, path.id)
	local rows = {}
	for i, row in path.rows do
		local nodes = {}
		for _, node in row.nodes do
			local entry: any = {
				id = node.id,
				kind = node.kind,
				maxRank = node.maxRank,
				glyph = node.glyph,
				cost = node.cost or 1,
				weapon = if node.weapon then weaponOf(node.weapon) else nil,
				bridge = if node.bridge then table.clone(node.bridge["for"]) else nil,
				drawback = if node.drawbackKey then text(node.drawbackKey, api.nodeArgs(node, 1)) else nil,
			}
			entry.name = text(node.nameKey)
			local skill = if node.kind == "skill" and node.skill then api.source.skill(node.skill) else nil
			if skill then
				entry.skill = node.skill
				entry.name = text(skill.nameKey)
				local with = Skills.ranksWithB(skill)
				entry.skillB = if #with > 0 then with else nil
				entry.ranks = { { rank = 1, values = Json.object({}), desc = skillDesc(node.skill) } }
			else
				if node.modify then
					entry.modify = { skill = node.modify.skill, at = node.modify.at, option = node.modify.option }
				end
				local ranks = {}
				for r = 1, node.maxRank do
					local values = Json.object({})
					for field, v in api.nodeValues(node, r) do
						values[field] = v
					end
					table.insert(ranks, { rank = r, values = values, desc = text(node.descKey, api.nodeArgs(node, r)) })
				end
				entry.ranks = ranks
				local variants = {}
				for _, variant in node.variants or {} do
					if variant.descKey then
						local own = table.clone(node)
						own.values = variant.values or node.values
						own.modify = variant.modify or node.modify
						local descs = {}
						for r = 1, node.maxRank do
							table.insert(descs, text(variant.descKey, api.nodeArgs(own, r)))
						end
						table.insert(variants, { weapon = weaponOf(variant.weapon), descs = descs })
					end
				end
				entry.variants = if #variants > 0 then variants else nil
			end
			table.insert(nodes, entry)
		end
		table.insert(rows, {
			row = i,
			level = info[i].level,
			required = info[i].need,
			kind = info[i].kind,
			choice = info[i].choice == true,
			branch = info[i].branch,
			at = info[i].at,
			scope = info[i].scope,
			nodes = nodes,
		})
	end
	local branches = {}
	for _, branch in path.branches do
		table.insert(branches, {
			id = branch.id,
			name = text(branch.nameKey),
			desc = text(branch.descKey),
			glyph = branch.glyph,
			weaponLabel = if branch.weaponLabel then text(branch.weaponLabel) else nil,
		})
	end
	return {
		id = path.id,
		class = path.class,
		order = path.order,
		role = path.role,
		name = text(path.nameKey),
		desc = text(path.descKey),
		branches = branches,
		rows = rows,
	}
end

-- The layout of a class's tree and its direction points per level (Paths.pointsFor).
function Skills.treeRules(api: any, classId: string): any
	local tree = api.source.tree(classId)
	assert(tree, `Skills.treeRules: {classId} has no tree`)
	local layout = tree.layout
	assert(layout.branchPick == "firstPoint", `Skills.treeRules: branchPick {layout.branchPick} is not on the wiki yet`)
	local points = {}
	for level = 1, Config.MaxLevel do
		table.insert(points, api.pointsFor(classId, level))
	end
	local touch = layout.touch
	return {
		class = classId,
		chooseLevel = layout.chooseLevel,
		keystoneMax = layout.keystoneMax,
		sideMax = layout.side.max,
		sideRows = layout.side.maxRows,
		touch = if touch
			then { rows = touch.rows, fromRow = touch.fromRow or 1, maxPoints = touch.maxPoints }
			else nil,
		bridgeMax = layout.bridgeMax or 1,
		pointsEvery = layout.pointsEvery or Progression.pathPointsEvery,
		pathPointsByLevel = points,
	}
end

-- Planner vectors (S82, pattern: the S41 generator) -----------------------------------------------------------------

local function classOrder(paths: { any }): { string }
	local present: { [string]: boolean } = {}
	for _, path in paths do
		present[path.class] = true
	end
	local out = {}
	for _, classId in Classes.order do
		if present[classId] then
			table.insert(out, classId)
		end
	end
	return out
end

local function pathsOfClass(paths: { any }, classId: string): { any }
	local out = {}
	for _, path in paths do
		if path.class == classId then
			table.insert(out, path)
		end
	end
	table.sort(out, function(a, b)
		return a.order < b.order
	end)
	return out
end

local function rankIn(nodes: { [string]: number }, id: string): number
	return nodes[id] or 0
end

local function copyNodes(nodes: { [string]: number }): { [string]: number }
	local out = Json.object({})
	for id, rank in nodes do
		if rank > 0 then
			out[id] = rank
		end
	end
	return out
end

local function character(classId: string, level: number, nodes: { [string]: number }): any
	local c: any = AccountSchema.characterTemplate()
	c.class = classId
	c.level = level
	c.path = { nodes = nodes, bp = {} }
	return c
end

-- Buys through api.canBuy, row by row up to `upto`, every node as far as it goes.
local function greedy(api: any, c: any, path: any, upto: number)
	for r = 1, math.min(upto, #path.rows) do
		for _, node in path.rows[r].nodes do
			while api.canBuy(c, node.id) do
				c.path.nodes[node.id] = rankIn(c.path.nodes, node.id) + 1
			end
		end
	end
end

local function nodeList(classPaths: { any }): { string }
	local out = {}
	for _, path in classPaths do
		for _, row in path.rows do
			for _, node in row.nodes do
				table.insert(out, node.id)
			end
		end
	end
	return out
end

-- Buys through api.canBuy only what the next row of the list needs (one rank in the last row), so points stay free.
local function minimal(api: any, c: any, path: any, rows: { number })
	local nodes = c.path.nodes
	for i, r in rows do
		local nextRow = rows[i + 1]
		for _, node in path.rows[r].nodes do
			while
				(if nextRow
					then api.ranksIn(c, path.id, nextRow) < path.rows[nextRow].need
					else rankIn(nodes, path.rows[r].nodes[1].id) == 0) and api.canBuy(c, node.id)
			do
				nodes[node.id] = rankIn(nodes, node.id) + 1
			end
		end
	end
end

-- Row indexes of a direction's trunk and, with `branch`, of its branch up to its `upto`-th row (default all).
local function rowsOf(path: any, branch: string?, upto: number?): { number }
	local out = {}
	for r, row in path.rows do
		if row.branch == nil or (row.branch == branch and row.index <= (upto or math.huge)) then
			table.insert(out, r)
		end
	end
	return out
end

local function rowOfKind(path: any, branch: string, kind: string): number?
	for r, row in path.rows do
		if row.branch == branch and row.kind == kind then
			return r
		end
	end
	return nil
end

-- Whether a new character of `level` reaches `nodes` (id -> rank): it buys in a loop while anything changes: paths by
-- order, rows ascending, nodes in row order, each `while rank < target and canBuy`. The order is the TypeScript
-- contract (B3).
function Skills.pathAchievable(
	api: any,
	paths: { any },
	classId: string,
	level: number,
	nodes: { [string]: number }
): boolean
	local c = character(classId, level, {})
	local have: { [string]: number } = c.path.nodes
	local classPaths = pathsOfClass(paths, classId)
	local changed = true
	while changed do
		changed = false
		for _, path in classPaths do
			for _, row in path.rows do
				for _, node in row.nodes do
					local target = nodes[node.id] or 0
					while rankIn(have, node.id) < target and api.canBuy(c, node.id) do
						have[node.id] = rankIn(have, node.id) + 1
						changed = true
					end
				end
			end
		end
	end
	for id, target in nodes do
		if target > 0 and rankIn(have, id) ~= target then
			return false
		end
	end
	return true
end

-- { states, builds } for `paths` (tree directions of one or more classes): canBuy / canRefund of every node of the
-- class (plus "<first path>_missing") in edge states and random walks, and target builds with pathAchievable.
function Skills.pathVectors(api: any, paths: { any }, seed: number): any
	local rng = Rng.new(seed)
	local states = {}
	local builds = {}
	local maxLevel = Config.MaxLevel
	for _, classId in classOrder(paths) do
		local classPaths = pathsOfClass(paths, classId)
		local ids = nodeList(classPaths)
		local probe = table.clone(ids)
		table.insert(probe, `{classPaths[1].id}_missing`)
		local layout = api.source.tree(classId).layout

		local function addState(level: number, nodes: { [string]: number })
			local c = character(classId, level, copyNodes(nodes))
			local results = {}
			for _, id in probe do
				local ok, reason = api.canBuy(c, id)
				local refund, refundReason = api.canRefund(c, id)
				table.insert(results, {
					node = id,
					ok = ok,
					reason = reason,
					refund = refund,
					refundReason = refundReason,
				})
			end
			table.insert(states, {
				class = classId,
				level = level,
				nodes = copyNodes(nodes),
				free = api.free(c),
				leading = api.mainOf(c),
				results = results,
			})
		end

		-- edge states
		for _, level in { 1, layout.chooseLevel - 1, layout.chooseLevel, maxLevel } do
			addState(level, {})
		end
		local p1, p2, p3 = classPaths[1], classPaths[2], classPaths[3]
		local main, side = p1.branches[1].id, p1.branches[2].id
		local function built(steps: { { any } }, level: number?): any
			local c = character(classId, level or maxLevel, {})
			for _, step in steps do
				minimal(api, c, step[1], step[2])
			end
			return c
		end
		-- the trunk, then the main branch up to its keystone and up to its first polish row
		addState(maxLevel, built({ { p1, rowsOf(p1) } }).path.nodes)
		local keystoneRow = rowOfKind(p1, main, "keystone") :: number
		local toKeystone = rowsOf(p1, main, p1.rows[keystoneRow].index)
		local c = built({ { p1, toKeystone } })
		addState(maxLevel, c.path.nodes)
		addState(p1.rows[keystoneRow].level - 1, c.path.nodes)
		-- the same without the keystone (a polish row needs it)
		local bare = copyNodes(c.path.nodes)
		for _, node in p1.rows[keystoneRow].nodes do
			bare[node.id] = nil
		end
		addState(maxLevel, bare)
		-- the main branch and one rank in the side branch (a third branch and deep side rows stay closed)
		local sideFirst = {}
		for r, row in p1.rows do
			if row.branch == side and row.index == 1 then
				table.insert(sideFirst, r)
			end
		end
		c = built({ { p1, rowsOf(p1, main, 3) }, { p1, sideFirst } })
		addState(maxLevel, c.path.nodes)
		-- a touch of a second direction (and the third one next to it)
		if p2 then
			for _, r in { 1, 2 } do
				c = built({ { p1, rowsOf(p1, main, 2) }, { p2, { r } } })
				addState(maxLevel, c.path.nodes)
			end
			if p3 then
				c = built({ { p1, rowsOf(p1, main, 2) } })
				c.path.nodes[p2.rows[2].nodes[1].id] = 1
				c.path.nodes[p3.rows[2].nodes[1].id] = 1
				addState(maxLevel, c.path.nodes)
			end
		end
		-- every direction bought as far as the points go
		for _, path in classPaths do
			local full = character(classId, maxLevel, {})
			greedy(api, full, path, #path.rows)
			addState(maxLevel, full.path.nodes)
		end

		-- random walks: a level, purchases through canBuy, mostly in one direction
		local function walk(level: number): { [string]: number }
			local own = character(classId, level, {})
			local mostly = nodeList({ rng:pick(classPaths) })
			for _ = 1, rng:int(0, api.pointsFor(classId, level) * 6 + 3) do
				local id = if rng:chance(0.85) then rng:pick(mostly) else rng:pick(ids)
				if api.canBuy(own, id) then
					own.path.nodes[id] = rankIn(own.path.nodes, id) + 1
				end
			end
			return own.path.nodes
		end
		for _ = 1, Skills.RANDOM_STATES do
			local level = rng:int(1, maxLevel)
			addState(level, walk(level))
		end

		-- target builds: random walks, some broken on purpose, and the empty build at level 1
		local function addBuild(level: number, nodes: { [string]: number })
			table.insert(builds, {
				class = classId,
				level = level,
				nodes = copyNodes(nodes),
				achievable = Skills.pathAchievable(api, paths, classId, level, nodes),
			})
		end
		addBuild(1, {})
		for i = 1, Skills.RANDOM_BUILDS do
			local level = rng:int(20, maxLevel)
			local nodes = walk(level)
			local kind = i % 8
			if kind == 2 then
				-- one rank more on a random node
				local id = rng:pick(ids)
				nodes[id] = rankIn(nodes, id) + 1
			elseif kind == 3 then
				level = math.max(1, level - rng:int(1, 20))
			elseif kind == 4 then
				-- the first trunk row emptied under the rest
				for _, path in classPaths do
					for _, node in path.rows[1].nodes do
						nodes[node.id] = nil
					end
				end
			elseif kind == 5 then
				-- the keystones of two branches
				for _, branch in { main, side } do
					local r = rowOfKind(p1, branch, "keystone")
					if r then
						nodes[p1.rows[r].nodes[1].id] = 1
					end
				end
			elseif kind == 6 then
				level = layout.chooseLevel - 1
			elseif kind == 7 then
				for _, row in p1.rows do
					if row.choice then
						for _, node in row.nodes do
							nodes[node.id] = math.max(1, rankIn(nodes, node.id))
						end
						break
					end
				end
			end
			addBuild(level, nodes)
		end
	end
	return { states = states, builds = builds }
end

-- Path ids of `paths` in class order and path order.
local function sortedPaths(paths: { any }): { any }
	local out = {}
	for _, classId in Classes.order do
		for _, path in pathsOfClass(paths, classId) do
			table.insert(out, path)
		end
	end
	return out
end

-- Pools (S148) ------------------------------------------------------------------------------------------------------

-- The skill of the class in `pool` ("common" for the common ones) with the ladder role `code`, nil without one.
local function skillOfRole(classId: string, pool: string, code: string): any
	for _, skill in SkillData.byClass[classId] or {} do
		if skill.path == nil and skill.pool == pool and skill.role == code then
			return skill
		end
	end
	return nil
end

-- The build-code order of a pool (DESIGN-18 §14): the school by LADDER, the common skills by COMMON_LADDER, any other
-- base member (none since S145) in data order, then the skills of `paths` (published directions of the class) by
-- direction order, rows and nodes. `visible(id)` leaves hidden skills out. Never the pool's `plan`.
function Skills.poolOrder(classId: string, poolId: string, paths: { any }, visible: (id: string) -> boolean): { string }
	local out: { string } = {}
	local seen: { [string]: boolean } = {}
	local function add(id: string)
		if not seen[id] and visible(id) and SkillPoolLogic.inPool(classId, poolId, id) then
			seen[id] = true
			table.insert(out, id)
		end
	end
	for _, rung in PoolData.LADDER do
		local skill = skillOfRole(classId, poolId, rung.code)
		if skill then
			add(skill.id)
		end
	end
	for _, rung in PoolData.COMMON_LADDER do
		local skill = skillOfRole(classId, PoolData.COMMON, rung.code)
		if skill then
			add(skill.id)
		end
	end
	for _, skill in SkillData.byClass[classId] or {} do
		if skill.path == nil then
			add(skill.id)
		end
	end
	for _, path in pathsOfClass(paths, classId) do
		for _, row in path.rows do
			for _, node in row.nodes do
				if node.kind == "skill" and node.skill then
					add(node.skill)
				end
			end
		end
	end
	return out
end

-- Published PathDefs (wiki ~= false, not in `hiddenPaths`) in class and path order.
local function publishedPaths(hiddenPaths: { [string]: boolean }?): { any }
	local out = {}
	for _, def in sortedPaths(PathData.list) do
		if def.wiki ~= false and not (hiddenPaths and hiddenPaths[def.id]) then
			table.insert(out, def)
		end
	end
	return out
end

-- Skill visibility of the planner fixture, the rule of Skills.build: not in `hidden` (Visibility.collect) and a path
-- skill only with a published direction.
local function visibleWith(paths: { any }, hidden: { [string]: boolean }): (id: string) -> boolean
	local published: { [string]: boolean } = {}
	for _, def in paths do
		published[def.id] = true
	end
	return function(id: string): boolean
		local skill = SkillData.get(id) :: any
		return skill ~= nil and not hidden[id] and (skill.path == nil or published[skill.path] == true)
	end
end

local function copyRanks(ranks: { [string]: { [string]: number } }): any
	local out = Json.object({})
	for poolId, own in ranks do
		local copy = Json.object({})
		for id, n in own do
			if n > 0 then
				copy[id] = n
			end
		end
		out[poolId] = copy
	end
	return out
end

-- S148 (rule 5 of the session): Logic/SkillPoints.canBuy for every skill of the class (and "<class>_missing") in one
-- pool of a state, and SkillPoints.apply of random reservations, on the game data with the published directions
-- `paths`. States: edges (level 1, the 20th level spent, a level lowered under bought ranks, a direction skill at its
-- row level and one below) and random walks (nodes through Paths.canBuy, ranks through SkillPoints.canBuy).
function Skills.skillVectors(paths: { any }, seed: number, hidden: { [string]: boolean }): any
	local SkillPoints = require("../../src/shared/Logic/SkillPoints") :: any
	local rng = Rng.new(seed)
	local visible = visibleWith(paths, hidden)
	local states = {}
	local plans = {}
	local maxLevel = Config.MaxLevel
	for _, classId in Classes.order do
		local own = PoolData.get(classId)
		if own then
			local probe: { string } = {}
			for _, skill in SkillData.byClass[classId] or {} do
				if visible(skill.id) then
					table.insert(probe, skill.id)
				end
			end
			table.sort(probe)
			table.insert(probe, `{classId}_missing`)
			local classPaths = pathsOfClass(paths, classId)
			local poolIds = {}
			for _, def in own.pools do
				table.insert(poolIds, def.id)
			end

			local function make(level: number, nodes: { [string]: number }): any
				local c = character(classId, level, copyNodes(nodes))
				c.ranks = {}
				return c
			end
			local function addState(c: any, poolId: string)
				local results = {}
				for _, id in probe do
					local ok, reason = SkillPoints.canBuy(c, poolId, id)
					table.insert(results, { skill = id, ok = ok, reason = reason })
				end
				table.insert(states, {
					class = classId,
					level = c.level,
					pool = poolId,
					ranks = copyRanks(c.ranks),
					nodes = copyNodes(c.path.nodes),
					free = SkillPoints.free(c, poolId),
					results = results,
				})
			end
			local function buy(c: any, poolId: string, id: string): boolean
				if SkillPoints.canBuy(c, poolId, id) then
					c.ranks[poolId] = c.ranks[poolId] or {}
					c.ranks[poolId][id] = (c.ranks[poolId][id] or 0) + 1
					return true
				end
				return false
			end
			local function walkNodes(c: any)
				if #classPaths == 0 then
					return
				end
				local mostly = nodeList({ rng:pick(classPaths) })
				for _ = 1, rng:int(0, PathLogic.pointsFor(classId, c.level) * 3) do
					local id = rng:pick(mostly)
					if PathLogic.canBuy(c, id) then
						c.path.nodes[id] = rankIn(c.path.nodes, id) + 1
					end
				end
			end
			local function walkRanks(c: any, poolId: string)
				local members = Skills.poolOrder(classId, poolId, paths, visible)
				for _ = 1, rng:int(0, SkillPoints.pointsAt(c.level) * 2) do
					buy(c, poolId, rng:pick(members))
				end
			end

			-- edges
			addState(make(1, {}), poolIds[1])
			local spent = make(20, {})
			for _, id in Skills.poolOrder(classId, poolIds[1], paths, visible) do
				while buy(spent, poolIds[1], id) do
				end
			end
			addState(spent, poolIds[1])
			if poolIds[2] then
				addState(spent, poolIds[2])
			end
			local lowered = table.clone(spent)
			lowered.level = 9
			addState(lowered, poolIds[1])
			-- a direction skill: its node bought (rows below filled) at the row level and one level below
			for _, path in classPaths do
				for r, row in path.rows do
					for _, node in row.nodes do
						if node.kind == "skill" and node.skill and visible(node.skill) then
							local level = row.level
							local c = make(maxLevel, {})
							minimal(PathLogic, c, path, rowsOf(path, row.branch, if row.branch then row.index else nil))
							c.path.nodes[node.id] = 1
							c.level = level
							buy(c, poolIds[#poolIds], node.skill)
							addState(c, poolIds[#poolIds])
							local before = table.clone(c)
							before.level = level - 1
							addState(before, poolIds[#poolIds])
						end
					end
				end
			end
			-- random walks, each with a reservation of 1..3 entries
			for _ = 1, Skills.RANDOM_STATES do
				local level = rng:int(1, maxLevel)
				local c = make(level, {})
				walkNodes(c)
				for _, poolId in poolIds do
					if rng:chance(0.7) then
						walkRanks(c, poolId)
					end
				end
				if rng:chance(0.25) then
					c.level = math.max(1, level - rng:int(1, 15))
				end
				local poolId = rng:pick(poolIds)
				addState(c, poolId)
				local plan = Json.object({})
				for _ = 1, rng:int(1, 3) do
					plan[rng:pick(probe)] = rng:int(1, 3)
				end
				local ok, reason = SkillPoints.apply(c, poolId, plan)
				table.insert(plans, {
					class = classId,
					level = c.level,
					pool = poolId,
					ranks = copyRanks(c.ranks),
					nodes = copyNodes(c.path.nodes),
					plan = plan,
					ok = ok,
					reason = reason,
				})
			end
		end
	end
	return { states = states, plans = plans }
end

-- wiki/test-fixtures/planner.json: the test tree of tests/fixtures/tree.luau (never on the wiki) through the same
-- pathEntry and pathVectors, texts as their keys (no Names); `game` = the path vectors of the published directions and
-- `skills` = Skills.skillVectors, both on the game data. Not in wiki/src/data.
function Skills.plannerFixture(): any
	local Fixture = require("../../tests/fixtures/tree") :: any
	local api = PathLogic.withSource(Fixture.source)
	local defs = Fixture.source.pathsOf("Warrior")
	-- the same published directions and hidden skills as Skills.build (ctx.hiddenPaths, ctx.hidden)
	local published = publishedPaths(Visibility.collectPaths())
	local list = {}
	for _, def in defs do
		table.insert(
			list,
			Skills.pathEntry(api, def, function(key: string): any
				return { pl = key, en = key }
			end, function(id: string): any
				return { pl = id, en = id }
			end)
		)
	end
	return {
		tree = Skills.treeRules(api, "Warrior"),
		paths = list,
		vectors = Skills.pathVectors(api, defs, Skills.VECTOR_SEED),
		game = Skills.pathVectors(PathLogic, published, Skills.VECTOR_SEED),
		skills = Skills.skillVectors(published, Skills.VECTOR_SEED + 1, Visibility.collect()),
	}
end

-- Rules -------------------------------------------------------------------------------------------------------------

function Skills.build(ctx: any): any
	local list = {}
	for _, skill in sortedSkills() do
		if not ctx.hidden[skill.id] then
			table.insert(list, skillEntry(skill))
		end
	end
	local published = publishedPaths(ctx.hiddenPaths or {})
	local function visible(id: string): boolean
		return not ctx.hidden[id] and SkillData.get(id) ~= nil
	end
	local paths = {}
	for _, def in published do
		local entry = Skills.pathEntry(PathLogic, def, Names.of, function(skillId: string): any
			local skill = SkillData.get(skillId) :: any
			return Names.combine(function(lang: string): string
				return SkillLogic.formatDescription(skill, 1, lang, { level = SkillLogic.rankLevel(skill, 1) })
			end)
		end)
		if Titles.get(def.titleId) and not ctx.hidden[def.titleId] then
			entry.title = def.titleId
		end
		table.insert(paths, entry)
	end
	local skillPointsByLevel = {}
	for level = 1, Config.MaxLevel do
		table.insert(skillPointsByLevel, PathLogic.skillPointsAt(level))
	end
	-- S138: the shared ladder (school, then common rungs) and the pools of every class
	local ladder = {}
	for _, rung in PoolData.LADDER do
		table.insert(ladder, { code = rung.code, level = rung.level, common = false, passive = rung.passive })
	end
	for _, rung in PoolData.COMMON_LADDER do
		table.insert(ladder, { code = rung.code, level = rung.level, common = true, passive = rung.passive })
	end
	local classPools = {}
	for _, classId in Classes.order do
		local own = PoolData.get(classId)
		if own then
			local pools = {}
			for _, def in own.pools do
				table.insert(pools, {
					id = def.id,
					name = Names.of(def.nameKey),
					glyph = def.glyph,
					weapons = Clean.clean(def.weapon.main),
					element = def.weapon.element,
					skills = Skills.poolOrder(classId, def.id, published, visible),
				})
			end
			table.insert(classPools, {
				class = classId,
				defaultPool = own.defaultPool,
				pools = pools,
			})
		end
	end
	local trees = {}
	for _, classId in Classes.order do
		if #pathsOfClass(published, classId) > 0 then
			table.insert(trees, Skills.treeRules(PathLogic, classId))
		end
	end
	return {
		skills = list,
		paths = paths,
		classPools = classPools,
		rules = {
			maxLevel = Config.MaxLevel,
			ranks = { step = SkillData.RANKS.step, capLevel = SkillData.RANKS.capLevel },
			breakpointsEnabled = Config.Skills.breakpoints == true,
			breakpointLevels = Clean.clean(SkillLogic.BREAKPOINT_LEVELS),
			pathPointsEvery = Progression.pathPointsEvery,
			trees = trees,
			skillPointsByLevel = skillPointsByLevel,
			freeRespecLevel = Progression.freeRespecLevel,
			ladder = ladder,
			barSlots = SkillData.HOTBAR_SLOTS,
		},
	}
end

return Skills
