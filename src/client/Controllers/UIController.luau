--!strict
-- Owns the ScreenGui layers (ARCHITECTURE §9): Screens < Windows < Modals < Toasts < Tooltip.
-- Each layer has a scaled Root frame (UI/Scale); mount UI into UIController.GetLayer(name).

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Announcement = require(script.Parent.Parent.UI.Components.Announcement)
local ArtIcon = require(script.Parent.Parent.UI.Components.ArtIcon)
local DragDrop = require(script.Parent.Parent.UI.DragDrop)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudCover = require(script.Parent.Parent.UI.HudCover)
local IconState = require(script.Parent.Parent.UI.IconState)
local InfoTip = require(script.Parent.Parent.UI.Components.InfoTip)
local ItemIcon = require(script.Parent.Parent.UI.Components.ItemIcon)
local ItemTooltip = require(script.Parent.Parent.UI.Components.ItemTooltip)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local Theme = require(script.Parent.Parent.UI.Theme)
local Scale = require(script.Parent.Parent.UI.Scale)
local Toast = require(script.Parent.Parent.UI.Components.Toast)
local Tooltip = require(script.Parent.Parent.UI.Components.Tooltip)
local UiArtState = require(script.Parent.Parent.UI.UiArtState)

export type LayerName = "Screens" | "Windows" | "Modals" | "Toasts" | "Tooltip"

local LAYERS: { { name: LayerName, order: number } } = {
	{ name = "Screens", order = 1 },
	{ name = "Windows", order = 5 },
	{ name = "Modals", order = 10 },
	{ name = "Toasts", order = 20 },
	{ name = "Tooltip", order = 30 },
}

local UIController = {
	Name = "UIController",
	Scope = Fusion.scoped(Fusion),
}

local roots: { [string]: Frame } = {}

function UIController.GetLayer(name: LayerName): Frame
	local root = roots[name]
	assert(root, `UIController: unknown layer {name}`)
	return root
end

-- Icon following the mouse while something is dragged (UI/DragDrop). Controllers register providers that
-- return the visual for slot ids they own: a glyph with its colour (skills) or, S35, an item definition (and the
-- element of a mage weapon) drawn with UI/Components/ItemIcon. S119: `art` = interface picture key (skills), drawn
-- over the glyph once loaded.
export type DragVisual = { glyph: string, color: string?, def: Items.ItemDef?, element: string?, art: string? }

local dragVisuals: { (slotId: string) -> DragVisual? } = {}

function UIController.AddDragVisual(provider: (slotId: string) -> DragVisual?)
	table.insert(dragVisuals, provider)
end

local function dragVisual(slotId: string): DragVisual?
	for _, provider in dragVisuals do
		local visual = provider(slotId)
		if visual then
			return visual
		end
	end
	return nil
end

function UIController.MountDragGhost(scope: Fusion.Scope<typeof(Fusion)>, parent: Instance)
	local visual = scope:Computed(function(use): DragVisual?
		local dragging = use(DragDrop.Dragging)
		if not dragging then
			return nil
		end
		return dragVisual(dragging)
	end)
	local itemDef = scope:Computed(function(use): Items.ItemDef?
		local v = use(visual)
		return if v then v.def else nil
	end)
	local artKey = scope:Computed(function(use): string?
		local v = use(visual)
		return if v and not v.def then v.art else nil
	end)
	local artShown = ArtIcon.Shown(scope, artKey)
	scope:New("TextLabel")({
		Name = "DragGhost",
		Parent = parent,
		AnchorPoint = Vector2.new(0.5, 0.5),
		Size = UDim2.fromOffset(56, 56),
		-- FIX 2026-10-14: the pointer is in GUI space (below the top bar), the layer starts at the screen top.
		Position = scope:Computed(function(use): UDim2
			local p: Vector2 = use(DragDrop.GhostPosition)
			use(Scale.Value)
			local at = if parent:IsA("GuiObject") then Scale.toLayer(p, parent) else Scale.toVirtual(p)
			return UDim2.fromOffset(at.X, at.Y)
		end),
		Visible = scope:Computed(function(use): boolean
			return use(visual) ~= nil
		end),
		BackgroundColor3 = scope:Computed(function(use): Color3
			local v = use(visual)
			if v and v.def then
				return Theme.Iron.Sunken
			end
			return if v and v.color then Color3.fromHex(v.color) else Theme.Iron.Surface
		end),
		BackgroundTransparency = 0.3,
		-- Items draw their icon (atlas or glyph tile) on top; skills keep the glyph text (S119: their picture once
		-- loaded, the glyph hidden).
		Text = scope:Computed(function(use): string
			local v = use(visual)
			return if v and not v.def and not use(artShown) then v.glyph else ""
		end),
		TextScaled = true,
		FontFace = Theme.Fonts.BodyBold,
		TextColor3 = Theme.Iron.Text,
		ZIndex = 300,
		[Fusion.Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ Color = Theme.Brass.Line, Thickness = 2 }),
			ItemIcon(scope, {
				Def = itemDef,
				Element = scope:Computed(function(use): string?
					local v = use(visual)
					return if v then v.element else nil
				end),
				Size = UDim2.fromScale(0.86, 0.86),
				ZIndex = 301,
			}),
			ArtIcon.Image(scope, { Key = artKey, ZIndex = 301, Corner = Theme.Corner.Small }),
		},
	})
end

-- The size the HUD lays out in: its layer's Root (under the top bar), but never wider than what of it is on the screen.
-- Studio check 2026-10-31 (UI plan phase 4, a 1108 x 576 view): the quest tracker's right edge stood 3 px past the
-- screen's edge, where it should stand Logic/HudStack.MARGIN (scaled) inside it; the layer reached past the view. Only
-- the width is bounded: the height already keeps clear of the top bar (CoreUISafeInsets).
local function hudArea(root: GuiObject): Vector2
	local size = root.AbsoluteSize
	local camera = Workspace.CurrentCamera
	if not camera then
		return size
	end
	local inset = GuiService:GetGuiInset()
	local visible = camera.ViewportSize.X - inset.X - root.AbsolutePosition.X
	return if visible > 0 and visible < size.X then Vector2.new(visible, size.Y) else size
end

-- S102: for CutsceneController: hides the HUD and the windows (layers Screens and Windows; toasts stay).
function UIController.SetHudHidden(hidden: boolean)
	for _, name in { "Screens", "Windows" } do
		local root = roots[name]
		if root then
			root.Visible = not hidden
		end
	end
	HudCover.Scene:set(hidden)
	-- 2026-12-28: no "Talk [E]" over a scene
	ProximityPromptService.Enabled = not hidden
end

function UIController.Init()
	local scope = UIController.Scope
	-- Our own HUD replaces Roblox's backpack (keys 1–0 are the skill bar) and health bar. Audit R01 (sterowanie P3,
	-- owner 2026-12-15): the Roblox player list is off too: Tab (next target) folded it over the minimap at every
	-- press, and the game has its own Friends and Party windows.
	local StarterGui = game:GetService("StarterGui")
	pcall(function()
		StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.Backpack, false)
		StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.Health, false)
		StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.PlayerList, false)
	end)
	-- PlayerGui exists before PlayerScripts run in practice; the wait is a safety net.
	local playerGui = Players.LocalPlayer:WaitForChild("PlayerGui")
	for _, layer in LAYERS do
		local gui = scope:New("ScreenGui")({
			Name = `Vaelthorn_{layer.name}`,
			DisplayOrder = layer.order,
			IgnoreGuiInset = true,
			-- S14 mobile pass: the HUD keeps clear of Roblox's top bar buttons and phone notches;
			-- windows, modals and toasts still use the whole screen.
			ScreenInsets = if layer.name == "Screens"
				then Enum.ScreenInsets.CoreUISafeInsets
				else Enum.ScreenInsets.DeviceSafeInsets,
			ResetOnSpawn = false,
			ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
			Parent = playerGui,
		})
		roots[layer.name] = Scale.root(scope, gui)
		if layer.name == "Screens" then
			-- owner 2026-10-22: the HUD lays out in this layer's own size (under the top bar, Scale.HudSize), read
			-- from its Root, the frame the HUD's elements really stand in (UI/HudSlots also measures the corner)
			local root = roots[layer.name]
			local function report()
				Scale.SetHudArea(hudArea(root))
			end
			report()
			for _, property in { "AbsoluteSize", "AbsolutePosition" } do
				table.insert(scope, root:GetPropertyChangedSignal(property):Connect(report))
			end
			scope:Observer(Scale.Viewport):onChange(report)
		end
	end

	-- Studio check of phase 4: Roblox's top bar, as far as the HUD's layer starts under the whole-screen ones
	local function reportBar()
		Scale.SetTopBar(roots.Screens.AbsolutePosition.Y - roots.Toasts.AbsolutePosition.Y)
	end
	reportBar()
	for _, layer in { roots.Screens, roots.Toasts } do
		table.insert(scope, layer:GetPropertyChangedSignal("AbsolutePosition"):Connect(reportBar))
	end

	Toast.mount(scope, roots.Toasts)
	Announcement.mount(scope, roots.Toasts)
	Tooltip.mount(scope, roots.Tooltip)
	ItemTooltip.mount(scope, roots.Tooltip)
	InfoTip.mount(scope, roots.Tooltip) -- 2026-10-21: the popover of every "i" (Components/InfoTip)
	UIController.MountDragGhost(scope, roots.Tooltip)
	-- S35: item icon atlases (glyphs until they are uploaded and loaded).
	task.spawn(IconState.load)
	-- S119: interface picture atlases (single pictures load when their window opens).
	task.spawn(UiArtState.load)
	-- S111: the effects volume (settings.volume) is the "Effects" sound group (SettingsController, SfxController).
end

return UIController
