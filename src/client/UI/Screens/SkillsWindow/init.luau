--!strict
-- Skills window (K), DESIGN §23, ROZWOJ 4 (S59; S56-S58 built the rules underneath).
-- S139 (DESIGN-18 §12, the window 2.0): header (build sets; on a pool tab the pool's free skill points and the
-- reservation's "Confirm (+N)" / "Cancel", on the directions tab the free talent points, the leading direction and
-- the capstone); tabs: one per weapon pool (the worn one first) and "Directions"; a pool tab shows the pool tree
-- (PoolTree: tiles by the shared ladder, role columns), the directions tab a switch of directions and the tree of the
-- shown one (PathTab). Details of the selection (a click): fixed sections (Details), the 3D preview on demand
-- (S28), "+ rank" / "- rank" / "To bar" (Buy / Refund for a node).
-- Two layouts: PC 920 x 640 (the tree 510 px on the left, details on the right); touch full screen (one column, a tap
-- opens the details sheet, the reservation's "Cancel" / "Confirm" pinned to the bottom, in the sheet's own bar while
-- it is open). A full bar opens the slot picker (the phone: every "To bar"). Audit R01 P3 (2026-12-16): the shown
-- pool's bar (BarStrip) under the tree on PC and phone: tap a slot, then another to swap, its "×" clears it. Data only from Logic/SkillPoints, Logic/SkillPools,
-- Logic/Paths, Logic/PathView and UI/SkillInfo; the window computes nothing itself.
-- Owner 2026-11-10 (UI plan L10): the details panel's parts (the preview, the lines, the reasons, the buttons) and the
-- phone sheet stand where Logic/GearLayout puts them, from their measured size (UI/ViewSize: without the window's
-- opening motion), not the screen.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ActionMenu = require(script.Parent.Parent.Components.ActionMenu)
local Actions = require(script.Actions)
local BarPicker = require(script.BarPicker)
local BarStrip = require(script.BarStrip)
local Button = require(script.Parent.Parent.Components.Button)
local Context = require(script.Context)
local Details = require(script.Details)
local Device = require(script.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GearLayout = require(ReplicatedStorage.Shared.Logic.GearLayout)
local Header = require(script.Header)
local PathTab = require(script.PathTab)
local PoolTree = require(script.PoolTree)
local Preview = require(script.Preview)
local Sheet = require(script.Sheet)
local TabBar = require(script.TabBar)
local TreeTab = require(script.TreeTab)
local SkillInfo = require(script.Parent.Parent.SkillInfo)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Parent.Components.Tooltip)
local ScrollFade = require(script.Parent.Parent.Components.ScrollFade)
local SkillData = require(ReplicatedStorage.Shared.Data.Skills)
local ViewSize = require(script.Parent.Parent.ViewSize)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = Context.Props

-- the details panel right of the tree (PathTab.LIST_WIDTH), its padding and, until the panel is measured, its inner
-- size at the registered 920 x 640 on PC (326 x 414): GearLayout's numbers, which tests/gearlayout.spec checks
local DETAILS_X = GearLayout.SKILL.tree + GearLayout.SKILL.gutter
local GAP = 6
local LINES_GAP = 4 -- PC details: the breakpoints' line in sight without scrolling
local LIST_ROOM = 10 -- PC: between the tree and the bar under it (the fifth row ends there, the sixth stays out of sight)
local PANEL_PAD = GearLayout.SKILL.pad
local BUTTON_GAP = GearLayout.SKILL.buttonGap
local PANEL_PC = GearLayout.skillPanelArea(GearLayout.area({ w = 1920, h = 1080 }, { w = 920, h = 640 }, false))

local function list(scope: Scope, ctx: Context.Ctx, actions: Actions.Actions, touch: boolean): { any }
	return {
		scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, GAP) }),
		-- the selected direction card's stroke and its dot stay inside the scroll (owner 2026-12-09: the row was cut)
		scope:New("UIPadding")({
			PaddingTop = UDim.new(0, Theme.Stroke.Room),
			PaddingBottom = UDim.new(0, Theme.Stroke.Room),
			PaddingLeft = UDim.new(0, Theme.Stroke.Room),
		}),
		PoolTree.new(scope, ctx, touch),
		PathTab.new(scope, ctx, actions, touch),
		TreeTab.new(scope, ctx, actions, touch),
	}
end

local function scroller(
	scope: Scope,
	name: string,
	position: UDim2,
	size: Fusion.UsedAs<UDim2>,
	children: { any }
): Instance
	return scope:New("ScrollingFrame")({
		Name = name,
		Position = position,
		Size = size,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 6,
		ScrollBarImageColor3 = Theme.Brass.Frame,
		[Children] = children,
	})
end

-- PC: details panel with the preview on demand, the sections and the buttons of the selection (two per row).
local function detailsPanel(scope: Scope, ctx: Context.Ctx, actions: Actions.Actions): Instance
	local skillId = scope:Computed(function(use): string?
		return Details.previewSkill(use, ctx)
	end)
	local previewFrame, play = Preview.new(scope, ctx.props.Preview, skillId, GearLayout.SKILL.preview, false)
	local showPreview = scope:Computed(function(use): boolean
		return use(ctx.previewOpen) and use(skillId) ~= nil
	end)
	local lines = scope:Computed(function(use, s: Scope): { Instance }
		return Details.lines(s, use, ctx, actions, false)
	end)
	-- the selection's buttons and "Preview" / "Details" for an active skill
	local specs = scope:Computed(function(use): { Details.ActionSpec }
		local out = table.clone(Details.actions(use, ctx, actions))
		if use(skillId) then
			local open = use(ctx.previewOpen)
			table.insert(out, {
				text = Text.get(use, if open then "skills.details" else "skills.preview"),
				enabled = true,
				run = function()
					local now = not Fusion.peek(ctx.previewOpen)
					ctx.previewOpen:set(now)
					if now then
						play()
					end
				end,
				secondary = true,
			})
		end
		return out
	end)
	-- the reasons of every inactive button (S59 E6), each once
	local reason = scope:Computed(function(use): string
		local parts: { string } = {}
		for _, spec in use(specs) do
			if not spec.enabled and spec.reason and not table.find(parts, spec.reason) then
				table.insert(parts, spec.reason)
			end
		end
		return table.concat(parts, " · ")
	end)
	local rows = scope:Computed(function(use): number
		return math.max(1, math.ceil(#use(specs) / 2))
	end)
	-- the parts' rects (GearLayout.skillPanel) inside the panel's padding, as measured
	local view = ViewSize.new(scope)
	local panel = scope:Computed(function(use): GearLayout.SkillPanel
		return GearLayout.skillPanel(use(view.size) or PANEL_PC, use(rows), use(showPreview), use(reason) == "")
	end)
	local function at(
		pick: (GearLayout.SkillPanel) -> GearLayout.Rect?
	): (Fusion.Computed<UDim2>, Fusion.Computed<UDim2>)
		local position = scope:Computed(function(use): UDim2
			local r = pick(use(panel))
			return UDim2.fromOffset(0, if r then r.top else 0)
		end)
		local size = scope:Computed(function(use): UDim2
			local r = pick(use(panel))
			return UDim2.new(1, 0, 0, if r then r.bottom - r.top else 0)
		end)
		return position, size
	end
	local previewAt, previewSize = at(function(p)
		return p.preview
	end)
	local linesAt, linesSize = at(function(p)
		return p.lines
	end)
	local reasonAt, reasonSize = at(function(p)
		return p.reason
	end)
	local buttonsAt, buttonsSize = at(function(p)
		return p.buttons
	end)
	local buttons = scope:Computed(function(use, s: Scope): { Instance }
		local out: { Instance } = {}
		for i, spec in use(specs) do
			local button = Button(s, {
				LayoutOrder = i,
				Variant = if spec.secondary then "secondary" else "primary",
				TextSize = Theme.TextSize.Small,
				Text = spec.text,
				Disabled = not spec.enabled,
				OnClick = spec.run,
			})
			-- every inactive button also carries its own reason (S59 rule 6), the line above may be truncated
			if not spec.enabled and spec.reason then
				Tooltip.attach(s, button :: GuiObject, spec.reason)
			end
			table.insert(out, button)
		end
		return out
	end)
	local linesScroll = scroller(scope, "Lines", linesAt :: any, linesSize, {
		scope:New("UIListLayout")({
			SortOrder = Enum.SortOrder.LayoutOrder,
			Padding = UDim.new(0, LINES_GAP),
		}),
		scope:New("UIPadding")({ PaddingRight = UDim.new(0, 8) }),
		lines :: any,
	})
	-- the panel's inside (the parts placed by GearLayout.skillPanel), measured without the window's motion
	local inner = scope:New("Frame")({
		Name = "Inner",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = {
			view.ruler,
			scope:New("Frame")({
				Name = "PreviewArea",
				Position = previewAt,
				Size = previewSize,
				BackgroundTransparency = 1,
				Visible = showPreview,
				[Children] = previewFrame,
			}),
			linesScroll,
			ScrollFade(scope, linesScroll, {
				Color = Theme.Paper.Raised,
				Position = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(0, use(panel).lines.bottom)
				end),
				Width = UDim.new(1, -8),
			}),
			scope:New("TextLabel")({
				Name = "Reason",
				Position = reasonAt,
				Size = reasonSize,
				BackgroundTransparency = 1,
				Text = reason,
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			scope:New("Frame")({
				Name = "Buttons",
				Position = buttonsAt,
				Size = buttonsSize,
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIGridLayout")({
						CellSize = UDim2.new(0.5, -BUTTON_GAP / 2, 0, Theme.Size.ButtonHeightSmall),
						CellPadding = UDim2.fromOffset(BUTTON_GAP, BUTTON_GAP),
						FillDirectionMaxCells = 2,
						SortOrder = Enum.SortOrder.LayoutOrder,
					}),
					buttons :: any,
				},
			}),
		},
	})
	view.watch(inner)
	return scope:New("Frame")({
		Name = "Details",
		Position = UDim2.fromOffset(DETAILS_X, 0),
		Size = UDim2.new(1, -DETAILS_X, 1, 0),
		BackgroundColor3 = Theme.Paper.Raised,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Theme.Paper.Border,
			}),
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, PANEL_PAD),
				PaddingBottom = UDim.new(0, PANEL_PAD),
				PaddingLeft = UDim.new(0, PANEL_PAD),
				PaddingRight = UDim.new(0, PANEL_PAD),
			}),
			inner,
		},
	})
end

-- UI review 2: the details panel (a phone: the pick's card) is never empty: with nothing selected yet, the pool's first
-- skill.
local function preselectFirst(scope: Scope, ctx: Context.Ctx)
	local function preselect()
		if Fusion.peek(ctx.selected) or not Fusion.peek(ctx.onPools) then
			return
		end
		local view = Fusion.peek(ctx.poolView)
		if not view then
			return
		end
		for _, row in view.rows do
			local first = row.tiles[1]
			if first then
				ctx.selected:set({ kind = "skill", id = first.skillId })
				return
			end
		end
	end
	scope:Observer(ctx.poolView):onBind(preselect)
end

local function desktop(scope: Scope, ctx: Context.Ctx, actions: Actions.Actions): Instance
	local top = Header.HEIGHT + 6 + TabBar.HEIGHT + 6
	preselectFirst(scope, ctx)
	return scope:New("Frame")({
		Name = "Desktop",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = {
			Header.new(scope, ctx, actions, false),
			scope:New("Frame")({
				Name = "TabRow",
				Position = UDim2.fromOffset(0, Header.HEIGHT + 6),
				Size = UDim2.new(1, 0, 0, TabBar.HEIGHT),
				BackgroundTransparency = 1,
				[Children] = TabBar.new(scope, ctx, false),
			}),
			scope:New("Frame")({
				Name = "Body",
				Position = UDim2.fromOffset(0, top),
				Size = UDim2.new(1, 0, 1, -top),
				BackgroundTransparency = 1,
				[Children] = {
					scroller(
						scope,
						"List",
						UDim2.new(),
						UDim2.new(0, PathTab.LIST_WIDTH, 1, -(BarStrip.HEIGHT + LIST_ROOM)),
						list(scope, ctx, actions, false)
					),
					-- audit R01 P3: the shown pool's bar under the tree
					scope:New("Frame")({
						Name = "Bar",
						AnchorPoint = Vector2.new(0, 1),
						Position = UDim2.fromScale(0, 1),
						Size = UDim2.fromOffset(PathTab.LIST_WIDTH, BarStrip.HEIGHT),
						BackgroundTransparency = 1,
						[Children] = BarStrip.new(scope, ctx, actions, false),
					}),
					detailsPanel(scope, ctx, actions),
				},
			}),
		},
	})
end

-- Phone: the reservation's "Cancel" / "Confirm (+N)" at the bottom of the column right of the tree; while the sheet is open its
-- own bar carries them (Sheet.reserveHeight is 0 then, so this bar hides).
local function reserveBar(scope: Scope, ctx: Context.Ctx, actions: Actions.Actions): Instance
	local count = scope:Computed(function(use): number
		local view = use(ctx.poolView)
		return if view then view.reserved else 0
	end)
	return scope:New("Frame")({
		Name = "ReserveBar",
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.fromScale(0, 1),
		Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
		BackgroundTransparency = 1,
		ZIndex = 15,
		Visible = scope:Computed(function(use): boolean
			return Sheet.reserveHeight(use, ctx) > 0
		end),
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				HorizontalAlignment = Enum.HorizontalAlignment.Right,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, GAP),
			}),
			Button(scope, {
				LayoutOrder = 1,
				Size = UDim2.new(0.35, -GAP, 1, 0),
				Variant = "ghost",
				TextSize = Theme.TextSize.Small,
				Text = Text.T(scope, "common.cancel"),
				OnClick = actions.cancelRanks,
			}),
			Button(scope, {
				LayoutOrder = 2,
				Size = UDim2.fromScale(0.65, 1),
				Variant = "primary",
				TextSize = Theme.TextSize.Small,
				Text = scope:Computed(function(use): string
					return Text.get(use, "skills.points.confirmN", { n = use(count) })
				end),
				OnClick = actions.confirmRanks,
			}),
		},
	})
end

-- Phone (UI review 2): the selected skill under the bar: its name, the rank and what it does, "+ ranga"; a tap opens the
-- details sheet. A reservation's buttons take its last row.
local PICK_BUTTON = 112
local function pickCard(scope: Scope, ctx: Context.Ctx, actions: Actions.Actions, top: number): Instance
	local details = scope:Computed(function(use): any
		return Details.resolve(use, ctx).details
	end)
	local add = scope:Computed(function(use): Details.ActionSpec?
		return if use(details) then Details.actions(use, ctx, actions)[1] else nil
	end)
	local function line(name: string, y: number, text: any, props: { [string]: any }): Instance
		props.Name = name
		props.Position = UDim2.fromOffset(0, y)
		props.BackgroundTransparency = 1
		props.Text = text
		props.TextXAlignment = Enum.TextXAlignment.Left
		props.TextTruncate = Enum.TextTruncate.AtEnd
		return scope:New("TextLabel")(props)
	end
	return scope:New("TextButton")({
		Name = "Pick",
		Position = UDim2.fromOffset(0, top),
		Size = scope:Computed(function(use): UDim2
			return UDim2.new(1, 0, 1, -top - Sheet.reserveHeight(use, ctx))
		end),
		AutoButtonColor = true,
		BackgroundColor3 = Theme.Paper.Raised,
		ClipsDescendants = true,
		Text = "",
		Visible = scope:Computed(function(use): boolean
			return use(ctx.onPools) and use(details) ~= nil
		end),
		[Fusion.OnEvent("Activated")] = function()
			ctx.sheet:set(true)
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Theme.Paper.Border,
			}),
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, 8),
				PaddingBottom = UDim.new(0, 6),
				PaddingLeft = UDim.new(0, 12),
				PaddingRight = UDim.new(0, 8),
			}),
			line(
				"Name",
				0,
				scope:Computed(function(use): string
					local d = use(details)
					local skill = if d then SkillData.get(d.skillId) else nil
					return if skill then Text.get(use, skill.nameKey) else ""
				end),
				{
					Size = UDim2.new(1, -PICK_BUTTON - 8, 0, 24),
					FontFace = Theme.Fonts.Display,
					TextSize = Theme.TextSize.Body,
					TextColor3 = Theme.Paper.Heading,
				}
			),
			line(
				"Rank",
				24,
				scope:Computed(function(use): string
					local d = use(details)
					if not d then
						return ""
					end
					-- "2/10 · 15 energii · 4 s": the rank as under the tile, then what a use costs
					local skill = SkillData.get(d.skillId)
					local cost = if skill then SkillInfo.costSummary(use, skill, math.max(1, d.rank)) else nil
					return if cost
						then `{d.rank}/{d.max} · {cost}`
						else Text.get(use, "skills.points.rank", { rank = d.rank, max = d.max })
				end),
				{
					Size = UDim2.new(1, -PICK_BUTTON - 8, 0, 20),
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.Text,
				}
			),
			line(
				"What",
				50,
				scope:Computed(function(use): string
					local d = use(details)
					local skill = if d then SkillData.get(d.skillId) else nil
					return if skill then Details.boldNumbers(SkillInfo.short(use, skill, math.max(1, d.rank))) else ""
				end),
				{
					Size = UDim2.new(1, 0, 1, -50 - 24),
					RichText = true,
					TextWrapped = true,
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.Text,
					TextYAlignment = Enum.TextYAlignment.Top,
				}
			),
			-- the rest (the cost, the breakpoints, "− ranga", the preview) is in the sheet the card opens
			scope:New("TextLabel")({
				Name = "More",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.fromScale(0, 1),
				Size = UDim2.new(1, 0, 0, 22),
				BackgroundTransparency = 1,
				Text = Text.T(scope, "ui.details.more"),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Link,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			Button(scope, {
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.fromOffset(PICK_BUTTON, Theme.Size.MinTouch),
				Variant = "primary",
				TextSize = Theme.TextSize.Small,
				Text = scope:Computed(function(use): string
					local spec = use(add)
					return if spec then spec.text else ""
				end),
				Disabled = scope:Computed(function(use): boolean
					local spec = use(add)
					return spec == nil or not spec.enabled
				end),
				OnClick = function()
					local spec = Fusion.peek(add)
					if spec then
						spec.run()
					end
				end,
			}),
		},
	})
end

-- UI review 2 (2026-12-27): the tree (the PC's width) with its tabs over it takes the whole height; the build sets, the
-- spending, the bar and the reservation stand in the column right of it (they left the tree one row and a half). The
-- directions tab has no bar: its tree is as wide as the window, under the tabs and the set switch.
local function touchLayout(scope: Scope, ctx: Context.Ctx, actions: Actions.Actions): Instance
	local top = TabBar.HEIGHT_TOUCH + 4
	local left = PathTab.LIST_WIDTH
	preselectFirst(scope, ctx)
	return scope:New("Frame")({
		Name = "Touch",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("Frame")({
				Name = "TabRow",
				Size = UDim2.fromOffset(left, TabBar.HEIGHT_TOUCH),
				BackgroundTransparency = 1,
				[Children] = TabBar.new(scope, ctx, true),
			}),
			scroller(
				scope,
				"List",
				UDim2.fromOffset(0, top),
				scope:Computed(function(use): UDim2
					return if use(ctx.onPools)
						then UDim2.new(0, PoolTree.WIDTH_TOUCH + 14, 1, -top) -- its scroll bar beside the tree
						else UDim2.new(1, 0, 1, -top)
				end),
				list(scope, ctx, actions, true)
			),
			scope:New("Frame")({
				Name = "Side",
				Position = UDim2.fromOffset(left + GAP * 2, 0),
				Size = UDim2.new(1, -(left + GAP * 2), 1, 0),
				BackgroundTransparency = 1,
				[Children] = {
					Header.new(scope, ctx, actions, true),
					-- audit R01 P3: the shown pool's bar
					scope:New("Frame")({
						Name = "Bar",
						Position = UDim2.fromOffset(0, Header.HEIGHT_TOUCH),
						Size = UDim2.new(1, 0, 0, BarStrip.HEIGHT_TOUCH),
						BackgroundTransparency = 1,
						[Children] = BarStrip.new(scope, ctx, actions, true),
					}),
					pickCard(scope, ctx, actions, Header.HEIGHT_TOUCH + BarStrip.HEIGHT_TOUCH + 4),
					reserveBar(scope, ctx, actions),
				},
			}),
			Sheet.new(scope, ctx, actions),
		},
	})
end

local function SkillsWindow(scope: Scope, props: Props): Fusion.Child
	local ctx = Context.new(scope, props)
	local actions = Actions.new(ctx)
	-- The layout follows the input device (touch = full-screen window, CharacterWindow pattern).
	local layout = scope:Computed(function(use, s: Scope): Instance
		if use(Device.Touch) then
			return touchLayout(s, ctx, actions)
		end
		return desktop(s, ctx, actions)
	end)
	return {
		layout :: any,
		BarPicker(scope, ctx, actions, Device.Touch),
		scope:Computed(function(use, s: Scope): Instance?
			local anchor = use(ctx.menu)
			if not anchor then
				return nil
			end
			return ActionMenu(s, {
				Title = Text.now("buildset.options"),
				Options = Header.options(ctx, actions, Fusion.peek(Device.Touch)),
				CancelText = Text.now("common.cancel"),
				Anchor = anchor,
				Close = function()
					ctx.menu:set(nil)
				end,
			})
		end) :: any,
	}
end

return SkillsWindow
