--!strict
-- Q-nagrody (2026-12-16, docs/zespol/questy/R01/nagrody.md; owner: a chapter's end may hold the screen ~5 s with a card
-- that can be skipped, chapter titles on the character, the region chronicle's look on the account): pure helpers of
-- the quest rewards' presentation, shared by the server (what it sends) and the client (what it draws).
--   levelShare   EXP as a whole percent of the level's requirement ("+45% poziomu")
--   summary      the reward of a hand-in as the client shows it (QuestCompleted's third argument, the chapter card)
--   titleOf      the title a story hand-in unlocks (Data/Titles req mainDone = that quest's position)
--   card         the chapter card of a story hand-in that ends a chapter (nil otherwise)
--   regionLooks  the account looks of the region chronicle (Data/Cosmetics obtain.region) a character has earned:
--                every side arc of the region done (the same rule as the region's title, Logic/Titles sideRegion)

local Config = require("../Config")
local Cosmetics = require("../Data/Cosmetics")
local Exp = require("./Exp")
local Main = require("../Data/Quests/Main")
local TitleData = require("../Data/Titles")
local Titles = require("./Titles")

local StoryRewards = {}

export type Stack = { id: string, n: number }

-- What the client shows of a reward (numbers only; texts come from Locale on the client).
export type Summary = {
	exp: number,
	pct: number?, -- whole percent of the level's EXP requirement (0 = under one percent), nil: no share (max level)
	gold: number,
	marks: number?,
	items: { Stack },
	item: any?, -- the chosen reward item (an ItemInstance), shown with its tooltip
	cosmetic: string?, -- Data/Cosmetics id
	mount: string?, -- Data/Mounts id
	shards: number?, -- Dragon Shards (a daily / weekly chest)
	-- handed in in the conversation window (story and side quests): the window shows it, no banner while it is open
	window: boolean?,
}

export type Card = {
	n: number, -- chapter number (story.chapter.<n>)
	quest: string, -- the quest that ended it
	final: boolean, -- the story's finale (Main.CHAPTERS final)
	title: string?, -- Data/Titles id the hand-in unlocked
	reward: Summary,
}

-- EXP as a whole percent of what `level` needs to level up (0 under one percent); nil without EXP or at the top level.
function StoryRewards.levelShare(exp: number, level: number?): number?
	if not level or exp <= 0 or level >= Config.MaxLevel then
		return nil
	end
	local need = Exp.expToNext(level)
	if need <= 0 then
		return nil
	end
	return math.floor(exp * 100 / need + 0.5)
end

-- The reward as the client shows it. `level` = the character's level before the EXP came in.
function StoryRewards.summary(reward: any, level: number?, chosen: any?, window: boolean?): Summary
	local exp = tonumber(reward.exp) or 0
	local items: { Stack } = {}
	for _, entry in (reward.items or {}) :: { Stack } do
		table.insert(items, { id = entry.id, n = entry.n })
	end
	local marks = tonumber(reward.marks) or 0
	local shards = tonumber(reward.shards) or 0
	return {
		exp = exp,
		pct = StoryRewards.levelShare(exp, level),
		gold = tonumber(reward.gold) or 0,
		marks = if marks > 0 then marks else nil,
		items = items,
		item = chosen,
		cosmetic = reward.cosmetic,
		mount = reward.mount,
		shards = if shards > 0 then shards else nil,
		window = window,
	}
end

-- The title id a story hand-in unlocks (the first title whose mainDone is the quest's position), nil when none.
function StoryRewards.titleOf(questId: string): string?
	local index = Main.indexOf[questId]
	if not index then
		return nil
	end
	for _, def in TitleData.list do
		local req: any = def.req
		if req.kind == "mainDone" and req.value == index then
			return def.id
		end
	end
	return nil
end

-- The chapter card of a story hand-in, nil when the quest ends no chapter.
function StoryRewards.card(questId: string, reward: any, level: number?, chosen: any?): Card?
	local n = Main.chapterEnd(questId)
	if not n then
		return nil
	end
	local final = false
	for _, chapter in Main.CHAPTERS do
		if chapter.n == n then
			final = chapter.final == true
		end
	end
	return {
		n = n,
		quest = questId,
		final = final,
		title = StoryRewards.titleOf(questId),
		reward = StoryRewards.summary(reward, level, chosen),
	}
end

-- The region of a region-chronicle look (Data/Cosmetics obtain.region), nil for any other cosmetic.
function StoryRewards.regionOf(cosmeticId: string): string?
	local def = Cosmetics.get(cosmeticId)
	local obtain: any = if def then def.obtain else nil
	return if obtain and type(obtain.region) == "string" then obtain.region else nil
end

-- The region-chronicle looks `character` has earned (every side arc of the region done), in Cosmetics order.
function StoryRewards.regionLooks(character: any): { string }
	local out: { string } = {}
	for _, def in Cosmetics.list do
		local region = StoryRewards.regionOf(def.id)
		if region and Titles.isUnlocked(character, `side_region_{region}`) then
			table.insert(out, def.id)
		end
	end
	return out
end

-- Seconds the chapter card stays when not skipped (owner: about 5 s).
StoryRewards.CARD_SECONDS = Config.Quest.chapterCardSeconds

return StoryRewards
