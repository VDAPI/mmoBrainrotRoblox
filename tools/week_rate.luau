--!strict
-- Weekly ranking points (powroty/rankingi 2026-12-15): 1 point = 1 minute of typical EXP gain on the character's level.
-- The table Data/Leaderboards.WEEK_RATE (EXP per minute of grinding at each level 1..99) comes from the pace model of
-- tests/Balance (Warrior, the hunting-ground kind of each level, Balance.paceAt): monster EXP per kill / seconds per
-- kill (with rest and walking) x 60. Run from the repo root after a balance change of the pace:
--   lune run tools/week_rate.luau          rewrites only the GENERATED block of src/shared/Data/Leaderboards.luau
--   lune run tools/week_rate.luau check    exit 1 when a level is more than tests/weekpoints.spec's tolerance off
-- The table moves with a reason entry in tools/balance_reasons.luau ("Leaderboards:WEEK_RATE*").

local fs = require("@lune/fs")
local process = require("@lune/process")

local B = require("../tests/Balance")
local Leaderboards = require("../src/shared/Data/Leaderboards")

local PATH = "src/shared/Data/Leaderboards.luau"
local TOLERANCE = 0.35 -- a level may drift this far from the model before the table must be generated again

local function model(): { number }
	local out = {}
	for level = 1, 99 do
		local pace = B.paceAt("Warrior", level, { kind = B.kindAt(level) })
		out[level] = math.max(1, math.floor(pace.expPerKill / pace.secondsPerKill * 60 + 0.5))
	end
	return out
end

local rates = model()

if process.args[1] == "check" then
	local bad = {}
	for level, want in rates do
		local have = Leaderboards.WEEK_RATE[level] or 0
		if math.abs(have - want) > want * TOLERANCE then
			table.insert(bad, `{level}: {have} (model {want})`)
		end
	end
	if #bad > 0 then
		print("WEEK_RATE out of date: " .. table.concat(bad, ", "))
		process.exit(1)
	end
	print("WEEK_RATE ok")
	return
end

local lines = {}
local row = {}
for level, rate in rates do
	table.insert(row, tostring(rate))
	if level % 10 == 0 or level == #rates then
		table.insert(lines, "\t" .. table.concat(row, ", ") .. ",")
		row = {}
	end
end
local block = "-- BEGIN GENERATED (lune run tools/week_rate.luau)\nlocal WEEK_RATE: { number } = {\n"
	.. table.concat(lines, "\n")
	.. "\n}\n-- END GENERATED"
local source = fs.readFile(PATH)
local from = string.find(source, "-- BEGIN GENERATED (lune run tools/week_rate.luau)", 1, true)
local to = select(2, string.find(source, "-- END GENERATED", from or 1, true))
if not from or not to then
	error("week_rate: no GENERATED block in " .. PATH)
end
fs.writeFile(PATH, string.sub(source, 1, from - 1) .. block .. string.sub(source, to + 1))
print("WEEK_RATE written (99 levels)")
