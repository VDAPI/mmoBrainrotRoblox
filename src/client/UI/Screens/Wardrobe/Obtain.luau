--!strict
-- The wardrobe's line for a cosmetic won in the game: where it comes from ("Loot: Morvane", "Quest reward: Ride Home").

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Arena = require(ReplicatedStorage.Shared.Data.Arena)
local Bosses = require(ReplicatedStorage.Shared.Data.Bosses)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HuntShop = require(ReplicatedStorage.Shared.Data.HuntShop)
local ScheduledEvents = require(ReplicatedStorage.Shared.Data.ScheduledEvents)
local Seasons = require(ReplicatedStorage.Shared.Data.Seasons)
local Text = require(script.Parent.Parent.Parent.Text)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local TutorialData = require(ReplicatedStorage.Shared.Data.Tutorial)
local WanderingMerchantData = require(ReplicatedStorage.Shared.Data.WanderingMerchant)

local function obtainText(use: Fusion.Use, def: Cosmetics.Def): string
	local obtain = def.obtain
	if obtain and obtain.boss then
		local boss = Bosses.get(obtain.boss)
		return Text.get(
			use,
			"wardrobe.obtain.boss",
			{ boss = if boss then Text.get(use, boss.nameKey) else obtain.boss }
		)
	elseif obtain and obtain.bossWin then
		-- S132: a class outfit for defeating the boss with that class
		local boss = Bosses.get(obtain.bossWin)
		return Text.get(
			use,
			"wardrobe.obtain.bossWin",
			{ boss = if boss then Text.get(use, boss.nameKey) else obtain.bossWin }
		)
	elseif obtain and obtain.quest and string.sub(obtain.quest, 1, 9) == "contract_" then
		-- S134k: the reward of the last hunting contract
		return Text.get(use, "wardrobe.obtain.contracts")
	elseif obtain and obtain.quest then
		return Text.get(use, "wardrobe.obtain.quest", { quest = Text.get(use, `quest.{obtain.quest}.title`) })
	elseif obtain and obtain.hunt == "shop" then
		-- S134k: the Huntmaster's shop (Hunter's Marks)
		local entry = HuntShop.byKey[def.id]
		return Text.get(use, "wardrobe.obtain.hunt", { price = if entry then entry.price else 0 })
	elseif obtain and obtain.hunt == "trophy" then
		-- Hunter A P5: the Huntmaster's shop (Trophies)
		local entry = HuntShop.byKey[def.id]
		return Text.get(use, "wardrobe.obtain.trophy", { price = if entry then entry.price else 0 })
	elseif obtain and obtain.pack then
		-- S123: only in a starter pack
		return Text.get(use, "wardrobe.obtain.pack", { pack = Text.get(use, `premium.pack.{obtain.pack}`) })
	elseif obtain and obtain.vipMonth then
		-- S121: the VIP cosmetic of the month
		local year, month = Time.monthLabel(obtain.vipMonth)
		local label = if year and month then string.format("%02d.%04d", month, year) else obtain.vipMonth
		return Text.get(use, "wardrobe.obtain.vip", { month = label })
	elseif obtain and obtain.arena == "shop" then
		-- S128: the arena shop at the Arena Master (Arena Tokens)
		local entry = Arena.shopOf(def.id)
		return Text.get(use, "wardrobe.obtain.arena", { price = if entry then entry.price else 0 })
	elseif obtain and obtain.arena == "season" then
		return Text.get(use, "wardrobe.obtain.arenaSeason")
	elseif obtain and obtain.achievement then
		-- S151: the reward of an achievement
		return Text.get(use, "wardrobe.obtain.achievement", { name = Text.get(use, `ach.{obtain.achievement}.name`) })
	elseif obtain and obtain.merchant then
		-- S159w: the wandering merchant's caravan dyes (gold, one a visit)
		return Text.get(use, "wardrobe.obtain.merchant", { price = WanderingMerchantData.dyePrice })
	elseif obtain and obtain.region then
		-- Q-nagrody: the region chronicle (every side arc of the region)
		return Text.get(use, "wardrobe.obtain.region", { region = Text.get(use, `map.{obtain.region}.name`) })
	elseif obtain and obtain.login then
		-- powroty 2026-12-15: a milestone of the Wanderer's Calendar
		return Text.get(use, "wardrobe.obtain.login")
	elseif obtain and obtain.tutorial then
		-- S155: the tutorial reward of a new character at level 5; start-R02: or a level gift's look (GIFTS cosmetic)
		local level = TutorialData.REWARD_LEVEL
		for _, gift in TutorialData.GIFTS do
			if gift.cosmetic == def.id then
				level = gift.level
			end
		end
		return Text.get(use, "wardrobe.obtain.tutorial", { level = level })
	elseif obtain and obtain.season then
		-- S152: a reward of a season pass (kept for good)
		local season = Seasons.get(obtain.season)
		return Text.get(
			use,
			"wardrobe.obtain.season",
			{ season = if season then Text.get(use, season.nameKey) else obtain.season }
		)
	elseif obtain and obtain.event then
		-- S129: a reward of a wall-clock event (Data/ScheduledEvents; S130 "tourney")
		local event = ScheduledEvents.get(obtain.event)
		return Text.get(
			use,
			"wardrobe.obtain.event",
			{ event = if event then Text.get(use, event.nameKey) else obtain.event }
		)
	end
	return ""
end

return obtainText
