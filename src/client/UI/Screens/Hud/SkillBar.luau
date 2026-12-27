--!strict
-- Skill bar (DESIGN §14.1): 10 slots on keys 1–0. Cooldown as a darkening sweep with seconds left (the
-- global cooldown too), a flash when it is ready again (S28), red when mana/energy is short, grey with a red key when
-- the target is out of range. The tooltip is UI/SkillInfo (shape, numbers, next level, breakpoints).
-- Drag skills from the skill window or between slots; a slot dragged off the bar clears it (audit R01; it was a
-- right click); click casts. walka-A: Shift + right click marks the skill for Auto Hunt (an "A" on the slot, at most 3).
-- S57: rank and numbers through Logic/Paths (skillRank, effectiveFor: chosen breakpoints, modify nodes).
-- Owner 2026-10-21: the cost in the top-left corner (Components/CostBadge: blue mana, yellow energy), on a plate half
-- over the slot's top edge (~17 real pixels on any screen; never over the picture's centre, the seconds or the key).
-- HUD R02 (package `pasek`, audit hud.pasek P1-P3, the critic's second pass; Logic/SkillSlotState decides, the phone's
-- arc reads the same module):
-- * the own cooldown is a clock dial (Hud/CooldownDial: a dark wedge ~60% under a bright hand) with 20-px seconds; the
--   global cooldown is only a thin amber rim (no number); the ready flash stays;
-- * one state channel (no veils over each other): the wrong weapon greys the slot with a mark in its corner, out of
--   range turns the key red with a red line on top, no mana / energy turns the cost plate red and dims the picture;
-- * the key (lower right) and the cost (lower left, changes the 2026-10-21 top-left place) on 12-px plates;
-- * groups 1-5 and 6-0 with a forged diamond between them, the build set switch "I / II" at the bar's left end
--   (greyed with a lock in a fight); an empty slot is the same iron frame, darker, with a small "+";
-- * the clock runs only while a cooldown does (no work per frame at rest), the usability checks every 0.2 s.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local BuildSetSwitch = require(script.Parent.Parent.Parent.Components.BuildSetSwitch)
local CooldownDial = require(script.Parent.CooldownDial)
local CostBadge = require(script.Parent.Parent.Parent.Components.CostBadge)
local DragDrop = require(script.Parent.Parent.Parent.DragDrop)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Motion = require(script.Parent.Parent.Parent.Motion)
local NetCall = require(script.Parent.Parent.Parent.NetCall)
local Keybinds = require(script.Parent.Parent.Parent.Keybinds)
local Notify = require(script.Parent.Parent.Parent.Notify)
local Paths = require(ReplicatedStorage.Shared.Logic.Paths)
local Roll = require(ReplicatedStorage.Shared.Logic.Roll)
local SkillData = require(ReplicatedStorage.Shared.Data.Skills)
local SkillSlotState = require(ReplicatedStorage.Shared.Logic.SkillSlotState)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local SkillInfo = require(script.Parent.Parent.Parent.SkillInfo)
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

-- The 12-px plates of the key and the cost (critic R01 pass 2): Caption on a dark plate.
local PLATE_TEXT = Theme.TextSize.Caption
local COST_TEXT = Theme.TextSize.Tiny -- the cost: smaller than the key
local PLATE_H = PLATE_TEXT + 4
-- The forged diamond between the groups 1-5 and 6-0 (audit P3) and the build set column at the bar's left end.
local DIVIDER_W = 10
-- an empty slot's plate and rim (transparency)
local EMPTY_PLATE = 0.04
local EMPTY_RIM = 0.35
local SET_W = 22

-- The forged diamond between the two groups of five (audit hud.pasek P3).
local function divider(scope: Scope, height: number, order: number): Instance
	return scope:New("Frame")({
		Name = "GroupDivider",
		LayoutOrder = order,
		Size = UDim2.fromOffset(DIVIDER_W, height),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("Frame")({
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.fromOffset(7, 7),
				Rotation = 45,
				BackgroundColor3 = Theme.Brass.Line,
				BorderSizePixel = 0,
				[Children] = scope:New("UIStroke")({
					Thickness = 1,
					Color = Theme.Brass.Dark,
				}),
			}),
		},
	})
end

-- The wrong weapon's mark in the slot's upper right corner (no glyph: a red ring with a bar, drawn in code).
local function weaponMark(scope: Scope, visible: Fusion.UsedAs<boolean>): Instance
	return scope:New("Frame")({
		Name = "WeaponMark",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.new(1, -4, 0, 4),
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

local function SkillBar(scope: Scope, props: Props): { Instance }
	local hotbar = State.Value({ "character", "hotbar" })
	local classId = State.Value({ "character", "class" })
	local level = State.Value({ "character", "level" })
	local pathState = State.Value({ "character", "path" })
	local equipment = State.Value({ "character", "equipment" })
	local ranks = State.Value({ "character", "ranks" }) -- S137: bought ranks per weapon pool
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
	-- walka-A (audit walka-autoatak P4): the skills Auto Hunt casts by itself ("A" on the slot; Shift + right click)
	local autoSkills = State.Value({ "character", "autoSkills" })
	local now = scope:Value(Workspace:GetServerTimeNow())
	local tick = scope:Value(0) -- refreshes range / resource checks and the fight lock
	local fighting = scope:Value(false) -- the build set switch's lock (UI/Notify's combat signal)
	-- HUD R02: the clock runs only until the last cooldown has ended (+ a frame for the ready flash), so ten slots
	-- do no work per frame at rest
	local busyUntil = scope:Computed(function(use): number
		return SkillSlotState.busyUntil(use(cooldowns))
	end)

	local accumulator = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			local t = Workspace:GetServerTimeNow()
			if t <= Fusion.peek(busyUntil) + 0.1 then
				now:set(t)
			end
			accumulator += dt
			if accumulator >= 0.2 then
				accumulator = 0
				tick:set(Fusion.peek(tick) + 1)
				fighting:set(Notify.InCombat())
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

	local items: { Instance } = {}
	-- the build set switch at the bar's left end (audit P3; the server refuses a switch in a fight anyway)
	table.insert(
		items,
		BuildSetSwitch(scope, {
			Compact = true,
			Height = props.SlotSize,
			ButtonWidth = SET_W,
			LayoutOrder = 0,
			Locked = fighting,
		})
	)
	local half = math.ceil(SkillData.HOTBAR_SLOTS / 2)
	table.insert(items, divider(scope, props.SlotSize, half * 2 + 1))

	for index = 1, SkillData.HOTBAR_SLOTS do
		local skillId = scope:Computed(function(use): string?
			local bar = use(hotbar)
			return if type(bar) == "table" then bar[tostring(index)] else nil
		end)
		local skill = scope:Computed(function(use): SkillData.SkillDef?
			local id = use(skillId)
			return if id then SkillData.get(id) else nil
		end)
		-- the dial's 100%: changes with a cast (cdr, reload) or the build, never per frame
		local total = scope:Computed(function(use): number
			local id = use(skillId)
			if not id then
				return SkillData.GCD
			end
			return SkillSlotState.total(charOf(use), id, use(cooldowns))
		end)
		local view = scope:Computed(function(use): SkillSlotState.View
			local id = use(skillId)
			local own, gcd = SkillSlotState.remaining(use(cooldowns), id, use(now))
			return SkillSlotState.view(use(skill) ~= nil, own, gcd, use(total))
		end)
		local phase = scope:Computed(function(use): SkillSlotState.Phase
			return use(view).phase
		end)
		local fraction = scope:Computed(function(use): number
			return use(view).fraction
		end)
		local globalFraction = scope:Computed(function(use): number
			return use(view).globalFraction
		end)
		-- S28: a short flash when a real cooldown (not just the global one) ends.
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
		-- one state channel (audit P2): weapon > range > resource
		local channel = scope:Computed(function(use): SkillSlotState.Channel?
			use(tick)
			local id = use(skillId)
			if not id or use(skill) == nil then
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
		local wrongWeapon = channelIs("weapon")
		local outOfRange = channelIs("range")
		local short = channelIs("resource")

		local artKey = scope:Computed(function(use): string?
			local id = use(skillId)
			return if id then UiArt.skill(id) else nil
		end)
		local artShown = ArtIcon.Shown(scope, artKey)
		local key = Keybinds.Label(scope, `skill_{index}`)
		local empty = scope:Computed(function(use): boolean
			return use(skill) == nil
		end)
		local slot = scope:New("TextButton")({
			Name = `Skill{index}`,
			LayoutOrder = index * 2,
			Size = UDim2.fromOffset(props.SlotSize, props.SlotSize),
			AutoButtonColor = false,
			-- S136: a slot in the iron variant of ItemSlot; HUD R02: an empty one darker (critic pass 2)
			BackgroundColor3 = scope:Computed(function(use): Color3
				return if use(empty) then Theme.Slot.Empty else Theme.Iron.Raised
			end),
			-- UI review 2: an empty slot is quieter than a filled one (its plate, rim, "+" and key fade)
			BackgroundTransparency = scope:Computed(function(use): number
				return if use(empty) then EMPTY_PLATE else Theme.HudAlpha
			end),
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
				-- the rim: amber while ready (family C's glow of readiness), brass otherwise, bright while picked
				scope:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Thickness = Theme.Stroke.Normal,
					Color = scope:Computed(function(use): Color3
						if use(DragDrop.Selected) == `bar:{index}` then
							return Theme.Brass.Bright
						end
						if use(phase) == "ready" and use(channel) == nil then
							return Theme.Glow.Ready
						end
						return Theme.Brass.Line
					end),
					Transparency = scope:Computed(function(use): number
						return if use(empty) then EMPTY_RIM else 0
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
				-- an empty slot: a small "+" (critic pass 2: it read as a hole)
				scope:New("TextLabel")({
					Name = "Empty",
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = UDim2.fromScale(0.5, 0.45),
					Size = UDim2.fromOffset(PLATE_H, PLATE_H),
					BackgroundTransparency = 1,
					Text = "+",
					FontFace = Theme.Fonts.BodyBold,
					TextSize = PLATE_TEXT,
					TextColor3 = Theme.Iron.TextMuted,
					TextTransparency = 0.35,
					Visible = empty,
				}),
				-- the one veil of a state channel: grey for the wrong weapon (S18), lighter grey out of range (S28), dim
				-- for no mana / energy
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
					[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				}),
				-- the own cooldown: a clock dial (audit P1)
				CooldownDial(scope, { Fraction = fraction, Hand = true, Corner = Theme.Corner.Small, ZIndex = 3 }),
				scope:New("TextLabel")({
					Name = "Seconds",
					BackgroundTransparency = 1,
					Size = UDim2.fromScale(1, 1),
					Text = scope:Computed(function(use): string
						local v = use(view)
						return if v.phase == "cooldown" then SkillSlotState.seconds(v.left, use(mark)) else ""
					end),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Body,
					TextColor3 = Theme.Iron.Text,
					TextStrokeColor3 = Theme.Shade,
					TextStrokeTransparency = 0.1,
					ZIndex = 5,
				}),
				-- the global cooldown: a thin amber rim that fades as it runs out, no number (audit P1)
				scope:New("Frame")({
					Name = "GlobalRim",
					Size = UDim2.fromScale(1, 1),
					BackgroundTransparency = 1,
					Visible = scope:Computed(function(use): boolean
						return use(globalFraction) > 0
					end),
					ZIndex = 5,
					[Children] = {
						scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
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
				-- out of range: a red line on top (with the red key, audit P2)
				scope:New("Frame")({
					Name = "RangeLine",
					AnchorPoint = Vector2.new(0.5, 0),
					Position = UDim2.new(0.5, 0, 0, 3),
					Size = UDim2.new(1, -12, 0, 3),
					BackgroundColor3 = Theme.Badge.Urgent,
					BorderSizePixel = 0,
					Visible = outOfRange,
					ZIndex = 6,
					[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
				}),
				weaponMark(scope, wrongWeapon),
				-- Ready again (S28)
				scope:New("Frame")({
					Name = "ReadyFlash",
					Size = UDim2.fromScale(1, 1),
					BackgroundColor3 = Theme.Glow.Hot,
					BackgroundTransparency = flash,
					ZIndex = 6,
					[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				}),
				if props.Cost
					then CostBadge.new(scope, {
						SkillId = skillId,
						Cost = props.Cost,
						Tick = tick,
						Short = short,
						Position = UDim2.new(0, 2, 1, -2),
						AnchorPoint = Vector2.new(0, 1),
						TextSize = COST_TEXT,
						Plain = true,
					})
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
					Position = UDim2.new(1, -3, 0, 8),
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
				-- walka-A: "A" = Auto Hunt casts this skill (HUD R02 merge: the upper left corner, the upper right one is the
				-- wrong weapon's mark and the die face)
				scope:New("TextLabel")({
					Name = "Auto",
					Position = UDim2.fromOffset(2, 2),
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
					Position = UDim2.new(1, -2, 1, -2),
					Size = UDim2.fromOffset(PLATE_H, PLATE_H),
					AutomaticSize = Enum.AutomaticSize.X,
					BackgroundColor3 = scope:Computed(function(use): Color3
						return if use(outOfRange) then Theme.Badge.Urgent else Theme.Iron.Sunken
					end),
					BackgroundTransparency = scope:Computed(function(use): number
						return if use(outOfRange) then 0 elseif use(empty) then 1 else Theme.BadgeAlpha
					end),
					Text = key,
					FontFace = Theme.Fonts.BodyBold,
					TextSize = PLATE_TEXT,
					TextColor3 = scope:Computed(function(use): Color3
						return if use(outOfRange) then Theme.Badge.UrgentText else Theme.Plain
					end),
					TextTransparency = scope:Computed(function(use): number
						return if use(empty) then 0.4 else 0
					end),
					ZIndex = 7,
					[Children] = {
						scope:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
						scope:New("UIPadding")({
							PaddingLeft = UDim.new(0, 3),
							PaddingRight = UDim.new(0, 3),
						}),
					},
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
		table.insert(items, slot)
	end
	return items
end

return SkillBar
