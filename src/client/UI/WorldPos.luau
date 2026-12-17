--!strict
-- Where the player is in the open world (S1 prototype, Data/WorldLayout; docs/zespol/swiat/PLAN.md §4), for every
-- client system that blends or keeps detail between maps. Kept by WorldPosController (10 times a second, only with the
-- prototype on); read-only for everybody else.
--
--   WorldPos.Map       Value<string?>   the server's map (character.location.map: RegionWatcherService sets it with
--                                       hysteresis; it changes on a walk without MapTransition, no loading screen)
--   WorldPos.Way       Value<string?>   the walked way (Data/WorldWays id) the character stands on, nil off the ways
--   WorldPos.Progress  Value<number?>   0..1 along that way, from its first point (`from`: a city gate or a region's land) to its last
--                                       (`to`); set only when it moved by PROGRESS_STEP. Data/WorldWays `blend` gives
--                                       the light and music window on the same scale.
--   WorldPos.Near      Value<{string}>  the maps whose client detail stays built (current first, then open maps whose
--                                       square is within Logic/WorldRegions.NEAR studs): DecorController keeps both
--                                       while near the seam.
--   WorldPos.get()     the same as one plain table (no Fusion), for loops that poll.
--   WorldPos.wayInfo(id)  { from, to, blend, switchT } of a way, or nil.
--   WorldPos.onFoot()  inside a map-change handler: true when the change is a walk across the open world (no
--                      loading screen up: a teleport, a portal and a respawn always show MapTransition first), so a
--                      click-to-move or a Go-to walk need not stop.
-- With the prototype off: Map mirrors the state, Way and Progress stay nil, Near is { Map }.
-- The light and music blend (another owner) reads Way + Progress + Map; this module never touches Lighting or sound.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local State = require(script.Parent.State)
local WorldLayout = require(ReplicatedStorage.Shared.Data.WorldLayout)
local WorldRegions = require(ReplicatedStorage.Shared.Logic.WorldRegions)

local scope = Fusion.scoped(Fusion)

local WorldPos = {}

WorldPos.PROGRESS_STEP = 0.002

WorldPos.Map = scope:Value(nil :: string?)
WorldPos.Way = scope:Value(nil :: string?)
WorldPos.Progress = scope:Value(nil :: number?)
WorldPos.Near = scope:Value({} :: { string })

export type Snapshot = { map: string?, way: string?, progress: number?, near: { string } }

local snapshot: Snapshot = { map = nil, way = nil, progress = nil, near = {} }

function WorldPos.get(): Snapshot
	return snapshot
end

-- The map in the replicated state right now (also before WorldPosController saw the change).
function WorldPos.currentMap(): string?
	local map = State.Get({ "character", "location", "map" })
	return if type(map) == "string" then map else nil
end

function WorldPos.wayInfo(id: string): { from: string, to: string, blend: { number }, switchT: number }?
	local geo = WorldRegions.way(id)
	if not geo then
		return nil
	end
	return { from = geo.from, to = geo.to, blend = geo.blend, switchT = geo.switch / math.max(geo.length, 1) }
end

local TRANSIT_ATTRIBUTE = "VaelInTransit" -- WorldController: true from MapTransition(map) to MapTransition(nil)

function WorldPos.onFoot(): boolean
	if not WorldLayout.proto or Players.LocalPlayer:GetAttribute(TRANSIT_ATTRIBUTE) == true then
		return false
	end
	local map = WorldPos.currentMap()
	return map ~= nil and WorldLayout.isOpen(map)
end

local function sameList(a: { string }, b: { string }): boolean
	if #a ~= #b then
		return false
	end
	for i, v in a do
		if b[i] ~= v then
			return false
		end
	end
	return true
end

-- WorldPosController only: the server's map and the character's world position (nil without a character).
function WorldPos.update(map: string?, position: Vector3?)
	local way: string?, progress: number? = nil, nil
	local near: { string } = if map then { map } else {}
	if map and position then
		local place = WorldRegions.locate(position.X, position.Z, map)
		way, progress = place.way, place.t
		near = WorldRegions.near(position.X, position.Z, map)
	end
	if snapshot.map ~= map then
		WorldPos.Map:set(map)
	end
	if snapshot.way ~= way then
		WorldPos.Way:set(way)
	end
	local old = snapshot.progress
	local keep = old ~= nil
		and progress ~= nil
		and math.abs(old - progress) < WorldPos.PROGRESS_STEP
		and snapshot.way == way
	if keep then
		progress = old
	elseif old ~= progress then
		WorldPos.Progress:set(progress)
	end
	if not sameList(snapshot.near, near) then
		WorldPos.Near:set(near)
	else
		near = snapshot.near
	end
	snapshot = { map = map, way = way, progress = progress, near = near }
end

return WorldPos
