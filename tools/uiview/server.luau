--!nocheck
-- The game's real server services in a second Fake: the client's remotes are answered by the real code (shops, quests,
-- mail, ...). The world itself is not built (World/WorldBuilder is a stub).
local newFake = require("./Fake")
local roblox = require("@lune/roblox")
return function()
	local Fake = newFake("server")
	local game = Fake.game
	local S = function(n)
		return game:GetService(n)
	end
	local RS = S("ReplicatedStorage")
	Fake.mount("src/shared", "Shared", RS)
	Fake.mount("Packages", "Packages", RS)
	local assets = Fake.new("Folder")
	assets.Name = "Assets"
	assets.Parent = RS
	local SP = Fake.new("Folder")
	SP.Name = "ServerPackages"
	SP.Parent = S("ServerStorage")
	Fake.mount("ServerPackages/ProfileStore.lua", "ProfileStore", SP)
	local sa = Fake.new("Folder")
	sa.Name = "Assets"
	sa.Parent = S("ServerStorage")
	local terrain = Fake.new("Terrain")
	terrain.Parent = S("Workspace")
	rawget(S("Workspace"), "_props").Terrain = terrain
	local server = Fake.mount("src/server", "Server", S("ServerScriptService"))
	-- ProfileStore in memory
	local function copy(t)
		if type(t) ~= "table" then
			return t
		end
		local o = {}
		for k, v in t do
			o[k] = copy(v)
		end
		return o
	end
	local function reconcile(t, d)
		for k, v in d do
			if t[k] == nil then
				t[k] = copy(v)
			elseif type(v) == "table" and type(t[k]) == "table" then
				reconcile(t[k], v)
			end
		end
	end
	Fake.preload["ServerPackages/ProfileStore.lua"] = {
		DataStoreState = "NoAccess",
		New = function(_, template)
			return {
				StartSessionAsync = function()
					local p = { Data = copy(template), OnSessionEnd = Fake.newSignal(), OnSave = Fake.newSignal(), OnLastSave = Fake.newSignal(), OnAfterSave = Fake.newSignal() }
					function p:AddUserId() end
					function p:Reconcile()
						reconcile(p.Data, template)
					end
					function p:IsActive()
						return true
					end
					function p:Save() end
					function p:EndSession() end
					return p
				end,
				GetAsync = function()
					return nil
				end,
				MessageAsync = function()
					return true
				end,
			}
		end,
	}
	-- the text filter lets everything through
	rawset(S("TextService"), "_methods", {
		FilterStringAsync = function(_, text)
			return {
				GetNonChatStringForBroadcastAsync = function()
					return text
				end,
				GetNonChatStringForUserAsync = function()
					return text
				end,
				GetChatForUserAsync = function()
					return text
				end,
			}
		end,
	})
	local out = { Fake = Fake, RS = RS, server = server, require = Fake.makeRequire(server) }
	function out.start(stubs)
		for file, v in stubs or {} do
			Fake.preload[file] = v
		end
		Fake.task.spawn(function()
			out.require(RS.Shared.Net).initServer()
			out.require(server.Arena.ServerMode).resolve()
			out.registry, out.failures = out.require(RS.Shared.Util.Loader).load(server.Services, "Server")
		end)
	end
	return out
end
