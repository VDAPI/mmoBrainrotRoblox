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
local Window = require(script.Parent.Parent.Components.Window)
local Types = require(ReplicatedStorage.Shared.Types)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local SLOTS = 12
local SLOT = 46
local PER_ROW = 6
-- one side: title, 2 rows of slots (34..138), the gold line (140), my gold field (164) and quick amounts (210), the
-- value line (254). UI review 2: a phone shows a whole side above the footer (PHONE): its rows closer, the value in the
-- footer's lines
type Rows = { height: number, grid: number, gold: number, field: number, quick: number, value: number? }
local COLUMN = 294
local PC: Rows = { height = COLUMN, grid = 34, gold = 140, field = 164, quick = 210, value = 254 }
local PHONE: Rows = { height = 250, grid = 26, gold = 129, field = 153, quick = 198 }
local ROW = Theme.Size.ButtonHeightSmall -- the field and the quick buttons (40; a finger on a phone)
-- a side's frame line: drawn outside the side, so the sides stand this far in from the scroll's edge, which clips
local STROKE = 3
-- the footer's buttons ("1. Akceptuj", "2. Potwierdź"); on touch what I get and give and the warning take the row's room
-- left of them
local ACCEPT, CONFIRM = 180, 200
local QUICK_GAP = 8
local WIDTH = PER_ROW * (SLOT + 6) + 10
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

-- The same with the side's worth when it holds items ("2 przedm. (wartość 1 200)"): a phone's footer.
local function withValue(use: Fusion.Use, side: any): string
	local text = offerText(use, side)
	if type(side) ~= "table" or #(side.items or {}) == 0 then
		return text
	end
	return `{text} · {Text.get(use, "trade.value", { value = Format.number(value(side)) })}`
end

-- A small tag on a slot ("NOWE", "ZDJĘTE"), a little wider than the slot when the word needs it.
local function tag(scope: Scope, key: string, color: Color3, visible: Fusion.UsedAs<boolean>): Instance
	return scope:New("TextLabel")({
		Name = "Tag",
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.new(0.5, 0, 1, 4),
		Size = UDim2.new(1, 8, 0, 17),
		BackgroundColor3 = color,
		Visible = visible,
		Text = Text.T(scope, key),
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Caption,
		TextColor3 = Theme.Iron.Text,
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
			Size = SLOT,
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
		Size = UDim2.fromOffset(PER_ROW * (SLOT + 6), SLOTS / PER_ROW * (SLOT + 6)),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIGridLayout")({
				CellSize = UDim2.fromOffset(SLOT, SLOT),
				CellPadding = UDim2.fromOffset(6, 6),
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
	local w = (WIDTH - 16 - 3 * QUICK_GAP) / 4
	for i, q in QUICK do
		table.insert(
			quick,
			Button(scope, {
				Position = UDim2.fromOffset((i - 1) * (w + QUICK_GAP), rows.quick),
				Size = UDim2.fromOffset(w, ROW),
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
			Size = UDim2.new(1, -78, 0, ROW),
			Text = field,
			MaxLength = 10,
			Placeholder = Text.T(scope, "trade.gold"),
			OnSubmit = function()
				submit()
			end,
		}),
		Button(scope, {
			Position = UDim2.new(1, -72, 0, rows.field),
			Size = UDim2.fromOffset(72, ROW),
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
		Size = UDim2.fromOffset(WIDTH, rows.height),
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = 0.4,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			scope:New("UIStroke")({
				Thickness = STROKE,
				Color = scope:Computed(function(use): Color3
					if use(accepted) then
						return Theme.Paper.Success
					end
					return if use(changed) then CHANGED else Theme.Paper.Border
				end),
			}),
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, if rows.value then 8 else 4),
				PaddingLeft = UDim.new(0, 8),
				PaddingRight = UDim.new(0, 8),
			}),
			scope:New("TextLabel")({
				Size = UDim2.new(0.6, 0, 0, rows.grid - 2),
				BackgroundTransparency = 1,
				Text = title,
				TextTruncate = Enum.TextTruncate.AtEnd,
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Large,
				TextColor3 = Theme.Paper.Heading,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			-- the side's state at the right of its name: changed offer (orange), accepted, confirmed
			scope:New("TextLabel")({
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.new(0.4, 0, 0, rows.grid - 2),
				BackgroundTransparency = 1,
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
					return if use(accepted) then Theme.Paper.Success else CHANGED
				end),
				TextXAlignment = Enum.TextXAlignment.Right,
			}),
			grid(scope, sideKey, editable, rows),
			-- the gold on the table (the server's); mine with what I have, the partner's blinking after a change
			LeadIcon(
				scope,
				scope:New("TextLabel")({
					Position = UDim2.fromOffset(0, rows.gold),
					Size = UDim2.new(1, 0, 0, 24),
					BackgroundTransparency = 1,
					Text = scope:Computed(function(use): string
						local s = use(side)
						local onTable = if s then s.gold or 0 else 0
						if editable then
							local h = use(have)
							return Text.get(use, "trade.goldMine", {
								gold = Format.number(onTable),
								have = Format.number(if type(h) == "number" then h else 0),
							})
						end
						local line = Text.get(use, "trade.goldTheirs", { gold = Format.number(onTable) })
						local was = use(goldWas)
						return if was
							then `{line}  {Text.get(use, "trade.goldWas", { gold = Format.number(was) })}`
							else line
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
			if editable then goldControls(scope, rows) :: any else nil :: any,
			scope:New("TextLabel")({
				Visible = rows.value ~= nil,
				Position = UDim2.fromOffset(0, rows.value or 0),
				Size = UDim2.new(1, 0, 0, 24),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					return Text.get(use, "trade.value", { value = Format.number(value(use(side))) })
				end),
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Text,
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
			return Text.get(use, "trade.warnEmpty")
		end
		if mine > 0 and theirs < mine * 0.5 then
			return Text.get(use, "trade.warnValue")
		end
		return ""
	end)
	local content = {
		scope:New("UIListLayout")({
			SortOrder = Enum.SortOrder.LayoutOrder,
			HorizontalAlignment = Enum.HorizontalAlignment.Center, -- a phone's window is wider than the two sides
			Padding = UDim.new(0, 6),
		}),
		-- P1: the partner changed the offer since my last acceptance
		scope:New("TextLabel")({
			Name = "Changed",
			LayoutOrder = 1,
			Size = UDim2.new(1, -2 * STROKE, 0, 34),
			BackgroundColor3 = Theme.mix(Theme.Paper.Raised, CHANGED, 0.25),
			Visible = theirsChanged,
			Text = scope:Computed(function(use): string
				local t = use(trade)
				return Text.get(use, "trade.changedBanner", { name = if type(t) == "table" then t.partner else "" })
			end),
			TextTruncate = Enum.TextTruncate.AtEnd,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Small,
			TextColor3 = Theme.Paper.Heading,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				scope:New("UIStroke")({ Color = CHANGED, Thickness = Theme.Stroke.Normal }),
			},
		}),
		-- the two sides with room for their frame lines all round
		scope:New("Frame")({
			Name = "Sides",
			LayoutOrder = 2,
			Size = UDim2.fromOffset(
				2 * WIDTH + 24 + 2 * STROKE,
				(if Fusion.peek(PhoneLayout.Compact) then PHONE else PC).height + 2 * STROKE
			),
			BackgroundTransparency = 1,
			[Children] = {
				column(scope, "mine", Text.T(scope, "trade.you"), UDim2.fromOffset(STROKE, STROKE), true, now),
				column(
					scope,
					"theirs",
					scope:Computed(function(use): string
						local t = use(trade)
						return if type(t) == "table" then t.partner else ""
					end),
					UDim2.fromOffset(STROKE + WIDTH + 24, STROKE),
					false,
					now
				),
			},
		}),
		-- P1: what I get and what I give, in one line (brass once the countdown runs)
		scope:New("TextLabel")({
			Name = "Summary",
			LayoutOrder = 3,
			Size = UDim2.new(1, -2 * STROKE, 0, 30),
			Visible = scope:Computed(function(use): boolean
				return not use(touch) -- UI review 2: a phone has it in the footer, it was below the fold
			end),
			BackgroundColor3 = Theme.Paper.Raised,
			BackgroundTransparency = scope:Computed(function(use): number
				return if use(phase) == "edit" then 1 else 0.2
			end),
			Text = scope:Computed(function(use): string
				local t = use(trade)
				return Text.get(use, "trade.summary", {
					got = offerText(use, sideOf(t, "theirs")),
					gave = offerText(use, sideOf(t, "mine")),
				})
			end),
			TextTruncate = Enum.TextTruncate.AtEnd,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Small,
			TextColor3 = scope:Computed(function(use): Color3
				return if use(phase) == "edit" then Theme.Paper.Text else Theme.Brass.Bright
			end),
			TextXAlignment = Enum.TextXAlignment.Left,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				scope:New("UIPadding")({ PaddingLeft = UDim.new(0, 8) }),
			},
		}),
		scope:New("TextLabel")({
			Name = "Warning",
			LayoutOrder = 4,
			-- PC: one line under the summary (the longest warning is 50 characters of Small 17); on touch it stands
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
	}
	local function dealLine(order: number, color: Color3, text: (use: Fusion.Use) -> string): Instance
		local shown = scope:Computed(text)
		return scope:New("TextLabel")({
			Name = `Line{order}`,
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, Theme.TextSize.Caption + 3),
			BackgroundTransparency = 1,
			Visible = scope:Computed(function(use): boolean
				return use(shown) ~= ""
			end),
			Text = shown,
			TextTruncate = Enum.TextTruncate.AtEnd,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Caption,
			TextColor3 = color,
			TextXAlignment = Enum.TextXAlignment.Left,
		})
	end
	return {
		Content = content,
		Scroll = true,
		-- the footer's row: on touch what I get, what I give and the value warning (a line each), accept, then confirm
		-- after the countdown
		Footer = {
			scope:New("Frame")({
				Name = "Deal",
				LayoutOrder = 0,
				Size = UDim2.new(1, -(ACCEPT + CONFIRM + 2 * Theme.Padding.Small), 1, 0),
				BackgroundTransparency = 1,
				Visible = touch,
				[Children] = {
					scope:New("UIListLayout")({
						SortOrder = Enum.SortOrder.LayoutOrder,
						VerticalAlignment = Enum.VerticalAlignment.Center,
					}),
					dealLine(1, Theme.Paper.Text, function(use)
						return Text.get(
							use,
							"trade.summary.got",
							{ got = withValue(use, sideOf(use(trade), "theirs")) }
						)
					end),
					dealLine(2, Theme.Paper.Text, function(use)
						return Text.get(
							use,
							"trade.summary.gave",
							{ gave = withValue(use, sideOf(use(trade), "mine")) }
						)
					end),
					dealLine(3, Theme.Paper.Warning, function(use)
						return use(warning)
					end),
				},
			}),
			Button(scope, {
				LayoutOrder = 1,
				Size = UDim2.new(0, ACCEPT, 1, 0),
				Variant = scope:Computed(function(use): any
					return if use(myAccepted) then "secondary" else "primary"
				end),
				Text = scope:Computed(function(use): string
					return Text.get(use, if use(myAccepted) then "trade.unaccept" else "trade.accept")
				end),
				-- nothing on the table yet: nothing to accept
				Disabled = scope:Computed(function(use): boolean
					local t = use(trade)
					if use(myAccepted) then
						return false
					end
					local function empty(side: any): boolean
						return type(side) ~= "table" or (#(side.items or {}) == 0 and (side.gold or 0) == 0)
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
						return Text.get(use, "trade.wait", { n = math.max(0, math.ceil(t.confirmAt - use(now))) })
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
	}
end

return TradeWindow
