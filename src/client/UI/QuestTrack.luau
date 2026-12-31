--!strict
-- Shared client state of quest tracking (S11): whether the tracked quest shows its arrow / minimap target, which
-- quest is tracked (S27: the story or one side quest) and where its current objective points (QuestController
-- writes, the tracker, the minimap and the world map read).
-- Q-fundament (SPOJNE §4, Logic/QuestFocus): `Focus` is the one LED quest ("Prowadź": arrow, diamond, path), kept in
-- character.quests.focus.lead and set through QuestController.Track; `Shown` = every quest under way the
-- player did not take off the tracker (QuestController.Hide).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local QuestFocus = require(ReplicatedStorage.Shared.Logic.QuestFocus)
local State = require(script.Parent.State)

local scope = Fusion.scoped(Fusion)
local quests = State.Value({ "character", "quests" })

-- The saved choice (cleaned, Logic/QuestFocus.read).
local saved = scope:Computed(function(use): QuestFocus.Saved
	local q = use(quests)
	return QuestFocus.read(if type(q) == "table" then q.focus else nil)
end)

-- S101b: `place` = locale key of a hinted place's name (shown under the star on the world map)
export type Target = {
	map: string,
	x: number?,
	z: number?,
	npc: string?,
	place: string?,
	via: { { x: number, z: number } }?,
	live: boolean?,
}

-- S27: the tracked quest; nil = the story quest. S99: { kind = "contract" } = the active hunting contract (no id);
-- S134k: { kind = "contract", id = "contract_<level>" } one of the active ones (no id: the first the tracker shows).
export type Focus = { kind: "side" | "contract", id: string? }?

-- the tracked quest (Focus below); a local Track shows at once, before the save comes back
local focus = scope:Value(nil :: Focus)

-- the key of the led quest as the client sees it now (the local pick first; a quest that ended leads back to the story)
local lead = scope:Computed(function(use): string
	local q = use(quests)
	local key = QuestFocus.fromLegacy(use(focus))
	if key ~= QuestFocus.MAIN and not QuestFocus.isActive(key, q) then
		return QuestFocus.MAIN
	end
	return key
end)

-- the parts of character.quests the tracker's list follows (not the daily set: every kill moves its counts)
local LISTED = { "main", "side", "contract", "focus" }

return {
	Tracked = scope:Value(true),
	-- owner 2026-12-29: false = the player switched the way off at the led quest's own icon in the tracker
	-- (QuestController.Unguide): no target, trail, diamond or zone until they lead to a quest again
	Guiding = scope:Value(true),
	Focus = focus,
	Target = scope:Value(nil :: Target?),
	Saved = saved,
	-- the quests the tracker shows, in order (the story, the led one, the rest)
	Shown = scope:Computed(function(use): { string }
		for _, part in LISTED do
			use(State.Value({ "character", "quests", part }))
		end
		local q = State.Get({ "character", "quests" })
		return QuestFocus.tracker(use(lead), q, QuestFocus.read(if type(q) == "table" then q.focus else nil))
	end),
	-- Q-cele: for the tracker's "Now" line and its highlighted entry
	Lead = lead,
}
