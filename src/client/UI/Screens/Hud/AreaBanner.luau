--!strict
-- Small banner at the top when entering a monster area (S20, DESIGN §3.6): "Bandits' Road · 9–14" in the
-- level difference colour, 2.5 s. S33: the hunting ground profile's icon after it and its name below.
-- UI plan package B (owner 2026-11-10, owner question 4): the name and the levels only, 3 s, as one of UI/Notify's
-- banners.
-- HUD R02 komunikaty P4 (one entry banner): Hud/ZoneBanner owns the entry banner now and watches AreaState.Banner
-- itself (the area's name, "Lv 34–39" and the zone's chip in one line without a box), so entering a hunting ground no
-- longer shows two banners one after the other. The HUD still mounts this (an empty folder): Hud/init is unchanged.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)

type Scope = Fusion.Scope<typeof(Fusion)>

local function AreaBanner(scope: Scope): Instance
	return scope:New("Folder")({ Name = "AreaBanner" })
end

return AreaBanner
