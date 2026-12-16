--!strict
-- The shown name of a title (S128): a season title of the arena (Data/Titles seasonArg) carries its season as
-- "{month}.{year}" (Logic/ArenaRules.seasonLabel); without a season (a state not yet read) the plain name
-- ("<nameKey>.plain"), so "{season}" never shows. Every other title is its name key.
-- powroty/tytuly 2026-12-15: TitleText.shown = the name as drawn (a legendary title between two ◆, Titles.decorate);
-- TitleText.source = the "where from" line (Titles.sourceOf, its "@key" arguments translated).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArenaRules = require(ReplicatedStorage.Shared.Logic.ArenaRules)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Text = require(script.Parent.Text)
local TitleData = require(ReplicatedStorage.Shared.Data.Titles)
local Titles = require(ReplicatedStorage.Shared.Logic.Titles)

local TitleText = {}

local function seasonOf(use: Fusion.Use, season: string): string
	local month, year = ArenaRules.seasonLabel(season)
	return Text.get(use, "arena.season.short", { month = month, year = year })
end

-- Inside a Computed. `season` = "YYYYMM" (Titles.argsOf, or the model attribute TitleSeason).
function TitleText.get(use: Fusion.Use, def: TitleData.TitleDef, season: string?): string
	if def.seasonArg then
		if type(season) == "string" and season ~= "" then
			return Text.get(use, def.nameKey, { season = seasonOf(use, season) })
		end
		return Text.get(use, `{def.nameKey}.plain`)
	end
	return Text.get(use, def.nameKey)
end

-- The name as the nameplate and the catalog draw it (legendary: "◆ Name ◆").
function TitleText.shown(use: Fusion.Use, def: TitleData.TitleDef, season: string?): string
	return Titles.decorate(def.rarity, TitleText.get(use, def, season))
end

-- Inside a Computed: where the title comes from ("Story: Herbs", "Deed: The Elusive", "Level 50").
function TitleText.source(use: Fusion.Use, def: TitleData.TitleDef): string
	local key, args = Titles.sourceOf(def)
	local resolved: { [string]: any }? = nil
	if args then
		local out: { [string]: any } = {}
		for name, value in args do
			out[name] = if type(value) == "string" and string.sub(value, 1, 1) == "@"
				then Text.get(use, string.sub(value, 2))
				else value
		end
		resolved = out
	end
	return Text.get(use, key, resolved)
end

return TitleText
