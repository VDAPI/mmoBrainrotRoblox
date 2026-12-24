--!strict
-- Vault window (DESIGN §5.7): backpack and account vault side by side. Drag items between them ("inv:N" ↔
-- "dep:N", handled by ItemController), double-click a vault item to take it out; both sides can be sorted.
-- audyt-plecak2 (owner 2026-12-15; rules in Logic/Deposit, server DepositService):
--   * the vault column's line "Slots: x / y" carries the (i): shared by every character of the account, the upgrades,
--     the Vault pass;
--   * "Add to stacks" (one button): everything from the backpack that already lies in the vault goes on top of it; the
--     backpack slots it would take have a green frame;
--   * the next gold upgrade (+10 slots) is a button with its price and as locked slots at the end of the grid (a
--     confirmation dialog before paying);
--   * the account's gold: one line with Deposit / Withdraw (a dialog with the amount, all of it by default);
--   * items above the size (the Vault pass lost) stay visible with a red frame, only to be taken out (like the
--     backpack's overflow);
--   * every button is at least Theme.Size.MinTouch tall (they were 36).
-- No filters (owner 2026-12-15: minimal filtering, docs/zespol/GUST.md "Funkcje").

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)
local Button = require(script.Parent.Parent.Components.Button)
local Config = require(ReplicatedStorage.Shared.Config)
local Deposit = require(ReplicatedStorage.Shared.Logic.Deposit)
local DragDrop = require(script.Parent.Parent.DragDrop)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoLine = require(script.Parent.Parent.Components.InfoLine)
local Inventory = require(ReplicatedStorage.Shared.Logic.Inventory)
local ItemSlot = require(script.Parent.Parent.Components.ItemSlot)
local LeadIcon = require(script.Parent.Parent.Components.LeadIcon)
local Modal = require(script.Parent.Parent.Components.Modal)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.NetCall)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Components.Toast)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	ShowModal: ((spec: Modal.Spec) -> ())?, -- WindowManager.ShowModal (the upgrade and gold dialogs)
}

local SLOT = 56
local HEADER = Theme.Size.MinTouch -- the column's line and its Sort button
local ROW = 52 -- a footer row (a MinTouch button with room round it)
local GAP = 8
local FOOTER = 2 * ROW + 2 * GAP -- the vault column's two footer rows

-- A frame over a slot (input goes through to the slot): the red overflow frame or the green "Add to stacks" frame.
local function slotFrame(s: Scope, parent: Instance, color: Color3, visible: Fusion.UsedAs<boolean>?, name: string)
	s:New("Frame")({
		Name = name,
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Active = false,
		ZIndex = 5,
		Visible = visible,
		Parent = parent,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = color,
				Thickness = Theme.Stroke.Normal,
			}),
		},
	})
end

-- A locked slot of the next gold upgrade (drawn after the vault's slots; the button under the grid buys it).
local function lockedSlot(s: Scope, order: number): Instance
	return s:New("Frame")({
		Name = "Locked",
		LayoutOrder = order,
		BackgroundColor3 = Theme.Paper.Sunken,
		BackgroundTransparency = 0.35,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = Theme.Paper.Rule,
				Thickness = Theme.Stroke.Thin,
			}),
			ArtIcon(s, {
				Key = UiArt.hud("lock"),
				Glyph = "■",
				GlyphColor = Theme.Paper.TextMuted,
				Transparency = 0.3,
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.fromScale(0.5, 0.5),
				Label = { FontFace = Theme.Fonts.Body, TextSize = Theme.TextSize.Body },
			}),
		},
	})
end

type GridProps = {
	prefix: string,
	count: Fusion.UsedAs<number>, -- slots drawn (the size, or more with overflow)
	capacity: Fusion.UsedAs<number>, -- slots above it get the red overflow frame
	basePath: { string },
	height: UDim2,
	marked: Fusion.UsedAs<{ [number]: boolean }>?, -- green frames ("Add to stacks")
	locked: Fusion.UsedAs<number>?, -- locked slots drawn after the rest
}

-- S134f: each slot listens to its own state key (`basePath` + index), not to the whole item table.
local function grid(scope: Scope, props: GridProps): Instance
	local slots = scope:Computed(function(use, s: Scope): { Instance }
		local list = {}
		local count = use(props.count)
		local cap = use(props.capacity)
		for index = 1, count do
			local path = table.clone(props.basePath)
			table.insert(path, tostring(index))
			local slot = ItemSlot(s, {
				SlotId = `{props.prefix}:{index}`,
				Size = SLOT,
				LayoutOrder = index,
				Item = State.Value(path),
			})
			local marked = props.marked
			if index > cap then
				slotFrame(s, slot, Theme.Paper.Danger, nil, "Overflow")
			elseif marked then
				slotFrame(
					s,
					slot,
					Theme.Paper.Success,
					s:Computed(function(use2): boolean
						return use2(marked)[index] == true
					end),
					"Stack"
				)
			end
			table.insert(list, slot)
		end
		local lockedCount = if props.locked then use(props.locked) else 0
		for i = 1, lockedCount do
			table.insert(list, lockedSlot(s, count + i))
		end
		return list
	end)
	return scope:New("ScrollingFrame")({
		Position = UDim2.fromOffset(0, HEADER + GAP),
		Size = props.height,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 6,
		ScrollBarImageColor3 = Theme.Paper.Rule,
		[Children] = {
			scope:New("UIGridLayout")({
				CellSize = UDim2.fromOffset(SLOT, SLOT),
				CellPadding = UDim2.fromOffset(5, 5),
				SortOrder = Enum.SortOrder.LayoutOrder,
			}),
			scope:New("UIPadding")({ PaddingRight = UDim.new(0, 10), PaddingTop = UDim.new(0, 2) }),
			slots :: any,
		},
	})
end

local function DepositWindow(scope: Scope, props: Props?): Fusion.Child
	local showModal = if props then props.ShowModal else nil
	local inventory = State.Value({ "character", "inventory" })
	local depositItems = State.Value({ "account", "deposit", "items" })
	local depositSize = State.Value({ "account", "deposit", "size" })
	local depositGold = State.Value({ "account", "deposit", "gold" })
	local backpack = State.Value({ "character", "equipment", "backpack" })

	-- S121: Logic/Inventory.capacityOf (with Merchant's Pockets); overflow items stay visible to be taken out
	local pockets = State.Value({ "passes", "pockets" })
	local invCapacity = scope:Computed(function(use): number
		local item = use(backpack)
		return Inventory.capacityOf(if item then item.id else nil, use(pockets) == true)
	end)
	local invShown = scope:Computed(function(use): number
		return math.max(use(invCapacity), Inventory.lastIndex(use(inventory) or {}))
	end)
	local vaultPass = State.Value({ "passes", "vault" })
	local base = scope:Computed(function(use): number
		local value = use(depositSize)
		return if type(value) == "number" then value else Config.Deposit.baseSize
	end)
	local size = scope:Computed(function(use): number
		return Deposit.size(use(base), use(vaultPass) == true)
	end)
	local shown = scope:Computed(function(use): number
		return Deposit.shown(use(size), use(depositItems) or {})
	end)
	local overflow = scope:Computed(function(use): boolean
		return use(shown) > use(size)
	end)
	local used = scope:Computed(function(use): number
		return Inventory.used(use(depositItems) or {})
	end)
	local nextPrice = scope:Computed(function(use): number?
		return Deposit.nextPrice(use(base))
	end)
	-- the next upgrade's slots drawn locked (not while overflow slots stand there)
	local locked = scope:Computed(function(use): number
		return if use(nextPrice) and not use(overflow) then Config.Deposit.upgradeSlots else 0
	end)
	-- backpack slots "Add to stacks" would take (green frames)
	local marked = scope:Computed(function(use): { [number]: boolean }
		local set = {}
		for _, index in Deposit.stackTargets(use(inventory) or {}, use(depositItems) or {}, use(size)) do
			set[index] = true
		end
		return set
	end)
	local canStack = scope:Computed(function(use): boolean
		return next(use(marked)) ~= nil
	end)

	local function sort(name: string)
		DragDrop.Clear()
		task.spawn(NetCall.invoke, name)
	end

	local function stackAll()
		DragDrop.Clear()
		task.spawn(function()
			local ok, err, units = Net.Invoke("DepositStackAll")
			if not ok then
				NetCall.fail(err)
				return
			end
			Sounds.play("click")
			Toast.push(Text.now("deposit.stacked", { n = Format.number(tonumber(units) or 0) }), "success")
		end)
	end

	local function buyUpgrade(): (boolean, string?)
		local ok, err = Net.Invoke("DepositUpgrade")
		if not ok then
			Sounds.play("error")
			return false, Text.now(err or "error.internal")
		end
		Sounds.play("buy")
		Toast.push(Text.now("deposit.upgraded", { size = Fusion.peek(size) }), "success")
		return true, nil
	end

	local function upgrade()
		local price = Fusion.peek(nextPrice)
		if not price then
			return
		end
		if not showModal then
			task.spawn(function()
				local ok, text = buyUpgrade()
				if not ok then
					Toast.push(text or "", "error")
				end
			end)
			return
		end
		showModal({
			Title = Text.T(scope, "deposit.upgrade.title"),
			Message = Text.now(
				"deposit.upgrade.message",
				{ slots = Config.Deposit.upgradeSlots, price = Format.number(price) }
			),
			ConfirmText = Text.T(scope, "deposit.upgrade.confirm"),
			CancelText = Text.T(scope, "common.cancel"),
			Variant = "primary",
			OnConfirm = function(_text: string): (boolean, string?)
				return buyUpgrade()
			end,
		})
	end

	-- Deposit (toBank) or withdraw gold: a dialog with the amount, all of it by default; an empty field = all.
	local function gold(toBank: boolean)
		local have = if toBank
			then tonumber(State.Get({ "character", "gold" })) or 0
			else tonumber(State.Get({ "account", "deposit", "gold" })) or 0
		local remote = if toBank then "DepositGold" else "WithdrawGold"
		local function send(text: string): (boolean, string?)
			local trimmed = string.gsub(text, "[%s%.,]", "")
			local amount: number? = nil
			if trimmed ~= "" then
				local n = tonumber(trimmed)
				if not n or n < 1 or n ~= math.floor(n) or n >= 1e12 then
					Sounds.play("error")
					return false, Text.now("deposit.error.amount")
				end
				amount = n
			end
			local ok, err = Net.Invoke(remote, amount)
			if not ok then
				Sounds.play("error")
				return false, Text.now(err or "error.internal")
			end
			Sounds.play("click")
			return true, nil
		end
		if not showModal then
			task.spawn(function()
				local ok, text = send("")
				if not ok then
					Toast.push(text or "", "error")
				end
			end)
			return
		end
		showModal({
			Title = Text.T(scope, if toBank then "deposit.gold.inTitle" else "deposit.gold.outTitle"),
			Message = Text.now(
				if toBank then "deposit.gold.inMessage" else "deposit.gold.outMessage",
				{ gold = Format.number(have) }
			),
			ConfirmText = Text.T(scope, if toBank then "deposit.gold.in" else "deposit.gold.out"),
			CancelText = Text.T(scope, "common.cancel"),
			Variant = "primary",
			Input = {
				Placeholder = Text.T(scope, "deposit.gold.placeholder"),
				MaxLength = 13,
				Initial = tostring(math.floor(have)),
			},
			OnConfirm = send,
		})
	end

	local function sortButton(onSort: () -> ()): Instance
		return Button(scope, {
			AnchorPoint = Vector2.new(1, 0),
			Position = UDim2.fromScale(1, 0),
			Size = UDim2.fromOffset(110, HEADER),
			TextSize = Theme.TextSize.Small,
			Text = Text.T(scope, "inventory.sort"),
			OnClick = onSort,
		})
	end

	local function goldButton(key: string, x: number, toBank: boolean, disabled: Fusion.UsedAs<boolean>?): Instance
		return Button(scope, {
			AnchorPoint = Vector2.new(1, 0.5),
			Position = UDim2.new(1, x, 0.5, 0),
			Size = UDim2.fromOffset(112, Theme.Size.MinTouch),
			TextSize = Theme.TextSize.Small,
			Text = Text.T(scope, key),
			Disabled = disabled,
			OnClick = function()
				gold(toBank)
			end,
		})
	end

	-- owner 2026-11-10 (one title per window): a column's label, not a second title; the window's title bar says
	-- "Depozyt", the vault's column only counts its slots
	local backpackColumn = scope:New("Frame")({
		Size = UDim2.new(0.5, -8, 1, 0),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("TextLabel")({
				Size = UDim2.new(1, -120, 0, HEADER),
				BackgroundTransparency = 1,
				Text = Text.T(scope, "deposit.inventory"),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Paper.Heading,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			sortButton(function()
				sort("SortInventory")
			end),
			grid(scope, {
				prefix = "inv",
				count = invShown,
				capacity = invCapacity,
				basePath = { "character", "inventory" },
				height = UDim2.new(1, 0, 1, -(HEADER + GAP)),
				marked = marked,
			}),
		},
	})

	local vaultColumn = scope:New("Frame")({
		Position = UDim2.new(0.5, 8, 0, 0),
		Size = UDim2.new(0.5, -8, 1, 0),
		BackgroundTransparency = 1,
		[Children] = {
			InfoLine.new(scope, {
				Size = UDim2.new(1, -120, 0, HEADER),
				Text = scope:Computed(function(use): string
					local line = Text.get(use, "deposit.slots", { used = use(used), size = use(size) })
					return if use(overflow) then `{line} · {Text.get(use, "deposit.overflow")}` else line
				end),
				Info = Text.T(scope, "deposit.info"),
				Font = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				Color = scope:Computed(function(use): Color3
					return if use(overflow) then Theme.Paper.Danger else Theme.Paper.Heading
				end),
			}),
			sortButton(function()
				sort("SortDeposit")
			end),
			grid(scope, {
				prefix = "dep",
				count = shown,
				capacity = size,
				basePath = { "account", "deposit", "items" },
				height = UDim2.new(1, 0, 1, -(HEADER + GAP + FOOTER)),
				locked = locked,
			}),
			-- Add to stacks | the next upgrade
			scope:New("Frame")({
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.new(0, 0, 1, -(ROW + GAP)),
				Size = UDim2.new(1, 0, 0, ROW),
				BackgroundTransparency = 1,
				[Children] = {
					Button(scope, {
						AnchorPoint = Vector2.new(0, 0.5),
						Position = UDim2.fromScale(0, 0.5),
						Size = UDim2.new(0.5, -4, 0, Theme.Size.MinTouch),
						Variant = "primary",
						TextSize = Theme.TextSize.Small,
						Text = scope:Computed(function(use): string
							return Text.get(use, "deposit.stack")
						end),
						Disabled = scope:Computed(function(use): boolean
							return not use(canStack)
						end),
						OnClick = stackAll,
					}),
					LeadIcon(
						scope,
						Button(scope, {
							AnchorPoint = Vector2.new(1, 0.5),
							Position = UDim2.fromScale(1, 0.5),
							Size = UDim2.new(0.5, -4, 0, Theme.Size.MinTouch),
							TextSize = Theme.TextSize.Small,
							Visible = scope:Computed(function(use): boolean
								return use(nextPrice) ~= nil
							end),
							Text = scope:Computed(function(use): string
								-- a wide button (half the window) with the price in its text: longer than a button's cap (UI-ZASADY §2)
								local line = Text.get(use, "deposit.upgrade", {
									slots = Config.Deposit.upgradeSlots,
									price = Format.number(use(nextPrice) or 0),
								})
								return `{line}`
							end),
							OnClick = upgrade,
						}),
						{ Key = UiArt.hudIcon("unlock"), Glyph = "■", Side = 20 }
					),
				},
			}),
			-- the account's gold
			scope:New("Frame")({
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.fromScale(0, 1),
				Size = UDim2.new(1, 0, 0, ROW),
				BackgroundColor3 = Theme.Paper.Sunken,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Color = Theme.Paper.Rule,
						Thickness = Theme.Stroke.Thin,
					}),
					scope:New("TextLabel")({
						Position = UDim2.fromOffset(12, 0),
						Size = UDim2.new(1, -260, 1, 0),
						BackgroundTransparency = 1,
						Text = scope:Computed(function(use): string
							return Text.get(
								use,
								"deposit.gold",
								{ gold = Format.number(tonumber(use(depositGold)) or 0) }
							)
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Body,
						TextColor3 = Theme.Brass.Bright,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
					goldButton("deposit.gold.in", -128, true, nil),
					goldButton(
						"deposit.gold.out",
						-6,
						false,
						scope:Computed(function(use): boolean
							return (tonumber(use(depositGold)) or 0) <= 0
						end)
					),
				},
			}),
		},
	})

	return { backpackColumn, vaultColumn }
end

return DepositWindow
