--!strict
-- What the one world's map shows for this character (owner 2026-12-25): which marks of Logic/WorldAtlas (found places,
-- filters, "only recommended", the NPCs' quest marks, the gathering nodes of the maps' sketches), their names and
-- looks, and what a click on one selects. Built again only when one of these changes; the places on screen come from
-- WorldAtlas.layout.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AreaAdvice = require(ReplicatedStorage.Shared.Logic.AreaAdvice)
local Bosses = require(ReplicatedStorage.Shared.Data.Bosses)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local LevelBand = require(ReplicatedStorage.Shared.Logic.LevelBand)
local MapMarkers = require(ReplicatedStorage.Shared.Logic.MapMarkers)
local MapSketch = require(script.Parent.Parent.Parent.MapSketch)
local MapSymbol = require(script.Parent.Parent.Parent.MapSymbol)
local Marks = require(script.Parent.Marks)
local NpcMarks = require(ReplicatedStorage.Shared.Logic.NpcMarks)
local NpcMarkState = require(script.Parent.Parent.Parent.NpcMarkState)
local Outposts = require(ReplicatedStorage.Shared.Data.Outposts)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)
local Wagon = require(ReplicatedStorage.Shared.Logic.Wagon)
local WorldAtlas = require(ReplicatedStorage.Shared.Logic.WorldAtlas)
local WorldMapView = require(ReplicatedStorage.Shared.Logic.WorldMapView)

local Atlas = {}

type Mark = WorldAtlas.Mark

export type Context = {
	level: number,
	hidden: { [string]: boolean }, -- hidden symbol categories (Logic/MapMarkers)
	onlyRecommended: boolean,
	profiles: boolean, -- the hunting ground profiles' pictures
	goal: { map: string, x: number, z: number }?, -- the led quest's target: its place shows even when not found yet
	bossLive: boolean, -- the world boss wakes or fights: its barrow shows and comes first
}

local MAP = UiPalette.map
local LOCKED_COLOR = Theme.tint(MAP.event) -- a pass over the character's level
local BOSS_RING, BOSS_PLATE = Theme.tint(MAP.bossRing), Theme.tint(MAP.bossPlate)
local GOOD_RING, GOOD_PLATE = Theme.Brass.Bright, Theme.tint((LevelBand.COLORS :: any).white) -- a hunting ground for the level
local CITY_RING = Theme.tint(MAP.cityRing)
local NODE_COLORS: { [string]: string } = { vein = MAP.vein, bush = MAP.bush, fishing = MAP.fishing }
local NAME_COLORS: { [string]: Color3 } = {
	land = Theme.tint(MAP.nameLand),
	city = Theme.tint(MAP.nameCity),
	sub = Theme.tint(MAP.nameSub),
}
local PLACE_NAME = Theme.tint(MAP.namePlace)
local EASY_LEVEL = Theme.mix(Theme.tint((LevelBand.COLORS :: any).grey), PLACE_NAME, 0.45)
local BADGE_INK = Theme.tint(MAP.plate)
local BADGE_COUNT = Theme.tint(MAP.cluster)
local OUTPOST_DIM = 0.55 -- a wagon that does not run for the character yet

-- Gathering nodes of the open maps (their sketches, once the server has published them).
local nodesOf: { [string]: { Mark } } = {}
local function nodes(mapId: string): { Mark }
	local known = nodesOf[mapId]
	if known then
		return known
	end
	local out: { Mark } = {}
	local sketch = MapSketch.get(mapId)
	if not sketch then
		return out
	end
	for i, item in sketch.icons do
		local x, z = WorldMapView.toWorld(mapId, item.x, item.z)
		if item.t == "node" and item.id and x and z then
			table.insert(out, {
				key = `node:{mapId}:{i}`,
				kind = "node" :: WorldAtlas.Kind,
				id = item.id,
				map = mapId,
				x = x,
				z = z,
				nameKey = "",
				tier = 3,
				weight = 5,
				category = "node",
				art = UiArt.mapIcon("node", string.match(item.id, "^(%a+)_") or "vein"),
				named = false,
			})
		end
	end
	nodesOf[mapId] = out
	return out
end

function Atlas.clearCache()
	table.clear(nodesOf)
end

-- Places found so far (character.foundPlaces: mark keys and `map:<id>`), empty before the profile has any.
local function foundPlaces(): { [string]: boolean }
	local found = State.Get({ "character", "foundPlaces" })
	return if type(found) == "table" then found else {}
end

-- Whether the quest's target lies on the place (its ground, or near its mark).
local function holds(mark: Mark, x: number, z: number): boolean
	local r = if mark.kind == "area" then mark.rect else nil
	if r then
		return x >= r[1] and x <= r[3] and z >= r[2] and z <= r[4]
	end
	return (mark.x - x) ^ 2 + (mark.z - z) ^ 2 <= WorldAtlas.NEAR ^ 2
end

-- The marks to lay out, and how many of each category there are (the filter chips count the hidden ones too).
function Atlas.list(ctx: Context): ({ Mark }, { [string]: number })
	local out: { Mark } = {}
	local counts: { [string]: number } = {}
	local found = foundPlaces()
	local questMarks = Fusion.peek(NpcMarkState.Marks)
	local goal = ctx.goal
	local goalX, goalZ = nil, nil
	if goal then
		goalX, goalZ = WorldMapView.toWorld(goal.map, goal.x, goal.z)
	end
	local function add(source: Mark)
		local mark = source
		if mark.kind == "npc" then
			if NpcMarkState.isHidden(mark.id) then
				return -- S104: not seen yet
			end
			local questMark = questMarks[mark.id]
			if questMark then
				mark = table.clone(mark)
				mark.category = "quest"
				mark.weight += NpcMarks.priority(questMark :: any) * 6
			end
		elseif mark.kind == "worldboss" and ctx.bossLive then
			mark = table.clone(mark)
			mark.secret, mark.weight, mark.tier = nil, 200, 1 -- seen from the farthest view
		end
		local isGoal = goalX ~= nil and goalZ ~= nil and mark.secret == true and holds(mark, goalX, goalZ)
		if not isGoal and not WorldAtlas.known(mark, found) then
			return
		end
		local category = mark.category
		-- the city and its buildings are the map's own ground, as a village: the filter of the services hides the people
		if category and mark.kind ~= "city" and mark.kind ~= "building" then
			counts[category] = (counts[category] or 0) + 1
			if ctx.hidden[category] and not isGoal then
				return
			end
		end
		local lv = mark.lv
		if mark.kind == "area" and ctx.onlyRecommended and lv and not isGoal then
			if not WorldAtlas.good(mark, ctx.level) then
				return
			end
		end
		table.insert(out, mark)
	end
	for _, mark in WorldAtlas.marks() do
		add(mark)
	end
	for _, region in WorldMapView.regions() do
		for _, mark in nodes(region.id) do
			add(mark)
		end
	end
	return out, counts
end

local function levels(lv: { number }): string
	return if lv[1] == lv[2]
		then Text.now("worldmap.place.level", { level = lv[1] })
		else Text.now("worldmap.place.levels", { min = lv[1], max = lv[2] })
end

-- "For a group of 2-4" of a hunting ground made for one.
function Atlas.partyText(mark: Mark): string?
	local party = mark.party
	return if party then Text.now("worldmap.place.party", { min = party.min, max = party.max }) else nil
end

-- A mark's name on the map and the line under it (WorldAtlas.layout).
function Atlas.nameOf(mark: Mark): (string, string?)
	if mark.kind == "city" then
		return Text.now("worldmap.place.city"), nil
	end
	local lv = mark.lv
	local name = Text.now(mark.nameKey)
	if lv and (mark.kind == "land" or mark.kind == "boss" or mark.kind == "worldboss" or mark.kind == "area") then
		local party = Atlas.partyText(mark)
		return name, if party then `{levels(lv)} · {party}` else levels(lv)
	end
	return name, nil
end

-- Colour of a place's levels against the character's.
function Atlas.bandColor(lv: { number }, level: number): Color3
	return Theme.tint(LevelBand.COLORS[AreaAdvice.bandOf({ lv = lv } :: any, level)])
end

-- How a mark is drawn. `more`: how many NPCs are folded into it. `far`: the farthest view (no small pictures).
function Atlas.look(mark: Mark, more: number, ctx: Context, far: boolean): Marks.Look
	local category = MapMarkers.byId[mark.category or "npc"] or MapMarkers.byId.npc
	local color = MapSymbol.color(category.id)
	local ground: Color3?, ink: Color3? = nil, nil
	local shape: MapMarkers.Shape = category.shape :: any
	local badge: Marks.Badge? = nil
	local band = if mark.lv then Atlas.bandColor(mark.lv, ctx.level) else nil
	if mark.kind == "area" then
		if not mark.party then
			color = band or color -- a hunting ground in the colour of its level; a group's keeps its red skull
		end
		if WorldAtlas.good(mark, ctx.level) then
			color, ground, ink = GOOD_RING, GOOD_PLATE, BADGE_INK -- a bright plate: go here
		elseif not mark.party and mark.lv and AreaAdvice.bandOf({ lv = mark.lv } :: any, ctx.level) == "grey" then
			ink = PLACE_NAME -- an easy ground: the ring stays grey, its levels are read on the dark plate
		end
		if ctx.profiles and mark.profile and not far then
			badge = { text = "", art = UiArt.profile(mark.profile), ground = BADGE_INK, ink = Theme.Plain }
		end
	elseif mark.kind == "boss" or mark.kind == "worldboss" then
		color, ground = BOSS_RING, BOSS_PLATE
	elseif mark.kind == "city" then
		color = CITY_RING
	elseif mark.kind == "village" then
		local post = Outposts.byId[mark.id]
		if post and not Wagon.unlocked(post, State.Get({ "character", "quests" })) then
			color = Theme.mix(color, Theme.Paper.TextMuted, OUTPOST_DIM)
		end
	elseif mark.kind == "pass" and mark.lv and ctx.level < mark.lv[1] then
		color = LOCKED_COLOR
	elseif mark.kind == "node" then
		color = Theme.tint(NODE_COLORS[string.match(mark.id, "^(%a+)_") or "vein"] or MAP.node)
	elseif mark.kind == "npc" then
		local style = NpcMarkState.styleOf(Fusion.peek(NpcMarkState.Kinds)[mark.id])
		if style then
			badge = { text = style.text, ground = BADGE_INK, ink = style.color }
		elseif more > 0 then
			badge = { text = tostring(more + 1), ground = BADGE_COUNT, ink = BADGE_INK }
		end
	end
	return {
		shape = shape,
		color = color,
		ground = ground,
		glyph = category.glyph,
		ink = ink,
		art = mark.art or MapSymbol.art(category.id),
		badge = badge,
		name = NAME_COLORS[mark.kind] or PLACE_NAME,
		sub = if mark.lv and AreaAdvice.bandOf({ lv = mark.lv } :: any, ctx.level) == "grey"
			then EASY_LEVEL -- the grey of an easy ground, lighter: on dark woods the ring's own would not be read
			else band or PLACE_NAME,
		strong = mark.kind == "land" or mark.kind == "city",
	}
end

export type Selection = { kind: string, id: string, extra: any? }

-- What a click on a mark selects: a card (WorldMap/Cards) or, for "place", a closer look at that ground.
function Atlas.selection(mark: Mark): Selection
	local kind = mark.kind
	if kind == "land" or kind == "sub" or kind == "city" then
		return { kind = "place", id = mark.key, extra = mark }
	elseif kind == "village" then
		return { kind = "outpost", id = mark.id }
	elseif kind == "boss" then
		return { kind = "dungeon", id = mark.map }
	elseif kind == "area" then
		return { kind = "area", id = mark.id, extra = { map = mark.map } }
	elseif kind == "node" then
		local region = WorldMapView.region(mark.map)
		return {
			kind = "node",
			id = mark.id,
			extra = {
				map = mark.map,
				x = mark.x - (if region then region.cx else 0),
				z = mark.z - (if region then region.cz else 0),
				key = mark.key,
			},
		}
	end
	return { kind = kind, id = mark.id }
end

-- The mark a selected card belongs to (its ring on the map).
function Atlas.keyOf(entry: Selection): string
	if entry.kind == "outpost" then
		return `village:{entry.id}`
	elseif entry.kind == "dungeon" then
		local boss = Bosses.forRegion(entry.id)
		return `boss:{if boss then boss.id else entry.id}`
	elseif entry.kind == "node" and type(entry.extra) == "table" and entry.extra.key then
		return entry.extra.key
	end
	return `{entry.kind}:{entry.id}`
end

return Atlas
