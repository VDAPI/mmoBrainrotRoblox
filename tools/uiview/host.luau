--!nocheck
-- The whole game in one process: the real server services and the real client, joined by their remotes. Lets a script
-- open any window with real data and paint it (docs/JAK-DODAC.md "Podgląd interfejsu bez Studio").
local newServer = require("./server")
local newClient = require("./boot")

local function pathOf(inst)
	local parts = {}
	while inst and inst.Parent do
		table.insert(parts, 1, inst.Name)
		inst = inst.Parent
	end
	return parts
end

return function(opts)
	local server = newServer()
	local out = { server = server }
	local client
	local serverPlayer

	-- values cross between the two worlds the way remotes copy them: tables by value, instances by path
	local function carry(value, toServer, depth)
		if type(value) ~= "table" then
			return value
		end
		local from = (if toServer then client.Fake else server.Fake)
		local to = (if toServer then server.Fake else client.Fake)
		local kind = from.TYPE[value]
		if kind == "Instance" then
			local target = to.game
			for _, name in pathOf(value) do
				target = target and target:FindFirstChild(name)
			end
			return target
		elseif kind == "EnumItem" then
			return to.Enum[tostring(value.EnumType)][value.Name]
		elseif kind then
			return value
		elseif (depth or 0) > 40 then
			return nil
		end
		local copy = {}
		for k, v in value do
			copy[k] = carry(v, toServer, (depth or 0) + 1)
		end
		return copy
	end
	local function carryAll(toServer, ...)
		local packed = table.pack(...)
		for i = 1, packed.n do
			packed[i] = carry(packed[i], toServer)
		end
		return packed
	end
	local pending = {}

	local Signal = server.require(server.RS.Packages.Signal)
	local all = setmetatable({}, {
		__index = function()
			return true
		end,
	})
	local function none() end
	server.start({
		["src/server/World/WorldBuilder.luau"] = {
			FLOOR_TOP = 0,
			built = all,
			landBuilt = all,
			placements = {},
			portals = {},
			partCounts = {},
			late = {},
			lateSeconds = {},
			wanted = {},
			waiting = {},
			mapWork = {},
			longestRun = { seconds = 0, map = "" },
			timing = { started = 0, startup = 0, late = 0, lateWork = 0, ready = 0 },
			MapBuilt = Signal.new(),
			build = none,
			buildLate = none,
			rebuild = none,
			clearTerrain = none,
			collect = none,
			auditInvisible = none,
		},
	})
	local function stepServer(n, dt)
		for _ = 1, n do
			server.Fake.step(dt or 0.25)
		end
	end
	out.stepServer = stepServer
	local quiet = { "MonsterService", "NpcService", "GatherService" }
	for _, name in quiet do
		local module = server.server.Services:FindFirstChild(name)
		if module then
			local service = server.require(module)
			if name == "MonsterService" then
				service.Start = none
			elseif name == "NpcService" then
				service.Near = function()
					return true
				end
			end
		end
	end
	for _ = 1, 200 do
		stepServer(1)
		if server.registry then
			break
		end
	end
	local folder = server.RS:FindFirstChild("Remotes")
	local sends = {
		FireClient = function(remote, _, ...)
			table.insert(pending, { remote.Name, table.pack(...) })
		end,
		FireAllClients = function(remote, ...)
			table.insert(pending, { remote.Name, table.pack(...) })
		end,
	}
	for _, remote in folder:GetChildren() do
		rawset(remote, "_methods", sends)
	end

	-- the client
	client = newClient(opts)
	out.client = client
	local Defs = client.require(client.RS.Shared.Net.Definitions)
	for name, def in Defs do
		local remote = folder:FindFirstChild(name)
		if def.kind == "event" then
			rawset(client.remotes[name], "_methods", {
				FireServer = function(_, ...)
					local args = carryAll(true, ...)
					server.Fake.fire(server.Fake.event(remote, "OnServerEvent"), serverPlayer, table.unpack(args, 1, args.n))
				end,
			})
		else
			rawset(client.remotes[name], "_methods", {
				InvokeServer = function(_, ...)
					local args = carryAll(true, ...)
					local results
					server.Fake.task.spawn(function()
						local handler = rawget(remote, "_props").OnServerInvoke
						if handler then
							results = table.pack(handler(serverPlayer, table.unpack(args, 1, args.n)))
						else
							results = table.pack(false, "error.internal")
						end
					end)
					local waited = 0
					while results == nil and waited < 200 do
						waited += 1
						client.Fake.task.wait()
					end
					results = results or table.pack(false, "error.network")
					local back = carryAll(false, table.unpack(results, 1, results.n))
					return table.unpack(back, 1, back.n)
				end,
			})
		end
	end

	function out.flush()
		local list = pending
		pending = {}
		for _, item in list do
			-- Roblox keeps an event for a client that does not listen yet
			local event = client.Fake.event(client.remotes[item[1]], "OnClientEvent")
			if #rawget(event, "_c") == 0 then
				table.insert(pending, item)
				continue
			end
			local args = carryAll(false, table.unpack(item[2], 1, item[2].n))
			client.fire(item[1], table.unpack(args, 1, args.n))
		end
	end
	function out.run(seconds, dt)
		dt = dt or 0.1
		local n = math.ceil(seconds / dt)
		for i = 1, n do
			server.Fake.step(dt)
			out.flush()
			client.Fake.step(dt)
		end
	end
	function out.join()
		local Fake = server.Fake
		local players = Fake.game:GetService("Players")
		local player = Fake.new("Player")
		player.Name = "VDaPi"
		player.DisplayName = "VDaPi"
		player.UserId = 1
		serverPlayer = player
		out.player = player
		local char = Fake.new("Model")
		char.Name = "VDaPi"
		local root = Fake.new("Part")
		root.Name = "HumanoidRootPart"
		root.Parent = char
		local hum = Fake.new("Humanoid")
		hum.Parent = char
		char.PrimaryPart = root
		out.character = char
		player.Parent = players
		Fake.fire(Fake.event(players, "PlayerAdded"), player)
	end
	-- calls a remote as the player and returns the server's answer
	function out.invoke(name, ...)
		local args = table.pack(...)
		local results
		server.Fake.task.spawn(function()
			local handler = rawget(folder:FindFirstChild(name), "_props").OnServerInvoke
			results = table.pack(handler(serverPlayer, table.unpack(args, 1, args.n)))
		end)
		for _ = 1, 100 do
			if results then
				break
			end
			out.run(0.1)
		end
		if results then
			return table.unpack(results, 1, results.n)
		end
		return nil, "timeout"
	end
	function out.admin(command, ...)
		local ok, key, extra = out.invoke("AdminRun", command, { ... })
		if not ok then
			print("admin", command, key, extra)
		end
		return ok, key
	end
	return out
end
