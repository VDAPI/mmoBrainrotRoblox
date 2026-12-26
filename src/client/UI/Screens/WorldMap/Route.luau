--!strict
-- The way to the goal on the one world's map (owner 2026-12-25): the guide's target, else the led quest's one, over
-- the same roads the character walks (Logic/MapRoute). Found in slices of a frame, again when the goal changes or the
-- character has gone on; the window draws `lines()` as dots (WorldMap/World).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local MapRoute = require(ReplicatedStorage.Shared.Logic.MapRoute)
local MapSketch = require(script.Parent.Parent.Parent.MapSketch)
local RoadNet = require(ReplicatedStorage.Shared.Logic.RoadNet)
local WorldLayout = require(ReplicatedStorage.Shared.Data.WorldLayout)
local WorldMapView = require(ReplicatedStorage.Shared.Logic.WorldMapView)

local Route = {}

export type Place = { map: string, x: number, z: number }
export type Api = {
	-- The way asked for now; `to` nil = none.
	follow: (from: Place?, to: Place?, level: number) -> (),
	-- The ways over the open world as lines of world points.
	lines: () -> { { { number } } },
}

local SLICE = 0.002 -- seconds of work a frame
local AGAIN = 60 -- studs the character or the goal moves before the way is found again

local function moved(a: Place?, b: Place?): boolean
	if a == nil or b == nil then
		return a ~= b
	end
	return a.map ~= b.map or (a.x - b.x) ^ 2 + (a.z - b.z) ^ 2 > AGAIN ^ 2
end

-- The parts of a route on the open maps, in world studs (a way through a cave is a gap).
local function linesOf(points: { MapRoute.Waypoint }): { { { number } } }
	local out: { { { number } } } = {}
	local line: { { number } } = {}
	local function close()
		if #line > 1 then
			table.insert(out, line)
		end
		line = {}
	end
	for _, point in points do
		local x, z = nil, nil
		if WorldLayout.isOpen(point.map) then
			x, z = WorldMapView.toWorld(point.map, point.x, point.z)
		end
		if x and z then
			table.insert(line, { x, z })
		else
			close()
		end
	end
	close()
	return out
end

-- `onReady`: a new way is there (or none any more).
function Route.new(scope: { any }, onReady: () -> ()): Api
	local from: Place?, to: Place? = nil, nil
	local found: { { { number } } } = {}
	local token = 0
	table.insert(scope, function()
		token += 1 -- the window closed: a search on its way stops
	end)
	return {
		follow = function(nextFrom, nextTo, level)
			if not moved(from, nextFrom) and not moved(to, nextTo) then
				return
			end
			from, to = nextFrom, nextTo
			token += 1
			local mine = token
			if not nextFrom or not nextTo then
				found = {}
				onReady()
				return
			end
			task.spawn(function()
				while RoadNet.busy() do
					task.wait(0.1)
				end
				local since = os.clock()
				local ok, points = pcall(MapRoute.route, nextFrom, nextTo, MapSketch.isBuilt, level, function()
					if os.clock() - since > SLICE then
						task.wait()
						since = os.clock()
					end
				end)
				if mine ~= token then
					return
				end
				found = if ok and points then linesOf(points) else {}
				onReady()
			end)
		end,
		lines = function()
			return found
		end,
	}
end

return Route
