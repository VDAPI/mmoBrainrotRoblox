--!strict
-- Vaelgrath's Lair (boss 100) on the cave engine (Data/CaveShapes, Logic/CaveDress/DragonLair): glacier walls, the crown
-- of ice spikes and four braziers. In phase 3 the freezing storm hurts everyone who is not standing by a brazier
-- (Entities/BossScripts/vaelgrath uses the same positions; tests/caveterrain.spec compares them with this table).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Build = require(script.Parent.Parent.Build)
local CaveModels = require(ReplicatedStorage.Shared.Util.CaveModels)
local DungeonArena = require(script.Parent.DungeonArena)
local Prefabs = require(script.Parent.Parent.Prefabs)

local BRAZIERS = { { -32, -32 }, { 32, -32 }, { -32, 28 }, { 32, 28 } }

return function(ctx: Build.Context)
	DungeonArena(ctx)
	local models = CaveModels.on(ctx.map.id) -- bossy-R06: the Blender braziers stand here with their own fire and light
	for _, b in BRAZIERS do
		if not models then
			Prefabs.campfire(ctx, b[1], b[2])
		end
		Build.icon(ctx, "brazier", b[1], b[2])
	end
end
