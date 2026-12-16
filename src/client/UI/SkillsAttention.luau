--!strict
-- The "!" of the skills window (S59, ROZWOJ 4): a free path point with a node to buy, or a breakpoint with option B
-- and no choice; S137: a free skill point of the active pool with a rank to buy (reads ranks and equipment too). One rule (Logic/PathView.attention) for the HUD button and the window tabs. Reads only the narrow
-- state branches it needs (class, level, path), never the whole character (HP changes several times a second).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local PathView = require(ReplicatedStorage.Shared.Logic.PathView)
local Paths = require(ReplicatedStorage.Shared.Logic.Paths)
local SkillPoints = require(ReplicatedStorage.Shared.Logic.SkillPoints)
local SkillPools = require(ReplicatedStorage.Shared.Logic.SkillPools)
local State = require(script.Parent.State)
local TreeLayout = require(ReplicatedStorage.Shared.Logic.TreeLayout)

type Scope = Fusion.Scope<typeof(Fusion)>

local SkillsAttention = {}

local classId = State.Value({ "character", "class" })
local level = State.Value({ "character", "level" })
local path = State.Value({ "character", "path" })
local ranks = State.Value({ "character", "ranks" })
local equipment = State.Value({ "character", "equipment" })

local function characterOf(use: Fusion.Use): any?
	local class = use(classId)
	if type(class) ~= "string" or class == "" then
		return nil
	end
	local lvl = use(level)
	return {
		class = class,
		level = if type(lvl) == "number" then lvl else 1,
		path = use(path),
		ranks = use(ranks),
		equipment = use(equipment),
	}
end

function SkillsAttention.attention(scope: Scope): Fusion.Computed<PathView.Attention?>
	return scope:Computed(function(use): PathView.Attention?
		local character = characterOf(use)
		return if character then PathView.attention(character) else nil
	end)
end

-- Audit R01 okno-umiejetnosci P2 (2026-12-16): the HUD's skills button counts the points that wait (the free skill
-- points of the worn pool while a rank can be bought, plus the free tree points while a node can be bought), as its
-- amber number (IconButton Count, Hud/MenuBelt `count`); nil otherwise (a breakpoint choice alone keeps the spark).
function SkillsAttention.count(scope: Scope): Fusion.Computed<number?>
	local attention = SkillsAttention.attention(scope)
	return scope:Computed(function(use): number?
		local a = use(attention)
		local character = characterOf(use)
		if not a or not character then
			return nil
		end
		local n = 0
		if a.skills then
			local pool = SkillPools.activePool(character)
			n += if pool then math.max(0, SkillPoints.free(character, pool)) else 0
		end
		if a.points then
			n += math.max(0, Paths.free(character))
		end
		return if TreeLayout.pointsBadge(n, n > 0) then n else nil
	end)
end

function SkillsAttention.badge(scope: Scope): Fusion.Computed<boolean>
	local attention = SkillsAttention.attention(scope)
	return scope:Computed(function(use): boolean
		local a = use(attention)
		return a ~= nil and a.any
	end)
end

return SkillsAttention
