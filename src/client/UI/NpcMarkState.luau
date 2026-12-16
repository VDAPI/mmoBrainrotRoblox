--!strict
-- Quest marks of every NPC for the local character (S25, Logic/NpcMarks), recomputed when the quests or the
-- level change. Read by the world map, the minimap and the plates over the NPCs (QuestController). S104: which NPCs
-- the character does not see yet (`Hidden`, NpcController and the maps).
-- R01 znaczniki (owner 2026-12-15, docs/zespol/questy/R01/znaczniki.md): `Kinds` = the shown mark of every NPC with the
-- family of its quest (Logic/NpcMarks.allKinds) and `look` = how it is drawn: the SHAPE is the kind (story = a gold
-- shield with a glow, side = an amber circle, repeatable = a blue token), the state is the fill (to take: the kind's
-- colour with "!", ready to hand in: the green of UiPalette.mark.ready with "?", in progress: a hollow grey outline of
-- the same shape, too low: a small grey "!"); the story never greys out. One table for the plates over the NPCs
-- (UI/QuestMarkIcon), the world map and the minimap badges (`styleOf`).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local NpcMarks = require(ReplicatedStorage.Shared.Logic.NpcMarks)
local NpcVisibility = require(ReplicatedStorage.Shared.Logic.NpcVisibility)
local State = require(script.Parent.State)
local Theme = require(script.Parent.Theme)

local scope = Fusion.scoped(Fusion)

local quests = State.Value({ "character", "quests" })
local level = State.Value({ "character", "level" })
local class = State.Value({ "character", "class" })

local NpcMarkState = {}

NpcMarkState.Marks = scope:Computed(function(use): { [string]: NpcMarks.Mark }
	return NpcMarks.all(use(quests), use(level) or 1, use(class))
end)

-- R01 znaczniki: the shown mark of every marked NPC with its kind and the count of the others ("+2").
NpcMarkState.Kinds = scope:Computed(function(use): { [string]: NpcMarks.Entry }
	return NpcMarks.allKinds(use(quests), use(level) or 1, use(class))
end)

-- S104: NPCs hidden from the character (NpcDef.showFrom, Logic/NpcVisibility): no figure, map icon or card.
NpcMarkState.Hidden = scope:Computed(function(use): { [string]: boolean }
	return NpcVisibility.hiddenIds(use(quests))
end)

function NpcMarkState.isHidden(npcId: string): boolean
	return Fusion.peek(NpcMarkState.Hidden)[npcId] == true
end

export type Shape = "shield" | "circle" | "token"
export type Look = {
	shape: Shape,
	text: string, -- "!" or "?"
	fill: Color3, -- the shape's fill (hollow: the dark plate)
	rim: Color3, -- the outline
	ink: Color3, -- the glyph
	hollow: boolean, -- in progress: an outline only
	glow: boolean, -- the story's halo
	scale: number, -- 1, smaller for a grey offer
	distance: number, -- studs the mark over an NPC shows to
	more: number, -- other quests waiting there ("+N")
}

local SHAPE: { [string]: Shape } = { story = "shield", side = "circle", ["repeat"] = "token" }
local KIND_COLOR: { [string]: Color3 } =
	{ story = Theme.Mark.Story, side = Theme.Mark.Side, ["repeat"] = Theme.Mark.Repeat }
-- Owner 2026-12-15 (audit P2 "Zasięg widoczności"): story 120, side 90, repeatable 70, grey 30 studs.
local DISTANCE: { [string]: number } = { story = 120, side = 90, ["repeat"] = 70 }
local LOW_DISTANCE = 30
local ACTIVE_DISTANCE = 60

-- How a mark entry is drawn (nil: no mark).
function NpcMarkState.look(entry: NpcMarks.Entry?): Look?
	if not entry then
		return nil
	end
	local kind = entry.kind
	local color = KIND_COLOR[kind] or Theme.Mark.Story
	local mark = entry.mark
	local look: Look = {
		shape = SHAPE[kind] or "circle",
		text = if mark == "available" or mark == "availableLow" then "!" else "?",
		fill = color,
		rim = Theme.Shade,
		ink = Theme.MarkInk,
		hollow = false,
		glow = kind == "story" and mark ~= "active",
		scale = 1,
		distance = DISTANCE[kind] or 70,
		more = entry.more,
	}
	if mark == "turnIn" then
		look.fill = Theme.Mark.Ready
	elseif mark == "active" then
		look.hollow = true
		look.fill = Theme.Shade
		look.rim = Theme.Mark.Active
		look.ink = Theme.Mark.Active
		look.distance = ACTIVE_DISTANCE
	elseif mark == "availableLow" then
		look.fill = Theme.Mark.Low
		look.scale = 0.72
		look.distance = LOW_DISTANCE
	end
	return look
end

-- Glyph and colour of an entry for the small map badges (the world map and the minimap): the glyph in the state's
-- colour (gold / amber / blue to take by kind, green to hand in, grey in progress or too low).
function NpcMarkState.styleOf(entry: NpcMarks.Entry?): { text: string, color: Color3 }?
	local look = NpcMarkState.look(entry)
	if not look then
		return nil
	end
	return { text = look.text, color = if look.hollow then look.rim else look.fill }
end

return NpcMarkState
