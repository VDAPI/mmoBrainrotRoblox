--!strict
-- 2026-12-15 turniej_wdr (audit P5, "losers in the lobby with a camera switch to the fields"): the field camera of a
-- spectator on a tournament server (an out player, the champion, or a spectator from a world server). Hud/TourneyPanel
-- sets `Field` (1..4) or nil; while a field is chosen the camera (CameraController lease "tourneyWatch", let go on a
-- teleport, a new character or a map change) hangs above the two fighters of the match on that field (from the
-- runtime bracket `tourney.live.view`: a match with that field and no winner), seen from the player's side so the
-- lobby stays behind it; an empty field keeps the last view. Nothing here moves the character or touches the server.
-- It lets go by itself when the player is no longer a spectator (called to a match, back in the world).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local State = require(script.Parent.Parent.UI.State)

local TourneyWatchController = {
	Name = "TourneyWatchController",
	Deps = { "CameraController" },
}

local OWNER = "tourneyWatch"
local BACK = 46 -- studs behind the fighters (towards the player)
local UP = 30 -- studs above them
local EASE = 6 -- per second

local scope = Fusion.scoped(Fusion)
local player = Players.LocalPlayer
local CameraController: any
local tourney = State.Value({ "tourney" })

-- The chosen field (nil = the player's own camera).
TourneyWatchController.Field = scope:Value(nil :: number?)

local focus: Vector3? = nil
local eye: Vector3? = nil
local bound = false

-- Whether the player watches now: a bracket on this server and the player out of it (or never in it).
local function spectating(): boolean
	local t = Fusion.peek(tourney)
	local live = if type(t) == "table" then t.live else nil
	local me = if type(live) == "table" then live.me else nil
	return type(me) == "table" and (me.state == "out" or me.state == "champion" or me.state == "spectator")
end

-- The root part of the online character of a bracket key ("<userId>_<slot>").
local function rootOf(key: any): BasePart?
	local userId = if type(key) == "string" then tonumber(string.match(key, "^(%d+)_")) else nil
	local other = if userId then Players:GetPlayerByUserId(userId) else nil
	local character = if other then other.Character else nil
	return if character then character:FindFirstChild("HumanoidRootPart") :: BasePart? else nil
end

-- The middle of the two fighters of the open match on `field` (nil: no match there now).
local function fightOn(field: number): Vector3?
	local t = Fusion.peek(tourney)
	local live = if type(t) == "table" then t.live else nil
	local view = if type(live) == "table" then live.view else nil
	if type(view) ~= "table" or type(view.matches) ~= "table" then
		return nil
	end
	for _, m in view.matches do
		if m.field == field and m.winner == nil then
			local a, b = rootOf(m.a), rootOf(m.b)
			if a and b then
				return (a.Position + b.Position) / 2
			elseif a or b then
				return ((a or b) :: BasePart).Position
			end
		end
	end
	return nil
end

local function stop()
	if bound then
		bound = false
		RunService:UnbindFromRenderStep(OWNER)
	end
	focus, eye = nil, nil
	if CameraController then
		CameraController.Release(OWNER)
	end
end

local function step(dt: number)
	local field = Fusion.peek(TourneyWatchController.Field)
	local camera = Workspace.CurrentCamera
	if field == nil or camera == nil then
		return
	end
	local target = fightOn(field) or focus
	if target == nil then
		return
	end
	-- seen from the player's side (the lobby stands between the fields)
	local character = player.Character
	local root = if character then character:FindFirstChild("HumanoidRootPart") :: BasePart? else nil
	local from = if root then root.Position else target + Vector3.new(0, 0, BACK)
	local flat = Vector3.new(from.X - target.X, 0, from.Z - target.Z)
	local dir = if flat.Magnitude > 1 then flat.Unit else Vector3.new(0, 0, 1)
	local wantEye = target + dir * BACK + Vector3.new(0, UP, 0)
	local k = math.clamp(dt * EASE, 0, 1)
	focus = if focus then focus:Lerp(target, k) else target
	eye = if eye then eye:Lerp(wantEye, k) else wantEye
	camera.CFrame = CFrame.lookAt(eye :: Vector3, focus :: Vector3)
end

local function start()
	if bound then
		return
	end
	CameraController.Claim(OWNER, {
		camera = true,
		travel = true,
		onLost = function()
			bound = false
			RunService:UnbindFromRenderStep(OWNER)
			focus, eye = nil, nil
			TourneyWatchController.Field:set(nil)
		end,
	})
	bound = true
	RunService:BindToRenderStep(OWNER, Enum.RenderPriority.Camera.Value + 2, step)
end

-- Chooses a field (1..4) or the player's own camera (nil). Only while spectating.
function TourneyWatchController.SetField(field: number?)
	if field ~= nil and not spectating() then
		field = nil
	end
	TourneyWatchController.Field:set(field)
	if field == nil then
		stop()
	else
		start()
	end
end

function TourneyWatchController.Init(registry)
	CameraController = registry.Get("CameraController")
end

function TourneyWatchController.Start()
	-- called to a match, the bracket gone, back in the world: the player's camera again
	scope:Observer(tourney):onChange(function()
		if Fusion.peek(TourneyWatchController.Field) ~= nil and not spectating() then
			TourneyWatchController.SetField(nil)
		end
	end)
end

return TourneyWatchController
