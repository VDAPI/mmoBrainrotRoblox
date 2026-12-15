--!strict
-- Skill bar (DESIGN §14.1): 10 slots on keys 1–0. Cooldown as a darkening sweep with seconds left (the
-- global cooldown too), a flash when it is ready again (S28), red when mana/energy is short, grey with a red key when
-- the target is out of range. The tooltip is UI/SkillInfo (shape, numbers, next level, breakpoints).
-- Drag skills from the skill window or between slots; right-click clears a slot; click casts.
-- S57: rank and numbers through Logic/Paths (skillRank, effectiveFor: chosen breakpoints, modify nodes).
-- Owner 2026-10-21: the cost in the top-left corner (Components/CostBadge: blue mana, yellow energy), on a plate half
-- over the slot's top edge (~17 real pixels on any screen; never over the picture's centre, the seconds or the key).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local CostBadge = require(script.Parent.Parent.Parent.Components.CostBadge)
local DragDrop = require(script.Parent.Parent.Parent.DragDrop)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Motion = require(script.Parent.Parent.Parent.Motion)
local Keybinds = require(script.Parent.Parent.Parent.Keybinds)
local Paths = require(ReplicatedStorage.Shared.Logic.Paths)
local SkillData = require(ReplicatedStorage.Shared.Data.Skills)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local SkillInfo = require(script.Parent.Parent.Parent.SkillInfo)
local SkillSlotState = require(script.Parent.Parent.Parent.SkillSlotState)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Cast: (slot: number) -> (),
	Clear: (slot: number) -> (),
	Usable: (skillId: string) -> (boolean, boolean, boolean),
	Color: (skillId: string) -> Color3,
	-- owner 2026-10-21: the cost a cast takes now and its resource (SkillController.Cost; nil: no badge)
	Cost: ((skillId: string) -> (number, string?))?,
	SlotSize: number,
}

local function SkillBar(scope: Scope, props: Props): { Instance }
	local hotbar = State.Value({ "character", "hotbar" })
	local charOf = SkillSlotState.charOf
	local tick = SkillSlotState.Tick

	local slots = {}
	for index = 1, SkillData.HOTBAR_SLOTS do
		local skillId = scope:Computed(function(use): string?
			local bar = use(hotbar)
			return if type(bar) == "table" then bar[tostring(index)] else nil
		end)
		-- walka-G: one model with the phone's arc (UI/SkillSlotState)
		local state = SkillSlotState.new(scope, skillId, props.Usable)
		local skill = state.skill
		local usable = state.usable

		local artKey = scope:Computed(function(use): string?
			local id = use(skillId)
			return if id then UiArt.skill(id) else nil
		end)
		local artShown = ArtIcon.Shown(scope, artKey)
		local key = Keybinds.Label(scope, `skill_{index}`)
		local slot = scope:New("TextButton")({
			Name = `Skill{index}`,
			LayoutOrder = index,
			Size = UDim2.fromOffset(props.SlotSize, props.SlotSize),
			AutoButtonColor = false,
			-- S136: a slot in the iron variant of ItemSlot
			BackgroundColor3 = Theme.Iron.Raised,
			BackgroundTransparency = Theme.HudAlpha,
			Text = "",
			[OnEvent("Activated")] = function()
				if os.clock() - DragDrop.LastDropAt < 0.3 then
					return
				end
				props.Cast(index)
			end,
			[OnEvent("MouseButton2Click")] = function()
				props.Clear(index)
			end,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				scope:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Thickness = Theme.Stroke.Normal,
					Color = scope:Computed(function(use): Color3
						return if use(DragDrop.Selected) == `bar:{index}` then Theme.Brass.Bright else Theme.Brass.Line
					end),
				}),
				-- S119: the skill's picture over the whole slot once loaded (glyph hidden), frame and overlays on top.
				ArtIcon.Image(scope, { Key = artKey, Corner = Theme.Corner.Small }),
				scope:New("TextLabel")({
					Name = "Icon",
					BackgroundTransparency = 1,
					Size = UDim2.fromScale(1, 1),
					Text = scope:Computed(function(use): string
						local s = use(skill)
						return if s and not use(artShown) then s.glyph else ""
					end),
					TextScaled = true,
					FontFace = Theme.Fonts.BodyBold,
					TextColor3 = scope:Computed(function(use): Color3
						local id = use(skillId)
						return if id then props.Color(id) else Theme.Iron.Text
					end),
					[Children] = scope:New("UIPadding")({
						PaddingTop = UDim.new(0.15, 0),
						PaddingBottom = UDim.new(0.15, 0),
						PaddingLeft = UDim.new(0.15, 0),
						PaddingRight = UDim.new(0.15, 0),
					}),
				}),
				SkillSlotState.overlays(scope, state, Theme.Corner.Small, Theme.TextSize.Body) :: any,
				if props.Cost
					then CostBadge.new(scope, { SkillId = skillId, Cost = props.Cost, Tick = tick })
					else nil :: any,
				scope:New("TextLabel")({
					Name = "Key",
					AnchorPoint = Vector2.new(1, 1),
					Position = UDim2.new(1, -4, 1, -2),
					Size = UDim2.fromOffset(16, 16),
					AutomaticSize = Enum.AutomaticSize.X,
					BackgroundColor3 = Theme.Iron.Sunken, -- S136: the key on a plaque
					BackgroundTransparency = Theme.BadgeAlpha,
					Text = key,
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Caption,
					TextColor3 = scope:Computed(function(use): Color3
						return if use(skill) ~= nil and not use(usable).range
							then Theme.Iron.Danger
							else Theme.Iron.Text
					end),
					ZIndex = 5,
				}),
			},
		})
		Motion.feedback(scope, slot :: GuiButton, Theme.Corner.Small) -- W28: hover sheen and a sink while held
		DragDrop.register(scope, slot :: GuiObject, `bar:{index}`)
		-- 2026-10-21: short tooltip, the rest as its details (the details key held, or a long press on touch)
		local tip = scope:Computed(function(use): SkillInfo.TooltipText
			local s = use(skill)
			if not s then
				return { short = Text.get(use, "hud.skillSlot", { n = key }), details = "" }
			end
			local rank = math.max(1, Paths.skillRank(charOf(use), s.id))
			return SkillInfo.tooltip(use, s, rank)
		end)
		Tooltip.attach(
			scope,
			slot :: GuiObject,
			scope:Computed(function(use): string
				return use(tip).short
			end),
			scope:Computed(function(use): string?
				return use(tip).details
			end)
		)
		table.insert(slots, slot)
	end
	return slots
end

return SkillBar
