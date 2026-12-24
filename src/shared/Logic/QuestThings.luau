--!strict
-- Quest things (owner 2026-12-23, "a frosted wolf is said to lie on the ground, but it is nowhere to be seen"): what
-- stands at a quest anchor BEFORE its use, for the anchors whose words name a thing no generator or landmark model
-- draws there. The client builds them (client/Util/QuestThings, by QuestAnchorController), for this player only, next
-- to the "done" looks of the anchors (`fx`, SideQuests.doneAnchors). Pure.
--   * a thing of an anchor: until the anchor has its done look, always, or while a quest runs;
--   * a trace: what a `track` objective tells the player to read (footprints, oil drops, a rose of thorns), only while
--     it is the next one.
-- `lune run tools/world_audit.luau <map> quests` lists the quest anchors with nothing near them and no thing here.

local Quests = require("../Data/Quests")
local SideQuests = require("./SideQuests")
local StoryProgress = require("./StoryProgress")

local QuestThings = {}

type Rule = {
	kind: string,
	keep: boolean?, -- stays after the use too
	quest: string?, -- only while this side quest runs
	taken: { quest: string, kind: string }?, -- another kind once this quest used the anchor
}

local SHIELD: Rule = { kind = "shieldHung", keep = true, taken = { quest = "vaelBanner", kind = "shieldDown" } }

local THINGS: { [string]: Rule } = {
	frost_carcass = { kind = "frostWolf", keep = true },
	wild_stallion = {
		kind = "stallion",
		keep = true,
		quest = "side_stable_stallion",
		taken = { quest = "side_stable_stallion", kind = "stallionTacked" }, -- the harness is on it
	},
	net_shore = { kind = "netStuck" },
	climbers_camp = { kind = "climbers" },
	crystal_garden = { kind = "crystal" },
	fp_snare_1 = { kind = "snareSprung" },
	fp_snare_2 = { kind = "snareSprung" },
	fp_snare_3 = { kind = "snareSprung" },
	fp_avalanche_horn = { kind = "hornBuried" },
	fp_colossus_north = { kind = "runeStone" },
	fp_colossus_south = { kind = "runeStone" },
	fp_watch_shield_1 = SHIELD,
	fp_watch_shield_2 = SHIELD,
	fp_watch_shield_3 = SHIELD,
}

-- The action of a `track` objective -> what lies at its next anchor.
local TRACES: { [string]: string } = {
	["quest.use.readTracks"] = "footprints",
	["quest.use.oilTrace"] = "oilDrops",
	["quest.use.thornSign"] = "thornRose",
}

QuestThings.THINGS = THINGS
QuestThings.TRACES = TRACES

local function used(quests: any, questId: string, anchorId: string): boolean
	if StoryProgress.isDone(quests, questId) then
		return true
	end
	local side = SideQuests.activeOf(quests)[questId]
	if type(side) == "table" then
		return table.find(side.used or {}, anchorId) ~= nil
	end
	local story, entry = SideQuests.mainEntry(quests)
	return story ~= nil and entry ~= nil and story.id == questId and table.find(entry.used, anchorId) ~= nil
end

-- The thing at an anchor now (a kind of client/Util/QuestThings), nil for none. `target` and `doneFx`: this anchor's
-- entries of SideQuests.usableAnchors and doneAnchors.
function QuestThings.kindAt(quests: any, anchorId: string, target: SideQuests.AnchorTarget?, doneFx: string?): string?
	if target then
		local quest: any = if target.main then Quests.Main.get(target.quest) else Quests.npcQuest(target.quest)
		local objective = quest and quest.objectives[target.index]
		if objective and objective.type == "track" then
			local trace = TRACES[objective.action or ""]
			if trace then
				return trace
			end
		end
	end
	local rule = THINGS[anchorId]
	if not rule or (doneFx ~= nil and not rule.keep) then
		return nil
	end
	if rule.quest then
		local entries = if type(quests) == "table" and type(quests.side) == "table" then quests.side.active else nil
		if type(entries) ~= "table" or entries[rule.quest] == nil then
			return nil
		end
	end
	local taken = rule.taken
	if taken and used(quests, taken.quest, anchorId) then
		return taken.kind
	end
	return rule.kind
end

return QuestThings
