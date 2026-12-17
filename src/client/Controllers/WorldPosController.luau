--!strict
-- Keeps UI/WorldPos (open world S1: the server's map, the walked way and the progress along it, the maps kept near):
-- 10 times a second with the prototype on (Data/WorldLayout), on every map change with it off.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local FrameProbe = require(script.Parent.Parent.Util.FrameProbe)
local State = require(script.Parent.Parent.UI.State)
local WorldLayout = require(ReplicatedStorage.Shared.Data.WorldLayout)
local WorldPos = require(script.Parent.Parent.UI.WorldPos)

local WorldPosController = {
	Name = "WorldPosController",
}

local INTERVAL = 0.1

local scope = Fusion.scoped(Fusion)

local function mapNow(): string?
	local map = State.Get({ "character", "location", "map" })
	return if type(map) == "string" then map else nil
end

local function refresh()
	local character = Players.LocalPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	WorldPos.update(mapNow(), if WorldLayout.proto and root then root.Position else nil)
end

function WorldPosController.Start()
	scope:Observer(State.Value({ "character", "location", "map" })):onChange(refresh)
	refresh()
	if not WorldLayout.proto then
		return
	end
	local accumulator = 0
	RunService.Heartbeat:Connect(function(dt: number)
		accumulator += dt
		if accumulator < INTERVAL then
			return
		end
		accumulator = 0
		local probe = FrameProbe.start()
		local ok, err = pcall(function(): any
			refresh()
			return nil
		end)
		if not ok then
			warn("[WorldPosController]", err)
		end
		FrameProbe.stop("WorldPos.refresh", probe)
	end)
end

return WorldPosController
