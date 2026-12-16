--!strict
-- Hunter A P6a (docs/zespol/drzewka/lowca/A/PROJEKT.md, KONTRAKT §1-§2, §9): the Hunter's tree in the Drzewka 2.0
-- model (Data/Paths/Hunter returns a TreeDef). Shape (3 directions, a trunk of 5 rows 10-34, 2 branches of 6 rows 40-76
-- and a keystone at 82, cost 3 / 8, no ranks), the budget of PROJEKT §4 (50 points: trunk 15 + a full branch 26 + 3
-- nodes of the other 9; two full branches never), one keystone, the second direction closed, weapon variants, the
-- keystone's disables, the direction skills, the hooks (Data/HunterRules.HOOKS), texts and the model builds. Moved here
-- from tests/paths.spec (the old S78 block of the 11-row paths); tests/tree.spec checks the engine on its fixture.

local GamePaths = require("../src/shared/Logic/Paths")
local HunterRules = require("../src/shared/Data/HunterRules")
local PathData = require("../src/shared/Data/Paths")
local SkillData = require("../src/shared/Data/Skills")
local T = require("./Test")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local CROSSBOW = { main = "crossbow", offhand = "quiver" }
local BOW = { main = "bow", offhand = "quiver" }

local function hunter(level: number, nodes: { [string]: number }?): any
	return { class = "Hunter", level = level, path = { nodes = nodes or {}, bp = {} } }
end

local function errOf(c: any, id: string): string?
	local ok, err = GamePaths.canBuy(c, id)
	return if ok then nil else err
end

local function buy(c: any, id: string)
	local ok, err = GamePaths.canBuy(c, id)
	if not ok then
		error(`{id}: {err}`, 2)
	end
	c.path = GamePaths.buy(c, id)
end

local function buyAll(c: any, ids: { string })
	for _, id in ids do
		buy(c, id)
	end
end

local tree = GamePaths.treeOf("Hunter") :: any

-- One node per row of a part (the first of a diamond).
local function firstOf(rows: { any }): { string }
	local out: { string } = {}
	for _, row in rows do
		table.insert(out, row.nodes[1].id)
	end
	return out
end

local function dirOf(id: string): any
	for _, dir in tree.directions do
		if dir.id == id then
			return dir
		end
	end
	error(`no direction {id}`)
end

local function branchOf(dirId: string, id: string): any
	for _, branch in dirOf(dirId).branches do
		if branch.id == id then
			return branch
		end
	end
	error(`no branch {dirId}.{id}`)
end

-- The branch's six rows (no keystone) and its keystone id.
local function branchNodes(dirId: string, id: string): ({ string }, string)
	local rows = branchOf(dirId, id).rows
	local six = {}
	for i = 1, 6 do
		table.insert(six, rows[i].nodes[1].id)
	end
	return six, rows[7].nodes[1].id
end

T.describe("Hunter A tree: shape (P6a)", function()
	T.it("is a TreeDef: three directions, the layout of PROJEKT §4", function()
		T.expect(tree ~= nil).toBe(true)
		T.expect(PathData.treeOf("Hunter") ~= nil).toBe(true)
		T.expect(tree.version).toBe(1)
		local layout = tree.layout
		T.expect({ layout.chooseLevel, layout.directionPick, layout.branchPick, layout.keystoneMax })
			.toEqual({ 10, "firstPoint", "firstPoint", 1 })
		T.expect(layout.side).toEqual({ max = 1 })
		T.expect(layout.touch).toBeNil()
		local ids = {}
		for _, dir in tree.directions do
			table.insert(ids, dir.id)
		end
		T.expect(ids).toEqual({ "marksman", "trapper", "scout" })
	end)

	T.it("trunk 10/16/22/28/34, branches 40-76 + keystone 82; nodes cost 3, keystones 8, one rank", function()
		local wantBranches = {
			marksman = { "kingslayer", "bountyHunter" },
			trapper = { "snarer", "poisoner" },
			scout = { "guide", "skirmisher" },
		}
		local wantTrunk = {
			marksman = { "normal", "normal", "choice", "normal", "choice" },
			trapper = { "normal", "skill", "choice", "normal", "choice" },
			scout = { "skill", "normal", "choice", "skill", "choice" },
		}
		for _, dir in tree.directions do
			local levels, needs, kinds = {}, {}, {}
			for _, row in dir.trunk do
				table.insert(levels, row.level)
				table.insert(needs, row.need)
				table.insert(kinds, row.kind)
			end
			T.expect({ dir.id, levels, needs }).toEqual({ dir.id, { 10, 16, 22, 28, 34 }, { 0, 3, 6, 9, 12 } })
			T.expect({ dir.id, kinds }).toEqual({ dir.id, wantTrunk[dir.id] })
			local branchIds = {}
			for _, branch in dir.branches do
				table.insert(branchIds, branch.id)
				local bl, bk = {}, {}
				for _, row in branch.rows do
					table.insert(bl, row.level)
					table.insert(bk, row.kind)
				end
				T.expect({ branch.fullId, bl }).toEqual({ branch.fullId, { 40, 46, 52, 60, 68, 76, 82 } })
				T.expect({ branch.fullId, bk })
					.toEqual({ branch.fullId, { "normal", "choice", "normal", "choice", "normal", "choice", "keystone" } })
				for i = 1, 6 do
					T.expect({ branch.fullId, i, branch.rows[i].need, branch.rows[i].needScope })
						.toEqual({ branch.fullId, i, 15, "trunk" })
				end
				T.expect({ branch.rows[7].need, branch.rows[7].needScope }).toEqual({ 18, "branch" })
			end
			T.expect({ dir.id, branchIds }).toEqual({ dir.id, wantBranches[dir.id] })
			for _, row in dir.rows do
				for _, node in row.nodes do
					T.expect({ node.id, node.maxRank, node.cost })
						.toEqual({ node.id, 1, if node.kind == "keystone" then 8 else 3 })
					T.expect({ node.id, string.sub(node.id, 1, #dir.id + 1) }).toEqual({ node.id, dir.id .. "_" })
				end
			end
		end
	end)

	T.it("the direction skills: Hunter's Snare (Trapper 16), Dive (Falconer 10, the falcon), the Drive (28)", function()
		local want = { trapper_huntersSnare = 16, scout_falconDive = 10, scout_drive = 28 }
		for id, level in want do
			local node = GamePaths.findNode(id) :: any
			T.expect({ id, node.kind }).toEqual({ id, "skill" })
			local skill = SkillData.get(node.skill) :: any
			local dir = string.match(id, "^(%a+)_")
			T.expect({ id, skill.path, skill.unlock }).toEqual({ id, dir, level })
		end
		for skillId, dirId in HunterRules.DIRECTION_SKILLS do
			T.expect({ skillId, (SkillData.get(skillId) :: any).path }).toEqual({ skillId, dirId })
		end
		T.expect((GamePaths.findNode("scout_falconDive") :: any).passive.hooks.falconCompanion).toBe("falconCompanion")
		T.expect((GamePaths.findNode("trapper_huntersSnare") :: any).passive.hooks.huntersSnare).toBe("huntersSnare")
	end)

	T.it("every hook of a node is a Hunter rule (HunterRules.HOOKS), a charge or an old reused hook", function()
		local reused = { deadEye = true, trapRootDuration = true }
		for _, hook in (HunterRules :: any).Scout.CHARGE_HOOKS do
			reused[hook] = true
		end
		local seen: { [string]: boolean } = {}
		for _, dir in tree.directions do
			for _, row in dir.rows do
				for _, node in row.nodes do
					local hooks = node.passive and node.passive.hooks or {}
					for hook, field in hooks do
						seen[hook] = true
						T.expect({ node.id, hook, (node.values or {})[field] ~= nil }).toEqual({ node.id, hook, true })
						local known = HunterRules.HOOKS[hook] ~= nil or reused[hook]
						T.expect({ node.id, hook, known }).toEqual({ node.id, hook, true })
					end
					if node.kind ~= "skill" then
						T.expect({ node.id, next(hooks) ~= nil }).toEqual({ node.id, true })
					end
				end
			end
		end
		-- every hook of P1-P5 that a node switches on has a node (sovereign, contract: keystones)
		for _, hook in { "focus", "focusCharges", "focusBoss", "focusOnDisengage", "momentum", "momentumRoot" } do
			T.expect({ hook, seen[hook] }).toEqual({ hook, true })
		end
		for _, hook in
			{ "momentumOnDodge", "momentumElusive", "snareBlast", "snareRing", "falconCompanion", "sovereign" }
		do
			T.expect({ hook, seen[hook] }).toEqual({ hook, true })
		end
		for _, hook in { "trophies", "trophyParty", "trophySeal", "eliteHunt", "contract", "pursuit", "spotRare" } do
			T.expect({ hook, seen[hook] }).toEqual({ hook, true })
		end
	end)

	-- As tests/paths.spec "every passive hook of a path node has a receiver in the code", for the Hunter's tree: a hook
	-- is read by name in src/server or src/shared/Logic, or through HunterRules (the Marksman's service reads every
	-- "P6b" hook, Logic/SkillCharges the Scout's and the Snare's CHARGE_HOOKS); since P6e no hook waits.
	T.it("every hook of a node has a receiver in the code", function()
		local fs = require("@lune/fs")
		local texts: { string } = {}
		local function scan(dir: string)
			for _, name in fs.readDir(dir) do
				local full = `{dir}/{name}`
				if fs.isDir(full) then
					scan(full)
				elseif string.match(name, "%.luau$") then
					table.insert(texts, fs.readFile(full))
				end
			end
		end
		scan("src/server")
		scan("src/shared/Logic")
		local byRules: { [string]: boolean } = {}
		for _, hook in (HunterRules :: any).Scout.CHARGE_HOOKS do
			byRules[hook] = true
		end
		for _, hook in (HunterRules :: any).Snare.CHARGE_HOOKS do
			byRules[hook] = true
		end
		for hook, owner in HunterRules.HOOKS do
			if owner == "P6b" then
				byRules[hook] = true
			end
		end
		for _, dir in tree.directions do
			for _, row in dir.rows do
				for _, node in row.nodes do
					for hook in (node.passive and node.passive.hooks) or {} do
						local found = byRules[hook] == true
						for _, text in texts do
							if found then
								break
							end
							found = string.find(text, `"{hook}"`, 1, true) ~= nil
						end
						T.expect({ node.id, hook, found }).toEqual({ node.id, hook, true })
					end
				end
			end
		end
	end)

	T.it("texts: directions, branches, nodes and drawbacks in pl and en", function()
		local keys: { string } = {}
		for _, dir in tree.directions do
			table.insert(keys, dir.nameKey)
			table.insert(keys, dir.descKey)
			for _, branch in dir.branches do
				table.insert(keys, branch.nameKey)
				table.insert(keys, branch.descKey)
			end
			for _, row in dir.rows do
				for _, node in row.nodes do
					table.insert(keys, node.nameKey)
					table.insert(keys, node.descKey)
					if node.kind == "keystone" then
						T.expect({ node.id, node.drawbackKey })
							.toEqual({ node.id, `tree.hunter.node.{node.id}.drawback` })
						table.insert(keys, node.drawbackKey)
					end
				end
			end
		end
		for _, key in keys do
			T.expect({ key, type((pl :: any)[key]), type((en :: any)[key]) }).toEqual({ key, "string", "string" })
		end
	end)
end)

T.describe("Hunter A tree: rules (PROJEKT §4)", function()
	T.it("the first trunk point picks the direction; the others stay closed (no touch)", function()
		local c = hunter(100)
		T.expect(errOf(c, "marksman_focus")).toBeNil()
		T.expect(errOf(hunter(9), "marksman_focus")).toBe("paths.error.chooseLevel")
		buy(c, "marksman_focus")
		T.expect(GamePaths.mainOf(c)).toBe("marksman")
		T.expect(errOf(c, "trapper_venomTips")).toBe("paths.error.otherDirection")
		T.expect(errOf(c, "scout_falconDive")).toBe("paths.error.otherDirection")
		T.expect(errOf(c, "trapper_virulence") ~= nil).toBe(true)
	end)

	T.it("50 points: trunk 15 + a full branch with its keystone 26 + any 3 nodes of the other 9", function()
		T.expect(GamePaths.pointsFor("Hunter", 100)).toBe(50)
		for _, dir in tree.directions do
			local main, side = dir.branches[1].id, dir.branches[2].id
			for _, order in { { main, side }, { side, main } } do
				local c = hunter(100)
				buyAll(c, firstOf(dir.trunk))
				T.expect(GamePaths.spent(c)).toBe(15)
				local six, ks = branchNodes(dir.id, order[1])
				buyAll(c, six)
				T.expect(GamePaths.branchOf(c)).toBe(order[1])
				-- free order in the side branch: rows 40, 60 and 76 (PROJEKT §4 "40 + 60 + 76")
				local other, otherKs = branchNodes(dir.id, order[2])
				buyAll(c, { other[1], other[4], other[6] })
				T.expect(GamePaths.spent(c)).toBe(42)
				-- the keystone never in the side branch
				T.expect({ dir.id, errOf(c, otherKs) ~= nil }).toEqual({ dir.id, true })
				buy(c, ks)
				T.expect(GamePaths.spent(c)).toBe(50)
				T.expect(GamePaths.free(c)).toBe(0)
				-- a fourth node of the other branch: no points (two full branches would be 59)
				T.expect(errOf(c, other[2])).toBe("paths.error.points")
			end
		end
	end)

	T.it("the keystone needs the 6 nodes of its own branch; at most one, never in the side branch", function()
		local c = hunter(100)
		buyAll(c, firstOf(dirOf("marksman").trunk))
		local six, ks = branchNodes("marksman", "kingslayer")
		buyAll(c, { six[1], six[2], six[3], six[4], six[5] })
		local other, otherKs = branchNodes("marksman", "bountyHunter")
		buyAll(c, { other[1], other[2] })
		T.expect(errOf(c, ks)).toBe("paths.error.need")
		buy(c, six[6])
		buy(c, ks)
		T.expect(errOf(c, otherKs) ~= nil).toBe(true)
		-- a side branch with 6 nodes still has no keystone (never in the side branch), at any budget
		local rich = hunter(100, {})
		for _, id in firstOf(dirOf("trapper").trunk) do
			rich.path.nodes[id] = 1
		end
		for _, id in (branchNodes("trapper", "snarer")) do
			rich.path.nodes[id] = 1
		end
		local poison, poisonKs = branchNodes("trapper", "poisoner")
		rich.path.nodes[poison[1]] = 1
		rich.path = GamePaths.withNodes(rich, rich.path.nodes)
		T.expect(GamePaths.branchOf(rich)).toBe("snarer")
		T.expect(errOf(rich, poisonKs) ~= nil).toBe(true)
	end)

	T.it("gates keep up with the points: Lv 30 = 15 (trunk to 28: 12), Lv 40 = 20 (row 40 open), Lv 82 = 41", function()
		T.expect(GamePaths.pointsFor("Hunter", 30)).toBe(15)
		local c = hunter(30)
		buyAll(c, { "scout_falconDive", "scout_marked", "scout_vigilance", "scout_drive" })
		T.expect(errOf(c, "scout_talons")).toBe("paths.error.level")
		local c40 = hunter(40)
		buyAll(c40, firstOf(dirOf("scout").trunk))
		T.expect(errOf(c40, "scout_woundedTrail")).toBeNil()
		T.expect(errOf(c40, "scout_whistle")).toBe("paths.error.level")
		T.expect(GamePaths.pointsFor("Hunter", 82)).toBe(41)
		local c82 = hunter(82)
		buyAll(c82, firstOf(dirOf("scout").trunk))
		local six, ks = branchNodes("scout", "skirmisher")
		buyAll(c82, six)
		buy(c82, ks)
		T.expect(GamePaths.free(c82)).toBe(0)
	end)
end)

T.describe("Hunter A tree: effects (KONTRAKT §3.7)", function()
	T.it("bow / crossbow variants: Focus 30 / 50, Venom Tips 1 / 2", function()
		local m = hunter(100)
		buy(m, "marksman_focus")
		T.expect(GamePaths.passiveTotals(m, BOW).hooks.focus).toBe(30)
		T.expect(GamePaths.passiveTotals(m, { main = "longbow" }).hooks.focus).toBe(30)
		T.expect(GamePaths.passiveTotals(m, CROSSBOW).hooks.focus).toBe(50)
		T.expect(GamePaths.passiveTotals(m, { main = "heavycrossbow" }).hooks.focus).toBe(50)
		local t = hunter(100)
		buy(t, "trapper_venomTips")
		T.expect(GamePaths.passiveTotals(t, BOW).hooks.venomTips).toBe(1)
		T.expect(GamePaths.passiveTotals(t, CROSSBOW).hooks.venomTips).toBe(2)
	end)

	T.it("One Shot switches Countdown off", function()
		local c = hunter(100)
		buyAll(c, firstOf(dirOf("marksman").trunk))
		buyAll(c, { "marksman_kingsHead", "marksman_deadlyHead", "marksman_splitArmor", "marksman_countdown" })
		buyAll(c, { "marksman_unshaken", "marksman_loneWolf" })
		T.expect(GamePaths.passiveTotals(c, BOW).hooks.marksCountdown).toBe(1)
		buy(c, "marksman_oneShot")
		local hooks = GamePaths.passiveTotals(c, BOW).hooks
		T.expect(hooks.marksCountdown).toBeNil()
		T.expect(hooks.marksOneShot).toBe(1)
		T.expect(GamePaths.disabledOf(c, BOW).nodes.marksman_countdown).toBe(true)
	end)

	T.it("the skill nodes open their skills for any weapon", function()
		local c = hunter(100)
		buyAll(c, { "trapper_venomTips", "trapper_huntersSnare" })
		local hooks = GamePaths.passiveTotals(c, BOW).hooks
		T.expect(hooks.huntersSnare).toBe(1)
		T.expect(GamePaths.passiveTotals(c, CROSSBOW).hooks.huntersSnare).toBe(1)
	end)
end)

T.describe("Hunter A tree: migration and model builds", function()
	T.it("old nodes go back with a free reset (KONTRAKT §5)", function()
		local c = hunter(60, { marksman_fletching = 1, marksman_steadyHand = 3 })
		local m = GamePaths.migrateTree(c) :: any
		T.expect(m ~= nil).toBe(true)
		T.expect(m.respec).toBe(true)
		T.expect(m.path.nodes).toEqual({})
		T.expect(m.versions.Hunter).toBe(1)
		c.treeVersion = { Hunter = 1 }
		T.expect(GamePaths.migrateTree(c)).toBeNil()
	end)

	T.it("two builds per direction (two of PROJEKT §5), each spends exactly 50 in the rules' order", function()
		local exempt = {}
		for _, dir in GamePaths.pathsOf("Hunter") do
			T.expect(#dir.reference).toBe(2)
			for _, build in dir.reference do
				T.expect({ build.id, build.damageReference }).toEqual({ build.id, nil })
				T.expect(build.stats).toEqual(dir.statPlan)
				T.expect(build.weapon.offhand).toBe("quiver")
				if build.r7Exempt then
					table.insert(exempt, build.id)
				end
				local c = hunter(100)
				for _, entry in build.nodes do
					T.expect({ build.id, entry[1], entry[2], errOf(c, entry[1]) })
						.toEqual({ build.id, entry[1], 1, nil })
					buy(c, entry[1])
				end
				T.expect({ build.id, GamePaths.spent(c) }).toEqual({ build.id, 50 })
				T.expect({ build.id, GamePaths.mainOf(c) }).toEqual({ build.id, dir.id })
				for _, step in build.rotation do
					T.expect({ build.id, step.skill, SkillData.get(step.skill) ~= nil })
						.toEqual({ build.id, step.skill, true })
				end
			end
		end
		table.sort(exempt)
		T.expect(exempt).toEqual({ "poacher", "poisoner" })
		-- PROJEKT §5: "Plaga z łuku" (bow, Plague) and "Cień Areny" (crossbow, Elusive)
		local poisoner = (PathData.get("trapper") :: any).reference[2]
		T.expect({ poisoner.id, poisoner.weapon.main, poisoner.nodes[12][1] })
			.toEqual({ "poisoner", "bow", "trapper_plague" })
		local tracker = (PathData.get("scout") :: any).reference[2]
		T.expect({ tracker.id, tracker.weapon.main, tracker.nodes[12][1] })
			.toEqual({ "tracker", "crossbow", "scout_elusive" })
	end)
end)
