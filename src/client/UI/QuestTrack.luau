--!strict
-- Shared client state of quest tracking (S11): whether the tracked quest shows its arrow / minimap target, which
-- quest is tracked (S27: the story or one side quest) and where its current objective points (QuestController
-- writes, the tracker, the minimap and the world map read).
-- Q-fundament (SPOJNE §4, Logic/QuestFocus): `Focus` is the one LED quest ("Prowadź": arrow, diamond, path), kept in
-- character.quests.focus.lead and set through QuestController.Track; `Saved`, `Followed` and `Shown` are the FOLLOWED
-- quests ("Śledź": the story plus up to 3, phone 1) for the tracker, set through QuestController.Follow.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local PhoneLayout = require(script.Parent.PhoneLayout)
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
export type Target = { map: string, x: number?, z: number?, npc: string?, place: string? }

-- S27: the tracked quest; nil = the story quest. S99: { kind = "contract" } = the active hunting contract (no id);
-- S134k: { kind = "contract", id = "contract_<level>" } one of the active ones (no id: the first the tracker shows).
export type Focus = { kind: "side" | "contract", id: string? }?

return {
	Tracked = scope:Value(true),
	Focus = scope:Value(nil :: Focus),
	Target = scope:Value(nil :: Target?),
	Saved = saved,
	-- the followed quests besides the story that are still active (keys, QuestFocus)
	Followed = scope:Computed(function(use): { string }
		return QuestFocus.followed(use(saved), use(quests))
	end),
	-- the quests the tracker shows, in order (the story, the led one, the followed ones; fewer on a phone)
	Shown = scope:Computed(function(use): { string }
		return QuestFocus.tracker(use(saved), use(quests), use(PhoneLayout.Compact))
	end),
}
