--!strict
-- Drzewka 2.0 (docs/zespol/drzewka/KONTRAKT.md): the shared tree engine of Logic/Paths on the test class
-- (tests/fixtures/tree.luau): every rule of §3, the migration of §5, PathView.tree (§6), and for every class in the new
-- model (Data/Paths returns a TreeDef) the budget check "at 100 not everything, the direction + its main branch fit".

local Classes = require("../src/shared/Data/Classes")
local Fixture = require("./fixtures/tree")
local GamePaths = require("../src/shared/Logic/Paths")
local PathData = require("../src/shared/Data/Paths")
local PathTree = require("../src/shared/Data/Paths/Tree")
local PathView = require("../src/shared/Logic/PathView")
local SkillData = require("../src/shared/Data/Skills")
local SkillPools = require("../src/shared/Logic/SkillPools")
local T = require("./Test")
local WarriorRules = require("../src/shared/Data/WarriorRules")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local P = GamePaths.withSource(Fixture.source)

local function char(level: number, nodes: { [string]: number }?): any
	return { class = "Warrior", level = level, path = { nodes = nodes or {}, bp = {} } }
end

local function errOf(api: any, c: any, id: string): string?
	local ok, err = api.canBuy(c, id)
	return if ok then nil else err
end

local function buy(api: any, c: any, id: string, n: number?)
	for _ = 1, n or 1 do
		local ok, err = api.canBuy(c, id)
		if not ok then
			error(`{id}: {err}`, 2)
		end
		c.path = api.buy(c, id)
	end
end

local function refund(api: any, c: any, id: string)
	local ok, err = api.canRefund(c, id)
	if not ok then
		error(`refund {id}: {err}`, 2)
	end
	c.path = api.refundOne(c, id)
end

-- The whole trunk of a direction: 9 points.
local function trunk(api: any, c: any, dir: string, skillId: string)
	buy(api, c, `{dir}_t1a`, 3)
	buy(api, c, `{dir}_t1b`, 2)
	buy(api, c, `{dir}_t2a`, 3)
	buy(api, c, `{dir}_{skillId}`)
end

-- A branch up to its keystone (rows 1-3: 3 + 3 + keystone = 9 points with cost 3).
local function toKeystone(api: any, c: any, dir: string, id: string)
	buy(api, c, `{dir}_{id}1`, 3)
	buy(api, c, `{dir}_{id}2a`, 3)
	buy(api, c, `{dir}_{id}Ks`)
end

local SHIELD = { weapon = { id = "sword1h_1" }, offhand = { id = "shield_1" } }
local TWO_HANDED = { weapon = { id = "sword2h_1" } }

T.describe("Drzewka 2.0: shape", function()
	T.it("expands a TreeDef into directions with trunk, branches and rows", function()
		local tree = P.treeOf("Warrior")
		T.expect(tree ~= nil).toBe(true)
		local guard = P.source.path("tGuard")
		T.expect(guard.tree).toBe(true)
		T.expect(#guard.trunk).toBe(3)
		T.expect(#guard.branches).toBe(3)
		T.expect(#guard.rows).toBe(3 + 3 * 4)
		T.expect(guard.branches[1].fullId).toBe("tGuard.wall")
		T.expect(guard.rows[guard.branches[2].first].branch).toBe("ward")
		-- default need scopes: trunk rows and the first branch row "trunk", the rest "branch"
		T.expect(guard.rows[4].needScope).toBe("trunk")
		T.expect(guard.rows[5].needScope).toBe("branch")
		local rows = P.rowsFor("Warrior", "tFury")
		T.expect(#rows).toBe(3 + 2 * 4)
		T.expect(rows[6].kind).toBe("keystone")
		T.expect(rows[6].branch).toBe("storm")
		T.expect(rows[6].at).toBe(3)
		T.expect(P.isTree("Warrior")).toBe(true)
		T.expect(P.isTree("Mage")).toBe(false)
	end)

	T.it("rejects broken trees", function()
		local bad = table.clone(Fixture.def :: any)
		bad.directions = { bad.directions[1] }
		T.expect(function()
			PathTree.expand("Warrior", bad)
		end).toThrow("2..4 directions")
		local noDrawback = Fixture.withLayout({})
		local guard = table.clone(noDrawback.directions[1])
		local wall = table.clone(guard.branches[1])
		local rows = table.clone(wall.rows)
		local ks = table.clone(rows[3])
		local ksNode = table.clone(ks.nodes[1])
		ksNode.drawbackKey = nil
		ks.nodes = { ksNode }
		rows[3] = ks
		wall.rows = rows
		guard.branches = { wall, guard.branches[2] }
		noDrawback.directions = { guard, noDrawback.directions[2] }
		T.expect(function()
			PathTree.expand("Warrior", noDrawback)
		end).toThrow("drawbackKey")
	end)

	T.it("old classes stay in the old model", function()
		for _, classId in Classes.order do
			if GamePaths.treeOf(classId) == nil then
				for _, path in GamePaths.pathsOf(classId) do
					T.expect(path.tree == true).toBe(false)
					T.expect(#path.rows).toBe(#PathData.ROWS)
				end
			end
		end
	end)
end)

-- One rule changed in a copy of the fixture's def (a row of a branch; path = { direction, branch, row }).
local function patchedRow(path: { number }, patch: (row: any) -> ()): any
	local def = Fixture.withLayout({})
	local dirs = table.clone(def.directions)
	local dir = table.clone(dirs[path[1]])
	local branches = table.clone(dir.branches)
	local branch = table.clone(branches[path[2]])
	local rows = table.clone(branch.rows)
	local row = table.clone(rows[path[3]])
	row.nodes = table.clone(row.nodes)
	patch(row)
	rows[path[3]] = row
	branch.rows = rows
	branches[path[2]] = branch
	dir.branches = branches
	dirs[path[1]] = dir
	def.directions = dirs
	return def
end

T.describe("Drzewka 2.0: class requests (Mage, Cleric)", function()
	T.it("a romb: kind choice, `choice = true` in any kind, a polish row with 2+ nodes", function()
		local duel = P.source.path("tDuel")
		local arena, slayer = duel.branches[2], duel.branches[1]
		T.expect(arena.rows[1].kind).toBe("normal")
		T.expect(arena.rows[1].choice).toBe(true)
		T.expect(arena.rows[4].kind).toBe("polish")
		T.expect(arena.rows[4].choice).toBe(true)
		T.expect(slayer.rows[1].choice).toBe(false)
		T.expect(P.source.path("tGuard").branches[1].rows[4].choice).toBe(false) -- a polish row of one node
		local c = char(40)
		trunk(P, c, "tDuel", "txDuel")
		buy(P, c, "tDuel_arena1")
		T.expect(errOf(P, c, "tDuel_arena1x")).toBe("paths.error.choice")
		-- the polish romb: one of the two
		local d = char(60)
		trunk(P, d, "tDuel", "txDuel")
		toKeystone(P, d, "tDuel", "slayer")
		buy(P, d, "tDuel_slayerCrown")
		T.expect(errOf(P, d, "tDuel_slayer4")).toBe("paths.error.choice")
		-- a romb of one node is a broken row
		T.expect(function()
			PathTree.expand(
				"Warrior",
				patchedRow({ 1, 1, 2 }, function(row: any)
					row.kind = "normal"
					row.choice = true
					row.nodes = { row.nodes[1] }
				end)
			)
		end).toThrow("choice with one node")
		-- choice = true on a keystone row (two keystones, one to pick) is fine
		local def = patchedRow({ 1, 2, 3 }, function(row: any)
			local other = table.clone(row.nodes[1])
			other.id = "tGuard_wardKs2"
			table.insert(row.nodes, other)
			row.choice = true
		end)
		local tree = PathTree.expand("Warrior", def)
		T.expect(tree.directions[1].branches[2].rows[3].choice).toBe(true)
	end)

	T.it("names and descriptions may repeat (only ids are unique)", function()
		local duel = P.source.path("tDuel")
		local a, b = duel.branches[1].rows[4].nodes[2], duel.branches[2].rows[4].nodes[2]
		T.expect(a.id ~= b.id).toBe(true)
		T.expect(a.nameKey).toBe(b.nameKey)
		T.expect(a.descKey).toBe(b.descKey)
		local seen: { [string]: boolean } = {}
		for _, path in P.treeOf("Warrior").directions do
			for _, row in path.rows do
				for _, n in row.nodes do
					T.expect(seen[n.id]).toBeNil()
					seen[n.id] = true
				end
			end
		end
	end)

	T.it("direction colour and role, bridgeMax are checked", function()
		T.expect(P.source.path("tGuard").color).toBe("#C8A040")
		T.expect(P.source.path("tFury").color).toBeNil()
		local bad = Fixture.withLayout({})
		local dirs = table.clone(bad.directions)
		local guard = table.clone(dirs[1])
		guard.color = "gold"
		dirs[1] = guard
		bad.directions = dirs
		T.expect(function()
			PathTree.expand("Warrior", bad)
		end).toThrow("#RRGGBB")
		T.expect(function()
			PathTree.expand("Warrior", Fixture.withLayout({ bridgeMax = -1 }))
		end).toThrow("bridgeMax")
	end)

	T.it("a skill node of a missing skill loads, may be bought and never works", function()
		T.expect(P.source.skill("txSoon")).toBeNil()
		local soon = P.findNode("tDuel_txSoon")
		T.expect(soon ~= nil).toBe(true)
		T.expect(P.skillSoon(soon)).toBe(true)
		T.expect(P.skillSoon(P.findNode("tDuel_txDuel"))).toBe(false)
		local c = char(30)
		trunk(P, c, "tDuel", "txDuel")
		buy(P, c, "tDuel_txSoon")
		local ids = {}
		for _, entry in P.activeNodes(c, {}) do
			ids[entry.node.id] = true
		end
		T.expect(ids.tDuel_txSoon).toBeNil()
		T.expect(ids.tDuel_txDuel).toBe(true)
		T.expect(table.find(P.availableSkills(c), "txSoon")).toBeNil()
		local view = PathView.with(P).tree(c)
		local row = view.directions[3].trunk[3]
		T.expect(row.nodes[2].id).toBe("tDuel_txSoon")
		T.expect(row.nodes[2].active).toBe(false)
		T.expect(row.nodes[2].inactiveKey).toBe("paths.error.skillSoon")
		T.expect(row.nodes[1].inactiveKey).toBeNil()
		for _, lang in { pl, en } do
			T.expect(type((lang :: any)["paths.error.skillSoon"])).toBe("string")
			T.expect(type((lang :: any)["paths.error.bridgeMax"])).toBe("string")
		end
	end)

	T.it("findNode and the direction lookups work in the new model", function()
		local node, path, row = P.findNode("tGuard_wall1")
		T.expect(node and node.id).toBe("tGuard_wall1")
		T.expect(path and path.id).toBe("tGuard")
		T.expect(row).toBe(P.source.path("tGuard").branches[1].first)
		T.expect((P.findNode("tGuard_nope"))).toBeNil()
		T.expect(P.source.path("tDuel").tree).toBe(true)
		-- the game data: every direction of a class in the new model is in PathData.get / byId, every node is found
		for _, classId in Classes.order do
			local tree = PathData.treeOf(classId)
			if tree then
				for _, dir in tree.directions do
					T.expect(PathData.get(dir.id)).toBe(dir)
					T.expect(PathData.byId[dir.id]).toBe(dir)
					for _, r in dir.rows do
						for _, n in r.nodes do
							local found, owner = GamePaths.findNode(n.id)
							T.expect({ n.id, found == n, owner == dir }).toEqual({ n.id, true, true })
						end
					end
				end
			end
		end
	end)

	T.it("hooks, modify, aura and luck add up through the shared functions", function()
		local c = char(40)
		trunk(P, c, "tDuel", "txDuel")
		for _, id in { "tDuel_hook", "tDuel_mod", "tDuel_aura", "tDuel_luck" } do
			buy(P, c, id, 2)
		end
		T.expect(P.passiveTotals(c, {}).hooks.damagePerEnemy).toBe(4)
		local mods = P.skillMods(c, "txDuel", {})
		T.expect(#mods).toBe(1)
		T.expect(mods[1].values.dmg).toBe(20)
		local auras = P.auras(c, {})
		T.expect(#auras).toBe(1)
		T.expect(auras[1].nodeId).toBe("tDuel_aura")
		T.expect(auras[1].category).toBe("allyAttack")
		T.expect(auras[1].stats.physAtk).toBe(6)
		T.expect(P.luck(c, {}).gold).toBe(2)
		-- trunk passives too (flat str of t1a: 3 at rank 3)
		T.expect(P.passiveTotals(c, {}).flat.str ~= nil).toBe(true)
	end)

	T.it("PathView.tree carries the keys the window draws", function()
		local c = char(30)
		trunk(P, c, "tGuard", "txBulwark")
		buy(P, c, "tFury_bridge")
		local view = PathView.with(P).tree(c)
		local guard, fury = view.directions[1], view.directions[2]
		T.expect(guard.role).toBe("tank")
		T.expect(guard.color).toBe("#C8A040")
		T.expect(fury.role).toBe("damage")
		T.expect(fury.color).toBeNil()
		local wall = guard.branches[1]
		T.expect(wall.nameKey).toBe("path.tGuard.wall.name")
		T.expect(wall.descKey).toBe("path.tGuard.wall.desc")
		T.expect(wall.glyph).toBe("*")
		T.expect(wall.weaponLabel).toBeNil()
		T.expect(view.directions[3].branches[2].weaponLabel).toBe("path.tDuel.arena.weapon")
		local t1a = guard.trunk[1].nodes[1]
		T.expect(t1a.nameKey).toBe("path.tGuard.t1a.name")
		T.expect(t1a.descKey).toBe("path.tGuard.t1a.desc")
		T.expect(t1a.glyph).toBe("*")
		T.expect(t1a.bridge).toBeNil()
		T.expect(t1a.canRefund).toBe(true)
		T.expect(t1a.refundKey).toBeNil()
		local bridge = fury.branches[1].rows[1].nodes[3]
		T.expect(bridge.id).toBe("tFury_bridge")
		T.expect(bridge.bridge and bridge.bridge["for"][1]).toBe("tGuard")
		T.expect(bridge.rank).toBe(1)
		T.expect(bridge.canRefund).toBe(true)
		local duelBridge = view.directions[3].branches[1].rows[1].nodes[3]
		T.expect(duelBridge.id).toBe("tDuel_bridge")
		T.expect(duelBridge.reasonKey).toBe("paths.error.bridgeMax")
	end)
end)

T.describe("Drzewka 2.0: direction (§3.1, §3.2, §3.6)", function()
	T.it("nothing before chooseLevel", function()
		T.expect(errOf(P, char(9), "tGuard_t1a")).toBe("paths.error.chooseLevel")
	end)

	T.it("the first trunk point picks the direction; mainOf = state.dir", function()
		local c = char(10)
		T.expect(P.mainOf(c)).toBeNil()
		buy(P, c, "tFury_t1a")
		T.expect(c.path.dir).toBe("tFury")
		T.expect(P.mainOf(c)).toBe("tFury")
		T.expect(P.branchOf(c)).toBeNil()
	end)

	T.it("row level, need, choice and maxRank", function()
		local c = char(15)
		buy(P, c, "tGuard_t1a")
		T.expect(errOf(P, c, "tGuard_t2a")).toBe("paths.error.need")
		buy(P, c, "tGuard_t1a")
		buy(P, c, "tGuard_t2a")
		T.expect(errOf(P, c, "tGuard_t2b")).toBe("paths.error.choice")
		T.expect(errOf(P, c, "tGuard_txBulwark")).toBe("paths.error.level")
		buy(P, c, "tGuard_t1a")
		T.expect(errOf(P, c, "tGuard_t1a")).toBe("paths.error.maxRank")
	end)

	T.it("branches of another direction never", function()
		local c = char(40)
		trunk(P, c, "tGuard", "txBulwark")
		T.expect(errOf(P, c, "tFury_storm1")).toBe("paths.error.otherDirection")
	end)
end)

T.describe("Drzewka 2.0: touch (§3.2)", function()
	T.it("rows 1..touch.rows of one other direction", function()
		local c = char(30)
		trunk(P, c, "tGuard", "txBulwark")
		buy(P, c, "tFury_t1a", 2)
		T.expect(c.path.touch).toBe("tFury")
		T.expect(P.touchOf(c)).toBe("tFury")
		T.expect(P.mainOf(c)).toBe("tGuard")
		buy(P, c, "tFury_t2b")
		T.expect(errOf(P, c, "tFury_txFrenzy")).toBe("paths.error.touchRows")
		T.expect(errOf(P, c, "tDuel_t1a")).toBe("paths.error.touchUsed")
	end)

	T.it("no touch without layout.touch", function()
		local api = GamePaths.withSource(Fixture.sourceWith({ touch = false }))
		local c = char(20)
		buy(api, c, "tGuard_t1a")
		T.expect(errOf(api, c, "tFury_t1a")).toBe("paths.error.otherDirection")
	end)

	T.it("Cleric-like touch (fromRow 2, maxPoints 4): rows 15 / 20 need 0 / 2", function()
		local api = GamePaths.withSource(Fixture.sourceWith({ touch = { rows = 2, fromRow = 2, maxPoints = 4 } }))
		local c = char(20)
		buy(api, c, "tGuard_t1a")
		T.expect(errOf(api, c, "tFury_t1a")).toBe("paths.error.touchRows") -- row 10 is not a touch row
		buy(api, c, "tFury_t2a") -- row 15: need 0 (2 - 2)
		T.expect(errOf(api, c, "tFury_txFrenzy")).toBe("paths.error.need") -- row 20: need 2 (4 - 2), have 1
		buy(api, c, "tFury_t2a")
		buy(api, c, "tFury_txFrenzy")
		buy(api, c, "tFury_t2a") -- 4 points
		T.expect(api.partPoints(c.path.nodes, api.source.path("tFury"), nil)).toBe(4)
		T.expect(c.path.touch).toBe("tFury")
		T.expect(errOf(api, c, "tFury_t2a")).toBe("paths.error.maxRank")
		local d = char(20)
		buy(api, d, "tGuard_t1a")
		buy(api, d, "tFury_t2a", 3)
		buy(api, d, "tFury_txFrenzy")
		T.expect(errOf(api, d, "tDuel_t2a")).toBe("paths.error.touchUsed")
		-- maxPoints counts the touch's points
		local small = GamePaths.withSource(Fixture.sourceWith({ touch = { rows = 2, fromRow = 2, maxPoints = 2 } }))
		local e = char(20)
		buy(small, e, "tGuard_t1a")
		buy(small, e, "tFury_t2a", 2)
		T.expect(errOf(small, e, "tFury_txFrenzy")).toBe("paths.error.touchRows")
		-- the window shows the touch's need (from row fromRow) for another direction's trunk
		local view = PathView.with(api).tree(c)
		local fury = view.directions[2]
		T.expect(fury.state).toBe("touch")
		T.expect(fury.trunk[2].need).toBe(0)
		T.expect(fury.trunk[3].need).toBe(2)
		T.expect(view.directions[1].trunk[2].need).toBe(2) -- the own trunk keeps its need
	end)

	T.it("fromRow and maxPoints", function()
		local api = GamePaths.withSource(Fixture.sourceWith({ touch = { rows = 1, fromRow = 2, maxPoints = 2 } }))
		local c = char(20)
		buy(api, c, "tGuard_t1a")
		T.expect(errOf(api, c, "tFury_t1a")).toBe("paths.error.touchRows")
		-- row 2 is the touch's first row: its need counts from there (0)
		buy(api, c, "tFury_t2a", 2)
		T.expect(errOf(api, c, "tFury_t2a")).toBe("paths.error.touchRows")
	end)
end)

T.describe("Drzewka 2.0: branches (§3.3, §3.4)", function()
	T.it("the first branch point makes the main branch; one side branch, its first rows only", function()
		local c = char(50)
		trunk(P, c, "tGuard", "txBulwark")
		buy(P, c, "tGuard_ward1")
		T.expect(c.path.branch).toBe("ward")
		T.expect(P.branchOf(c)).toBe("ward")
		buy(P, c, "tGuard_wall1", 3)
		buy(P, c, "tGuard_wall2a")
		T.expect(c.path.branch).toBe("ward")
		T.expect(errOf(P, c, "tGuard_banner1")).toBe("paths.error.sideMax")
		buy(P, c, "tGuard_wall2a", 2)
		buy(P, c, "tGuard_wall1x", 2)
		T.expect(errOf(P, c, "tGuard_wallKs")).toBe("paths.error.keystoneOnlyMain")
		T.expect(errOf(P, c, "tGuard_ward2a")).toBe("paths.error.need")
	end)

	T.it("side.maxRows", function()
		local api = GamePaths.withSource(Fixture.sourceWith({ side = { max = 1, maxRows = 1 } }))
		local c = char(40)
		trunk(api, c, "tGuard", "txBulwark")
		buy(api, c, "tGuard_ward1")
		buy(api, c, "tGuard_wall1", 3)
		T.expect(errOf(api, c, "tGuard_wall2a")).toBe("paths.error.sideRows")
	end)

	T.it("keystone in the main branch, at most keystoneMax; polish only with it", function()
		local c = char(60)
		trunk(P, c, "tGuard", "txBulwark")
		buy(P, c, "tGuard_wall1", 3)
		buy(P, c, "tGuard_wall2a", 3)
		T.expect(errOf(P, c, "tGuard_wall4")).toBe("paths.error.polishNeedsKeystone")
		buy(P, c, "tGuard_wallKs")
		buy(P, c, "tGuard_wall4")
		T.expect(P.capstoneOf(c)).toBe("tGuard")
		local none = GamePaths.withSource(Fixture.sourceWith({ keystoneMax = 0 }))
		local d = char(60)
		trunk(none, d, "tGuard", "txBulwark")
		buy(none, d, "tGuard_wall1", 3)
		buy(none, d, "tGuard_wall2a", 3)
		T.expect(errOf(none, d, "tGuard_wallKs")).toBe("skills.error.capstoneTaken")
	end)

	T.it("explicit pick: ChooseBranch first, then the main branch is fixed while it has points", function()
		local api = GamePaths.withSource(Fixture.sourceWith({ branchPick = "explicit" }))
		local c = char(40)
		trunk(api, c, "tGuard", "txBulwark")
		T.expect(errOf(api, c, "tGuard_wall1")).toBe("paths.error.branchMain")
		local ok, err, state = api.chooseBranch(c, "tFury", "storm")
		T.expect(ok).toBe(false)
		T.expect(err).toBe("paths.error.otherDirection")
		ok, err, state = api.chooseBranch(c, "tGuard", "ward")
		T.expect(ok).toBe(true)
		c.path = state
		T.expect(api.branchOf(c)).toBe("ward")
		-- no points yet: the pick may change
		ok, err, state = api.chooseBranch(c, "tGuard", "wall")
		T.expect(ok).toBe(true)
		c.path = state
		buy(api, c, "tGuard_wall1")
		buy(api, c, "tGuard_ward1") -- a side branch
		ok, err = api.chooseBranch(c, "tGuard", "ward")
		T.expect(err).toBe("paths.error.branchMain")
		T.expect(select(2, P.chooseBranch(c, "tGuard", "wall"))).toBe("error.badRequest") -- firstPoint class
	end)
end)

T.describe("Drzewka 2.0: cost, points, bridge (§1.1, §2)", function()
	T.it("a rank costs `cost` points", function()
		local c = char(60)
		trunk(P, c, "tGuard", "txBulwark")
		toKeystone(P, c, "tGuard", "wall")
		T.expect(P.spent(c)).toBe(9 + 3 + 3 + 3)
		buy(P, c, "tGuard_wall4", 4) -- 12 points: 30 - 18 = 12 free
		T.expect(P.free(c)).toBe(0)
		T.expect(errOf(P, c, "tGuard_wall4")).toBe("paths.error.points")
	end)

	T.it("points from layout.pointsEvery / pointsBonus", function()
		local api = GamePaths.withSource(Fixture.sourceWith({ pointsEvery = 5, pointsBonus = 4 }))
		T.expect(api.pointsFor("Warrior", 50)).toBe(14)
		T.expect(api.pointsFor("Warrior", 9)).toBe(1)
		T.expect(api.free(char(20))).toBe(8)
		T.expect(P.pointsFor("Warrior", 100)).toBe(50)
		T.expect(P.pointsFor("Mage", 100)).toBe(GamePaths.pointsAt(100))
	end)

	T.it("a bridge: open to the listed directions, no touch for them, closed to others", function()
		local c = char(30)
		trunk(P, c, "tGuard", "txBulwark")
		buy(P, c, "tFury_bridge")
		T.expect(c.path.touch).toBeNil()
		buy(P, c, "tDuel_t1a") -- the touch is still free
		T.expect(c.path.touch).toBe("tDuel")
		local d = char(30)
		trunk(P, d, "tDuel", "txDuel")
		T.expect(errOf(P, d, "tFury_bridge")).toBe("paths.error.bridgeOnly")
		-- the owner of the bridge's direction never buys it
		local e = char(30)
		trunk(P, e, "tFury", "txFrenzy")
		T.expect(errOf(P, e, "tFury_bridge")).toBe("paths.error.bridgeOnly")
	end)

	T.it("layout.bridgeMax (default 1) bridges per character", function()
		local c = char(30)
		trunk(P, c, "tGuard", "txBulwark")
		buy(P, c, "tFury_bridge")
		T.expect(errOf(P, c, "tDuel_bridge")).toBe("paths.error.bridgeMax")
		-- a second bridge (an admin map) does not stay
		local both = P.clampToLevel(
			char(30, { tGuard_t1a = 3, tGuard_t1b = 2, tGuard_t2a = 3, tFury_bridge = 1, tDuel_bridge = 1 }),
			30
		)
		T.expect(both.nodes.tFury_bridge).toBe(1)
		T.expect(both.nodes.tDuel_bridge).toBeNil()
		T.expect(both.dir).toBe("tGuard") -- bridges never make the direction
		local two = GamePaths.withSource(Fixture.sourceWith({ bridgeMax = 2 }))
		local d = char(30)
		trunk(two, d, "tGuard", "txBulwark")
		buy(two, d, "tFury_bridge")
		buy(two, d, "tDuel_bridge")
		local none = GamePaths.withSource(Fixture.sourceWith({ bridgeMax = 0 }))
		local e = char(30)
		trunk(none, e, "tGuard", "txBulwark")
		T.expect(errOf(none, e, "tFury_bridge")).toBe("paths.error.bridgeMax")
	end)
end)

T.describe("Drzewka 2.0: effects (§3.7)", function()
	T.it("weapon variants replace the node's fields", function()
		local c = char(30)
		trunk(P, c, "tGuard", "txBulwark")
		buy(P, c, "tGuard_block", 2)
		local plain = P.passiveTotals(c, {})
		T.expect(plain.hooks.blockPct).toBe(10)
		local shield = P.passiveTotals(c, P.weaponTypesOf(SHIELD))
		T.expect(shield.hooks.blockPct).toBe(20)
		local two = P.passiveTotals(c, P.weaponTypesOf(TWO_HANDED))
		T.expect(two.hooks.parry).toBe(10)
		T.expect(two.hooks.blockPct).toBeNil()
	end)

	T.it("an element requirement (Mage weapons)", function()
		T.expect(P.weaponOk({ element = { "frost" } }, { main = "wand", element = "fire" })).toBe(false)
		T.expect(P.weaponOk({ element = { "fire" } }, { main = "wand", element = "fire" })).toBe(true)
	end)

	T.it("a keystone's disables switch nodes and skills off", function()
		local c = char(60)
		trunk(P, c, "tGuard", "txBulwark")
		c.equipment = { weapon = { id = "sword1h_1" } }
		c.ranks = { onehand = { charge = 1 } }
		T.expect(P.skillUsable(c, "charge", P.weaponTypesOf(c.equipment))).toBe(true)
		toKeystone(P, c, "tGuard", "wall")
		local weapons = P.weaponTypesOf(c.equipment)
		local ids = {}
		for _, entry in P.activeNodes(c, weapons) do
			ids[entry.node.id] = true
		end
		T.expect(ids.tGuard_wallKs).toBe(true)
		T.expect(ids.tGuard_t1b).toBeNil()
		T.expect(ids.tGuard_t1a).toBe(true)
		local ok, err = P.skillUsable(c, "charge", weapons)
		T.expect(ok).toBe(false)
		T.expect(err).toBe("cast.error.disabledByKeystone")
		T.expect(P.disabledOf(c, weapons).skills.charge).toBe(true)
		T.expect(P.nodeScale(c, "tGuard", 1, P.findNode("tGuard_t1a"))).toBe(1)
	end)
end)

T.describe("Drzewka 2.0: refunds and cleaning (§3.5, §4)", function()
	T.it("refunds keep the rules; the last trunk point clears dir", function()
		local c = char(30)
		buy(P, c, "tGuard_t1a", 2)
		buy(P, c, "tGuard_t2a")
		T.expect((P.canRefund(c, "tGuard_t1a"))).toBe(false)
		refund(P, c, "tGuard_t2a")
		refund(P, c, "tGuard_t1a")
		refund(P, c, "tGuard_t1a")
		T.expect(c.path.dir).toBeNil()
		buy(P, c, "tDuel_t1a")
		T.expect(c.path.dir).toBe("tDuel")
	end)

	T.it("the last trunk point stays while a touch hangs on it", function()
		local c = char(30)
		buy(P, c, "tGuard_t1a")
		buy(P, c, "tFury_t1a")
		local ok, err = P.canRefund(c, "tGuard_t1a")
		T.expect(ok).toBe(false)
		T.expect(err).toBe("paths.error.needAbove")
		refund(P, c, "tFury_t1a")
		T.expect(c.path.touch).toBeNil()
	end)

	T.it("the last main-branch point clears branch; a side branch within its limits stays", function()
		local c = char(40)
		trunk(P, c, "tGuard", "txBulwark")
		buy(P, c, "tGuard_wall1")
		buy(P, c, "tGuard_ward1")
		refund(P, c, "tGuard_wall1")
		T.expect(c.path.branch).toBeNil()
		T.expect(c.path.dir).toBe("tGuard")
		-- the next branch point picks the main branch again
		buy(P, c, "tGuard_ward1")
		T.expect(c.path.branch).toBe("ward")
	end)

	T.it("a branch row's need (branch scope) blocks the refund below it", function()
		local c = char(40)
		trunk(P, c, "tGuard", "txBulwark")
		buy(P, c, "tGuard_wall1", 2)
		buy(P, c, "tGuard_wall2a")
		buy(P, c, "tGuard_ward1")
		local ok, err = P.canRefund(c, "tGuard_wall1")
		T.expect(ok).toBe(false)
		T.expect(err).toBe("paths.error.needAbove")
		-- the trunk under the branches (trunk scope of their first row)
		T.expect((P.canRefund(c, "tGuard_txBulwark"))).toBe(true)
		T.expect((P.canRefund(c, "tGuard_t2a"))).toBe(true)
		refund(P, c, "tGuard_t2a")
		refund(P, c, "tGuard_t2a")
		refund(P, c, "tGuard_t2a")
		T.expect((P.canRefund(c, "tGuard_t1b"))).toBe(false)
	end)

	T.it("a full refund clears dir, branch and touch", function()
		local c = char(40)
		trunk(P, c, "tGuard", "txBulwark")
		buy(P, c, "tGuard_wall1")
		buy(P, c, "tFury_t1a")
		local state = P.refund(c, nil)
		T.expect(next(state.nodes)).toBeNil()
		T.expect(state.dir).toBeNil()
		T.expect(state.branch).toBeNil()
		T.expect(state.touch).toBeNil()
		T.expect(P.withNodes(c, {}).dir).toBeNil()
	end)

	T.it("clampToLevel / cleanSet rebuild the state fields and drop what breaks the rules", function()
		-- no stored fields (an admin map): derived from the nodes
		local c = char(40, {
			tGuard_t1a = 3,
			tGuard_t1b = 2,
			tGuard_t2a = 3,
			tGuard_txBulwark = 1,
			tGuard_ward1 = 3,
			tGuard_ward2a = 1,
			tGuard_wall1 = 1,
			tGuard_banner1 = 1,
			tFury_t1a = 1,
			tDuel_t1a = 1,
			tFury_storm1 = 1,
		})
		local state = P.clampToLevel(c, 40)
		T.expect(state.dir).toBe("tGuard")
		T.expect(state.branch).toBe("ward")
		T.expect(state.touch).toBe("tFury")
		T.expect(state.nodes.tGuard_ward2a).toBe(1)
		T.expect(state.nodes.tGuard_wall1).toBe(1)
		T.expect(state.nodes.tGuard_banner1).toBeNil() -- a second side branch
		T.expect(state.nodes.tDuel_t1a).toBeNil() -- a second touch
		T.expect(state.nodes.tFury_storm1).toBeNil() -- another direction's branch
		T.expect(state.nodes.tFury_t1a).toBe(1)
		-- level down: rows above it go, then what needed them
		local down = P.clampToLevel(c, 20)
		T.expect(down.nodes.tGuard_ward1).toBeNil()
		T.expect(down.branch).toBeNil()
		T.expect(down.nodes.tGuard_txBulwark).toBe(1)
		-- points above the level go from the top, other directions first
		local low = P.clampToLevel(char(10, { tGuard_t1a = 3, tGuard_t1b = 2, tFury_t1a = 1 }), 10)
		T.expect(P.spent({ class = "Warrior", level = 10, path = low })).toBe(5)
		T.expect(low.nodes.tFury_t1a).toBeNil()
		local clean = P.cleanSet(c, { path = c.path, stats = {}, statPoints = 0 }, 40)
		T.expect(clean.path.dir).toBe("tGuard")
		T.expect(clean.path.nodes.tDuel_t1a).toBeNil()
		local swapped = P.cloneSet({ path = state }, "Warrior", 40)
		T.expect(swapped.path.branch).toBe("ward")
	end)
end)

T.describe("Drzewka 2.0: migration (§5)", function()
	T.it("a new tree version refunds every node of both sets and gives a free reset", function()
		local c = char(40, { tGuard_t1a = 3 })
		c.path.bp = { ["txBulwark:5"] = "b" }
		c.buildOther = { path = { nodes = { tFury_t1a = 1 }, bp = {} }, stats = {}, statPoints = 0 }
		local m = P.migrateTree(c)
		T.expect(m ~= nil).toBe(true)
		T.expect(next(m.path.nodes)).toBeNil()
		T.expect(m.path.bp["txBulwark:5"]).toBe("b")
		T.expect(next(m.other.path.nodes)).toBeNil()
		T.expect(m.other.respecFree).toBe(true)
		T.expect(m.versions.Warrior).toBe(1)
		T.expect(m.respec).toBe(true)
		c.treeVersion = m.versions
		T.expect(P.migrateTree(c)).toBeNil()
	end)

	T.it("without nodes only the version is written", function()
		local m = P.migrateTree(char(5))
		T.expect(m.respec).toBe(false)
		T.expect(m.versions.Warrior).toBe(1)
		-- every game class is on a tree since the Mage 2.0: an old class of the fixture source writes nothing
		T.expect(P.migrateTree({ class = "Cleric", level = 5, path = { nodes = {}, bp = {} } })).toBeNil()
	end)
end)

T.describe("Drzewka 2.0: PathView.tree (§6)", function()
	T.it("directions, branches and node states", function()
		local View = PathView.with(P)
		local c = char(40)
		local before = View.tree(c)
		T.expect(before.dir).toBeNil()
		T.expect(before.directions[1].state).toBe("open")
		trunk(P, c, "tGuard", "txBulwark")
		buy(P, c, "tGuard_wall1")
		buy(P, c, "tFury_t1a")
		local view = View.tree(c)
		T.expect(view.dir).toBe("tGuard")
		T.expect(view.branch).toBe("wall")
		T.expect(view.touch).toBe("tFury")
		T.expect(view.spent).toBe(11)
		T.expect(view.free).toBe(20 - 11)
		local guard, fury, duel = view.directions[1], view.directions[2], view.directions[3]
		T.expect(guard.state).toBe("main")
		T.expect(fury.state).toBe("touch")
		T.expect(duel.state).toBe("locked")
		T.expect(duel.reasonKey).toBe("paths.error.touchUsed")
		T.expect(guard.branches[1].state).toBe("main")
		T.expect(guard.branches[2].state).toBe("open")
		T.expect(fury.branches[1].state).toBe("locked")
		local wall1 = guard.branches[1].rows[1].nodes[1]
		T.expect(wall1.id).toBe("tGuard_wall1")
		T.expect(wall1.rank).toBe(1)
		T.expect(wall1.can).toBe(true)
		local ks = guard.branches[1].rows[3].nodes[1]
		T.expect(ks.kind).toBe("keystone")
		T.expect(ks.cost).toBe(3)
		T.expect(ks.drawbackKey).toBe("path.tGuard.wallKs.drawback")
		T.expect(ks.can).toBe(false)
		T.expect(ks.reasonKey).toBe("paths.error.level")
		T.expect(guard.trunk[2].nodes[2].reasonKey).toBe("paths.error.choice")
		-- an old class (of the fixture source; every game class is on a tree since the Mage 2.0) has no tree view
		T.expect(View.tree({ class = "Cleric", level = 40, path = { nodes = {}, bp = {} } })).toBeNil()
	end)

	T.it("a bought node without its weapon is inactive with a reason", function()
		local View = PathView.with(P)
		local c = char(30)
		c.equipment = TWO_HANDED
		trunk(P, c, "tGuard", "txBulwark")
		buy(P, c, "tGuard_wall1")
		local view = View.tree(c)
		local t1a = view.directions[1].trunk[1].nodes[1]
		T.expect(t1a.active).toBe(true)
		T.expect(t1a.inactiveKey).toBeNil()
	end)
end)

-- Every class in the new model: at 100 the legal maximum (trunk, main branch, side branches' first rows, a touch)
-- is more than the points, but a direction with any one main branch fits.
-- A row's most points; a romb counts its dearest node; bridge nodes never count (their owner cannot buy them).
local function rowCost(row: any): number
	local total, best = 0, 0
	for _, node in row.nodes do
		if node.bridge == nil then
			local cost = node.maxRank * (node.cost or 1)
			total += cost
			best = math.max(best, cost)
		end
	end
	return if row.choice then best else total
end

-- The dearest `max` bridges open to `dirId` (layout.bridgeMax, default 1).
local function bridgeCost(tree: any, dirId: string): number
	local costs: { number } = {}
	for _, path in tree.directions do
		for _, row in path.rows do
			for _, node in row.nodes do
				if node.bridge and table.find(node.bridge["for"], dirId) then
					table.insert(costs, node.maxRank * (node.cost or 1))
				end
			end
		end
	end
	table.sort(costs, function(a: number, b: number): boolean
		return a > b
	end)
	local total = 0
	for i = 1, math.min(#costs, tree.layout.bridgeMax or 1) do
		total += costs[i]
	end
	return total
end

local function budgetProblems(api: any, classId: string): { string }
	local problems: { string } = {}
	local tree = api.treeOf(classId)
	local layout = tree.layout
	local points = api.pointsFor(classId, 100)
	local legal = 0
	for _, path in tree.directions do
		local trunkCost = 0
		for _, row in path.trunk do
			trunkCost += rowCost(row)
		end
		local full: { [string]: number } = {}
		local side: { [string]: number } = {}
		for _, branch in path.branches do
			full[branch.id], side[branch.id] = 0, 0
			for _, row in branch.rows do
				full[branch.id] += rowCost(row)
				if
					row.kind ~= "keystone"
					and row.kind ~= "polish"
					and (layout.side.maxRows == nil or row.index <= layout.side.maxRows)
				then
					side[branch.id] += rowCost(row)
				end
			end
			if trunkCost + full[branch.id] > points then
				table.insert(
					problems,
					`{classId}: {path.id} + {branch.id} costs {trunkCost + full[branch.id]} > {points} at 100`
				)
			end
		end
		local touch = 0
		if layout.touch then
			local from = layout.touch.fromRow or 1
			for _, other in tree.directions do
				if other.id ~= path.id then
					local cost = 0
					for i = from, math.min(#other.trunk, from + layout.touch.rows - 1) do
						cost += rowCost(other.trunk[i])
					end
					touch = math.max(touch, math.min(cost, layout.touch.maxPoints or math.huge))
				end
			end
		end
		for _, main in path.branches do
			local sides: { number } = {}
			for _, other in path.branches do
				if other.id ~= main.id then
					table.insert(sides, side[other.id])
				end
			end
			table.sort(sides, function(a: number, b: number): boolean
				return a > b
			end)
			local total = trunkCost + full[main.id] + touch + bridgeCost(tree, path.id)
			for i = 1, math.min(layout.side.max, #sides) do
				total += sides[i]
			end
			legal = math.max(legal, total)
		end
	end
	if legal <= points then
		table.insert(problems, `{classId}: everything legal ({legal}) fits in {points} points at 100`)
	end
	return problems
end

T.describe("Drzewka 2.0: budget at 100 (§7)", function()
	T.it("the fixture", function()
		T.expect(budgetProblems(P, "Warrior")).toEqual({})
	end)

	T.it("every class in the new model", function()
		local problems: { string } = {}
		for _, classId in Classes.order do
			if GamePaths.treeOf(classId) then
				for _, problem in budgetProblems(GamePaths, classId) do
					table.insert(problems, problem)
				end
				T.expect(PathData.treeOf(classId) ~= nil).toBe(true)
			end
		end
		T.expect(problems).toEqual({})
	end)
end)

-- The Warrior on the new model (variant A, art/zespol/drzewka/wojownik/WPISY.md and HAKI.md); replaces S75's tests.
T.describe("Drzewka 2.0: the Warrior, variant A", function()
	local function warrior(level: number, nodes: { [string]: number }?): any
		return {
			class = "Warrior",
			level = level,
			path = { nodes = nodes or {}, bp = {} },
			treeVersion = { Warrior = (GamePaths.treeOf("Warrior") :: any).version },
		}
	end

	local function nodeOf(id: string): any
		return GamePaths.findNode(id) :: any
	end

	T.it("three directions, trunks of 5 rows, 102 nodes, the skill rows", function()
		local tree = GamePaths.treeOf("Warrior") :: any
		T.expect(tree.version).toBe(1)
		local ids, nodes, skills = {}, 0, {}
		for _, dir in tree.directions do
			table.insert(ids, dir.id)
			local path = PathData.get(dir.id) :: any
			T.expect(#path.trunk).toBe(5)
			for _, row in path.rows do
				for _, n in row.nodes do
					nodes += 1
					if n.kind == "skill" then
						local def = SkillData.get(n.skill) :: any
						T.expect({ n.id, row.kind, def.path, def.unlock }).toEqual({ n.id, "skill", dir.id, row.level })
						table.insert(skills, n.id)
					end
				end
			end
		end
		T.expect(ids).toEqual({ "guardian", "berserker", "champion" })
		T.expect(nodes).toBe(102)
		table.sort(skills)
		T.expect(skills)
			.toEqual({ "berserker_carnage", "champion_duel", "guardian_advanceOrder", "guardian_lastBastion" })
	end)

	T.it("Block and Parry: a shield blocks, a two-handed weapon parries, a bare one-hander does nothing", function()
		local c = warrior(60)
		for _ = 1, 5 do
			c.path = GamePaths.buy(c, "guardian_frontline")
		end
		c.path = GamePaths.buy(c, "guardian_menace")
		c.path = GamePaths.buy(c, "guardian_menace")
		c.path = GamePaths.buy(c, "guardian_menace")
		c.path = GamePaths.buy(c, "guardian_vow")
		c.path = GamePaths.buy(c, "guardian_lastBastion")
		c.path = GamePaths.buy(c, "guardian_grit")
		T.expect(GamePaths.canBuy(c, "guardian_block")).toBe(true)
		c.path = GamePaths.buy(c, "guardian_block")
		local shield = GamePaths.passiveTotals(c, { main = "sword1h", offhand = "shield" })
		T.expect({ shield.hooks.block ~= nil, shield.hooks.parry }).toEqual({ true, nil })
		local two = GamePaths.passiveTotals(c, { main = "hammer2h" })
		T.expect({ two.hooks.block, two.hooks.parry ~= nil }).toEqual({ nil, true })
		local bare = GamePaths.passiveTotals(c, { main = "sword1h" })
		T.expect({ bare.hooks.block, bare.hooks.parry }).toEqual({ nil, nil })
	end)

	T.it("reference builds: legal, 50 points, the Berserker's Fury the only damage reference", function()
		local references, count = {}, 0
		for _, path in GamePaths.pathsOf("Warrior") do
			for _, build in path.reference do
				count += 1
				if build.damageReference then
					table.insert(references, `{path.id}:{build.id}`)
				end
				local c = warrior(100)
				for _, entry in build.nodes do
					for _ = 1, entry[2] do
						local ok, err = GamePaths.canBuy(c, entry[1])
						T.expect({ build.id, entry[1], ok, err }).toEqual({ build.id, entry[1], true, nil })
						if ok then
							c.path = GamePaths.buy(c, entry[1])
						end
					end
				end
				T.expect({ build.id, GamePaths.spent(c) }).toEqual({ build.id, GamePaths.pointsFor("Warrior", 100) })
				T.expect({ build.id, GamePaths.mainOf(c) }).toEqual({ build.id, path.id })
				for key, option in build.bp or {} do
					local skillId, at = string.match(key, "^(.+):(%d+)$")
					local def = SkillData.get(skillId or "") :: any
					local fine = (at == "5" or at == "10") and def ~= nil and (option == "a" or option == "b")
					T.expect({ build.id, key, fine }).toEqual({ build.id, key, true })
				end
			end
		end
		T.expect(count).toBe(8)
		T.expect(references).toEqual({ "berserker:fury" })
	end)

	T.it("the Champion's Duel works with its trunk's skill node", function()
		local c = warrior(30)
		c.equipment = { weapon = { id = "sword2h_1" } }
		c.ranks = {}
		for _, pool in SkillPools.ids("Warrior") do
			c.ranks[pool] = { duel = 1 }
		end
		local weapons = GamePaths.weaponTypesOf(c.equipment)
		T.expect((GamePaths.skillUsable(c, "duel", weapons))).toBe(false)
		for _, step in { "champion_faceToFace", "champion_faceToFace", "champion_executioner", "champion_executioner" } do
			c.path = GamePaths.buy(c, step)
		end
		c.path = GamePaths.buy(c, "champion_quickFeet")
		c.path = GamePaths.buy(c, "champion_executioner")
		c.path = GamePaths.buy(c, "champion_duel")
		T.expect(GamePaths.mainOf(c)).toBe("champion")
		T.expect({ GamePaths.skillUsable(c, "duel", weapons) }).toEqual({ true, nil })
		local guardian = warrior(30)
		guardian.ranks = c.ranks
		guardian.equipment = c.equipment
		T.expect((GamePaths.skillUsable(guardian, "duel", weapons))).toBe(false)
	end)

	T.it("a `soon` node can be bought but gives nothing; the window says Coming soon", function()
		-- the first `soon` node in the first three trunk rows of a direction (the hooks agents take them off one by
		-- one, BRAKI-HAKOW.md); without one only the texts are checked
		local found: any = nil
		for _, dir in (GamePaths.treeOf("Warrior") :: any).directions do
			local path = PathData.get(dir.id) :: any
			for i = 1, 3 do
				for _, n in path.trunk[i].nodes do
					if n.soon and not found then
						found = { dir = path, row = i, node = n }
					end
				end
			end
		end
		T.expect({ pl["paths.error.soon"], en["paths.error.soon"] }).toEqual({ "Wkrótce", "Coming soon" })
		if not found then
			return
		end
		local c = warrior(30)
		-- fill the rows below with the first node of each (the need of row 3 is 4 points in the trunk)
		for i = 1, found.row - 1 do
			local filler = found.dir.trunk[i].nodes[1]
			for _ = 1, 2 do
				c.path = GamePaths.buy(c, filler.id)
			end
		end
		c.path = GamePaths.buy(c, found.node.id)
		T.expect(c.path.nodes[found.node.id]).toBe(1)
		local weapons = { main = "axe2h" }
		local ids = {}
		for _, entry in GamePaths.activeNodes(c, weapons) do
			ids[entry.node.id] = true
		end
		T.expect({ ids[found.dir.trunk[1].nodes[1].id], ids[found.node.id] }).toEqual({ true, nil })
		local hooks = GamePaths.passiveTotals(c, weapons).hooks
		for hookId in (found.node.passive and found.node.passive.hooks) or {} do
			T.expect({ hookId, hooks[hookId] }).toEqual({ hookId, nil })
		end
		local view = PathView.tree(c, weapons) :: any
		local seen: any = nil
		for _, dir in view.directions do
			for _, row in dir.trunk do
				for _, n in row.nodes do
					if n.id == found.node.id then
						seen = n
					end
				end
			end
		end
		T.expect({ seen.active, seen.inactiveKey }).toEqual({ false, "paths.error.soon" })
	end)

	T.it("the drawbacks' and Outpour's numbers come from Data/WarriorRules", function()
		local oath = nodeOf("guardian_oathKeeper").values
		T.expect({ oath.wardTaken, oath.wardLoss }).toEqual({ WarriorRules.ward.takenPct, WarriorRules.ward.lossPct })
		local arena = nodeOf("champion_arenaLaw").values
		T.expect({ arena.arenaPenalty, arena.arenaRadius, arena.arenaCrowd }).toEqual({
			WarriorRules.soloArena.penalty,
			WarriorRules.soloArena.radius,
			WarriorRules.soloArena.crowd,
		})
		local exposed = nodeOf("champion_exposed").values
		T.expect(exposed.exposedTime).toBe(WarriorRules.exposed.duration)
		-- Outpour (bleedBurst) is a stack threshold the bleeds reach (WarriorService.burst), 3-5
		local outpour = nodeOf("berserker_outpour").values.outpour
		T.expect(outpour >= 3 and outpour <= WarriorRules.bleedStacks.max).toBe(true)
		-- Blood Call: the Fury cap without Rage is furyAny, its "+1 -> +3 with Rage" furyMax
		local call = nodeOf("berserker_bloodCall").passive.hooks
		T.expect({ call.furyAny, call.furyMax, call.furyDamage })
			.toEqual({ "bloodCallAny", "bloodCall", "bloodCallDmg" })
	end)

	T.it("migration: a saved Warrior with the old nodes gets every point back and keeps no old node", function()
		local old = {
			guardian_shieldMastery = 3,
			guardian_stalwart = 3,
			guardian_lastBastion2 = 2,
			berserker_fury = 1,
			berserker_frenzy = 3,
			standard_fervor = 3,
			standard_command = 3,
			standard_advanceOrder = 1,
		}
		local c: any = {
			class = "Warrior",
			level = 60,
			path = { nodes = table.clone(old), bp = { ["battleCry:5"] = "b" } },
			buildOther = {
				path = { nodes = { guardian_veteran = 3, standard_march = 2 }, bp = {} },
				stats = {},
				statPoints = 0,
			},
		}
		local m = GamePaths.migrateTree(c) :: any
		T.expect(m ~= nil).toBe(true)
		T.expect(m.respec).toBe(true)
		T.expect(m.versions.Warrior).toBe((GamePaths.treeOf("Warrior") :: any).version)
		T.expect(next(m.path.nodes)).toBeNil()
		T.expect(next(m.other.path.nodes)).toBeNil()
		T.expect(m.other.respecFree).toBe(true)
		T.expect(m.path.bp["battleCry:5"]).toBe("b")
		c.path = m.path
		c.buildOther = m.other
		c.treeVersion = m.versions
		T.expect(GamePaths.spent(c)).toBe(0)
		T.expect(GamePaths.free(c)).toBe(GamePaths.pointsFor("Warrior", 60))
		T.expect(GamePaths.migrateTree(c)).toBeNil()
		local clamped = GamePaths.clampToLevel(c, c.level)
		for id in clamped.nodes do
			T.expect({ id, old[id] }).toEqual({ id, nil })
		end
	end)
end)

T.describe("Drzewka 2.0: texts", function()
	T.it("the engine's keys exist in pl and en", function()
		for _, key in
			{
				"paths.error.otherDirection",
				"paths.error.touchUsed",
				"paths.error.touchRows",
				"paths.error.branchMain",
				"paths.error.sideMax",
				"paths.error.sideRows",
				"paths.error.keystoneOnlyMain",
				"paths.error.polishNeedsKeystone",
				"paths.error.bridgeOnly",
				"paths.error.chooseLevel",
				"paths.error.soon",
				"paths.migrated",
				"cast.error.disabledByKeystone",
			}
		do
			T.expect(type((pl :: any)[key])).toBe("string")
			T.expect(type((en :: any)[key])).toBe("string")
		end
	end)
end)
