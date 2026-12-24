--!strict
-- The shots of the look preview (UI/Components/LookPreview; docs/zespol/kreator/okno/OKNO.md, "Kamera"): how far the
-- camera stands from the figure on each tab of the look picker, how high it looks and from which side, and the way from
-- one shot to the next (0.35 s, a soft start and end, the distance, the height and the side together). Pure; the
-- camera itself is Components/PreviewTurn. Studs; the figure faces -Z with its root in the origin.

local LookShots = {}

export type Shot = {
	distance: number, -- studs from the middle of the figure
	angle: number, -- degrees off the figure's front, towards its right side (the hand with the weapon)
	drop: number, -- a head shot: how far under the middle of the head the camera looks
	whole: boolean, -- the whole figure on its dais instead of the head
}

-- What the figure measures, read off the preview at rest.
export type Figure = {
	head: number, -- the height of the middle of the head
	ground: number, -- the height of the soles
	top: number, -- the highest point of the head with its hair
	scale: number, -- the head's scale (Logic/CharacterLook.bodyScales)
}

-- What stands over the frame: shares of its height (Logic/LookLayout.cover).
export type Cover = { top: number, bottom: number }

LookShots.TABS = table.freeze({ "face", "hair", "beard", "extras", "body" })
-- The creator's: the starting outfits of the class first (Data/StarterOutfits).
LookShots.CREATOR_TABS = table.freeze({ "outfit", "face", "hair", "beard", "extras", "body" })
LookShots.FOV = 40 -- degrees, vertical
LookShots.TIME = 0.35 -- seconds from one shot to another
LookShots.PITCH = math.rad(4) -- the camera a little above what it looks at
-- A frame narrower than this (its width over its height) moves the camera back, so the hair keeps its sides.
LookShots.ASPECT = 0.85
-- Round a whole figure: under the soles (the dais and the buttons over the preview) and over the head.
LookShots.FLOOR = 0.95
LookShots.ROOM = 0.3

LookShots.SHOTS = table.freeze({
	outfit = table.freeze({ distance = 9.4, angle = 25, drop = 0, whole = true }),
	face = table.freeze({ distance = 3.3, angle = 12, drop = 0.3, whole = false }), -- the head and the shoulders
	hair = table.freeze({ distance = 3.8, angle = 38, drop = 0.5, whole = false }), -- all of the hair, its side and ends
	beard = table.freeze({ distance = 3.6, angle = 20, drop = 0.42, whole = false }), -- the head and the chest
	extras = table.freeze({ distance = 3.6, angle = 20, drop = 0.42, whole = false }),
	body = table.freeze({ distance = 9.4, angle = 25, drop = 0, whole = true }),
}) :: { [string]: Shot }

function LookShots.get(tab: string?): Shot
	return LookShots.SHOTS[tab or ""] or LookShots.SHOTS.face
end

-- Whether a tab shows the figure without its outfit's headwear: every one but those with the whole figure.
function LookShots.bareHead(tab: string): boolean
	return not LookShots.get(tab).whole
end

-- The side the camera stands on, as Logic/PreviewOrbit's turn (pi = in front of the figure).
function LookShots.yaw(tab: string?): number
	return math.pi - math.rad(LookShots.get(tab).angle)
end

-- How much of the world a camera `distance` away shows from top to bottom.
function LookShots.shown(distance: number): number
	return 2 * distance * math.tan(math.rad(LookShots.FOV) / 2)
end

-- The height the camera looks at and its distance on `tab`, for this figure in a frame `aspect` (width over height).
-- A larger head takes the camera back with it; a figure taller than the shot does too. What `cover` hides stays clear:
-- of the head and its hair at the top, of a whole figure at both ends (a cut chest may go under the buttons).
function LookShots.view(tab: string?, figure: Figure, aspect: number, cover: Cover?): (number, number)
	local shot = LookShots.get(tab)
	local above = if cover then cover.top else 0
	if not shot.whole then
		local narrow = math.max(1, LookShots.ASPECT / math.max(aspect, 0.1))
		local shown = LookShots.shown(shot.distance) * figure.scale * narrow
		local all = shown / (1 - above)
		local top = figure.head - shot.drop * figure.scale + shown / 2
		return top + above * all - all / 2, shot.distance * figure.scale * narrow / (1 - above)
	end
	local below = if cover then cover.bottom else 0
	local tall = figure.top - figure.ground
	local floor, room = LookShots.FLOOR, LookShots.ROOM
	local shown = math.max(
		LookShots.shown(shot.distance),
		tall + floor + room,
		(tall + room) / (1 - below),
		(tall + floor) / (1 - above),
		tall / (1 - above - below)
	)
	local ground = figure.ground - math.max(floor, below * shown)
	return ground + shown / 2, shot.distance * shown / LookShots.shown(shot.distance)
end

-- How far along the way the camera is `seconds` after a change: 0 to 1, slow at both ends.
function LookShots.ease(seconds: number): number
	local t = math.clamp(seconds / LookShots.TIME, 0, 1)
	return t * t * (3 - 2 * t)
end

-- `from` turned towards `to` by `share`, the short way round.
function LookShots.turn(from: number, to: number, share: number): number
	local d = (to - from + math.pi) % (2 * math.pi) - math.pi
	return from + d * share
end

return table.freeze(LookShots)
