--!strict
-- What item slot interactions mean (UI/DragDrop ids):
--   "inv:N"    backpack slot N
--   "eq:<slot>" equipment slot (weapon, ring1, backpack, ...)
--   "pot:<kind>" potion bar slot (hp / mana / energy)
-- inv→inv moves, inv→eq equips (with the bind confirmation), eq→inv unequips, inv→pot assigns a potion.
-- Double-click / tap-again activates: equip, use, unequip, drink.
-- S29: eq:ring1 ↔ eq:ring2 swaps the rings; a drop on a slot the item cannot go to says why (Logic/EquipFit)
-- instead of doing nothing; holding a slot on touch opens its action menu (equip / use / unequip / sell).
-- Audit 2026-12-15 (przedmioty-plecak P1, przedmioty-sortowanie P3-P5, przedmioty-depozyt P1): one item menu on PC
-- (right click, next to the pointer) and touch (hold): the main action, Sell (merchant open), Split, Lock / Unlock,
-- To the deposit, then Destroy after a rule; in the deposit Take out / Take out part. While the deposit is open a
-- double click / tap-tap / Shift + click puts a backpack item into it. "Porządki" (Tidy) gathers the bulk actions of
-- the open service with their count and sum (Logic/Tidy, the server's rule). Splitting picks the amount with buttons
-- and a slider (no typing).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local ActionMenu = require(script.Parent.Parent.UI.Components.ActionMenu)
local Binding = require(ReplicatedStorage.Shared.Logic.Binding)
local ChatLink = require(script.Parent.Parent.UI.ChatLink)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local DragDrop = require(script.Parent.Parent.UI.DragDrop)
local EquipFit = require(ReplicatedStorage.Shared.Logic.EquipFit)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Inventory = require(ReplicatedStorage.Shared.Logic.Inventory)
local ItemCompare = require(ReplicatedStorage.Shared.Logic.ItemCompare)
local ItemIcons = require(ReplicatedStorage.Shared.Logic.ItemIcons)
local ItemScore = require(ReplicatedStorage.Shared.Logic.ItemScore)
local ItemText = require(script.Parent.Parent.UI.ItemText)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local PotionFeedback = require(script.Parent.Parent.UI.PotionFeedback)
local Potions = require(ReplicatedStorage.Shared.Logic.Potions)
local Keybinds = require(script.Parent.Parent.UI.Keybinds)
local Net = require(ReplicatedStorage.Shared.Net)
local Button = require(script.Parent.Parent.UI.Components.Button)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local RequestGuard = require(ReplicatedStorage.Shared.Logic.RequestGuard)
local Scale = require(script.Parent.Parent.UI.Scale)
local Slider = require(script.Parent.Parent.UI.Components.Slider)
local Sounds = require(script.Parent.Parent.UI.Sounds)
local State = require(script.Parent.Parent.UI.State)
local TeleportStone = require(ReplicatedStorage.Shared.Logic.TeleportStone)
local Text = require(script.Parent.Parent.UI.Text)
local Theme = require(script.Parent.Parent.UI.Theme)
local Tidy = require(ReplicatedStorage.Shared.Logic.Tidy)
local Toast = require(script.Parent.Parent.UI.Components.Toast)
local Types = require(ReplicatedStorage.Shared.Types)

type ItemInstance = Types.ItemInstance

local ItemController = {
	Name = "ItemController",
	Deps = { "WindowManager", "UIController", "NpcController", "GatherController" },
}

local WindowManager: any
local NpcController: any
local GatherController: any
local UIController: any
local menuScope: Fusion.Scope<typeof(Fusion)>? = nil

local function parse(slotId: string): (string, string)
	local kind, rest = string.match(slotId, "^(%a+):(.+)$")
	-- walka-E: the potion bar's second slot "pot:res" is the class resource's (mana or energy)
	if kind == "pot" and rest == "res" then
		local def = Classes.get(State.Get({ "character", "class" }) or "")
		return "pot", if def and def.resource == "energy" then "energy" else "mana"
	end
	return kind or "", rest or ""
end

-- S35: what the drag ghost draws for an item slot (ItemIcons.visualOf: definition, element, glyph).
function ItemController.DragVisual(slotId: string): any
	return ItemIcons.visualOf(ItemController.ItemAt(slotId))
end

function ItemController.ItemAt(slotId: string): ItemInstance?
	local kind, rest = parse(slotId)
	if kind == "inv" then
		return State.Get({ "character", "inventory", rest })
	elseif kind == "eq" then
		return State.Get({ "character", "equipment", rest })
	elseif kind == "dep" then
		return State.Get({ "account", "deposit", "items", rest })
	elseif kind == "gv" then
		return State.Get({ "guild", "vault", rest }) -- S159g: the guild vault
	elseif kind == "trade" then
		return State.Get({ "trade", "mine", "items", tonumber(rest) or 0 }) -- my side of the trade table (an array)
	elseif kind == "pot" then
		local id = State.Get({ "character", "potionBar", rest })
		if not id then
			return nil
		end
		for _, item in State.Get({ "character", "inventory" }) or {} do
			if item.id == id then
				return item
			end
		end
	end
	return nil
end

-- `args`: the text's values when the server sent them (owner 2026-12-09: the level refusal names the level).
local function report(ok: any, err: any, args: any)
	if not ok and not RequestGuard.isSilent(err) then
		Sounds.play("error")
		local values = if type(args) == "table" then args else nil
		Toast.push(Text.now(if type(err) == "string" then err else "error.internal", values), "error")
	end
end

local function invoke(name: string, ...: any)
	local args = table.pack(...)
	task.spawn(function()
		report(Net.Invoke(name, table.unpack(args, 1, args.n)))
	end)
end

-- Owner 2026-10-31: "do not ask again" in the bind question holds until the game is closed (the menu switch
-- "Ask before binding" turns it off for good).
local skipBindQuestion = false

-- Equip with the "equipping binds it" confirmation (DESIGN §5.6) when the item binds now (Logic/Binding: free gear;
-- never potions, backpacks or what is bound already), unless switched off in the menu or for this session.
-- 2026-10-31: a ring equipped without a named slot replaces the ring its tooltip compares with
-- (ItemCompare.targetSlot: the weaker of two worn rings; the server alone took ring1).
function ItemController.Equip(index: number, slot: string?)
	local item = State.Get({ "character", "inventory", tostring(index) })
	if not item then
		return
	end
	local def = Items.get(item.id)
	-- owner 2026-12-10: the fishing rod has no slot; dropping it on the equipment takes it into the hand
	if def and def.use and def.use.kind == "rod" then
		ItemController.Use(index)
		return
	end
	local equipment = State.Get({ "character", "equipment" })
	if slot == nil and def and type(equipment) == "table" then
		slot = ItemCompare.targetSlot(def, equipment, ItemScore.contextFor(State.Get({ "character" })))
	end
	-- Owner 2026-12-09: too low a level (or another class) says so at once, with the level needed and the player's
	-- own, before the bind question or the server (which checks again).
	if def and def.slot then
		local have = State.Get({ "character", "level" }) or 1
		local fits, reason, required = EquipFit.check(item, slot or def.slot, {
			level = have,
			class = State.Get({ "character", "class" }) or "",
			equipment = nil,
		})
		if not fits and (reason == "level" or reason == "class") then
			local key, args = EquipFit.messageKey(reason, required, have)
			Sounds.play("error")
			Toast.push(Text.now(key, args), "error")
			return
		end
	end
	local ask = State.Get({ "account", "settings", "bindConfirm" }) ~= false and not skipBindQuestion
	if not ask or not Binding.bindsOnEquip(item, def) then
		invoke("EquipItem", index, slot)
		return
	end
	local dontAsk = false
	WindowManager.ShowModal({
		Title = Text.now("equip.bind.title"),
		Message = Text.now("equip.bind.message", { name = ItemText.name(item.id, item.up, item.el) }),
		Details = Text.now("equip.bind.details"),
		Check = {
			Label = Text.now("equip.bind.session"),
			OnChange = function(checked: boolean)
				dontAsk = checked
			end,
		},
		ConfirmText = Text.now("equip.bind.confirm"),
		CancelText = Text.now("common.cancel"),
		OnConfirm = function(): (boolean, string?)
			local ok, err, errArgs = Net.Invoke("EquipItem", index, slot)
			if ok then
				skipBindQuestion = skipBindQuestion or dontAsk
				return true, nil
			end
			return false, Text.now(err or "error.internal", if type(errArgs) == "table" then errArgs else nil)
		end,
	})
end

function ItemController.Unequip(slot: string, index: number?)
	invoke("UnequipItem", slot, index)
end

function ItemController.Use(index: number)
	local item = State.Get({ "character", "inventory", tostring(index) })
	if item and item.id == "scroll_unbind" then
		-- The scroll needs a target: pick a bound item first.
		NpcController.OpenUnbind()
		return
	end
	if item and item.id == "scroll_skillreset" then
		-- S138: Scroll of Skill Renewal = the full reset (ScrollService -> PathService.FullReset); ask first
		WindowManager.ShowModal({
			Title = Text.now("skills.points.resetTitle"),
			Message = Text.now("skills.reset.confirm"),
			Details = Text.now("skills.reset.confirm.info"), -- owner 2026-10-21: the full text under "More ›"
			ConfirmText = Text.now("common.confirm"),
			CancelText = Text.now("common.cancel"),
			Variant = "danger",
			OnConfirm = function(): (boolean, string?)
				local ok, err = Net.Invoke("UseItem", index)
				return ok, if ok then nil else Text.now(err or "error.internal")
			end,
		})
		return
	end
	local def = item and Items.get(item.id)
	local use = def and def.use
	-- Owner 2026-11-01 (Logic/TeleportStone): a resting everlasting stone says how long it still rests; an Everlasting
	-- Stone of Travel already set goes straight to its place, through UseItem; an unset one asks in the picker.
	-- Owner 2026-12-09: a Map Stone set to a map before the places came asks for its place on that map (only).
	local keep = use ~= nil and use.keep == true
	if item and keep and use and use.kind == "teleport" then
		local minutes = TeleportStone.minutesLeft(item, Workspace:GetServerTimeNow())
		if minutes > 0 then
			Sounds.play("error")
			Toast.push(Text.now("teleport.cooldown", { minutes = minutes }), "warning")
			return
		end
	end
	if
		item
		and use
		and use.kind == "teleport"
		and use.target == "map"
		and not (keep and TeleportStone.isSet(item, def))
	then
		local fixed = if keep and TeleportStone.needsPlace(item, def) then item.at else nil
		GatherController.OpenStonePicker(index, keep, fixed)
		return
	end
	local blessing = State.Get({ "character", "blessing" })
	if use and use.kind == "blessing" and type(blessing) == "table" and blessing.expiresAt > Clock.now() then
		-- One blessing at a time (DESIGN §11): ask before replacing the active one.
		WindowManager.ShowModal({
			Title = Text.now("blessing.replace.title"),
			-- UI plan 2026-11-10: the loss on top, the rule under "Więcej ›"
			Message = Text.now("blessing.replace.message"),
			Details = Text.now("blessing.replace.details"),
			ConfirmText = Text.now("blessing.replace.confirm"),
			CancelText = Text.now("common.cancel"),
			OnConfirm = function(): (boolean, string?)
				local ok, err = Net.Invoke("UseBlessing", index)
				return ok, if ok then nil else Text.now(err or "error.internal")
			end,
		})
		return
	end
	if use and use.kind == "fullElixir" then
		-- S122: the Elixir of Wholeness says why it does not work (toast) and sounds on success
		task.spawn(function()
			local ok, err, errArgs = Net.Invoke("UseItem", index)
			report(ok, err, errArgs)
			if ok then
				Sounds.play("potion")
			end
		end)
		return
	end
	invoke("UseItem", index)
end

-- Padlock on an item (S20).
function ItemController.ToggleLock(index: number)
	task.spawn(function()
		local ok, err = Net.Invoke("ToggleLock", index)
		if not ok then
			Toast.push(Text.now(err or "error.internal"), "error")
		end
	end)
end

function ItemController.Destroy(index: number)
	local item = State.Get({ "character", "inventory", tostring(index) })
	if not item then
		return
	end
	local name = ItemText.name(item.id, item.up, item.el)
	WindowManager.ShowModal({
		Title = Text.now("inventory.drop.title"),
		Message = Text.now("inventory.drop.message", { name = name }),
		ConfirmText = Text.now("inventory.drop.confirm"),
		CancelText = Text.now("common.cancel"),
		Variant = "danger",
		OnConfirm = function(): (boolean, string?)
			local ok, err = Net.Invoke("DestroyItem", index)
			if ok then
				Toast.push(Text.now("inventory.dropped", { name = name }), "info")
				return true, nil
			end
			return false, Text.now(err or "error.internal")
		end,
	})
end

-- The amount picker under a dialog's message (audit 2026-12-15: no typing, a phone keyboard for "half" was too much):
-- the amount in large print, the quick amounts (Logic/Tidy.splitChoices) and a slider over 1..max.
local function amountPicker(amount: Fusion.Value<number>, max: number): (s: Fusion.Scope<typeof(Fusion)>) -> Instance
	return function(s: Fusion.Scope<typeof(Fusion)>): Instance
		local quick: { Instance } = {}
		for i, n in Tidy.splitChoices(max + 1) do
			table.insert(
				quick,
				Button(s, {
					LayoutOrder = i,
					Text = tostring(n),
					TextSize = Theme.TextSize.Small,
					Size = UDim2.fromOffset(72, Theme.Size.MinTouch),
					OnClick = function()
						amount:set(n)
					end,
				})
			)
		end
		return s:New("Frame")({
			Name = "Amount",
			Size = UDim2.fromScale(1, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			[Fusion.Children] = {
				s:New("UIListLayout")({
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, Theme.Padding.Small),
					HorizontalAlignment = Enum.HorizontalAlignment.Center,
				}),
				s:New("TextLabel")({
					Name = "Value",
					LayoutOrder = 1,
					Size = UDim2.new(1, 0, 0, 32),
					BackgroundTransparency = 1,
					Text = s:Computed(function(use): string
						return `{use(amount)} / {max + 1}`
					end),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Large,
					TextColor3 = Theme.Paper.Heading,
				}),
				s:New("Frame")({
					Name = "Quick",
					LayoutOrder = 2,
					Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
					BackgroundTransparency = 1,
					[Fusion.Children] = {
						s:New("UIListLayout")({
							FillDirection = Enum.FillDirection.Horizontal,
							HorizontalAlignment = Enum.HorizontalAlignment.Center,
							SortOrder = Enum.SortOrder.LayoutOrder,
							Padding = UDim.new(0, Theme.Padding.Small),
						}),
						quick :: any,
					},
				}),
				if max > 1
					then Slider(s, {
						LayoutOrder = 3,
						Value = amount,
						Min = 1,
						Max = max,
						OnChange = function(n: number)
							amount:set(n)
						end,
						Size = UDim2.new(1, -16, 0, Theme.Size.MinTouch),
					}) :: any
					else nil,
			},
		})
	end
end

-- Asks how many of a stack of `n` (2 or more), then runs `run(amount)` (1 .. n - 1); returns its (ok, errorKey?).
local function askAmount(
	title: string,
	message: string,
	confirm: string,
	n: number,
	run: (amount: number) -> (boolean, string?)
)
	local own = Fusion.scoped(Fusion)
	local amount = own:Value(math.max(1, math.floor(n / 2)))
	WindowManager.ShowModal({
		Title = title,
		Message = message,
		ConfirmText = confirm,
		CancelText = Text.now("common.cancel"),
		Content = amountPicker(amount, n - 1),
		OnConfirm = function(): (boolean, string?)
			local ok, err = run(math.clamp(Fusion.peek(amount), 1, n - 1))
			if ok then
				task.defer(Fusion.doCleanup, own)
				return true, nil
			end
			return false, Text.now(err or "error.internal")
		end,
		OnCancel = function()
			task.defer(Fusion.doCleanup, own)
		end,
	})
end

function ItemController.Split(index: number)
	local item = State.Get({ "character", "inventory", tostring(index) })
	if not item or item.n < 2 then
		return
	end
	askAmount(
		Text.now("inventory.split.title"),
		Text.now("inventory.split.message", { name = ItemText.name(item.id) }),
		Text.now("inventory.split.confirm"),
		item.n,
		function(amount: number): (boolean, string?)
			return Net.Invoke("SplitStack", index, amount)
		end
	)
end

-- Audit 2026-12-15 (przedmioty-depozyt P1): a backpack item into the open deposit (stacking there first) and out of it.
function ItemController.Deposit(index: number)
	invoke("DepositItem", index, nil)
end

function ItemController.Withdraw(depIndex: number)
	invoke("WithdrawItem", depIndex, nil)
end

function ItemController.WithdrawPart(depIndex: number)
	local item = State.Get({ "account", "deposit", "items", tostring(depIndex) })
	if not item or item.n < 2 then
		ItemController.Withdraw(depIndex)
		return
	end
	askAmount(
		Text.now("deposit.takePart.title"),
		Text.now("deposit.takePart.message", { name = ItemText.name(item.id) }),
		Text.now("deposit.take"),
		item.n,
		function(amount: number): (boolean, string?)
			return Net.Invoke("WithdrawPart", depIndex, amount)
		end
	)
end

local function serviceOpen(): string?
	return Fusion.peek(DragDrop.Service)
end

-- Audit 2026-12-15 (handel P3): puts backpack `index` on the trade table; a stack asks how many (empty: all of it).
function ItemController.TradeAdd(index: number)
	local item = State.Get({ "character", "inventory", tostring(index) })
	if not item then
		return
	end
	if item.n < 2 then
		invoke("TradeAddItem", index)
		return
	end
	WindowManager.ShowModal({
		Title = Text.now("trade.amount.title"),
		Message = Text.now("trade.amount.message", { name = ItemText.name(item.id), max = item.n }),
		ConfirmText = Text.now("trade.amount.confirm"),
		CancelText = Text.now("common.cancel"),
		Input = { Placeholder = tostring(item.n), MaxLength = 5 },
		OnConfirm = function(text: string): (boolean, string?)
			local amount = tonumber(text)
			local count = if amount then math.clamp(math.floor(amount), 1, item.n) else nil
			local ok, err, args = Net.Invoke("TradeAddItem", index, count)
			if ok then
				return true, nil
			end
			return false, Text.now(err or "error.internal", if type(args) == "table" then args else nil)
		end,
	})
end

function ItemController.SetPotion(kind: string, itemId: string?)
	invoke("SetPotionSlot", kind, itemId)
end

-- Audit R01 (mikstury P2): no potion of the kind at all shows the way to the Healer, at most once a minute.
local NO_POTION_GUIDE_GAP = 60
local lastHealerGuide = -math.huge

function ItemController.UsePotion(kind: string)
	task.spawn(function()
		local ok, err, errArgs = Net.Invoke("UsePotion", kind)
		if not ok and err == "potion.none" then
			Sounds.play("error")
			local now = os.clock()
			local nav = NpcController.Nav
			if now - lastHealerGuide >= NO_POTION_GUIDE_GAP and nav and nav.GuideToNpc("healer") then
				lastHealerGuide = now
				Toast.push(Text.now("potion.none.guide"), "info", 4)
			else
				Toast.push(Text.now("potion.none"), "error")
			end
		elseif not ok and err ~= "potion.cooldown" then
			report(ok, err, errArgs) -- S122: elixir errors (cooldown and blocks too) always show: the player must know why
		elseif ok then
			local bar = State.Get({ "character", "potionBar" })
			local id = if type(bar) == "table" then bar[kind] else nil
			local def = if type(id) == "string" then Items.get(id) else nil
			if def and def.use and def.use.kind == "fullElixir" then
				Sounds.play("potion")
			end
		end
	end)
end

-- Primary action of a slot (double click / tap again).
-- 2026-12-15 (audyt-spolecznosc, skarbiec P8): the action menu (defined below) for a second tap on touch.
local openMenu: (slotId: string) -> ()

local function touching(): boolean
	return UserInputService:GetLastInputType() == Enum.UserInputType.Touch
end

function ItemController.Activate(slotId: string)
	local kind, rest = parse(slotId)
	if (kind == "gv" or (kind == "inv" and DragDrop.VaultHandler ~= nil)) and touching() then
		-- touch with the guild stash open: a second tap asks (Take / Put in) instead of acting at once
		openMenu(slotId)
		return
	end
	if kind == "inv" then
		local index = tonumber(rest) :: number
		local item = ItemController.ItemAt(slotId)
		local def = item and Items.get(item.id)
		if not def then
			return
		end
		if State.Get({ "trade" }) ~= nil then
			-- While trading, double-click puts the item on the table.
			ItemController.TradeAdd(index)
			return
		end
		if serviceOpen() == "deposit" then
			-- audit 2026-12-15 (depozyt P1): with the deposit open the item goes there (no accidental equip or drink)
			ItemController.Deposit(index)
			return
		end
		if def.slot then
			ItemController.Equip(index, nil)
		else
			ItemController.Use(index)
		end
	elseif kind == "trade" then
		-- audit 2026-12-15 (handel P7): a tap only selects (the description); a second tap / double-click takes it off
		local item = ItemController.ItemAt(slotId)
		if item then
			invoke("TradeRemoveItem", item.uid)
		end
	elseif kind == "eq" then
		ItemController.Unequip(rest, nil)
	elseif kind == "pot" then
		ItemController.UsePotion(rest)
	elseif kind == "dep" then
		invoke("WithdrawItem", tonumber(rest), nil)
	elseif kind == "gv" then
		invoke("GuildTakeItem", tonumber(rest), nil) -- S159g
	end
end

-- Local check before asking the server (which checks again): a refused drop says why.
local function fitsSlot(item: ItemInstance, slot: string): boolean
	local have = State.Get({ "character", "level" }) or 1
	local ok, reason, required = EquipFit.check(item, slot, {
		level = have,
		class = State.Get({ "character", "class" }) or "",
		equipment = State.Get({ "character", "equipment" }),
	})
	if not ok and reason then
		local key, args = EquipFit.messageKey(reason, required, have)
		Sounds.play("error")
		Toast.push(Text.now(key, args), "error")
		return false
	end
	return true
end

-- S121: nothing goes into the overflow (slots above the capacity); the server refuses it too.
local function intoOverflow(toKind: string, toRest: string): boolean
	if toKind ~= "inv" then
		return false
	end
	local index = tonumber(toRest)
	local backpack = State.Get({ "character", "equipment", "backpack" })
	local capacity =
		Inventory.capacityOf(if backpack then backpack.id else nil, State.Get({ "passes", "pockets" }) == true)
	if index and index > capacity then
		Sounds.play("error")
		Toast.push(Text.now("backpack.overflow"), "error")
		return true
	end
	return false
end

local function onDrop(from: string, to: string)
	local fromKind, fromRest = parse(from)
	local toKind, toRest = parse(to)
	if intoOverflow(toKind, toRest) then
		return
	end
	if fromKind == "trade" then
		-- audit 2026-12-15 (handel P7): dragged off my side of the trade table
		local item = ItemController.ItemAt(from)
		if item and to ~= from then
			invoke("TradeRemoveItem", item.uid)
		end
		return
	end
	if fromKind == "inv" and toKind == "inv" then
		invoke("MoveItem", tonumber(fromRest), tonumber(toRest))
	elseif fromKind == "inv" and toKind == "eq" then
		-- owner 2026-12-29: anywhere on the character ("eq:*", a slot of another kind) finds the item's own slot
		local item = ItemController.ItemAt(from)
		local def = item and Items.get(item.id)
		local character = State.Get({ "character" })
		if item and def and character then
			local over = if toRest == "*" then nil else toRest
			local slot = ItemCompare.dropSlot(item, over, character.equipment or {}, ItemScore.contextFor(character))
			if slot then
				if fitsSlot(item, slot) then
					ItemController.Equip(tonumber(fromRest) :: number, slot)
				end
			elseif def.use and def.use.kind == "rod" then
				ItemController.Equip(tonumber(fromRest) :: number, nil)
			elseif over then
				report(false, "equip.error.slot")
			end
		end
	elseif fromKind == "eq" and toKind == "eq" then
		if EquipFit.group(fromRest) == "ring" and EquipFit.group(toRest) == "ring" then
			invoke("SwapRings")
		else
			report(false, "equip.error.slot")
		end
	elseif fromKind == "eq" and toKind == "inv" then
		ItemController.Unequip(fromRest, tonumber(toRest))
	elseif fromKind == "inv" and toKind == "dep" then
		invoke("DepositItem", tonumber(fromRest), tonumber(toRest))
	elseif fromKind == "dep" and toKind == "inv" then
		invoke("WithdrawItem", tonumber(fromRest), tonumber(toRest))
	elseif fromKind == "dep" and toKind == "dep" then
		invoke("MoveDeposit", tonumber(fromRest), tonumber(toRest))
	elseif fromKind == "inv" and toKind == "gv" then
		invoke("GuildPutItem", tonumber(fromRest), tonumber(toRest)) -- S159g: the guild vault
	elseif fromKind == "gv" and toKind == "inv" then
		invoke("GuildTakeItem", tonumber(fromRest), tonumber(toRest))
	elseif fromKind == "gv" and toKind == "gv" then
		invoke("GuildMoveVault", tonumber(fromRest), tonumber(toRest))
	elseif fromKind == "inv" and toKind == "shopsell" then
		local sell = DragDrop.SellHandler
		if sell then
			sell(tonumber(fromRest) :: number)
		end
	elseif fromKind == "inv" and toKind == "trade" then
		ItemController.TradeAdd(tonumber(fromRest) :: number)
	elseif (fromKind == "inv" or fromKind == "eq") and toKind == "smith" then
		-- S134j: the Transmute tab's anvil ("smith:reroll") sets its own target
		if toRest == "reroll" then
			NpcController.SetRerollTarget(fromKind, fromRest)
		elseif toRest == "effect" then
			NpcController.SetEffectTarget(fromKind, fromRest) -- S160k: the Effect tab's anvil
		else
			NpcController.SetUpgradeTarget(fromKind, fromRest)
		end
	elseif fromKind == "inv" and toKind == "pot" then
		local item = ItemController.ItemAt(from)
		local def = item and Items.get(item.id)
		-- S122: the server's slot rule (the Elixir of Wholeness fits every slot)
		if def and Potions.fitsSlot(def, toRest) then
			ItemController.SetPotion(toRest, def.id)
		else
			report(false, "error.badRequest")
		end
	end
end

function ItemController.CloseMenu()
	local s = menuScope
	if s then
		menuScope = nil
		Fusion.doCleanup(s)
	end
end

-- Action menu of a held slot (touch, S29) or a right-clicked one (PC, audit 2026-12-15, at the pointer `at`): the same
-- list in both. The main action first (what a double click does), Destroy last after a rule.
function ItemController.OpenMenu(slotId: string, at: Vector2?)
	local kind, rest = parse(slotId)
	local item = ItemController.ItemAt(slotId)
	local def = item and Items.get(item.id)
	if
		not item
		or not def
		or (kind ~= "inv" and kind ~= "eq" and kind ~= "dep" and kind ~= "trade" and kind ~= "gv")
	then
		return
	end
	local options: { ActionMenu.Option } = {}
	local function add(
		label: string,
		run: () -> (),
		variant: ("primary" | "secondary" | "danger")?,
		separated: boolean?
	)
		table.insert(options, { label = label, run = run, variant = variant, separated = separated })
	end
	if kind == "trade" then
		-- audit 2026-12-15 (handel P7): held / right-clicked on my side of the table
		add(Text.now("trade.take"), function()
			invoke("TradeRemoveItem", item.uid)
		end, "primary")
	elseif kind == "gv" then
		-- 2026-12-15 (skarbiec P8): a guild stash item
		add(Text.now("inventory.action.vaultTake"), function()
			invoke("GuildTakeItem", tonumber(rest), nil)
		end, "primary")
	elseif kind == "inv" then
		local index = tonumber(rest) :: number
		local service = serviceOpen()
		local trading = State.Get({ "trade" }) ~= nil
		local vault = DragDrop.VaultHandler
		if vault then
			add(Text.now("inventory.action.vaultPut"), function()
				vault(index)
			end, "primary")
		elseif trading then
			add(Text.now("inventory.action.trade"), function()
				invoke("TradeAddItem", index)
			end, "primary")
		elseif service == "deposit" then
			add(Text.now("inventory.action.deposit"), function()
				ItemController.Deposit(index)
			end, "primary")
		end
		local main: "primary" | "secondary" = if vault
				or trading
				or service == "deposit"
			then "secondary"
			else "primary"
		if def.slot then
			add(Text.now("inventory.action.equip"), function()
				ItemController.Equip(index, nil)
			end, main)
		elseif def.use and def.use.kind ~= "none" then
			-- owner 2026-12-10: the fishing rod goes into the hand / away (FishingService)
			local label = "inventory.action.use"
			if def.use.kind == "rod" then
				local character = Players.LocalPlayer.Character
				local out = character ~= nil and character:GetAttribute("RodOut") == true
				label = if out then "inventory.action.stowRod" else "inventory.action.holdRod"
			end
			add(Text.now(label), function()
				ItemController.Use(index)
			end, main)
		end
		local sell = DragDrop.SellHandler
		if sell then
			add(Text.now("inventory.action.sell"), function()
				sell(index)
			end)
		end
		if item.n > 1 then
			add(Text.now("inventory.action.split"), function()
				ItemController.Split(index)
			end)
		end
		add(Text.now(if item.locked then "item.unlock" else "item.lock"), function()
			ItemController.ToggleLock(index)
		end)
		add(Text.now("inventory.action.destroy"), function()
			ItemController.Destroy(index)
		end, "danger", true)
	elseif kind == "dep" then
		local depIndex = tonumber(rest) :: number
		add(Text.now("deposit.take"), function()
			ItemController.Withdraw(depIndex)
		end, "primary")
		if item.n > 1 then
			add(Text.now("deposit.takePart"), function()
				ItemController.WithdrawPart(depIndex)
			end)
		end
	elseif rest ~= "backpack" then
		add(Text.now("inventory.action.unequip"), function()
			ItemController.Unequip(rest, nil)
		end, "primary")
	end
	-- audit czat 2026-12-15: "Show in chat" (on PC also Shift+click, DragDrop.LinkHandler)
	if kind ~= "gv" then
		add(Text.now("inventory.action.showChat"), function()
			ChatLink.show(item.uid)
		end)
	end
	if #options == 0 then
		return
	end
	ItemController.CloseMenu()
	DragDrop.Clear()
	local layer = UIController.GetLayer("Modals")
	-- PC: next to the pointer, inside the layer (up from the pointer in the lower part of the screen)
	local position: Vector2? = nil
	local above = false
	if at then
		local p = Scale.toLayer(at, layer)
		local size = layer.AbsoluteSize / Scale.get()
		position = Vector2.new(math.clamp(p.X + 2, 8, math.max(8, size.X - 248)), p.Y)
		above = p.Y > size.Y * 0.55
	end
	local s = UIController.Scope:innerScope()
	menuScope = s
	ActionMenu(s, {
		Title = ItemText.name(item.id, item.up, item.el),
		Options = options,
		CancelText = Text.now("common.cancel"),
		Close = ItemController.CloseMenu,
		At = position,
		Above = above,
	}).Parent =
		layer
end

-- Audit 2026-12-15: Shift + click on PC moves an item into the open deposit and out of it.
local function quick(slotId: string): boolean
	local kind, rest = parse(slotId)
	if kind == "inv" and serviceOpen() == "deposit" then
		ItemController.Deposit(tonumber(rest) :: number)
		return true
	elseif kind == "dep" then
		ItemController.Withdraw(tonumber(rest) :: number)
		return true
	end
	return false
end

-- "Porządki" (audit 2026-12-15, przedmioty-sortowanie P3 / P4): the bulk actions of the open service, each with its
-- count and sum (Logic/Tidy: the server takes exactly this), every one asking first with the same numbers. At a
-- merchant: quick sale of Common (and Unique) gear and buying the whole last batch back; at the deposit: the material
-- stacks into it. Locked, bound and named items always stay.
local function confirmThen(title: string, message: string, confirm: string, run: () -> (boolean, string?, any))
	WindowManager.ShowModal({
		Title = title,
		Message = message,
		Details = Text.now("tidy.rule"),
		ConfirmText = confirm,
		CancelText = Text.now("common.cancel"),
		OnConfirm = function(): (boolean, string?)
			local ok, err = run()
			if ok then
				return true, nil
			end
			return false, Text.now(err or "error.internal")
		end,
	})
end

local function putMaterialsAway(indices: { number })
	task.spawn(function()
		local moved = 0
		for _, index in indices do
			if serviceOpen() ~= "deposit" then
				break
			end
			local ok, err = Net.Invoke("DepositItem", index, nil)
			if ok then
				moved += 1
			elseif err == "deposit.full" or err == "npc.error.tooFar" or err == "trade.error.locked" then
				report(false, err)
				break
			end
		end
		if moved > 0 then
			Toast.push(Text.now("tidy.deposited", { n = moved }), "success")
		end
	end)
end

function ItemController.Tidy()
	local inv = State.Get({ "character", "inventory" }) or {}
	local service = serviceOpen()
	local options: { ActionMenu.Option } = {}
	if service == "shop" then
		local npcId = Fusion.peek(NpcController.Current)
		local done: { [number]: boolean } = {}
		for _, rarity in { Rarities.COMMON, Rarities.UNIQUE } do
			local plan = Tidy.sellPlan(inv, rarity, State.Get({ "character", "level" }))
			if plan.count > 0 and npcId and not done[plan.count] then
				done[plan.count] = true
				local label =
					Text.now(if rarity == Rarities.COMMON then "shop.sellAllCommon" else "shop.sellAllUncommon")
				local sum = Format.number(plan.total)
				table.insert(options, {
					label = Text.now("tidy.option.sell", { label = label, n = plan.count, gold = sum }),
					run = function()
						confirmThen(
							Text.now("shop.sellAll.title"),
							Text.now("tidy.sell.message", { n = plan.count, gold = sum }),
							Text.now("shop.sell"),
							function()
								local ok, err, total = Net.Invoke("SellAll", npcId, rarity)
								if ok then
									Sounds.play("click")
									Toast.push(Text.now("shop.sold", { gold = Format.number(total or 0) }), "success")
								end
								return ok, err
							end
						)
					end,
				})
			end
		end
		-- the last quick sale, bought back whole
		local count, total = 0, 0
		for _, entry in State.Get({ "character", "buyback" }) or {} do
			if type(entry) == "table" and entry.batch then
				count += 1
				total += tonumber(entry.price) or 0
			end
		end
		if count > 0 and npcId then
			local sum = Format.number(total)
			table.insert(options, {
				label = Text.now("tidy.option.buyback", { n = count, gold = sum }),
				separated = #options > 0,
				run = function()
					confirmThen(
						Text.now("tidy.buyback.title"),
						Text.now("tidy.buyback.message", { n = count, gold = sum }),
						Text.now("shop.buyback"),
						function()
							return Net.Invoke("BuybackBatch", npcId)
						end
					)
				end,
			})
		end
	elseif service == "deposit" then
		local plan = Tidy.depositPlan(inv)
		if plan.count > 0 then
			table.insert(options, {
				label = Text.now("tidy.option.deposit", { n = plan.count }),
				run = function()
					confirmThen(
						Text.now("tidy.deposit.title"),
						Text.now("tidy.deposit.message", { n = plan.count, units = plan.total }),
						Text.now("tidy.deposit.confirm"),
						function()
							putMaterialsAway(plan.indices)
							return true, nil
						end
					)
				end,
			})
		end
	end
	if #options == 0 then
		Toast.push(Text.now("tidy.nothing"), "info")
		return
	end
	ItemController.CloseMenu()
	DragDrop.Clear()
	local s = UIController.Scope:innerScope()
	menuScope = s
	ActionMenu(s, {
		Title = Text.now("tidy.title"),
		Options = options,
		CancelText = Text.now("common.cancel"),
		Close = ItemController.CloseMenu,
	}).Parent =
		UIController.GetLayer("Modals")
end

openMenu = function(slotId: string)
	ItemController.OpenMenu(slotId, nil)
end

function ItemController.Init(registry)
	WindowManager = registry.Get("WindowManager")
	NpcController = registry.Get("NpcController")
	GatherController = registry.Get("GatherController")
	UIController = registry.Get("UIController")
	UIController.AddDragVisual(function(slotId: string): any
		return ItemController.DragVisual(slotId)
	end)
	-- audit czat 2026-12-15: Shift+click on an own item (backpack or worn) shows it in the chat
	DragDrop.LinkHandler = function(slotId: string): boolean
		local kind = parse(slotId)
		local item = if kind == "inv" or kind == "eq" then ItemController.ItemAt(slotId) else nil
		if not item then
			return false
		end
		ChatLink.show(item.uid)
		return true
	end
	DragDrop.AddHandlers({
		owns = function(slotId: string): boolean
			local kind = parse(slotId)
			return kind == "inv"
				or kind == "eq"
				or kind == "pot"
				or kind == "dep"
				or kind == "gv"
				or kind == "smith"
				or kind == "trade"
		end,
		drop = onDrop,
		activate = ItemController.Activate,
		hasItem = function(slotId: string): boolean
			local kind = parse(slotId)
			return kind ~= "pot" and kind ~= "smith" and ItemController.ItemAt(slotId) ~= nil
		end,
		menu = ItemController.OpenMenu,
		quick = quick,
	})
end

-- Potion hotkeys (Z / X by default). Rebindable (S17). Owner 2026-12-11: one key (X) drinks the class
-- resource potion, mana or energy by the character's class (V went to the Cloak of Luring).
local POTION_ACTIONS: { [string]: string } = {
	potion_hp = "hp",
	potion_mana = "res",
}

local function resourceKind(): string
	local def = Classes.get(State.Get({ "character", "class" }) or "")
	return if def and def.resource == "energy" then "energy" else "mana"
end

function ItemController.Start()
	-- walka-E: a potion was drunk (the key, a click or Auto Potions): the sip and the HUD's flash and "+N"
	Net.On("PotionDrunk", function(resource: any, restored: any, auto: any)
		if type(resource) ~= "string" then
			return
		end
		Sounds.key("ui.potion")
		PotionFeedback.Drunk:Fire(resource, if type(restored) == "number" then restored else 0, auto == true)
	end)
	-- audit 2026-12-15: which service the backpack works with (DragDrop.Service): the deposit or a merchant
	local scope = Fusion.scoped(Fusion)
	local shopOpen = WindowManager.IsOpen("shop")
	local depositOpen = WindowManager.IsOpen("deposit")
	local function follow()
		DragDrop.Service:set(
			if Fusion.peek(depositOpen) then "deposit" elseif Fusion.peek(shopOpen) then "shop" else nil
		)
	end
	scope:Observer(shopOpen):onChange(follow)
	scope:Observer(depositOpen):onChange(follow)
	follow()
	UserInputService.InputBegan:Connect(function(input, processed)
		if processed or State.Get({ "session", "phase" }) ~= "playing" then
			return
		end
		local action = Keybinds.actionFor(input.KeyCode)
		local kind = if action then POTION_ACTIONS[action] else nil
		if kind then
			ItemController.UsePotion(if kind == "res" then resourceKind() else kind)
		end
	end)
end

return ItemController
