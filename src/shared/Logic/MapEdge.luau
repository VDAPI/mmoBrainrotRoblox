--!strict
-- Audit R01 P7 (owner 2026-12-15): party members and the quest goal stay visible on the world map. A thing outside
-- the shown part of the map becomes an arrow on the view's edge, on the line from the view's middle to the thing.
-- Pure maths over view pixels (0, 0 = the view's top left; plain numbers, so it runs in Lune).

local MapEdge = {}

export type Placement = {
	inside: boolean, -- the point lies in the view (inset included): no arrow, the map draws the thing itself
	x: number, -- where the arrow sits (the point itself when inside)
	y: number,
	angle: number, -- degrees, 0 = up, clockwise (GuiObject.Rotation of an upward ▲)
	dx: number, -- unit vector from the view's middle towards the point
	dy: number,
}

-- Where the arrow for the point (px, py) goes in a view of width × height, kept `inset` pixels inside the edge.
function MapEdge.place(px: number, py: number, width: number, height: number, inset: number): Placement
	local hx, hy = width / 2, height / 2
	local vx, vy = px - hx, py - hy
	local inside = px >= inset and py >= inset and px <= width - inset and py <= height - inset
	local length = math.sqrt(vx * vx + vy * vy)
	local dx, dy = 0, -1
	if length > 1e-6 then
		dx, dy = vx / length, vy / length
	end
	local angle = math.deg(math.atan2(dx, -dy))
	if inside then
		return { inside = true, x = px, y = py, angle = angle, dx = dx, dy = dy }
	end
	local t = math.huge
	if math.abs(vx) > 1e-6 then
		t = math.min(t, math.max(0, hx - inset) / math.abs(vx))
	end
	if math.abs(vy) > 1e-6 then
		t = math.min(t, math.max(0, hy - inset) / math.abs(vy))
	end
	if t == math.huge then
		t = 0
	end
	return { inside = false, x = hx + vx * t, y = hy + vy * t, angle = angle, dx = dx, dy = dy }
end

-- A canvas pixel's point in the view: (cx, cy) is the canvas pixel in the view's middle, `zoom` the canvas scale.
function MapEdge.toView(
	x: number,
	y: number,
	cx: number,
	cy: number,
	zoom: number,
	width: number,
	height: number
): (number, number)
	return width / 2 + (x - cx) * zoom, height / 2 + (y - cy) * zoom
end

return MapEdge
