--!strict
-- Forge → Upgrading (DESIGN §6): pick an item (drag it onto the anvil slot or click it in the list — backpack
-- and equipped items), see +N → +N+1 with stat comparison, the success chance in a big coloured number, the
-- cost (owned / needed) and an optional Scroll of Protection. "Upgrade" plays ~1.5 s of tension (sparks,
-- rising sound) and then the result: golden burst and the new +N, or a red crack and the drop.
-- Owner 2026-11-10 (UI plan L10, "niektóre rzeczy zasłaniają inne"): on a phone "Ulepsz" covered the Scroll of
-- Protection's line. The parts now stand where Logic/GearLayout.smithUpgrade puts them, from the view's measured size:
-- the anvil panel with the item, a scrolling middle (name, comparison, chance and cost, the scroll) and the result,
-- and the button under the panel; a phone puts the item next to the middle. Review 2026-11-10: the size comes without
-- the window's opening motion (UI/ViewSize), and the Scroll of Protection's toggle is 44 high on touch (UI-ZASADY).
-- Adoption stage (UI package D after C, 2026-11-10): "Ulepsz" stands in the window's Footer under the anvil (the view
-- gives it to BlacksmithWindow), pinned under the content outside its scroll; the anvil takes the body's height.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Button = require(script.Parent.Parent.Parent.Components.Button)
local CurrencyIcon = require(script.Parent.Parent.Parent.Components.CurrencyIcon)
local Device = require(script.Parent.Parent.Parent.Device)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GearLayout = require(ReplicatedStorage.Shared.Logic.GearLayout)
local ItemRoll = require(ReplicatedStorage.Shared.Logic.ItemRoll)
local ItemSlot = require(script.Parent.Parent.Parent.Components.ItemSlot)
local ItemText = require(script.Parent.Parent.Parent.ItemText)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.Parent.NetCall)
local Picker = require(script.Parent.Picker)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.Parent.State)
local Stats = require(ReplicatedStorage.Shared.Data.Stats)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Types = require(ReplicatedStorage.Shared.Types)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local Upgrade = require(ReplicatedStorage.Shared.Logic.Upgrade)
local ViewSize = require(script.Parent.Parent.Parent.ViewSize)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Target = Picker.Target

export type Props = {
	Target: Fusion.Value<Target?>,
}

local TENSION = 1.5
-- the view's size on PC (860 x 660: under the window's tabs, above its footer) until it is measured
local AREA_PC = { w = 816, h = 448 }
local TILE = 44 -- a cost tile: the coin or the material's slot, then the amount
local GOOD = Theme.hex(Theme.Paper.Success)

local count = Picker.count
local resolve = Picker.resolve

type StatLine = { label: string, value: string }

-- The base stats of an item at an upgrade level, as the tooltip names and writes them.
local function statLines(use: Fusion.Use, item: Types.ItemInstance, up: number): { StatLine }
	local copy = table.clone(item)
	copy.up = up
	local stats = ItemRoll.itemStats(copy)
	local lines: { StatLine } = {}
	-- "2,5" in Polish (format.decimal), as the item tooltip writes the same stat
	local function said(value: number): string
		return if value % 1 == 0
			then Format.number(value)
			else (string.gsub(string.format("%.1f", value), "%.", Text.get(use, "format.decimal")))
	end
	if stats.weapon then
		if stats.weapon.dmg > 0 then
			table.insert(lines, { label = Text.get(use, "smith.upgrade.dmg"), value = said(stats.weapon.dmg) })
		end
		if stats.weapon.mdmg > 0 then
			table.insert(lines, { label = Text.get(use, "smith.upgrade.mdmg"), value = said(stats.weapon.mdmg) })
		end
	end
	local keys = {}
	for stat in stats.base do
		table.insert(keys, stat)
	end
	table.sort(keys)
	local aliases = { hp = "maxHp", mana = "maxMana", energy = "maxEnergy" }
	for _, key in keys do
		local stat, isPct = ItemRoll.baseKey(key)
		local def = Stats.get(aliases[stat] or stat)
		local name = Text.get(use, `stat.{aliases[stat] or stat}`)
		local value = stats.base[key]
		local text = said(value)
		if isPct or (def and def.format == "pct") then
			text ..= "%"
		end
		table.insert(lines, { label = name, value = text })
	end
	return lines
end

local function Upgrade_(scope: Scope, props: Props): { View: Instance, Footer: Fusion.Child }
	local inventory = State.Value({ "character", "inventory" })
	local equipment = State.Value({ "character", "equipment" })
	local gold = State.Value({ "character", "gold" })
	local protect = scope:Value(false)
	local phase = scope:Value("idle") -- idle | forging | success | fail | saved
	local resultText = scope:Value("")
	local flashColor = scope:Value(Theme.Paper.Surface)
	local flash = scope:Value(1)
	local animatedFlash = scope:Tween(flash, TweenInfo.new(0.6, Enum.EasingStyle.Quad, Enum.EasingDirection.Out))
	local anvil: Frame? = nil

	-- the tab opens on the worn weapon (else the first worn piece that can still go up): a board with a result, a chance
	-- and a price instead of "pick an item"
	do
		local worn = Fusion.peek(equipment)
		if not resolve(Fusion.peek(props.Target), Fusion.peek(inventory), worn) and type(worn) == "table" then
			local slots: { string } = {}
			for slot in worn do
				if slot ~= "weapon" and slot ~= "backpack" then
					table.insert(slots, slot)
				end
			end
			table.sort(slots)
			table.insert(slots, 1, "weapon")
			for _, slot in slots do
				local candidate = worn[slot]
				if candidate and Upgrade.canUpgrade(candidate) then
					props.Target:set({ location = "eq", key = slot })
					break
				end
			end
		end
	end

	local item = scope:Computed(function(use): Types.ItemInstance?
		return resolve(use(props.Target), use(inventory), use(equipment))
	end)
	local cost = scope:Computed(function(use): Upgrade.Cost?
		local i = use(item)
		if not i or not Upgrade.canUpgrade(i) then
			return nil
		end
		return Upgrade.cost(i, i.up + 1)
	end)

	-- the gold and every material of the step are there
	local payable = scope:Computed(function(use): boolean
		local c = use(cost)
		if not c or (use(gold) or 0) < c.gold then
			return false
		end
		for _, material in c.materials do
			if count(use(inventory), material.id) < material.n then
				return false
			end
		end
		return true
	end)

	local function sparks()
		Picker.sparks(anvil, TENSION)
	end

	local function doUpgrade()
		local target = Fusion.peek(props.Target)
		local current = Fusion.peek(item)
		if not target or not current or Fusion.peek(phase) == "forging" then
			return
		end
		phase:set("forging")
		resultText:set("")
		sparks()
		local startedAt = os.clock()
		task.spawn(function()
			local ok, err, result = Net.Invoke("UpgradeItem", target.location, target.key, Fusion.peek(protect))
			local wait = TENSION - (os.clock() - startedAt)
			if wait > 0 then
				task.wait(wait)
			end
			if not ok then
				phase:set("idle")
				NetCall.fail(err)
				return
			end
			flash:set(0)
			if result.success then
				phase:set("success")
				flashColor:set(Theme.Paper.Heading)
				Sounds.play("craft")
				resultText:set(Text.now("smith.upgrade.success", { name = ItemText.name(current.id, result.to) }))
			elseif result.protected then
				phase:set("saved")
				flashColor:set(Theme.Paper.Link)
				Sounds.play("error")
				resultText:set(Text.now("smith.upgrade.saved"))
			else
				phase:set("fail")
				flashColor:set(Theme.Paper.Danger)
				Sounds.playPitched("error", 0.4)
				resultText:set(
					if result.to == 0 and result.from == 0
						then Text.now("smith.upgrade.failZero")
						else Text.now("smith.upgrade.fail", { up = result.to })
				)
			end
			task.delay(0.05, function()
				flash:set(1)
			end)
		end)
	end

	-- Items that can be upgraded: equipped first, then the backpack (S134j: Picker, shared with Transmute).
	local candidates = Picker.list(scope, {
		Prefix = "up",
		Target = props.Target,
		Inventory = inventory,
		Equipment = equipment,
		Filter = function()
			return true
		end,
		OnPick = function()
			phase:set("idle")
			resultText:set("")
		end,
	})

	local chance = scope:Computed(function(use): number
		local i = use(item)
		return if i and Upgrade.canUpgrade(i) then Upgrade.chance(i.up + 1) else 0
	end)

	-- the parts' rects (GearLayout.smithUpgrade) from the view's own size
	local view = ViewSize.new(scope)
	local layout = scope:Computed(function(use): GearLayout.SmithUpgrade
		return GearLayout.smithUpgrade(use(view.size) or AREA_PC)
	end)
	local function at(pick: (GearLayout.SmithUpgrade) -> GearLayout.Rect): Fusion.Computed<UDim2>
		return scope:Computed(function(use): UDim2
			local r = pick(use(layout))
			return UDim2.fromOffset(r.left, r.top)
		end)
	end
	local function sized(pick: (GearLayout.SmithUpgrade) -> GearLayout.Rect): Fusion.Computed<UDim2>
		return scope:Computed(function(use): UDim2
			local r = pick(use(layout))
			return UDim2.fromOffset(r.right - r.left, r.bottom - r.top)
		end)
	end
	local function listRect(l: GearLayout.SmithUpgrade): GearLayout.Rect
		return l.list
	end
	local function anvilRect(l: GearLayout.SmithUpgrade): GearLayout.Rect
		return l.anvil
	end
	local function slotRect(l: GearLayout.SmithUpgrade): GearLayout.Rect
		return l.slot
	end
	local function middleRect(l: GearLayout.SmithUpgrade): GearLayout.Rect
		return l.middle
	end
	local function resultRect(l: GearLayout.SmithUpgrade): GearLayout.Rect
		return l.result
	end
	local function buttonRect(l: GearLayout.SmithUpgrade): GearLayout.Rect
		return l.button
	end
	local listSize = sized(listRect)
	-- a phone: the item left of the texts, which then start at the left
	local low = scope:Computed(function(use): boolean
		return use(layout).row
	end)
	local side = scope:Computed(function(use): Enum.HorizontalAlignment
		return if use(low) then Enum.HorizontalAlignment.Left else Enum.HorizontalAlignment.Center
	end)
	local textSide = scope:Computed(function(use): Enum.TextXAlignment
		return if use(low) then Enum.TextXAlignment.Left else Enum.TextXAlignment.Center
	end)

	local function costTile(s: Scope, order: number, icon: Instance, text: string, short: boolean): Instance
		return s:New("Frame")({
			Name = "Tile",
			LayoutOrder = order,
			Size = UDim2.fromOffset(0, TILE),
			AutomaticSize = Enum.AutomaticSize.X,
			BackgroundColor3 = Theme.Paper.Sunken,
			[Children] = {
				s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				s:New("UIStroke")({ Color = if short then Theme.Badge.Req else Theme.Paper.Rule, Thickness = 1 }),
				s:New("UIPadding")({ PaddingLeft = UDim.new(0, 6), PaddingRight = UDim.new(0, 10) }),
				s:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					VerticalAlignment = Enum.VerticalAlignment.Center,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, 6),
				}),
				icon,
				s:New("TextLabel")({
					LayoutOrder = 2,
					Size = UDim2.fromScale(0, 1),
					AutomaticSize = Enum.AutomaticSize.X,
					BackgroundTransparency = 1,
					Text = text,
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Small,
					TextColor3 = if short then Theme.Paper.Danger else Theme.Paper.Text,
				}),
			},
		})
	end
	-- the gold, then each material with "have/need", red while short
	local costTiles = scope:Computed(function(use, s: Scope): { Instance }
		local c = use(cost)
		if not c then
			return {}
		end
		local out = {
			costTile(
				s,
				1,
				CurrencyIcon(s, { Currency = "gold", Size = UDim2.fromOffset(24, 24), LayoutOrder = 1 }),
				Format.number(c.gold),
				(use(gold) or 0) < c.gold
			),
		}
		for i, material in c.materials do
			local have = count(use(inventory), material.id)
			table.insert(
				out,
				costTile(
					s,
					1 + i,
					ItemSlot(s, {
						SlotId = `view:upgrademat:{material.id}`,
						Item = ItemRoll.makeStack(material.id, 1, `preview:{material.id}`),
						Size = 32,
						LayoutOrder = 1,
					}),
					`{ItemText.get(use, material.id)} {have}/{material.n}`,
					have < material.n
				)
			)
		end
		return out
	end)

	local root = scope:New("Frame")({
		Name = "Upgrade",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = {
			view.ruler,
			-- Left: items
			scope:New("TextLabel")({
				Position = at(listRect),
				Size = UDim2.fromOffset(260, 24),
				BackgroundTransparency = 1,
				Text = Text.T(scope, "smith.upgrade.items"),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			scope:New("ScrollingFrame")({
				Position = UDim2.fromOffset(0, 28),
				Size = scope:Computed(function(use): UDim2
					local size: UDim2 = use(listSize)
					return UDim2.fromOffset(size.X.Offset, size.Y.Offset - 28)
				end),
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
			-- Right: the anvil panel (it flashes with the result and holds the sparks)
			scope:New("Frame")({
				Name = "Anvil",
				Position = at(anvilRect),
				Size = sized(anvilRect),
				BackgroundColor3 = flashColor,
				BackgroundTransparency = scope:Computed(function(use): number
					return 0.6 + use(animatedFlash) * 0.4
				end),
				ClipsDescendants = true,
				[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			}),
			-- Drop target for dragged items
			scope:New("Frame")({
				Name = "Slot",
				Position = at(slotRect),
				Size = sized(slotRect),
				BackgroundTransparency = 1,
				ZIndex = 2,
				[Children] = ItemSlot(scope, {
					SlotId = "smith:upgrade",
					Size = GearLayout.SMITH.slot,
					Item = item,
					Placeholder = "◆",
					PlaceholderArt = UiArt.hudIcon("craft"),
					EmptyTooltip = Text.T(scope, "smith.upgrade.pick"),
				}),
			}),
			-- the name, the comparison, the chance and the cost, the Scroll of Protection: scrolling
			scope:New("ScrollingFrame")({
				Name = "Middle",
				Position = at(middleRect),
				Size = sized(middleRect),
				CanvasSize = UDim2.new(),
				AutomaticCanvasSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				BorderSizePixel = 0,
				ScrollBarThickness = 6,
				ScrollBarImageColor3 = Theme.Brass.Frame,
				ZIndex = 2,
				[Children] = {
					scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }),
					scope:New("UIPadding")({
						PaddingRight = UDim.new(0, 8),
						PaddingLeft = UDim.new(0, Theme.Stroke.Room),
						PaddingTop = UDim.new(0, Theme.Stroke.Room),
					}),
					-- "Rune Sword +5 → +6"
					scope:New("TextLabel")({
						Name = "Name",
						LayoutOrder = 1,
						Size = UDim2.fromScale(1, 0),
						AutomaticSize = Enum.AutomaticSize.Y,
						BackgroundTransparency = 1,
						RichText = true,
						Text = scope:Computed(function(use): string
							local i = use(item)
							if not i then
								return Text.get(use, "smith.upgrade.pick")
							end
							local name = ItemText.get(use, i.id, i.up)
							if not Upgrade.canUpgrade(i) then
								return name
							end
							return `{name} <font color="{GOOD}">→ +{i.up + 1}</font>`
						end),
						TextWrapped = true,
						FontFace = Theme.Fonts.Display,
						TextSize = scope:Computed(function(use): number
							return if use(low) then Theme.TextSize.Body else Theme.TextSize.Large
						end),
						TextColor3 = scope:Computed(function(use): Color3
							local i = use(item)
							return if i then ItemText.rarityName(i.rarity, "paper") else Theme.Paper.TextMuted
						end),
						TextXAlignment = textSide,
					}),
					-- each stat once: "Damage 149 → 156"
					scope:New("TextLabel")({
						Name = "Compare",
						LayoutOrder = 2,
						Size = UDim2.fromScale(1, 0),
						AutomaticSize = Enum.AutomaticSize.Y,
						BackgroundTransparency = 1,
						RichText = true,
						TextWrapped = true,
						Text = scope:Computed(function(use): string
							local i = use(item)
							if not i then
								return ""
							end
							if not Upgrade.canUpgrade(i) then
								return Text.get(use, "smith.upgrade.max")
							end
							local after = statLines(use, i, i.up + 1)
							local lines = {}
							for index, stat in statLines(use, i, i.up) do
								local nextStat = after[index]
								table.insert(
									lines,
									`{stat.label} <b>{stat.value}</b> <font color="{GOOD}">→ <b>{if nextStat
										then nextStat.value
										else ""}</b></font>`
								)
							end
							return table.concat(lines, if use(low) then "  ·  " else "\n")
						end),
						FontFace = Theme.Fonts.Body,
						TextSize = scope:Computed(function(use): number
							return if use(low) then Theme.TextSize.Small else Theme.TextSize.Body
						end),
						TextColor3 = Theme.Paper.Text,
						TextXAlignment = textSide,
						TextYAlignment = Enum.TextYAlignment.Top,
					}),
					-- the chance, then the cost as tiles (side by side on a phone)
					scope:New("Frame")({
						Name = "Odds",
						LayoutOrder = 3,
						Size = UDim2.fromScale(1, 0),
						AutomaticSize = Enum.AutomaticSize.Y,
						BackgroundTransparency = 1,
						Visible = scope:Computed(function(use): boolean
							return use(cost) ~= nil
						end),
						[Children] = {
							scope:New("UIListLayout")({
								FillDirection = scope:Computed(function(use): Enum.FillDirection
									return if use(low)
										then Enum.FillDirection.Horizontal
										else Enum.FillDirection.Vertical
								end),
								HorizontalAlignment = side,
								VerticalAlignment = Enum.VerticalAlignment.Center,
								SortOrder = Enum.SortOrder.LayoutOrder,
								Padding = UDim.new(0, 10),
							}),
							scope:New("TextLabel")({
								Name = "Chance",
								LayoutOrder = 1,
								Size = scope:Computed(function(use): UDim2
									return if use(low) then UDim2.fromOffset(76, TILE) else UDim2.new(1, 0, 0, 60)
								end),
								BackgroundTransparency = 1,
								RichText = true,
								-- the caption before the number where there is room for it
								Text = scope:Computed(function(use): string
									local number = `{use(chance)}%`
									if use(low) then
										return number
									end
									return `<font size="{Theme.TextSize.Body}" color="{Theme.hex(Theme.Paper.TextMuted)}">{Text.get(
										use,
										"smith.upgrade.chance"
									)}</font>  {number}`
								end),
								FontFace = Theme.Fonts.Display,
								TextSize = scope:Computed(function(use): number
									return if use(low) then Theme.TextSize.Title else Theme.TextSize.Hero * 0.75
								end),
								TextColor3 = scope:Computed(function(use): Color3
									local c = use(chance)
									if c >= 70 then
										return Theme.Paper.Success
									elseif c >= 40 then
										return Theme.Paper.Warning
									end
									return Theme.Paper.Danger
								end),
								TextXAlignment = textSide,
							}),
							scope:New("Frame")({
								Name = "Cost",
								LayoutOrder = 2,
								Size = UDim2.fromOffset(0, TILE),
								AutomaticSize = Enum.AutomaticSize.X,
								BackgroundTransparency = 1,
								[Children] = {
									scope:New("UIListLayout")({
										FillDirection = Enum.FillDirection.Horizontal,
										SortOrder = Enum.SortOrder.LayoutOrder,
										Padding = UDim.new(0, 6),
									}),
									costTiles :: any,
								},
							}),
						},
					}),
					-- Protection checkbox
					scope:New("TextButton")({
						Name = "Protect",
						LayoutOrder = 4,
						Visible = scope:Computed(function(use): boolean
							return use(item) ~= nil
						end),
						Size = scope:Computed(function(use): UDim2
							return UDim2.new(1, 0, 0, if use(Device.Touch) then Theme.Size.MinTouch else 36)
						end),
						BackgroundTransparency = 1,
						Text = scope:Computed(function(use): string
							local mark = if use(protect) then "▣" else "□"
							return `{mark}  {Text.get(
								use,
								"smith.upgrade.protect",
								{ count = count(use(inventory), "scroll_protection") }
							)}`
						end),
						TextWrapped = true,
						FontFace = Theme.Fonts.BodyMedium,
						TextSize = Theme.TextSize.Body,
						-- without a scroll there is nothing to switch on
						TextColor3 = scope:Computed(function(use): Color3
							return if count(use(inventory), "scroll_protection") > 0
								then Theme.Paper.Text
								else Theme.Paper.TextMuted
						end),
						TextXAlignment = textSide,
						[OnEvent("Activated")] = function()
							if count(Fusion.peek(inventory), "scroll_protection") < 1 and not Fusion.peek(protect) then
								return
							end
							Sounds.play("click")
							protect:set(not Fusion.peek(protect))
						end,
					}),
				},
			}),
			scope:New("TextLabel")({
				Name = "Result",
				Position = at(resultRect),
				Size = sized(resultRect),
				BackgroundTransparency = 1,
				ZIndex = 2,
				Text = resultText,
				TextWrapped = true,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = scope:Computed(function(use): Color3
					local p = use(phase)
					if p == "success" then
						return Theme.Paper.Heading
					elseif p == "fail" then
						return Theme.Paper.Danger
					end
					return Theme.Paper.Link
				end),
			}),
		},
	})
	view.watch(root)
	anvil = root:FindFirstChild("Anvil") :: Frame?
	return {
		View = root,
		-- "Ulepsz" in the window's footer, as wide as the anvil above it (right-aligned like the anvil)
		Footer = Button(scope, {
			Size = sized(buttonRect),
			Variant = "primary",
			Text = scope:Computed(function(use): string
				local p = use(phase)
				return Text.get(use, if p == "idle" then "smith.upgrade.button" else "smith.upgrade.again")
			end),
			Disabled = scope:Computed(function(use): boolean
				local i = use(item)
				return i == nil or not Upgrade.canUpgrade(i) or not use(payable) or use(phase) == "forging"
			end),
			OnClick = doUpgrade,
		}),
	}
end

return Upgrade_
