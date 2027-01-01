--!strict
-- Header row of the skills window (S59, ROZWOJ 4): the build set switch of S58 ("Set 1 / Set 2", "Copy").
-- S139 (DESIGN-18 §12): on a pool tab the free skill points of the shown pool (green while a rank can be bought), the
-- reservation ("Confirm (+3)") and "Cancel" (PC; the phone pins them to the bottom of the screen); on
-- the directions tab the free talent points (green while a node can be bought) and the leading direction ("Leading
-- direction: <name>" or "none (12 points in one direction)", Logic/PathView.leading; the phone shows it under the
-- directions switch, PathTab). PC 44 px with 32 px buttons, phone 52 px with 44 px.
-- Owner 2026-11-10 (UI plan, "niektóre rzeczy zasłaniają inne"): the directions tab needed about 1046 px of 876, so
-- the capstone ran past the window's edge and the points lost their number. Now the labels share what the set switch
-- leaves (each shrinks, UIFlexItem, instead of a fixed maximum), the texts are short ("Punkty kierunków: 3",
-- "Prowadzi: <name>" or "Prowadzi: brak" with the rule behind its "i"), the capstone shows only once there is one,
-- and the set switch is narrower here (88-px buttons).
-- Review 2026-11-11: with "Zwieńczenie: <name>" the PC row still needed up to 1005 px of 876 (mostly the leading
-- direction's name twice) and the points shrank to "Punkty kierunk…". The capstone now stands under the directions
-- switch on PC too (PathTab), and the points never shrink; tests/gearlayout.spec measures the row for every direction.
-- Audit R01 okno-umiejetnosci P5 (2026-12-16): one counter: the free points of a pool and of the tree 2.0 stand only on
-- their tab ("+N", TabBar); the header keeps the set switch and the reservation's buttons.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ActionMenu = require(script.Parent.Parent.Parent.Components.ActionMenu)
local Actions = require(script.Parent.Actions)
local BuildSetSwitch = require(script.Parent.Parent.Parent.Components.BuildSetSwitch)
local Button = require(script.Parent.Parent.Parent.Components.Button)
local Context = require(script.Parent.Context)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.Parent.Parent.Components.InfoTip)
local PathData = require(ReplicatedStorage.Shared.Data.Paths)
local PathView = require(ReplicatedStorage.Shared.Logic.PathView)
local Paths = require(ReplicatedStorage.Shared.Logic.Paths)
local SkillPools = require(ReplicatedStorage.Shared.Logic.SkillPools)
local Progression = require(ReplicatedStorage.Shared.Data.Progression)
local Text = require(script.Parent.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Parent.Theme)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local Header = {}

Header.HEIGHT = 44

local CONFIRM_W = 150
local CANCEL_W = 100
local SUGGEST_W = 172 -- "Spend as suggested"
-- a phone: one row over the bar, right of the tree (2027-01-01: it was two; the skill's card has the other)
Header.HEIGHT_TOUCH = Theme.Size.MinTouch
local SET_TOUCH = 104
local SET_W = 88 -- the set switch's buttons here, 96 elsewhere
local OPTIONS_W = 104 -- "Options": copy the set, the reset (and on a phone the suggested spending)

-- What "Options" opens (Components/ActionMenu): what is done once in a while, off the row.
function Header.options(ctx: Context.Ctx, actions: Actions.Actions, touch: boolean): { ActionMenu.Option }
	local c: any = Fusion.peek(ctx.character)
	local out: { ActionMenu.Option } = {}
	if not c then
		return out
	end
	local view = Fusion.peek(ctx.poolView)
	local onPools = Fusion.peek(ctx.onPools)
	if touch and onPools and view and view.free > 0 then
		table.insert(out, { label = Text.now("skills.points.suggest"), variant = "primary", run = actions.suggest })
	end
	table.insert(out, {
		label = Text.now("buildset.copy.to", { n = Actions.otherSet() }),
		run = actions.copySet,
	})
	if onPools then
		-- free below Progression.freeRespecLevel or with respecFree; S138: else with a Scroll of Skill Renewal (without
		-- one the server says so)
		local free = c.respecFree == true or c.level < Progression.freeRespecLevel
		table.insert(out, {
			label = Text.now(if free then "skills.points.resetFree" else "skills.points.resetScroll"),
			run = actions.resetSkills,
			separated = true,
		})
	end
	return out
end

function Header.new(scope: Scope, ctx: Context.Ctx, actions: Actions.Actions, touch: boolean): Instance
	local buttonHeight = if touch then Theme.Size.MinTouch else 32
	-- a label as wide as its text, shrinking (and cut at its end) only when the row runs out of room; `whole` never
	-- shrinks (the free points keep their number)
	local function label(s: Scope, order: number, text: string, color: Color3, whole: boolean?): Instance
		return s:New("TextLabel")({
			LayoutOrder = order,
			BackgroundTransparency = 1,
			-- measured (UI/TextMeasure): AutomaticSize rounded it a pixel short under the UI scale ("…")
			Size = s:Computed(function(use): UDim2
				return UDim2.fromOffset(TextMeasure.width(use, text, Theme.Fonts.BodyBold, Theme.TextSize.Small), 22)
			end),
			Text = text,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Small,
			TextColor3 = color,
			TextXAlignment = Enum.TextXAlignment.Left,
			TextTruncate = Enum.TextTruncate.AtEnd,
			[Children] = if whole then nil else s:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Shrink }),
		})
	end
	local items = scope:Computed(function(use, s: Scope): { Instance }
		local c: any = use(ctx.character)
		if not c then
			return {}
		end
		local out: { Instance } = {}
		if use(ctx.onPools) then
			local view = use(ctx.poolView)
			local pool = use(ctx.pool)
			local def = if pool then SkillPools.def(c.class, pool) else nil
			if not view or not def then
				return out
			end
			-- "Spend as the pool suggests"; a phone has it in "Options" (Header.menu), its row is the skill's card's
			if not touch then
				table.insert(
					out,
					Button(s, {
						LayoutOrder = 2,
						Size = UDim2.fromOffset(SUGGEST_W, buttonHeight),
						Variant = "secondary",
						TextSize = Theme.TextSize.Small,
						Text = Text.get(use, "skills.points.suggest"),
						Disabled = view.free <= 0,
						OnClick = actions.suggest,
					})
				)
			end
			-- audit R01 P5 (2026-12-16): the free points stand only on the tab ("+N", TabBar), not here again
			-- the reservation and its buttons (PC; the phone pins them to the bottom)
			if view.reserved > 0 and not touch then
				table.insert(
					out,
					Button(s, {
						LayoutOrder = 4,
						Size = UDim2.fromOffset(CONFIRM_W, buttonHeight),
						Variant = "primary",
						TextSize = Theme.TextSize.Small,
						Text = Text.get(use, "skills.points.confirmN", { n = view.reserved }),
						OnClick = actions.confirmRanks,
					})
				)
				table.insert(
					out,
					Button(s, {
						LayoutOrder = 5,
						Size = UDim2.fromOffset(CANCEL_W, buttonHeight),
						Variant = "ghost",
						TextSize = Theme.TextSize.Small,
						Text = Text.get(use, "common.cancel"),
						OnClick = actions.cancelRanks,
					})
				)
			end
			return out
		end
		-- the directions tab
		local attention = use(ctx.attention)
		-- drzewka 2.0: the tree view's free points (costs per node), no leading direction (the state line under it)
		local tree = use(ctx.tree)
		if tree then
			-- audit R01 P5: the tree's free points are the tab's "+N" (TabBar), the state line is under the tabs
			return out
		end
		local free = use(ctx.free)
		table.insert(
			out,
			label(
				s,
				2,
				Text.get(use, "paths.points", { n = free }),
				if attention and attention.points then Theme.Paper.Success else Theme.Paper.TextMuted,
				true
			)
		)
		if not touch and not tree then
			local leading = PathView.leading(c)
			local leadingDef = if leading.pathId then PathData.get(leading.pathId) else nil
			table.insert(
				out,
				label(
					s,
					3,
					if leadingDef
						then Text.get(use, "skills.tree.leading", { name = Text.get(use, leadingDef.nameKey) })
						else Text.get(use, "skills.tree.leadingNone"),
					Theme.Paper.Heading
				)
			)
			if not leadingDef then
				-- what makes a direction lead, behind the "i" (it was "(12 pkt w jednym kierunku)" in the line)
				table.insert(
					out,
					InfoTip.new(s, {
						LayoutOrder = 4,
						Text = Text.get(use, "skills.tree.leadingHint", { n = Paths.MAIN_MIN_POINTS }),
					})
				)
			end
		end
		return out
	end)
	local options
	options = Button(scope, {
		Name = "Options",
		LayoutOrder = 7,
		Size = UDim2.fromOffset(OPTIONS_W, buttonHeight),
		Variant = "secondary",
		TextSize = Theme.TextSize.Small,
		Text = Text.T(scope, "buildset.options"),
		OnClick = function()
			ctx.menu:set(options :: GuiObject)
		end,
	})
	return scope:New("Frame")({
		Name = "Header",
		Size = UDim2.new(1, 0, 0, if touch then Header.HEIGHT_TOUCH else Header.HEIGHT),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, if touch then 8 else 14),
			}),
			BuildSetSwitch(scope, {
				Height = if touch then Theme.Size.MinTouch else 32,
				ButtonWidth = if touch then SET_TOUCH else SET_W,
				LayoutOrder = 1,
			}),
			items :: any,
			-- at the row's right end, away from the spending
			scope:New("Frame")({
				Name = "Gap",
				LayoutOrder = 6,
				Size = UDim2.fromOffset(0, 1),
				BackgroundTransparency = 1,
				[Children] = scope:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Grow }),
			}),
			options,
		},
	})
end

return Header
