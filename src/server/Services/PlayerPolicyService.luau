--!strict
-- Roblox PolicyService per player (2026-12-09, docs production/monetization/paid-random-items): whether the player may
-- buy paid random items (ArePaidRandomItemsRestricted) and trade paid items (IsPaidItemTradingAllowed). Asked once on
-- join; until the answer arrives (or when the call fails on a live server) the player counts as restricted, so the
-- shop never sells a random item by mistake. In Studio a failed call counts as not restricted (testing).
-- The client reads the same answer from the player attributes PaidRandomRestricted / PaidTradingAllowed.

local Players = game:GetService("Players")
local PolicyService = game:GetService("PolicyService")
local RunService = game:GetService("RunService")

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Log = require(ReplicatedStorage.Shared.Util.Log)

local log = Log.new("PlayerPolicyService")

local PlayerPolicyService = {
	Name = "PlayerPolicyService",
	Deps = {},
}

type Policy = { randomRestricted: boolean, tradingAllowed: boolean }

local known: { [Player]: Policy } = {}

local function publish(player: Player, policy: Policy)
	known[player] = policy
	player:SetAttribute("PaidRandomRestricted", policy.randomRestricted)
	player:SetAttribute("PaidTradingAllowed", policy.tradingAllowed)
end

local function load(player: Player)
	for attempt = 1, 3 do
		local ok, info = pcall(function()
			return PolicyService:GetPolicyInfoForPlayerAsync(player)
		end)
		if player.Parent == nil then
			return
		end
		if ok and type(info) == "table" then
			publish(player, {
				randomRestricted = info.ArePaidRandomItemsRestricted == true,
				tradingAllowed = info.IsPaidItemTradingAllowed == true,
			})
			return
		end
		log:warn("policy for %s failed (attempt %d): %s", player.Name, attempt, tostring(info))
		task.wait(2 * attempt)
	end
	if RunService:IsStudio() then
		publish(player, { randomRestricted = false, tradingAllowed = true })
	end
end

-- True while the player may not buy paid random items (also while the answer is unknown).
function PlayerPolicyService.PaidRandomRestricted(player: Player): boolean
	local policy = known[player]
	return policy == nil or policy.randomRestricted
end

-- AUD-sklep (2026-12-15): whether the player may trade paid things (IsPaidItemTradingAllowed); false while unknown.
-- Read by TradeService, MailService and AuctionService for the gold bought in the Dragon Shop (Logic/PaidGold); what
-- the Dragon Shop sells is bound on pickup anyway (Data/Binding "shop").
function PlayerPolicyService.PaidTradingAllowed(player: Player): boolean
	local policy = known[player]
	return policy ~= nil and policy.tradingAllowed
end

function PlayerPolicyService.Init(_registry: any) end

function PlayerPolicyService.Start()
	Players.PlayerAdded:Connect(function(player)
		task.spawn(load, player)
	end)
	for _, player in Players:GetPlayers() do
		task.spawn(load, player)
	end
	Players.PlayerRemoving:Connect(function(player)
		known[player] = nil
	end)
end

return PlayerPolicyService
