--!strict
-- Local player's PvP indicator (S18) from replicated state: character.pvpEnabled, zone.pvp and the pvp
-- branch (pendingTarget, lockedUntil). Logic in Logic/PvpRules.indicator.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local PvpRules = require(ReplicatedStorage.Shared.Logic.PvpRules)
local State = require(script.Parent.State)

local PvpState = {}

-- 2026-12-15 pvp_ochrona (P2): whether the local character carries the novice shield (Logic/PvpRules.novice from the
-- level and character.pvp.noviceOff, the same test as PvpService.IsNovice).
function PvpState.novice(scope: Fusion.Scope<typeof(Fusion)>): Fusion.Computed<boolean>
	local level = State.Value({ "character", "level" })
	local pvp = State.Value({ "character", "pvp" })
	return scope:Computed(function(use): boolean
		local l = use(level)
		local p = use(pvp)
		if type(l) ~= "number" then
			return false
		end
		return PvpRules.novice(l, type(p) == "table" and p.noviceOff == true)
	end)
end

function PvpState.indicator(scope: Fusion.Scope<typeof(Fusion)>): Fusion.Computed<string>
	local enabled = State.Value({ "character", "pvpEnabled" })
	local zone = State.Value({ "zone" })
	local pvp = State.Value({ "pvp" })
	local novice = PvpState.novice(scope)
	local now = scope:Value(Workspace:GetServerTimeNow())
	local accumulator = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			accumulator += dt
			if accumulator >= 0.5 then
				accumulator = 0
				now:set(Workspace:GetServerTimeNow())
			end
		end)
	)
	return scope:Computed(function(use): string
		local z = use(zone)
		local state = use(pvp)
		return PvpRules.indicator(
			use(enabled) == true,
			if type(z) == "table" then z.pvp else nil,
			if type(state) == "table" then state.pendingTarget else nil,
			if type(state) == "table" then state.lockedUntil else nil,
			use(now),
			use(novice)
		)
	end)
end

return PvpState
