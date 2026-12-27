--!strict
-- Guild window, "Bank" tab (S159g, Logic/GuildBank): the guild coffer (gold) and the guild stash (items) next to the
-- backpack. Items are dragged between them ("inv:N" <-> "gv:N", ItemController); a double click on a stash item takes
-- it (PC); on touch a second tap opens Take / Put in (ItemController, DragDrop.VaultHandler).
-- 2026-12-15 (audyt-spolecznosc, skarbiec P1-P9 + okno gildii P5):
--   * the goal card on top: what the coffer saves for (a guild skill level or a feast, Logic/GuildBank.goalOf), a bar
--     of the coffer against its price; a rank with the "upgrade" right changes it (the "goal" view);
--   * put in and take out are two rows, each with its own field (Enter acts only in its own field), quick +1k / +10k /
--     +100k, and a second press to confirm putting in more than half of the character's gold;
--   * the patrons of the week (cosmetic title, no guild EXP) and the last three bank lines; the whole bank ledger with
--     this week's moves per member is the "ledger" view (GuildLedger, on request);
--   * a phone (PhoneLayout.Compact): the gold in one line ("◉ coffer [field] [Put in] [Take]", Enter does nothing
--     there: one field for two actions) and a Stash | Backpack switch instead of two halves.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Bar = require(script.Parent.Parent.Parent.Components.Bar)
local Button = require(script.Parent.Parent.Parent.Components.Button)
local Common = require(script.Parent.Common)
local DragDrop = require(script.Parent.Parent.Parent.DragDrop)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Guild = require(ReplicatedStorage.Shared.Logic.Guild)
local GuildBank = require(ReplicatedStorage.Shared.Logic.GuildBank)
local GuildProgressData = require(ReplicatedStorage.Shared.Data.GuildProgress)
local GuildSkills = require(ReplicatedStorage.Shared.Data.GuildSkills)
local InfoLine = require(script.Parent.Parent.Parent.Components.InfoLine)
local InfoTip = require(script.Parent.Parent.Parent.Components.InfoTip)
local Inventory = require(ReplicatedStorage.Shared.Logic.Inventory)
local ItemSlot = require(script.Parent.Parent.Parent.Components.ItemSlot)
local ItemText = require(script.Parent.Parent.Parent.ItemText)
local LeadIcon = require(script.Parent.Parent.Parent.Components.LeadIcon)
local NetCall = require(script.Parent.Parent.Parent.NetCall)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local TextInput = require(script.Parent.Parent.Parent.Components.TextInput)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Parent.Components.Toast)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

local Rules = GuildProgressData.Rules

local SLOT = 52
local ROW = 46 -- an amount row (fields and buttons, >= MinTouch)
local GAP = 6
local GOAL_H = 76 -- the goal card
local LINE = 22 -- a small text line (patrons, the last bank lines)
local TAIL = 3 -- the last bank lines on the main view (Runtime.ledgerTail sends as many)
local TOP_PC = GOAL_H + 2 * ROW + 30 + TAIL * LINE + 6 * GAP -- the coffer part above the two grids
local TOP_PHONE = ROW + LINE + 40 + 3 * GAP -- the gold line, the goal line, the Stash | Backpack switch
local QUICK = { 1000, 10000, 100000 } -- quick amounts (added to the field)
local CONFIRM_SHARE = 0.5 -- putting in more than this share of the character's gold asks a second press
local CONFIRM_SECONDS = 4

-- One grid of item slots; each slot listens to its own state key (`basePath` + index).
local function grid(scope: Scope, prefix: string, count: Fusion.UsedAs<number>, basePath: { string }): Instance
	local slots = scope:Computed(function(use, s: Scope): { Instance }
		local list = {}
		for index = 1, use(count) do
			local path = table.clone(basePath)
			table.insert(path, tostring(index))
			table.insert(
				list,
				ItemSlot(s, {
					SlotId = `{prefix}:{index}`,
					Size = SLOT,
					LayoutOrder = index,
					Item = State.Value(path),
				})
			)
		end
		return list
	end)
	return scope:New("ScrollingFrame")({
		Position = UDim2.fromOffset(0, 34),
		Size = UDim2.new(1, 0, 1, -34),
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 6,
		ScrollBarImageColor3 = Theme.Brass.Frame,
		[Children] = {
			scope:New("UIGridLayout")({
				CellSize = UDim2.fromOffset(SLOT, SLOT),
				CellPadding = UDim2.fromOffset(4, 4),
				SortOrder = Enum.SortOrder.LayoutOrder,
			}),
			scope:New("UIPadding")({ PaddingRight = UDim.new(0, 10), PaddingTop = UDim.new(0, 2) }),
			slots :: any,
		},
	})
end

local function label(scope: Scope, props: { [string]: any }): Instance
	local base: { [string]: any } = {
		BackgroundTransparency = 1,
		FontFace = Theme.Fonts.Body,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Paper.TextMuted,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextTruncate = Enum.TextTruncate.AtEnd,
	}
	for key, value in props do
		base[key] = value
	end
	return scope:New("TextLabel")(base)
end

local function title(scope: Scope, text: Fusion.UsedAs<string>, size: UDim2?): Instance
	return label(scope, {
		Size = size or UDim2.new(1, 0, 0, 30),
		Text = text,
		FontFace = Theme.Fonts.Display,
		TextSize = Theme.TextSize.Body,
		TextColor3 = Theme.Paper.Heading,
	})
end

-- The display name of a goal (skill name + level, or the feast's name).
local function goalName(use: Fusion.Use, kind: string, id: string, level: number?): string
	if kind == "feast" then
		local def = GuildSkills.feastById[id]
		return if def then Text.get(use, def.nameKey) else id
	end
	local def = GuildSkills.get(id)
	local name = if def then Text.get(use, def.nameKey) else id
	return if level then `{name} {level}` else name
end

-- One localized line of the bank ledger (Logic/Guild.LogEntry, kinds of Guild.addLedger); red for a big withdrawal.
local function ledgerLine(use: Fusion.Use, entry: any): string
	local args: { [string]: any } = { name = entry.n or "?", amount = Format.number(tonumber(entry.a) or 0) }
	if entry.k == "put" or entry.k == "take" then
		local colour = Theme.hex(ItemText.rarityName(entry.r or 1, "paper"))
		local count = if (tonumber(entry.a) or 1) > 1 then ` ×{entry.a}` else ""
		args.item = `<font color="{colour}">{ItemText.get(use, entry.i or "")}</font>{count}`
	elseif entry.k == "spend" then
		local x = tostring(entry.x or "")
		args.what = goalName(use, if GuildSkills.feastById[x] then "feast" else "skill", x, nil)
	end
	local text = Text.get(use, `guild.ledger.{entry.k}`, args)
	if entry.w then
		text = `<font color="{Theme.hex(Theme.Paper.Danger)}">{text}</font>`
	end
	return `<font color="{Theme.hex(Theme.Paper.TextMuted)}">{Common.stamp(tonumber(entry.t) or 0)}</font>  {text}`
end

local function richLine(scope: Scope, order: number, text: Fusion.UsedAs<string>): Instance
	return label(scope, {
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, LINE),
		RichText = true,
		Text = text,
		TextColor3 = Theme.Paper.Text,
	})
end

local function Bank(scope: Scope): Instance
	local guild = State.Value({ "guild" })
	local inventory = State.Value({ "character", "inventory" })
	local backpack = State.Value({ "character", "equipment", "backpack" })
	local pockets = State.Value({ "passes", "pockets" })
	local compact = PhoneLayout.Compact

	local view = scope:Value("main") -- "main" | "ledger" | "goal"
	local half = scope:Value("stash") -- phone: "stash" | "backpack"
	local putText = scope:Value("")
	local takeText = scope:Value("")
	local confirmAt = scope:Value(0) -- os.clock() of the first press of a big deposit (0 = none)

	-- Touch (P8): a second tap on a backpack item while the stash is open offers "Put in the stash".
	local function putFrom(index: number)
		task.spawn(Common.invoke, "GuildPutItem", index, nil)
	end
	DragDrop.VaultHandler = putFrom
	table.insert(scope, function()
		if DragDrop.VaultHandler == putFrom then
			DragDrop.VaultHandler = nil
		end
	end)

	local capacity = scope:Computed(function(use): number
		local item = use(backpack)
		local cap = Inventory.capacityOf(if item then item.id else nil, use(pockets) == true)
		return math.max(cap, Inventory.lastIndex(use(inventory) or {}))
	end)
	-- a stash that shrank never hides items: the slots above the size stay visible until emptied
	local vaultCount = scope:Computed(function(use): number
		local g = use(guild)
		if type(g) ~= "table" then
			return 0
		end
		local last = 0
		for key in g.vault or {} do
			last = math.max(last, tonumber(key) or 0)
		end
		return math.max(g.vaultSize or 0, last)
	end)
	local function field(name: string): Fusion.Computed<any>
		return scope:Computed(function(use): any
			local g = use(guild)
			return if type(g) == "table" then g[name] else nil
		end)
	end
	local treasury = scope:Computed(function(use): number
		return tonumber(use(field("treasury"))) or 0
	end)
	local canWithdraw = scope:Computed(function(use): boolean
		local g = use(guild)
		return type(g) == "table" and Guild.can(g.myRank, "withdrawGold", g)
	end)
	local canSpend = scope:Computed(function(use): boolean
		local g = use(guild)
		return type(g) == "table" and Guild.can(g.myRank, "upgrade", g)
	end)
	local graceHours = scope:Computed(function(use): number
		return math.ceil((tonumber(use(field("graceLeft"))) or 0) / 3600)
	end)

	local function parsed(value: Fusion.Value<string>): number?
		local n = tonumber(Fusion.peek(value))
		if not n or n < 1 or n ~= math.floor(n) then
			Sounds.play("error")
			Toast.push(Text.now("guild.error.amount"), "error")
			return nil
		end
		return n
	end

	local function deposit(value: Fusion.Value<string>)
		local n = parsed(value)
		if not n then
			return
		end
		local mine = State.Get({ "character", "gold" }) or 0
		local now = os.clock()
		if n > CONFIRM_SHARE * mine and now - Fusion.peek(confirmAt) > CONFIRM_SECONDS then
			-- P1: more than half of the character's gold asks a second press
			confirmAt:set(now)
			Sounds.play("click")
			task.delay(CONFIRM_SECONDS, function()
				if Fusion.peek(confirmAt) == now then
					confirmAt:set(0)
				end
			end)
			return
		end
		confirmAt:set(0)
		task.spawn(function()
			if Common.invoke("GuildDeposit", n) then
				Sounds.play("buy")
				Toast.push(Text.now("guild.deposited", { amount = Format.number(n) }), "success")
				value:set("")
			end
		end)
	end

	local function withdraw(value: Fusion.Value<string>)
		local n = parsed(value)
		if not n then
			return
		end
		task.spawn(function()
			if Common.invoke("GuildWithdraw", n) then
				Sounds.play("buy")
				Toast.push(Text.now("guild.withdrawn", { amount = Format.number(n) }), "success")
				value:set("")
			end
		end)
	end

	local confirming = scope:Computed(function(use): boolean
		return use(confirmAt) > 0
	end)
	local depositLabel = scope:Computed(function(use): string
		return Text.get(use, if use(confirming) then "guild.bank.confirm" else "guild.deposit")
	end)
	local withdrawHint = scope:Computed(function(use): string
		local left = tonumber(use(field("goldLeft"))) or 0
		if left == -1 then
			return Text.get(use, "guild.bank.withdraw.free")
		end
		return Text.get(use, "guild.bank.withdraw.today", { gold = Format.number(left) })
	end)
	-- why taking gold is closed (empty = open)
	local withdrawBlock = scope:Computed(function(use): string
		if not use(canWithdraw) then
			return Text.get(use, "guild.bank.noGold")
		elseif use(graceHours) > 0 then
			return Text.get(use, "guild.bank.grace", { h = use(graceHours) })
		end
		return ""
	end)
	-- a new edit of the put-in field drops a pending confirmation
	scope:Observer(putText):onChange(function()
		confirmAt:set(0)
	end)

	-- Goal (P2) ------------------------------------------------------------------------------------------------------

	local goal = field("bankGoal")
	local goalTitle = scope:Computed(function(use): string
		local g = use(goal)
		if type(g) ~= "table" then
			return Text.get(use, "guild.bank.goal.none")
		end
		local name = goalName(use, g.kind, g.id, g.level)
		if g.locked then
			local def = if g.kind == "feast" then GuildSkills.feastById[g.id] else nil
			local at = if def then def.guildLevel else Guild.skillUnlock(g.level or 1)
			name = `{name} ({Text.get(use, "guild.bank.goal.lockedAt", { level = at })})`
		end
		return Text.get(use, "guild.bank.goal", { goal = name })
	end)
	local goalCost = scope:Computed(function(use): number
		local g = use(goal)
		return if type(g) == "table" then g.cost else 0
	end)
	local goalNeed = scope:Computed(function(use): string
		local cost = use(goalCost)
		if cost <= 0 then
			return ""
		end
		local missing = cost - use(treasury)
		if missing <= 0 then
			return Text.get(use, "guild.bank.goal.ready")
		end
		return Text.get(use, "guild.bank.goal.need", { gold = Format.number(missing) })
	end)
	local coffer = scope:Computed(function(use): string
		local cost = use(goalCost)
		local have = Text.get(use, "guild.bank.treasury", { gold = Format.number(use(treasury)) })
		return if cost > 0 then `{have} / {Format.number(cost)}` else have
	end)

	local function goalCard(s: Scope, order: number): Instance
		return s:New("Frame")({
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, GOAL_H),
			BackgroundColor3 = Theme.Paper.Sunken,
			[Children] = {
				s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				s:New("UIPadding")({
					PaddingLeft = UDim.new(0, 10),
					PaddingRight = UDim.new(0, 10),
					PaddingTop = UDim.new(0, 4),
				}),
				title(s, goalTitle, UDim2.new(1, -170, 0, 28)),
				InfoTip.new(s, {
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.new(1, -140, 0, 4),
					Text = Text.T(s, "guild.bank.goal.info"),
				}),
				Button(s, {
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.fromScale(1, 0),
					Size = UDim2.fromOffset(130, Theme.Size.MinTouch),
					TextSize = Theme.TextSize.Small,
					Text = Text.T(s, "guild.bank.goal.change"),
					Visible = canSpend,
					OnClick = function()
						view:set("goal")
					end,
				}),
				Bar(s, {
					Position = UDim2.fromOffset(0, 32),
					Size = UDim2.new(1, 0, 0, 12),
					Value = s:Computed(function(use): number
						return math.min(use(treasury), math.max(1, use(goalCost)))
					end),
					Max = s:Computed(function(use): number
						return math.max(1, use(goalCost))
					end),
					Color = Theme.Brass.Bright,
				}),
				label(s, {
					Position = UDim2.fromOffset(0, 48),
					Size = UDim2.new(0.6, 0, 0, LINE),
					Text = coffer,
					TextColor3 = Theme.Paper.Text,
				}),
				label(s, {
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.new(1, 0, 0, 48),
					Size = UDim2.new(0.4, 0, 0, LINE),
					Text = goalNeed,
					TextXAlignment = Enum.TextXAlignment.Right,
				}),
			},
		})
	end

	-- Amount rows (P1) -----------------------------------------------------------------------------------------------

	local function depositRow(s: Scope, order: number): Instance
		local quick = {}
		local right = 140
		for i = #QUICK, 1, -1 do
			local amount = QUICK[i]
			local width = if amount >= 100000 then 76 else 64
			table.insert(
				quick,
				Button(s, {
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.new(1, -(right + GAP), 0, 0),
					Size = UDim2.fromOffset(width, ROW),
					TextSize = Theme.TextSize.Small,
					Text = `+{Format.short(amount)}`,
					OnClick = function()
						local current = tonumber(Fusion.peek(putText)) or 0
						putText:set(tostring(math.floor(current) + amount))
					end,
				})
			)
			right += width + GAP
		end
		return s:New("Frame")({
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, ROW),
			BackgroundTransparency = 1,
			[Children] = {
				TextInput(s, {
					Size = UDim2.new(1, -(right + GAP), 0, ROW),
					Text = putText,
					MaxLength = 10,
					ErrorLine = false,
					Placeholder = Text.T(s, "guild.deposit.placeholder"),
					OnSubmit = function()
						deposit(putText) -- P1: Enter puts in only from its own field
					end,
				}),
				quick :: any,
				Button(s, {
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.fromScale(1, 0),
					Size = UDim2.fromOffset(140, ROW),
					Variant = s:Computed(function(use): any
						return if use(confirming) then "danger" else "primary"
					end),
					Text = depositLabel,
					OnClick = function()
						deposit(putText)
					end,
				}),
			},
		})
	end

	local function withdrawRow(s: Scope, order: number): Instance
		local open = s:Computed(function(use): boolean
			return use(withdrawBlock) == ""
		end)
		return s:New("Frame")({
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, ROW),
			BackgroundTransparency = 1,
			[Children] = {
				s:New("Frame")({
					Size = UDim2.fromScale(1, 1),
					BackgroundTransparency = 1,
					Visible = open,
					[Children] = {
						TextInput(s, {
							Size = UDim2.new(1, -(140 + GAP), 0, ROW),
							Text = takeText,
							MaxLength = 10,
							ErrorLine = false,
							Placeholder = withdrawHint,
							OnSubmit = function()
								withdraw(takeText) -- P1: Enter takes out only from its own field
							end,
						}),
						Button(s, {
							AnchorPoint = Vector2.new(1, 0),
							Position = UDim2.fromScale(1, 0),
							Size = UDim2.fromOffset(140, ROW),
							Text = Text.T(s, "guild.withdraw"),
							OnClick = function()
								withdraw(takeText)
							end,
						}),
					},
				}),
				label(s, {
					Size = UDim2.fromScale(1, 1),
					Visible = s:Computed(function(use): boolean
						return not use(open)
					end),
					Text = withdrawBlock,
				}),
			},
		})
	end

	-- Phone: the coffer, one field and both buttons in one line (Enter does nothing: one field, two actions).
	local function goldLine(s: Scope, order: number): Instance
		return s:New("Frame")({
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, ROW),
			BackgroundTransparency = 1,
			[Children] = {
				LeadIcon(
					s,
					label(s, {
						Size = UDim2.new(0, 150, 1, 0),
						Text = s:Computed(function(use): string
							return Format.number(use(treasury))
						end),
						FontFace = Theme.Fonts.Display,
						TextSize = Theme.TextSize.Body,
						TextColor3 = Theme.Paper.Heading,
					}),
					{ Currency = "gold" }
				),
				TextInput(s, {
					Position = UDim2.fromOffset(156, 0),
					Size = UDim2.new(1, -(156 + 2 * (120 + GAP)), 0, ROW),
					Text = putText,
					MaxLength = 10,
					ErrorLine = false,
					Placeholder = Text.T(s, "guild.deposit.placeholder"),
				}),
				Button(s, {
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.new(1, -(120 + GAP), 0, 0),
					Size = UDim2.fromOffset(120, ROW),
					Variant = s:Computed(function(use): any
						return if use(confirming) then "danger" else "primary"
					end),
					Text = depositLabel,
					OnClick = function()
						deposit(putText)
					end,
				}),
				Button(s, {
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.fromScale(1, 0),
					Size = UDim2.fromOffset(120, ROW),
					Text = Text.T(s, "guild.withdraw"),
					Disabled = s:Computed(function(use): boolean
						return use(withdrawBlock) ~= ""
					end),
					OnClick = function()
						withdraw(putText)
					end,
				}),
			},
		})
	end

	-- Patrons (P4) and the last bank lines (P9) ----------------------------------------------------------------------

	local patronsText = scope:Computed(function(use): string
		local podium = use(field("podium"))
		if type(podium) ~= "table" or #podium == 0 then
			return Text.get(use, "guild.bank.patrons.none")
		end
		local parts = {}
		for i, place in podium do
			table.insert(parts, `{i}. {place.name} {Format.number(place.score)}`)
		end
		return Text.get(use, "guild.bank.patrons", { list = table.concat(parts, "  ·  ") })
	end)

	local function ledgerButton(s: Scope, position: UDim2): Instance
		return Button(s, {
			AnchorPoint = Vector2.new(1, 0),
			Position = position,
			Size = UDim2.fromOffset(180, Theme.Size.MinTouch),
			TextSize = Theme.TextSize.Small,
			Text = Text.T(s, "guild.bank.ledger.open"),
			OnClick = function()
				view:set("ledger")
			end,
		})
	end

	local function patronsLine(s: Scope, order: number, withLink: boolean): Instance
		return s:New("Frame")({
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
			BackgroundTransparency = 1,
			[Children] = {
				InfoLine.new(s, {
					Size = UDim2.new(1, if withLink then -190 else 0, 0, Theme.Size.MinTouch),
					Text = patronsText,
					Info = Text.T(s, "guild.bank.patrons.info"),
					Color = Theme.Paper.Text,
				}),
				(if withLink then ledgerButton(s, UDim2.fromScale(1, 0)) else nil) :: any,
			} :: any,
		})
	end

	local tailRows = scope:Computed(function(use, s: Scope): { Instance }
		local tail = use(field("ledgerTail"))
		local list = {}
		if type(tail) == "table" then
			for i = #tail, 1, -1 do
				local entry = tail[i]
				table.insert(list, richLine(s, 10 + #tail - i, ledgerLine(use, entry)))
			end
		end
		return list
	end)

	-- Grids ----------------------------------------------------------------------------------------------------------

	local stashTitle = scope:Computed(function(use): string
		local g = use(guild)
		if type(g) ~= "table" then
			return ""
		end
		local vault = Text.get(use, "guild.bank.vault", { used = GuildBank.count(g), size = g.vaultSize or 0 })
		local items = if not Guild.can(g.myRank, "takeItem", g)
			then Text.get(use, "guild.bank.noItems")
			elseif g.itemsLeft == -1 then Text.get(use, "guild.bank.itemsFree")
			else Text.get(use, "guild.bank.itemsLeft", { n = g.itemsLeft or 0 })
		return `{vault}  ·  {items}`
	end)

	local function stashPanel(s: Scope): { any }
		return {
			title(s, stashTitle, UDim2.new(1, -30, 0, 30)),
			InfoTip.new(s, {
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, -4, 0, 5),
				Text = Text.T(s, "guild.bank.hint", { unit = Rules.stackUnit }),
			}),
			grid(s, "gv", vaultCount, { "guild", "vault" }),
		}
	end

	local function backpackPanel(s: Scope): { any }
		return {
			title(s, Text.T(s, "deposit.inventory")),
			grid(s, "inv", capacity, { "character", "inventory" }),
		}
	end

	local function segment(s: Scope, id: string, key: string, x: UDim): Instance
		return Button(s, {
			Position = UDim2.new(x, UDim.new(0, 0)),
			Size = UDim2.fromOffset(150, Theme.Size.MinTouch),
			TextSize = Theme.TextSize.Small,
			Variant = s:Computed(function(use): any
				return if use(half) == id then "primary" else "secondary"
			end),
			Text = Text.T(s, key),
			OnClick = function()
				half:set(id)
			end,
		})
	end

	local function mainView(s: Scope): Instance
		local phone = Fusion.peek(compact)
		if phone then
			local top = TOP_PHONE
			return s:New("Frame")({
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				[Children] = {
					s:New("Frame")({
						Size = UDim2.new(1, 0, 0, top),
						BackgroundTransparency = 1,
						[Children] = {
							Common.list(s, GAP),
							goldLine(s, 1),
							s:New("Frame")({
								LayoutOrder = 2,
								Size = UDim2.new(1, 0, 0, LINE),
								BackgroundTransparency = 1,
								[Children] = {
									label(s, {
										Size = UDim2.new(1, -30, 1, 0),
										Text = s:Computed(function(use): string
											local need = use(goalNeed)
											return if need == "" then use(goalTitle) else `{use(goalTitle)}  ·  {need}`
										end),
										TextColor3 = Theme.Paper.Text,
									}),
									InfoTip.new(s, {
										AnchorPoint = Vector2.new(1, 0.5),
										Position = UDim2.fromScale(1, 0.5),
										Text = Text.T(s, "guild.bank.goal.info"),
									}),
								},
							}),
							s:New("Frame")({
								LayoutOrder = 3,
								Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
								BackgroundTransparency = 1,
								[Children] = {
									segment(s, "stash", "guild.bank.tab.stash", UDim.new(0, 0)),
									segment(s, "backpack", "deposit.inventory", UDim.new(0, 156)),
									ledgerButton(s, UDim2.fromScale(1, 0)),
								},
							}),
						},
					}),
					s:New("Frame")({
						Position = UDim2.fromOffset(0, top),
						Size = UDim2.new(1, 0, 1, -top),
						BackgroundTransparency = 1,
						[Children] = s:Computed(function(use, inner: Scope): { any }
							return if use(half) == "stash" then stashPanel(inner) else backpackPanel(inner)
						end) :: any,
					}),
				},
			})
		end
		local top = TOP_PC
		return s:New("Frame")({
			Size = UDim2.fromScale(1, 1),
			BackgroundTransparency = 1,
			[Children] = {
				s:New("Frame")({
					Size = UDim2.new(1, 0, 0, top),
					BackgroundTransparency = 1,
					[Children] = {
						Common.list(s, GAP),
						goalCard(s, 1),
						depositRow(s, 2),
						withdrawRow(s, 3),
						patronsLine(s, 4, true),
						tailRows :: any,
					},
				}),
				s:New("Frame")({
					Position = UDim2.fromOffset(0, top),
					Size = UDim2.new(0.5, -8, 1, -top),
					BackgroundTransparency = 1,
					[Children] = backpackPanel(s),
				}),
				s:New("Frame")({
					Position = UDim2.new(0.5, 8, 0, top),
					Size = UDim2.new(0.5, -8, 1, -top),
					BackgroundTransparency = 1,
					[Children] = stashPanel(s),
				}),
			},
		})
	end

	-- The ledger view (P3) -------------------------------------------------------------------------------------------

	local ledger = scope:Value(nil :: any)
	local only = scope:Value(nil :: string?) -- a member's name: only their lines
	local function fetchLedger()
		task.spawn(function()
			local ok, data = NetCall.invokeExtra("GuildLedger")
			if ok and type(data) == "table" then
				ledger:set(data)
			end
		end)
	end
	-- the newest line of the tail changed while the ledger is open: read it again
	local newest = scope:Computed(function(use): number
		local tail = use(field("ledgerTail"))
		local last = type(tail) == "table" and tail[#tail]
		return if type(last) == "table" then tonumber(last.t) or 0 else 0
	end)
	scope:Observer(newest):onChange(function()
		if Fusion.peek(view) == "ledger" then
			fetchLedger()
		end
	end)

	local function backRow(s: Scope, order: number, text: Fusion.UsedAs<string>, info: Fusion.UsedAs<string>?): Instance
		return s:New("Frame")({
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
			BackgroundTransparency = 1,
			[Children] = {
				Button(s, {
					Size = UDim2.fromOffset(150, Theme.Size.MinTouch),
					TextSize = Theme.TextSize.Small,
					Text = Text.T(s, "guild.bank.back"),
					OnClick = function()
						view:set("main")
					end,
				}),
				label(s, {
					Position = UDim2.fromOffset(162, 0),
					Size = UDim2.new(1, -200, 0, Theme.Size.MinTouch),
					Text = text,
					FontFace = Theme.Fonts.Display,
					TextSize = Theme.TextSize.Body,
					TextColor3 = Theme.Paper.Heading,
				}),
				(if info
					then InfoTip.new(s, {
						AnchorPoint = Vector2.new(1, 0.5),
						Position = UDim2.fromScale(1, 0.5),
						Text = info,
					})
					else nil) :: any,
			} :: any,
		})
	end

	local function ledgerView(s: Scope): Instance
		fetchLedger()
		local rows = s:Computed(function(use, inner: Scope): { Instance }
			local data = use(ledger)
			local filter = use(only)
			local list: { Instance } = {}
			local order = 0
			local function add(child: Instance)
				order += 1
				(child :: any).LayoutOrder = order
				table.insert(list, child)
			end
			if use(compact) then
				add(InfoLine.new(inner, {
					Text = patronsText,
					Info = Text.T(inner, "guild.bank.patrons.info"),
					Color = Theme.Paper.Text,
				}))
			end
			if type(data) ~= "table" then
				return list
			end
			add(title(inner, Text.get(use, "guild.bank.ledger.week")))
			for _, row in data.summary or {} do
				local name = row.name
				add(inner:New("TextButton")({
					Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
					BackgroundColor3 = if filter == name then Theme.Paper.Selected else Theme.Paper.Raised,
					AutoButtonColor = true,
					Text = Text.get(use, "guild.bank.ledger.row", {
						name = name,
						gi = Format.number(row.gi or 0),
						go = Format.number(row.go or 0),
						pn = row.pn or 0,
						tn = row.tn or 0,
					}),
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.Text,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextTruncate = Enum.TextTruncate.AtEnd,
					[Children] = {
						inner:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						inner:New("UIPadding")({ PaddingLeft = UDim.new(0, 10), PaddingRight = UDim.new(0, 10) }),
					},
					[OnEvent("Activated")] = function()
						Sounds.play("click")
						only:set(if Fusion.peek(only) == name then nil else name)
					end,
				}))
			end
			if filter then
				add(Button(inner, {
					Size = UDim2.fromOffset(220, Theme.Size.MinTouch),
					TextSize = Theme.TextSize.Small,
					Text = Text.get(use, "guild.bank.ledger.all"), -- the chosen row is highlighted
					OnClick = function()
						only:set(nil)
					end,
				}))
			end
			local entries = data.entries or {}
			local shown = 0
			for i = #entries, 1, -1 do
				local entry = entries[i]
				if filter == nil or entry.n == filter then
					shown += 1
					add(inner:New("TextLabel")({
						Size = UDim2.fromScale(1, 0),
						AutomaticSize = Enum.AutomaticSize.Y,
						BackgroundTransparency = 1,
						RichText = true,
						TextWrapped = true,
						Text = ledgerLine(use, entry),
						FontFace = Theme.Fonts.Body,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.Text,
						TextXAlignment = Enum.TextXAlignment.Left,
					}))
				end
			end
			if shown == 0 then
				add(Common.paragraph(inner, 0, Text.get(use, "guild.bank.ledger.empty")))
			end
			return list
		end)
		return s:New("Frame")({
			Size = UDim2.fromScale(1, 1),
			BackgroundTransparency = 1,
			[Children] = {
				backRow(
					s,
					1,
					Text.T(s, "guild.bank.ledger.open"),
					Text.T(s, "guild.bank.ledger.info", { n = Rules.ledgerMax })
				),
				s:New("Frame")({
					Position = UDim2.fromOffset(0, 46),
					Size = UDim2.new(1, 0, 1, -46),
					BackgroundTransparency = 1,
					[Children] = Common.page(s, 4, { rows :: any }),
				}),
			},
		})
	end

	-- The goal view (P2) ---------------------------------------------------------------------------------------------

	local function pick(kind: string, id: string)
		task.spawn(function()
			local current = Fusion.peek(goal)
			local same = (kind == "" and type(current) == "table" and current.auto)
				or (type(current) == "table" and not current.auto and current.kind == kind and current.id == id)
			if same or Common.invoke("GuildSetBankGoal", kind, id) then
				Sounds.play("click")
				view:set("main")
			end
		end)
	end

	local function goalView(s: Scope): Instance
		local rows = s:Computed(function(use, inner: Scope): { Instance }
			local g = use(guild)
			local list: { Instance } = {}
			if type(g) ~= "table" then
				return list
			end
			local current = g.bankGoal
			local level = tonumber(g.level) or 1
			local function option(kind: string, id: string, text: string, selected: boolean, price: number?)
				table.insert(
					list,
					Button(inner, {
						LayoutOrder = #list + 1,
						Size = UDim2.new(1, -10, 0, Theme.Size.MinTouch),
						TextSize = Theme.TextSize.Small,
						Variant = if selected then "primary" else "secondary",
						Text = text,
						Price = if price then Format.number(price) else nil,
						OnClick = function()
							pick(kind, id)
						end,
					})
				)
			end
			option("", "", Text.get(use, "guild.bank.goal.auto"), type(current) == "table" and current.auto == true)
			for _, def in GuildSkills.list do
				local have = Guild.skillLevel(g.skills, def.id)
				local cost = Guild.upgradeCost(def.id, have)
				if cost then
					local text = `{goalName(use, "skill", def.id, have + 1)}`
					local need = Guild.skillUnlock(have + 1)
					if level < need then
						text ..= `  ·  {Text.get(use, "guild.bank.goal.lockedAt", { level = need })}`
					end
					local selected = type(current) == "table"
						and not current.auto
						and current.kind == "skill"
						and current.id == def.id
					option("skill", def.id, text, selected, cost)
				end
			end
			for _, def in GuildSkills.feasts do
				local cost = Guild.feastCost(def.id, tonumber(g.activeMembers) or 0)
				if cost then
					local text = `{goalName(use, "feast", def.id, nil)}`
					if level < def.guildLevel then
						text ..= `  ·  {Text.get(use, "guild.bank.goal.lockedAt", { level = def.guildLevel })}`
					end
					local selected = type(current) == "table"
						and not current.auto
						and current.kind == "feast"
						and current.id == def.id
					option("feast", def.id, text, selected, cost)
				end
			end
			return list
		end)
		return s:New("Frame")({
			Size = UDim2.fromScale(1, 1),
			BackgroundTransparency = 1,
			[Children] = {
				backRow(s, 1, Text.T(s, "guild.bank.goal.pick"), nil),
				s:New("Frame")({
					Position = UDim2.fromOffset(0, 46),
					Size = UDim2.new(1, 0, 1, -46),
					BackgroundTransparency = 1,
					[Children] = Common.page(s, 4, { rows :: any }),
				}),
			},
		})
	end

	return scope:New("Frame")({
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = scope:Computed(function(use, s: Scope): Instance
			local current = use(view)
			use(compact) -- the phone layout is rebuilt when the device class changes
			if current == "ledger" then
				return ledgerView(s)
			elseif current == "goal" and Fusion.peek(canSpend) then
				return goalView(s)
			end
			return mainView(s)
		end) :: any,
	})
end

return Bank
