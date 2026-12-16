--!strict
-- Class path shapes (ROZWOJ 3.2, S57). Rows and their level / point requirements come from Data/Paths ROWS through
-- Logic/Paths.rowsFor; the class files only fill the nodes. Shape example: tests/fixtures/paths.luau.

local ItemWeights = require("../ItemWeights")
local SkillTypes = require("../Skills/Types")

export type Scaled = SkillTypes.Scaled -- { rank 1, rank max } or a constant, as in skills
-- element (drzewka 2.0, KONTRAKT §1.1): the Mage weapon's element (ItemRoll.elementOf); nil = any
export type WeaponReq = { main: { string }?, offhand: { string }?, element: { string }? }
export type NodeKind = "skill" | "passive" | "modify" | "aura" | "luck" | "keystone"
export type PathNode = {
	id: string, -- unique in the game: "<pathId>_<name>"; a skill node is "<pathId>_<skillId>"
	kind: NodeKind,
	maxRank: number, -- 1..3 (skill and capstone 1, capstone upgrade 2)
	skill: string?, -- kind "skill": a skill with path == this path and unlock == the row level
	values: { [string]: Scaled }?, -- numbers that depend on the node rank
	passive: { flat: { [string]: string }?, pct: { [string]: string }?, hooks: { [string]: string }? }?,
	-- option: works only while that option is chosen at rank `at` (default 5) of the target skill. Every number in
	-- `bp` that depends on the node rank is { ref = "<values field>" } (Logic/Paths.skillMods resolves it).
	modify: { skill: string, option: ("a" | "b")?, at: number?, bp: any }?,
	-- drzewka 2.0 (Cleric A): more modify entries of the same node (a keystone that changes several skills)
	modifies: { { skill: string, option: ("a" | "b")?, at: number?, bp: any } }?,
	-- S61: a party aura (PartyAuraService). category = a Data/BuffCategories ally* id. For categories with stats
	-- (allyAttack, allyHaste, allyCrit, allyMove, allyVigor) the keys of `stats` are the category's stats (stat -> values
	-- field); for a value category (allyGuard) `stats` holds exactly one key, `value`, e.g. the Guardian's cover:
	-- { category = "allyGuard", stats = { value = "cover" }, radius = 15, shape = "behind" }. Radius default: AURA.radius
	-- for circle, AURA.behindRadius for behind.
	aura: { category: string, stats: { [string]: string }, radius: number?, shape: ("circle" | "behind")? }?,
	luck: { [string]: string }?, -- Data/Luck field -> values field (S60)
	weapon: WeaponReq?, -- own requirement, valid in every row
	dipScale: number?, -- team effect strength in rows 1..DIP_ROWS below TEAM_FULL_POINTS in the direction (default DIP_SCALE)
	extra: boolean?, -- the twoPathExtra node of rows 2, 5, 10 (last in its row)
	glyph: string,
	nameKey: string, -- path.<pathId>.<name>.name (skill nodes: the skill's own keys)
	descKey: string,
	-- Drzewka 2.0 (KONTRAKT §1.1, only classes whose file returns a TreeDef read these):
	cost: number?, -- points per rank (default 1)
	-- the first variant whose weapon fits the worn weapon replaces these fields (Logic/Paths resolves it when it counts
	-- effects); none fits = the base fields
	variants: { NodeVariant }?,
	drawbackKey: string?, -- keystone: the text key of its drawback (required in a keystone row)
	-- keystone: while it works these nodes do not and these skills cannot be cast (cast.error.disabledByKeystone)
	disables: { nodes: { string }?, skills: { string }? }?,
	-- while this node works, these skills come back even if a working keystone's `disables` lists them (Mobile Fortress)
	restores: { skills: { string }? }?,
	-- a node of direction X only characters whose direction is listed may buy (no touch limit for them); for owners of
	-- X an ordinary node
	bridge: { ["for"]: { string } }?,
	-- drzewka 2.0: its effect is not in the code yet: it can be bought, but gives nothing (window: paths.error.soon)
	soon: boolean?,
}
export type NodeVariant = {
	weapon: WeaponReq,
	values: { [string]: Scaled }?,
	passive: { flat: { [string]: string }?, pct: { [string]: string }?, hooks: { [string]: string }? }?,
	modify: { skill: string, option: ("a" | "b")?, at: number?, bp: any }?,
	descKey: string?,
}
-- Old classes: { choice, nodes } (level / need from ROWS). Drzewka 2.0: the direction's rows (trunk, then every branch)
-- also carry their own level, need, scope, kind, branch (nil = trunk) and index inside their part (Data/Paths/Tree).
export type TreeRowKind = "normal" | "choice" | "skill" | "keystone" | "polish"
export type PathRow = {
	choice: boolean, -- a romb: at most one node of the row (Data/Paths/Tree: kind "choice", `choice = true`, polish with 2+)
	nodes: { PathNode },
	level: number?,
	need: number?,
	needScope: ("trunk" | "branch")?,
	kind: TreeRowKind?,
	branch: string?,
	index: number?,
}
-- S71 (ROZWOJ 3.2, 7.5): a model build, the shape every class copies; read by tests and the balance model (S85), never
-- by the game or the wiki. Rotation entries: `skill` (required) plus optional conditions, data only:
-- target = "tank" | "mostWounded" | "meleeAllies" | "self" | "allyInZone" (an ally in a red zone, S75), minWounded,
-- minEnemies, belowHp, debuff, beforeRedZone, opener, elite, minFury (at least that many Fury stacks, S75), notInZone
-- (only while the character stands outside red zones, S78), minCharges (Arcane Charge stacks), minManaPct and
-- maxManaPct (% of maximum mana; S81 Mage).
export type ReferenceBuild = {
	id: string,
	damageReference: boolean?, -- only the Berserker "fury" build (S75)
	r7Exempt: boolean?, -- S78 (ROZWOJ 15.4.2): exempt from R7 on one target (Trapper); read by the balance model
	-- S81 (ROZWOJ 8, 15.5.3): area / single target burst cap of this build (R3 / T-SK3); nil = 2.0. Read by the
	-- balance model (S86, S90), never by the game.
	areaCap: number?,
	-- S140: element = the Mage weapon's element of a variant measured in that pool alone (nil: the model's mean of the
	-- three elements, ROZWOJ 12.7)
	weapon: { main: string, offhand: string?, element: string? },
	-- { nodeId, rank } in purchase order: by row level, own path first at the same level (S71-S78); the Mage (S81)
	-- lists them in the priority order of ROZWOJ 12.4 / 12.5 (the 12.7 measurement buys them in that order)
	nodes: { { any } },
	bp: { [string]: "a" | "b" }, -- "<skillId>:5" / "<skillId>:10"; a missing entry means A
	stats: { [string]: number }, -- the path statPlan
	rotation: { { [string]: any } }, -- priority list, first usable wins; conditions are data for the balance model (S85)
	-- S137 (DESIGN-18 §13): skill ids in the order the balance model buys their ranks with skill points; nil = the
	-- rotation, then the pool's passives, then the rest of the pool (tests/SkillModel.rankOrder)
	ranks: { string }?,
	-- S146 (DESIGN-18 §4.1, §13): the bar's priority: at a level the model casts only the first 8 (Skills HOTBAR_SLOTS)
	-- actives of this list the character can cast; nil = the actives of `ranks` (tests/SkillModel.barOf)
	bar: { string }?,
}
export type Role = "damage" | "tank" | "healer" | "support" | "luck"
export type PathDef = {
	id: string,
	class: string,
	order: number,
	role: Role,
	nameKey: string, -- path.<pathId>.name
	descKey: string, -- path.<pathId>.desc
	titleId: string, -- path_<pathId> (the title itself comes in S59)
	weapon: WeaponReq, -- S138: blocks nothing (directions have no weapon); only the tab icon (Logic/Paths.iconWeapon)
	rows: { PathRow }, -- 11; level and point requirement come from Paths.rowsFor
	-- S58: plan of the path as the leading direction (S138: Logic/Paths.mainOf); the class plan applies without one;
	-- never on the wiki
	statPlan: { [string]: number }?,
	-- S67: multipliers on the class weights of Logic/ItemScore (S138: of the leading direction); never on the wiki
	itemWeights: ItemWeights.ItemWeights?,
	reference: { ReferenceBuild }, -- model builds; never on the wiki
	wiki: boolean?, -- false = unpublished on the wiki (ROZWOJ 3.5; every direction published since S148)
	-- Drzewka 2.0 (Data/Paths/Tree.expand): set on the direction of a TreeDef class; rows = trunk + every branch
	tree: boolean?,
	color: string?, -- drzewka 2.0: the direction's colour as "#RRGGBB" (the window's accent; Data has no Color3)
	trunk: { PathRow }?,
	branches: { Branch }?,
}

-- Drzewka 2.0 (docs/zespol/drzewka/KONTRAKT.md) ----------------------------------------------------------------------
export type TreeRow = {
	level: number, -- character level that opens the row
	need: number, -- points spent in the lower rows of its scope
	needScope: ("trunk" | "branch")?, -- default: trunk rows and the first branch row "trunk", other branch rows "branch"
	kind: TreeRowKind,
	-- a romb (pick at most one node) in any kind; kind "choice" is the short form, a polish row with 2+ nodes is one too
	choice: boolean?,
	nodes: { PathNode },
}
export type BranchDef = {
	id: string, -- unique in the direction; full id "<directionId>.<id>"
	nameKey: string,
	descKey: string,
	glyph: string,
	weaponLabel: string?, -- text key of the branch weapon label; description only
	rows: { TreeRow },
	reference: { ReferenceBuild }?,
}
export type DirectionDef = {
	id: string,
	class: string,
	order: number,
	role: Role,
	nameKey: string,
	descKey: string,
	titleId: string,
	weapon: WeaponReq,
	statPlan: { [string]: number }?,
	itemWeights: ItemWeights.ItemWeights?,
	wiki: boolean?,
	color: string?, -- "#RRGGBB" (the window's accent of the direction)
	trunk: { TreeRow },
	branches: { BranchDef },
	reference: { ReferenceBuild }?,
}
export type Layout = {
	chooseLevel: number,
	directionPick: "firstPoint",
	branchPick: "firstPoint" | "explicit",
	side: { max: number, maxRows: number? },
	touch: { rows: number, fromRow: number?, maxPoints: number? }?,
	keystoneMax: number,
	bridgeMax: number?, -- bridge nodes (PathNode.bridge) a character may own; default 1
	pointsEvery: number?, -- default Progression.pathPointsEvery
	pointsBonus: number?, -- extra points from layout.chooseLevel on; default 0
}
export type TreeDef = {
	version: number,
	layout: Layout,
	directions: { DirectionDef },
}
-- An expanded branch (Data/Paths/Tree.expand): its rows are the same tables as in the direction's `rows`, `first` is
-- the index of its first row there.
export type Branch = {
	id: string,
	fullId: string,
	nameKey: string,
	descKey: string,
	glyph: string,
	weaponLabel: string?,
	rows: { PathRow },
	first: number,
	reference: { ReferenceBuild }?,
}
-- An expanded tree: the class's directions as PathDefs (tree = true).
export type Tree = {
	class: string,
	version: number,
	layout: Layout,
	directions: { PathDef },
}
export type RowKind = "normal" | "choice" | "capstone" | "upgrade"
export type RowDef = { level: number, need: number, kind: RowKind, twoPathExtra: boolean? }

return nil
