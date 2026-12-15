--!strict
-- Drzewka 2.0 (docs/zespol/drzewka/KONTRAKT.md): the shape of one class tree, read straight from its data file (works
-- before the engine reads the TreeDef). Usage: lune run tools/tree_check.luau <Class> (default Warrior). Checks:
--   - unique node ids (<direction>_<name>), rows by rising level, `need` rising inside a part, keystone rows hold
--     keystones with drawbackKey, polish only after a keystone, choice rows hold 2+ nodes;
--   - the points (layout.pointsEvery, default 2 per level from layout.chooseLevel; 5 at 10, 30 at 60, 50 at 100): the
--     trunk + the most expensive main branch <= points at 100; trunk + main branch up to its keystone <= points at 60;
--     everything one character could hold (trunk, main, a side branch's first side.maxRows rows, touch rows of the
--     dearest other direction) > points at 100 (nobody buys it all);
--   - every text key (node name / desc / drawback / variant desc, direction and branch name / desc, weapon label) in
--     pl and en; a Polish description over 60 characters (NodeText.LONG) needs a `.short` line in both;
--   - reference builds: known node ids, each spends at most the points at 100 (prints the total).
-- A polish row with 2+ nodes counts as a choice (PROJEKT: the 80 row is 1 of 2). Skill nodes whose skill is missing
-- in Data/Skills are only reported (another session may add the skill). Exit code 1 on any error.

local process = require("@lune/process")

local classId = process.args[1] or "Warrior"
local tree: any = require(`../src/shared/Data/Paths/{classId}`)
local pl: { [string]: string } = require("../src/shared/Data/Localization/pl") :: any
local en: { [string]: string } = require("../src/shared/Data/Localization/en") :: any
local Skills: any = require("../src/shared/Data/Skills")

local errors: { string } = {}
local notes: { string } = {}
local function fail(text: string)
	table.insert(errors, text)
end
local function note(text: string)
	table.insert(notes, text)
end

if type(tree) ~= "table" or type(tree.layout) ~= "table" or type(tree.directions) ~= "table" then
	print(`{classId}: the file does not return a TreeDef (no layout / directions)`)
	process.exit(1)
end

local layout = tree.layout
local every = layout.pointsEvery or 2
local chooseLevel = layout.chooseLevel or 10
-- Progression: 1 point per `every` levels (5 at 10 with every 2) plus layout.pointsBonus
local function pointsAt(level: number): number
	local base = math.floor(level / every)
	if level >= chooseLevel then
		base += layout.pointsBonus or 0
	end
	return base
end

local function key(k: string?, where: string)
	if k == nil then
		fail(`{where}: no text key`)
		return
	end
	if pl[k] == nil then
		fail(`{where}: {k} missing in pl`)
	end
	if en[k] == nil then
		fail(`{where}: {k} missing in en`)
	end
end

local LONG = 60
local function descKey(k: string, where: string)
	key(k, where)
	local text = pl[k]
	if text and (utf8.len(text) or 0) > LONG then
		local short = string.gsub(k, "%.desc$", ".short")
		if pl[short] == nil or en[short] == nil then
			fail(`{where}: {k} has {utf8.len(text)} > {LONG} characters and no .short in pl and en`)
		end
	end
	for lang, texts in { pl = pl, en = en } :: { [string]: { [string]: string } } do
		local t = texts[k]
		if t and string.find(t, "—", 1, true) then
			fail(`{where}: {lang} {k} has an em dash`)
		end
	end
end

local ids: { [string]: boolean } = {}
local nodeById: { [string]: any } = {}
local nodeDir: { [string]: string } = {}

local function cost(n: any): number
	return (n.cost or 1) * n.maxRank
end

-- the most a part may hold: a choice row (or a polish row with 2+ nodes) its dearest node, other rows all nodes
local function rowMax(row: any): number
	local choice = row.kind == "choice" or (row.kind == "polish" and #row.nodes >= 2)
	local total, best = 0, 0
	for _, n in row.nodes do
		total += cost(n)
		best = math.max(best, cost(n))
	end
	return if choice then best else total
end

local nodeWhere: { [string]: { dir: string, branch: string?, row: number, choice: boolean } } = {}

local function checkRows(rows: { any }, where: string, isBranch: boolean, dirId: string, branchId: string?): { number }
	local sums: { number } = {}
	local lastLevel, lastNeed = -1, -1
	local keystone = false
	local spent = 0
	for i, row in rows do
		local here = `{where} row {i} (lv {row.level})`
		if row.level <= lastLevel then
			fail(`{here}: level does not rise`)
		end
		local scope = row.needScope or (if isBranch and i > 1 then "branch" else "trunk")
		if scope == (if isBranch then "branch" else "trunk") then
			if row.need <= lastNeed and i > 1 then
				fail(`{here}: need {row.need} does not rise`)
			end
			if row.need > spent then
				fail(`{here}: need {row.need} > {spent} points the lower rows can hold`)
			end
			lastNeed = row.need
		end
		lastLevel = row.level
		if #row.nodes == 0 then
			fail(`{here}: no nodes`)
		end
		if row.kind == "choice" and #row.nodes < 2 then
			fail(`{here}: a choice with {#row.nodes} node`)
		end
		if row.kind == "keystone" then
			if not isBranch then
				fail(`{here}: keystone in the trunk`)
			end
			keystone = true
		elseif row.kind == "polish" and not keystone then
			fail(`{here}: polish before the keystone`)
		end
		for _, n in row.nodes do
			if ids[n.id] then
				fail(`{here}: duplicate id {n.id}`)
			end
			ids[n.id] = true
			nodeById[n.id] = n
			nodeDir[n.id] = dirId
			nodeWhere[n.id] = {
				dir = dirId,
				branch = branchId,
				row = i,
				choice = row.kind == "choice" or (row.kind == "polish" and #row.nodes >= 2),
			}
			if string.sub(n.id, 1, #dirId + 1) ~= dirId .. "_" then
				fail(`{here}: id {n.id} does not start with {dirId}_`)
			end
			if row.kind == "keystone" then
				if n.kind ~= "keystone" then
					fail(`{here}: {n.id} in a keystone row has kind {n.kind}`)
				end
				if type(n.drawbackKey) ~= "string" then
					fail(`{here}: keystone {n.id} has no drawbackKey`)
				else
					descKey(n.drawbackKey, n.id)
				end
			end
			if row.kind == "skill" and n.kind ~= "skill" then
				fail(`{here}: {n.id} in a skill row has kind {n.kind}`)
			end
			if n.kind == "skill" then
				if Skills.get(n.skill) == nil then
					note(`{n.id}: skill {n.skill} not in Data/Skills yet (texts {n.nameKey} not checked)`)
				else
					key(n.nameKey, n.id)
					key(n.descKey, n.id)
				end
			else
				key(n.nameKey, n.id)
				descKey(n.descKey, n.id)
			end
			for _, v in n.variants or {} do
				if v.descKey then
					descKey(v.descKey, n.id)
				end
			end
			if n.maxRank < 1 or n.maxRank > 5 then
				fail(`{here}: {n.id} maxRank {n.maxRank}`)
			end
		end
		spent += rowMax(row)
		sums[i] = spent
	end
	return sums
end

local touchRows = if layout.touch then layout.touch.rows else 0
local sideRows = layout.side.maxRows or math.huge
local P60, P100 = pointsAt(60), pointsAt(100)
local trunkOf: { [string]: number } = {}
local touchOf: { [string]: number } = {}
local report: { string } = {}

for _, dir in tree.directions do
	key(dir.nameKey, dir.id)
	key(dir.descKey, dir.id)
	local trunkSums = checkRows(dir.trunk, dir.id, false, dir.id)
	trunkOf[dir.id] = trunkSums[#trunkSums] or 0
	touchOf[dir.id] = if touchRows > 0 then trunkSums[math.min(touchRows, #trunkSums)] or 0 else 0
	local seen: { [string]: boolean } = {}
	for _, br in dir.branches do
		if seen[br.id] then
			fail(`{dir.id}: two branches {br.id}`)
		end
		seen[br.id] = true
		key(br.nameKey, `{dir.id}.{br.id}`)
		key(br.descKey, `{dir.id}.{br.id}`)
		if br.weaponLabel then
			key(br.weaponLabel, `{dir.id}.{br.id} weaponLabel`)
		end
		local sums = checkRows(br.rows, `{dir.id}.{br.id}`, true, dir.id, br.id)
		br._full = sums[#sums] or 0
		br._side = sums[math.min(sideRows, #sums)] or 0
		local toKeystone = 0
		for i, row in br.rows do
			if row.kind == "keystone" then
				toKeystone = sums[i]
			end
		end
		br._keystone = toKeystone
	end
end

for _, dir in tree.directions do
	local trunk = trunkOf[dir.id]
	local touch = 0
	for other, t in touchOf do
		if other ~= dir.id then
			touch = math.max(touch, t)
		end
	end
	for _, main in dir.branches do
		local side = 0
		for _, br in dir.branches do
			if br ~= main then
				side = math.max(side, br._side)
			end
		end
		local mainTotal = trunk + main._full
		local at60 = trunk + main._keystone
		local all = mainTotal + side * math.min(layout.side.max, #dir.branches - 1) + touch
		table.insert(
			report,
			`{dir.id}.{main.id}: trunk {trunk} + main {main._full} = {mainTotal} (<= {P100}), to keystone {at60} (<= {P60}), everything {all} (> {P100})`
		)
		if mainTotal > P100 then
			fail(`{dir.id}.{main.id}: trunk + main {mainTotal} > {P100} points at 100`)
		end
		if at60 > P60 then
			fail(`{dir.id}.{main.id}: trunk + main to the keystone {at60} > {P60} points at 60`)
		end
		if all <= P100 then
			fail(`{dir.id}.{main.id}: everything ({all}) fits in {P100} points`)
		end
	end
end

-- reference builds
for _, dir in tree.directions do
	local builds: { any } = {}
	for _, b in dir.reference or {} do
		table.insert(builds, b)
	end
	for _, br in dir.branches do
		for _, b in br.reference or {} do
			table.insert(builds, b)
		end
	end
	for _, b in builds do
		local total = 0
		for _, entry in b.nodes do
			local n = nodeById[entry[1]]
			if n == nil then
				fail(`build {dir.id}.{b.id}: unknown node {entry[1]}`)
			else
				if entry[2] > n.maxRank then
					fail(`build {dir.id}.{b.id}: {entry[1]} rank {entry[2]} > {n.maxRank}`)
				end
				total += entry[2] * (n.cost or 1)
			end
		end
		-- the rules of one character: own direction, one main branch, one side branch (first rows), one touched
		-- direction (first rows), one node per choice row
		local picked: { [string]: string } = {}
		local main: string?, side: string?, touched: string? = nil, nil, nil
		for _, entry in b.nodes do
			local w = nodeWhere[entry[1]]
			if w then
				local rowKey = `{w.dir}.{w.branch or "trunk"}.{w.row}`
				if w.choice and picked[rowKey] and picked[rowKey] ~= entry[1] then
					fail(`build {dir.id}.{b.id}: {entry[1]} and {picked[rowKey]} share a choice row`)
				end
				picked[rowKey] = entry[1]
				if w.dir ~= dir.id then
					if w.branch ~= nil or w.row > touchRows then
						fail(`build {dir.id}.{b.id}: {entry[1]} is beyond the touch of {w.dir}`)
					end
					if touched and touched ~= w.dir then
						fail(`build {dir.id}.{b.id}: touches {touched} and {w.dir}`)
					end
					touched = w.dir
				elseif w.branch ~= nil then
					if main == nil then
						main = w.branch
					elseif w.branch ~= main then
						if side and side ~= w.branch then
							fail(`build {dir.id}.{b.id}: two side branches {side} and {w.branch}`)
						end
						side = w.branch
						if w.row > sideRows then
							fail(`build {dir.id}.{b.id}: {entry[1]} is beyond the side rows`)
						end
					end
				end
			end
		end
		table.insert(report, `build {dir.id}.{b.id}: {total} points (main {main}, side {side}, touch {touched})`)
		if total > P100 then
			fail(`build {dir.id}.{b.id}: {total} > {P100} points`)
		end
	end
end

local count = 0
for _ in ids do
	count += 1
end
print(`{classId}: {count} nodes, points at 60 = {P60}, at 100 = {P100}`)
for _, line in report do
	print("  " .. line)
end
for _, line in notes do
	print("  note: " .. line)
end
if #errors > 0 then
	for _, line in errors do
		print("  ERROR: " .. line)
	end
	process.exit(1)
end
print("  ok")
