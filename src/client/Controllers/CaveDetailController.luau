--!strict
-- The small decoration of the caves' Blender rooms (Data/CaveModels placements with `fine`: glow-worm stars, moss on the
-- floor and the walls): each client stands it for itself in Workspace.Vaelthorn_CaveDetail while it is on the map, and
-- not at all when the world detail (settings.decor capped by the graphics level) is low. The rest is the server's
-- (World/CaveLayout).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local CaveModels = require(ReplicatedStorage.Shared.Util.CaveModels)
local GraphicsLevel = require(ReplicatedStorage.Shared.Logic.GraphicsLevel)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local State = require(script.Parent.Parent.UI.State)

local CaveDetailController = {
	Name = "CaveDetailController",
}

local TICK = 0.5

local folder: Folder
local shown: string? = nil

-- The map whose decoration should stand now.
local function wanted(): string?
	local mapId = State.Get({ "character", "location", "map" })
	if type(mapId) ~= "string" or not CaveModels.on(mapId) then
		return nil
	end
	local level = GraphicsLevel.detail(
		State.Get({ "account", "settings", "quality" }),
		State.Get({ "account", "settings", "decor" })
	)
	return if level == "low" then nil else mapId
end

local function update()
	local want = wanted()
	if want == shown then
		return
	end
	shown = want
	folder:ClearAllChildren()
	local map = if want then Maps.get(want) else nil
	if want and map then
		local at = map.offset
		CaveModels.place(want, Vector3.new(at.x, at.y, at.z), folder, true)
	end
end

function CaveDetailController.Init()
	folder = Instance.new("Folder")
	folder.Name = "Vaelthorn_CaveDetail"
	folder.Parent = Workspace
end

function CaveDetailController.Start()
	task.spawn(function()
		while true do
			local ok, err = pcall(function()
				update()
			end)
			if not ok then
				warn(`[CaveDetailController] {err}`)
			end
			task.wait(TICK)
		end
	end)
end

return CaveDetailController
