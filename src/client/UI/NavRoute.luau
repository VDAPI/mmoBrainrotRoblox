--!strict
-- Open world S3 (audit R01 nawigacja P3/P4/P6, 2026-12-17): what the guide bar (Hud/NavBar) shows of the whole walk
-- besides UI/NavTarget's distance. NavController writes it; nil everywhere with the open world off (the bar then reads
-- as before: "<target> · <n> m").
--   Eta        seconds of the walk at the character's speed (the whole route, all maps), nil = not shown
--   WarnLevel  the entry level of a land behind a pass on the route when above the character's (soft gate: the route
--              still leads), with that land's map id in WarnMap
--   Wagon      a faster ride: the wagoner of an unlocked outpost on this map (`npc`) when the target's land has one
--              unlocked too and the ride (walk there + ride + walk on) beats walking by Config.Nav.wagonGain seconds;
--              `seconds` that way, `walk` the walk on foot
--   TakeWagon  the bar's "Wagon" button: NavController walks to that wagoner (his window opens with E or a tap there)

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)

local scope = Fusion.scoped(Fusion)

export type Wagon = { npc: string, seconds: number, walk: number }

local NavRoute = {
	Eta = scope:Value(nil :: number?),
	WarnLevel = scope:Value(nil :: number?),
	WarnMap = scope:Value(nil :: string?),
	Wagon = scope:Value(nil :: Wagon?),
	TakeWagon = function() end :: () -> (),
}

function NavRoute.clear()
	NavRoute.Eta:set(nil)
	NavRoute.WarnLevel:set(nil)
	NavRoute.WarnMap:set(nil)
	NavRoute.Wagon:set(nil)
end

return NavRoute
