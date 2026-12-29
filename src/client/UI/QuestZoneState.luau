--!strict
-- R01 znaczniki (P6, Logic/QuestZone): the hunting zone of the led quest ("Prowadź", QuestTrack.Focus) for the local
-- character, nil while its current objective is no hunt in an area or the player hid the quest's arrow
-- (QuestTrack.Tracked). Read by the minimap and the world map (the zone's outline and "Wolf 3/8"), the world guide
-- (GuidePointerController: no diamond inside the zone) and StoryGuideController ("In the zone: ..." on entering).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local QuestFocus = require(ReplicatedStorage.Shared.Logic.QuestFocus)
local QuestTrack = require(script.Parent.QuestTrack)
local QuestZone = require(ReplicatedStorage.Shared.Logic.QuestZone)
local State = require(script.Parent.State)

local scope = Fusion.scoped(Fusion)

local quests = State.Value({ "character", "quests" })
local level = State.Value({ "character", "level" })

local QuestZoneState = {}

QuestZoneState.Zone = scope:Computed(function(use): QuestZone.Zone?
	if use(QuestTrack.Tracked) ~= true or not use(QuestTrack.Guiding) then
		return nil
	end
	return QuestZone.of(use(quests), QuestFocus.fromLegacy(use(QuestTrack.Focus)), tonumber(use(level)) or 1)
end)

-- The zone's caption: "Wolf 3/8".
function QuestZoneState.caption(zone: QuestZone.Zone, lookup: (string) -> string): string
	return `{lookup(zone.nameKey)} {math.min(zone.have, zone.need)}/{zone.need}`
end

return QuestZoneState
