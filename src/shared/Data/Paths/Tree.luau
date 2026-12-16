--!strict
-- Drzewka 2.0 (docs/zespol/drzewka/KONTRAKT.md §1): a class file that returns a TreeDef (it has `layout`) is expanded
-- here into PathDef-like directions, so every reader of Data/Paths and Logic/Paths keeps working: a direction's `rows`
-- are its trunk rows, then the rows of every branch in order, each carrying its level, need, need scope, kind, branch
-- (nil = trunk) and index inside its part; `trunk` and `branches` point at the same row tables. No numbers live here.

local Types = require("./Types")

type PathDef = Types.PathDef
type PathRow = Types.PathRow
type TreeRow = Types.TreeRow
type TreeDef = Types.TreeDef
type Tree = Types.Tree
type Branch = Types.Branch

local KINDS = { normal = true, choice = true, skill = true, keystone = true, polish = true }

local function isTree(value: any): boolean
	return type(value) == "table" and type(value.layout) == "table" and type(value.directions) == "table"
end

local function expandRow(row: TreeRow, branch: string?, index: number, where: string): PathRow
	assert(KINDS[row.kind], `Paths: {where} row {index} has kind {row.kind}`)
	assert(type(row.level) == "number" and type(row.need) == "number", `Paths: {where} row {index} needs level / need`)
	assert(#row.nodes > 0, `Paths: {where} row {index} has no nodes`)
	assert(row.choice == nil or type(row.choice) == "boolean", `Paths: {where} row {index} has choice {row.choice}`)
	-- a romb (pick one): kind "choice", `choice = true` in any kind, or a polish row with 2+ nodes
	local choice = row.kind == "choice" or row.choice == true or (row.kind == "polish" and #row.nodes >= 2)
	if choice then
		assert(#row.nodes >= 2, `Paths: {where} row {index} is a choice with one node`)
	end
	if row.kind == "keystone" or row.kind == "polish" then
		assert(branch ~= nil, `Paths: {where} has a {row.kind} row in the trunk`)
	end
	for _, node in row.nodes do
		if row.kind == "keystone" then
			assert(node.kind == "keystone", `Paths: {node.id} sits in a keystone row but has kind {node.kind}`)
			assert(type(node.drawbackKey) == "string", `Paths: keystone {node.id} needs drawbackKey`)
		end
		if row.kind == "skill" then
			assert(node.kind == "skill", `Paths: {node.id} sits in a skill row but has kind {node.kind}`)
		end
		local cost = node.cost
		assert(cost == nil or (cost >= 1 and cost == math.floor(cost)), `Paths: {node.id} has cost {cost}`)
		-- a skill node may name a skill Data/Skills does not have yet: no error here (Logic/Paths keeps it inactive,
		-- paths.error.skillSoon); names and descriptions may repeat (only node ids are unique, Data/Paths)
	end
	-- default scope: the trunk and the first branch row count trunk points, other branch rows their branch's
	local scope: "trunk" | "branch" = if row.needScope
		then row.needScope
		elseif branch == nil or index == 1 then "trunk"
		else "branch"
	return {
		choice = choice,
		nodes = row.nodes,
		level = row.level,
		need = row.need,
		needScope = scope,
		kind = row.kind,
		branch = branch,
		index = index,
	}
end

-- The class's directions as PathDefs (tree = true), checked. Asserts on a broken shape (as Data/Paths does).
local function expand(classId: string, def: TreeDef): Tree
	assert(type(def.version) == "number", `Paths: the {classId} tree needs a version`)
	local layout = def.layout
	assert(type(layout.chooseLevel) == "number", `Paths: the {classId} layout needs chooseLevel`)
	assert(type(layout.keystoneMax) == "number", `Paths: the {classId} layout needs keystoneMax`)
	assert(type(layout.side) == "table" and type(layout.side.max) == "number", `Paths: the {classId} layout needs side`)
	assert(
		layout.branchPick == "firstPoint" or layout.branchPick == "explicit",
		`Paths: the {classId} layout has branchPick {layout.branchPick}`
	)
	assert(
		layout.bridgeMax == nil or (type(layout.bridgeMax) == "number" and layout.bridgeMax >= 0),
		`Paths: the {classId} layout has bridgeMax {layout.bridgeMax}`
	)
	assert(#def.directions >= 2 and #def.directions <= 4, `Paths: the {classId} tree needs 2..4 directions`)
	local directions: { PathDef } = {}
	for _, dir in def.directions do
		assert(dir.class == classId, `Paths: {dir.id} is in the {classId} tree but has class {dir.class}`)
		assert(#dir.trunk > 0, `Paths: {dir.id} has no trunk`)
		assert(
			dir.color == nil or (type(dir.color) == "string" and string.match(dir.color, "^#%x%x%x%x%x%x$") ~= nil),
			`Paths: {dir.id} has color {dir.color} (want "#RRGGBB")`
		)
		assert(#dir.branches >= 2 and #dir.branches <= 3, `Paths: {dir.id} needs 2..3 branches`)
		local rows: { PathRow } = {}
		local trunk: { PathRow } = {}
		for i, row in dir.trunk do
			local out = expandRow(row, nil, i, dir.id)
			table.insert(rows, out)
			table.insert(trunk, out)
		end
		local branches: { Branch } = {}
		local seen: { [string]: boolean } = {}
		local reference = table.clone(dir.reference or {})
		for _, branch in dir.branches do
			assert(not seen[branch.id], `Paths: {dir.id} has two branches {branch.id}`)
			seen[branch.id] = true
			local own: { PathRow } = {}
			local first = #rows + 1
			local keystone = false
			for i, row in branch.rows do
				local out = expandRow(row, branch.id, i, `{dir.id}.{branch.id}`)
				if row.kind == "keystone" then
					keystone = true
				elseif row.kind == "polish" then
					assert(keystone, `Paths: {dir.id}.{branch.id} has a polish row before its keystone`)
				end
				table.insert(rows, out)
				table.insert(own, out)
			end
			for _, build in (branch.reference or {}) :: { Types.ReferenceBuild } do
				table.insert(reference, build)
			end
			table.insert(branches, {
				id = branch.id,
				fullId = `{dir.id}.{branch.id}`,
				nameKey = branch.nameKey,
				descKey = branch.descKey,
				glyph = branch.glyph,
				weaponLabel = branch.weaponLabel,
				rows = own,
				first = first,
				reference = branch.reference,
			})
		end
		table.insert(directions, {
			id = dir.id,
			class = dir.class,
			order = dir.order,
			role = dir.role,
			nameKey = dir.nameKey,
			descKey = dir.descKey,
			titleId = dir.titleId,
			weapon = dir.weapon,
			rows = rows,
			statPlan = dir.statPlan,
			itemWeights = dir.itemWeights,
			reference = reference,
			wiki = dir.wiki,
			tree = true,
			color = dir.color,
			trunk = trunk,
			branches = branches,
		})
	end
	table.sort(directions, function(a: PathDef, b: PathDef): boolean
		return a.order < b.order
	end)
	local ids: { [string]: boolean } = {}
	for _, dir in directions do
		ids[dir.id] = true
	end
	for _, dir in directions do
		for _, row in dir.rows do
			for _, node in row.nodes do
				local bridge = node.bridge
				if bridge then
					for _, other in bridge["for"] do
						assert(ids[other] and other ~= dir.id, `Paths: bridge {node.id} lists {other}`)
					end
				end
			end
		end
	end
	return {
		class = classId,
		version = def.version,
		layout = layout,
		directions = directions,
	}
end

return table.freeze({
	isTree = isTree,
	expand = expand,
})
