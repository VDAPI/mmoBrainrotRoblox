--!strict
-- alchemia: kociol (2026-12-15): what every client draws itself of the Strange Potions (ExperimentService builds the
-- rest on the characters, so everyone sees it):
--   * StrangeScale (model attribute): the character drawn bigger or smaller (Model:ScaleTo here only; the server's
--     parts, and so the hitbox, never change). A look rebuild by the server (new sizes) is measured and scaled again;
--   * StrangeGhost: the body see-through (LocalTransparencyModifier), back to normal when it ends;
--   * glowing eyes (tag VaelthornNightEyes) only at night (Lighting.ClockTime);
--   * the emote fire (tag VaelthornEmoteFx) only while the character plays an emote (attribute Emote).

local CollectionService = game:GetService("CollectionService")
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local StrangeFxController = {
	Name = "StrangeFxController",
	Deps = {},
}

local CHECK = 0.25
local NIGHT_EYES_TAG = "VaelthornNightEyes"
local EMOTE_FX_TAG = "VaelthornEmoteFx"
local NIGHT_FROM, NIGHT_TO = 18, 6.2 -- Lighting.ClockTime

-- Per model: the size this client gave it and the torso height that size left (a different height = the server
-- rebuilt the look at its own size).
type Scaled = { factor: number, torso: number }
local scaled: { [Model]: Scaled } = setmetatable({}, { __mode = "k" }) :: any
-- Parts this client made see-through, per model.
local ghosted: { [Model]: { [Instance]: boolean } } = setmetatable({}, { __mode = "k" }) :: any

local function torsoOf(model: Model): BasePart?
	local part = model:FindFirstChild("UpperTorso") or model:FindFirstChild("Torso") or model:FindFirstChild("Head")
	return if part and part:IsA("BasePart") then part else nil
end

local function applyScale(model: Model)
	local target = model:GetAttribute("StrangeScale")
	local want = if type(target) == "number" and target > 0 then target else 1
	local torso = torsoOf(model)
	if not torso then
		return
	end
	local entry = scaled[model]
	local current = 1
	if entry and math.abs(torso.Size.Y - entry.torso) < 1e-3 then
		current = entry.factor
	end
	if math.abs(current - want) < 1e-3 then
		if want == 1 then
			scaled[model] = nil
		end
		return
	end
	local ok = pcall(function()
		model:ScaleTo(model:GetScale() * want / current)
	end)
	if ok then
		scaled[model] = { factor = want, torso = torso.Size.Y }
	end
end

local function applyGhost(model: Model)
	local value = model:GetAttribute("StrangeGhost")
	local alpha = if type(value) == "number" then math.clamp(value, 0, 0.9) else 0
	local touched = ghosted[model]
	if alpha <= 0 then
		if touched then
			for item in touched do
				if item.Parent and (item:IsA("BasePart") or item:IsA("Decal")) then
					(item :: any).LocalTransparencyModifier = 0
				end
			end
			ghosted[model] = nil
		end
		return
	end
	touched = touched or {}
	ghosted[model] = touched
	for _, item in model:GetDescendants() do
		if (item:IsA("BasePart") and item.Name ~= "HumanoidRootPart") or item:IsA("Decal") then
			local any = item :: any
			if any.LocalTransparencyModifier < alpha then
				any.LocalTransparencyModifier = alpha
			end
			touched[item] = true
		end
	end
end

local function isNight(): boolean
	local t = Lighting.ClockTime
	return t >= NIGHT_FROM or t < NIGHT_TO
end

local function modelOf(item: Instance): Model?
	local model = item:FindFirstAncestorOfClass("Model")
	while model and not model:FindFirstChildOfClass("Humanoid") and model.Parent do
		model = model.Parent:FindFirstAncestorOfClass("Model")
	end
	return model
end

function StrangeFxController.Init(_registry) end

function StrangeFxController.Start()
	local untilCheck = 0
	RunService.Heartbeat:Connect(function(dt: number)
		untilCheck -= dt
		if untilCheck > 0 then
			return
		end
		untilCheck = CHECK
		for _, player in Players:GetPlayers() do
			local model = player.Character
			if model then
				applyScale(model)
				applyGhost(model)
			end
		end
		local night = isNight()
		for _, item in CollectionService:GetTagged(NIGHT_EYES_TAG) do
			if item:IsA("BasePart") then
				item.LocalTransparencyModifier = if night then 0 else 1
			elseif item:IsA("Light") then
				item.Enabled = night
			end
		end
		for _, item in CollectionService:GetTagged(EMOTE_FX_TAG) do
			if item:IsA("ParticleEmitter") then
				local model = modelOf(item)
				local on = model ~= nil and model:GetAttribute("Emote") ~= nil
				if item.Enabled ~= on then
					item.Enabled = on
				end
			end
		end
	end)
end

return StrangeFxController
