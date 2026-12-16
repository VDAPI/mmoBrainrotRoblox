--!strict
-- Logic/TreeLayout (drzewka 2.0, the skills window's tree view): a hand-built view in the shape of
-- Logic/PathView.tree (docs/zespol/drzewka/KONTRAKT.md §6).

local Test = require("./Test")
local TreeLayout = require("../src/shared/Logic/TreeLayout")

local describe, it, expect = Test.describe, Test.it, Test.expect

local function node(id: string, extra: { [string]: any }?): { [string]: any }
	local n: { [string]: any } =
		{ id = id, rank = 0, maxRank = 1, cost = 1, can = false, active = true, kind = "passive" }
	for k, v in extra or {} do
		n[k] = v
	end
	return n
end

local function rows(prefix: string, n: number, kinds: { [number]: string }?): { any }
	local out = {}
	for i = 1, n do
		local kind = if kinds then kinds[i] or "normal" else "normal"
		local nodes = { node(`{prefix}_{i}a`) }
		if kind == "choice" then
			table.insert(nodes, node(`{prefix}_{i}b`))
		end
		table.insert(out, { level = 10 + (i - 1) * 5, need = i - 1, kind = kind, nodes = nodes })
	end
	return out
end

local LAYOUT = {
	chooseLevel = 10,
	directionPick = "firstPoint",
	branchPick = "firstPoint",
	side = { max = 1, maxRows = 3 },
	touch = { rows = 2 },
	keystoneMax = 1,
}

local function direction(id: string, state: string, branchStates: { string }): any
	local branches = {}
	for i, s in branchStates do
		table.insert(branches, {
			id = `b{i}`,
			state = s,
			rows = rows(`{id}_b{i}`, 6, { [2] = "choice", [5] = "keystone", [6] = "polish" }),
		})
	end
	return { id = id, state = state, trunk = rows(`{id}_t`, 4, { [3] = "choice" }), branches = branches }
end

local function view(dir: string?, branch: string?, states: { [string]: any }?): any
	local s = states or {}
	return {
		layout = LAYOUT,
		dir = dir,
		branch = branch,
		touch = s.touch,
		free = 5,
		spent = 12,
		directions = {
			direction("guardian", s.guardian or "open", s.guardianBranches or { "open", "open", "open" }),
			direction("berserker", s.berserker or "open", { "open", "open" }),
			direction("champion", s.champion or "open", { "open", "open", "open" }),
		},
	}
end

describe("TreeLayout", function()
	it("node states: bought, buyable, locked, inactive", function()
		expect(TreeLayout.nodeState(node("x", { rank = 1 }))).toBe("bought")
		expect(TreeLayout.nodeState(node("x", { can = true }))).toBe("buyable")
		expect(TreeLayout.nodeState(node("x", { reasonKey = "paths.error.otherDirection" }))).toBe("locked")
		expect(TreeLayout.nodeState(node("x", { rank = 1, active = false }))).toBe("inactive")
	end)

	it("before the choice: a card per direction, no tree until one is previewed", function()
		local m = TreeLayout.build(view(nil, nil, { champion = "locked" }), { width = 920 })
		expect(m.mode).toBe("pick")
		expect(#m.cards).toBe(3)
		expect(m.cards[3].locked).toBe(true)
		expect(m.focus).toBe(nil)
		local p = TreeLayout.build(view(nil, nil), { width = 920, preview = "berserker" })
		expect(p.focus and p.focus.id).toBe("berserker")
		expect(p.focus and #p.focus.columns).toBe(2)
		expect(#p.others).toBe(0)
	end)

	it("after the choice: the main tree, the rest collapsed with the touch offer", function()
		local m = TreeLayout.build(
			view("guardian", "b1", { guardian = "main", guardianBranches = { "main", "open", "open" } }),
			{ width = 920 }
		)
		expect(m.mode).toBe("tree")
		local focus = m.focus :: TreeLayout.DirectionModel
		expect(focus.id).toBe("guardian")
		expect(#focus.trunk).toBe(4)
		expect(focus.trunk[3].choice).toBe(true)
		expect(#focus.trunk[3].nodes).toBe(2)
		expect(focus.columns[1].main).toBe(true)
		expect(focus.columns[1].rows[5].keystone).toBe(true)
		expect(focus.columns[1].rows[5].dim).toBe(false)
		expect(#m.others).toBe(2)
		expect(m.others[1].touchRows).toBe(2)
		expect(m.others[1].trunk).toBe(nil)
		expect(m.narrow).toBe(false)
		expect(m.shownColumn).toBe(nil)
	end)

	it("a side branch fades from its row limit, keystone and polish only in the main branch", function()
		local m = TreeLayout.build(
			view("guardian", "b1", { guardian = "main", guardianBranches = { "main", "side", "open" } }),
			{ width = 920 }
		)
		local focus = m.focus :: TreeLayout.DirectionModel
		local side = focus.columns[2]
		expect(side.dimFrom).toBe(4)
		expect(side.rows[3].dim).toBe(false)
		expect(side.rows[4].dim).toBe(true)
		-- the side limit (1) is used: the third branch is faded whole
		expect(focus.columns[3].dimFrom).toBe(1)
		expect(focus.columns[3].rows[1].dim).toBe(true)
		-- no main branch yet: every branch open, only polish waits for its keystone (no fade)
		local open = TreeLayout.build(view("guardian", nil, { guardian = "main" }), { width = 920 })
		local f2 = open.focus :: TreeLayout.DirectionModel
		expect(f2.columns[2].dimFrom).toBe(nil)
		expect(f2.columns[2].rows[5].dim).toBe(false)
	end)

	it("a narrow window shows one branch column: the picked segment, else the main branch", function()
		local v = view("guardian", "b2", { guardian = "main", guardianBranches = { "open", "main", "open" } })
		local m = TreeLayout.build(v, { width = 600 })
		expect(m.narrow).toBe(true)
		expect(m.shownColumn).toBe("b2")
		expect(TreeLayout.build(v, { width = 600, tab = "b3" }).shownColumn).toBe("b3")
		expect(TreeLayout.build(v, { width = 600, tab = "nope" }).shownColumn).toBe("b2")
	end)

	it("touch taken, bridge offered, an unfolded direction fades outside the touch rows", function()
		local v = view("guardian", "b1", { guardian = "main", berserker = "touch", touch = "berserker" })
		v.directions[3].trunk[4].nodes[1].bridge = { ["for"] = { "guardian" } }
		v.directions[3].trunk[4].nodes[1].can = true
		local m = TreeLayout.build(v, { width = 920, expanded = { berserker = true, champion = true } })
		local berserker, champion = m.others[1], m.others[2]
		expect(berserker.touchRows).toBe(2)
		expect(champion.touchRows).toBe(nil) -- the touch is used elsewhere
		expect(champion.bridge).toBe(true)
		expect(berserker.bridge).toBe(false)
		local trunk = berserker.trunk :: { TreeLayout.RowModel }
		expect(trunk[1].dim).toBe(false)
		expect(trunk[2].dim).toBe(false)
		expect(trunk[3].dim).toBe(true)
		local ctrunk = champion.trunk :: { TreeLayout.RowModel }
		expect(ctrunk[1].dim).toBe(true)
		expect(ctrunk[4].dim).toBe(false) -- the bridge row
	end)

	it("explicit branch pick: columns pickable until a branch is chosen", function()
		local v = view("guardian", nil, { guardian = "main", guardianBranches = { "open", "open", "locked" } })
		v.layout = table.clone(LAYOUT)
		v.layout.branchPick = "explicit"
		local f = TreeLayout.build(v, { width = 920 }).focus :: TreeLayout.DirectionModel
		expect(f.columns[1].pickable).toBe(true)
		expect(f.columns[3].pickable).toBe(false)
		v.branch = "b1"
		local g = TreeLayout.build(v, { width = 920 }).focus :: TreeLayout.DirectionModel
		expect(g.columns[1].pickable).toBe(false)
	end)

	it("keystone drawback, inactive reason and cost pass through; findNode", function()
		local v = view("guardian", "b1", { guardian = "main", guardianBranches = { "main", "open", "open" } })
		local ks = v.directions[1].branches[1].rows[5].nodes[1]
		ks.drawbackKey = "path.guardian.ks.drawback"
		ks.rank, ks.active, ks.inactiveKey, ks.cost = 1, false, "paths.inactive.element", 8
		local f = TreeLayout.build(v, { width = 920 }).focus :: TreeLayout.DirectionModel
		local n = f.columns[1].rows[5].nodes[1]
		expect(n.state).toBe("inactive")
		expect(n.inactiveKey).toBe("paths.inactive.element")
		expect(n.drawbackKey).toBe("path.guardian.ks.drawback")
		expect(n.cost).toBe(8)
		local found, dir, branch = TreeLayout.findNode(v, ks.id)
		expect(found).toBe(ks)
		expect(dir).toBe("guardian")
		expect(branch).toBe("b1")
		expect((TreeLayout.findNode(v, "guardian_t_1a"))).toBe(v.directions[1].trunk[1].nodes[1])
	end)

	it("the real view of the Mage tree (PathView.tree): bridges, the master choice, the other directions", function()
		local Paths = require("../src/shared/Logic/Paths")
		local PathView = require("../src/shared/Logic/PathView")
		local c: any = { class = "Mage", level = 100, path = { nodes = {}, bp = {} } }
		for _, id in
			{
				"destroyer_elementalVortex",
				"destroyer_spill",
				"destroyer_hordes",
				"destroyer_trace",
				"destroyer_mantle",
				"destroyer_burden",
			}
		do
			c.path = Paths.buy(c, id)
		end
		local view = PathView.tree(c, { main = "staff", element = "fire" })
		local m = TreeLayout.build(view, { width = 920 })
		expect(m.mode).toBe("tree")
		expect(m.dir).toBe("destroyer")
		expect(m.branch).toBe("doom")
		local f = m.focus :: TreeLayout.DirectionModel
		expect(#f.columns).toBe(2)
		expect(f.columns[1].main).toBe(true)
		expect(f.columns[1].rows[9].choice).toBe(true)
		-- the Destroyer's own bridge row (for the others) and an open bridge in the Arcanist's trunk
		local bridges = 0
		for _, n in f.trunk[6].nodes do
			bridges += if n.bridge then 1 else 0
		end
		expect(bridges).toBe(2)
		local arcanist: any = nil
		for _, o in m.others do
			if o.id == "arcanist" then
				arcanist = o
			end
		end
		expect(arcanist ~= nil and arcanist.bridge).toBe(true)
	end)

	it("marks a 'soon' node at any rank, without the red reason", function()
		local v = view("guardian", "b1", { guardian = "main" })
		local trunk = v.directions[1].trunk
		trunk[1].nodes[1].inactiveKey = "paths.error.soon"
		trunk[2].nodes[1].rank = 1
		trunk[2].nodes[1].active = false
		trunk[2].nodes[1].inactiveKey = "paths.error.skillSoon"
		trunk[3].nodes[1].rank = 1
		trunk[3].nodes[1].active = false
		trunk[3].nodes[1].inactiveKey = "cast.error.pathWeapon"
		local f = TreeLayout.build(v, { width = 920 }).focus :: TreeLayout.DirectionModel
		expect(f.trunk[1].nodes[1].soon).toBe(true)
		expect(f.trunk[1].nodes[1].inactiveKey).toBe(nil)
		expect(f.trunk[2].nodes[1].soon).toBe(true)
		expect(f.trunk[2].nodes[1].inactiveKey).toBe(nil)
		expect(f.trunk[3].nodes[1].soon).toBe(false)
		expect(f.trunk[3].nodes[1].inactiveKey).toBe("cast.error.pathWeapon")
		expect(f.trunk[4].nodes[1].soon).toBe(false)
	end)

	it("plans the node details: no rank label on a one-rank node, drawback and soon", function()
		local one = TreeLayout.detail(node("k", { kind = "keystone", drawbackKey = "x.drawback" }), 1)
		expect(one.head).toBe(nil)
		expect(one.textRank).toBe(1)
		expect(one.drawbackKey).toBe("x.drawback")
		expect(one.soon).toBe(false)
		local bought = TreeLayout.detail(node("k", { rank = 1 }), 1)
		expect(bought.head).toBe(nil)
		local fresh = TreeLayout.detail(node("r", { maxRank = 3 }), 3)
		expect(fresh.head).toBe("atRank")
		expect(fresh.textRank).toBe(1)
		expect(fresh.nowRank).toBe(nil)
		local mid = TreeLayout.detail(node("r", { maxRank = 3, rank = 2 }), 3)
		expect(mid.head).toBe("atRank")
		expect(mid.textRank).toBe(3)
		expect(mid.nowRank).toBe(2)
		local full = TreeLayout.detail(node("r", { maxRank = 3, rank = 3 }), 3)
		expect(full.head).toBe("now")
		expect(full.textRank).toBe(3)
		local soon = TreeLayout.detail(node("s", { rank = 1, active = false, inactiveKey = "paths.error.soon" }), 1)
		expect(soon.soon).toBe(true)
		expect(soon.inactiveKey).toBe(nil)
		local off = TreeLayout.detail(node("o", { rank = 1, active = false }), 1)
		expect(off.inactiveKey).toBe("paths.node.inactive")
		expect(TreeLayout.detail(nil, nil).head).toBe(nil)
	end)

	it("shows '+N' points only while something can be bought", function()
		expect(TreeLayout.pointsBadge(3, true)).toBe("+3")
		expect(TreeLayout.pointsBadge(3, false)).toBe(nil)
		expect(TreeLayout.pointsBadge(0, true)).toBe(nil)
		expect(TreeLayout.pointsBadge(-2, true)).toBe(nil)
		expect(TreeLayout.pointsBadge(nil, true)).toBe(nil)
		expect(TreeLayout.pointsBadge(2.7, true)).toBe("+2")
	end)

	it("every class's soon and keystone nodes reach the window", function()
		local Paths = require("../src/shared/Logic/Paths")
		local PathView = require("../src/shared/Logic/PathView")
		for _, classId in { "Warrior", "Mage", "Hunter", "Cleric" } do
			local class = { id = classId }
			expect({ classId, Paths.treeOf(classId) ~= nil }).toEqual({ classId, true })
			local c: any = {
				class = class.id,
				level = 100,
				path = { nodes = {}, bp = {} },
				ranks = {},
				equipment = {},
			}
			local v: any = PathView.tree(c, {})
			expect({ class.id, v ~= nil }).toEqual({ class.id, true })
			local keystones, drawbacks = 0, 0
			for _, dir in v.directions do
				for _, b in dir.branches do
					for _, row in b.rows do
						for _, n in row.nodes do
							if n.kind == "keystone" then
								keystones += 1
								local d = TreeLayout.detail(n, n.maxRank)
								drawbacks += if d.drawbackKey then 1 else 0
								expect({ n.id, d.head }).toEqual({ n.id, nil })
							end
							if (n.node :: any).soon then
								expect({ n.id, TreeLayout.isSoon(n) }).toEqual({ n.id, true })
							end
						end
					end
				end
			end
			expect({ class.id, keystones > 0, drawbacks }).toEqual({ class.id, true, keystones })
		end
	end)

	it("tolerates missing fields", function()
		local m = TreeLayout.build({}, { width = 400 })
		expect(m.mode).toBe("pick")
		expect(#m.cards).toBe(0)
	end)
end)
