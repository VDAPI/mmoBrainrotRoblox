--!strict
-- 2026-12-25 (lagi): what the place keeps where every player would download it although only the server uses it, moved
-- to ServerStorage as the server starts (the place itself is not changed):
--   * the kit's models only the server copies (Logic/ServerModels): ServerStorage.ServerKit.<folder>.<name>, where
--     Util/KitAssets looks first; an empty Folder of the name stays in Assets.Kit, since both sides ask whether the
--     model is there (Util/TownModels.present);
--   * Assets.Npcs while NpcLooks.USE_MODELS is off, but for the wagons the server puts in the world;
--   * Workspace.RuchDoPublikacji, the source of motions published long ago (Data/Locomotion plays them by their ids).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

local KitAssets = require(ReplicatedStorage.Shared.Util.KitAssets)
local NpcLooks = require(ReplicatedStorage.Shared.Data.NpcLooks)
local ServerModels = require(ReplicatedStorage.Shared.Logic.ServerModels)

local ServerOnly = {}

local NPC_KEPT = { quest_wagon = true, wanderer_caravan = true } -- World/QuestWagon, WanderingMerchantService

local function folderIn(parent: Instance, name: string): Instance
	local found = parent:FindFirstChild(name)
	if found then
		return found
	end
	local made = Instance.new("Folder")
	made.Name = name
	made.Parent = parent
	return made
end

-- Moves them (once, before the services start); returns how many instances the players no longer get.
function ServerOnly.apply(): number
	local saved = 0
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local kit = assets and assets:FindFirstChild("Kit")
	if kit then
		local store = folderIn(ServerStorage, KitAssets.SERVER_KIT)
		for _, name in ServerModels.names() do
			local prefix = string.split(name, "_")[1]
			local sub = kit:FindFirstChild(prefix)
			local model = sub and sub:FindFirstChild(name)
			if sub and model and model:IsA("Model") then
				saved += #model:GetDescendants()
				local marker = Instance.new("Folder") -- first: the name is never missing
				marker.Name = name
				marker.Parent = sub
				model.Parent = folderIn(store, prefix)
			end
		end
	end
	local npcs = assets and assets:FindFirstChild("Npcs")
	if npcs and not NpcLooks.USE_MODELS then
		local store = folderIn(ServerStorage, "ServerNpcs")
		for _, model in npcs:GetChildren() do
			if not NPC_KEPT[model.Name] then
				saved += #model:GetDescendants() + 1
				model.Parent = store
			end
		end
	end
	local motions = Workspace:FindFirstChild("RuchDoPublikacji")
	if motions then
		saved += #motions:GetDescendants() + 1
		motions.Parent = ServerStorage
	end
	return saved
end

return ServerOnly
