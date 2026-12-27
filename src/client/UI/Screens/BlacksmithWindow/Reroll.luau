--!strict
-- Forge → Transmute (S134j, docs/DESIGN.md §6a): pick an item (drag it onto the anvil or click it in the list —
-- backpack and equipped items that Logic/Reroll.eligible accepts), pick one random regular bonus line (after the
-- first reroll only the locked line, marked ⇄; the rest locked), see what it can become ("Possible results": chance
-- and range from Logic/Reroll.preview, the same pure function the server rolls with), the cost (owned / needed, the
-- attempt number and the next attempt's gold). S160k (owner 2026-10-21): the cost is the gold, the essence AND a Stone of
-- Bonus Transmutation together, each with owned / needed, and a line says where the stone comes from. "Transmute" asks
-- first (the first reroll of an item also says the choice locks), plays the forge's tension and shows "old → new".
-- Everything is computed again by the server (RerollBonus); this only shows it.
-- 2026-10-21 (owner: too many detailed descriptions): what a transmutation takes and where the stone comes from
-- (smith.reroll.stoneHint) sits behind the "i" of the cost line; without a Scroll of Transformation one short line
-- with the scroll's text behind its "i". Owner 2026-11-10 (too much text): with scrolls the same line says how many
-- the player has, so the "every bonus" button needs no number.
-- Adoption stage (UI package D after C, 2026-11-10; owner 2026-11-10: "things covering each other"): "Przemień" and
-- "Przemień wszystkie" stand in the window's Footer (the view gives them to BlacksmithWindow), pinned under the content
-- outside the anvil's scroll; the item list stays a column on the left on a phone too (a strip on top left the anvil
-- about 50 px under the footer on a 667x375 phone).
-- Review 2026-11-11 (owner 2026-11-10: "things covering each other"): the footer's line left of the buttons says why
-- "Przemień" is greyed out (an item that cannot be transmuted too), else its price (Picker.status); the result and the
-- scrolls line stand under the item's name, in view on every phone, not under the 150-px results below the fold.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Button = require(script.Parent.Parent.Parent.Components.Button)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.Parent.Parent.Components.InfoTip)
local ItemRoll = require(ReplicatedStorage.Shared.Logic.ItemRoll)
local ItemSlot = require(script.Parent.Parent.Parent.Components.ItemSlot)
local ItemText = require(script.Parent.Parent.Parent.ItemText)
local LeadIcon = require(script.Parent.Parent.Parent.Components.LeadIcon)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.Parent.NetCall)
local Picker = require(script.Parent.Picker)
local Reroll = require(ReplicatedStorage.Shared.Logic.Reroll)
local Bonuses = require(ReplicatedStorage.Shared.Data.Bonuses)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.Parent.State)
local StatGroups = require(ReplicatedStorage.Shared.Logic.StatGroups)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local TooltipModel = require(ReplicatedStorage.Shared.Logic.TooltipModel)
local Types = require(ReplicatedStorage.Shared.Types)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Target: Fusion.Value<Picker.Target?>,
	ShowModal: (spec: any) -> (),
}

type Result = { old: Types.Bonus, new: Types.Bonus, quality: number, item: Types.ItemInstance }

local TENSION = 1.2
local LIST_WIDTH = 262
-- a footer button: two stand under the anvil on the narrowest phone (760 - LIST_WIDTH - 18 = 480 px)
local FOOTER_BUTTON = 236
local GOOD = Theme.hex(Theme.Paper.Success)
local BAD = Theme.hex(Theme.Paper.Danger)
-- Tooltip roles that are not lines (base stats, trait, skill effects): shown grey, "Cannot be transmuted".
-- (owner 2026-12-15: the weapon's speed and DPS are their own tooltip rows)
local FIXED_ROLES = {
	stat = true,
	speed = true,
	dps = true,
	element = true,
	traitName = true,
	trait = true,
	fxTitle = true,
	fx = true,
}

-- The item's lines in the tooltip's group order: { at, id, v, quality } (ids after the legacy conversion).
local function linesOf(item: Types.ItemInstance): { ItemRoll.BonusLine }
	local lines = table.clone(ItemRoll.itemStats(item).bonuses)
	table.sort(lines, function(a: ItemRoll.BonusLine, b: ItemRoll.BonusLine): boolean
		local ra, rb = StatGroups.rank(a.id), StatGroups.rank(b.id)
		if ra ~= rb then
			return ra < rb
		end
		return (a.at or 0) < (b.at or 0)
	end)
	return lines
end

-- A line as the tab shows it (S134j fix): read through ItemRoll.itemStats like the line list and the tooltip, so a
-- two-handed weapon's x twoHandedBonusMul and the legacy id conversion apply to the confirm and the result too.
local function lineText(lang: string, item: Types.ItemInstance, stat: string, v: number): string
	local probe = table.clone(item)
	probe.bonuses = { { stat = stat, v = v } }
	local shown = ItemRoll.itemStats(probe).bonuses[1]
	return if shown then TooltipModel.bonusText(lang, shown.id, shown.v) else TooltipModel.bonusText(lang, stat, v)
end

local function pctText(use: Fusion.Use, chance: number): string
	if chance < 0.01 then
		return Text.get(use, "smith.reroll.chanceLow")
	end
	return Text.get(use, "smith.reroll.chance", { pct = math.floor(chance * 100 + 0.5) })
end

local function qualityBar(scope: Scope, quality: Fusion.UsedAs<number>, position: UDim2): Instance
	return scope:New("Frame")({
		Name = "Quality",
		AnchorPoint = Vector2.new(1, 0.5),
		Position = position,
		Size = UDim2.fromOffset(46, 6),
		BackgroundColor3 = Theme.Paper.Sunken,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = UDim.new(1, 0) }),
			scope:New("Frame")({
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromScale(math.clamp(use(quality), 0.05, 1), 1)
				end),
				BackgroundColor3 = scope:Computed(function(use): Color3
					local q = use(quality)
					return if q >= 0.9
						then Theme.Paper.Heading
						elseif q >= 0.5 then Theme.Paper.Success
						else Theme.Paper.TextMuted
				end),
				[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(1, 0) }),
			}),
		},
	})
end

local function label(scope: Scope, order: number, text: Fusion.UsedAs<string>, color: Color3?, size: number?): Instance
	return scope:New("TextLabel")({
		LayoutOrder = order,
		BackgroundTransparency = 1,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		-- an empty line takes no room and no gap of the list
		Visible = scope:Computed(function(use): boolean
			return use(text) ~= ""
		end),
		RichText = true,
		TextWrapped = true,
		Text = text,
		FontFace = Theme.Fonts.BodyMedium,
		TextSize = size or Theme.TextSize.Small,
		TextColor3 = color or Theme.Paper.Text,
		TextXAlignment = Enum.TextXAlignment.Left,
	})
end

-- 2026-10-21 (owner: too many detailed descriptions): a short line with an "i" right after it holding the longer text
-- (Components/InfoTip); the row hides while the line is empty.
local function infoLine(
	scope: Scope,
	order: number,
	text: Fusion.UsedAs<string>,
	info: Fusion.UsedAs<string>,
	color: Color3?,
	gold: boolean? -- a cost: the gold coin before it
): Instance
	local words = scope:New("TextLabel")({
		LayoutOrder = 1,
		BackgroundTransparency = 1,
		Size = UDim2.new(),
		AutomaticSize = Enum.AutomaticSize.XY,
		RichText = true,
		TextWrapped = true,
		Text = text,
		FontFace = Theme.Fonts.BodyMedium,
		TextSize = Theme.TextSize.Small,
		TextColor3 = color or Theme.Paper.Text,
		TextXAlignment = Enum.TextXAlignment.Left,
		[Children] = scope:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Shrink }),
	})
	if gold then
		LeadIcon(scope, words, { Currency = "gold" })
	end
	return scope:New("Frame")({
		LayoutOrder = order,
		BackgroundTransparency = 1,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		Visible = scope:Computed(function(use): boolean
			return use(text) ~= ""
		end),
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 6),
			}),
			words,
			InfoTip.new(scope, { Text = info, LayoutOrder = 2 }),
		},
	})
end

local function Reroll_(scope: Scope, props: Props): { View: Instance, Footer: Fusion.Child }
	local inventory = State.Value({ "character", "inventory" })
	local equipment = State.Value({ "character", "equipment" })
	local gold = State.Value({ "character", "gold" })
	local class = State.Value({ "character", "class" })
	local picked = scope:Value(nil :: number?) -- clicked line (bonuses index) while the choice is open
	local phase = scope:Value("idle") -- idle | forging | done
	local result = scope:Value(nil :: Result?)
	-- the line after "Przemień wszystkie" (S156); it stands under the item's name like `result`, so a new item or a
	-- single transmutation clears it
	local allResult = scope:Value(nil :: string?)
	local anvil: Instance? = nil

	local function reset()
		picked:set(nil)
		phase:set("idle")
		result:set(nil)
		allResult:set(nil)
	end
	-- S134j fix: a new target (dropped on the anvil while this tab is open) starts clean: no line, no old result.
	scope:Observer(props.Target):onChange(reset)

	local item = scope:Computed(function(use): Types.ItemInstance?
		return Picker.resolve(use(props.Target), use(inventory), use(equipment))
	end)
	-- Why the item cannot be transmuted at all (nil: it can, or no item).
	local refusal = scope:Computed(function(use): string?
		local i = use(item)
		if not i then
			return nil
		end
		local ok, err = Reroll.eligible(i)
		return if ok then nil else err or "smith.reroll.error.noLines"
	end)
	local ready = scope:Computed(function(use): boolean
		return use(item) ~= nil and use(refusal) == nil
	end)
	-- The line to reroll: the locked one, else the clicked one when it still can be rerolled.
	local line = scope:Computed(function(use): number?
		local i = use(item)
		if not i or not use(ready) then
			return nil
		end
		local locked = Reroll.state(i).line
		if locked then
			return locked
		end
		local at = use(picked)
		return if at and Reroll.canLine(i, at) then at else nil
	end)
	local stones = scope:Computed(function(use): number
		return Picker.count(use(inventory), Reroll.STONE)
	end)
	-- S160k: gold, essence and the stone together (the stone is the last material)
	local cost = scope:Computed(function(use): Reroll.Cost?
		local i = use(item)
		if not i or not use(ready) then
			return nil
		end
		return Reroll.payment(i)
	end)
	-- Why "Transmute" is off (no modal then): the item, the line, the stone, the gold, the materials.
	local blocker = scope:Computed(function(use): string?
		local i, c = use(item), use(cost)
		if not i then
			return nil
		end
		local why = use(refusal)
		if why or not c then
			return why
		end
		if use(line) == nil then
			return "smith.reroll.pickLine"
		end
		if use(stones) < 1 then
			return "smith.reroll.error.noStone"
		end
		if (use(gold) or 0) < c.gold then
			return "shop.error.gold"
		end
		local inv = use(inventory)
		for _, material in c.materials do
			if Picker.count(inv, material.id) < material.n then
				return "smith.missing"
			end
		end
		return nil
	end)

	local function doReroll()
		local target = Fusion.peek(props.Target)
		local current = Fusion.peek(item)
		local index = Fusion.peek(line)
		if not target or not current or not index or Fusion.peek(phase) == "forging" then
			return
		end
		local expected = current.bonuses[index].stat
		phase:set("forging")
		result:set(nil)
		allResult:set(nil)
		Picker.sparks(anvil, TENSION)
		local startedAt = os.clock()
		task.spawn(function()
			local ok, err, data = Net.Invoke("RerollBonus", target.location, target.key, index, expected)
			local wait = TENSION - (os.clock() - startedAt)
			if wait > 0 then
				task.wait(wait)
			end
			if Fusion.peek(props.Target) ~= target then
				phase:set("idle") -- another item was picked meanwhile: its tab stays clean
				return
			end
			if not ok then
				phase:set("idle")
				NetCall.fail(err)
				return
			end
			Sounds.play("craft")
			local after = Fusion.peek(item) or current
			result:set({
				old = { stat = data.old.stat, v = data.old.v },
				new = { stat = data.new.stat, v = data.new.v },
				item = current,
				quality = ItemRoll.bonusQuality(data.new.stat, data.new.v, after.ilvl, after.rarity),
			})
			phase:set("done")
		end)
	end

	local function confirm()
		local i, index = Fusion.peek(item), Fusion.peek(line)
		if not i or not index or Fusion.peek(blocker) ~= nil or Fusion.peek(phase) == "forging" then
			return
		end
		local lang = Fusion.peek(Text.Lang)
		local bonus = i.bonuses[index]
		local message = Text.now("smith.reroll.confirm", { line = lineText(lang, i, bonus.stat, bonus.v) })
		if Reroll.state(i).line == nil then
			message ..= `\n\n<b>{Text.now("smith.reroll.confirmLock")}</b>`
		end
		props.ShowModal({
			Title = Text.now("smith.reroll.confirmTitle"),
			Message = message,
			ConfirmText = Text.now("smith.reroll.button"),
			CancelText = Text.now("common.cancel"),
			OnConfirm = function(): (boolean, string?)
				doReroll()
				return true, nil
			end,
		})
	end

	-- S156: the Scroll of Transformation rerolls every regular line at once (BlacksmithService.RerollAll)
	local scrolls = scope:Computed(function(use): number
		return Picker.count(use(inventory), Reroll.SCROLL)
	end)
	local allCost = scope:Computed(function(use): Reroll.Cost?
		local i = use(item)
		if not i or not use(ready) then
			return nil
		end
		return Reroll.costAll(i)
	end)
	local function doRerollAll()
		local target = Fusion.peek(props.Target)
		local current = Fusion.peek(item)
		if not target or not current or Fusion.peek(phase) == "forging" then
			return
		end
		phase:set("forging")
		result:set(nil)
		allResult:set(nil)
		Picker.sparks(anvil, TENSION)
		local startedAt = os.clock()
		task.spawn(function()
			local ok, err, data = Net.Invoke("RerollAll", target.location, target.key, Reroll.signature(current))
			local wait = TENSION - (os.clock() - startedAt)
			if wait > 0 then
				task.wait(wait)
			end
			if not ok then
				phase:set("idle")
				NetCall.fail(err)
				return
			end
			Sounds.play("craft")
			-- the line belongs to the item: another one picked meanwhile keeps its tab clean
			if Fusion.peek(props.Target) == target then
				allResult:set(Text.now("smith.reroll.all.result", { n = #(data.changes or {}) }))
			end
			phase:set("idle")
		end)
	end
	local function confirmAll()
		local c = Fusion.peek(allCost)
		if not c or Fusion.peek(phase) == "forging" or Fusion.peek(scrolls) < 1 then
			return
		end
		props.ShowModal({
			Title = Text.now("smith.reroll.all.title"),
			Message = Text.now("smith.reroll.all.confirm", { gold = Format.number(c.gold) }),
			ConfirmText = Text.now("smith.reroll.button"),
			CancelText = Text.now("common.cancel"),
			OnConfirm = function(): (boolean, string?)
				doRerollAll()
				return true, nil
			end,
		})
	end

	local candidates = Picker.list(scope, {
		Prefix = "rr",
		Target = props.Target,
		Inventory = inventory,
		Equipment = equipment,
		Filter = function(candidate: Types.ItemInstance): boolean
			return (Reroll.eligible(candidate))
		end,
		OnPick = reset,
	})

	-- The bonus lines: clickable while the choice is open, the locked line ⇄, the rest 🔒.
	local lineRows = scope:Computed(function(use, s: Scope): { Instance }
		local i = use(item)
		local rows: { Instance } = {}
		if not i or not use(ready) then
			return rows
		end
		local lang = use(Text.Lang)
		local locked = Reroll.state(i).line
		for order, bonus in linesOf(i) do
			local at = bonus.at or 0
			local canPick = (Reroll.canLine(i, at))
			local mark = if locked == at then ` {TooltipModel.REROLL_MARK}` else ""
			table.insert(
				rows,
				s:New("TextButton")({
					LayoutOrder = order,
					Size = UDim2.new(1, 0, 0, 30),
					AutoButtonColor = canPick,
					BackgroundColor3 = s:Computed(function(use2): Color3
						return if use2(line) == at then Theme.Paper.Hover else Theme.Paper.Raised
					end),
					BackgroundTransparency = if canPick then 0 else 0.5,
					Text = "",
					[OnEvent("Activated")] = function()
						if canPick and locked == nil and Fusion.peek(phase) ~= "forging" then
							Sounds.play("click")
							picked:set(at)
							phase:set("idle")
							result:set(nil)
						end
					end,
					[Children] = {
						s:New("UICorner")({ CornerRadius = UDim.new(0, 6) }),
						LeadIcon(
							s,
							s:New("TextLabel")({
								Position = UDim2.fromOffset(8, 0),
								Size = UDim2.new(1, -70, 1, 0),
								BackgroundTransparency = 1,
								Text = TooltipModel.bonusText(lang, bonus.id, bonus.v) .. mark,
								TextTruncate = Enum.TextTruncate.AtEnd,
								FontFace = Theme.Fonts.BodyBold,
								TextSize = Theme.TextSize.Small,
								TextColor3 = if canPick then Theme.Paper.Text else Theme.Paper.TextMuted,
								TextXAlignment = Enum.TextXAlignment.Left,
							}),
							{
								Key = if canPick or locked == at then nil else UiArt.hud("lock"),
								Glyph = "■",
								Color = Theme.Paper.TextMuted,
							}
						),
						qualityBar(s, bonus.quality, UDim2.new(1, -8, 0.5, 0)),
					},
				})
			)
		end
		return rows
	end)

	-- Base stats, the trait and the skill effects: grey, never transmuted.
	local fixedText = scope:Computed(function(use): string
		local i = use(item)
		if not i or not use(ready) then
			return ""
		end
		local lang = use(Text.Lang)
		local parts: { string } = {}
		for _, entry in TooltipModel.build(i, nil, { lang = lang, hints = false }).lines do
			if FIXED_ROLES[entry.role] then
				table.insert(parts, TooltipModel.plain(entry.text))
			end
		end
		if #parts == 0 then
			return ""
		end
		return `<b>{Text.get(use, "smith.reroll.notRerollable")}</b>\n` .. table.concat(parts, "\n")
	end)

	-- "Possible results" of the line (chance, range); the current stat highlighted.
	local outcomeRows = scope:Computed(function(use, s: Scope): { Instance }
		local i, index = use(item), use(line)
		local rows: { Instance } = {}
		if not i or not index then
			return rows
		end
		local lang = use(Text.Lang)
		local current = i.bonuses[index].stat
		local currentDef = Bonuses.get(current)
		for order, outcome in Reroll.preview(i, index, use(class)) do
			local mine = outcome.stat == current or (currentDef ~= nil and currentDef.param == outcome.stat)
			table.insert(
				rows,
				s:New("Frame")({
					LayoutOrder = order,
					Size = UDim2.new(1, -8, 0, 24),
					BackgroundTransparency = if mine then 0.4 else 1,
					BackgroundColor3 = Theme.Paper.Rule,
					[Children] = {
						s:New("TextLabel")({
							Position = UDim2.fromOffset(6, 0),
							Size = UDim2.new(1, -70, 1, 0),
							BackgroundTransparency = 1,
							Text = TooltipModel.rangeText(lang, outcome.stat, outcome.min, outcome.max),
							TextTruncate = Enum.TextTruncate.AtEnd,
							FontFace = if mine then Theme.Fonts.BodyBold else Theme.Fonts.Body,
							TextSize = Theme.TextSize.Small,
							TextColor3 = Theme.Paper.Text,
							TextXAlignment = Enum.TextXAlignment.Left,
						}),
						s:New("TextLabel")({
							AnchorPoint = Vector2.new(1, 0),
							Position = UDim2.new(1, -6, 0, 0),
							Size = UDim2.new(0, 60, 1, 0),
							BackgroundTransparency = 1,
							Text = pctText(use, outcome.chance),
							FontFace = Theme.Fonts.BodyMedium,
							TextSize = Theme.TextSize.Small,
							TextColor3 = Theme.Paper.Heading,
							TextXAlignment = Enum.TextXAlignment.Right,
						}),
					},
				})
			)
		end
		return rows
	end)

	local costText = scope:Computed(function(use): string
		local c, i = use(cost), use(item)
		if not c or not i then
			return ""
		end
		local enoughGold = (use(gold) or 0) >= c.gold
		local parts = {
			`<font color="{if enoughGold then Theme.hex(Theme.Paper.Heading) else BAD}">{Format.number(c.gold)}</font>`,
		}
		local inv = use(inventory)
		-- S160k: every material with owned / needed (the essence, then the Stone of Bonus Transmutation)
		for _, material in c.materials do
			local have = Picker.count(inv, material.id)
			local color = if have >= material.n then GOOD else BAD
			table.insert(parts, `<font color="{color}">{ItemText.get(use, material.id)} {have}/{material.n}</font>`)
		end
		return `{Text.get(use, "smith.upgrade.cost")}: ` .. table.concat(parts, "  ")
	end)
	local countText = scope:Computed(function(use): string
		local i = use(item)
		if not i or not use(ready) then
			return ""
		end
		local n = Reroll.state(i).n
		local nextGold = Reroll.costAt(i, n + 1).gold
		return `{Text.get(use, "smith.reroll.count", { n = n + 1 })} · {Text.get(
			use,
			"smith.reroll.next",
			{ gold = Format.number(nextGold) }
		)}`
	end)
	local resultText = scope:Computed(function(use): string
		local r = use(result)
		if not r then
			return ""
		end
		local lang = use(Text.Lang)
		return Text.get(use, "smith.reroll.result", {
			old = `<s>{lineText(lang, r.item, r.old.stat, r.old.v)}</s>`,
			new = `<b>{lineText(lang, r.item, r.new.stat, r.new.v)}</b>`,
		})
	end)

	local function section(order: number, key: string): Instance
		return label(scope, order, Text.T(scope, key), Theme.Paper.TextMuted)
	end

	local details = scope:New("ScrollingFrame")({
		Name = "Anvil",
		Position = UDim2.fromOffset(LIST_WIDTH + 18, 0),
		Size = UDim2.new(1, -(LIST_WIDTH + 18), 1, 0),
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		BackgroundColor3 = Theme.Paper.Surface,
		BackgroundTransparency = 0.6,
		BorderSizePixel = 0,
		ScrollBarThickness = 6,
		ScrollBarImageColor3 = Theme.Brass.Frame,
		ClipsDescendants = true,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, 10),
				PaddingLeft = UDim.new(0, 12),
				PaddingRight = UDim.new(0, 14),
				PaddingBottom = UDim.new(0, 10),
			}),
			scope:New("UIListLayout")({
				Padding = UDim.new(0, 6),
				SortOrder = Enum.SortOrder.LayoutOrder,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
			}),
			-- Drop target for dragged items
			scope:New("Frame")({
				Name = "Slot",
				LayoutOrder = 1,
				Size = UDim2.fromOffset(84, 84),
				BackgroundTransparency = 1,
				[Children] = ItemSlot(scope, {
					SlotId = "smith:reroll",
					Size = 84,
					Item = item,
					Placeholder = "◆",
					PlaceholderArt = UiArt.hudIcon("craft"),
					EmptyTooltip = Text.T(scope, "smith.reroll.pick"),
				}),
			}),
			scope:New("TextLabel")({
				Name = "Name",
				LayoutOrder = 2,
				Size = UDim2.new(1, 0, 0, 30),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local i = use(item)
					if not i then
						return Text.get(use, "smith.reroll.pick")
					end
					return ItemText.get(use, i.id, i.up, ItemRoll.elementOf(i))
				end),
				TextWrapped = true,
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Large,
				TextColor3 = scope:Computed(function(use): Color3
					local i = use(item)
					return if i then ItemText.rarityName(i.rarity, "paper") else Theme.Paper.TextMuted
				end),
			}),
			-- Result: old (struck through) → new, with the new line's quality; under the name, in view on a phone too
			scope:New("Frame")({
				Name = "Result",
				LayoutOrder = 3,
				Size = UDim2.new(1, 0, 0, 28),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(result) ~= nil
				end),
				[Children] = {
					scope:New("TextLabel")({
						Size = UDim2.new(1, -56, 1, 0),
						BackgroundTransparency = 1,
						RichText = true,
						TextWrapped = true,
						Text = resultText,
						FontFace = Theme.Fonts.BodyMedium,
						TextSize = Theme.TextSize.Body,
						TextColor3 = Theme.Paper.Heading,
						TextXAlignment = Enum.TextXAlignment.Left,
					}),
					qualityBar(
						scope,
						scope:Computed(function(use): number
							local r = use(result)
							return if r then r.quality else 0
						end),
						UDim2.fromScale(1, 0.5)
					),
				},
			}),
			-- S156: every bonus at once with a Scroll of Transformation; its button stands in the window's footer.
			-- owner 2026-11-10 (too much text): the button only says what it does (a button is one line of at most 18
			-- characters); its result and how many scrolls the player has (the hint when none) are these lines, under
			-- the item's name (review 2026-11-11: at the end of the scroll they were below the fold)
			label(
				scope,
				4,
				scope:Computed(function(use): string
					return use(allResult) or ""
				end),
				Theme.Paper.TextMuted
			),
			infoLine(
				scope,
				5,
				scope:Computed(function(use): string
					if use(allResult) ~= nil or not use(ready) then
						return ""
					end
					local count = use(scrolls)
					return if count < 1
						then Text.get(use, "smith.reroll.all.hint.short")
						else Text.get(use, "smith.reroll.all.have", { count = count })
				end),
				Text.T(scope, "smith.reroll.all.hint"),
				Theme.Paper.TextMuted
			),
			-- Lines
			scope:New("Frame")({
				Name = "Lines",
				LayoutOrder = 6,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({ Padding = UDim.new(0, 4), SortOrder = Enum.SortOrder.LayoutOrder }),
					-- S134j fix: the ⇄ mark's legend ("Transmuted line") once the choice is locked
					scope:New("TextLabel")({
						LayoutOrder = 0,
						BackgroundTransparency = 1,
						Size = UDim2.new(1, 0, 0, 18),
						Visible = scope:Computed(function(use): boolean
							local i = use(item)
							return i ~= nil and use(ready) and Reroll.state(i).line ~= nil
						end),
						Text = scope:Computed(function(use): string
							return `{TooltipModel.REROLL_MARK} {Text.get(use, "smith.reroll.lineLocked")}`
						end),
						FontFace = Theme.Fonts.BodyMedium,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.TextMuted,
						TextXAlignment = Enum.TextXAlignment.Left,
					}),
					lineRows :: any,
				},
			}),
			label(scope, 7, fixedText, Theme.Paper.TextMuted),
			-- Possible results
			scope:New("Frame")({
				Name = "Outcomes",
				LayoutOrder = 8,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(line) ~= nil
				end),
				[Children] = {
					scope:New("UIListLayout")({ Padding = UDim.new(0, 4), SortOrder = Enum.SortOrder.LayoutOrder }),
					section(1, "smith.reroll.outcomes"),
					scope:New("ScrollingFrame")({
						LayoutOrder = 2,
						Size = UDim2.new(1, 0, 0, 150),
						CanvasSize = UDim2.new(),
						AutomaticCanvasSize = Enum.AutomaticSize.Y,
						BackgroundTransparency = 1,
						BorderSizePixel = 0,
						ScrollBarThickness = 5,
						ScrollBarImageColor3 = Theme.Brass.Frame,
						[Children] = {
							scope:New("UIListLayout")({
								Padding = UDim.new(0, 2),
								SortOrder = Enum.SortOrder.LayoutOrder,
							}),
							outcomeRows :: any,
						},
					}),
				},
			}),
			-- S160k: what every transmutation takes and where the stone comes from (2026-10-21: behind the "i")
			infoLine(
				scope,
				9,
				costText,
				scope:Computed(function(use): string
					return Text.get(use, "smith.reroll.stoneHint", { count = use(stones) })
				end),
				nil,
				true
			),
			LeadIcon(scope, label(scope, 10, countText, Theme.Paper.TextMuted), { Currency = "gold" }),
		},
	})
	anvil = details

	local view = scope:New("Frame")({
		Name = "Reroll",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("TextLabel")({
				Size = UDim2.fromOffset(LIST_WIDTH, 24),
				BackgroundTransparency = 1,
				Text = Text.T(scope, "smith.upgrade.items"),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			-- Items: a column on the left, on a phone too (the main buttons stand in the window's footer)
			scope:New("ScrollingFrame")({
				Position = UDim2.fromOffset(0, 28),
				Size = UDim2.new(0, LIST_WIDTH, 1, -28),
				CanvasSize = UDim2.new(),
				AutomaticCanvasSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				BorderSizePixel = 0,
				ScrollBarThickness = 6,
				ScrollBarImageColor3 = Theme.Brass.Frame,
				[Children] = {
					scope:New("UIGridLayout")({
						CellSize = UDim2.fromOffset(56, 56),
						CellPadding = UDim2.fromOffset(8, 8),
						SortOrder = Enum.SortOrder.LayoutOrder,
					}),
					candidates :: any,
				},
			}),
			details,
		},
	})
	return {
		View = view,
		Footer = {
			-- the footer's row (right-aligned): why "Przemień" is greyed out, else its price; every bonus at once; the
			-- picked line
			Picker.status(scope, {
				Reason = blocker,
				Hints = { ["smith.reroll.pickLine"] = true },
				Price = scope:Computed(function(use): string
					return Picker.price(use, use(cost))
				end),
				Inset = 2 * (FOOTER_BUTTON + Theme.Padding.Small),
			}),
			Button(scope, {
				LayoutOrder = 1,
				Size = UDim2.new(0, FOOTER_BUTTON, 1, 0),
				Variant = "secondary",
				Text = Text.T(scope, "smith.reroll.all.button"),
				Disabled = scope:Computed(function(use): boolean
					local c = use(allCost)
					return c == nil or use(scrolls) < 1 or (use(gold) or 0) < c.gold or use(phase) == "forging"
				end),
				OnClick = confirmAll,
			}),
			Button(scope, {
				LayoutOrder = 2,
				Size = UDim2.new(0, FOOTER_BUTTON, 1, 0),
				Variant = "primary",
				Text = scope:Computed(function(use): string
					return Text.get(use, if use(phase) == "done" then "smith.reroll.again" else "smith.reroll.button")
				end),
				Disabled = scope:Computed(function(use): boolean
					return use(item) == nil or use(blocker) ~= nil or use(phase) == "forging"
				end),
				OnClick = confirm,
			}),
		},
	}
end

return Reroll_
