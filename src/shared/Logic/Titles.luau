--!strict
-- Which titles a character has unlocked (pure; DESIGN §4, S16).
-- S59 (ROZWOJ 3.2): path titles (req.kind "mainPath") are unlocked while the active set's main path is their path;
-- character.title nil = never chose (powroty/tytuly 2026-12-15: no title shows; the main path title before),
-- Titles.NONE = the player hid the title. S138 (DESIGN-18 §7): the "main path" is the leading direction
-- (Logic/Paths.mainOf: the most ranks, at least MAIN_MIN_POINTS); when it changes the old title locks and a chosen one
-- stops showing. Every function takes an optional title list (tests); default Data/Titles.
-- powroty/tytuly 2026-12-15: the catalog of every title (Titles.catalog, locked ones too), the rarity (Titles.Rarity,
-- Titles.decorate) and the "where from" line with names (Titles.sourceOf).
-- S121: an optional account context as the last argument; the VIP title (req.kind "vip") is unlocked only with
-- ctx.vip == true, so every call without a context keeps the VIP title locked.
-- S123: bought titles (req.kind "cosmetic") are unlocked only with ctx.owned[req.id] == true (the account owns the
-- cosmetic of kind title); Titles.contextOf builds the context the same way on the server and the client.
-- S125: timed titles (req.kind "timed") are unlocked while character.timedTitles[id] > now; `now` comes in the context
-- (ctx.now, default Util/Clock.now(): the server clock with the /time offset on both sides).
-- S151: achievement titles (req.kind "achievement") are unlocked when the achievement is done: a character achievement
-- in character.ach.done, an account one in ctx.ach (account.ach.done, Titles.contextOf).
-- Q-poboczne (2026-12-15): side arc titles (req.kind "sideArc", the flagship's endings by character.quests.said) and
-- region titles (req.kind "sideRegion") from character.quests.side.done.
-- powroty/bestiariusz 2026-12-15: bestiary titles (req.kind "bestiary") are unlocked while every entry of the region
-- (or, without a region, of every region) is mastered in the character's bestiary (Logic/Bestiary, character.ach.b);
-- they do not wait for the paused achievements.
-- AUD-postac2 (audyt R01 postac-okno P7): Titles.progressOf, how far a locked title is ("Level 50, you have 34").
-- owner 2026-12-16 (lowienie-R02): Fish Atlas titles (req.kind "fishAtlas") while every species of the spot is caught.

local AchData = require("../Data/Achievements")
local Achievements = require("./Achievements")
local Bestiary = require("./Bestiary")
local FishAtlas = require("./FishAtlas")
local BestiaryData = require("../Data/Bestiary")
local Clock = require("../Util/Clock")
local Locale = require("../Util/Locale")
local Main = require("../Data/Quests/Main")
local PathData = require("../Data/Paths")
local Paths = require("./Paths")
local Side = require("../Data/Quests/Side")
local TitleData = require("../Data/Titles")

type TitleDef = TitleData.TitleDef

local Titles = {}

-- Account facts a title may need (server: MonetizationService.HasVip; client: the replicated `vip` branch) and, S123,
-- the account's owned cosmetics (account.cosmetics.owned) for bought titles.
-- one context argument for every account-dependent title kind (S121 vip, S123 cosmetic)
-- S125: `now` for timed titles (unix seconds; nil = Clock.now()).
-- S151: `ach` = the account's done achievements (account.ach.done).
export type Context = { vip: boolean?, owned: { [string]: boolean }?, now: number?, ach: { [string]: number }? }

Titles.NONE = TitleData.NONE

-- Progress of a character towards a requirement kind.
local function progress(character: any, kind: string): number
	if kind == "level" then
		return character.level or 0
	elseif kind == "mainDone" then
		return if character.quests then character.quests.mainDone or 0 else 0
	elseif kind == "pvpKills" then
		return if character.pvp then character.pvp.kills or 0 else 0
	elseif kind == "duelsWon" then
		return if character.pvp then character.pvp.duelsWon or 0 else 0
	end
	return 0
end

-- S138: the leading direction of the active set (nil for a view without a class).
local function mainPathOf(character: any): string?
	if type(character) ~= "table" or type(character.class) ~= "string" then
		return nil
	end
	return Paths.mainOf(character)
end

-- Drzewka 2.0: the main branch of the leading direction (Logic/Paths.branchOf once the engine has it; nil before).
local function mainBranchOf(character: any): string?
	if type(character) ~= "table" or type(character.class) ~= "string" then
		return nil
	end
	local branchOf = (Paths :: any).branchOf
	if type(branchOf) ~= "function" then
		return nil
	end
	local branch = branchOf(character)
	return if type(branch) == "string" then branch else nil
end

-- Whether a mainPath requirement holds for this leading direction / main branch; the branch may come as its own id
-- ("standard") or the full id ("guardian.standard").
local function pathMatches(req: any, main: string?, branch: string?): boolean
	if main == nil or req.path ~= main then
		return false
	end
	if req.branch == nil then
		return true
	end
	return branch == req.branch or branch == `{req.path}.{req.branch}`
end

local function nowOf(ctx: Context?): number
	return if ctx ~= nil and type(ctx.now) == "number" then ctx.now else Clock.now()
end

-- S125: until when the timed title `id` is unlocked (nil = never granted or the data is broken).
function Titles.timedUntil(character: any, id: string): number?
	local timed = if type(character) == "table" then character.timedTitles else nil
	local untilTs = if type(timed) == "table" then timed[id] else nil
	return if type(untilTs) == "number" then untilTs else nil
end

-- S128: the season of the latest finished arena season at `tier` (character.arena.titles[tier]), nil when none.
function Titles.arenaSeason(character: any, tier: string): string?
	local arena = if type(character) == "table" then character.arena else nil
	local titles = if type(arena) == "table" then arena.titles else nil
	local season = if type(titles) == "table" then titles[tier] else nil
	return if type(season) == "string" and season ~= "" then season else nil
end

-- Q-poboczne (2026-12-15): whether every quest of a side arc is done (character.quests.side.done; partial data tolerated).
local function arcDone(character: any, arc: string): boolean
	local quests = if type(character) == "table" then character.quests else nil
	local side = if type(quests) == "table" then quests.side else nil
	local done = if type(side) == "table" then side.done else nil
	local list = Side.byArc[arc]
	if type(done) ~= "table" or list == nil or #list == 0 then
		return false
	end
	for _, quest in list do
		if not done[quest.id] then
			return false
		end
	end
	return true
end

-- Q-poboczne: the answer saved for a quest (character.quests.said), nil when none.
local function saidOf(character: any, questId: string): string?
	local quests = if type(character) == "table" then character.quests else nil
	local said = if type(quests) == "table" then quests.said else nil
	local value = if type(said) == "table" then said[questId] else nil
	return if type(value) == "string" then value else nil
end

local function meets(character: any, def: TitleDef, ctx: Context?): boolean
	local req = def.req
	if req.kind == "sideArc" then
		if not arcDone(character, req.arc) then
			return false
		end
		local said = req.said
		if said then
			local answer = saidOf(character, said.quest)
			if said.is ~= nil and answer ~= said.is then
				return false
			end
			if said.isNot ~= nil and answer == said.isNot then
				return false
			end
		end
		return true
	elseif req.kind == "sideRegion" then
		local arcs = Side.REGIONS[req.region]
		if arcs == nil or #arcs == 0 then
			return false
		end
		for _, arc in arcs do
			if not arcDone(character, arc) then
				return false
			end
		end
		return true
	end
	if req.kind == "timed" then
		local untilTs = Titles.timedUntil(character, def.id)
		return untilTs ~= nil and untilTs > nowOf(ctx)
	elseif req.kind == "mainPath" then
		return pathMatches(req, mainPathOf(character), mainBranchOf(character))
	elseif req.kind == "vip" then
		return ctx ~= nil and ctx.vip == true
	elseif req.kind == "cosmetic" then
		return ctx ~= nil and ctx.owned ~= nil and ctx.owned[req.id] == true
	elseif req.kind == "achievement" then
		-- S151: either scope; achievement ids are unique over both
		local own = if type(character) == "table" and type(character.ach) == "table" then character.ach.done else nil
		if type(own) == "table" and own[req.id] ~= nil then
			return true
		end
		return ctx ~= nil and ctx.ach ~= nil and ctx.ach[req.id] ~= nil
	elseif req.kind == "arenaSeason" then
		-- S128: only the character (character.arena.titles[tier]); the account context stays as it is
		return Titles.arenaSeason(character, req.tier) ~= nil
	elseif req.kind == "bestiary" then
		local branch = if type(character) == "table" then character.ach else nil
		if req.region then
			return Bestiary.regionComplete(branch, req.region)
		end
		return #Bestiary.completeRegions(branch) >= #BestiaryData.REGIONS
	elseif req.kind == "fishAtlas" then
		-- owner 2026-12-16 (lowienie-R02): every species of the spot caught (character.fishAtlas)
		return FishAtlas.spotDone(if type(character) == "table" then character.fishAtlas else nil, req.spot)
	end
	return progress(character, req.kind) >= (req :: any).value
end

-- S123: the context of an account (anything with cosmetics.owned) and its VIP state (a subscription is not in the
-- account: the server passes MonetizationService.HasVip, the client the replicated `vip` branch).
function Titles.contextOf(account: any, vip: boolean?, now: number?): Context
	local cosmetics = if type(account) == "table" then account.cosmetics else nil
	local owned = if type(cosmetics) == "table" and type(cosmetics.owned) == "table" then cosmetics.owned else nil
	-- S151: the account's done achievements
	local ach = if type(account) == "table" then account.ach else nil
	local done = if type(ach) == "table" and type(ach.done) == "table" then ach.done else nil
	return { vip = vip == true, owned = owned, now = now, ach = done }
end

-- S125: a new map with `id` unlocked until `untilTs` (the later of the old and the new term; the input is not
-- changed, so a repeated grant never shortens a title).
function Titles.grantTimed(timed: { [string]: number }?, id: string, untilTs: number): { [string]: number }
	local out: { [string]: number } = if type(timed) == "table" then table.clone(timed) else {}
	local old = out[id]
	out[id] = if type(old) == "number" then math.max(old, untilTs) else untilTs
	return out
end

-- S125: a copy without the entries that ended at or before `now`, and whether anything was removed.
function Titles.pruneTimed(timed: { [string]: number }?, now: number): ({ [string]: number }, boolean)
	local out: { [string]: number } = {}
	local removed = false
	if type(timed) == "table" then
		for id, untilTs in timed do
			if type(untilTs) == "number" and untilTs > now then
				out[id] = untilTs
			else
				removed = true
			end
		end
	end
	return out, removed
end

local function find(id: string, list: { TitleDef }?): TitleDef?
	if list == nil then
		return TitleData.get(id)
	end
	for _, def in list do
		if def.id == id then
			return def
		end
	end
	return nil
end

-- S128: the arguments of a title's name: { season = "YYYYMM" } for a title with seasonArg (the client formats it,
-- Logic/ArenaRules.seasonLabel), nil otherwise or without a season. Only for the name, never for unlocking.
function Titles.argsOf(character: any, id: string, list: { TitleDef }?): { [string]: string }?
	local def = find(id, list)
	if not def or def.seasonArg ~= true or def.req.kind ~= "arenaSeason" then
		return nil
	end
	local season = Titles.arenaSeason(character, (def.req :: any).tier)
	return if season then { season = season } else nil
end

function Titles.isUnlocked(character: any, id: string, list: { TitleDef }?, ctx: Context?): boolean
	local def = find(id, list)
	return def ~= nil and meets(character, def, ctx)
end

-- Unlocked title ids in display order.
function Titles.unlocked(character: any, list: { TitleDef }?, ctx: Context?): { string }
	local result = {}
	for _, def in list or TitleData.list do
		if meets(character, def, ctx) then
			table.insert(result, def.id)
		end
	end
	return result
end

-- Owner 2026-10-21, powroty/tytuly 2026-12-15: the title to show is the chosen one while it is still unlocked, nothing
-- otherwise (nil = never chose, Titles.NONE = hidden). The leading direction's title is no longer the default: a title
-- over the head means the player picked it (characters that never chose lose the path title, a chosen one stays).
function Titles.shown(character: any, list: { TitleDef }?, ctx: Context?): string?
	local chosen = if type(character) == "table" then character.title else nil
	if type(chosen) ~= "string" or chosen == Titles.NONE then
		return nil
	end
	return if Titles.isUnlocked(character, chosen, list, ctx) then chosen else nil
end

-- powroty/tytuly 2026-12-15: the four rarities, lowest first, and their order (1 common .. 4 legendary, 0 unknown).
export type Rarity = TitleData.Rarity
Titles.RARITIES = TitleData.RARITIES
Titles.rank = TitleData.rank

-- The text of a title's name as it is drawn: a legendary title between two ◆ (the nameplate, the catalog, the preview).
function Titles.decorate(rarity: string?, name: string): string
	return if rarity == "legendary" then `◆ {name} ◆` else name
end

-- A Localization key exists (an "@key" argument of a source line resolves only when it does).
local function hasKey(key: string): boolean
	return Locale.has(key, "en") and Locale.has(key, "pl")
end

-- The default "where from" line of a requirement: a key title.src.<kind> and its arguments; an argument "@key" is a
-- Localization key itself (a quest, a path, an achievement, an arena tier).
local function defaultSource(req: any): (string, { [string]: any }?)
	local kind = req.kind
	if kind == "level" or kind == "duelsWon" or kind == "pvpKills" then
		return `title.src.{kind}`, { value = req.value }
	elseif kind == "mainDone" then
		local quest = Main.list[req.value]
		return "title.src.mainDone", if quest then { quest = `@quest.{quest.id}.title` } else nil
	elseif kind == "mainPath" then
		local path = PathData.get(req.path)
		if path and req.branch then
			-- drzewka 2.0: a branch title names the direction and its branch
			local branchKey = `path.{req.path}.branch.{req.branch}.name`
			return "title.src.mainBranch", { path = `@{path.nameKey}`, branch = `@{branchKey}` }
		end
		return "title.src.mainPath", if path then { path = `@{path.nameKey}` } else nil
	elseif kind == "arenaSeason" then
		return "title.src.arenaSeason", { tier = `@arena.tier.{req.tier}` }
	elseif kind == "achievement" then
		return "title.src.achievement", { name = `@ach.{req.id}.name` }
	end
	if kind == "fishAtlas" then
		return "title.src.fishAtlas", { spot = `@gather.fishing_{req.spot}` }
	end
	return `title.src.{kind}`, nil
end

-- Owner 2026-10-21, powroty/tytuly 2026-12-15 (audit "osiagniecia" #13: "Za fabułę", "Za osiągnięcie" said nothing):
-- where a title comes from, as a Localization key and its arguments: the title's own `source` (Data/Titles) or the
-- default of its requirement ("Story: <quest>", "Deed: <achievement>", "Arena season: Gold", "Level 50"). An argument
-- "@key" names a Localization key (UI/TitleText resolves it); when such a key is missing (an achievement that another
-- system renamed) the line falls back to the plain title.src.<kind>.any, so no "{name}" ever shows.
function Titles.sourceOf(def: TitleDef): (string, { [string]: any }?)
	local key: string, args: { [string]: any }?
	if def.source then
		key, args = def.source.key, def.source.args
	else
		key, args = defaultSource(def.req)
	end
	if args then
		for _, value in args do
			if type(value) == "string" and string.sub(value, 1, 1) == "@" and not hasKey(string.sub(value, 2)) then
				return `title.src.{def.req.kind}.any`, nil
			end
		end
	elseif def.source == nil and string.find(Locale.T(key, nil, "en"), "{", 1, true) then
		-- a default line with a placeholder and nothing to fill it (a quest index past the story)
		return `title.src.{def.req.kind}.any`, nil
	end
	return key, args
end

-- A path title of another class never unlocks on this character, so its catalog leaves it out.
local function forClass(def: TitleDef, class: string?): boolean
	local req: any = def.req
	if req.kind ~= "mainPath" or class == nil then
		return true
	end
	local path = PathData.get(req.path)
	return path == nil or path.class == class
end

-- powroty/tytuly 2026-12-15: a row of the title catalog.
export type Entry = {
	id: string,
	rarity: Rarity,
	unlocked: boolean,
	current: boolean, -- the shown title (exactly one row, or none when no title shows)
	bought: boolean, -- premium currency / VIP / paid track (marked in the catalog)
	secret: boolean, -- locked and secret: the catalog hides its name and source
	untilTs: number?, -- a timed title's end while it is unlocked
}

-- powroty/tytuly 2026-12-15 (audit "osiagniecia" §d.2): every title this character can ever wear, locked ones too:
-- grouped by rarity (legendary first), inside a group the unlocked ones first, then the list order. Path titles of
-- other classes are left out. New titles of other systems (their own block at the end of Data/Titles, with rarity and
-- source) show up here by themselves.
function Titles.catalog(character: any, list: { TitleDef }?, ctx: Context?): { Entry }
	local shownId = Titles.shown(character, list, ctx)
	local class = if type(character) == "table" and type(character.class) == "string" then character.class else nil
	local out: { Entry } = {}
	local order: { [string]: number } = {}
	for index, def in list or TitleData.list do
		local mine = forClass(def, class)
		local unlocked: boolean = mine and type(character) == "table" and meets(character, def, ctx)
		-- merge powroty/kronika: a legacy title (no longer earned) is listed only for whoever has it
		local listed = mine and (def.legacy ~= true or meets(character, def, ctx))
		if listed then
			order[def.id] = index
			table.insert(out, {
				id = def.id,
				rarity = def.rarity,
				unlocked = unlocked,
				current = def.id == shownId,
				bought = def.bought == true,
				secret = def.secret == true and not unlocked,
				untilTs = if unlocked and def.req.kind == "timed" then Titles.timedUntil(character, def.id) else nil,
			})
		end
	end
	table.sort(out, function(a: Entry, b: Entry): boolean
		local ra, rb = Titles.rank(a.rarity), Titles.rank(b.rarity)
		if ra ~= rb then
			return ra > rb
		end
		if a.unlocked ~= b.unlocked then
			return a.unlocked
		end
		return order[a.id] < order[b.id]
	end)
	return out
end

-- AUD-postac2 (audyt R01 postac-okno P7): (have, need) of a title that counts towards a number, for the catalog's
-- "you have 34": level, story, PvP and duel counts, the arcs of a side region, the bestiary tiers of a region (or the
-- regions mastered), and with `ach` (Logic/Achievements state, AchievementView.read) a deed with a goal above 1.
-- nil for a title with nothing to count (a direction, a bought or timed one, a one-step deed). `have` is at most `need`.
function Titles.progressOf(character: any, def: TitleDef, ach: Achievements.State?): (number?, number?)
	local req: any = def.req
	local kind = req.kind
	local have: number?, need: number? = nil, nil
	if kind == "level" or kind == "mainDone" or kind == "pvpKills" or kind == "duelsWon" then
		have, need = if type(character) == "table" then progress(character, kind) else 0, req.value
	elseif kind == "sideRegion" then
		local arcs = Side.REGIONS[req.region]
		if arcs and #arcs > 0 then
			local n = 0
			for _, arc in arcs do
				if type(character) == "table" and arcDone(character, arc) then
					n += 1
				end
			end
			have, need = n, #arcs
		end
	elseif kind == "bestiary" then
		local branch = if type(character) == "table" then character.ach else nil
		if req.region then
			have, need = Bestiary.regionProgress(branch, req.region)
		else
			have, need = #Bestiary.completeRegions(branch), #BestiaryData.REGIONS
		end
	elseif kind == "fishAtlas" then
		local view = FishAtlas.spot(if type(character) == "table" then character.fishAtlas else nil, req.spot)
		if view then
			have, need = view.caught, #view.species
		end
	elseif kind == "achievement" and ach ~= nil then
		local deed = AchData.get(req.id)
		if deed then
			local value, goal = Achievements.progress(ach, deed)
			if goal > 1 then
				have, need = value, goal
			end
		end
	end
	if have == nil or need == nil or need <= 0 then
		return nil, nil
	end
	return math.clamp(math.floor(have), 0, need), need
end

-- How many entries of a catalog are unlocked, and how many there are ("14 / 55").
function Titles.counts(entries: { Entry }): (number, number)
	local have = 0
	for _, entry in entries do
		if entry.unlocked then
			have += 1
		end
	end
	return have, #entries
end

return Titles
