--!strict
-- Wybrzeże Mgieł (10–20, yellow; docs/zespol/swiat/PLAN.md §2 v3) on the shared region engine (World/RegionLayout): the
-- shaped terrain of Data/Terrain/coast (the uplands, the dunes, the beach, the sea out to the south edge), every Build of
-- Logic/CoastGen (Port Mgieł's placeholder, the lighthouse, the cove, the wreck, the bridge, rocks, pines), signposts,
-- nodes and the sketch. This file adds the zones and the respawn points. The rim's invisible walls along the north
-- edge leave Mill Vale's square alone (its own walls hold the seam; World/LandWriter). Built in the background.

local Build = require(script.Parent.Parent.Build)
local RegionLayout = require(script.Parent.Parent.RegionLayout)

return function(ctx: Build.Context)
	RegionLayout.build(ctx, {
		name = "Coast",
		border = Enum.Material.Rock,
		borderHeight = 60,
		signColor = "#8FA3B3",
		clipWalls = true,
	})

	-- Zones (smallest wins): the whole map, the port, the two hunting grounds.
	local hx, hz = ctx.map.size.x / 2, ctx.map.size.z / 2
	Build.zone(ctx, "yellow", "zone.coast.uplands", -hx, -hz, hx, hz)
	Build.zone(ctx, "yellow", "zone.coast.port", -130, 140, 130, 380)
	Build.zone(ctx, "yellow", "zone.coast.crabcove", -640, -60, -290, 170)
	Build.zone(ctx, "yellow", "zone.coast.wreck", 200, 100, 470, 330)

	RegionLayout.respawns(ctx)
end
