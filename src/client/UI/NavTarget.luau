--!strict
-- Shared client state of the guide (S25, DESIGN §23): the one navigation target (same shape as
-- QuestTrack.Target plus a label), whether the character walks there by itself, the distance and the next map
-- on the way for the HUD bar, and requests for the world map (open centred on something, open a card).
-- NavController writes the live values; the world map, the minimap and the HUD read them.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)

local scope = Fusion.scoped(Fusion)

-- Map-relative target. `npc` makes the guide stop in front of the NPC and face it; `follow` (party member)
-- moves with them; `kind`/`id` say which map card it came from; `labelKey` or `label` name it in the HUD.
export type Target = {
	map: string,
	x: number,
	z: number,
	npc: string?,
	kind: string?,
	id: string?,
	labelKey: string?,
	label: string?,
	follow: number?, -- userId of a party member (S133: or any player streamed in on this map)
	keep: boolean?, -- S133: reaching the target does not end the guide ("Follow player" keeps following)
	via: { { x: number, z: number } }?, -- 2026-12-31: walk along this line (a leading companion's way), not the roads
	seek: boolean?, -- 2026-12-15 (friends "Go to"): a `follow` player not streamed in yet keeps x / z as the goal
}

-- What the world map should show when it opens (or right away when it is open).
export type Focus = {
	map: string?, -- nil = the player's map
	x: number?, -- nil = the player
	z: number?,
	zoom: number?, -- zoom index (0: the whole world)
	card: { kind: string, id: string }?,
}

local target = scope:Value(nil :: Target?)
-- The target is only the story guide's suggestion (NavController.Suggest), not a place the player chose.
local suggested = scope:Value(false)

return {
	Target = target,
	Suggested = suggested,
	-- Owner 2026-12-29: the guide bar (Hud/NavBar) shows for a target the player chose.
	Shown = scope:Computed(function(use): boolean
		return use(target) ~= nil and not use(suggested)
	end),
	Walking = scope:Value(false),
	-- Studs to the target (or to the portal on the way) and the next map when the target is elsewhere.
	Distance = scope:Value(nil :: number?),
	Via = scope:Value(nil :: string?),
	-- Owner 2026-12-07: the enemy the character runs to after a click (TargetController), for the HUD pill; nil when
	-- no run goes on.
	Approach = scope:Value(nil :: string?),
	-- /navdebug line (points, recomputes per minute); nil = off.
	Debug = scope:Value(nil :: string?),
	MapFocus = scope:Value(nil :: Focus?),
}
