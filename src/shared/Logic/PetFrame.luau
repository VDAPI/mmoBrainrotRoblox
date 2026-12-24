--!strict
-- D1 (owner 2026-12-22: "I don't see a preview of the companions"): how a preview frames a pet (client/Anim/PetActor):
-- the point the camera looks at and how far it stands. Pure, in studs in the pet root's space (feet at y = 0, front -Z);
-- tests/petframe.spec looks through that camera at every pet's rig while it stands, sits and beats its wings.
--   * "whole": as large as it goes without ever leaving the frame while the player turns it: its longest side takes
--     WIDTH of the frame's width, or its height HEIGHT of the frame's height, whichever comes first;
--   * "bust": its head and neck; the head's own place follows the motion (a sit raises it).

local PreviewOrbit = require("./PreviewOrbit")

local PetFrame = {}

export type View = "whole" | "bust"
export type Vec = { number }

PetFrame.WIDTH = 0.82
PetFrame.HEIGHT = 0.6
PetFrame.SAT = 1.8 -- a sitting quadruped lays its tail out: at least this many of its heights long
PetFrame.SPREAD = 1.36 -- a long animal with wings beats them flat: this many of its resting widths (postac.pet_smok)
PetFrame.BUST = 0.86 -- of the smaller side of a tile
PetFrame.CREST = 0.36 -- a bust reaches at least this many of the pet's heights up from the head's joint (a dragon's
-- horns are low and its snout long)
PetFrame.HEAD = "Head" -- the bone a bust looks at (a pet without it, the wisp, is shown whole)
PetFrame.HOVER = 1.4 -- studs a flyer hangs over the preview's floor
PetFrame.BOB = 0.08 -- and how far it bobs

-- A pet's box at rest (`size`), its middle, and its head's joint now (nil: none) and at rest.
export type Pet = { size: Vec, middle: Vec, head: Vec?, headRest: Vec? }

-- The point looked at and the camera's distance at zoom 1.
function PetFrame.aim(pet: Pet, view: View, fov: number, aspect: number): (Vec, number)
	local size, middle = pet.size, pet.middle
	local head, rest = pet.head, pet.headRest
	if view == "bust" and head and rest then
		-- from the head's joint up to the ears or horns
		local above = math.max(middle[2] + size[2] / 2 - rest[2], size[2] * PetFrame.CREST)
		local r = above * 1.05
		local share = PetFrame.BUST
		local distance = PreviewOrbit.fit(r, r, fov, aspect, share, share)
		return { head[1], head[2] + above * 0.1, head[3] - above * 0.35 }, distance
	end
	local longest = math.max(size[1], size[3])
	if size[3] > size[2] then
		longest = math.max(longest, size[2] * PetFrame.SAT) -- a long animal sits down
		if size[1] > size[2] then
			longest = math.max(longest, size[1] * PetFrame.SPREAD)
		end
	end
	local half = longest / 2
	local tall = if view == "bust" then PetFrame.WIDTH else PetFrame.HEIGHT -- (a small tile has no room to spare)
	local distance = PreviewOrbit.fit(half, size[2] / 2, fov, aspect, PetFrame.WIDTH, tall)
	return { middle[1], middle[2], middle[3] }, distance
end

return PetFrame
