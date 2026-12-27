--!strict
-- What the wardrobe knows and does (UI/Screens/Wardrobe): the open department and kind, the picked and the tried-on
-- things, the tiles of the shelf, the words and buttons of the picked one, the five saved sets. The parts (Preview,
-- Shelf, Picked, Sets) only draw it. Buying asks first (UI/PremiumConfirm); prices are the week's (Logic/WeeklyOffer),
-- sent along because the server refuses another one.
--   * tried on: `tried` is the thing picked last; a tried outfit and a tried dye stay on together (owner 2026-12-12),
--     and a second click on a picked tile takes it off again;
--   * CLASS_DEFAULT: the class's own outfit; AVATAR: the player's Roblox avatar, a tile among the outfits (owner
--     2026-12-11 wanted the switch here). Putting an outfit on leaves the avatar;
--   * an outfit of another class can be bought but not worn; a dye on an outfit that takes none can be neither;
--   * `tones`: the dyes as discs beside the figure on the shelf of outfits, the owned ones first. A disc tries its dye on
--     with the shown outfit and the card becomes the dye's (buy, put on, take off, or where it is won), by the rules of
--     the shelf of dyes. A dye that hardly changes the shown outfit says so before it is bought (Logic/OutfitDye.same).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local BodyB = require(ReplicatedStorage.Shared.Util.BodyB)
local CharacterLook = require(ReplicatedStorage.Shared.Logic.CharacterLook)
local ClassLooks = require(ReplicatedStorage.Shared.Data.ClassLooks)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local CosmeticLights = require(ReplicatedStorage.Shared.Data.CosmeticLights)
local CosmeticLook = require(ReplicatedStorage.Shared.Util.CosmeticLook)
local CosmeticRules = require(ReplicatedStorage.Shared.Logic.CosmeticRules)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local MountData = require(ReplicatedStorage.Shared.Data.Mounts)
local Mounts = require(ReplicatedStorage.Shared.Logic.Mounts)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.Parent.NetCall)
local obtainText = require(script.Parent.Obtain)
local OutfitDye = require(ReplicatedStorage.Shared.Logic.OutfitDye)
local PetBonuses = require(ReplicatedStorage.Shared.Data.PetBonuses)
local PetProgress = require(ReplicatedStorage.Shared.Logic.PetProgress)
local Premium = require(ReplicatedStorage.Shared.Logic.Premium)
local PremiumConfirm = require(script.Parent.Parent.Parent.PremiumConfirm)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local StarterOutfits = require(ReplicatedStorage.Shared.Data.StarterOutfits)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local TitleData = require(ReplicatedStorage.Shared.Data.Titles)
local Toast = require(script.Parent.Parent.Parent.Components.Toast)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)
local WardrobeShelf = require(ReplicatedStorage.Shared.Logic.WardrobeShelf)
local WeeklyClock = require(script.Parent.Parent.Parent.WeeklyClock)
local WeeklyOffer = require(ReplicatedStorage.Shared.Logic.WeeklyOffer)

local peek = Fusion.peek

type Scope = Fusion.Scope<typeof(Fusion)>
type Use = Fusion.Use

export type Props = {
	-- S120: "Top up" (PremiumController.OpenShop("currency")); S121: a locked set opens the "passes" tab
	OpenShop: ((tab: string?) -> ())?,
	OpenLook: (() -> ())?, -- S132: the look window (PremiumController.OpenLook)
	OpenPet: (() -> ())?, -- owner 2026-12-15: the pet window (levels, feeding)
}

-- One tile of the shelf.
export type Item = WardrobeShelf.Entry & {
	name: string, -- as the tile says it
	art: string?, -- its picture (Logic/UiArt key)
	icon: string, -- the glyph without a picture
	color: string, -- hex, behind the picture
	swatch: boolean?, -- a dye: without a picture the badge is a disc of its colour
	price: number?, -- for sale: the week's price
	full: number?, -- and the list price when the week's is lower
	from: string?, -- won in the game: one word
	forBody: Cosmetics.Sex?, -- grey: owned, but cut for the other sex
}

export type Action = {
	Text: string,
	Variant: "primary" | "secondary",
	Price: number?,
	Disabled: boolean?,
	Run: () -> (),
}

-- A dye as a disc beside the figure.
export type Tone = { id: string, color: Color3, owned: boolean }

-- What the card says about the picked thing.
export type Picked = {
	name: string,
	sign: string, -- one line: what it looks like
	source: string, -- one line: where it comes from
	bag: boolean, -- sold in the Dragon Shop (the bag before the line)
	warn: string?, -- in red: why the button is off, or what to know before buying
	info: string, -- behind the (i)
	old: number?, -- the list price, struck through
	link: { Text: string, Run: () -> () }?,
	actions: { Action },
}

local Model = {}

Model.CLASS_DEFAULT = "$class"
Model.AVATAR = "$avatar"

Model.SETS = 5

local function invoke(name: string, ...: any)
	local args = table.pack(...)
	task.spawn(function()
		local ok, err = Net.Invoke(name, table.unpack(args, 1, args.n))
		if ok then
			Sounds.play("success")
		else
			NetCall.fail(err)
		end
	end)
end

-- The kinds of a department in the order of its buttons.
function Model.kindsOf(group: string): { string }
	local out: { string } = {}
	for _, entry in Cosmetics.groups do
		if entry.id == group then
			for _, k in entry.kinds do
				table.insert(out, k :: string)
			end
		end
	end
	return out
end

function Model.groupOf(kind: string): string
	for _, entry in Cosmetics.groups do
		if table.find(Model.kindsOf(entry.id), kind) then
			return entry.id
		end
	end
	return Cosmetics.groups[1].id
end

-- A saved set worth the name (something in it), else nil.
function Model.setAt(list: any, i: number): any
	local set = if type(list) == "table" then list[i] else nil
	if type(set) ~= "table" or type(set.equipped) ~= "table" then
		return nil
	end
	return if next(set.equipped) == nil and set.pet == nil then nil else set
end

local function className(use: Use, id: string?): string
	local class = if id then Classes.get(id) else nil
	return if class then Text.get(use, class.nameKey) else ""
end

local function mountName(use: Use, id: string?): string
	local mount = if id then MountData.get(id) else nil
	return if mount then Text.get(use, mount.nameKey) else ""
end

function Model.new(scope: Scope, props: Props, startKind: string?, startTry: Cosmetics.Def?)
	local kind =
		scope:Value(if startKind and table.find(Cosmetics.kinds, startKind :: any) then startKind else "outfit")
	local group = scope:Computed(function(use): string
		return Model.groupOf(use(kind))
	end)
	local account = State.Value({ "account" })
	local shards = State.Value({ "account", "dragonShards" })
	local titleState = State.Value({ "character", "title" }) -- S123: bought titles are worn on the character
	local classId = State.Value({ "character", "class" })
	local charLook = State.Value({ "character", "look" })
	-- 2026-12-25: the sex the outfits have to fit, nil while the game has no switch
	local sex = scope:Computed(function(use): Cosmetics.Sex?
		return CharacterLook.fitOf(use(charLook))
	end)
	local lookFree = State.Value({ "character", "lookFree" })
	local mountState = State.Value({ "character", "mounts" })
	local passes = State.Value({ "passes" })
	local saved = State.Value({ "account", "outfits" })

	-- The free starting outfits are drawn from the creator's sheets (Logic/UiArt), which are no atlas: nothing else loads
	-- them in the game, and without them their tiles stay a badge.
	for _, file in StarterOutfits.SHEETS do
		UiArtState.ensure(file)
	end

	local tried = scope:Value(if startTry then startTry.id else nil :: string?)
	local keptOutfit = scope:Value(nil :: string?)
	local keptDye = scope:Value(nil :: string?)
	local toneCard = scope:Value(nil :: string?) -- the dye picked on a disc: the card shows it, not the outfit
	-- owner 2026-12-12: the mount whose looks the shelf shows (nil: the active one)
	local shownMount = scope:Value(if startTry and startTry.mount then startTry.mount else nil :: string?)
	local foreign = startTry ~= nil and startTry.class ~= nil and startTry.class ~= peek(classId)
	local filter = scope:Value(if foreign then "all" else "mine")
	local set = scope:Value(nil :: number?) -- the picked set: the card and the preview show it
	local setsOpen = scope:Value(false) -- a phone: the shelf shows the sets
	-- set by the preview: plays a gesture or a level-up from the start
	local replay: { run: (def: Cosmetics.Def) -> () } = { run = function() end }

	local function myClass(): string?
		local c = peek(classId)
		return if type(c) == "string" then c else nil
	end
	local function owns(acc: any, def: Cosmetics.Def): boolean
		return CosmeticRules.owns(def, if type(acc) == "table" then acc else nil)
	end
	local function onAvatar(acc: any): boolean
		return type(acc) == "table" and type(acc.settings) == "table" and acc.settings.robloxAvatar == true
	end
	-- owner 2026-12-13: the mount picked over the shelf, else the active one, else the horse
	local mountShown = scope:Computed(function(use): string
		return use(shownMount) or Mounts.activeOf(use(mountState)) or "mount_horse"
	end)
	-- The worn thing of a kind (its id; the title's cosmetic for titles).
	local function wornOf(use: Use, k: string): string?
		local acc = use(account)
		if k == "title" then
			local worn = use(titleState)
			local title = if type(worn) == "string" then TitleData.get(worn) else nil
			local req: any = if title then title.req else nil
			return if req and req.kind == "cosmetic" then req.id else nil
		elseif type(acc) ~= "table" then
			return nil
		elseif k == "outfit" then
			if onAvatar(acc) then
				return Model.AVATAR
			end
			return CharacterLook.outfitOf(acc, use(classId), use(sex)) or Model.CLASS_DEFAULT
		elseif k == "mountskin" then
			local worn = acc.cosmetics.mountSkins
			return if type(worn) == "table" then worn[use(mountShown)] else nil
		elseif k == "pet" then
			return acc.pets.equipped
		end
		return acc.cosmetics.equipped[k]
	end

	-- The tile the shelf lights: the tried thing of the open kind, else the worn one.
	local pickedKey = scope:Computed(function(use): string?
		local k = use(kind)
		local id = use(tried)
		if id == Model.CLASS_DEFAULT or id == Model.AVATAR then
			if k == "outfit" then
				return id
			end
		elseif id then
			local def = Cosmetics.get(id)
			if def and def.kind == k and (k ~= "mountskin" or def.mount == use(mountShown)) then
				return id
			end
		end
		if k == "outfit" and use(keptOutfit) then
			return use(keptOutfit)
		elseif k == "dye" and use(keptDye) then
			return use(keptDye)
		end
		return wornOf(use, k)
	end)

	-- Takes the tried things off again: the preview shows what the character wears.
	local function reset()
		keptOutfit:set(nil)
		keptDye:set(nil)
		toneCard:set(nil)
		tried:set(nil)
	end
	local function pick(id: string)
		set:set(nil)
		toneCard:set(nil)
		local again = peek(tried) == id
		local k = peek(kind)
		if k == "outfit" then
			keptOutfit:set(if again then nil else id)
		elseif k == "dye" then
			keptDye:set(if again then nil else id)
		end
		tried:set(if again then nil else id)
	end
	local function setKind(k: string)
		set:set(nil)
		setsOpen:set(false)
		toneCard:set(nil)
		kind:set(k)
	end

	-- 2026-12-22: the worn lights only while there is one to show (offered, or the account's own)
	local lightsShown = scope:Computed(function(use): boolean
		local acc = use(account)
		for id in CosmeticLights.list do
			local def = Cosmetics.get(id)
			if def and (CosmeticLook.offered(def) or owns(acc, def)) then
				return true
			end
		end
		return false
	end)
	local kinds = scope:Computed(function(use): { string }
		local out = Model.kindsOf(use(group))
		local at = table.find(out, "light")
		if at and not use(lightsShown) then
			table.remove(out, at)
		end
		return out
	end)

	-- The outfit the preview shows on the shelves of outfits and dyes: whether it is the Roblox avatar, and its body B
	-- look (nil: a kit).
	local function shownOutfit(use: Use): (boolean, string?)
		local mine = use(classId)
		local id = use(keptOutfit) or wornOf(use, "outfit")
		if id == Model.AVATAR then
			return true, nil
		end
		local def = Cosmetics.get(id or "")
		return false, CharacterLook.bodyBOf(if def then def.id else nil, if def and def.class then def.class else mine)
	end

	-- ------------------------------------------------------------------------------------------ the shelf's tiles
	local function nameOf(use: Use, def: Cosmetics.Def): string
		local short = `{def.nameKey}.short`
		return Text.get(use, if Locale.has(short) then short else def.nameKey)
	end
	local shelf = scope:Computed(function(use): { items: { Item }, before: number }
		local k = use(kind)
		local list: { Item } = {}
		local acc = use(account)
		local now = use(WeeklyClock.WeekStart)
		local offer = WeeklyOffer.at(now)
		local worn = wornOf(use, k)
		local mine = use(classId)
		local f = use(filter)
		local mountId = if k == "mountskin" then use(mountShown) else nil
		-- a dye in the colour it has on the shown outfit; its picture is a bottle in the main colour, so on a body B
		-- outfit the disc stands instead
		local onLook: string? = nil
		if k == "dye" then
			local _, look = shownOutfit(use)
			onLook = if BodyB.ready(look) then look else nil
		end
		if k == "outfit" and type(mine) == "string" then
			local look, class = ClassLooks.get(mine), Classes.get(mine)
			table.insert(list, {
				id = Model.CLASS_DEFAULT,
				state = WardrobeShelf.state(true, worn == Model.CLASS_DEFAULT, false, false),
				new = true,
				name = Text.get(use, "wardrobe.classDefault"),
				-- R10: the class outfit's own picture; the emblem until its sheet is uploaded
				art = if UiArtState.ready(use, UiArt.classOutfit(mine))
					then UiArt.classOutfit(mine)
					else UiArt.classEmblem(mine),
				icon = if class then class.icon else "",
				color = if look then look.outfit.colors.main else UiPalette.neutral.swatch,
			})
			table.insert(list, {
				id = Model.AVATAR,
				state = WardrobeShelf.state(true, worn == Model.AVATAR, false, false),
				new = true,
				shared = true,
				name = Text.get(use, "wardrobe.mode.avatar"),
				art = UiArt.hudIcon("character"),
				icon = "●",
				color = UiPalette.paper.border,
			})
		end
		for _, def in Cosmetics.list do
			if def.kind ~= k then
				continue
			end
			local owned = owns(acc, def)
			if k == "light" and not owned and not CosmeticLook.offered(def) then
				continue -- 2026-12-22: not released yet, or its model is not in the place
			elseif def.hidden and not owned then
				continue
			elseif mountId and def.mount ~= mountId then
				continue -- owner 2026-12-13: only the looks of the shown mount
			elseif k == "outfit" and not WardrobeShelf.fits(def.class, mine, f) then
				continue
			end
			local body = WardrobeShelf.body(def.body, use(sex), owned, def.pair)
			if body == "hidden" then
				continue
			end
			local price = WeeklyOffer.priceOf(def.id, now) or def.price
			local state: WardrobeShelf.State =
				WardrobeShelf.state(owned, worn == def.id, def.obtain ~= nil, table.find(offer.items, def.id) ~= nil)
			local forSale = state == "offer" or state == "shop"
			local item: Item = {
				id = def.id,
				state = state,
				new = k ~= "outfit" or WardrobeShelf.isNew(def :: any),
				shared = k == "outfit" and def.class == nil,
				other = body == "other" or (k == "outfit" and def.class ~= nil and def.class ~= mine),
				forBody = if body == "other" then def.body else nil,
				name = WardrobeShelf.tileName(nameOf(use, def)),
				art = if onLook then nil else UiArtState.cosmetic(use, def.id),
				icon = def.icon,
				color = if def.dye then BodyB.dyeColor(onLook, def.dye) else def.color,
				swatch = def.dye ~= nil,
				price = if forSale then price else nil,
				full = if forSale and price < def.price then def.price else nil,
				from = if state == "earned" and def.obtain
					then Text.get(use, `wardrobe.from.{WardrobeShelf.from(def.obtain :: any)}`)
					else nil,
			}
			table.insert(list, item)
		end
		local items, before = WardrobeShelf.sort(list)
		return { items = items, before = before }
	end)

	-- ------------------------------------------------------------------------------------------ the picked thing
	-- Owner 2026-12-09, 2026-12-15: a pet's two small bonuses at its level on the account
	local function petLine(use: Use, id: string): string
		local parts: { string } = {}
		local decimal = Text.get(use, "format.decimal")
		local level = PetProgress.entry(use(State.Value({ "account", "pets", "levels" })), id).lv
		for _, b in PetBonuses.atLevel(id, level) do
			local v = if b.value == math.floor(b.value)
				then tostring(b.value)
				else (string.gsub(string.format("%.1f", b.value), "%.", decimal))
			table.insert(parts, Text.get(use, `petbonus.{b.stat}`, { v = v }))
		end
		if #parts == 0 then
			return Text.get(use, "wardrobe.sign.pet")
		end
		return Text.get(use, "wardrobe.pet.level", { lv = level, bonus = table.concat(parts, " · ") })
	end
	local function signOf(use: Use, def: Cosmetics.Def): string
		local own = `{def.nameKey}.sign`
		if Locale.has(own) then
			return Text.get(use, own)
		elseif def.kind == "pet" then
			return petLine(use, def.id)
		elseif def.kind == "outfit" then
			return if def.class
				then Text.get(use, "wardrobe.sign.forClass", { class = className(use, def.class) })
				else Text.get(use, "wardrobe.sign.forAll")
		end
		return Text.get(use, `wardrobe.sign.{def.kind}`, { mount = mountName(use, def.mount) })
	end
	local function infoOf(use: Use, k: string): string
		if k == "dye" then
			return Text.get(use, "wardrobe.try.info")
		end
		local info = Text.get(use, "wardrobe.hint.info")
		local g = Model.groupOf(k)
		if k == "mountskin" then
			return `{info} {Text.get(use, "wardrobe.mountskin.hint")}`
		end
		return if g == "marks" or g == "gestures" then `{info} {Text.get(use, "wardrobe.hint.social")}` else info
	end
	local function setAvatar(on: boolean)
		Net.Send("SetSetting", "robloxAvatar", on)
	end
	local function wear(def: Cosmetics.Def)
		if def.kind == "title" then
			invoke("SetTitle", def.title)
			return
		end
		invoke("CosmeticEquip", def.kind, def.id)
		if def.kind == "outfit" and onAvatar(peek(account)) then
			setAvatar(false)
		end
	end
	local function takeOff(def: Cosmetics.Def)
		reset()
		if def.kind == "title" then
			invoke("SetTitle", nil) -- hides the title (Titles.NONE)
		else
			invoke("CosmeticEquip", def.kind, nil, def.mount)
		end
	end
	-- S123, 2026-12-09: an emote or a level-up plays in the window's preview
	local function show(def: Cosmetics.Def)
		if peek(tried) ~= def.id then
			tried:set(def.id) -- the rebuild plays it from the start
		else
			replay.run(def)
		end
		if def.kind == "levelup" then
			Sounds.play("fanfare")
		end
	end

	local function pickedPseudo(use: Use, id: string): Picked
		local avatar = id == Model.AVATAR
		local on = wornOf(use, "outfit") == id
		return {
			name = Text.get(use, if avatar then "wardrobe.mode.avatar" else "wardrobe.classDefault"),
			sign = Text.get(use, if avatar then "wardrobe.sign.avatar" else "wardrobe.sign.default"),
			source = Text.get(use, "wardrobe.source.owned"),
			bag = false,
			info = infoOf(use, "outfit"),
			actions = if on
				then {}
				else {
					{
						Text = Text.get(use, "wardrobe.wear"),
						Variant = "primary",
						Run = function()
							setAvatar(avatar)
							if not avatar then
								invoke("CosmeticEquip", "outfit", nil)
							end
						end,
					},
				},
		}
	end

	local picked = scope:Computed(function(use): Picked?
		local id = (if use(kind) == "outfit" then use(toneCard) else nil) or use(pickedKey)
		if not id then
			return nil
		elseif id == Model.CLASS_DEFAULT or id == Model.AVATAR then
			return pickedPseudo(use, id)
		end
		local def = Cosmetics.get(id)
		if not def then
			return nil
		end
		local acc = use(account)
		local now = use(WeeklyClock.WeekStart)
		local price = WeeklyOffer.priceOf(def.id, now) or def.price
		local owned = owns(acc, def)
		local on = wornOf(use, def.kind) == def.id
		local forSale = not owned and def.obtain == nil
		local offered = table.find(WeeklyOffer.at(now).items, def.id) ~= nil
		local balance = use(shards) or 0
		local mine = use(classId)

		local warn: string? = nil
		local wearable = true
		if def.kind == "outfit" and def.class ~= nil and def.class ~= mine then
			warn = Text.get(use, "wardrobe.onlyFor", { class = className(use, def.class) })
			wearable = false
		elseif def.kind == "outfit" and not CharacterLook.allowed(def, mine, use(sex)) then
			warn = Text.get(use, `wardrobe.forBody.{def.body}`)
			wearable = false
		end
		local buyable = true
		if
			def.kind == "dye"
			and not on
			and not BodyB.takesDye(CharacterLook.bodyBOf(CharacterLook.outfitOf(acc, mine, use(sex)), mine))
		then
			warn = Text.get(use, "wardrobe.error.noDye")
			wearable, buyable = false, false
		elseif def.kind == "dye" and onAvatar(acc) then
			warn = Text.get(use, "wardrobe.dye.avatar")
		end
		if forSale and balance < price then
			warn = Text.get(use, "error.notEnoughShards")
			buyable = false
		end
		if def.dye and forSale and not warn then
			local _, look = shownOutfit(use)
			if BodyB.ready(look) and OutfitDye.same(look, def.dye) then
				warn = Text.get(use, "wardrobe.dye.same")
			end
		end

		local actions: { Action } = {}
		if def.kind == "emote" or def.kind == "levelup" then
			table.insert(actions, {
				Text = Text.get(use, "wardrobe.show"),
				Variant = "secondary",
				Run = function()
					show(def)
				end,
			})
		end
		if on then
			table.insert(actions, {
				Text = Text.get(use, "wardrobe.takeOff"),
				Variant = "secondary",
				Run = function()
					takeOff(def)
				end,
			})
		elseif forSale then
			table.insert(actions, {
				Text = Text.get(use, "wardrobe.buy"),
				Variant = "primary",
				Price = price,
				Disabled = not buyable,
				Run = function()
					PremiumConfirm.ask({
						name = Text.now(def.nameKey),
						desc = Text.now(`wardrobe.kind.{def.kind}`),
						price = price,
						shards = peek(shards) or 0,
						remote = "PremiumBuyCosmetic",
						arg = def.id,
						arg2 = price,
						iconKey = if def.dye and BodyB.ready(select(2, shownOutfit(peek)))
							then nil -- the picture is a bottle in the colour the kits get
							else UiArtState.cosmetic(peek, def.id),
					})
				end,
			})
		elseif owned and def.kind == "look" then
			local open = props.OpenLook -- owner 2026-12-07: worn through the look window
			if open then
				table.insert(actions, { Text = Text.get(use, "wardrobe.changeLook"), Variant = "primary", Run = open })
			end
		elseif owned and def.kind ~= "emote" then
			table.insert(actions, {
				Text = Text.get(use, "wardrobe.wear"),
				Variant = "primary",
				Disabled = not wearable,
				Run = function()
					wear(def)
				end,
			})
		end

		local source: string
		if owned then
			source = Text.get(use, if def.free then "wardrobe.free" else "wardrobe.source.owned")
		elseif not forSale then
			source = obtainText(use, def)
		elseif offered then
			source = Text.get(use, "wardrobe.source.offer")
		elseif def.kind == "mountskin" then
			source = Text.get(use, "wardrobe.source.mount", { mount = mountName(use, def.mount) })
		else
			source = Text.get(use, "wardrobe.source.shop")
		end
		local openPet = props.OpenPet
		return {
			name = Text.get(use, def.nameKey),
			sign = signOf(use, def),
			source = source,
			bag = forSale,
			warn = warn,
			info = infoOf(use, def.kind),
			old = if forSale and price < def.price then def.price else nil,
			-- the pet window shows the pet that walks with the player
			link = if def.kind == "pet"
					and on
					and openPet
				then { Text = Text.get(use, "wardrobe.pet.feed"), Run = openPet }
				else nil,
			actions = actions,
		}
	end)

	-- ------------------------------------------------------------------------------------------ the saved sets
	local slots = scope:Computed(function(use): number
		local owned = use(passes)
		return Premium.outfitSlots(if type(owned) == "table" then owned else {})
	end)
	local function openPasses()
		local open = props.OpenShop
		if open then
			open("passes")
		else
			Toast.push(Text.now("wardrobe.error.outfitLocked"), "error")
		end
	end
	local function pickSet(i: number)
		if i > peek(slots) then
			openPasses() -- the Wardrobe+ card is on the Passes tab (never a dead tile)
			return
		end
		set:set(if peek(set) == i and not peek(setsOpen) then nil else i)
	end
	local function wearSet(i: number)
		if Model.setAt(peek(saved), i) ~= nil then
			reset()
			invoke("OutfitWear", i)
		end
	end
	-- Saves the worn look as set `i`, asking before one is written over.
	local function saveSet(i: number)
		if Model.setAt(peek(saved), i) == nil then
			invoke("OutfitSave", i)
			return
		end
		PremiumConfirm.modal({
			Title = Text.now("wardrobe.outfits"),
			Message = Text.now("wardrobe.outfit.overwrite", { n = i }),
			ConfirmText = Text.now("wardrobe.outfit.save"),
			CancelText = Text.now("common.cancel"),
			OnConfirm = function(_text: string): (boolean, string?)
				invoke("OutfitSave", i)
				return true, nil
			end,
		})
	end
	-- Where "Save" goes: the picked set, else the first empty one, else the first.
	local saveTo = scope:Computed(function(use): number
		local chosen = use(set)
		if chosen then
			return chosen
		end
		for i = 1, use(slots) do
			if Model.setAt(use(saved), i) == nil then
				return i
			end
		end
		return 1
	end)
	-- Whether set `i` is what the character wears now.
	local function setWorn(use: Use, i: number): boolean
		local entry = Model.setAt(use(saved), i)
		local acc = use(account)
		if not entry or type(acc) ~= "table" or onAvatar(acc) then
			return false
		end
		if entry.pet ~= acc.pets.equipped then
			return false
		end
		for _, k in CosmeticRules.SLOT_KINDS do
			if k == "mountskin" then
				continue
			end
			local now = if k == "outfit"
				then CharacterLook.outfitOf(acc, use(classId), use(sex))
				else acc.cosmetics.equipped[k]
			if entry.equipped[k] ~= now then
				return false
			end
		end
		return true
	end
	local function setNames(use: Use, entry: any): string
		local names = {}
		for _, k in Cosmetics.kinds do
			local id = if k == "pet" then entry.pet else entry.equipped[k]
			local def = if type(id) == "string" then Cosmetics.get(id) else nil
			if def then
				table.insert(names, WardrobeShelf.tileName(nameOf(use, def)))
			end
		end
		return table.concat(names, " · ")
	end
	-- The card of the picked set (`compact`: a phone, where "Save" stands in the card, not in the row of sets).
	local function setCard(use: Use, i: number, compact: boolean): Picked
		local entry = Model.setAt(use(saved), i)
		local actions: { Action } = {}
		if compact then
			table.insert(actions, {
				Text = Text.get(use, "wardrobe.outfit.save"),
				Variant = "secondary",
				Run = function()
					saveSet(i)
				end,
			})
		end
		if entry then
			table.insert(actions, {
				Text = Text.get(use, "wardrobe.wear"),
				Variant = "primary",
				Disabled = setWorn(use, i),
				Run = function()
					wearSet(i)
				end,
			})
		end
		local class = if entry and type(entry.class) == "string" then entry.class else nil
		return {
			name = Text.get(use, "wardrobe.set.name", { n = i }),
			sign = if entry then setNames(use, entry) else Text.get(use, "wardrobe.set.vacantHint"),
			-- S132: the class the set was saved on
			source = if class
				then Text.get(use, "wardrobe.set.class", { class = className(use, class) })
				elseif entry then ""
				else Text.get(use, "wardrobe.set.vacant"),
			bag = false,
			info = Text.get(use, "wardrobe.outfit.locked"),
			actions = actions,
		}
	end

	-- The dyes the shown outfit can wear, as discs over the preview; none on the avatar and on an outfit that takes none
	-- (the preview hides the column while the list is empty).
	local tones = scope:Computed(function(use): { Tone }
		if use(kind) ~= "outfit" then
			return {}
		end
		local avatar, look = shownOutfit(use)
		if avatar or not BodyB.takesDye(look) then
			return {}
		end
		local acc = use(account)
		local worn = wornOf(use, "dye")
		local offer = WeeklyOffer.at(use(WeeklyClock.WeekStart))
		local list: { WardrobeShelf.Entry } = {}
		for _, def in Cosmetics.list do
			local owned = owns(acc, def)
			if def.dye and (owned or not def.hidden) then
				local offered = table.find(offer.items, def.id) ~= nil
				local state: WardrobeShelf.State =
					WardrobeShelf.state(owned, worn == def.id, def.obtain ~= nil, offered)
				table.insert(list, { id = def.id, state = state })
			end
		end
		local out: { Tone } = {}
		for _, entry in (WardrobeShelf.sort(list)) do
			local def = Cosmetics.get(entry.id)
			local dye = if def then def.dye else nil
			if dye then
				table.insert(out, {
					id = entry.id,
					color = Theme.tint(BodyB.dyeColor(look, dye)),
					owned = entry.state == "on" or entry.state == "owned",
				})
			end
		end
		return out
	end)
	-- the lit disc: the tried dye, else the worn one
	local tone = scope:Computed(function(use): string?
		return use(keptDye) or wornOf(use, "dye")
	end)
	-- A second click on the picked disc takes the tried dye off again and the card back to the outfit.
	local function pickTone(id: string)
		local again = peek(toneCard) == id
		set:set(nil)
		keptDye:set(if again then nil else id)
		toneCard:set(if again then nil else id)
	end

	-- What the preview wears besides the outfit on the dye's shelf ("Dusk Knight + Crimson"), nil when nothing is tried
	local combo = scope:Computed(function(use): string?
		local k = use(kind)
		local dye = Cosmetics.get(use(keptDye) or "")
		if k ~= "dye" and not (k == "outfit" and dye) then
			return nil
		end
		local acc = use(account)
		local outfitId = use(keptOutfit)
		local outfit = Cosmetics.get(outfitId or "")
		local outfitName = Text.get(use, if outfit then outfit.nameKey else "wardrobe.try.worn")
		local d = dye or (if type(acc) == "table" then Cosmetics.get(acc.cosmetics.equipped.dye or "") else nil)
		local mine = use(classId)
		local look = if outfit then outfit.id else CharacterLook.outfitOf(acc, mine, use(sex))
		if
			d
			and not BodyB.takesDye(CharacterLook.bodyBOf(look, if outfit and outfit.class then outfit.class else mine))
		then
			return `{outfitName}: {Text.get(use, "wardrobe.try.refused")}`
		end
		return `{outfitName} + {if d then Text.get(use, d.nameKey) else Text.get(use, "wardrobe.try.noDye")}`
	end)

	-- ◀ ▶ over the shelf of mount looks: the mount `by` places on, and what is known of the shown one
	local function stepMount(by: number)
		local index = 1
		for i, m in MountData.list do
			if m.id == peek(mountShown) then
				index = i
			end
		end
		tried:set(nil)
		shownMount:set(MountData.list[(index - 1 + by) % #MountData.list + 1].id)
	end
	local mountInfo = scope:Computed(function(use): { name: string, owned: boolean, at: string }
		local id = use(mountShown)
		local state = use(mountState)
		local owned = type(state) == "table" and type(state.owned) == "table" and state.owned[id] ~= nil
		local index = 1
		for i, m in MountData.list do
			if m.id == id then
				index = i
			end
		end
		return { name = mountName(use, id), owned = owned, at = `{index}/{#MountData.list}` }
	end)

	return {
		props = props,
		kind = kind,
		group = group,
		kinds = kinds,
		setKind = setKind,
		filter = filter,
		account = account,
		shards = shards,
		classId = classId,
		charLook = charLook,
		sex = sex,
		lookFree = lookFree,
		tried = tried,
		keptOutfit = keptOutfit,
		keptDye = keptDye,
		combo = combo,
		reset = reset,
		pick = pick,
		pickedKey = pickedKey,
		picked = picked,
		shelf = shelf,
		mountShown = mountShown,
		mountInfo = mountInfo,
		stepMount = stepMount,
		wornOf = wornOf,
		onAvatar = onAvatar,
		myClass = myClass,
		replay = replay,
		saved = saved,
		slots = slots,
		set = set,
		setsOpen = setsOpen,
		pickSet = pickSet,
		saveSet = saveSet,
		saveTo = saveTo,
		setWorn = setWorn,
		setCard = setCard,
		tones = tones,
		tone = tone,
		pickTone = pickTone,
	}
end

export type Model = typeof(Model.new(nil :: any, nil :: any, nil, nil))

-- The red of a card's reason, for its rich text.
Model.RED = Theme.hex(Theme.Paper.Danger)

return Model
