--!strict
-- Grimrok's keyed moves, written by the hands (see kit.luau): run from the repo root
--   lune run art/zespol/bossy/anim-grimrok/poses.luau /tmp/grimrok_actions.luau && python3 -I art/zespol/bossy/anim-grimrok/wpisz.py /tmp/grimrok_actions.luau
-- It solves the arms and writes the block between the "poses" marks of Data/GrimrokStyle.
local fs = require("@lune/fs")
local process = require("@lune/process")
local Kit: any = require("./kit")

local GUARD: any = {
	py = -0.12,
	pz = 0.02,
	pyaw = -0.22,
	ppitch = 0.12,
	syaw = 0.12,
	spitch = 0.26,
	sroll = 0.02,
	hyaw = 0.1,
	hpitch = -0.32,
	cRu = 0.12,
	cLu = 0.12,
	cRf = 0.12,
	cLf = 0.12,
	aRp = 0.55,
	aRo = 0.55,
	aRy = 0.05,
	eR = 1.15,
	wRp = -0.25,
	aLp = 0.75,
	aLo = 0.45,
	aLy = 0.4,
	eL = 1.3,
	wLp = 0.3,
	fLz = -0.24,
	fLx = -0.06,
	fRz = 0.2,
	fRx = 0.08,
	fRyaw = -0.5,
	fLyaw = -0.1,
	fRp = 0.06,
}
local function over(base: any, o: any): any
	local out = table.clone(base)
	for k, v in o do
		out[k] = v
	end
	return out
end

type Row = { any } -- seg, u, ease, body, hands (nil: the arms as the body says; "same": as the key before)
type Move = { name: string, note: string, head: string, rows: { Row } }
local moves: { Move } = {}
local function move(name: string, note: string, head: string, rows: { Row })
	table.insert(moves, { name = name, note = note, head = head, rows = rows })
end
local G = "GUARD"

for _, m in (require("./ruchy") :: any)(over) do
	move(m[1], m[2], m[3], m[4])
end

local ORDER = {
	"spin",
	"air",
	"tremble",
	"px",
	"py",
	"pz",
	"pyaw",
	"ppitch",
	"proll",
	"syaw",
	"spitch",
	"sroll",
	"hyaw",
	"hpitch",
	"hroll",
	"cRu",
	"cLu",
	"cRf",
	"cLf",
	"aRp",
	"aRo",
	"aRy",
	"aRt",
	"eR",
	"wRp",
	"wRy",
	"wRr",
	"aLp",
	"aLo",
	"aLy",
	"aLt",
	"eL",
	"wLp",
	"fLx",
	"fLy",
	"fLz",
	"fLyaw",
	"fLp",
	"fRx",
	"fRy",
	"fRz",
	"fRyaw",
	"fRp",
}
local ARMS = { "aRp", "aRo", "aRy", "aRt", "eR", "wRp", "wRy", "wRr", "aLp", "aLo", "aLy", "aLt", "eL" }
local function text(pose: any): string
	local list = {}
	for _, k in ORDER do
		local v = pose[k]
		if v ~= nil then
			v = math.round(v * 100) / 100
			if k == "tremble" or k == "air" or k == "spin" then
				v = math.round(pose[k] * 1000) / 1000
			end
			if v == 0 then
				v = 0
			end
			if v ~= (GUARD[k] or 0) then
				table.insert(list, `{k} = {v}`)
			end
		end
	end
	return `gr(\{ {table.concat(list, ", ")} })`
end

local out = {}
for _, m in moves do
	print(m.name)
	local stance = m.head == ""
	table.insert(out, m.note)
	if not stance then
		table.insert(out, `GA.{m.name} = \{ {m.head}, keys = \{`)
	end
	local ref = GUARD
	local last: any = nil
	for _, row in m.rows do
		local seg, u, e, body, hands = row[1], row[2], row[3], row[4], row[5]
		if body == G then
			table.insert(out, `key("{seg}", {u}, "{e}", GR_GUARD),`)
			ref = GUARD
			continue
		end
		local pose = over(GUARD, body)
		-- (a foot rolled onto its toes lifts its ankle, else the toes go under the floor)
		for _, s in { "L", "R" } do
			local roll = pose[`f{s}p`] or 0
			if roll < 0 then
				pose[`f{s}y`] = (pose[`f{s}y`] or 0) - 0.38 * roll
			end
		end
		if hands == "same" then
			for _, k in ARMS do
				pose[k] = last[k]
			end
			hands = nil
		end
		if hands then
			local start = over(ref, hands.from or {})
			pose = Kit.solve(pose, hands, start, `{seg}{u}`)
		end
		for _, k in ARMS do
			pose[k] = pose[k] or 0
		end
		ref, last = pose, pose
		if stance then
			table.insert(out, `local {m.name}: Pose = {text(pose)}`)
		else
			table.insert(out, `key("{seg}", {u}, "{e}", {text(pose)}),`)
		end
	end
	if not stance then
		table.insert(out, "} }\n")
	end
end
fs.writeFile(process.args[1] or "/tmp/grimrok_actions.luau", table.concat(out, "\n") .. "\n")
