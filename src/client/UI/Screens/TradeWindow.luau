--!strict
-- Trade window (DESIGN §18): you on the left, the partner on the right. Each side: 12 slots, gold, accept
-- state (green frame). Drag items from the backpack onto your side (or double-click them); a stack asks how many
-- (ItemController.TradeAdd). After both accept: a countdown, then both press Confirm. Warnings for an empty partner
-- side and a big difference in value (sum of sell prices).
-- Adoption stage (UI package D after C, 2026-11-10; owner 2026-11-10: "things covering each other"): "Akceptuj" and
-- "Potwierdź" stand in the window's Footer (Components/Window), pinned under the content outside its scroll. The two
-- sides and the lines under them are one scroll (Window Scroll); a phone scrolls them.
-- Review 2026-11-11: the sides stand STROKE in from the scroll's edge, which clipped the top (and the left side's left)
-- of their frame lines, the green "accepted" frame too. On touch the value warning stands in the footer next to the
-- buttons: under the sides it was below the fold on every phone while "Akceptuj" and "Potwierdź" stood pinned.
-- Audit 2026-12-15 (audyt-spolecznosc, handel):
--   P1 what the partner changed since my last "Accept" (TradeService `theirs.fresh / gone / goldWas`): a new item has
--      an orange frame and "NOWE", a removed one stays as a dimmed ghost with "ZDJĘTE", changed gold blinks, a band
--      over the sides says "<name> zmienia ofertę"; one summary line "Dostajesz … · Dajesz …" under the sides (brass
--      once the countdown runs),
--   P2 my gold: "Dajesz: X · masz Y" from the server, the field snaps back to the gold on the table after a refusal,
--      +100 / +1 tys. / +10 tys. / Wyczyść (no keyboard needed on a phone),
--      (review 7, 2026-12-31: "Masz: Y" over the field, which holds the gold on the table; "Dajesz: X" in the footer),
--   P5 "Historia" folded under the sides: the character's last trades (character.trades),
--   P7 my side's slots are ordinary slots: a tap shows the description, a second tap (double-click, drag off, the
--      held / right-click menu "Zdejmij ze stołu") takes the item back (ItemController, kind "trade").

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Button = require(script.Parent.Parent.Components.Button)
local Device = require(script.Parent.Parent.Device)
local FoldRow = require(script.Parent.Parent.Components.FoldRow)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemRoll = require(ReplicatedStorage.Shared.Logic.ItemRoll)
local ItemSlot = require(script.Parent.Parent.Components.ItemSlot)
local ItemText = require(script.Parent.Parent.ItemText)
local LeadIcon = require(script.Parent.Parent.Components.LeadIcon)
local NetCall = require(script.Parent.Parent.NetCall)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local TextInput = require(script.Parent.Parent.Components.TextInput)
local Theme = require(script.Parent.Parent.Theme)
local ViewSize = require(script.Parent.Parent.ViewSize)
local Window = require(script.Parent.Parent.Components.Window)
local Types = require(ReplicatedStorage.Shared.Types)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local SLOTS = 12
local SLOT = 50 -- PC; a phone's side above the footer has room for SLOT_PHONE
local SLOT_PHONE = 46
local PER_ROW = 6
-- one side: title, 2 rows of slots, the gold line with the side's value at its right, my gold field and quick amounts
-- (review 7: the value stood under them, on a phone below the fold; so the whole offer shows without a scroll)
type Rows = {
	slot: number,
	height: number,
	pad: number,
	grid: number,
	gold: number,
	field: number,
	quick: number,
}
local COLUMN = 284
local PC: Rows = { slot = SLOT, height = COLUMN, pad = 8, grid = 34, gold = 148, field = 176, quick = 226 }
local PHONE: Rows = { slot = SLOT_PHONE, height = 250, pad = 4, grid = 24, gold = 125, field = 150, quick = 200 }
local ROW = Theme.Size.ButtonHeightSmall -- the field and the quick buttons (40; a finger on a phone)
-- a side's frame line once it is accepted or changed (a thin one otherwise): drawn outside the side, so the sides stand
-- this far in from the scroll's edge, which clips
local STROKE = 3
local EDGE = STROKE - Theme.Stroke.Thin -- the thin line's outer edge: the history row and the footer end on it
-- the footer's buttons ("1. Akceptuj", "2. Potwierdź"); on touch what I get and give and the warning take the row's room
-- left of them
local ACCEPT, CONFIRM = 160, 180 -- "Dostajesz: 12 przedm. + 123 456 789 ◉" stays whole beside them (DEAL_LONG)
local DEAL_LONG = 30 -- characters: a longer line of the two makes both Small on PC, so an amount is never cut
local QUICK_GAP = 12 -- 8 between the drawn buttons, whose edges stand outside them
local SET = 72 -- "Ustaw"
-- UI review 2: the two sides share the window's whole width, SIDE_GAP apart, on one grid with the lines under them
local SIDE_GAP = 16
-- the room of a side's state right of its name ("✓✓ potwierdzono"): it is never cut
local STATE = 156
local STEP = 30 -- the step line over the sides (PC), and the changed offer's band in its place
-- the quick gold amounts (P2) and their labels
local QUICK: { { add: number?, key: string } } = {
	{ add = 100, key = "trade.gold.add100" },
	{ add = 1000, key = "trade.gold.add1k" },
	{ add = 10000, key = "trade.gold.add10k" },
	{ add = nil, key = "trade.gold.clear" },
}
-- the changed-offer orange (the parchment's Warning role)
local CHANGED = Theme.Paper.Warning

local invoke = NetCall.invoke

local function value(side: any): number
	if type(side) ~= "table" then
		return 0
	end
	local total = side.gold or 0
	for _, item in side.items or {} do
		total += ItemRoll.sellPrice(item)
	end
	return total
end

local function sideOf(t: any, sideKey: string): any
	return if type(t) == "table" then t[sideKey] else nil
end

local function gold(n: number): string
	return `{Format.number(n)} ◉`
end

-- "2 przedm. + 5 000 ◉", "1 przedm.", "5 000 ◉" or "nic".
local function offerText(use: Fusion.Use, side: any): string
	local n = if type(side) == "table" then #(side.items or {}) else 0
	local g = if type(side) == "table" then side.gold or 0 else 0
	local parts = {}
	if n > 0 then
		table.insert(parts, Text.get(use, "trade.summary.items", { n = n }))
	end
	if g > 0 then
		table.insert(parts, gold(g))
	end
	return if #parts > 0 then table.concat(parts, " + ") else Text.get(use, "trade.summary.nothing")
end

-- The same with the side's worth when it holds items ("2 przedm. · Wartość: 1 200"): a phone's footer. PC has the
-- larger text and the values in sight over it: there the amounts themselves keep the line's room.
local function withValue(use: Fusion.Use, side: any): string
	local text = offerText(use, side)
	if not use(Device.Touch) or type(side) ~= "table" or #(side.items or {}) == 0 then
		return text
	end
	return `{text} · {Text.get(use, "trade.value", { value = Format.number(value(side)) })}`
end

-- A small tag on a slot ("NOWE", "ZDJĘTE"), a little wider than the slot when the word needs it.
local function tag(scope: Scope, key: string, color: Color3, visible: Fusion.UsedAs<boolean>): Instance
	return scope:New("TextLabel")({
		Name = "Tag",
		-- at the slot's top: at the bottom it hid the stack's count
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 0, 1),
		Size = UDim2.new(1, 0, 0, 13),
		BackgroundColor3 = color,
		Visible = visible,
		Text = Text.T(scope, key),
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Tiny,
		TextColor3 = Theme.Paper.Sunken, -- dark on the light tag
		ZIndex = 8,
		[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0, 3) }),
	})
end

-- One side's 12 slots. My side: ordinary trade slots (ItemController "trade:i"). The partner's: look-only slots,
-- then the items taken off since my last acceptance as ghosts (P1).
local function grid(scope: Scope, sideKey: string, editable: boolean, rows: Rows): Instance
	local trade = State.Value({ "trade" })
	local slots = {}
	for i = 1, SLOTS do
		-- { item, fresh, ghost } of this slot
		local entry = scope:Computed(function(use): { item: Types.ItemInstance?, fresh: boolean, ghost: boolean }
			local side = sideOf(use(trade), sideKey)
			local items = if side then side.items or {} else {}
			local item = items[i]
			if item then
				return { item = item, fresh = table.find(side.fresh or {}, item.uid) ~= nil, ghost = false }
			end
			local gone = if side then side.gone or {} else {}
			return { item = gone[i - #items], fresh = false, ghost = gone[i - #items] ~= nil }
		end)
		local item = scope:Computed(function(use): Types.ItemInstance?
			return use(entry).item
		end)
		local fresh = scope:Computed(function(use): boolean
			return use(entry).fresh
		end)
		local ghost = scope:Computed(function(use): boolean
			return use(entry).ghost
		end)
		local slot = ItemSlot(scope, {
			SlotId = if editable then `trade:{i}` else `view:trade:{sideKey}:{i}`,
			Size = rows.slot,
			LayoutOrder = i,
			Item = item,
		})
		if not editable then
			scope:New("Frame")({
				Name = "Changes",
				Size = UDim2.fromScale(1, 1),
				BackgroundColor3 = Theme.Iron.Surface,
				BackgroundTransparency = scope:Computed(function(use): number
					return if use(ghost) then 0.35 else 1
				end),
				ZIndex = 7,
				Parent = slot,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({
						Color = CHANGED,
						Thickness = Theme.Stroke.Thick,
						Enabled = fresh,
					}),
					tag(scope, "trade.new", CHANGED, fresh),
					tag(scope, "trade.gone", Theme.Paper.TextMuted, ghost),
				},
			})
		end
		table.insert(slots, slot)
	end
	return scope:New("Frame")({
		Name = "Grid",
		Position = UDim2.fromOffset(0, rows.grid),
		Size = UDim2.new(1, 0, 0, SLOTS / PER_ROW * (rows.slot + 6)),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIGridLayout")({
				CellSize = UDim2.fromOffset(rows.slot, rows.slot),
				-- the row spreads over the side's width (a pixel less per gap, so six always fit)
				CellPadding = UDim2.new(1 / (PER_ROW - 1), -math.ceil(PER_ROW * rows.slot / (PER_ROW - 1)) - 1, 0, 6),
				SortOrder = Enum.SortOrder.LayoutOrder,
			}),
			slots :: any,
		},
	})
end

-- P2: my gold field, the "Ustaw" button and the quick amounts. The field follows the gold on the table (the
-- server's), so a refused or unsent amount never stays in it.
local function goldControls(scope: Scope, rows: Rows): { Instance }
	local trade = State.Value({ "trade" })
	local have = State.Value({ "character", "gold" })
	local onTable = scope:Computed(function(use): number
		local side = sideOf(use(trade), "mine")
		return if side then side.gold or 0 else 0
	end)
	local field = scope:Value(tostring(Fusion.peek(onTable)))
	scope:Observer(onTable):onChange(function()
		field:set(tostring(Fusion.peek(onTable)))
	end)
	local function send(amount: number)
		local max = Fusion.peek(have)
		amount = math.clamp(math.floor(amount), 0, if type(max) == "number" then max else 0)
		if amount == Fusion.peek(onTable) then
			field:set(tostring(amount))
			return
		end
		task.spawn(function()
			if not invoke("TradeSetGold", amount) then
				field:set(tostring(Fusion.peek(onTable)))
			end
		end)
	end
	local function submit()
		local amount = tonumber(Fusion.peek(field))
		if amount and amount == amount then
			send(amount)
		else
			field:set(tostring(Fusion.peek(onTable)))
		end
	end
	local quick = {}
	for i, q in QUICK do
		table.insert(
			quick,
			Button(scope, {
				Position = UDim2.new((i - 1) / 4, (i - 1) * QUICK_GAP / 4, 0, rows.quick),
				Size = UDim2.new(1 / 4, -3 * QUICK_GAP / 4, 0, ROW),
				Variant = "secondary",
				TextSize = Theme.TextSize.Small,
				Text = Text.T(scope, q.key),
				OnClick = function()
					send(if q.add then Fusion.peek(onTable) + q.add else 0)
				end,
			})
		)
	end
	return {
		TextInput(scope, {
			Position = UDim2.fromOffset(0, rows.field),
			Size = UDim2.new(1, -(SET + QUICK_GAP), 0, ROW),
			Text = field,
			MaxLength = 10,
			Placeholder = Text.T(scope, "trade.gold"),
			OnSubmit = function()
				submit()
			end,
		}),
		Button(scope, {
			Position = UDim2.new(1, -SET, 0, rows.field),
			Size = UDim2.fromOffset(SET, ROW),
			TextSize = Theme.TextSize.Small,
			Text = Text.T(scope, "trade.setGold"),
			OnClick = submit,
		}),
		quick :: any,
	}
end

local function column(
	scope: Scope,
	sideKey: string,
	title: Fusion.UsedAs<string>,
	position: UDim2,
	editable: boolean,
	now: Fusion.Value<number>
): Instance
	local rows = if Fusion.peek(PhoneLayout.Compact) then PHONE else PC
	local trade = State.Value({ "trade" })
	local have = State.Value({ "character", "gold" })
	local side = scope:Computed(function(use): any
		return sideOf(use(trade), sideKey)
	end)
	local accepted = scope:Computed(function(use): boolean
		local s = use(side)
		return s ~= nil and s.accepted == true
	end)
	local changed = scope:Computed(function(use): boolean
		local s = use(side)
		return not editable and s ~= nil and s.changed == true
	end)
	local goldWas = scope:Computed(function(use): number?
		local s = use(side)
		return if s and type(s.goldWas) == "number" then s.goldWas else nil
	end)
	return scope:New("Frame")({
		Name = sideKey,
		Position = position,
		Size = UDim2.new(0.5, -SIDE_GAP / 2 - STROKE, 0, rows.height),
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = 0.4,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			scope:New("UIStroke")({
				Thickness = scope:Computed(function(use): number
					return if use(accepted) or use(changed) then STROKE else Theme.Stroke.Thin
				end),
				Color = scope:Computed(function(use): Color3
					if use(accepted) then
						return Theme.Paper.Success
					end
					return if use(changed) then CHANGED else Theme.Paper.Border
				end),
			}),
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, rows.pad),
				PaddingLeft = UDim.new(0, 8),
				PaddingRight = UDim.new(0, 8),
			}),
			scope:New("TextLabel")({
				-- the whole row, less the state's room while there is one
				Size = scope:Computed(function(use): UDim2
					local room = if use(accepted) or use(changed) then STATE else 0
					return UDim2.new(1, -room, 0, rows.grid - 2)
				end),
				BackgroundTransparency = 1,
				Text = title,
				TextTruncate = Enum.TextTruncate.AtEnd,
				FontFace = Theme.Fonts.Display,
				TextSize = if rows == PHONE then Theme.TextSize.Body else Theme.TextSize.Large,
				TextColor3 = Theme.Paper.Heading,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			-- the side's state at the right of its name: changed offer (orange), accepted, confirmed
			scope:New("TextLabel")({
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.fromOffset(STATE, rows.grid - 4),
				-- a changed offer is a filled plate, not one more coloured word
				BackgroundColor3 = CHANGED,
				BackgroundTransparency = scope:Computed(function(use): number
					return if use(changed) and not use(accepted) then 0 else 1
				end),
				Text = scope:Computed(function(use): string
					local s = use(side)
					if s and s.confirmed then
						return Text.get(use, "trade.confirmedMark")
					elseif s and s.accepted then
						return Text.get(use, "trade.acceptedMark")
					elseif use(changed) then
						return Text.get(use, "trade.status.changed")
					end
					return ""
				end),
				TextTruncate = Enum.TextTruncate.AtEnd,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = scope:Computed(function(use): Color3
					return if use(accepted) then Theme.Paper.Success else Theme.Paper.Sunken
				end),
				TextXAlignment = scope:Computed(function(use): Enum.TextXAlignment
					return if use(accepted) then Enum.TextXAlignment.Right else Enum.TextXAlignment.Center
				end),
				[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			}),
			grid(scope, sideKey, editable, rows),
			-- what I have (the field under it holds the gold on the table), the partner's gold blinking after a change
			LeadIcon(
				scope,
				scope:New("TextLabel")({
					Position = UDim2.fromOffset(0, rows.gold),
					Size = UDim2.new(0.52, 0, 0, 24),
					BackgroundTransparency = 1,
					Text = scope:Computed(function(use): string
						if editable then
							local h = use(have)
							return Text.get(use, "trade.goldMine", {
								have = Format.number(if type(h) == "number" then h else 0),
							})
						end
						local s = use(side)
						return Text.get(use, "trade.goldTheirs", {
							gold = Format.number(if s then s.gold or 0 else 0),
						})
					end),
					TextTruncate = Enum.TextTruncate.AtEnd,
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Small,
					TextColor3 = scope:Computed(function(use): Color3
						if use(goldWas) ~= nil and math.floor(use(now) * 2) % 2 == 0 then
							return CHANGED
						end
						return Theme.Paper.Heading
					end),
					TextXAlignment = Enum.TextXAlignment.Left,
				}),
				{ Currency = "gold" }
			),
			scope:New("TextLabel")({
				Name = "Value",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, 0, 0, rows.gold),
				Size = UDim2.new(0.48, 0, 0, 24),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					return Text.get(use, "trade.value", { value = Format.number(value(use(side))) })
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Text,
				TextXAlignment = Enum.TextXAlignment.Right,
			}),
			-- mine: the gold field; the partner's: the gold before the change, on a line of its own (never cut)
			if editable
				then goldControls(scope, rows) :: any
				else scope:New("TextLabel")({
					Name = "GoldWas",
					Position = UDim2.fromOffset(0, rows.field),
					Size = UDim2.new(1, 0, 0, 24),
					BackgroundTransparency = 1,
					Visible = scope:Computed(function(use): boolean
						return use(goldWas) ~= nil
					end),
					Text = scope:Computed(function(use): string
						return Text.get(use, "trade.goldWas", { gold = Format.number(use(goldWas) or 0) })
					end),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Small,
					TextColor3 = CHANGED,
					TextXAlignment = Enum.TextXAlignment.Left,
				}),
		},
	})
end

-- One finished trade as text: "15.12 18:40 · Kasia", then what went each way.
local function historyLines(use: Fusion.Use, list: any): string
	if type(list) ~= "table" or #list == 0 then
		return Text.get(use, "trade.history.empty")
	end
	local function goods(lines: any, g: number): string
		local parts = {}
		for _, line in (if type(lines) == "table" then lines else {}) :: { any } do
			local name = ItemText.get(use, line.id, line.up)
			table.insert(parts, if (line.n or 1) > 1 then `{name} ×{line.n}` else name)
		end
		if (g or 0) > 0 then
			table.insert(parts, gold(g))
		end
		return if #parts > 0 then table.concat(parts, ", ") else Text.get(use, "trade.summary.nothing")
	end
	local out = {}
	for _, record in list do
		local when = if type(record.at) == "number" then os.date("%d.%m %H:%M", record.at) :: string else ""
		table.insert(out, `<b>{Text.get(use, "trade.history.row", { when = when, name = record.with or "?" })}</b>`)
		table.insert(out, Text.get(use, "trade.history.got", { list = goods(record.got, record.gr) }))
		table.insert(out, Text.get(use, "trade.history.gave", { list = goods(record.gave, record.gg) }))
	end
	return table.concat(out, "\n")
end

local function TradeWindow(scope: Scope): Window.Parts
	local trade = State.Value({ "trade" })
	local now = scope:Value(Workspace:GetServerTimeNow())
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function()
			now:set(Workspace:GetServerTimeNow())
		end)
	)
	local phase = scope:Computed(function(use): string
		local t = use(trade)
		return if type(t) == "table" then t.phase else "edit"
	end)
	local myAccepted = scope:Computed(function(use): boolean
		local t = use(trade)
		return type(t) == "table" and t.mine.accepted == true
	end)
	local theirsChanged = scope:Computed(function(use): boolean
		local side = sideOf(use(trade), "theirs")
		return side ~= nil and side.changed == true
	end)
	local changedText = scope:Computed(function(use): string
		local t = use(trade)
		return Text.get(use, "trade.changedBanner", { name = if type(t) == "table" then t.partner else "" })
	end)
	local historyOpen = scope:Value(false)

	local touch = Device.Touch
	local warning = scope:Computed(function(use): string
		local t = use(trade)
		if type(t) ~= "table" then
			return ""
		end
		if t.preview then
			return Text.get(use, "trade.preview")
		end
		local mine, theirs = value(t.mine), value(t.theirs)
		if #(t.theirs.items or {}) == 0 and (t.theirs.gold or 0) == 0 then
			if #(t.mine.items or {}) == 0 and (t.mine.gold or 0) == 0 then
				return "" -- nothing on the table yet: the step line says what to do
			end
			return Text.get(use, "trade.warnEmpty")
		end
		if mine > 0 and theirs < mine * 0.5 then
			return Text.get(use, "trade.warnValue")
		end
		return ""
	end)
	-- UI review 2: what to do now, one line (accept, then confirm)
	local step = scope:Computed(function(use): string
		local t = use(trade)
		local function empty(side: any): boolean
			return type(side) ~= "table" or (#(side.items or {}) == 0 and (side.gold or 0) == 0)
		end
		if use(phase) == "countdown" then
			return Text.get(use, "trade.step.check")
		elseif use(phase) == "confirm" then
			return Text.get(use, "trade.step.confirm")
		elseif use(myAccepted) then
			return Text.get(use, "trade.step.wait", { name = t.partner or "" })
		elseif empty(sideOf(t, "mine")) and empty(sideOf(t, "theirs")) then
			return Text.get(use, "trade.step.put")
		end
		return Text.get(use, "trade.step.accept")
	end)
	-- review 7: the footer ends where the sides end (the scroll keeps room for its bar only while it has one, so both
	-- are measured)
	local sidesView, footerView = ViewSize.new(scope), ViewSize.new(scope)
	local sides = scope:New("Frame")({
		Name = "Sides",
		LayoutOrder = 2,
		Size = UDim2.new(1, 0, 0, (if Fusion.peek(PhoneLayout.Compact) then PHONE else PC).height + 2 * STROKE),
		BackgroundTransparency = 1,
		[Children] = {
			sidesView.ruler,
			column(scope, "mine", Text.T(scope, "trade.you"), UDim2.fromOffset(STROKE, STROKE), true, now),
			column(
				scope,
				"theirs",
				scope:Computed(function(use): string
					local t = use(trade)
					return if type(t) == "table" then t.partner else ""
				end),
				UDim2.new(0.5, SIDE_GAP / 2, 0, STROKE),
				false,
				now
			),
		},
	})
	sidesView.watch(sides)
	local content = {
		scope:New("UIListLayout")({
			SortOrder = Enum.SortOrder.LayoutOrder,
			HorizontalAlignment = Enum.HorizontalAlignment.Center, -- a phone's window is wider than the two sides
			Padding = UDim.new(0, 6),
		}),
		-- P1: the partner changed the offer since my last acceptance. Review 8: it takes the step line's place, as high,
		-- so nothing moves under the pointer; a phone says it in the footer and in the partner's header
		scope:New("TextLabel")({
			Name = "Changed",
			LayoutOrder = 0,
			Size = UDim2.new(1, -2 * STROKE, 0, STEP),
			BackgroundColor3 = Theme.mix(Theme.Paper.Raised, CHANGED, 0.25),
			Visible = scope:Computed(function(use): boolean
				return use(theirsChanged) and not use(touch)
			end),
			Text = changedText,
			TextTruncate = Enum.TextTruncate.AtEnd,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Small,
			TextColor3 = Theme.Paper.Heading,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				scope:New("UIStroke")({
					Color = CHANGED,
					Thickness = Theme.Stroke.Normal,
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border, -- round the band, not its letters
				}),
			},
		}),
		-- the two sides with room for their frame lines all round
		sides,
		-- the step the trade is at, over the sides (a phone has it in the footer)
		scope:New("TextLabel")({
			Name = "Step",
			LayoutOrder = 0,
			Size = UDim2.new(1, 0, 0, STEP),
			Visible = scope:Computed(function(use): boolean
				return not use(touch) and not use(theirsChanged)
			end),
			BackgroundTransparency = 1,
			Text = step,
			TextTruncate = Enum.TextTruncate.AtEnd,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Body,
			TextColor3 = Theme.Paper.Heading,
			TextXAlignment = Enum.TextXAlignment.Left,
		}),
		scope:New("TextLabel")({
			Name = "Warning",
			LayoutOrder = 4,
			-- PC: one line under the sides (the longest warning is 50 characters of Small 17); on touch it stands
			-- in the footer
			Size = UDim2.new(1, 0, 0, 26),
			BackgroundTransparency = 1,
			Visible = scope:Computed(function(use): boolean
				return not use(touch) and use(warning) ~= ""
			end),
			TextWrapped = true,
			Text = warning,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Small,
			TextColor3 = Theme.Paper.Warning,
		}),
		-- P5: the last trades of this character, folded
		scope:New("Frame")({
			Name = "HistoryRow",
			LayoutOrder = 5,
			Size = UDim2.fromScale(1, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			[Children] = {
				scope:New("UIPadding")({
					PaddingLeft = UDim.new(0, EDGE),
					PaddingRight = UDim.new(0, EDGE),
				}),
				FoldRow.new(scope, {
					Name = "History",
					LayoutOrder = 5,
					Title = Text.now("trade.history"),
					Open = historyOpen,
					OnToggle = function()
						historyOpen:set(not Fusion.peek(historyOpen))
					end,
					Build = function(s: Scope): { Instance }
						local list = State.Value({ "character", "trades" })
						return {
							s:New("TextLabel")({
								Name = "Lines",
								LayoutOrder = 2,
								Size = UDim2.fromScale(1, 0),
								AutomaticSize = Enum.AutomaticSize.Y,
								BackgroundTransparency = 1,
								RichText = true,
								TextWrapped = true,
								Text = s:Computed(function(use): string
									return historyLines(use, use(list))
								end),
								FontFace = Theme.Fonts.BodyMedium,
								TextSize = Theme.TextSize.Small,
								TextColor3 = Theme.Paper.Text,
								TextXAlignment = Enum.TextXAlignment.Left,
								TextYAlignment = Enum.TextYAlignment.Top,
								[Children] = scope:New("UIPadding")({
									PaddingLeft = UDim.new(0, FoldRow.INDENT),
									PaddingRight = UDim.new(0, 8),
									PaddingBottom = UDim.new(0, FoldRow.BOTTOM),
								}),
							}),
						}
					end,
				}),
			},
		}),
	}
	-- the footer's lines beside the buttons: two of Body on PC (Small when one is long), three of Caption on a phone
	local got = scope:Computed(function(use): string
		return Text.get(use, "trade.summary.got", { got = withValue(use, sideOf(use(trade), "theirs")) })
	end)
	local gave = scope:Computed(function(use): string
		return Text.get(use, "trade.summary.gave", { gave = withValue(use, sideOf(use(trade), "mine")) })
	end)
	local size = scope:Computed(function(use): number
		if use(touch) then
			return Theme.TextSize.Caption
		end
		local longest = math.max(utf8.len(use(got)) or 0, utf8.len(use(gave)) or 0)
		return if longest > DEAL_LONG then Theme.TextSize.Small else Theme.TextSize.Body
	end)
	local function dealLine(order: number, color: Fusion.UsedAs<Color3>, shown: Fusion.StateObject<string>): Instance
		return scope:New("TextLabel")({
			Name = `Line{order}`,
			LayoutOrder = order,
			Size = scope:Computed(function(use): UDim2
				return UDim2.new(1, 0, 0, use(size) + 3)
			end),
			BackgroundTransparency = 1,
			Visible = scope:Computed(function(use): boolean
				return use(shown) ~= ""
			end),
			Text = shown,
			TextTruncate = Enum.TextTruncate.AtEnd,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = size,
			TextColor3 = color,
			TextXAlignment = Enum.TextXAlignment.Left,
		})
	end
	-- what I get and give turns brass once the countdown runs
	local dealColor = scope:Computed(function(use): Color3
		return if use(phase) == "edit" then Theme.Paper.Text else Theme.Brass.Bright
	end)
	return {
		Content = content,
		Scroll = true,
		-- the footer's row: what I get and what I give (a phone: the warning or the step too), accept, then confirm
		-- after the countdown
		Footer = {
			(function(): Instance
				local row = scope:New("Frame")({
					Name = "Row",
					Size = UDim2.fromScale(1, 1),
					BackgroundTransparency = 1,
					[Children] = {
						footerView.ruler,
						scope:New("Frame")({
							Name = "Parts",
							Position = UDim2.fromOffset(Theme.Stroke.Room + EDGE, 0),
							Size = scope:Computed(function(use): UDim2
								local all, mine = use(footerView.size), use(sidesView.size)
								local over = if all and mine then all.w - mine.w else 2 * Theme.Padding.Small
								return UDim2.new(1, -(over + 2 * EDGE), 1, 0)
							end),
							BackgroundTransparency = 1,
							[Children] = {
								scope:New("UIListLayout")({
									FillDirection = Enum.FillDirection.Horizontal,
									VerticalAlignment = Enum.VerticalAlignment.Center,
									SortOrder = Enum.SortOrder.LayoutOrder,
									Padding = UDim.new(0, QUICK_GAP),
								}),
								scope:New("Frame")({
									Name = "Deal",
									LayoutOrder = 0,
									Size = UDim2.new(1, -(ACCEPT + CONFIRM + 2 * QUICK_GAP), 1, 0),
									BackgroundTransparency = 1,
									[Children] = {
										scope:New("UIListLayout")({
											SortOrder = Enum.SortOrder.LayoutOrder,
											VerticalAlignment = Enum.VerticalAlignment.Center,
										}),
										dealLine(1, dealColor, got),
										dealLine(2, dealColor, gave),
										dealLine(
											3,
											scope:Computed(function(use): Color3
												return if use(warning) ~= "" or use(theirsChanged)
													then Theme.Paper.Warning
													else Theme.Paper.Heading
											end),
											scope:Computed(function(use): string
												if not use(touch) then
													return "" -- PC: the step and the warning stand by the sides
												end
												if use(warning) ~= "" then
													return use(warning)
												end
												return if use(theirsChanged) then use(changedText) else use(step)
											end)
										),
									},
								}),
								Button(scope, {
									LayoutOrder = 1,
									Size = UDim2.new(0, ACCEPT, 1, 0),
									Variant = scope:Computed(function(use): any
										return if use(myAccepted) then "secondary" else "primary"
									end),
									Text = scope:Computed(function(use): string
										return Text.get(
											use,
											if use(myAccepted) then "trade.unaccept" else "trade.accept"
										)
									end),
									-- nothing on the table yet: nothing to accept
									Disabled = scope:Computed(function(use): boolean
										local t = use(trade)
										if use(myAccepted) then
											return false
										end
										local function empty(side: any): boolean
											return type(side) ~= "table"
												or (#(side.items or {}) == 0 and (side.gold or 0) == 0)
										end
										return empty(sideOf(t, "mine")) and empty(sideOf(t, "theirs"))
									end),
									OnClick = function()
										task.spawn(invoke, "TradeAccept", not Fusion.peek(myAccepted))
									end,
								}),
								Button(scope, {
									LayoutOrder = 2,
									Size = UDim2.new(0, CONFIRM, 1, 0),
									Variant = "primary",
									Text = scope:Computed(function(use): string
										local t = use(trade)
										if use(phase) == "countdown" and type(t) == "table" and t.confirmAt then
											return Text.get(
												use,
												"trade.wait",
												{ n = math.max(0, math.ceil(t.confirmAt - use(now))) }
											)
										end
										return Text.get(use, "trade.confirm")
									end),
									Disabled = scope:Computed(function(use): boolean
										return use(phase) ~= "confirm"
									end),
									OnClick = function()
										task.spawn(invoke, "TradeConfirm")
									end,
								}),
							},
						}),
					},
				})
				footerView.watch(row)
				return row
			end)(),
		},
	}
end

return TradeWindow
