--!strict
-- Film actors (admin /film actors, PROMO-AKTORZY 2026-12-15): server-driven figures that look like players in a promo
-- recording (Admin/FilmActors). Pure: which classes play, where each stands round a boss (its role's angle off the
-- boss-to-leader axis and distance off the boss's body, Data/FilmShots.actors) and the row of the "line" shot.
-- Angles in degrees; positive turns counter-clockwise seen from above (x right, z down the screen).

local FilmActors = {}

export type Spot = { x: number, z: number }

-- The classes of `n` actors in `order`: without the leader's class (`own`) unless `n` is the whole roster, then all.
-- `n` is clamped to 1..#order.
function FilmActors.classes(order: { string }, own: string?, n: number): { string }
	local count = math.clamp(math.floor(n), 1, #order)
	local out: { string } = {}
	local skipOwn = count < #order
	for _, class in order do
		if #out >= count then
			break
		end
		if not (skipOwn and class == own) then
			table.insert(out, class)
		end
	end
	return out
end

-- The spot `distance` studs off the body (`radius`) of a boss at (bx, bz), turned `angle` degrees off the line from
-- the boss towards (tx, tz) (the leader: the side the boss faces). A leader standing on the boss's centre counts as
-- standing to its +z.
function FilmActors.roleSpot(
	bx: number,
	bz: number,
	radius: number,
	tx: number,
	tz: number,
	angle: number,
	distance: number
): Spot
	local dx, dz = tx - bx, tz - bz
	local length = math.sqrt(dx * dx + dz * dz)
	if length < 1e-6 then
		dx, dz, length = 0, 1, 1
	end
	dx, dz = dx / length, dz / length
	local a = math.rad(angle)
	local c, s = math.cos(a), math.sin(a)
	local rx, rz = dx * c + dz * s, -dx * s + dz * c
	local reach = math.max(radius, 0) + math.max(distance, 0)
	return { x = bx + rx * reach, z = bz + rz * reach }
end

-- The row of the "line" shot: `count` spots beside a leader at (cx, cz) facing (fx, fz) (a direction), `gap` studs
-- apart, filling right, left, second right, second left... of the leader (the leader keeps its own spot).
function FilmActors.lineSpots(cx: number, cz: number, fx: number, fz: number, count: number, gap: number): { Spot }
	local length = math.sqrt(fx * fx + fz * fz)
	if length < 1e-6 then
		fx, fz, length = 0, -1, 1
	end
	fx, fz = fx / length, fz / length
	-- the facing's right hand (seen from above with z down: facing -z, the right is +x)
	local rx, rz = -fz, fx
	local out: { Spot } = {}
	for i = 1, math.max(0, math.floor(count)) do
		local step = math.ceil(i / 2) * gap * (if i % 2 == 1 then 1 else -1)
		table.insert(out, { x = cx + rx * step, z = cz + rz * step })
	end
	return out
end

return FilmActors
