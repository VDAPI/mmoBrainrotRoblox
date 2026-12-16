--!strict
-- Layout of the class tree 2.0 in the skills window (K), drawn by SkillsWindow/TreeTab (drzewka 2.0, 2026-12-15;
-- docs/zespol/drzewka/KONTRAKT.md §6). Pure: it reads the view of Logic/PathView.tree (any shape errors are treated
-- as missing fields) and says what to draw, never how: the mode (the direction cards before the choice, the tree
-- after), the shown direction, its trunk, its branch columns (or, on a narrow window, one column with a segment
-- switch), which rows are faded (a side branch from its row limit, a keystone / polish row outside the main branch),
-- each node's state and the other directions as collapsed bars ("Touch: 2 rows", "Bridge"). Tested by
-- tests/treelayout.spec.

local TreeLayout = {}

TreeLayout.NARROW = 700 -- a window narrower than this shows one branch column at a time (segments)

export type NodeState = "bought" | "buyable" | "locked" | "inactive"
export type NodeModel = {
	id: string,
	kind: string,
	rank: number,
	maxRank: number,
	cost: number,
	state: NodeState,
	plus: boolean, -- a rank can be bought now
	reasonKey: string?, -- why it cannot be bought (locked, or bought at max)
	inactiveKey: string?, -- bought but not working (weapon / element, keystone)
	drawbackKey: string?, -- a keystone's drawback
	soon: boolean, -- the node's effect has no code yet ("Wkrótce", KONTRAKT §1.1 `soon`, §5a2 skillSoon): any rank
	bridge: boolean,
}
export type RowModel = {
	index: number,
	level: number,
	kind: string, -- normal | choice | skill | keystone | polish
	choice: boolean, -- a diamond: one of the nodes
	keystone: boolean,
	dim: boolean,
	reasonKey: string?,
	nodes: { NodeModel },
}
export type ColumnModel = {
	id: string,
	state: string, -- main | side | open | locked
	main: boolean,
	pickable: boolean, -- "Choose branch" (layout.branchPick == "explicit", nothing chosen yet)
	dimFrom: number?, -- rows from this index on are faded (nil: none)
	rows: { RowModel },
}
export type DirectionModel = {
	id: string,
	state: string, -- main | touch | open | locked
	reasonKey: string?,
	trunk: { RowModel },
	columns: { ColumnModel }, -- every branch (the narrow window draws only `shownColumn`)
}
export type CardModel = { id: string, state: string, locked: boolean, reasonKey: string? }
export type OtherModel = {
	id: string,
	state: string,
	locked: boolean,
	reasonKey: string?,
	touchRows: number?, -- "Touch: N rows" (the touch is free or taken here)
	bridge: boolean, -- a bridge node can be bought here (or is bought)
	trunk: { RowModel }?, -- only while expanded: the trunk, faded outside the touch rows (bridges stay lit)
}
export type Model = {
	mode: "pick" | "tree",
	narrow: boolean,
	free: number,
	spent: number,
	dir: string?,
	branch: string?,
	touch: string?,
	cards: { CardModel }, -- pick mode: every direction
	focus: DirectionModel?, -- the tree shown (pick mode: the previewed card's, else nil)
	shownColumn: string?, -- narrow: the branch column shown
	others: { OtherModel }, -- tree mode: every direction but the main one
}
export type Options = {
	width: number, -- the window's width in virtual px
	preview: string?, -- pick mode: the direction card clicked
	tab: string?, -- narrow: the branch segment picked
	expanded: { [string]: boolean }?, -- tree mode: other directions unfolded
}

local function num(v: any, default: number): number
	return if type(v) == "number" then v else default
end

local function str(v: any): string?
	return if type(v) == "string" then v else nil
end

local function list(v: any): { any }
	return if type(v) == "table" then v else {}
end

-- The state of one node: a bought node that does not work is "inactive" (grey with its reason), a bought one
-- "bought" (it may still show "+" for the next rank), one that can be bought "buyable", the rest "locked".
function TreeLayout.nodeState(node: any): NodeState
	local rank = num(node.rank, 0)
	if rank > 0 and node.active == false then
		return "inactive"
	elseif rank > 0 then
		return "bought"
	elseif node.can == true then
		return "buyable"
	end
	return "locked"
end

-- A bridge node: the view's own flag, else the node data PathView carries in `node` (KONTRAKT §6: `node.bridge`).
local function isBridge(node: any): boolean
	if node.bridge ~= nil and node.bridge ~= false then
		return true
	end
	return type(node.node) == "table" and node.node.bridge ~= nil and node.node.bridge ~= false
end

-- The "coming soon" keys of PathView.tree (KONTRAKT §1.1 `soon`, §5a2 skillSoon): set before the node is bought too.
TreeLayout.SOON_KEYS = { ["paths.error.soon"] = true, ["paths.error.skillSoon"] = true } :: { [string]: boolean }

-- The node's effect has no code yet: it may be bought, it does nothing ("Wkrótce" on the tile and in the details).
function TreeLayout.isSoon(node: any): boolean
	local key = str(node.inactiveKey)
	return key ~= nil and TreeLayout.SOON_KEYS[key] == true
end

local function nodeModel(node: any): NodeModel
	local soon = TreeLayout.isSoon(node)
	return {
		id = str(node.id) or "",
		kind = str(node.kind) or "passive",
		rank = num(node.rank, 0),
		maxRank = num(node.maxRank, 1),
		cost = num(node.cost, 1),
		state = TreeLayout.nodeState(node),
		plus = node.can == true,
		reasonKey = if node.can == true then nil else str(node.reasonKey),
		-- a "soon" node shows "Wkrótce" instead (its own mark), so no red reason under it
		inactiveKey = if num(node.rank, 0) > 0
				and node.active == false
				and not soon
			then str(node.inactiveKey) or "paths.node.inactive"
			else nil,
		drawbackKey = str(node.drawbackKey),
		soon = soon,
		bridge = isBridge(node),
	}
end

local function rowModels(rows: any, dimFrom: number?, dimKinds: { [string]: boolean }?): { RowModel }
	local out: { RowModel } = {}
	for i, row in list(rows) do
		local kind = str(row.kind) or "normal"
		local nodes: { NodeModel } = {}
		for _, node in list(row.nodes) do
			table.insert(nodes, nodeModel(node))
		end
		table.insert(out, {
			index = i,
			level = num(row.level, 0),
			kind = kind,
			-- a polish row may be a choice too (the view's `choice` flag)
			choice = kind == "choice" or row.choice == true,
			keystone = kind == "keystone",
			dim = (dimFrom ~= nil and i >= dimFrom) or (dimKinds ~= nil and dimKinds[kind] == true),
			reasonKey = str(row.reasonKey),
			nodes = nodes,
		})
	end
	return out
end

local MAIN_ONLY = { keystone = true, polish = true }

-- The branch columns of a direction. `own` = the character's main direction is this one.
local function columns(view: any, dir: any, own: boolean): { ColumnModel }
	local layout = if type(view.layout) == "table" then view.layout else {}
	local side = if type(layout.side) == "table" then layout.side else {}
	local sideMax = num(side.max, 0)
	local sideRows = if type(side.maxRows) == "number" then side.maxRows else nil
	local mainChosen = own and str(view.branch) ~= nil
	local sides = 0
	for _, b in list(dir.branches) do
		if b.state == "side" then
			sides += 1
		end
	end
	local out: { ColumnModel } = {}
	for _, b in list(dir.branches) do
		local state = str(b.state) or "open"
		local isMain = state == "main"
		local dimFrom: number? = nil
		local dimKinds: { [string]: boolean }? = nil
		if state == "locked" or not own then
			-- another direction's branches never open; a locked branch is faded whole
			dimFrom = if state == "locked" then 1 else nil
		elseif state == "side" then
			dimFrom = if sideRows then sideRows + 1 else nil
			dimKinds = MAIN_ONLY
		elseif state == "open" and mainChosen then
			-- it can still become a side branch, unless the side limit is used
			dimFrom = if sides >= sideMax then 1 elseif sideRows then sideRows + 1 else nil
			dimKinds = MAIN_ONLY
		end
		table.insert(out, {
			id = str(b.id) or "",
			state = state,
			main = isMain,
			pickable = own and layout.branchPick == "explicit" and str(view.branch) == nil and state ~= "locked",
			dimFrom = dimFrom,
			rows = rowModels(b.rows, dimFrom, dimKinds),
		})
	end
	return out
end

local function directionModel(view: any, dir: any): DirectionModel
	local own = str(view.dir) == dir.id
	return {
		id = str(dir.id) or "",
		state = str(dir.state) or "open",
		reasonKey = str(dir.reasonKey),
		trunk = rowModels(dir.trunk, if dir.state == "locked" then 1 else nil, nil),
		columns = columns(view, dir, own),
	}
end

local function hasBridge(dir: any): boolean
	local function scan(rows: any): boolean
		for _, row in list(rows) do
			for _, node in list(row.nodes) do
				if isBridge(node) and (node.can == true or num(node.rank, 0) > 0) then
					return true
				end
			end
		end
		return false
	end
	if scan(dir.trunk) then
		return true
	end
	for _, b in list(dir.branches) do
		if scan(b.rows) then
			return true
		end
	end
	return false
end

-- The other direction's trunk while unfolded: rows outside the touch range faded, bridge nodes keep their row lit.
local function touchTrunk(view: any, dir: any, touchRows: number?): { RowModel }
	local layout = if type(view.layout) == "table" then view.layout else {}
	local touch = if type(layout.touch) == "table" then layout.touch else nil
	local from = if touch then num(touch.fromRow, 1) else 1
	local rows = rowModels(dir.trunk, nil, nil)
	for _, row in rows do
		local inTouch = touchRows ~= nil and row.index >= from and row.index < from + touchRows
		local bridge = false
		for _, node in row.nodes do
			bridge = bridge or node.bridge
		end
		row.dim = not inTouch and not bridge
	end
	return rows
end

function TreeLayout.build(view: any, options: Options): Model
	local narrow = options.width < TreeLayout.NARROW
	local dirs = list(view.directions)
	local mainId = str(view.dir)
	local model: Model = {
		mode = if mainId then "tree" else "pick",
		narrow = narrow,
		free = num(view.free, 0),
		spent = num(view.spent, 0),
		dir = mainId,
		branch = str(view.branch),
		touch = str(view.touch),
		cards = {},
		focus = nil,
		shownColumn = nil,
		others = {},
	}
	local layout = if type(view.layout) == "table" then view.layout else {}
	local touch = if type(layout.touch) == "table" then layout.touch else nil
	local focusDir: any = nil
	for _, dir in dirs do
		local id = str(dir.id)
		if not id then
			continue
		end
		local state = str(dir.state) or "open"
		if mainId == nil then
			table.insert(model.cards, {
				id = id,
				state = state,
				locked = state == "locked",
				reasonKey = str(dir.reasonKey),
			})
			if options.preview == id then
				focusDir = dir
			end
		elseif id == mainId then
			focusDir = dir
		else
			-- the touch: shown where it is taken, or on every open direction while it is still free
			local touchRows: number? = nil
			if touch and (state == "touch" or (state == "open" and model.touch == nil)) then
				touchRows = num(touch.rows, 0)
			end
			local expanded = options.expanded ~= nil and options.expanded[id] == true
			table.insert(model.others, {
				id = id,
				state = state,
				locked = state == "locked",
				reasonKey = str(dir.reasonKey),
				touchRows = touchRows,
				bridge = hasBridge(dir),
				trunk = if expanded then touchTrunk(view, dir, touchRows) else nil,
			})
		end
	end
	if focusDir then
		local focus = directionModel(view, focusDir)
		model.focus = focus
		if narrow and #focus.columns > 0 then
			-- the picked segment, else the main branch, else the first
			local shown: string? = nil
			for _, c in focus.columns do
				if c.id == options.tab then
					shown = c.id
				end
			end
			if not shown then
				for _, c in focus.columns do
					if c.main then
						shown = c.id
					end
				end
			end
			model.shownColumn = shown or focus.columns[1].id
		end
	end
	return model
end

-- What the details of a tree node show besides its name (pure; SkillsWindow/Details draws it). `entry` is the node's
-- PathView.tree entry, `maxRank` its rank limit. `head`: the label over the node text ("now" at the limit, "atRank"
-- for the next rank), nil for a one-rank node (owner 2026-12-16: no "Na randze 1" on a node without ranks); `textRank`:
-- the rank the visible text shows; `nowRank`: the bought rank shown under "More" (below the limit only); `soon`: the
-- "Wkrótce" line; `drawbackKey`: the keystone's drawback (red line); `inactiveKey`: why a bought node does not work
-- (never for a "soon" node, which has its own line).
export type Detail = {
	head: ("now" | "atRank")?,
	textRank: number,
	nowRank: number?,
	soon: boolean,
	drawbackKey: string?,
	inactiveKey: string?,
}

function TreeLayout.detail(entry: any, maxRank: number?): Detail
	local e = if type(entry) == "table" then entry else {}
	local rank = num(e.rank, 0)
	local max = math.max(1, num(maxRank, num(e.maxRank, 1)))
	local soon = TreeLayout.isSoon(e)
	local head: ("now" | "atRank")?
	local textRank: number
	local nowRank: number? = nil
	if rank <= 0 then
		head, textRank = "atRank", 1
	elseif rank < max then
		head, textRank, nowRank = "atRank", rank + 1, rank
	else
		head, textRank = "now", rank
	end
	if max <= 1 then
		head = nil
	end
	return {
		head = head,
		textRank = textRank,
		nowRank = nowRank,
		soon = soon,
		drawbackKey = str(e.drawbackKey),
		inactiveKey = if rank > 0
				and e.active == false
				and not soon
			then str(e.inactiveKey) or "paths.node.inactive"
			else nil,
	}
end

-- The "+N" of the skills window's tabs and of the HUD's skills button (audit R01 okno-umiejetnosci P2 / P5): the free
-- points only while something can be bought with them (`canBuy`), nil otherwise (no badge, no green).
function TreeLayout.pointsBadge(free: any, canBuy: boolean): string?
	local n = math.floor(num(free, 0))
	if n <= 0 or not canBuy then
		return nil
	end
	return `+{n}`
end

-- A node of the view by id (the details panel), with the direction and branch it stands in.
function TreeLayout.findNode(view: any, nodeId: string): (any, string?, string?)
	for _, dir in list(view.directions) do
		for _, row in list(dir.trunk) do
			for _, node in list(row.nodes) do
				if node.id == nodeId then
					return node, dir.id, nil
				end
			end
		end
		for _, b in list(dir.branches) do
			for _, row in list(b.rows) do
				for _, node in list(row.nodes) do
					if node.id == nodeId then
						return node, dir.id, b.id
					end
				end
			end
		end
	end
	return nil, nil, nil
end

return TreeLayout
