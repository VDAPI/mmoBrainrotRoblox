--!strict
-- Owner 2026-12-07 ("NPC windows jump and keep changing size when the windows change; they may be fairly large, and
-- scroll when there is no room"): the one size of every NPC window (Shared/Logic/WindowRules.NPC), for the controllers'
-- WindowManager.Register calls (`size = NpcWindow.SIZE`). Logic/WindowFrame.NPC holds the numbers, so
-- tests/uiframe.spec proves the frame fits every screen; WindowManager puts every NPC window on PC at
-- WindowFrame.npcPlace, so the frame neither moves nor resizes between the dialogue, a shop, a tab or a quest page.
-- A touch screen gives every window the whole screen. The content scrolls inside the frame.
-- HUD R02 modal (P1, owner 2026-12-15 "rozmowa w dolnym pasie"): the talk with an NPC is no longer that window but a
-- band at the bottom of the screen (Logic/WorldLayout.npcBand: over the action bar on PC, on the bottom edge of a touch
-- screen, never over the middle), so the NPC and the world stay in sight. The "npc" window keeps its id and its rules
-- (Esc, ×, walking away, a service replacing it) and stays in HudCover's list: WindowManager builds it with
-- `NpcWindow.frame` (WindowDef.frame) instead of Components/Window. The band is the wood of every window (UI/Wood:
-- planks, brass fittings, the navy board) without a title bar: the NPC's name stands on a plaque on its top edge,
-- drawn by Screens/NpcDialog with the medallion. It opens and closes with the windows' motion (UI/Motion), so a service
-- opened from it (the shop, the forge) takes over without a jump: the band sinks away while the window springs open.
-- Merge with main 2026-12-16: main's "Rozmowa" window (Screens/NpcDialog with the quest panel, Q-dialogues) stays the
-- talk; the band below is kept but no controller passes `frame = NpcWindow.frame` until the band carries main's panel.
--   NpcWindow.SIZE                 the service windows' size (WindowFrame.NPC)
--   NpcWindow.band(scope)          Computed<WorldLayout.NpcBand> on this screen (the frame and NpcDialog read it)
--   NpcWindow.frame(scope, props)  the band's root for WindowManager (WindowDef.frame)

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Device = require(script.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Motion = require(script.Parent.Motion)
local PhoneLayout = require(script.Parent.PhoneLayout)
local Scale = require(script.Parent.Scale)
local Theme = require(script.Parent.Theme)
local WindowFrame = require(ReplicatedStorage.Shared.Logic.WindowFrame)
local Wood = require(script.Parent.Wood)
local WorldLayout = require(ReplicatedStorage.Shared.Logic.WorldLayout)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

local NpcWindow = {}

NpcWindow.SIZE = Vector2.new(WindowFrame.NPC.w, WindowFrame.NPC.h)

-- What WindowManager passes to a WindowDef.frame (the same shape as its FrameProps).
export type FrameProps = {
	Content: Fusion.Child,
	Close: () -> (),
	Closing: Fusion.Value<boolean>,
	ZIndex: Fusion.UsedAs<number>,
	OnFocus: () -> (),
}

-- The band on this screen: the HUD's layer (Scale.HudSize, the safe area under Roblox's top bar) and the device.
function NpcWindow.band(scope: Scope): Fusion.Computed<WorldLayout.NpcBand>
	return scope:Computed(function(use): WorldLayout.NpcBand
		local hud: Vector2 = use(Scale.HudSize)
		local device: WorldLayout.Device =
			WorldLayout.device(use(Device.Touch) == true, use(PhoneLayout.Compact) == true)
		return WorldLayout.npcBand({ w = hud.X, h = hud.Y }, device)
	end)
end

-- The × on the band's top-right corner, half out of the frame (the mock-up's).
local CLOSE_OUT = 10

function NpcWindow.frame(scope: Scope, props: FrameProps): GuiObject
	local band = NpcWindow.band(scope)
	local motion = Motion.progress(scope, props.Closing)
	local compact = PhoneLayout.Compact
	local inset = scope:Computed(function(use): number
		return use(band).inset
	end)
	local closeSize = scope:Computed(function(use): UDim2
		return if use(compact)
			then UDim2.fromOffset(WindowFrame.CLOSE_WIDE, WindowFrame.CLOSE)
			else UDim2.fromOffset(WindowFrame.CLOSE, WindowFrame.CLOSE)
	end)
	return scope:New("Frame")({
		Name = "Window_npc",
		AnchorPoint = Vector2.new(0.5, 1),
		-- from the layer's bottom edge (the HUD's layer and the windows' layer share it)
		Position = scope:Computed(function(use): UDim2
			local b = use(band)
			local hud: Vector2 = use(Scale.HudSize)
			local centre = (b.rect.left + b.rect.right) / 2 - hud.X / 2
			return UDim2.new(0.5, centre, 1, -(hud.Y - b.rect.bottom) + Motion.rise(use(motion)))
		end),
		Size = scope:Computed(function(use): UDim2
			local r = use(band).rect
			return UDim2.fromOffset(r.right - r.left, r.bottom - r.top)
		end),
		ZIndex = props.ZIndex,
		BackgroundColor3 = Wood.SEAM,
		Active = true, -- clicks on the band never reach the world
		[OnEvent("InputBegan")] = function(input: InputObject)
			if
				input.UserInputType == Enum.UserInputType.MouseButton1
				or input.UserInputType == Enum.UserInputType.Touch
			then
				props.OnFocus()
			end
		end,
		[Children] = {
			Motion.scale(scope, motion),
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Normal,
				Color = Theme.Wood.Edge,
			}),
			-- the wood: no title band (the name's plaque stands on the top edge), the stiles all round
			Wood.frame(scope, {
				Header = inset,
				Bottom = inset,
				Inset = inset,
				Compact = compact,
				ZIndex = 1,
				FittingZIndex = 4,
			}) :: any,
			Wood.board(scope, {
				Top = inset,
				Inset = inset,
				Bottom = inset,
				ZIndex = 2,
			}),
			-- NpcDialog's parts: the board's content inside the wood; the medallion and the plaque stand over the edge
			scope:New("Frame")({
				Name = "Content",
				Position = scope:Computed(function(use): UDim2
					local i = use(inset)
					return UDim2.fromOffset(i, i)
				end),
				Size = scope:Computed(function(use): UDim2
					local i = use(inset)
					return UDim2.new(1, -2 * i, 1, -2 * i)
				end),
				BackgroundTransparency = 1,
				ZIndex = 5,
				[Children] = props.Content,
			}),
			scope:New("Frame")({
				Name = "CloseHolder",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, CLOSE_OUT, 0, -CLOSE_OUT - 4),
				Size = closeSize,
				BackgroundTransparency = 1,
				ZIndex = 8,
				[Children] = Wood.close(scope, {
					Size = UDim2.fromScale(1, 1),
					OnClick = props.Close,
					ZIndex = 8,
				}),
			}),
		},
	}) :: GuiObject
end

return NpcWindow
