--!strict
-- start-R02 (audit "pierwsza godzina" P8): what the story guide leads to now (Controllers/StoryGuideController writes
-- it on every change, nil while it leads nowhere); the quest tracker's "story from level N" line names it.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)

local scope = Fusion.scoped(Fusion)

-- `why` as Logic/StoryGuide.Pick; `quest` the side quest led to, `npc` the NPC led to (either may be nil).
export type Lead = { why: string, quest: string?, npc: string? }

return {
	Lead = scope:Value(nil :: Lead?),
}
