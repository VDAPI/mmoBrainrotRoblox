--!nocheck
-- Keeps one running game and runs the scripts put into <dir>/cmd.luau against it (globals: H, shot, open, close, text,
-- report). Start: lune run tools/uiview/serve.luau <dir> <w> <h> [touch] [class]
local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")
local luau = require("@lune/luau")
local task = require("@lune/task")
local datetime = require("@lune/datetime")
local function clock()
	return datetime.now().unixTimestampMillis / 1000
end
local a = process.args
local dir, w, h, touch, class = a[1], tonumber(a[2]), tonumber(a[3]), a[4] == "touch", a[5] or "Warrior"
local H = require("./host")({ w = w, h = h, touch = touch, side = touch and 44 or nil })
local C = H.client
local env = setmetatable({ H = H, C = C }, { __index = getfenv() })
env.clock = clock
local seen = {}
function env.report(limit)
	for side, F in { server = H.server.Fake, client = C.Fake } do
		for kind, list in { ERR = F.errors, WARN = F.warnings } do
			for _, line in list do
				local key = string.gsub(string.gsub(string.sub(line, 1, 700), "%[Stack Begin%].*", ""), "\n%s*%[C%][^\n]*", "")
				if not seen[key] and not string.find(key, "%] init ") and not string.find(key, "%] start ") and not string.find(key, "did not load") then
					seen[key] = true
					print(side, kind, string.sub(key, 1, limit or 500))
				end
			end
		end
	end
end
-- the loading screens wait for a world that is not built here
function env.gates()
	for _, g in C.Fake.game:GetService("Players").LocalPlayer.PlayerGui:GetChildren() do
		if g.ClassName == "ScreenGui" and string.find(g.Name, "Gate") or string.find(g.Name, "Loading") then
			g.Enabled = false
		end
	end
end
function env.shot(name, back)
	env.gates()
	C.layout.run()
	local tree, problems = C.layout.dump()
	fs.writeFile(`{dir}/{name}.json`, serde.encode("json", { w = w, h = h, tree = tree, back = back }))
	local lines = {}
	for _, p in problems do
		table.insert(lines, if type(p) == "table" then `{p.kind or p[1]}\t{p.path or p[2]}\t{p.text or p[3]}` else tostring(p))
	end
	fs.writeFile(`{dir}/{name}.txt`, table.concat(lines, "\n"))
	print("shot", name, #problems)
end
local WM = nil
function env.wm()
	WM = WM or C.require(C.client.Controllers:FindFirstChild("WindowManager") or C.client.UI.WindowManager)
	return WM
end
function env.open(id, seconds, ...)
	local args = table.pack(...)
	C.Fake.task.spawn(function()
		env.wm().Open(id, table.unpack(args, 1, args.n))
	end)
	H.run(seconds or 1)
end
function env.close(id)
	C.Fake.task.spawn(function()
		env.wm().Close(id)
	end)
	H.run(0.6)
end
H.join()
H.stepServer(4)
C.start()
H.run(3)
print("create", H.invoke("CreateCharacter", 1, class, "Dawidek"))
print("play", H.invoke("PlayCharacter", 1))
H.run(2)
for _, line in { "preset 42 4 5", "gold 1234567", "shards 900", "mats 20", "scrolls 12", "heal" } do
	H.admin(table.unpack(string.split(line, " ")))
end
H.run(4)
print("ready")
while true do
	local file = `{dir}/cmd.luau`
	if fs.isFile(file) then
		local source = fs.readFile(file)
		fs.removeFile(file)
		local t = clock()
		local ok, err = pcall(function()
			luau.load(source, { debugName = "cmd", environment = env, injectGlobals = false })()
		end)
		if not ok then
			print("FAILED", err)
		end
		print(`done {string.format("%.1f", clock() - t)}`)
		fs.writeFile(`{dir}/done`, "")
	end
	task.wait(0.1)
end
