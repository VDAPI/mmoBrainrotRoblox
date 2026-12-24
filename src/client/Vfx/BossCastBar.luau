--!strict
-- S160 (owner 2026-10-21: "boss abilities are barely visible"): what a boss's (or an Elite II's) cast shows besides
-- the ground (Logic/BossCast, Config.BossCast):
--   cast    a cast bar over the caster (above its name plate, always on top): the ability's name and a bar filling to
--           the blow in the telegraph's vivid colour; a big attack's bar is thicker, its edge flares faster towards the
--           blow. One bar per caster: a new cast replaces it; it goes at the blow or when the caster is gone.
--   walka-telegrafy P2 (2026-12-15): a cast a stun can break (an Elite's, an Elite II's, a normal monster's light
--           ability) reads "⚡ <name>" on a brass frame; `interrupt` flashes the bar red with "Interrupted" and drops it.
--   banner  a warning across the upper middle of the screen for a big attack (name and what to do), with a short
--           alarm; it scales in, pulses and fades.
--           UI plan package B (owner 2026-11-10: "too much text, things covering each other, nothing folds"): the
--           warning is UI/Notify's alert line (at most 28 characters) in the band under the target, on a dark plate
--           edged in the telegraph's colour, until the blow; no separate layer over the windows any more.
-- Audit lochy R01 (P2): the cast's one big symbol (Logic/TelegraphCue: 🏃 get out, 👥 together, ↗ walk away, ⤒ jump,
-- ◎ into the centre, ⚔ break it, 🛡 the tank's) stands left of the bar, as tall as the whole bar; the bar's colour is
-- the command's (orange, gold, white for a lethal blow), not the element's.
-- Both are interface, so low quality keeps them (they are the warning itself). The time runs on Vfx/Clock (AnimLab
-- freezes it).
-- HUD R02 hud.cel (owner question 13, "yes"): the cast's name moved to the HUD (the cast line under the target frame
-- and under the boss bar, Components/CastLine), so the bar over the caster is a thin line without text. Every cast is
-- kept for the HUD by its caster (`castOf`, server time) whether or not its line is drawn (the camera's range).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local BossCast = require(ReplicatedStorage.Shared.Logic.BossCast)
local Clock = require(script.Parent.Clock)
local Config = require(ReplicatedStorage.Shared.Config)
local MonsterBox = require(script.Parent.Parent.Util.MonsterBox)
local Notify = require(script.Parent.Parent.UI.Notify)
local Text = require(script.Parent.Parent.UI.Text)
local Theme = require(script.Parent.Parent.UI.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.UI.UiArtState)

local BossCastBar = {}

local CFG = Config.BossCast
local WHITE = Color3.new(1, 1, 1)
local IRON = Color3.fromHex("#1B1714")
local EDGE = Color3.fromHex("#0A0706")
local FONT = Theme.Fonts.Display -- the command's symbol
-- HUD R02: a thin line (the name is the HUD's cast line); a big attack's is wider and thicker
local BAR_SIZE = Vector2.new(150, 9)
local BAR_SIZE_BIG = Vector2.new(190, 13)
local BRASS = Theme.Brass.Bright -- walka-telegrafy P2: the frame of a cast a stun can break
local BROKEN = Color3.fromHex("#C8402F")
local BROKEN_SECONDS = 0.5

type Bar = {
	caster: Model,
	gui: BillboardGui,
	fill: Frame,
	stroke: UIStroke,
	icon: TextLabel,
	start: number,
	seconds: number,
	big: boolean,
	broken: boolean, -- walka-telegrafy P2: interrupted, shown until start + BROKEN_SECONDS
}

local bars: { [Model]: Bar } = {}
-- HUD R02: the running cast of each caster for the HUD (server time), drawn line or not
export type Cast = { name: string, kind: "avoid", start: number, seconds: number }
local casts: { [Model]: Cast } = {}
local banner: Notify.Handle? = nil -- the warning on the alert line
local connection: RBXScriptConnection? = nil
local folder: Folder? = nil

local function guiRoot(): Instance?
	local player = Players.LocalPlayer
	return player and player:FindFirstChildOfClass("PlayerGui")
end

local function barFolder(): Folder?
	if folder and folder.Parent then
		return folder
	end
	local root = guiRoot()
	if not root then
		return nil
	end
	local f = Instance.new("Folder")
	f.Name = "BossCastBars"
	f.Parent = root
	folder = f
	return f
end

-- Studs above the root: over the caster's top and its name plate (MonsterPlateController sits at top + 1.4). `top`:
-- the world height of the look's top the plate stands on (MonsterViewController.top); without it the top of the body's
-- box (Util/MonsterBox: a monster's look, never its blocker column, owner 2026-11-10).
local function offsetOf(caster: Model, root: BasePart, top: number?): number
	if top then
		return top - root.Position.Y + 1.4
	end
	local box, size = MonsterBox.of(caster)
	return box.Position.Y + size.Y / 2 - root.Position.Y + 1.4
end

local function newBar(caster: Model, root: BasePart, big: boolean, top: number?): Bar?
	local parent = barFolder()
	if not parent then
		return nil
	end
	local px = if big then BAR_SIZE_BIG else BAR_SIZE
	local gui = Instance.new("BillboardGui")
	gui.Name = "BossCast"
	gui.Adornee = root
	gui.AlwaysOnTop = true
	gui.LightInfluence = 0
	gui.MaxDistance = CFG.barRange
	gui.ResetOnSpawn = false
	gui.ClipsDescendants = false -- the symbol stands left of the bar
	gui.Size = UDim2.fromOffset(px.X, px.Y)
	gui.StudsOffsetWorldSpace = Vector3.new(0, offsetOf(caster, root, top), 0)
	-- above the 62 px name plate centred on the same point
	gui.SizeOffset = Vector2.new(0, 31 / px.Y + 0.6)
	-- audit lochy R01 (P2): the command's symbol left of the thin line, as tall as the bar
	local icon = Instance.new("TextLabel")
	icon.Name = "Icon"
	icon.BackgroundTransparency = 1
	icon.AnchorPoint = Vector2.new(1, 0)
	icon.Position = UDim2.fromOffset(-2, 0)
	icon.Size = UDim2.fromOffset(px.Y, px.Y)
	icon.FontFace = FONT
	icon.TextScaled = true
	icon.TextColor3 = WHITE
	icon.TextStrokeColor3 = EDGE
	icon.TextStrokeTransparency = 0
	icon.Text = ""
	icon.Parent = gui
	local back = Instance.new("Frame")
	back.Name = "Bar"
	back.AnchorPoint = Vector2.new(0.5, 0.5)
	back.Position = UDim2.fromScale(0.5, 0.5)
	back.Size = UDim2.new(1, -4, 1, -4)
	back.BackgroundColor3 = IRON
	back.BackgroundTransparency = 0.15
	back.BorderSizePixel = 0
	back.Parent = gui
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0, 4)
	corner.Parent = back
	local stroke = Instance.new("UIStroke")
	stroke.Thickness = if big then 2 else 1.5
	stroke.Color = EDGE
	stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	stroke.Parent = back
	local fill = Instance.new("Frame")
	fill.Name = "Fill"
	fill.Size = UDim2.fromScale(0, 1)
	fill.BorderSizePixel = 0
	fill.Parent = back
	local fillCorner = Instance.new("UICorner")
	fillCorner.CornerRadius = UDim.new(0, 4)
	fillCorner.Parent = fill
	gui.Parent = parent
	return {
		caster = caster,
		gui = gui,
		fill = fill,
		stroke = stroke,
		icon = icon,
		start = 0,
		seconds = 1,
		big = big,
		broken = false,
	}
end

local function dropBar(caster: Model)
	local bar = bars[caster]
	if bar then
		bar.gui:Destroy()
		bars[caster] = nil
	end
end

local function step()
	local now = Clock.now()
	for caster, bar in bars do
		if bar.broken then
			-- walka-telegrafy P2: the broken bar shakes a little and goes
			local t = now - bar.start
			if t >= BROKEN_SECONDS or caster.Parent == nil then
				dropBar(caster)
			else
				bar.gui.SizeOffset = Vector2.new(math.sin(t * 60) * 0.03, bar.gui.SizeOffset.Y)
			end
			continue
		end
		local k = (now - bar.start) / bar.seconds
		if k >= 1.05 or caster.Parent == nil then
			dropBar(caster)
			continue
		end
		k = math.clamp(k, 0, 1)
		bar.fill.Size = UDim2.fromScale(k, 1)
		-- the edge flares faster towards the blow (a big attack harder)
		local beat = 0.5 + 0.5 * math.cos(now * (6 + 18 * k) * (if bar.big then 1.4 else 1))
		bar.stroke.Transparency = 0.6 * beat * (1 - k * 0.5)
	end
	if next(bars) == nil and connection then
		connection:Disconnect()
		connection = nil
	end
end

local function run()
	if not connection then
		connection = RunService.Heartbeat:Connect(step)
	end
end

-- A cast bar over `caster`: `name` filling over `seconds` (at least Logic/BossCast.MIN_BAR) in `color`; `top`: the
-- world height of the caster's top its name plate uses (MonsterViewController.top), nil for its body's box; `icon`: the
-- command's symbol (Logic/TelegraphCue) left of the bar, `art` its hudicons picture (R02b, drawn over the glyph once
-- loaded); `interruptible` (walka-telegrafy): a stun breaks the cast.
function BossCastBar.cast(
	caster: Model,
	name: string,
	seconds: number,
	color: Color3,
	big: boolean,
	top: number?,
	icon: string?,
	interruptible: boolean?,
	art: string?
)
	local root = caster:FindFirstChild("HumanoidRootPart") or caster.PrimaryPart
	if not root or not root:IsA("BasePart") or name == "" then
		return
	end
	local serverNow = Workspace:GetServerTimeNow()
	for other, old in casts do
		if other.Parent == nil or serverNow >= old.start + old.seconds then
			casts[other] = nil
		end
	end
	-- walka-telegrafy P2 (merged): a cast a stun can break reads "⚡ <name>" on the HUD's cast line (the line over the
	-- head has no text since HUD R02, only the brass frame)
	local shownName = if interruptible then Text.now("cast.interruptible", { name = name }) else name
	casts[caster] = { name = shownName, kind = "avoid", start = serverNow, seconds = BossCast.barSeconds(seconds) }
	local camera = Workspace.CurrentCamera
	if camera and (root.Position - camera.CFrame.Position).Magnitude > CFG.barRange then
		return
	end
	local existing: Bar? = bars[caster]
	if existing and existing.big ~= big then
		dropBar(caster)
	end
	local kept = bars[caster]
	local bar = if kept then kept else newBar(caster, root, big, top)
	if not bar then
		return
	end
	bars[caster] = bar
	local vivid = Color3.fromHex(BossCast.vivid("#" .. color:ToHex()))
	bar.icon.Text = icon or ""
	bar.icon.TextColor3 = vivid
	UiArtState.retarget(bar.icon, if art then UiArt.hudIcon(art) else nil, vivid)
	bar.fill.BackgroundColor3 = vivid
	bar.stroke.Color = if interruptible then BRASS else vivid:Lerp(WHITE, 0.4)
	bar.broken = false
	bar.gui.SizeOffset = Vector2.new(0, bar.gui.SizeOffset.Y)
	bar.start = Clock.now()
	bar.seconds = BossCast.barSeconds(seconds)
	bar.fill.Size = UDim2.fromScale(0, 1)
	run()
end

-- The warning banner of a big attack: `text` in `color` for `seconds` (at least Config.BossCast.bannerSeconds), on
-- UI/Notify's alert line, `art` its picture before it (`glyph` until that loads); a newer warning takes the older one's place (its blow has landed).
function BossCastBar.banner(text: string, color: Color3, seconds: number, glyph: string?, art: string?)
	if text == "" then
		return
	end
	if banner then
		banner.close()
	end
	local vivid = Color3.fromHex(BossCast.vivid("#" .. color:ToHex()))
	banner = Notify.alert(text, math.max(CFG.bannerSeconds, seconds), vivid, glyph, art)
end

-- walka-telegrafy P2: a stun broke the caster's cast: its bar fills red, reads "Interrupted", shakes and goes.
-- Returns whether the caster had a bar (then the bar is the one "Interrupted" word, CombatFxController).
function BossCastBar.interrupt(caster: Model): boolean
	local bar = bars[caster]
	if not bar then
		return false
	end
	bar.broken = true
	bar.start = Clock.now()
	-- HUD R02 merge: the line has no text; "Interrupted" is the HUD's (CastBar, the target's cast line)
	bar.fill.BackgroundColor3 = BROKEN
	bar.fill.Size = UDim2.fromScale(1, 1)
	bar.stroke.Color = BROKEN
	bar.stroke.Transparency = 0
	run()
	return true
end

-- Drops the bar of a caster (it died, the cast was cancelled).
function BossCastBar.stop(caster: Model)
	dropBar(caster)
	casts[caster] = nil
end

-- HUD R02 hud.cel: the cast `caster` runs now for the HUD's cast line (Components/CastLine "avoid", server time), or
-- nil; a finished cast is forgotten here.
function BossCastBar.castOf(caster: Model?): Cast?
	if not caster then
		return nil
	end
	local cast = casts[caster]
	if not cast then
		return nil
	end
	if caster.Parent == nil or Workspace:GetServerTimeNow() >= cast.start + cast.seconds then
		casts[caster] = nil
		return nil
	end
	return cast
end

return BossCastBar
