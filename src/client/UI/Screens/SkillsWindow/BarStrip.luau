--!strict
-- The skill bar inside the skills window (audit R01 okno-umiejetnosci P3, 2026-12-16): the 10 slots of the shown
-- pool's bar under the tree, the same on PC and on the phone (the HUD's arc on the phone cannot be edited, the PC bar's
-- right click and drag have no touch twin). A tap on a filled slot arms it (gold frame, its "×" clears it), a tap on
-- another slot then swaps the two (or moves the skill into an empty one); a skill selected in the window goes into an
-- empty slot with one tap. Every rule is Logic/BarEdit's; the server (SetPoolBar) checks the rest.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Actions = require(script.Parent.Actions)
local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local BarEdit = require(ReplicatedStorage.Shared.Logic.BarEdit)
local Context = require(script.Parent.Context)
local Details = require(script.Parent.Details)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local SkillData = require(ReplicatedStorage.Shared.Data.Skills)
local SkillPoints = require(ReplicatedStorage.Shared.Logic.SkillPoints)
local Theme = require(script.Parent.Parent.Parent.Theme)
local TouchPad = require(script.Parent.Parent.Parent.Components.TouchPad)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

local BarStrip = {}

BarStrip.HEIGHT = 50 -- PC
-- phone (UI review 2): two rows of five in the column right of the tree, low enough for two lines of the pick's text
BarStrip.CELL_TOUCH = 50
BarStrip.HEIGHT_TOUCH = 112 -- the cells, the gap and the 6 + 2 padding
local GAP_X_TOUCH = 17
local GAP = 4
local CLEAR = 22

function BarStrip.new(scope: Scope, ctx: Context.Ctx, actions: Actions.Actions, touch: boolean): Instance
	local height = if touch then BarStrip.HEIGHT_TOUCH else BarStrip.HEIGHT
	local armed = scope:Value(nil :: number?)
	-- the shown pool's bar
	local bar = scope:Computed(function(use): { [string]: string }
		local character = use(ctx.character)
		local pool = use(ctx.pool)
		if not character or not pool then
			return {}
		end
		return SkillPoints.barOf(character, pool)
	end)
	-- the selected skill that can go on this bar (an active with a rank, not there yet)
	local selected = scope:Computed(function(use): string?
		local d = Details.resolve(use, ctx).details
		if d and not d.passive and d.canBar and d.onBar == nil then
			return d.skillId
		end
		return nil
	end)
	-- a new tab or a changed bar drops the armed slot
	scope:Observer(ctx.pool):onChange(function()
		armed:set(nil)
	end)

	local function tap(slot: number)
		local pool = Fusion.peek(ctx.pool)
		if not pool then
			return
		end
		local result = BarEdit.tap(Fusion.peek(bar), slot, Fusion.peek(armed), Fusion.peek(selected))
		armed:set(result.armed)
		actions.barSteps(pool, result.steps)
	end

	local cells: { Instance } = {}
	for index = 1, SkillData.HOTBAR_SLOTS do
		local key = tostring(index % 10)
		local id = scope:Computed(function(use): string?
			local skillId = use(bar)[tostring(index)]
			return if type(skillId) == "string" and SkillData.get(skillId) then skillId else nil
		end)
		local artKey = scope:Computed(function(use): string?
			local skillId = use(id)
			return if skillId then UiArt.skill(skillId) else nil
		end)
		local artShown = scope:Computed(function(use): boolean -- drawn, or about to be
			local key = use(artKey)
			return UiArtState.ready(use, key) or UiArtState.waiting(use, key)
		end)
		local isArmed = scope:Computed(function(use): boolean
			return use(armed) == index
		end)
		-- an empty slot lights green while a selected skill can drop there
		local target = scope:Computed(function(use): boolean
			return use(id) == nil and use(selected) ~= nil and use(armed) == nil
		end)
		local cell = scope:New("TextButton")({
			Name = `Slot{index}`,
			LayoutOrder = index,
			Size = if touch
				then UDim2.fromOffset(BarStrip.CELL_TOUCH, BarStrip.CELL_TOUCH)
				else UDim2.new(1 / SkillData.HOTBAR_SLOTS, -GAP, 1, 0),
			AutoButtonColor = true,
			BackgroundColor3 = Theme.Paper.Raised,
			Text = "",
			[OnEvent("Activated")] = function()
				tap(index)
			end,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				scope:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Thickness = scope:Computed(function(use): number
						return if use(isArmed) or use(target) then Theme.Stroke.Thick else Theme.Stroke.Thin
					end),
					Color = scope:Computed(function(use): Color3
						return if use(isArmed)
							then Theme.Brass.Bright
							elseif use(target) then Theme.Paper.Success
							else Theme.Paper.Rule
					end),
				}),
				ArtIcon.Image(scope, {
					Key = artKey,
					Size = UDim2.fromScale(0.78, 0.78),
					Position = UDim2.fromScale(0.5, 0.5),
					AnchorPoint = Vector2.new(0.5, 0.5),
					Corner = Theme.Corner.Small,
				}),
				scope:New("UIAspectRatioConstraint")({
					AspectRatio = 1,
					DominantAxis = Enum.DominantAxis.Height,
					AspectType = Enum.AspectType.ScaleWithParentSize,
				}),
				scope:New("TextLabel")({
					Name = "Glyph",
					BackgroundTransparency = 1,
					Size = UDim2.fromScale(1, 1),
					Text = scope:Computed(function(use): string
						local skillId = use(id)
						local skill = skillId and SkillData.get(skillId)
						return if use(artShown) or not skill then "" else skill.glyph
					end),
					TextScaled = true,
					FontFace = Theme.Fonts.BodyBold,
					TextColor3 = Theme.Paper.Text,
					[Children] = scope:New("UIPadding")({
						PaddingTop = UDim.new(0.22, 0),
						PaddingBottom = UDim.new(0.22, 0),
						PaddingLeft = UDim.new(0.22, 0),
						PaddingRight = UDim.new(0.22, 0),
					}),
				}),
				scope:New("TextLabel")({
					Name = "Key",
					-- a dark plate in the corner, as on the action bar: a bare digit was lost in the picture
					AnchorPoint = Vector2.new(1, 1),
					Position = UDim2.new(1, -2, 1, -2),
					Size = UDim2.fromOffset(16, 16),
					BackgroundColor3 = Theme.Paper.Sunken,
					BackgroundTransparency = scope:Computed(function(use): number
						return if use(id) then 0.15 else 1
					end),
					Text = key,
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Caption,
					TextColor3 = Theme.Paper.Label,
					ZIndex = 2,
					[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
				}),
				scope:New("TextButton")({
					Name = "Clear",
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.new(1, 4, 0, -4),
					Size = UDim2.fromOffset(CLEAR, CLEAR),
					BackgroundColor3 = Theme.Paper.Danger,
					Text = "×",
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Caption,
					TextColor3 = Theme.Paper.DangerText,
					ZIndex = 3,
					Visible = scope:Computed(function(use): boolean
						return use(isArmed) and use(id) ~= nil
					end),
					[OnEvent("Activated")] = function()
						local pool = Fusion.peek(ctx.pool)
						armed:set(nil)
						if pool then
							actions.barSteps(pool, { { slot = index, skillId = nil } })
						end
					end,
					[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
				}),
			},
		})
		TouchPad.attach(scope, cell, function()
			tap(index)
		end)
		table.insert(cells, cell)
	end

	return scope:New("Frame")({
		Name = "BarStrip",
		Size = UDim2.new(1, 0, 0, height),
		BackgroundTransparency = 1,
		Visible = scope:Computed(function(use): boolean
			return use(ctx.pool) ~= nil
		end),
		[Children] = {
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, 6),
				PaddingBottom = UDim.new(0, 2),
				PaddingLeft = UDim.new(0, GAP),
				PaddingRight = UDim.new(0, GAP),
			}),
			if touch
				then scope:New("UIGridLayout")({
					CellSize = UDim2.fromOffset(BarStrip.CELL_TOUCH, BarStrip.CELL_TOUCH),
					CellPadding = UDim2.fromOffset(GAP_X_TOUCH, GAP),
					FillDirectionMaxCells = 5,
					SortOrder = Enum.SortOrder.LayoutOrder,
				})
				else scope:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					HorizontalAlignment = Enum.HorizontalAlignment.Center,
					VerticalAlignment = Enum.VerticalAlignment.Center,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, GAP),
				}),
			cells :: any,
		},
	})
end

return BarStrip
