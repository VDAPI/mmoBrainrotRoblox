--!strict
-- walka-G (combat audit "phone", P1): one model of a skill slot's state for the PC bar (Hud/SkillBar) and the phone's
-- arc (Hud/MobileSkills), so both show the same: the cooldown as a darkening sweep from the bottom with the seconds
-- left (the global cooldown too, without seconds), a short flash when a real cooldown ends (S28), grey when the
-- weapon's element is wrong or the target is out of range, red when mana / energy is short.
-- One shared clock: the server time moves only while some cooldown runs (the skills state's latest ready time), the
-- resource / range check ticks five times a second. The sweep is a UIGradient on one frame, so it follows a round
-- button's circle as well as a slot's rounded square.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Crossbow = require(ReplicatedStorage.Shared.Logic.Crossbow)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Paths = require(ReplicatedStorage.Shared.Logic.Paths)
local SkillData = require(ReplicatedStorage.Shared.Data.Skills)
local Skills = require(ReplicatedStorage.Shared.Logic.Skills)
local State = require(script.Parent.State)
local Text = require(script.Parent.Text)
local Theme = require(script.Parent.Theme)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Usable = { resource: boolean, range: boolean, element: boolean }

export type Slot = {
	skillId: Fusion.UsedAs<string?>,
	skill: Fusion.Computed<SkillData.SkillDef?>,
	-- seconds until the skill can be cast again (its own cooldown or the global one)
	remaining: Fusion.Computed<number>,
	-- the share of the cooldown still left, 0..1 (0: ready)
	fraction: Fusion.Computed<number>,
	-- the ready flash's transparency (1: none)
	flash: Fusion.Value<number>,
	usable: Fusion.Computed<Usable>,
	-- "2,5" / "12" while a real cooldown runs, "" otherwise
	seconds: Fusion.Computed<string>,
	-- a skill stands here and can be cast now (no cooldown beyond the global one, resource and element fine)
	ready: Fusion.Computed<boolean>,
}

local SkillSlotState = {}

local shared = Fusion.scoped(Fusion)
local cooldowns = State.Value({ "skills" })
SkillSlotState.Now = shared:Value(Workspace:GetServerTimeNow())
-- refreshes the resource / range checks (and the cost badges)
SkillSlotState.Tick = shared:Value(0)

-- The latest moment any cooldown of the skills state ends (the clock runs until then).
local busyUntil = 0
local function readBusy()
	local state = Fusion.peek(cooldowns)
	local latest = 0
	if type(state) == "table" then
		latest = if type(state.gcd) == "number" then state.gcd else 0
		if type(state.cd) == "table" then
			for _, at in state.cd do
				if type(at) == "number" and at > latest then
					latest = at
				end
			end
		end
	end
	busyUntil = latest
end
shared:Observer(cooldowns):onChange(readBusy)
readBusy()

local accumulator = 0
RunService.Heartbeat:Connect(function(dt)
	local t = Workspace:GetServerTimeNow()
	-- one step past the end, so the last frame of a cooldown shows 0
	if t <= busyUntil + 0.25 then
		SkillSlotState.Now:set(t)
	end
	accumulator += dt
	if accumulator >= 0.2 then
		accumulator = 0
		SkillSlotState.Tick:set(Fusion.peek(SkillSlotState.Tick) + 1)
	end
end)

local classId = State.Value({ "character", "class" })
local level = State.Value({ "character", "level" })
local pathState = State.Value({ "character", "path" })
local equipment = State.Value({ "character", "equipment" })
local ranks = State.Value({ "character", "ranks" }) -- S137: bought ranks per weapon pool

-- The character as Logic/Paths reads it, tracked by `use`.
function SkillSlotState.charOf(use: Fusion.Use): Paths.Char
	return {
		class = use(classId) or "",
		level = use(level) or 1,
		path = use(pathState),
		equipment = use(equipment),
		ranks = use(ranks),
	}
end

-- The state of the slot holding `skillId`; `usable` is SkillController.Usable (resource, range, element).
function SkillSlotState.new(
	scope: Scope,
	skillId: Fusion.UsedAs<string?>,
	usable: (skillId: string) -> (boolean, boolean, boolean)
): Slot
	local skill = scope:Computed(function(use): SkillData.SkillDef?
		local id = use(skillId)
		return if id then SkillData.get(id) else nil
	end)
	local remaining = scope:Computed(function(use): number
		local id = use(skillId)
		local state = use(cooldowns)
		if not id or type(state) ~= "table" then
			return 0
		end
		local t = use(SkillSlotState.Now)
		local readyAt = math.max(if state.cd then state.cd[id] or 0 else 0, state.gcd or 0)
		return math.max(0, readyAt - t)
	end)
	local fraction = scope:Computed(function(use): number
		local s = use(skill)
		local left = use(remaining)
		if not s or left <= 0 then
			return 0
		end
		local state = use(cooldowns)
		local cdr = if type(state) == "table" and type(state.cdr) == "number" then state.cdr else 0
		-- S144: Quick Reload on the Crossbow's skills (Logic/Crossbow.cdrFor, as SkillService)
		local reload = if type(state) == "table" and type(state.reload) == "number" then state.reload else 0
		local c = SkillSlotState.charOf(use)
		local rank = math.max(1, Paths.skillRank(c, s.id))
		local def, behaviour = Paths.effectiveFor(c, s.id, Paths.weaponTypesOf(c.equipment), rank)
		-- S64: as the server counts it
		local total =
			math.max(SkillData.GCD, Skills.cooldown(def, rank, Crossbow.cdrFor(s.pool, cdr, reload), behaviour))
		return math.clamp(left / total, 0, 1)
	end)
	-- S28: a short flash when a real cooldown (not just the global one) ends.
	local flash = scope:Value(1)
	local wasCooling = false
	scope:Observer(remaining):onChange(function()
		local left = Fusion.peek(remaining)
		if left > SkillData.GCD + 0.05 then
			wasCooling = true
		elseif left <= 0 and wasCooling then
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
	local state = scope:Computed(function(use): Usable
		use(SkillSlotState.Tick)
		local id = use(skillId)
		if not id then
			return { resource = true, range = true, element = true }
		end
		local resource, range, element = usable(id)
		return { resource = resource, range = range, element = element }
	end)
	local seconds = scope:Computed(function(use): string
		local left = use(remaining)
		if left <= SkillData.GCD then
			return ""
		end
		if left >= 10 then
			return tostring(math.ceil(left))
		end
		-- "2,5" in Polish (format.decimal)
		return (string.gsub(string.format("%.1f", left), "%.", Text.get(use, "format.decimal")))
	end)
	local ready = scope:Computed(function(use): boolean
		local u = use(state)
		return use(skill) ~= nil and use(remaining) <= SkillData.GCD and u.resource and u.element
	end)
	return {
		skillId = skillId,
		skill = skill,
		remaining = remaining,
		fraction = fraction,
		flash = flash,
		usable = state,
		seconds = seconds,
		ready = ready,
	}
end

-- The gradient's transparency for a sweep covering the bottom `f` of the frame (`alpha` its transparency).
local function sweep(f: number, alpha: number): NumberSequence
	if f >= 0.999 then
		return NumberSequence.new(alpha)
	end
	local edge = math.clamp(1 - f, 0.002, 0.998)
	return NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(edge - 0.001, 1),
		NumberSequenceKeypoint.new(edge, alpha),
		NumberSequenceKeypoint.new(1, alpha),
	})
end

local SWEEP_ALPHA = 0.35

-- The overlays over a slot's picture, in its shape (`corner`): the element and range greys, the resource red, the
-- cooldown sweep, the seconds (`textSize`) and the ready flash. ZIndex 2..6 (a slot's key and cost badge go over).
function SkillSlotState.overlays(scope: Scope, slot: Slot, corner: UDim, textSize: number): { Instance }
	local function tint(name: string, color: Color3, alpha: number, shown: Fusion.Computed<boolean>): Instance
		return scope:New("Frame")({
			Name = name,
			Size = UDim2.fromScale(1, 1),
			BackgroundColor3 = color,
			BackgroundTransparency = alpha,
			Visible = shown,
			ZIndex = 2,
			[Children] = scope:New("UICorner")({ CornerRadius = corner }),
		})
	end
	return {
		-- Weapon of the wrong element (Mage, S18): greyed out.
		tint(
			"ElementTint",
			Theme.Shade,
			0.4,
			scope:Computed(function(use): boolean
				return use(slot.skill) ~= nil and not use(slot.usable).element
			end)
		),
		-- Out of range of the target: greyed (S28)
		tint(
			"RangeTint",
			Theme.Shade,
			0.55,
			scope:Computed(function(use): boolean
				return use(slot.skill) ~= nil and not use(slot.usable).range
			end)
		),
		-- Not enough mana / energy: red (S28)
		tint(
			"ResourceTint",
			Theme.Resource.Hp,
			0.55,
			scope:Computed(function(use): boolean
				return use(slot.skill) ~= nil and not use(slot.usable).resource
			end)
		),
		-- Cooldown sweep: the bottom `fraction` darkened (a gradient, so it keeps the slot's shape)
		scope:New("Frame")({
			Name = "Cooldown",
			Size = UDim2.fromScale(1, 1),
			BackgroundColor3 = Theme.Shade,
			BackgroundTransparency = 0,
			Visible = scope:Computed(function(use): boolean
				return use(slot.fraction) > 0
			end),
			ZIndex = 3,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = corner }),
				scope:New("UIGradient")({
					Rotation = 90,
					Transparency = scope:Computed(function(use): NumberSequence
						return sweep(use(slot.fraction), SWEEP_ALPHA)
					end),
				}),
			},
		}),
		scope:New("TextLabel")({
			Name = "Seconds",
			BackgroundTransparency = 1,
			Size = UDim2.fromScale(1, 1),
			Text = slot.seconds,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = textSize,
			TextColor3 = Theme.Iron.Text,
			TextStrokeTransparency = 0.2,
			ZIndex = 4,
		}),
		-- Ready again (S28)
		scope:New("Frame")({
			Name = "ReadyFlash",
			Size = UDim2.fromScale(1, 1),
			BackgroundColor3 = Theme.Iron.Selected,
			BackgroundTransparency = slot.flash,
			ZIndex = 6,
			[Children] = scope:New("UICorner")({ CornerRadius = corner }),
		}),
	}
end

return SkillSlotState
