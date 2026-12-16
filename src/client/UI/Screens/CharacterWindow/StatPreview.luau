--!strict
-- The derived values with the reserved stat points applied (Logic/StatCalc with the server's merged sources and weapon),
-- nil while nothing is reserved. One per window: the derived list, the character card and the points' effect line read
-- it (audyt postac-okno P1, P4; was DerivedList's own).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local StatCalc = require(ReplicatedStorage.Shared.Logic.StatCalc)
local State = require(script.Parent.Parent.Parent.State)

type Scope = Fusion.Scope<typeof(Fusion)>

export type Preview = Fusion.Computed<{ [string]: number }?>

local function StatPreview(scope: Scope, pending: Fusion.Value<{ [string]: number }>): Preview
	local derived = State.Value({ "derived" })
	local character = State.Value({ "character" })
	return scope:Computed(function(use): { [string]: number }?
		local reserved = use(pending)
		local d = use(derived)
		local c = use(character)
		if next(reserved) == nil or type(d) ~= "table" or type(c) ~= "table" then
			return nil
		end
		local stats = table.clone(c.stats)
		for id, add in reserved do
			stats[id] = (stats[id] or 0) + add
		end
		return StatCalc.compute({
			level = c.level,
			stats = stats,
			sources = { d.mods },
			weapon = d.weapon,
		}).values
	end)
end

return StatPreview
