--!strict
-- Skill bar (DESIGN §14.1): 10 slots on keys 1–0. Cooldown as a darkening sweep with seconds left (the
-- global cooldown too), a flash when it is ready again (S28), red when mana/energy is short, grey with a red key when
-- the target is out of range. The tooltip is UI/SkillInfo (shape, numbers, next level, breakpoints).
-- Drag skills from the skill window or between slots; a slot dragged off the bar clears it (audit R01; it was a
-- right click); click casts. walka-A: Shift + right click marks the skill for Auto Hunt (an "A" on the slot, at most 3).
-- S57: rank and numbers through Logic/Paths (skillRank, effectiveFor: chosen breakpoints, modify nodes).
-- Owner 2026-10-21: the cost in the top-left corner (Components/CostBadge: blue mana, yellow energy), on a plate half
-- over the slot's top edge (~17 real pixels on any screen; never over the picture's centre, the seconds or the key).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local CostBadge = require(script.Parent.Parent.Parent.Components.CostBadge)
local DragDrop = require(script.Parent.Parent.Parent.DragDrop)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Motion = require(script.Parent.Parent.Parent.Motion)
local NetCall = require(script.Parent.Parent.Parent.NetCall)
local Keybinds = require(script.Parent.Parent.Parent.Keybinds)
local Paths = require(ReplicatedStorage.Shared.Logic.Paths)
local Roll = require(ReplicatedStorage.Shared.Logic.Roll)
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
	local cooldowns = State.Value({ "skills" })
	-- walka-A (audit walka-autoatak P4): the skills Auto Hunt casts by itself ("A" on the slot; Shift + right click)
	local autoSkills = State.Value({ "character", "autoSkills" })
	-- walka-G: one clock and one 0.2 s tick shared with the phone's arc (UI/SkillSlotState)
	local now = SkillSlotState.Now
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
			-- walka-A: Shift + right click marks the skill for Auto Hunt (a plain right click does nothing since audit R01)
			[OnEvent("MouseButton2Click")] = function()
				local id = Fusion.peek(skillId)
				if
					id
					and (
						UserInputService:IsKeyDown(Enum.KeyCode.LeftShift)
						or UserInputService:IsKeyDown(Enum.KeyCode.RightShift)
					)
				then
					local list = Fusion.peek(autoSkills)
					local marked = type(list) == "table" and table.find(list, id) ~= nil
					task.spawn(NetCall.invoke, "MarkAutoSkill", id, not marked)
				end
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
				-- Kaplan A I1 (Roll after Roll): charges ready, bottom left (the key is bottom right, the cost on the top
				-- edge), for a skill with more than one
				scope:New("TextLabel")({
					Name = "Charges",
					AnchorPoint = Vector2.new(0, 1),
					Position = UDim2.new(0, 4, 1, -2),
					Size = UDim2.fromOffset(14, 14),
					BackgroundTransparency = 1,
					Text = scope:Computed(function(use): string
						local id = use(skillId)
						local state = use(cooldowns)
						local entry = if id
								and type(state) == "table"
								and type(state.charges) == "table"
							then state.charges[id]
							else nil
						if type(entry) ~= "table" or (entry.max or 1) <= 1 then
							return ""
						end
						return tostring(
							Roll.chargesShown(entry.n or 0, entry.max, entry.at or 0, entry.cd or 1, use(now))
						)
					end),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Caption,
					TextColor3 = Theme.Brass.Bright,
					TextStrokeTransparency = 0.2,
					TextXAlignment = Enum.TextXAlignment.Left,
					ZIndex = 5,
				}),
				-- Kaplan A I1 (Coin): the caster's next die face, top right, on a roll skill (first letter of its name)
				scope:New("TextLabel")({
					Name = "NextFace",
					AnchorPoint = Vector2.new(1, 0),
					-- walka-A: below the "A" badge when Auto Hunt casts this skill
					Position = scope:Computed(function(use): UDim2
						local id = use(skillId)
						local list = use(autoSkills)
						local marked = id ~= nil and type(list) == "table" and table.find(list, id) ~= nil
						return UDim2.new(1, -3, 0, if marked then 20 else 8)
					end),
					Size = UDim2.fromOffset(14, 14),
					BackgroundTransparency = 1,
					Text = scope:Computed(function(use): string
						local s = use(skill)
						local state = use(cooldowns)
						local dice = if type(state) == "table" then state.dice else nil
						local face = if type(dice) == "table" then dice.next else nil
						if not s or type(face) ~= "string" or not s.roll or (s.roll :: any).all then
							return ""
						end
						local name = Text.get(use, `skills.face.{face}`)
						local first = utf8.offset(name, 2)
						return if first then string.sub(name, 1, first - 1) else name
					end),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Caption,
					TextColor3 = Theme.Brass.Bright,
					TextStrokeTransparency = 0.2,
					TextXAlignment = Enum.TextXAlignment.Right,
					ZIndex = 5,
				}),
				-- walka-A: "A" = Auto Hunt casts this skill
				scope:New("TextLabel")({
					Name = "Auto",
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.new(1, -2, 0, 2),
					Size = UDim2.fromOffset(16, 16),
					BackgroundColor3 = Theme.Iron.Success,
					BackgroundTransparency = Theme.BadgeAlpha,
					Visible = scope:Computed(function(use): boolean
						local id = use(skillId)
						local list = use(autoSkills)
						return id ~= nil and type(list) == "table" and table.find(list, id) ~= nil
					end),
					Text = "A",
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Caption,
					TextColor3 = Theme.Iron.Text,
					TextStrokeTransparency = 0.3,
					ZIndex = 5,
					[Children] = {
						scope:New("UICorner")({ CornerRadius = UDim.new(0, 3) }),
					},
				}),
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
