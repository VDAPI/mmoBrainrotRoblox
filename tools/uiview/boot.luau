--!nocheck
-- Mounts the game's client into a Fake and starts its controllers.
local fs = require("@lune/fs")
local newFake = require("./Fake")
local newLayout = require("./Layout")
local roblox = require("@lune/roblox")

return function(opts)
	local Fake = newFake("client")
	local game = Fake.game
	local S = function(n)
		return game:GetService(n)
	end
	local screen = { w = opts.w or 1920, h = opts.h or 1080, top = opts.top or 58, touch = opts.touch, side = opts.side }
	local RS = S("ReplicatedStorage")
	Fake.mount("src/shared", "Shared", RS)
	local packs = Fake.mount("Packages", "Packages", RS)
	local assets = Fake.new("Folder")
	assets.Name = "Assets"
	assets.Parent = RS
	local first = S("ReplicatedFirst")
	Fake.mount("src/first/Gate", "Gate", first)
	local players = S("Players")
	local plr = Fake.new("Player")
	plr.Name = "VDaPi"
	plr.DisplayName = "VDaPi"
	plr.UserId = 1
	plr.Parent = players
	rawget(players, "_props").LocalPlayer = plr
	local pg = Fake.new("PlayerGui")
	pg.Name = "PlayerGui"
	pg.Parent = plr
	local ps = Fake.new("PlayerScripts")
	ps.Name = "PlayerScripts"
	ps.Parent = plr
	local cam = Fake.new("Camera")
	rawget(cam, "_props").ViewportSize = roblox.Vector2.new(screen.w, screen.h)
	cam.Parent = S("Workspace")
	S("Workspace").CurrentCamera = cam
	local terrain = Fake.new("Terrain")
	terrain.Parent = S("Workspace")
	rawget(S("Workspace"), "_props").Terrain = terrain
	local uis = rawget(S("UserInputService"), "_props")
	uis.TouchEnabled = screen.touch == true
	uis.KeyboardEnabled = not screen.touch
	uis.MouseEnabled = not screen.touch
	rawget(S("LocalizationService"), "_props").RobloxLocaleId = opts.lang or "pl-pl"
	local gs = S("GuiService")
	rawset(gs, "_methods", {
		GetGuiInset = function()
			return roblox.Vector2.new(0, screen.top), roblox.Vector2.new(0, 0)
		end,
		IsTenFootInterface = function()
			return false
		end,
	})
	rawget(gs, "_props").TopbarInset = roblox.Rect.new(160, 0, screen.w - 10, screen.top)
	local char = Fake.new("Model")
	char.Name = "VDaPi"
	local root = Fake.new("Part")
	root.Name = "HumanoidRootPart"
	root.Parent = char
	local hum = Fake.new("Humanoid")
	hum.Parent = char
	char.PrimaryPart = root
	char.Parent = S("Workspace")
	rawget(plr, "_props").Character = char
	-- remotes: every one exists; replies come from opts.reply
	local client = Fake.mount("src/client", "Client", ps)
	local require_ = Fake.makeRequire(client)
	local Defs = require_(RS.Shared.Net.Definitions)
	local folder = Fake.new("Folder")
	folder.Name = "Remotes"
	local remotes = {}
	for name, def in Defs do
		local r = Fake.new(if def.kind == "event" then "RemoteEvent" else "RemoteFunction")
		r.Name = name
		r.Parent = folder
		remotes[name] = r
		rawset(r, "_methods", {})
	end
	folder.Parent = RS
	local calls = {}
	local function reply(name)
		return function(_, ...)
			table.insert(calls, name)
			local h = opts.reply and opts.reply[name]
			if h then
				return h(...)
			end
			return false, "error.internal"
		end
	end
	for name, def in Defs do
		if def.kind == "event" then
			rawset(remotes[name], "_methods", { FireServer = reply(name) })
		else
			rawset(remotes[name], "_methods", { InvokeServer = reply(name) })
		end
	end
	for _, c in { "RemoteEvent", "RemoteFunction", "UnreliableRemoteEvent" } do
		Fake.info(c).methods.FireServer = nil
		Fake.info(c).methods.InvokeServer = nil
	end
	local layout = newLayout(Fake, screen)
	table.insert(Fake.onStep, function()
		layout.run()
	end)
	local out = { Fake = Fake, layout = layout, require = require_, client = client, RS = RS, remotes = remotes, screen = screen, calls = calls }
	function out.fire(name, ...)
		Fake.fire(Fake.event(remotes[name], "OnClientEvent"), ...)
	end
	function out.run(seconds, dt)
		local n = math.ceil(seconds / (dt or 1 / 20))
		for _ = 1, n do
			Fake.step(dt or 1 / 20)
		end
	end
	function out.start()
		Fake.task.spawn(function()
			require_(RS.Shared.Net).initClient()
			local Loader = require_(RS.Shared.Util.Loader)
			local reg, failures = Loader.load(client.Controllers, "Client")
			out.registry, out.failures = reg, failures
		end)
	end
	return out
end
