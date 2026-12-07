--!strict
-- Lasting auras of buffs and debuffs (owner 2026-12-07, Data/StatusAuras): every character and monster whose
-- "Effects" attribute lists a kind with an aura shows it while it lasts, in the colour of the skill behind it
-- ("EffectSources", Logic/EffectStack) or the kind's own. Up to StatusAuras.maxPerModel auras per model
-- (Logic/StatusAuraPick) on the nearest StatusAuras.maxModels models within StatusAuras.radius of the camera (the
-- local character always); low quality: fewer of both and the simple looks. Attribute changes apply at once, the
-- distance and the client-side expiry every StatusAuras.recheck s. Looks only.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local EffectStack = require(ReplicatedStorage.Shared.Logic.EffectStack)
local State = require(script.Parent.Parent.UI.State)
local StatusAura = require(script.Parent.Parent.Vfx.StatusAura)
local StatusAuraPick = require(ReplicatedStorage.Shared.Logic.StatusAuraPick)
local StatusAuras = require(ReplicatedStorage.Shared.Data.StatusAuras)

local StatusAuraController = {
	Name = "StatusAuraController",
	Deps = { "VfxController" },
}

local SIMPLE_FROM = 70 -- studs from the camera past which an aura takes its simple look

local VfxController: any

type Running = { stops: { [string]: () -> () } }

local watched: { [Model]: { RBXScriptConnection } } = {}
local running: { [Model]: Running } = {}
local dirty = false

local function lowQuality(): boolean
	return State.Get({ "account", "settings", "quality" }) == "low"
end

local function rootOf(model: Model): BasePart?
	local root = model:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		return root
	end
	return model.PrimaryPart
end

local function colorOf(pick: StatusAuraPick.Pick): Color3
	local skill = pick.skill
	if skill and VfxController then
		local c = VfxController.SkillColor(skill)
		if c then
			return c
		end
	end
	return Color3.fromHex(StatusAuras.kinds[pick.kind].color)
end

local function stopAll(model: Model)
	local r = running[model]
	if r then
		for _, stop in r.stops do
			stop()
		end
		running[model] = nil
	end
end

local function watch(model: Instance)
	if not model:IsA("Model") or watched[model] then
		return
	end
	local list = {
		model:GetAttributeChangedSignal("Effects"):Connect(function()
			dirty = true
		end),
		model:GetAttributeChangedSignal("EffectSources"):Connect(function()
			dirty = true
		end),
	}
	list[3] = model.AncestryChanged:Connect(function()
		if not model:IsDescendantOf(Workspace) then
			stopAll(model)
			local connections: { RBXScriptConnection } = watched[model] or {}
			for _, c in connections do
				c:Disconnect()
			end
			watched[model] = nil
		end
	end)
	watched[model] = list
	if model:GetAttribute("Effects") ~= nil then
		dirty = true
	end
end

-- The auras every watched model should show now, applied.
local function refresh()
	dirty = false
	local camera = Workspace.CurrentCamera
	local eye = if camera then camera.CFrame.Position else Vector3.zero
	local mine = Players.LocalPlayer.Character
	local low = lowQuality()
	local perModel, maxModels = StatusAuraPick.budget(low)
	local limit = math.min(StatusAuras.radius, Config.EffectRadius)
	local now = Workspace:GetServerTimeNow()
	type Candidate = { model: Model, distance: number, picks: { StatusAuraPick.Pick } }
	local candidates: { Candidate } = {}
	for model in watched do
		local raw = model:GetAttribute("Effects")
		local root = if raw ~= nil then rootOf(model) else nil
		if root then
			local distance = if model == mine then 0 else (root.Position - eye).Magnitude
			if distance <= limit then
				local kinds = {}
				for _, shown in EffectStack.decode(raw, now) do
					table.insert(kinds, shown.kind)
				end
				local sources = EffectStack.decodeSources(model:GetAttribute("EffectSources"))
				local picks = StatusAuraPick.pick(kinds, sources, perModel, model == mine)
				if #picks > 0 then
					table.insert(candidates, { model = model, distance = distance, picks = picks })
				end
			end
		end
	end
	table.sort(candidates, function(a, b)
		return a.distance < b.distance
	end)
	local keep: { [Model]: boolean } = {}
	for i, c in candidates do
		if i > maxModels then
			break
		end
		keep[c.model] = true
		local r = running[c.model]
		if not r then
			r = { stops = {} }
			running[c.model] = r
		end
		local wanted: { [string]: boolean } = {}
		local simple = low or c.distance > SIMPLE_FROM
		for _, pick in c.picks do
			wanted[pick.key] = true
			if not r.stops[pick.key] then
				r.stops[pick.key] = StatusAura.start(c.model, pick.style, colorOf(pick), simple)
			end
		end
		for key, stop in r.stops do
			if not wanted[key] then
				stop()
				r.stops[key] = nil
			end
		end
	end
	for model in running do
		if not keep[model] then
			stopAll(model)
		end
	end
end

function StatusAuraController.Init(registry: any)
	VfxController = registry.Get("VfxController")
end

function StatusAuraController.Start()
	local function watchPlayer(player: Player)
		if player.Character then
			watch(player.Character)
		end
		player.CharacterAdded:Connect(watch)
	end
	for _, player in Players:GetPlayers() do
		watchPlayer(player)
	end
	Players.PlayerAdded:Connect(watchPlayer)
	task.spawn(function()
		local monsters = Workspace:WaitForChild("Monsters", 60)
		if not monsters then
			return
		end
		for _, child in monsters:GetChildren() do
			watch(child)
		end
		monsters.ChildAdded:Connect(watch)
	end)
	local since = 0
	RunService.Heartbeat:Connect(function(dt: number)
		since += dt
		if dirty or since >= StatusAuras.recheck then
			since = 0
			refresh()
		end
	end)
end

return StatusAuraController
