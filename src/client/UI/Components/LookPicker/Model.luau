--!strict
-- What the parts of the look picker share (UI/Components/LookPicker): the look being picked, the open tab, the steps
-- "Cofnij" goes back (Logic/LookHistory), the paid choices and the purchase. It only sets `Look`; the creator and the
-- look window send it to the server, which checks everything again.
--   * a hairstyle with its own colour range (Logic/CharacterLook.hairColors) shows the nearest colour it offers; the
--     colour picked last comes back on the next hairstyle that has it (hair fixes 2026-10-31);
--   * a paid choice (Data/ClassLooks `paid`) the account does not own may be picked and seen on the figure; it shows
--     its price and "Buy" (owner 2026-12-07, the look shop). `Keep`: the look the character wears, never locked.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AvatarBuild = require(ReplicatedStorage.Shared.Util.AvatarBuild)
local BodyLooks = require(ReplicatedStorage.Shared.Data.BodyLooks)
local CharacterLook = require(ReplicatedStorage.Shared.Logic.CharacterLook)
local ClassLooks = require(ReplicatedStorage.Shared.Data.ClassLooks)
local CosmeticRules = require(ReplicatedStorage.Shared.Logic.CosmeticRules)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local FaceKit = require(ReplicatedStorage.Shared.Data.FaceKit)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HeroLooks = require(ReplicatedStorage.Shared.Data.HeroLooks)
local LookHistory = require(ReplicatedStorage.Shared.Logic.LookHistory)
local LookLayout = require(ReplicatedStorage.Shared.Logic.LookLayout)
local LookShots = require(ReplicatedStorage.Shared.Logic.LookShots)
local LookTiles = require(ReplicatedStorage.Shared.Data.LookTiles)
local PremiumConfirm = require(script.Parent.Parent.Parent.PremiumConfirm)
local Rng = require(ReplicatedStorage.Shared.Logic.Rng)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)
local WeeklyClock = require(script.Parent.Parent.Parent.WeeklyClock)
local WeeklyOffer = require(ReplicatedStorage.Shared.Logic.WeeklyOffer)

local peek = Fusion.peek

type Scope = Fusion.Scope<typeof(Fusion)>
type UsedAs<T> = Fusion.UsedAs<T>
export type Look = ClassLooks.Look
export type Entry = { id: string, color: string? }

export type Props = {
	Look: Fusion.Value<Look>,
	Tab: Fusion.Value<string>?, -- the open tab (Logic/LookShots.TABS); the preview follows it
	-- the creator's class: its ready-made heroes (Data/HeroLooks) are the picker's first tab
	ClassId: Fusion.StateObject<string>?,
	Keep: UsedAs<any>?,
	-- owner 2026-12-11: the Roblox avatar is worn, so the body's choices would not show
	BodyLocked: UsedAs<boolean>?,
}

export type Model = {
	look: Fusion.Value<Look>,
	tab: Fusion.Value<string>,
	bodyLocked: Fusion.Computed<boolean>,
	canUndo: Fusion.Value<boolean>,
	moved: Fusion.Value<number>, -- counts the looks that did not come from a tile (the shelf then shows the new choice)
	tabs: { string },
	list: (use: Fusion.Use, field: string) -> { Entry }, -- its choices ("body": the silhouettes, "hero": the heroes)
	counts: { [string]: number },
	value: (use: Fusion.Use, field: string) -> string,
	pick: (field: string, id: string) -> (),
	body: (code: string, drag: string?) -> (),
	release: () -> (),
	random: () -> (),
	undo: () -> (),
	offered: (use: Fusion.Use, field: string, id: string) -> boolean,
	lockOf: (use: Fusion.Use, field: string, id: string) -> Cosmetics.Def?,
	priceOf: (use: Fusion.Use, def: Cosmetics.Def) -> number,
	locked: (use: Fusion.Use, tab: string) -> CharacterLook.Locked?, -- the first paid choice on a tab
	nameOf: (use: Fusion.Use, field: string, id: string) -> string,
	shown: (use: Fusion.Use, tab: string) -> string, -- the tile field whose choice names the tab
	buy: (def: Cosmetics.Def) -> (),
}

local Model = {}

-- The whole look of a ready-made hero; a hairstyle the place cannot show falls back to the default one.
function Model.heroLook(hero: HeroLooks.HeroLook): Look
	local out = table.clone(hero.look) :: any
	if not AvatarBuild.hairAvailable(out.hair) then
		out.hair = nil
	end
	return CharacterLook.normalize(out)
end

-- Which of the class's heroes a look is, nil once anything in it was changed.
function Model.heroOf(classId: string, look: any): string?
	for _, hero in HeroLooks.of(classId) do
		if CharacterLook.same(Model.heroLook(hero), look) then
			return hero.id
		end
	end
	return nil
end

-- The silhouette whose notches these are ("" = the player's own).
local presetOf: { [string]: string } = {}
for _, preset in BodyLooks.presets do
	presetOf[CharacterLook.bodyCode(preset.notches)] = preset.id
end

local function listsNow(): { [string]: { Entry } }
	local out: { [string]: { Entry } } = {}
	for _, field in CharacterLook.FIELDS do
		out[field.key] = field.list :: any
	end
	local hairs: { Entry } = {}
	for _, hair in ClassLooks.HAIRS :: { any } do
		if AvatarBuild.hairAvailable(hair.id) then
			table.insert(hairs, hair)
		end
	end
	out.hair = hairs
	if not FaceKit.hasBrows() then
		out.brows = {}
	end
	out.body = BodyLooks.presets :: any
	return out
end

function Model.new(scope: Scope, props: Props): Model
	local look = props.Look
	local tab: Fusion.Value<string> = props.Tab or scope:Value("face")
	local owned = State.Value({ "account", "cosmetics", "owned" })
	local shards = State.Value({ "account", "dragonShards" })
	local history = LookHistory.new() :: LookHistory.History<Look>
	local canUndo = scope:Value(false)
	local moved = scope:Value(0)
	local lists = listsNow()
	local counts: { [string]: number } = {}
	for field, list in lists do
		counts[field] = #list
	end
	counts.hero = LookLayout.K.columnsHero
	local classId = props.ClassId
	local hero = scope:Computed(function(use): string
		return if classId then Model.heroOf(use(classId), use(look)) or "" else ""
	end)
	-- the hair colour the player picked last
	local hairColor: string? = nil
	-- the tile field pressed last on each tab
	local pressed = scope:Value({} :: { [string]: string })

	for _, file in LookTiles.SHEETS do
		UiArtState.ensure(file)
	end
	if classId then
		for _, file in HeroLooks.SHEETS do
			UiArtState.ensure(file)
		end
	end

	local function current(): any
		return CharacterLook.normalize(peek(look))
	end
	-- a choice of the player's: one step back
	local own = false
	local function change(before: Look, after: Look, drag: string?)
		LookHistory.keep(history, before, drag)
		canUndo:set(true)
		own = true
		look:set(after)
		own = false
	end
	-- a look from anywhere else ("Losuj", "Cofnij", another class's own look, the server's)
	scope:Observer(look):onChange(function()
		if not own then
			hairColor = nil
			moved:set(peek(moved) + 1)
		end
	end)
	local function ownedNow(use: Fusion.Use): { [string]: boolean }?
		local map = use(owned)
		return if type(map) == "table" then map else nil
	end
	local function keep(use: Fusion.Use): any
		return if props.Keep ~= nil then use(props.Keep) else nil
	end

	local self: Model
	self = {
		look = look,
		tab = tab,
		bodyLocked = scope:Computed(function(use): boolean
			return if props.BodyLocked ~= nil then use(props.BodyLocked) == true else false
		end),
		canUndo = canUndo,
		moved = moved,
		tabs = if classId then LookShots.CREATOR_TABS else LookShots.TABS,
		list = function(use: Fusion.Use, field: string): { Entry }
			if field == "hero" then
				return if classId then HeroLooks.of(use(classId)) :: any else {}
			end
			return lists[field]
		end,
		counts = counts,

		value = function(use: Fusion.Use, field: string): string
			if field == "hero" then
				return use(hero)
			end
			local now = CharacterLook.normalize(use(look)) :: any
			return if field == "body" then presetOf[now.body] or "" else now[field]
		end,

		pick = function(field: string, id: string)
			local before = current()
			for name, page in LookLayout.PAGES do
				if table.find(page.tiles, field) or page.strip == field then
					local map = table.clone(peek(pressed))
					map[name] = field
					pressed:set(map)
				end
			end
			if field == "hero" then
				for _, entry in HeroLooks.of(if classId then peek(classId) else "") do
					if entry.id == id and peek(hero) ~= id then
						hairColor = nil
						change(before, Model.heroLook(entry))
					end
				end
				return
			end
			if field == "body" then
				for _, preset in BodyLooks.presets do
					if preset.id == id then
						self.body(CharacterLook.bodyCode(preset.notches))
					end
				end
				return
			end
			if before[field] == id then
				return
			end
			local after = table.clone(before)
			if field == "hair" then
				-- the remembered colour holds while the look still shows it (Random or an undo replace it)
				local wanted = hairColor
				if not wanted or CharacterLook.fitHairColor(before.hair, wanted) ~= before.hairColor then
					wanted = before.hairColor
				end
				hairColor = wanted
				after.hairColor = CharacterLook.fitHairColor(id, wanted :: string)
			elseif field == "hairColor" then
				hairColor = id
			end
			after[field] = id
			change(before, after)
		end,

		body = function(code: string, drag: string?)
			local before = current()
			if before.body == code then
				return
			end
			local after = table.clone(before)
			after.body = code
			change(before, after, drag)
		end,

		release = function()
			LookHistory.release(history)
		end,

		random = function()
			local rng = Rng.new(math.floor(os.clock() * 1000) % 2147483647)
			LookHistory.keep(history, current())
			canUndo:set(true)
			look:set(CharacterLook.random(function()
				return rng:next()
			end, function(field: string, id: string): boolean
				return field ~= "hair" or AvatarBuild.hairAvailable(id)
			end))
		end,

		undo = function()
			local before = LookHistory.undo(history)
			canUndo:set(#history.past > 0)
			if before then
				look:set(before)
			end
		end,

		offered = function(use: Fusion.Use, field: string, id: string): boolean
			if field ~= "hairColor" then
				return true
			end
			return table.find(CharacterLook.hairColors(CharacterLook.normalize(use(look)).hair), id) ~= nil
		end,

		lockOf = function(use: Fusion.Use, field: string, id: string): Cosmetics.Def?
			local def = CharacterLook.choiceCosmetic(field, id)
			if not def then
				return nil
			end
			local worn = keep(use)
			if type(worn) == "table" and (CharacterLook.normalize(worn) :: any)[field] == id then
				return nil
			end
			return if CosmeticRules.ownsIn(def, ownedNow(use)) then nil else def
		end,

		priceOf = function(use: Fusion.Use, def: Cosmetics.Def): number
			return WeeklyOffer.priceOf(def.id, use(WeeklyClock.WeekStart)) or def.price
		end,

		locked = function(use: Fusion.Use, name: string): CharacterLook.Locked?
			local page = LookLayout.PAGES[name]
			for _, lock in CharacterLook.locked(use(look), ownedNow(use) or {}, keep(use)) do
				if
					page
					and (
						table.find(page.tiles, lock.field)
						or page.strip == lock.field
						or table.find(page.swatches, lock.field)
						or page.pinned == lock.field
					)
				then
					return lock
				end
			end
			return nil
		end,

		nameOf = function(use: Fusion.Use, field: string, id: string): string
			if field == "body" then
				return Text.get(use, `look.body.{id}`)
			elseif field == "skin" then
				-- the natural skins are numbered, every other colour has a name
				for i, skin in ClassLooks.SKINS do
					if skin.id == id and i <= CharacterLook.NATURAL_SKINS then
						return Text.get(use, "look.skin.n", { n = i })
					end
				end
			end
			return Text.get(use, `look.{field}.{id}`)
		end,

		shown = function(use: Fusion.Use, name: string): string
			local page = LookLayout.PAGES[name] or LookLayout.PAGES.face
			return use(pressed)[name] or page.tiles[1]
		end,

		buy = function(def: Cosmetics.Def)
			local price = self.priceOf(peek :: any, def)
			PremiumConfirm.ask({
				name = Text.now(def.nameKey),
				desc = Text.now("wardrobe.kind.look"),
				price = price,
				shards = peek(shards) or 0,
				remote = "PremiumBuyCosmetic",
				arg = def.id,
				arg2 = price,
			})
		end,
	}

	return self
end

-- A press on a choice: the hairstyle's colours it does not offer only sound.
function Model.press(m: Model, field: string, id: string)
	if not m.offered(peek :: any, field, id) then
		Sounds.play("error")
		return
	end
	Sounds.play("click")
	m.pick(field, id)
end

return Model
