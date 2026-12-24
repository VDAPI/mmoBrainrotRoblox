--!strict
-- Primary stats with +/- buttons (DESIGN §4.3). Points are reserved locally (pending) and sent together
-- with "Confirm"; holding + or - repeats faster. The pending values feed a live preview of derived stats.
-- FIX 2026-10-09: every stat says what one point gives (numbers from Data/Stats.Formula).
-- S54: DEX crit, speed and dodge per point at the current character level (StatCalc.dexFactor).
-- S58 (ROZWOJ 2.11): "Spend as the path suggests" adds the free points to the reservation by the plan of the leading
-- direction (S138, Logic/Paths.mainOf; or the class, Logic/Paths.statPlan; split by Logic/StatPlan.suggest); the
-- player confirms as usual. A line below the buttons names the plan.
-- Owner 2026-10-21 (too many detailed descriptions): under a stat one short line of what it raises (stat.<id>.short),
-- the numbers per point behind the "i" next to its name.
-- UI plan phase 3 (Studio review 2026-10-31): the buttons show only with free points, "Spend as the path suggests" and
-- its plan line only with a plan to follow (Logic/CharacterSections.suggestShown).
-- Owner 2026-11-10 (the window's tabs are gone, the statistics fold in a section): `Compact` for a narrow column (the
-- backpack window's left column on a small phone): the controls stand under the stat's name (its short line goes, the
-- "i" keeps the details) and "Spend as the path suggests" gets a line of its own.
-- Owner 2026-11-10 (UI plan: "bardzo dużo napisów"): one line per stat, "Siła 24", with what it raises and the numbers
-- per point behind its "i" (no line under the name); the − / + buttons and "Wolne punkty" only while there are free
-- points to spend (the row is then tall enough for the buttons), so a character without points reads five short lines.
-- Review 2026-11-10: the name takes what the controls leave in either state (CharacterSections.statControls), so it
-- stands at the column's edge without points too; on touch "Anuluj", "Zatwierdź" and the suggestion are 44 high.
-- Audyt R01 postac-okno P4 (owner 2026-12-15, Logic/StatInsight): a ★ before the stats of the direction's plan (a slot
-- every row keeps, so the names start in one line), a grey note under a stat the weapon does not use while there are
-- points ("Twoja broń z niej nie korzysta: tylko pancerz."), the reserved points' effect over the buttons ("Skutek:
-- Atak fizyczny +5 (+3%) · Życie +12 · Moc +40"), "Rozdaj wg kierunku" (was "ścieżki") and the switch "Rozdawaj sam
-- przy awansie" (character.autoStats, SetAutoStats; on below Data/CharacterPower.autoStatsUntil, then one question).
-- The value ends at the row's right edge, like the derived list's (owner: "liczby równo do prawej").

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Button = require(script.Parent.Parent.Parent.Components.Button)
local CharacterPower = require(ReplicatedStorage.Shared.Logic.CharacterPower)
local CharacterSections = require(ReplicatedStorage.Shared.Logic.CharacterSections)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.Parent.Parent.Components.InfoTip)
local Net = require(ReplicatedStorage.Shared.Net)
local Paths = require(ReplicatedStorage.Shared.Logic.Paths)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.Parent.State)
local StatCalc = require(ReplicatedStorage.Shared.Logic.StatCalc)
local StatInsight = require(ReplicatedStorage.Shared.Logic.StatInsight)
local StatPlan = require(ReplicatedStorage.Shared.Logic.StatPlan)
local StatPreview = require(script.Parent.StatPreview)
local Stats = require(ReplicatedStorage.Shared.Data.Stats)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Parent.Components.Toast)
local Toggle = require(script.Parent.Parent.Parent.Components.Toggle)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>
type PlanInfo = { plan: StatPlan.Plan, pathKey: string? }

export type Props = {
	-- { str, dex, int, vit } points reserved but not yet confirmed.
	Pending: Fusion.Value<{ [string]: number }>,
	Compact: boolean?, -- a narrow column: the controls under the name
	Touch: boolean?, -- touch targets: the buttons under the stats 44 high (UI-ZASADY: ButtonHeightSmall only on PC)
	Preview: StatPreview.Preview?, -- the derived values with the reservation (the effect line, P4)
}

local HOLD_DELAY = 0.35
local ROW = CharacterSections.STAT_ROW
local ROW_HEIGHT = ROW.button -- a row with free points: the − / + buttons are square
local VALUE_WIDTH = ROW.value
local HEAD_HEIGHT = 24
local LINE_HEIGHT = 32 -- a stat's row without free points: the name and the value on one line (Theme PanelLine)
local STAR_WIDTH = 18 -- P4: the ★ slot before every name
local ROW_PAD = 6 -- the derived list's rows' side room (DerivedList ROW_PAD): the values end in one line
local EFFECT_LIMIT = 4 -- P4: the most rows the effect line lists (and the power)

-- What one point of a stat gives, as arguments of "stat.<id>.desc" (Data/Stats.Formula).
local function pct(value: number): string
	return string.format("%g", math.floor(value * 1000 + 0.5) / 1000)
end
local F = Stats.Formula
-- DEX crit, speed and dodge depend on the character level and are built in the component.
local DESC_ARGS: { [string]: Text.ArgsIn } = {
	str = { phys = pct(F.physPerStat * 100), armor = pct(F.armorPerStr) },
	int = { mag = pct(F.magPerInt * 100), mana = pct(F.manaPerInt), mres = pct(F.mresPerInt) },
	vit = { hp = pct(F.hpPerVit), armor = pct(F.armorPerVit), mres = pct(F.mresPerVit) },
}

local function total(pending: { [string]: number }): number
	local sum = 0
	for _, v in pending do
		sum += v
	end
	return sum
end

-- A +/- button that repeats while held (accelerating).
local function stepButton(
	scope: Scope,
	glyph: string,
	layoutOrder: number,
	step: () -> boolean,
	enabled: Fusion.UsedAs<boolean>,
	visible: Fusion.UsedAs<boolean>
): Instance
	local holding = 0
	local function startHold()
		holding += 1
		local token = holding
		if not step() then
			return
		end
		task.delay(HOLD_DELAY, function()
			local interval = 0.12
			while holding == token do
				if not step() then
					break
				end
				task.wait(interval)
				interval = math.max(0.03, interval * 0.85)
			end
		end)
	end
	local function stopHold()
		holding += 1
	end
	table.insert(scope, stopHold)

	return scope:New("TextButton")({
		Name = glyph,
		LayoutOrder = layoutOrder,
		Visible = visible,
		Size = UDim2.fromOffset(ROW_HEIGHT, ROW_HEIGHT),
		AutoButtonColor = false,
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = scope:Computed(function(use): number
			return if use(enabled) then 0 else 0.6
		end),
		Text = glyph,
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Large,
		TextColor3 = scope:Computed(function(use): Color3
			return if use(enabled) then Theme.Paper.Heading else Theme.Paper.TextMuted
		end),
		[OnEvent("InputBegan")] = function(input: InputObject)
			if
				input.UserInputType == Enum.UserInputType.MouseButton1
				or input.UserInputType == Enum.UserInputType.Touch
			then
				startHold()
			end
		end,
		[OnEvent("InputEnded")] = function(input: InputObject)
			if
				input.UserInputType == Enum.UserInputType.MouseButton1
				or input.UserInputType == Enum.UserInputType.Touch
			then
				stopHold()
			end
		end,
		[OnEvent("MouseLeave")] = stopHold,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = Theme.Paper.Rule,
			}),
		},
	})
end

local function StatAllocator(scope: Scope, props: Props): Instance
	local pending = props.Pending
	local statPoints = State.Value({ "character", "statPoints" })
	local stats = State.Value({ "character", "stats" })
	local primary = State.Value({ "derived", "primary" })
	local busy = scope:Value(false)
	local level = State.Value({ "character", "level" })
	local classId = State.Value({ "character", "class" })
	local pathState = State.Value({ "character", "path" })

	-- The plan of the leading direction (S138), else of the class; nil without a class or with an empty plan.
	local planInfo = scope:Computed(function(use): PlanInfo?
		local c = use(classId)
		if type(c) ~= "string" or Classes.get(c) == nil then
			return nil
		end
		local plan, def = Paths.statPlan({ class = c, level = 1, path = use(pathState) } :: any)
		if next(plan) == nil then
			return nil
		end
		return { plan = plan, pathKey = if def then def.nameKey else nil }
	end)

	-- P4: the class's attack kind, its resource and whether the weapon in hand is ranged (Logic/StatInsight).
	local derived = State.Value({ "derived" })
	local classKind = scope:Computed(function(use): StatInsight.Kind
		local class = Classes.get(use(classId) or "")
		local kind: StatInsight.Kind = if class and class.basicAttack.kind == "magic" then "magic" else "phys"
		return kind
	end)
	local ranged = scope:Computed(function(use): boolean
		local d = use(derived)
		local weapon = if type(d) == "table" then d.weapon else nil
		if type(weapon) == "table" then
			return weapon.ranged == true
		end
		local class = Classes.get(use(classId) or "")
		return class ~= nil and class.basicAttack.ranged == true
	end)
	local function markOf(id: string): Fusion.Computed<string?>
		return scope:Computed(function(use): string?
			local info = use(planInfo)
			return StatInsight.pointMark(id, if info then info.plan else {}, use(classKind), use(ranged))
		end)
	end
	-- P4: points by the plan on level-up (the choice, or below the level without one) and the one question after it
	local autoChoice = State.Value({ "character", "autoStats" })
	local auto = scope:Computed(function(use): { on: boolean, asks: boolean }
		local choice = use(autoChoice)
		local L = use(level)
		local on, asks = CharacterPower.autoStats(
			if type(choice) == "boolean" then choice else nil,
			if type(L) == "number" then L else 1
		)
		return { on = on, asks = asks }
	end)
	local autoValue = scope:Value(Fusion.peek(auto).on)
	scope:Observer(auto):onChange(function()
		autoValue:set(Fusion.peek(auto).on)
	end)
	local function setAuto(on: boolean)
		autoValue:set(on)
		Net.Send("SetAutoStats", on)
	end

	-- What one DEX point gives at the current level: ranged damage in full, crit, speed and dodge rated (S54).
	local function ratedDex(perPoint: number): Fusion.Computed<string>
		return scope:Computed(function(use): string
			local L = use(level)
			return pct(perPoint * StatCalc.dexFactor(if type(L) == "number" then L else 1))
		end)
	end
	local descArgs: { [string]: Text.ArgsIn } = table.clone(DESC_ARGS)
	descArgs.dex = {
		phys = pct(F.physPerStat * 100),
		crit = ratedDex(F.critPerDex),
		speed = ratedDex(F.atkSpeedPerDex * 100),
		dodge = ratedDex(F.dodgePerDex),
	}

	local hasPoints = scope:Computed(function(use): boolean
		local n = use(statPoints)
		return type(n) == "number" and n > 0
	end)
	-- owner 2026-11-10: the − / + buttons only with free points (a reservation needs them, and it needs points)
	local controlsOn = hasPoints
	local suggestOn = scope:Computed(function(use): boolean
		local n = use(statPoints)
		return CharacterSections.suggestShown(if type(n) == "number" then n else nil, use(planInfo) ~= nil)
	end)
	local compact = props.Compact == true
	local buttonHeight = if props.Touch then Theme.Size.MinTouch else Theme.Size.ButtonHeightSmall
	-- the share of the row: Cancel, the suggestion, Confirm (without the suggestion, or with it on its own line in a
	-- compact column, Cancel and Confirm take it all)
	local function share(withSuggest: number, without: number): Fusion.Computed<UDim2>
		return scope:Computed(function(use): UDim2
			local three = use(suggestOn) and not compact
			return UDim2.new(if three then withSuggest else without, -Theme.Padding.Small * 2 / 3, 1, 0)
		end)
	end

	local available = scope:Computed(function(use): number
		local points = use(statPoints)
		return (if type(points) == "number" then points else 0) - total(use(pending))
	end)

	local function change(id: string, delta: number): boolean
		local current = table.clone(Fusion.peek(pending))
		local value = (current[id] or 0) + delta
		if value < 0 or (delta > 0 and Fusion.peek(available) <= 0) then
			return false
		end
		current[id] = if value == 0 then nil :: any else value
		pending:set(current)
		Sounds.play("click")
		return true
	end

	-- Adds the rest of the free points by the plan; the player's own reservations stay.
	local function suggest()
		local info = Fusion.peek(planInfo)
		local free = Fusion.peek(available)
		local class = Classes.get(Fusion.peek(classId) or "")
		if Fusion.peek(busy) or free <= 0 or info == nil or class == nil then
			return
		end
		local reserved = Fusion.peek(pending)
		local current: { [string]: number } = {}
		local base = State.Get({ "character", "stats" })
		for _, id in Stats.primary do
			current[id] = (if type(base) == "table" then base[id] or 0 else 0) + (reserved[id] or 0)
		end
		local adds = StatPlan.suggest(info.plan, class.startStats :: any, current, free)
		local nextPending = table.clone(reserved)
		for id, n in adds do
			nextPending[id] = (nextPending[id] or 0) + n
		end
		pending:set(nextPending)
		Sounds.play("click")
	end

	local function confirm()
		local request = Fusion.peek(pending)
		if total(request) <= 0 or Fusion.peek(busy) then
			return
		end
		busy:set(true)
		task.spawn(function()
			-- the set the points were reserved in: the server rejects them after a switch still in flight (S58 F3)
			local slot = if State.Get({ "character", "buildSlot" }) == 2 then 2 else 1
			local ok, err = Net.Invoke("AllocateStats", request, slot)
			busy:set(false)
			if ok then
				pending:set({})
				Toast.push(Text.now("character.statsSaved"), "success")
			else
				Toast.push(Text.now(err or "error.internal"), "error")
			end
		end)
	end

	-- P4: the reserved points' effect, the attack also in % and the power (both without the gear's legendary effects,
	-- which the reservation does not move)
	local effectLine = scope:Computed(function(use): string
		local p = if props.Preview then use(props.Preview) else nil
		local d = use(derived)
		if p == nil or type(d) ~= "table" or type(d.values) ~= "table" then
			return ""
		end
		local class = Classes.get(use(classId) or "")
		local resource: StatInsight.Resource? = if class then class.resource :: any else nil
		local kind = use(classKind)
		local mark = Text.get(use, "format.decimal")
		local parts: { string } = {}
		for _, change in StatInsight.pendingEffects(d.values, p, kind, resource, EFFECT_LIMIT) do
			local def = Stats.get(change.id)
			if def then
				local text = CharacterSections.statPart(change.delta, def.format == "pct", mark)
				if change.pct then
					text ..= ` ({CharacterSections.statPart(change.pct, true, mark)})`
				end
				table.insert(parts, `{Text.get(use, def.nameKey)} {text}`)
			end
		end
		local L = use(level)
		local lvl = if type(L) == "number" then L else 1
		local magic = kind == "magic"
		local delta = CharacterPower.of(lvl, p, nil, magic) - CharacterPower.of(lvl, d.values, nil, magic)
		if delta ~= 0 then
			local signed = if delta > 0 then `+{StatInsight.whole(delta)}` else StatInsight.whole(delta)
			table.insert(parts, Text.get(use, "character.effect.power", { delta = signed }))
		end
		if #parts == 0 then
			return ""
		end
		return Text.get(use, "character.effect", { list = table.concat(parts, " · ") })
	end)

	local rows = {}
	for index, id in Stats.primary do
		local added = scope:Computed(function(use): number
			return use(pending)[id] or 0
		end)
		local mark = markOf(id)
		local weak = scope:Computed(function(use): boolean
			return use(mark) == "weak" and use(controlsOn)
		end)
		-- the name with its "i" on one line (compact: the controls under it while there are points); in a wide column it
		-- takes what the controls leave, so the row is filled and the name starts at its left edge with or without them
		local label = scope:New("Frame")({
			Name = "Label",
			LayoutOrder = 1,
			Size = if compact
				then UDim2.new(1, 0, 0, HEAD_HEIGHT)
				else scope:Computed(function(use): UDim2
					return UDim2.new(1, -CharacterSections.statControls(use(controlsOn)), 1, 0)
				end),
			BackgroundTransparency = 1,
			[Children] = {
				scope:New("Frame")({
					Name = "Head",
					AnchorPoint = Vector2.new(0, 0.5),
					Position = UDim2.fromScale(0, 0.5),
					Size = UDim2.new(1, 0, 0, HEAD_HEIGHT),
					BackgroundTransparency = 1,
					[Children] = {
						scope:New("UIListLayout")({
							FillDirection = Enum.FillDirection.Horizontal,
							VerticalAlignment = Enum.VerticalAlignment.Center,
							SortOrder = Enum.SortOrder.LayoutOrder,
							Padding = UDim.new(0, 6),
						}),
						-- P4: the ★ of the plan's stats; the slot stays empty on the others, so the names start in one line
						ArtIcon(scope, {
							Name = "Star",
							LayoutOrder = 0,
							Size = UDim2.fromOffset(STAR_WIDTH, STAR_WIDTH),
							Key = scope:Computed(function(use): string?
								return if use(mark) == "main" then UiArt.hudIcon("star") else nil
							end),
							Glyph = scope:Computed(function(use): string
								return if use(mark) == "main" then "★" else ""
							end),
							GlyphColor = Theme.Paper.Accent,
							Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Body },
						}),
						scope:New("TextLabel")({
							Name = "Name",
							LayoutOrder = 1,
							Size = UDim2.fromScale(0, 1),
							AutomaticSize = Enum.AutomaticSize.X,
							BackgroundTransparency = 1,
							Text = Text.T(scope, `stat.{id}`),
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Body,
							-- a stat the weapon does not use is grey while points wait (its note under the row)
							TextColor3 = scope:Computed(function(use): Color3
								return if use(weak) then Theme.Paper.TextMuted else Theme.Paper.Text
							end),
							TextXAlignment = Enum.TextXAlignment.Left,
						}),
						-- owner 2026-10-21 / 2026-11-10: what the stat raises and what one point gives, with the numbers
						InfoTip.new(scope, {
							LayoutOrder = 2,
							Title = Text.T(scope, `stat.{id}`),
							Text = scope:Computed(function(use): string
								local raises = Text.get(use, `stat.{id}.short`)
								local text = `{raises}\n{Text.get(use, `stat.{id}.desc`, descArgs[id])}`
								if use(mark) == "main" then
									return `{Text.get(use, "character.points.main")}\n{text}`
								end
								return text
							end),
						}),
					},
				}),
			},
		})
		-- in a wide column the name is in this list too (from the left); a compact row's controls have their own frame,
		-- on the right under the name
		local controls: { Instance } = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				HorizontalAlignment = if compact then Enum.HorizontalAlignment.Right else Enum.HorizontalAlignment.Left,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, ROW.gap),
			}),
			stepButton(
				scope,
				"−",
				2,
				function()
					return change(id, -1)
				end,
				scope:Computed(function(use): boolean
					return use(added) > 0
				end),
				controlsOn
			),
			scope:New("TextLabel")({
				Name = "Value",
				LayoutOrder = 3,
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(VALUE_WIDTH, if use(controlsOn) then ROW_HEIGHT else LINE_HEIGHT)
				end),
				BackgroundTransparency = 1,
				RichText = true,
				Text = scope:Computed(function(use): string
					local final = use(primary)
					local base = use(stats)
					local shown = if type(final) == "table"
						then final[id]
						elseif type(base) == "table" then base[id]
						else 0
					local plus = use(added)
					if plus > 0 then
						return `{shown + plus} <font color="{Theme.hex(Theme.Paper.Success)}">(+{plus})</font>`
					end
					return tostring(shown)
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Large,
				TextColor3 = Theme.Paper.Heading,
				TextXAlignment = Enum.TextXAlignment.Right, -- owner 2026-12-15: the numbers end in one line
			}),
			stepButton(
				scope,
				"+",
				4,
				function()
					return change(id, 1)
				end,
				scope:Computed(function(use): boolean
					return use(available) > 0
				end),
				controlsOn
			),
		}
		local row = if compact
			then scope:New("Frame")({
				Name = "Row",
				LayoutOrder = 1,
				Size = scope:Computed(function(use): UDim2
					-- the controls under the name only while there are points; else the value on the name's line
					return UDim2.new(
						1,
						0,
						0,
						if use(controlsOn) then HEAD_HEIGHT + Theme.Padding.Tiny + ROW_HEIGHT else LINE_HEIGHT
					)
				end),
				BackgroundTransparency = 1,
				[Children] = {
					label,
					scope:New("Frame")({
						Name = "Controls",
						AnchorPoint = Vector2.new(0, 1),
						Position = UDim2.fromScale(0, 1),
						Size = scope:Computed(function(use): UDim2
							return UDim2.new(1, 0, 0, if use(controlsOn) then ROW_HEIGHT else LINE_HEIGHT)
						end),
						BackgroundTransparency = 1,
						[Children] = controls,
					}),
				},
			})
			else scope:New("Frame")({
				Name = "Row",
				LayoutOrder = 1,
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, 0, 0, if use(controlsOn) then ROW_HEIGHT else LINE_HEIGHT)
				end),
				BackgroundTransparency = 1,
				[Children] = { label, controls :: any },
			})
		-- the row, and under it while points wait the note of a stat the weapon does not use (P4)
		table.insert(
			rows,
			scope:New("Frame")({
				Name = id,
				LayoutOrder = index,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder }),
					scope:New("UIPadding")({
						PaddingLeft = UDim.new(0, ROW_PAD),
						PaddingRight = UDim.new(0, ROW_PAD),
					}),
					row,
					scope:New("TextLabel")({
						Name = "Note",
						LayoutOrder = 2,
						Visible = weak,
						Size = UDim2.fromScale(1, 0),
						AutomaticSize = Enum.AutomaticSize.Y,
						BackgroundTransparency = 1,
						Text = scope:Computed(function(use): string
							return if use(weak) then Text.get(use, `character.weak.{id}`) else ""
						end),
						TextWrapped = true,
						FontFace = Theme.Fonts.Body,
						TextSize = Theme.TextSize.Caption,
						TextColor3 = Theme.Paper.Warning,
						TextXAlignment = Enum.TextXAlignment.Left,
						[Children] = scope:New("UIPadding")({ PaddingLeft = UDim.new(0, STAR_WIDTH + 6) }),
					}),
				},
			})
		)
	end

	-- "Spend as the path suggests": between Cancel and Confirm, or on a line of its own in a compact column
	local suggestButton = Button(scope, {
		LayoutOrder = 2,
		Text = Text.T(scope, "character.suggest"),
		Variant = "secondary",
		TextSize = Theme.TextSize.Small,
		Size = if compact
			then UDim2.new(1, 0, 0, buttonHeight)
			else UDim2.new(0.42, -Theme.Padding.Small * 2 / 3, 1, 0),
		Visible = suggestOn,
		Disabled = scope:Computed(function(use): boolean
			return use(planInfo) == nil or use(available) <= 0 or use(busy)
		end),
		OnClick = suggest,
	})

	return scope:New("Frame")({
		Name = "StatAllocator",
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, Theme.Padding.Tiny),
			}),
			rows :: any,
			scope:New("TextLabel")({
				Name = "Points",
				LayoutOrder = 9,
				Size = UDim2.new(1, 0, 0, 30),
				BackgroundTransparency = 1,
				Visible = hasPoints, -- owner 2026-11-10: "Wolne punkty" only with points to spend
				Text = scope:Computed(function(use): string
					return Text.get(use, "character.pointsLeft", { points = use(available) })
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = scope:Computed(function(use): Color3
					return if use(available) > 0 then Theme.Paper.Success else Theme.Paper.TextMuted
				end),
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			-- P4: what the reserved points change ("Skutek: Atak fizyczny +5 (+3%) · Życie +12 · Moc +40")
			scope:New("TextLabel")({
				Name = "Effect",
				LayoutOrder = 10,
				Visible = scope:Computed(function(use): boolean
					return use(effectLine) ~= ""
				end),
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundColor3 = Theme.Paper.Sunken,
				BackgroundTransparency = 0.3,
				Text = effectLine,
				TextWrapped = true,
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Success,
				TextXAlignment = Enum.TextXAlignment.Left,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIPadding")({
						PaddingLeft = UDim.new(0, 8),
						PaddingRight = UDim.new(0, 8),
						PaddingTop = UDim.new(0, 4),
						PaddingBottom = UDim.new(0, 4),
					}),
				},
			}),
			scope:New("Frame")({
				Name = "Buttons",
				LayoutOrder = 11,
				Size = UDim2.new(1, 0, 0, buttonHeight),
				BackgroundTransparency = 1,
				Visible = hasPoints,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, Theme.Padding.Small),
					}),
					Button(scope, {
						LayoutOrder = 1,
						Text = Text.T(scope, "common.cancel"),
						Variant = "ghost",
						Size = share(0.24, 0.4),
						Disabled = scope:Computed(function(use): boolean
							return total(use(pending)) == 0 or use(busy)
						end),
						OnClick = function()
							pending:set({})
						end,
					}),
					if compact then {} :: any else suggestButton,
					Button(scope, {
						LayoutOrder = 3,
						Text = Text.T(scope, "common.confirm"),
						Variant = "primary",
						Size = share(0.34, 0.6),
						Disabled = scope:Computed(function(use): boolean
							return total(use(pending)) == 0 or use(busy)
						end),
						OnClick = confirm,
					}),
				},
			}),
			if compact
				then scope:New("Frame")({
					Name = "Suggest",
					LayoutOrder = 12,
					Size = UDim2.new(1, 0, 0, buttonHeight),
					BackgroundTransparency = 1,
					Visible = suggestOn,
					[Children] = suggestButton,
				})
				else {} :: any,
			scope:New("TextLabel")({
				Name = "Plan",
				LayoutOrder = 13,
				Size = UDim2.new(1, 0, 0, 20),
				BackgroundTransparency = 1,
				Visible = suggestOn,
				Text = scope:Computed(function(use): string
					local info = use(planInfo)
					if info == nil then
						return ""
					end
					local parts: { string } = {}
					for _, id in Stats.primary do
						local w = info.plan[id]
						if w then
							table.insert(parts, `{Text.get(use, "stat." .. id)} {w}`)
						end
					end
					local plan = table.concat(parts, " · ")
					if info.pathKey then
						return Text.get(use, "character.plan.path", { path = Text.get(use, info.pathKey), plan = plan })
					end
					return Text.get(use, "character.plan.class", { plan = plan })
				end),
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			-- P4: "Rozdawaj sam przy awansie" while there are points or it is on (it must be possible to turn it off)
			scope:New("Frame")({
				Name = "Auto",
				LayoutOrder = 14,
				Visible = scope:Computed(function(use): boolean
					local a = use(auto)
					return not a.asks and (a.on or use(hasPoints))
				end),
				Size = UDim2.new(1, 0, 0, buttonHeight),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, Theme.Padding.Small),
					}),
					Toggle(scope, {
						LayoutOrder = 1,
						Value = autoValue,
						Label = Text.T(scope, "character.auto"),
						Size = UDim2.new(1, -40, 1, 0),
						OnChange = setAuto,
					}),
					InfoTip.new(scope, {
						LayoutOrder = 2,
						Title = Text.T(scope, "character.auto"),
						Text = Text.T(scope, "character.auto.info"),
					}),
				},
			}),
			-- the one question from Data/CharacterPower.autoStatsUntil (owner question 2, recommendation accepted)
			scope:New("Frame")({
				Name = "AutoAsk",
				LayoutOrder = 15,
				Visible = scope:Computed(function(use): boolean
					return use(auto).asks
				end),
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, Theme.Padding.Tiny),
					}),
					scope:New("TextLabel")({
						Name = "Question",
						LayoutOrder = 1,
						Size = UDim2.fromScale(1, 0),
						AutomaticSize = Enum.AutomaticSize.Y,
						BackgroundTransparency = 1,
						Text = Text.T(scope, "character.auto.ask"),
						TextWrapped = true,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.Heading,
						TextXAlignment = Enum.TextXAlignment.Left,
					}),
					scope:New("Frame")({
						Name = "Answers",
						LayoutOrder = 2,
						Size = UDim2.new(1, 0, 0, buttonHeight),
						BackgroundTransparency = 1,
						[Children] = {
							scope:New("UIListLayout")({
								FillDirection = Enum.FillDirection.Horizontal,
								SortOrder = Enum.SortOrder.LayoutOrder,
								Padding = UDim.new(0, Theme.Padding.Small),
							}),
							Button(scope, {
								LayoutOrder = 1,
								Text = Text.T(scope, "character.auto.yes"),
								Variant = "primary",
								Size = UDim2.new(0.5, -Theme.Padding.Small / 2, 1, 0),
								OnClick = function()
									setAuto(true)
								end,
							}),
							Button(scope, {
								LayoutOrder = 2,
								Text = Text.T(scope, "character.auto.no"),
								Variant = "secondary",
								Size = UDim2.new(0.5, -Theme.Padding.Small / 2, 1, 0),
								OnClick = function()
									setAuto(false)
								end,
							}),
						},
					}),
				},
			}),
		},
	})
end

return StatAllocator
