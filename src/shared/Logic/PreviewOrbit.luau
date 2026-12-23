--!strict
-- The camera of a 3D preview in the player's hand (owner 2026-12-09, the wardrobe: "it turns by itself and I can do
-- nothing"): the view stands still until the player turns it. Pure: the state of the view (turn, tilt, zoom), what a
-- drag, the mouse wheel and the ◀ ▶ buttons do to it, the ease towards a button's turn and where the camera stands
-- against the point it looks at. UI/Components/PreviewTurn reads the input and moves the camera.
--
-- Turn (yaw) is round the up axis: the camera stands at (sin yaw, ·, cos yaw) from the point, so yaw = pi is in front
-- of a model facing -Z (a character pivoted to CFrame.identity). Dragging right turns the model right (its front goes
-- towards the right of the screen, as if the hand pushed its side), dragging down tilts the view from above.

local PreviewOrbit = {}

export type State = {
	yaw: number, -- radians round the up axis
	goal: number, -- the turn a button eases towards (a drag sets both)
	pitch: number, -- radians above the point looked at
	zoom: number, -- the distance's factor
	zoomGoal: number,
}

export type Limits = {
	tilt: boolean, -- false: a drag only turns
	pitchMin: number,
	pitchMax: number,
	zoomMin: number,
	zoomMax: number,
}

PreviewOrbit.DRAG = 0.012 -- radians per pixel dragged sideways (half a turn in about 260 px)
PreviewOrbit.TILT = 0.006 -- radians per pixel dragged up or down
PreviewOrbit.STEP = math.pi / 4 -- one press of ◀ or ▶
PreviewOrbit.WHEEL = 0.88 -- the distance's factor per wheel notch towards the model
PreviewOrbit.EASE = 10 -- how fast a button's turn and the zoom settle (per second)
PreviewOrbit.LIMITS = table.freeze({
	tilt = true,
	pitchMin = -0.2, -- a little from below
	pitchMax = 1.05, -- about 60 degrees from above
	zoomMin = 0.55,
	zoomMax = 1.45,
}) :: Limits
-- A preview inside a scrolling list (the mount window, the blacksmith): a drag only turns (a finger's vertical drag
-- scrolls the list) and the wheel scrolls the list instead of bringing the camera nearer.
PreviewOrbit.IN_LIST = table.freeze({
	tilt = false,
	pitchMin = PreviewOrbit.LIMITS.pitchMin,
	pitchMax = PreviewOrbit.LIMITS.pitchMax,
	zoomMin = 1,
	zoomMax = 1,
}) :: Limits
PreviewOrbit.FRONT = math.pi -- in front of the model
-- where a character preview starts: its front, a little from its right side (the hand holding the weapon)
PreviewOrbit.THREE_QUARTER = math.pi - 0.5
-- where a mount preview starts: mostly from its right side, a little from the front
PreviewOrbit.SIDE = math.pi - 1
-- the tilt the previews had while they turned by themselves (eye 1.3 above the point at 11 studs)
PreviewOrbit.PITCH = math.atan(1.3 / 11)

function PreviewOrbit.new(yaw: number, pitch: number): State
	return { yaw = yaw, goal = yaw, pitch = pitch, zoom = 1, zoomGoal = 1 }
end

-- A drag of (dx, dy) pixels: turns at once (no ease), tilts within the limits.
function PreviewOrbit.drag(s: State, dx: number, dy: number, limits: Limits?)
	local l = limits or PreviewOrbit.LIMITS
	s.yaw -= dx * PreviewOrbit.DRAG
	s.goal = s.yaw
	if l.tilt then
		s.pitch = math.clamp(s.pitch + dy * PreviewOrbit.TILT, l.pitchMin, l.pitchMax)
	end
end

-- A button's turn by `radians` (positive turns the model to the left), eased from where the last one was heading.
function PreviewOrbit.turn(s: State, radians: number)
	s.goal += radians
end

-- Mouse wheel notches (positive: towards the model), within the limits.
function PreviewOrbit.wheel(s: State, notches: number, limits: Limits?)
	local l = limits or PreviewOrbit.LIMITS
	s.zoomGoal = math.clamp(s.zoomGoal * PreviewOrbit.WHEEL ^ notches, l.zoomMin, l.zoomMax)
end

-- Eases back to `yaw` (the starting view) the short way round, at the starting zoom.
function PreviewOrbit.front(s: State, yaw: number)
	local d = (yaw - s.goal + math.pi) % (2 * math.pi) - math.pi
	s.goal += d
	s.zoomGoal = 1
end

PreviewOrbit.SETTLED = 1e-4 -- closer than this to its goal the turn (radians) or the zoom stops on it

-- One frame of `dt` seconds: the turn and the zoom settle towards their goals (and stop there, so a preview nobody
-- turns stays exactly still and its viewport need not be drawn again).
function PreviewOrbit.step(s: State, dt: number)
	local k = 1 - math.exp(-PreviewOrbit.EASE * math.max(0, dt))
	s.yaw += (s.goal - s.yaw) * k
	s.zoom += (s.zoomGoal - s.zoom) * k
	if math.abs(s.goal - s.yaw) < PreviewOrbit.SETTLED then
		s.yaw = s.goal
	end
	if math.abs(s.zoomGoal - s.zoom) < PreviewOrbit.SETTLED then
		s.zoom = s.zoomGoal
	end
end

-- How far the camera stands from the middle of a thing `halfWidth` x `halfHeight` studs so that it takes at most
-- `width` of the frame's width and `height` of its height (`fov`: the vertical field of view in radians, `aspect`: the
-- frame's width over its height).
function PreviewOrbit.fit(
	halfWidth: number,
	halfHeight: number,
	fov: number,
	aspect: number,
	width: number,
	height: number
): number
	local t = math.tan(fov / 2)
	return math.max(halfHeight / (height * t), halfWidth / (width * t * math.max(aspect, 0.1)))
end

-- How a figure stands in the wardrobe's frame (mock-up R03: the body takes 470 of 560 px): the height the camera looks
-- at and its distance, for a thing whose highest point is `top` and whose middle must keep `half` studs free on both
-- sides. Studs over the figure's root, the soles at SOLE; under them the frame keeps the dais (FLOOR), over the body
-- at least HEAD, over a higher headgear CREST, up to TOP_MAX (a staff may leave the frame, a hat may not). `whole`: a
-- mount, whose own height counts, low or high.
PreviewOrbit.SOLE = -3
PreviewOrbit.FLOOR = 0.6
PreviewOrbit.HEAD = 2.95
PreviewOrbit.CREST = 0.35
PreviewOrbit.TOP_MAX = 4.2

function PreviewOrbit.stand(top: number, half: number, fov: number, aspect: number, whole: boolean?): (number, number)
	local low = PreviewOrbit.SOLE - PreviewOrbit.FLOOR
	local high = top + PreviewOrbit.CREST
	if not whole then
		high = math.clamp(high, PreviewOrbit.HEAD, PreviewOrbit.TOP_MAX)
	end
	local distance = PreviewOrbit.fit(half, (high - low) / 2, fov, aspect, 1, 1)
	-- a frame opened wider for something at the sides keeps most of the spare room over the head
	local spare = distance * math.tan(fov / 2) - (high - low) / 2
	return (low + high) / 2 + spare * 0.3, distance
end

-- Where the camera stands against the point it looks at, `distance` studs away at zoom 1 (`yaw`: another turn than the
-- state's, for a preview that turns its model instead of the camera).
function PreviewOrbit.eye(s: State, distance: number, yaw: number?): (number, number, number)
	local a = yaw or s.yaw
	local d = distance * s.zoom
	local flat = math.cos(s.pitch) * d
	return flat * math.sin(a), math.sin(s.pitch) * d, flat * math.cos(a)
end

return PreviewOrbit
