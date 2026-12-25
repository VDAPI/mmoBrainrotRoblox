--!strict
-- What the parts of the look picker share (UI/Components/LookPicker): the look being picked, the open tab, the steps
-- "Cofnij" goes back (Logic/LookHistory), the paid choices and the purchase. It only sets `Look`; the creator and the
-- look window send it to the server, which checks everything again.
--   * a hairstyle with its own colour range (Logic/CharacterLook.hairColors) shows the nearest colour it offers; the
--     colour picked last comes back on the next hairstyle that has it (hair fixes 2026-10-31);
--   * a paid choice (Data/ClassLooks `paid`) the account does not own may be picked and seen on the figure; it shows
--     its price and "Buy" (owner 2026-12-07, the look shop). `Keep`: the look the character wears, never locked;
--   * the man / woman switch (owner 2026-12-25): each has its own faces, hairstyles and brows, a woman no beard
--     (Logic/CharacterLook.choices); what was picked for one comes back with it while the window is open.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AvatarBuild = require(ReplicatedStorage.Shared.Util.AvatarBuild)
local BodyLooks = require(ReplicatedStorage.Shared.Data.BodyLooks)
local CharacterLook = require(ReplicatedStorage.Shared.Logic.CharacterLook)
local ClassLooks = require(ReplicatedStorage.Shared.Data.ClassLooks)
local CosmeticRules = require(ReplicatedStorage.Shared.Logic.CosmeticRules)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local FaceKit = require(ReplicatedStorage.Shared.Data.FaceKit)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local LookHistory = require(ReplicatedStorage.Shared.Logic.LookHistory)
local LookLayout = require(ReplicatedStorage.Shared.Logic.LookLayout)
local LookShots = require(ReplicatedStorage.Shared.Logic.LookShots)
local LookTiles = require(ReplicatedStorage.Shared.Data.LookTiles)
local LookTilesK = require(ReplicatedStorage.Shared.Data.LookTilesK)
local PremiumConfirm = require(script.Parent.Parent.Parent.PremiumConfirm)
local Rng = require(ReplicatedStorage.Shared.Logic.Rng)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local StarterOutfits = require(ReplicatedStorage.Shared.Data.StarterOutfits)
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
type Step = { look: Look, outfit: string, class: string? }

export type Props = {
	Look: Fusion.Value<Look>,
	Tab: Fusion.Value<string>?, -- the open tab (Logic/LookShots.TABS); the preview follows it
	-- the creator's class and the outfit picked for it (Data/StarterOutfits id, "" = the one the account already wears
	-- on that class): the class's starting outfits are the picker's first tab
	ClassId: Fusion.StateObject<string>?,
	Outfit: Fusion.Value<string>?,
	Keep: UsedAs<any>?,
	-- owner 2026-12-11: the Roblox avatar is worn, so the body's choices would not show
	BodyLocked: UsedAs<boolean>?,
	-- the face, hairstyle, brows and beard a man (nil) or a woman ("f") starts with; nil = CharacterLook.defaultLook
	Start: ((sex: string?) -> Look)?,
}

export type Model = {
	look: Fusion.Value<Look>,
	tab: Fusion.Value<string>,
	bodyLocked: Fusion.Computed<boolean>,
	canUndo: Fusion.Value<boolean>,
	moved: Fusion.Value<number>, -- counts the looks that did not come from a tile (the shelf then shows the new choice)
	tabs: { string },
	list: (use: Fusion.Use, field: string) -> { Entry }, -- its choices ("body": the silhouettes, "outfit": the outfits)
	counts: (use: Fusion.Use) -> { [string]: number },
	sex: Fusion.Computed<string?>, -- "f" = a woman
	setSex: (sex: string?) -> (),
	has: (use: Fusion.Use, tab: string) -> boolean, -- whether the tab is there for this sex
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

-- The silhouette whose notches these are ("" = the player's own).
local presetOf: { [string]: string } = {}
for _, preset in BodyLooks.presets do
	presetOf[CharacterLook.bodyCode(preset.notches)] = preset.id
end

type Lists = { lists: { [string]: { Entry } }, counts: { [string]: number } }

local function listsNow(sex: string?): Lists
	local out: { [string]: { Entry } } = {}
	for _, field in CharacterLook.FIELDS do
		out[field.key] = CharacterLook.choices(field.key, sex) :: any
	end
	local hairs: { Entry } = {}
	for _, hair in CharacterLook.choices("hair", sex) do
		if AvatarBuild.hairAvailable(hair.id) then
			table.insert(hairs, hair)
		end
	end
	out.hair = hairs
	if not FaceKit.hasBrows() then
		out.brows = {}
	end
	out.body = BodyLooks.presets :: any
	local counts: { [string]: number } = {}
	for field, list in out do
		counts[field] = #list
	end
	counts.outfit = LookLayout.K.columnsOutfit
	return { lists = out, counts = counts }
end

local function picksOf(look: any): { [string]: any }
	local out: { [string]: any } = {}
	for _, key in CharacterLook.SEX_FIELDS do
		out[key] = look[key]
	end
	return out
end

function Model.new(scope: Scope, props: Props): Model
	local look = props.Look
	local tab: Fusion.Value<string> = props.Tab or scope:Value("face")
	local owned = State.Value({ "account", "cosmetics", "owned" })
	local shards = State.Value({ "account", "dragonShards" })
	local history = LookHistory.new() :: LookHistory.History<Step>
	local canUndo = scope:Value(false)
	local moved = scope:Value(0)
	local men, women = listsNow(nil), listsNow("f")
	local sex = scope:Computed(function(use): string?
		return CharacterLook.savedSex(use(look))
	end)
	local function lists(use: Fusion.Use): Lists
		return if use(sex) == "f" then women else men
	end
	local function start(of: string?): Look
		return if props.Start then props.Start(of) else CharacterLook.defaultLook(of)
	end
	-- what the player picked for the sex not shown now ("m", "f"); nothing = its start
	local kept: { [string]: { [string]: any } } = {}
	-- a woman has no beard tab, however she came (the switch, "Cofnij")
	scope:Observer(sex):onChange(function()
		if peek(sex) == "f" and peek(tab) == "beard" then
			tab:set("face")
		end
	end)
	local classId = props.ClassId
	local outfit: Fusion.Value<string> = props.Outfit or scope:Value("")
	-- the hair colour the player picked last
	local hairColor: string? = nil
	-- the tile field pressed last on each tab
	local pressed = scope:Value({} :: { [string]: string })

	-- the pictures of the sex on the switch; the tabs' own are on the men's sheets
	local function ensure()
		local woman = peek(sex) == "f"
		local files = { LookTiles.SHEETS, if woman then LookTilesK.SHEETS else nil :: any }
		if classId then
			table.insert(files, StarterOutfits.SHEETS)
			if woman then
				table.insert(files, StarterOutfits.WOMEN_SHEETS)
			end
		end
		for _, sheets in files do
			for _, file in sheets do
				UiArtState.ensure(file)
			end
		end
	end
	ensure()
	scope:Observer(sex):onChange(ensure)

	local function current(): any
		return CharacterLook.normalize(peek(look))
	end
	local function step(before: Look): Step
		return { look = before, outfit = peek(outfit), class = if classId then peek(classId) else nil }
	end
	-- a choice of the player's: one step back
	local own = false
	local function change(before: Look, after: Look, drag: string?)
		LookHistory.keep(history, step(before), drag)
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
			if field == "outfit" then
				return if classId then StarterOutfits.of(use(classId)) :: any else {}
			end
			return lists(use).lists[field]
		end,
		counts = function(use: Fusion.Use): { [string]: number }
			return lists(use).counts
		end,
		sex = sex,

		setSex = function(to: string?)
			local before = current()
			if before.sex == to then
				return
			end
			-- an untouched start is not kept: it follows the class
			local picks = picksOf(before)
			local untouched = true
			for key, id in picksOf(start(before.sex)) do
				untouched = untouched and picks[key] == id
			end
			kept[before.sex or "m"] = if untouched then nil :: any else picks
			local after = CharacterLook.withSex(before, to, kept[to or "m"] or picksOf(start(to))) :: any
			after.hairColor = CharacterLook.fitHairColor(after.hair, hairColor or before.hairColor)
			change(before, after)
		end,

		has = function(use: Fusion.Use, name: string): boolean
			return name ~= "beard" or use(sex) ~= "f"
		end,

		value = function(use: Fusion.Use, field: string): string
			if field == "outfit" then
				return use(outfit)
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
			if field == "outfit" then
				if peek(outfit) ~= id then
					LookHistory.keep(history, step(before))
					canUndo:set(true)
					outfit:set(id)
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
			LookHistory.keep(history, step(current()))
			canUndo:set(true)
			look:set(CharacterLook.random(function()
				return rng:next()
			end, function(field: string, id: string): boolean
				return field ~= "hair" or AvatarBuild.hairAvailable(id)
			end, peek(sex)))
		end,

		undo = function()
			local before = LookHistory.undo(history)
			canUndo:set(#history.past > 0)
			if before then
				-- an outfit of the class picked before stays off
				if classId and before.class == peek(classId) then
					outfit:set(before.outfit)
				end
				look:set(before.look)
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
