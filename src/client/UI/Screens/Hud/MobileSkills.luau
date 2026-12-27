--!strict
-- Touch skill buttons (DESIGN §14.1, §23): five round buttons in an arc around the attack button, a page
-- switch for slots 6–10 (S137: 8 slots; S156: 10 again, two full pages) and a "target" button (nearest enemy).
-- Hidden on PC.
-- S28: dragging a button aims an area skill (the preview follows the finger, release casts there, coming back onto
-- the button cancels); a tap casts as before.
-- HUD R02 (package `telefon`, audit R01 telefon P1-P3 + P8, accepted):
-- * the arc of the layer (Logic/PhoneHud.arc(h): 84 / 58 on radius 156 on a tall layer, 80 / 52 on 128 on a short
--   one), every button GAP_TOUCH apart; a tablet keeps Logic/HudStack.ARC until package uklad-2;
-- * the PC bar's state on every button (Logic/SkillSlotState, the same module as Hud/SkillBar): the clock dial with the
--   seconds (Hud/CooldownDial, round), the ready flash and an amber rim while ready, one state channel (the wrong weapon
--   greys it with a mark, out of range a red line on top, no mana / energy a red cost plate and the picture dimmed),
--   the global cooldown a thin amber rim; the cost on a plate at the bottom inside the button (the critic: nothing on
--   the rim); no TextScaled (UI-ZASADY §8);
-- * the page button "1⇄2" (52 x 52 on a phone, the long "Skills 1/2" did not fit) with five dots: the other page's
--   skills, amber while ready, so a ready skill there shows without turning the page;
-- * a press held HOLD seconds opens the skill's tooltip, which stays until a tap beside it (its "More ›" shows the
--   details); the release of that press casts nothing, a drag (an aim) cancels the hold;
-- * the game's own jump button inside the arc (Hud/JumpButton, audit P1);
-- * walka-G (merged): drag aiming reaches its full range at PhoneHud.AIM.full points, a ring of that reach round the
--   button while aiming and a "×" on it (back onto it cancels), one threshold (AIM.start) for starting and cancelling;
-- * the five skills stand in one box from the corner, the player's "actionBar" element on a phone (UI/HudSlots via
--   Hud/TouchControl), the page and target buttons are their own elements.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local CooldownDial = require(script.Parent.CooldownDial)
local CostBadge = require(script.Parent.Parent.Parent.Components.CostBadge)
local Device = require(script.Parent.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudSlots = require(script.Parent.Parent.Parent.HudSlots)
local HudStack = require(ReplicatedStorage.Shared.Logic.HudStack)
local JumpButton = require(script.Parent.JumpButton)
local Motion = require(script.Parent.Parent.Parent.Motion)
local Paths = require(ReplicatedStorage.Shared.Logic.Paths)
local PhoneControls = require(ReplicatedStorage.Shared.Logic.PhoneControls)
local PhoneHud = require(ReplicatedStorage.Shared.Logic.PhoneHud)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local Popover = require(ReplicatedStorage.Shared.Logic.Popover)
local Roll = require(ReplicatedStorage.Shared.Logic.Roll)
local Scale = require(script.Parent.Parent.Parent.Scale)
local SkillData = require(ReplicatedStorage.Shared.Data.Skills)
local SkillInfo = require(script.Parent.Parent.Parent.SkillInfo)
local SkillSlotState = require(ReplicatedStorage.Shared.Logic.SkillSlotState)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local TipText = require(ReplicatedStorage.Shared.Logic.TipText)
local TouchControl = require(script.Parent.TouchControl)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children, OnEvent, Out = Fusion.Children, Fusion.OnEvent, Fusion.Out

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Cast: (slot: number) -> (),
	Color: (skillId: string) -> Color3,
	-- owner 2026-10-21: the cost a cast takes now and its resource (SkillController.Cost; nil: no badge)
	Cost: ((skillId: string) -> (number, string?))?,
	SelectTarget: () -> (),
	-- HUD R02: SkillController.Usable (resource, range, element; nil: no state channel)
	Usable: ((skillId: string) -> (boolean, boolean, boolean))?,
	-- S28 drag aiming (SkillController.AimStart / AimMove / AimEnd).
	AimStart: ((slot: number) -> boolean)?,
	AimMove: ((slot: number, drag: Vector2) -> boolean)?,
	AimEnd: ((slot: number, cast: boolean) -> ())?,
}

-- walka-G: releasing this close to the button cancels an aim (the same distance starts it, PhoneHud.AIM)
local CANCEL_RADIUS = PhoneHud.AIM.start
-- HUD R02 (audit P8): a press held this long opens the sticky tooltip; a finger that moves this far first is a drag
local HOLD = 0.5
local HOLD_SLOP = 12
local TIP_WIDTH = 300
local TIP_PAD = 10
-- The cost plate inside a button: Caption (15 = 12.7 pt on a phone) on a dark plate.
local PLATE_TEXT = Theme.TextSize.Caption
-- The page button's dots.
local DOT = 6
local DOT_GAP = 3

-- A tablet's arc (Logic/HudStack.ARC) until package uklad-2.
local ARC = HudStack.ARC
local SIZE = ARC.size
local CENTER = Vector2.new(ARC.x, ARC.y)
local RADIUS = ARC.radius
local ANGLES = ARC.angles

-- The wrong weapon's mark in the button's upper right (a red ring with a bar, drawn in code; as Hud/SkillBar).
local function weaponMark(scope: Scope, visible: Fusion.UsedAs<boolean>): Instance
	return scope:New("Frame")({
		Name = "WeaponMark",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.85, 0.15),
		Size = UDim2.fromOffset(16, 16),
		BackgroundColor3 = Theme.Iron.Sunken,
		Visible = visible,
		ZIndex = 7,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
			scope:New("UIStroke")({ Thickness = 2, Color = Theme.Badge.Urgent }),
			scope:New("Frame")({
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.new(0.8, 0, 0, 2),
				Rotation = 45,
				BackgroundColor3 = Theme.Badge.Urgent,
				BorderSizePixel = 0,
				ZIndex = 7,
			}),
		},
	})
end

local function MobileSkills(scope: Scope, props: Props): Instance
	local page = scope:Value(0)
	local hotbar = State.Value({ "character", "hotbar" })
	local classId = State.Value({ "character", "class" })
	local level = State.Value({ "character", "level" })
	local pathState = State.Value({ "character", "path" })
	local equipment = State.Value({ "character", "equipment" })
	local ranks = State.Value({ "character", "ranks" })
	-- The character as Logic/Paths reads it, tracked by `use`.
	local function charOf(use: any): Paths.Char
		return {
			class = use(classId) or "",
			level = use(level) or 1,
			path = use(pathState),
			equipment = use(equipment),
			ranks = use(ranks),
		}
	end
	local cooldowns = State.Value({ "skills" })
	local now = scope:Value(Workspace:GetServerTimeNow())
	-- refreshes the cost badges, the state channel and the page dots (five times a second, only on touch)
	local tick = scope:Value(0)
	local busyUntil = scope:Computed(function(use): number
		return SkillSlotState.busyUntil(use(cooldowns))
	end)
	local acc = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			if not Fusion.peek(Device.Touch) then
				return
			end
			-- the clock runs only until the last cooldown has ended (+ a frame for the ready flash)
			local t = Workspace:GetServerTimeNow()
			if t <= Fusion.peek(busyUntil) + 0.1 then
				now:set(t)
			end
			acc += dt
			if acc >= 0.2 then
				acc = 0
				tick:set(Fusion.peek(tick) + 1)
			end
		end)
	)
	-- a new cooldown starts the clock from its first frame
	scope:Observer(cooldowns):onChange(function()
		now:set(Workspace:GetServerTimeNow())
	end)
	local mark = scope:Computed(function(use): string
		return Text.get(use, "format.decimal") -- "2,5" in Polish
	end)
	local places = PhoneLayout.Places
	local compact = PhoneLayout.Compact
	-- the arc of the layer now (PhoneHud.arc(h)); its places come with PhoneLayout.Places
	local arc = scope:Computed(function(use): PhoneHud.Arc
		return PhoneHud.arc(use(Scale.HudSize).Y)
	end)

	-- The sticky tooltip (audit P8): the slot it tells about, its anchor (layer px) and whether the details show.
	local tipSlot = scope:Value(nil :: number?)
	local tipAnchor = scope:Value({ left = 0, top = 0, right = 0, bottom = 0 } :: Popover.Rect)
	local tipExpanded = scope:Value(false)
	local tipSize = scope:Value(Vector2.zero)
	local function closeTip()
		tipSlot:set(nil)
		tipExpanded:set(false)
	end
	-- walka-G: the button being dragged to aim (nil: none) and the aim ring's diameter in this layer's pixels
	local aimingAt = scope:Value(nil :: number?)
	local ringSize = scope:Value(0)

	local buttons = {}
	local buttonsByIndex: { [number]: GuiObject } = {}
	local suppress: { [number]: boolean } = {}
	for i, angle in ANGLES do
		local slot = scope:Computed(function(use): number
			return use(page) * PhoneControls.PAGE_SIZE + i
		end)
		local skillId = scope:Computed(function(use): string?
			local bar = use(hotbar)
			return if type(bar) == "table" then bar[tostring(use(slot))] else nil
		end)
		local skill = scope:Computed(function(use): SkillData.SkillDef?
			local id = use(skillId)
			return if id then SkillData.get(id) else nil
		end)
		local aiming = scope:Computed(function(use): boolean
			return use(aimingAt) == i
		end)
		-- S119: the skill's picture fills the round button once loaded (the glyph or slot number otherwise).
		local artKey = scope:Computed(function(use): string?
			local id = use(skillId)
			return if id and use(skill) then UiArt.skill(id) else nil
		end)
		local artShown = ArtIcon.Shown(scope, artKey)
		-- this button's side now (the phone arc's skill size, a tablet's 68)
		local side = scope:Computed(function(use): number
			return if use(compact) then use(arc).skill else SIZE
		end)

		-- HUD R02: the PC bar's state (Logic/SkillSlotState); the dial's 100% changes with a cast, never per frame
		local total = scope:Computed(function(use): number
			local id = use(skillId)
			if not id then
				return SkillData.GCD
			end
			return SkillSlotState.total(charOf(use), id, use(cooldowns))
		end)
		local view = scope:Computed(function(use): SkillSlotState.View
			local own, gcd = SkillSlotState.remaining(use(cooldowns), use(skillId), use(now))
			return SkillSlotState.view(use(skill) ~= nil, own, gcd, use(total))
		end)
		local fraction = scope:Computed(function(use): number
			return use(view).fraction
		end)
		local globalFraction = scope:Computed(function(use): number
			return use(view).globalFraction
		end)
		-- S28: a short flash when a real cooldown (not just the global one) ends
		local flash = scope:Value(1)
		local wasCooling = false
		scope:Observer(view):onChange(function()
			local v = Fusion.peek(view)
			if SkillSlotState.cooling(v.left) then
				wasCooling = true
			elseif v.left <= 0 and wasCooling then
				wasCooling = false
				flash:set(0.15)
				task.delay(0.12, function()
					flash:set(0.5)
				end)
				task.delay(0.24, function()
					flash:set(1)
				end)
			end
		end)
		-- one state channel: weapon > range > resource
		local channel = scope:Computed(function(use): SkillSlotState.Channel?
			use(tick)
			local id = use(skillId)
			if not id or use(skill) == nil or not props.Usable then
				return nil
			end
			local resource, range, element = props.Usable(id)
			return SkillSlotState.channel(element, range, resource)
		end)
		local function channelIs(name: SkillSlotState.Channel): Fusion.Computed<boolean>
			return scope:Computed(function(use): boolean
				return use(channel) == name
			end)
		end
		local empty = scope:Computed(function(use): boolean
			return use(skill) == nil
		end)

		-- the hold that opens the tooltip (cancelled by a release, a drag)
		local holdToken = 0
		local function openTip()
			local own = buttonsByIndex[i]
			local rect = if own then HudSlots.rectOf(own) else nil
			if rect then
				tipAnchor:set(rect)
			end
			tipExpanded:set(false)
			tipSlot:set(Fusion.peek(slot))
		end

		local button = scope:New("TextButton")({
			Name = `MobileSkill{i}`,
			Visible = scope:Computed(function(use): boolean
				return use(slot) <= SkillData.HOTBAR_SLOTS
			end),
			-- a phone: the arc's place inside the box from the corner (its corner = the layer's); a tablet: the centre
			AnchorPoint = PhoneLayout.Pick(scope, Vector2.new(1, 1), Vector2.new(0.5, 0.5)),
			Position = scope:Computed(function(use): UDim2
				if use(compact) then
					local p = use(places)[`skill{i}`]
					return UDim2.new(1, -p.x, 1, -p.y)
				end
				local rad = math.rad(angle)
				return UDim2.new(1, CENTER.X + math.cos(rad) * RADIUS, 1, CENTER.Y - math.sin(rad) * RADIUS)
			end),
			Size = scope:Computed(function(use): UDim2
				return UDim2.fromOffset(use(side), use(side))
			end),
			AutoButtonColor = false,
			-- S136: the iron slot; HUD R02: an empty one darker
			BackgroundColor3 = scope:Computed(function(use): Color3
				return if use(empty) then Theme.Slot.Empty else Theme.Iron.Raised
			end),
			-- UI review 2: an empty slot is quieter than a filled one
			BackgroundTransparency = scope:Computed(function(use): number
				return if use(empty) then 0.5 else Theme.HudAlpha
			end),
			Text = scope:Computed(function(use): string
				local s = use(skill)
				if s and use(artShown) then
					return ""
				end
				return if s then s.glyph else tostring(use(slot) % 10)
			end),
			FontFace = Theme.Fonts.BodyBold,
			TextSize = scope:Computed(function(use): number
				return math.floor(use(side) * 0.45)
			end),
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
				if input.UserInputType ~= Enum.UserInputType.Touch then
					return
				end
				local s = Fusion.peek(slot)
				local start = Vector2.new(input.Position.X, input.Position.Y)
				holdToken += 1
				local mine = holdToken
				if Fusion.peek(skill) ~= nil then
					task.delay(HOLD, function()
						if holdToken == mine then
							holdToken += 1
							suppress[i] = true -- the release of a hold casts nothing
							openTip()
						end
					end)
				end
				local aims = props.AimStart ~= nil and props.AimStart(s)
				local own = buttonsByIndex[i]
				local origin = if own then own.AbsolutePosition + own.AbsoluteSize / 2 else start
				-- walka-G: the ring's reach in the layer's pixels: AIM.full screen points over the button's own scale
				if own and own.AbsoluteSize.X > 0 then
					ringSize:set(2 * PhoneHud.AIM.full * Fusion.peek(side) / own.AbsoluteSize.X)
				end
				local dragging = false
				local moved: RBXScriptConnection
				local ended: RBXScriptConnection
				moved = UserInputService.InputChanged:Connect(function(other: InputObject)
					if other ~= input then
						return
					end
					local at = Vector2.new(other.Position.X, other.Position.Y)
					if holdToken == mine and (at - start).Magnitude > HOLD_SLOP then
						holdToken += 1 -- a drag is no hold
					end
					if aims and props.AimMove then
						dragging = props.AimMove(s, at - origin) or dragging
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
					if holdToken == mine then
						holdToken += 1
					end
					if Fusion.peek(aimingAt) == i then
						aimingAt:set(nil)
					end
					if aims and dragging and props.AimEnd then
						local drag = Vector2.new(other.Position.X, other.Position.Y) - origin
						suppress[i] = true
						props.AimEnd(s, drag.Magnitude > CANCEL_RADIUS)
					end
					if suppress[i] then
						task.delay(0.3, function()
							suppress[i] = false
						end)
					end
				end)
			end,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
				-- the rim: amber while ready (the glow of readiness), brass otherwise
				scope:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Thickness = Theme.Stroke.Normal,
					Color = scope:Computed(function(use): Color3
						if use(view).phase == "ready" and use(channel) == nil then
							return Theme.Glow.Ready
						end
						return Theme.Brass.Line
					end),
					Transparency = scope:Computed(function(use): number
						return if use(empty) then 0.7 else 0
					end),
				}),
				ArtIcon.Image(scope, { Key = artKey, Corner = UDim.new(0.5, 0) }),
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
					ZIndex = 9,
					[Children] = {
						scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
						scope:New("UIStroke")({
							Color = Theme.Brass.Bright,
							Thickness = Theme.Stroke.Normal,
							Transparency = 0.3,
						}),
					},
				}),
				scope:New("TextLabel")({
					Name = "AimCancel",
					Size = UDim2.fromScale(1, 1),
					BackgroundColor3 = Theme.Shade,
					BackgroundTransparency = 0.3,
					Visible = aiming,
					Text = "×",
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Large,
					TextColor3 = Theme.Iron.Text,
					ZIndex = 10,
					[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
				}),
				-- the one veil of a state channel (grey: weapon, lighter: range, dim: resource)
				scope:New("Frame")({
					Name = "StateTint",
					Size = UDim2.fromScale(1, 1),
					BackgroundColor3 = Theme.Shade,
					BackgroundTransparency = scope:Computed(function(use): number
						local c = use(channel)
						return if c == "weapon" then 0.35 elseif c == "range" then 0.55 else 0.5
					end),
					Visible = scope:Computed(function(use): boolean
						return use(channel) ~= nil
					end),
					ZIndex = 2,
					[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
				}),
				-- the own cooldown: a round clock dial
				CooldownDial(scope, { Fraction = fraction, Hand = true, Round = true, ZIndex = 3 }),
				-- the seconds a little over the centre, clear of the cost plate at the bottom
				scope:New("TextLabel")({
					Name = "Seconds",
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = UDim2.fromScale(0.5, 0.4),
					Size = UDim2.new(1, 0, 0, Theme.TextSize.Body),
					BackgroundTransparency = 1,
					Text = scope:Computed(function(use): string
						local v = use(view)
						return if v.phase == "cooldown" then SkillSlotState.seconds(v.left, use(mark)) else ""
					end),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Iron.Text,
					TextStrokeColor3 = Theme.Shade,
					TextStrokeTransparency = 0.1,
					ZIndex = 5,
				}),
				-- the global cooldown: a thin amber rim that fades as it runs out, no number
				scope:New("Frame")({
					Name = "GlobalRim",
					Size = UDim2.fromScale(1, 1),
					BackgroundTransparency = 1,
					Visible = scope:Computed(function(use): boolean
						return use(globalFraction) > 0
					end),
					ZIndex = 5,
					[Children] = {
						scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
						scope:New("UIStroke")({
							ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
							Thickness = 2,
							Color = Theme.Glow.Lamp,
							Transparency = scope:Computed(function(use): number
								return 0.85 - 0.75 * use(globalFraction)
							end),
						}),
					},
				}),
				-- out of range: a red line on top
				scope:New("Frame")({
					Name = "RangeLine",
					AnchorPoint = Vector2.new(0.5, 0),
					Position = UDim2.new(0.5, 0, 0, 5),
					Size = UDim2.new(0.5, 0, 0, 3),
					BackgroundColor3 = Theme.Badge.Urgent,
					BorderSizePixel = 0,
					Visible = channelIs("range"),
					ZIndex = 6,
					[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
				}),
				weaponMark(scope, channelIs("weapon")),
				-- ready again (S28)
				scope:New("Frame")({
					Name = "ReadyFlash",
					Size = UDim2.fromScale(1, 1),
					BackgroundColor3 = Theme.Glow.Hot,
					BackgroundTransparency = flash,
					ZIndex = 6,
					[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
				}),
				-- owner 2026-12-16: the charges ready of a skill with more than one (Hunter's Snare, Disengage), like the
				-- PC bar's (SkillBar), top left (the cost plate is at the bottom)
				scope:New("TextLabel")({
					Name = "Charges",
					Position = UDim2.fromScale(0.12, 0.08),
					Size = UDim2.fromOffset(16, 16),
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
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Brass.Bright,
					TextStrokeTransparency = 0.2,
					ZIndex = 7,
				}),
				-- the cost on a plate at the bottom inside (red while short)
				if props.Cost
					then CostBadge.new(scope, {
						SkillId = skillId,
						Cost = props.Cost,
						Tick = tick,
						Short = channelIs("resource"),
						TextSize = PLATE_TEXT,
						AnchorPoint = Vector2.new(0.5, 1),
						Position = UDim2.new(0.5, 0, 1, -3),
					})
					else nil :: any,
			},
		})
		Motion.feedback(scope, button :: GuiButton, UDim.new(0.5, 0))
		buttonsByIndex[i] = button :: GuiObject
		table.insert(buttons, button)
	end
	-- a turned page closes the tooltip of the other page's skill
	scope:Observer(page):onChange(closeTip)

	-- the five skills in one box from the corner on a phone (the player's "actionBar"), the whole layer on a tablet
	local arcBox = scope:New("Frame")({
		Name = "Arc",
		AnchorPoint = Vector2.new(1, 1),
		Position = UDim2.fromScale(1, 1),
		Size = scope:Computed(function(use): UDim2
			if not use(compact) then
				return UDim2.fromScale(1, 1)
			end
			local size: Vector2 = use(Scale.HudSize)
			local w, h = PhoneControls.arcBox(size.X, size.Y)
			return UDim2.fromOffset(w, h)
		end),
		BackgroundTransparency = 1,
		[Children] = buttons :: any,
	})
	TouchControl.bindPhone(scope, "actionBar", arcBox :: GuiObject, { hide = false })

	-- The page button "1⇄2" with the other page's dots (audit P3).
	local dots = scope:Computed(function(use): { PhoneControls.Dot }
		use(tick)
		return PhoneControls.dots(use(hotbar), use(cooldowns), use(now), use(page))
	end)
	local anyReady = scope:Computed(function(use): boolean
		return PhoneControls.readyCount(use(dots)) > 0
	end)
	local dotFrames = {}
	for i = 1, PhoneControls.PAGE_SIZE do
		local state = scope:Computed(function(use): PhoneControls.Dot
			return use(dots)[i]
		end)
		table.insert(
			dotFrames,
			scope:New("Frame")({
				Name = `Dot{i}`,
				LayoutOrder = i,
				Size = UDim2.fromOffset(DOT, DOT),
				BackgroundColor3 = scope:Computed(function(use): Color3
					return if use(state) == "ready" then Theme.Glow.Ready else Theme.Iron.TextMuted
				end),
				BackgroundTransparency = scope:Computed(function(use): number
					local s = use(state)
					return if s == "ready" then 0 elseif s == "cooling" then 0.35 else 1
				end),
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
					scope:New("UIStroke")({
						Thickness = 1,
						Color = Theme.Iron.TextMuted,
						Transparency = scope:Computed(function(use): number
							return if use(state) == "empty" then 0.2 else 1
						end),
					}),
				},
			})
		)
	end
	local pageButton = scope:New("TextButton")({
		Name = "Page",
		AnchorPoint = PhoneLayout.Anchor(scope, "page", Vector2.new(0.5, 0.5)),
		Position = PhoneLayout.Position(scope, "page", UDim2.new(1, HudStack.PAGE.x, 1, HudStack.PAGE.y)),
		Size = PhoneLayout.Size(scope, "page", UDim2.fromOffset(HudStack.SMALL.w, HudStack.SMALL.h)),
		AutoButtonColor = false,
		BackgroundColor3 = Theme.Iron.Raised,
		BackgroundTransparency = Theme.HudAlpha,
		Text = "",
		[OnEvent("Activated")] = function()
			page:set(1 - Fusion.peek(page))
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Normal,
				Color = scope:Computed(function(use): Color3
					return if use(anyReady) then Theme.Glow.Ready else Theme.Brass.Line
				end),
			}),
			-- "1⇄2": the page shown now in amber
			scope:New("TextLabel")({
				Name = "Pages",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.new(0.5, 0, 0.5, -5),
				Size = UDim2.new(1, 0, 0, Theme.TextSize.Small + 2),
				BackgroundTransparency = 1,
				RichText = true,
				Text = scope:Computed(function(use): string
					local amber = Theme.hex(Theme.Glow.Ready)
					local first, second = "1", "2"
					if use(page) == 0 then
						first = `<font color="{amber}">1</font>`
					else
						second = `<font color="{amber}">2</font>`
					end
					return Text.get(use, "hud.pageSwitch", { first = first, second = second })
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Iron.TextMuted,
			}),
			scope:New("Frame")({
				Name = "Dots",
				AnchorPoint = Vector2.new(0.5, 1),
				Position = UDim2.new(0.5, 0, 1, -7),
				Size = UDim2.fromOffset(PhoneControls.PAGE_SIZE * (DOT + DOT_GAP) - DOT_GAP, DOT),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, DOT_GAP),
					}),
					dotFrames :: any,
				},
			}),
		},
	})
	Motion.feedback(scope, pageButton :: GuiButton, Theme.Corner.Small)
	TouchControl.bindPhone(scope, "page", pageButton :: GuiObject)

	-- The target button: the HUD icon, its caption until the sheet is uploaded.
	local targetButton = scope:New("TextButton")({
		Name = "Target",
		AnchorPoint = PhoneLayout.Anchor(scope, "targetButton", Vector2.new(0.5, 0.5)),
		Position = PhoneLayout.Position(scope, "targetButton", UDim2.new(1, HudStack.TARGET.x, 1, HudStack.TARGET.y)),
		Size = PhoneLayout.Size(scope, "targetButton", UDim2.fromOffset(HudStack.SMALL.w, HudStack.SMALL.h)),
		AutoButtonColor = false,
		BackgroundColor3 = Theme.Iron.Raised,
		BackgroundTransparency = Theme.HudAlpha,
		Text = "",
		[OnEvent("Activated")] = props.SelectTarget,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ Color = Theme.Brass.Line, Thickness = Theme.Stroke.Normal }),
			TouchControl.face(scope, {
				Key = UiArt.hudIcon("target"),
				Caption = Text.T(scope, "hud.targetButton"),
				Room = scope:Computed(function(use): number
					local p = use(places).targetButton
					return if use(compact) and p then p.w else HudStack.SMALL.w
				end),
			}) :: any,
		},
	})
	Motion.feedback(scope, targetButton :: GuiButton, Theme.Corner.Small)
	TouchControl.bindPhone(scope, "targetButton", targetButton :: GuiObject)

	-- The sticky tooltip: beside the pressed button, until a tap outside it.
	local tip = scope:Computed(function(use): SkillInfo.TooltipText?
		local s = use(tipSlot)
		local bar = use(hotbar)
		local id = if s and type(bar) == "table" then bar[tostring(s)] else nil
		local def = if type(id) == "string" then SkillData.get(id) else nil
		if not def then
			return nil
		end
		local rank = math.max(1, Paths.skillRank(charOf(use), def.id))
		return SkillInfo.tooltip(use, def, rank)
	end)
	local hasDetails = scope:Computed(function(use): boolean
		local t = use(tip)
		return t ~= nil and t.details ~= nil and t.details ~= ""
	end)
	local tipPanel = scope:New("Frame")({
		Name = "SkillTip",
		Visible = scope:Computed(function(use): boolean
			return use(tip) ~= nil
		end),
		Position = scope:Computed(function(use): UDim2
			local hud: Vector2 = use(Scale.HudSize)
			local own = use(tipSize) / math.max(use(Scale.Value), 0.01)
			local rect = Popover.place(
				use(tipAnchor),
				{ w = own.X, h = own.Y },
				{ left = 0, top = 0, right = hud.X, bottom = hud.Y },
				{ prefer = "left" :: Popover.Side, gap = 8 }
			)
			return UDim2.fromOffset(rect.left, rect.top)
		end),
		Size = UDim2.fromOffset(TIP_WIDTH, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		[Out("AbsoluteSize")] = tipSize,
		BackgroundColor3 = Theme.ItemTip.Surface,
		ZIndex = 20,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ Thickness = 2, Color = Theme.Brass.Line }),
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, TIP_PAD),
				PaddingBottom = UDim.new(0, TIP_PAD),
				PaddingLeft = UDim.new(0, TIP_PAD),
				PaddingRight = UDim.new(0, TIP_PAD),
			}),
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 6),
			}),
			scope:New("TextLabel")({
				Name = "Body",
				LayoutOrder = 1,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				RichText = true,
				TextWrapped = true,
				TextXAlignment = Enum.TextXAlignment.Left,
				Text = scope:Computed(function(use): string
					local t = use(tip)
					if not t then
						return ""
					end
					local composed = TipText.compose(t.short, t.details, use(tipExpanded), nil)
					-- owner 2026-12-08: a lone "<" in rich text printed the tags (TipText.safeRich)
					return if use(hasDetails) then TipText.safeRich(composed) else composed
				end),
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Iron.Text,
				ZIndex = 21,
			}),
			scope:New("TextButton")({
				Name = "More",
				LayoutOrder = 2,
				Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
				Visible = hasDetails,
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					return Text.get(use, if use(tipExpanded) then "ui.details.less" else "ui.details.more")
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Glow.Ready,
				TextXAlignment = Enum.TextXAlignment.Right,
				ZIndex = 21,
				[OnEvent("Activated")] = function()
					tipExpanded:set(not Fusion.peek(tipExpanded))
				end,
			}),
		},
	})
	-- a tap anywhere but on the tooltip closes it (PlayerGui:GetGuiObjectsAtPosition takes the input's position)
	table.insert(
		scope,
		UserInputService.InputBegan:Connect(function(input: InputObject)
			if Fusion.peek(tipSlot) == nil then
				return
			end
			local kind = input.UserInputType
			if kind ~= Enum.UserInputType.Touch and kind ~= Enum.UserInputType.MouseButton1 then
				return
			end
			local playerGui = Players.LocalPlayer:FindFirstChildOfClass("PlayerGui")
			if playerGui then
				for _, hit in playerGui:GetGuiObjectsAtPosition(input.Position.X, input.Position.Y) do
					if hit == tipPanel or hit:IsDescendantOf(tipPanel) then
						return
					end
				end
			end
			closeTip()
		end)
	)

	return scope:New("Frame")({
		Name = "MobileSkills",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Visible = Device.Touch,
		[Children] = {
			arcBox,
			-- the game's own jump button inside the arc (Roblox's is hidden on a phone)
			JumpButton(scope),
			pageButton,
			targetButton,
			tipPanel,
		},
	})
end

return MobileSkills
