--!strict
-- Touch skill buttons (DESIGN §14.1, §23): five round buttons in an arc around the attack button, a page
-- switch for slots 6–10 (S137: 8 slots; S156: 10 again, two full pages) and a "target" button (nearest enemy).
-- Hidden on PC.
-- S28: dragging a button aims an area skill (the preview follows the finger, release casts there, coming back onto
-- the button cancels); a tap casts as before.
-- Owner 2026-10-21: the cost on the button like the bar (Components/CostBadge); on its rim towards the attack button
-- (Logic/SkillCostBadge.arcPlate: the page and target buttons stand outside the arc).
-- walka-G (combat audit "phone"): the buttons show what the PC bar shows (UI/SkillSlotState: the cooldown sweep with
-- seconds, red without mana / energy, grey for a wrong element or out of range, the ready flash); the arc's places come
-- from the layer (Logic/PhoneHud: radius 150, 140 on the shortest layer); the page button is round "⇄ 1/2" with five
-- dots over it, lit for the skills of the other page that are ready; the target button round "Cel". Drag aiming: the
-- full range at PhoneHud.AIM.full points, a ring of that reach round the button while aiming, a "×" on the button (back
-- onto it cancels), one threshold for starting and for cancelling.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local CostBadge = require(script.Parent.Parent.Parent.Components.CostBadge)
local Device = require(script.Parent.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local PhoneHud = require(ReplicatedStorage.Shared.Logic.PhoneHud)
local HudStack = require(ReplicatedStorage.Shared.Logic.HudStack)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local Roll = require(ReplicatedStorage.Shared.Logic.Roll)
local SkillCostBadge = require(ReplicatedStorage.Shared.Logic.SkillCostBadge)
local SkillData = require(ReplicatedStorage.Shared.Data.Skills)
local SkillSlotState = require(script.Parent.Parent.Parent.SkillSlotState)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Cast: (slot: number) -> (),
	Color: (skillId: string) -> Color3,
	-- owner 2026-10-21: the cost a cast takes now and its resource (SkillController.Cost; nil: no badge)
	Cost: ((skillId: string) -> (number, string?))?,
	-- walka-G: SkillController.Usable (resource, range, element), as the PC bar
	Usable: (skillId: string) -> (boolean, boolean, boolean),
	SelectTarget: () -> (),
	-- S28 drag aiming (SkillController.AimStart / AimMove / AimEnd).
	AimStart: ((slot: number) -> boolean)?,
	AimMove: ((slot: number, drag: Vector2) -> boolean)?,
	AimEnd: ((slot: number, cast: boolean) -> ())?,
}

-- walka-G: releasing this close to the button cancels an aim (the same distance starts it, PhoneHud.AIM)
local CANCEL_RADIUS = PhoneHud.AIM.start

-- Arc around the attack button: angles in degrees (owner 2026-10-21: the corner's places in Logic/HudStack).
local ARC = HudStack.ARC
local SIZE = ARC.size
local CENTER = Vector2.new(ARC.x, ARC.y)
local RADIUS = ARC.radius
local ANGLES = ARC.angles

local function MobileSkills(scope: Scope, props: Props): Instance
	local page = scope:Value(0)
	local hotbar = State.Value({ "character", "hotbar" })
	local skillsBranch = State.Value({ "skills" }) -- the charges of skills with more than one (SkillService)
	local tick = SkillSlotState.Tick -- refreshes the cost badges and the checks
	-- the hotbar's skill in slot `slot`
	local function skillAt(slot: Fusion.UsedAs<number>): Fusion.Computed<string?>
		return scope:Computed(function(use): string?
			local bar = use(hotbar)
			return if type(bar) == "table" then bar[tostring(use(slot))] else nil
		end)
	end
	-- the button being dragged to aim (nil: none) and the aim ring's diameter in this layer's pixels
	local aimingAt = scope:Value(nil :: number?)
	local ringSize = scope:Value(0)

	local buttons = {}
	local buttonsByIndex: { [number]: GuiObject } = {}
	local suppress: { [number]: boolean } = {}
	for i, angle in ANGLES do
		local slot = scope:Computed(function(use): number
			return use(page) * 5 + i
		end)
		local skillId = skillAt(slot)
		local state = SkillSlotState.new(scope, skillId, props.Usable)
		local aiming = scope:Computed(function(use): boolean
			return use(aimingAt) == i
		end)
		-- S119: the skill's picture fills the round button once loaded (the glyph or slot number otherwise).
		local artKey = scope:Computed(function(use): string?
			local id = use(skillId)
			return if id and SkillData.get(id) then UiArt.skill(id) else nil
		end)
		local artShown = ArtIcon.Shown(scope, artKey)
		local rad = math.rad(angle)
		local offset = Vector2.new(math.cos(rad), -math.sin(rad)) * RADIUS
		local button = scope:New("TextButton")({
			Name = `MobileSkill{i}`,
			Visible = scope:Computed(function(use): boolean
				return use(slot) <= SkillData.HOTBAR_SLOTS
			end),
			-- W29 / walka-G: the arc of the layer on a phone in landscape (Logic/PhoneHud `skill1`..`skill5`)
			AnchorPoint = PhoneLayout.Anchor(scope, `skill{i}`, Vector2.new(0.5, 0.5)),
			Position = PhoneLayout.Position(
				scope,
				`skill{i}`,
				UDim2.new(1, CENTER.X + offset.X, 1, CENTER.Y + offset.Y)
			),
			Size = PhoneLayout.Size(scope, `skill{i}`, UDim2.fromOffset(SIZE, SIZE)),
			AutoButtonColor = true,
			BackgroundColor3 = Theme.Iron.Raised, -- S136: the iron slot
			BackgroundTransparency = Theme.HudAlpha,
			Text = scope:Computed(function(use): string
				local id = use(skillId)
				local skill = id and SkillData.get(id)
				if skill and use(artShown) then
					return ""
				end
				return if skill then skill.glyph else tostring(use(slot) % 10)
			end),
			TextSize = Theme.TextSize.Large,
			FontFace = Theme.Fonts.BodyBold,
			TextColor3 = scope:Computed(function(use): Color3
				local id = use(skillId)
				return if id then props.Color(id) else Theme.Iron.TextMuted
			end),
			[OnEvent("Activated")] = function()
				if suppress[i] then
					suppress[i] = false
					return
				end
				props.Cast(Fusion.peek(slot))
			end,
			[OnEvent("InputBegan")] = function(input: InputObject)
				if input.UserInputType ~= Enum.UserInputType.Touch or not props.AimStart then
					return
				end
				local s = Fusion.peek(slot)
				if not props.AimStart(s) then
					return
				end
				local button = buttonsByIndex[i]
				local origin = if button
					then button.AbsolutePosition + button.AbsoluteSize / 2
					else Vector2.new(input.Position.X, input.Position.Y)
				-- the ring's reach in the layer's pixels: AIM.full screen points over the button's own scale
				if button and button.AbsoluteSize.X > 0 then
					local size = Fusion.peek(PhoneLayout.Compact) and PhoneHud.SKILL or SIZE
					ringSize:set(2 * PhoneHud.AIM.full * size / button.AbsoluteSize.X)
				end
				local dragging = false
				local moved: RBXScriptConnection
				local ended: RBXScriptConnection
				moved = UserInputService.InputChanged:Connect(function(other: InputObject)
					if other ~= input then
						return
					end
					local drag = Vector2.new(other.Position.X, other.Position.Y) - origin
					if props.AimMove then
						dragging = props.AimMove(s, drag) or dragging
					end
					if dragging then
						aimingAt:set(i)
					end
				end)
				ended = UserInputService.InputEnded:Connect(function(other: InputObject)
					if other ~= input then
						return
					end
					moved:Disconnect()
					ended:Disconnect()
					if Fusion.peek(aimingAt) == i then
						aimingAt:set(nil)
					end
					if dragging and props.AimEnd then
						local drag = Vector2.new(other.Position.X, other.Position.Y) - origin
						suppress[i] = true
						task.delay(0.3, function()
							suppress[i] = false
						end)
						props.AimEnd(s, drag.Magnitude > CANCEL_RADIUS)
					end
				end)
			end,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
				scope:New("UIStroke")({ Color = Theme.Brass.Line, Thickness = Theme.Stroke.Normal }),
				scope:New("UIPadding")({
					PaddingTop = UDim.new(0.2, 0),
					PaddingBottom = UDim.new(0.2, 0),
					PaddingLeft = UDim.new(0.2, 0),
					PaddingRight = UDim.new(0.2, 0),
				}),
				-- Inside the 20% padding: 1 / 0.6 of the content box = the whole button.
				ArtIcon.Image(scope, {
					Key = artKey,
					Size = UDim2.fromScale(1 / 0.6, 1 / 0.6),
					Position = UDim2.fromScale(0.5, 0.5),
					AnchorPoint = Vector2.new(0.5, 0.5),
					Corner = UDim.new(0.5, 0),
				}),
				-- walka-G: the PC bar's states (the overlays fill the whole button: 1 / 0.6 of the padded box)
				scope:New("Frame")({
					Name = "State",
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = UDim2.fromScale(0.5, 0.5),
					Size = UDim2.fromScale(1 / 0.6, 1 / 0.6),
					BackgroundTransparency = 1,
					ZIndex = 2,
					[Children] = SkillSlotState.overlays(scope, state, Theme.Corner.Round, Theme.TextSize.Body) :: any,
				}),
				-- owner 2026-12-16: the charges ready of a skill with more than one (Hunter's Snare, Disengage), like the
				-- PC bar's (SkillBar), at the bottom of the round button
				scope:New("TextLabel")({
					Name = "Charges",
					AnchorPoint = Vector2.new(0.5, 1),
					Position = UDim2.fromScale(0.5, 1.28),
					Size = UDim2.fromOffset(16, 16),
					BackgroundTransparency = 1,
					Text = scope:Computed(function(use): string
						local id = use(skillId)
						local skillsState = use(skillsBranch)
						local entry = if id
								and type(skillsState) == "table"
								and type(skillsState.charges) == "table"
							then skillsState.charges[id]
							else nil
						if type(entry) ~= "table" or (entry.max or 1) <= 1 then
							return ""
						end
						return tostring(
							Roll.chargesShown(
								entry.n or 0,
								entry.max,
								entry.at or 0,
								entry.cd or 1,
								use(SkillSlotState.Now)
							)
						)
					end),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Brass.Bright,
					TextStrokeTransparency = 0.2,
					ZIndex = 6,
				}),
				-- walka-G: while aiming, the reach round the button and a "×" on it (back onto it cancels)
				scope:New("Frame")({
					Name = "AimRing",
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = UDim2.fromScale(0.5, 0.5),
					Size = scope:Computed(function(use): UDim2
						return UDim2.fromOffset(use(ringSize), use(ringSize))
					end),
					BackgroundTransparency = 1,
					Visible = aiming,
					ZIndex = 7,
					[Children] = {
						scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
						scope:New("UIStroke")({
							Color = Theme.Brass.Bright,
							Thickness = Theme.Stroke.Normal,
							Transparency = 0.3,
						}),
					},
				}),
				scope:New("TextLabel")({
					Name = "AimCancel",
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = UDim2.fromScale(0.5, 0.5),
					Size = UDim2.fromScale(1 / 0.6, 1 / 0.6),
					BackgroundColor3 = Theme.Shade,
					BackgroundTransparency = 0.3,
					Visible = aiming,
					Text = "×",
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Large,
					TextColor3 = Theme.Iron.Text,
					ZIndex = 8,
					[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
				}),
				-- the plate's centre from the button's (the content box inside the 20 % padding has the same centre)
				if props.Cost
					then CostBadge.new(scope, {
						SkillId = skillId,
						Cost = props.Cost,
						Tick = tick,
						TextSize = Theme.TextSize.Small,
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = scope:Computed(function(use): UDim2
							local phone = use(PhoneLayout.Compact)
							local dx, dy = SkillCostBadge.arcPlate(
								if phone then PhoneHud.ANGLES[i] else angle,
								if phone then PhoneHud.SKILL else SIZE,
								if phone then SkillCostBadge.RIM.phone else SkillCostBadge.RIM.tablet
							)
							return UDim2.new(0.5, dx, 0.5, dy)
						end),
					})
					else nil :: any,
			},
		})
		buttonsByIndex[i] = button :: GuiObject
		table.insert(buttons, button)
	end

	-- `place`: its place on a phone in landscape (Logic/PhoneHud)
	local function smallButton(
		name: string,
		place: string,
		position: UDim2,
		text: Fusion.UsedAs<string>,
		onClick: () -> (),
		extra: Instance?
	)
		-- walka-G: round 52 on a phone (44 points), the tablet's 84 x 44 otherwise
		return scope:New("TextButton")({
			Name = name,
			AnchorPoint = PhoneLayout.Anchor(scope, place, Vector2.new(0.5, 0.5)),
			Position = PhoneLayout.Position(scope, place, position),
			Size = PhoneLayout.Size(scope, place, UDim2.fromOffset(HudStack.SMALL.w, HudStack.SMALL.h)),
			BackgroundColor3 = Theme.Iron.Raised,
			BackgroundTransparency = Theme.HudAlpha,
			Text = text,
			FontFace = Theme.Fonts.BodyBold,
			-- a round 52 holds "Target" at Caption (50 px), not at Small (57)
			TextSize = PhoneLayout.Pick(scope, Theme.TextSize.Caption, Theme.TextSize.Small),
			TextColor3 = Theme.Iron.Heading,
			[OnEvent("Activated")] = onClick,
			[Children] = {
				scope:New("UICorner")({
					CornerRadius = PhoneLayout.Pick(scope, Theme.Corner.Round, Theme.Corner.Small),
				}),
				scope:New("UIStroke")({ Color = Theme.Brass.Line, Thickness = Theme.Stroke.Thin }),
				extra :: any,
			},
		})
	end

	-- walka-G (P3): five dots over the page button, one per skill of the other page, lit while it is ready
	local dots = {}
	for i = 1, 5 do
		local other = scope:Computed(function(use): number
			return (1 - use(page)) * 5 + i
		end)
		local state = SkillSlotState.new(scope, skillAt(other), props.Usable)
		table.insert(
			dots,
			scope:New("Frame")({
				Name = `Dot{i}`,
				LayoutOrder = i,
				Size = UDim2.fromOffset(PhoneHud.DOTS.dot, PhoneHud.DOTS.dot),
				BackgroundColor3 = scope:Computed(function(use): Color3
					return if use(state.ready) then Theme.Iron.Success else Theme.Iron.TextMuted
				end),
				BackgroundTransparency = scope:Computed(function(use): number
					return if use(state.skill) == nil then 1 elseif use(state.ready) then 0 else 0.5
				end),
				[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			})
		)
	end
	local pageDots = scope:New("Frame")({
		Name = "PageDots",
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.new(0.5, 0, 0, -(PhoneHud.DOTS.y - PhoneHud.PAGE_Y - 52)),
		Size = UDim2.fromOffset(5 * PhoneHud.DOTS.dot + 4 * PhoneHud.DOTS.gap, PhoneHud.DOTS.h),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, PhoneHud.DOTS.gap),
			}),
			dots :: any,
		},
	})

	return scope:New("Frame")({
		Name = "MobileSkills",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Visible = Device.Touch,
		[Children] = {
			buttons :: any,
			smallButton(
				"Page",
				"page",
				UDim2.new(1, HudStack.PAGE.x, 1, HudStack.PAGE.y),
				-- walka-G: "⇄ 1/2" (the long "Skills 1/2" did not fit)
				scope:Computed(function(use): string
					return Text.get(use, "hud.page", { page = use(page) + 1 })
				end),
				function()
					page:set(1 - Fusion.peek(page))
				end,
				pageDots
			),
			smallButton(
				"Target",
				"targetButton",
				UDim2.new(1, HudStack.TARGET.x, 1, HudStack.TARGET.y),
				Text.T(scope, "hud.targetButton"),
				props.SelectTarget
			),
		},
	})
end

return MobileSkills
