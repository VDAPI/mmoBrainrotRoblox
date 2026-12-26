--!strict
-- Server bootstrap: remotes first, then every module in Services/ (Init -> Start).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Net = require(Shared.Net)
local Loader = require(Shared.Util.Loader)

-- Characters are spawned by CharacterService after the player picks one (also set in default.project.json).
Players.CharacterAutoLoads = false

Net.initServer()
-- S127: reserved arena/tournament servers learn their mode before any service starts (WorldService.Init builds only
-- their map and must not yield). World servers return at once.
local ServerMode = require(script:WaitForChild("Arena"):WaitForChild("ServerMode")) :: any
ServerMode.resolve()
-- 2026-12-25 (lagi): the models only the server uses go where no player downloads them
local ServerOnly = require(script:WaitForChild("World"):WaitForChild("ServerOnly")) :: any
local kept, saved = pcall(ServerOnly.apply)
if kept then
	print(`[ServerOnly] {saved} instances kept from the players`)
else
	warn(`[ServerOnly] {saved}`)
end
-- 2026-12-26: the monster models that stand backward in the place face forward before a player gets them
local MonsterFronts = require(script:WaitForChild("World"):WaitForChild("MonsterFronts")) :: any
local faced, turnedModels = pcall(MonsterFronts.apply)
if not faced then
	warn(`[MonsterFronts] {turnedModels}`)
elseif #turnedModels > 0 then
	print(`[MonsterFronts] turned to the front: {table.concat(turnedModels, ", ")}`)
end
Loader.load(script:WaitForChild("Services"), "Server")
