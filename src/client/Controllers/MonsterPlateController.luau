--!strict
-- Billboard above every monster (DESIGN §15): name in the variant colour, level, and an HP bar that shows
-- once the monster is hurt or selected. Built client-side from model attributes so names are localized.
-- walka-A (audit walka-cel P1, P4, P5; owner 2026-12-15): lighter plates. They shrink with the camera distance like the
-- players' (Logic/Nameplate.scale, one check of every plate each Config.Nameplate.checkEvery s, not every frame), show the
-- HP bar only on a hurt or fighting monster or the target, beyond the detail distance only the name, the hunting ground
-- icon only on the target, a small bright "▼" over the target's plate, and the "×N" badge in plain text (the coloured
-- ground rings under groups are gone: the target ring of TargetRingController is the only mark on the ground).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local AreaProfiles = require(ReplicatedStorage.Shared.Data.AreaProfiles)
local ArtIcon = require(script.Parent.Parent.UI.Components.ArtIcon)
local Config = require(ReplicatedStorage.Shared.Config)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GraphicsLevel = require(ReplicatedStorage.Shared.Logic.GraphicsLevel)
local GroupColors = require(script.Parent.Parent.UI.GroupColors)
local LevelBand = require(ReplicatedStorage.Shared.Logic.LevelBand)
local MonsterBox = require(script.Parent.Parent.Util.MonsterBox)
local Monsters = require(ReplicatedStorage.Shared.Data.Monsters)
local Nameplate = require(ReplicatedStorage.Shared.Logic.Nameplate)
local State = require(script.Parent.Parent.UI.State)
local Text = require(script.Parent.Parent.UI.Text)
local Theme = require(script.Parent.Parent.UI.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.UI.UiArtState)
local VariantMark = require(script.Parent.Parent.UI.Components.VariantMark)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local MonsterPlateController = {
	Name = "MonsterPlateController",
	Deps = { "TargetController", "MonsterViewController" },
}

-- Name colours per variant (DESIGN §15.1: Elite gold, Elite II purple, boss orange). S136: from Data/UiPalette.plate,
-- contrast-tested on the iron plate; which row shows what comes from Logic/Nameplate.monster.
local VARIANT_COLORS: { [string]: Color3 } = {
	normal = Theme.Plate.Normal,
	elite = Theme.Plate.Elite,
	elite2 = Theme.Plate.Elite2,
	boss = Theme.Plate.Boss,
}

MonsterPlateController.VariantColors = VARIANT_COLORS

function MonsterPlateController.GroupColor(size: number): Color3
	return GroupColors.of(size)
end

local TargetController: any
local MonsterView: any
local rootScope: Scope = Fusion.scoped(Fusion)
local folder: Folder
local playerLevel = State.Value({ "character", "level" })

-- walka-A: what the distance check of a plate updates (the size factor, the camera distance rounded to the detail cut)
type Live = { anchor: BasePart?, scale: Fusion.Value<number>, distance: Fusion.Value<number?> }
local live: { [Model]: Live } = {}
local CFG = Config.Nameplate
local MARK = 18 -- the variant's picture before the name

local function attribute(scope: Scope, model: Model, name: string): Fusion.Value<any>
	local value = scope:Value(model:GetAttribute(name))
	table.insert(
		scope,
		model:GetAttributeChangedSignal(name):Connect(function()
			value:set(model:GetAttribute(name))
		end)
	)
	return value
end

local function build(model: Model)
	if not model:IsA("Model") then
		return
	end
	local monsterId = model:GetAttribute("MonsterId")
	if type(monsterId) ~= "string" then
		return
	end
	local def = Monsters.get(monsterId)
	local scope = rootScope:innerScope()
	table.insert(
		scope,
		model.AncestryChanged:Connect(function()
			if not model:IsDescendantOf(Workspace) then
				Fusion.doCleanup(scope)
			end
		end)
	)

	local variant = attribute(scope, model, "Variant")
	local level = attribute(scope, model, "Level")
	local hp = attribute(scope, model, "Hp")
	local maxHp = attribute(scope, model, "MaxHp")
	local dead = attribute(scope, model, "Dead")
	-- S22: a monster going home keeps fighting when hit; its name fades a little and gets a "↩".
	local returning = attribute(scope, model, "Returning")

	local targeted = scope:Computed(function(use): boolean
		return use(TargetController.Target) == model
	end)
	local groupSize = attribute(scope, model, "GroupSize")
	local aggro = attribute(scope, model, "AggroUserId")
	local adornee = model:FindFirstChild("HumanoidRootPart") or model.PrimaryPart
	local entry: Live = {
		anchor = if adornee and adornee:IsA("BasePart") then adornee else nil,
		scale = scope:Value(1),
		distance = scope:Value(nil :: number?),
	}
	live[model] = entry
	table.insert(scope, function()
		if live[model] == entry then
			live[model] = nil
		end
	end)
	-- S136: the rows of the plate (Logic/Nameplate.monster); walka-A: hurt, fighting, distance
	local view = scope:Computed(function(use): Nameplate.MonsterView
		local n = use(groupSize)
		local m = use(maxHp)
		local h = use(hp)
		return Nameplate.monster({
			variant = use(variant),
			returning = use(returning) == true,
			targeted = use(targeted),
			groupSize = if type(n) == "number" then n else nil,
			hurt = type(m) == "number" and type(h) == "number" and h < m,
			fighting = use(aggro) ~= nil,
			distance = use(entry.distance),
		})
	end)
	local nameText = scope:Computed(function(use): string
		local v = use(variant) or "normal"
		local key = model:GetAttribute("NameKey")
		local name = if type(key) == "string"
			then Text.get(use, key)
			elseif def then Text.get(use, def.nameKeys[v] or def.nameKeys.normal)
			else monsterId
		return name
	end)
	-- elites audit 2026-12-15: the variant's mark before the name (pictures since 2026-12-24, UI/Components/VariantMark)
	-- and the arrow of a monster walking home
	local strong = VariantMark.strong(model)
	local markWidth = scope:Computed(function(use): number
		return VariantMark.width(use(variant), use(view).returning, MARK, strong)
	end)
	local ratio = scope:Computed(function(use): number
		local m = use(maxHp)
		return if type(m) == "number" and m > 0 then math.clamp((use(hp) or 0) / m, 0, 1) else 1
	end)
	-- The white "trail" lags behind the red fill, so every hit reads as a chunk of HP going away.
	local trail =
		scope:Tween(ratio, TweenInfo.new(0.45, Enum.EasingStyle.Quad, Enum.EasingDirection.In, 0, false, 0.15))
	-- walka-B (audit walka-reakcje P6): the plate lingers Config.MonsterLook.corpse.plateLinger s after the death, so
	-- the last chunk of HP and its trail drain to zero before it goes
	local gone = scope:Value(model:GetAttribute("Dead") == true)
	scope:Observer(dead):onChange(function()
		if Fusion.peek(dead) == true then
			task.delay(Config.MonsterLook.corpse.plateLinger, function()
				gone:set(true)
			end)
		end
	end)
	local hpText = scope:Computed(function(use): string
		return `{math.max(0, math.ceil(use(hp) or 0))} / {use(maxHp) or 0}`
	end)

	-- Plate height from the top of the look (S24: MonsterView.top, from the rig the look is built from; the box of the
	-- body only until the view knows the model, never the blocker column: Util/MonsterBox, owner 2026-11-10), so big
	-- monsters never cover their bar.
	local function plateOffset(): number
		local box, size = MonsterBox.of(model)
		local base = if adornee and adornee:IsA("BasePart") then adornee.Position.Y else box.Position.Y
		local top = MonsterView.top(model) or (box.Position.Y + size.Y / 2)
		return top - base + 1.4
	end
	local offset = scope:Value(plateOffset())
	table.insert(
		scope,
		MonsterView.Changed:Connect(function(changed: Model)
			if changed == model then
				offset:set(plateOffset())
			end
		end)
	)
	task.defer(function()
		if model.Parent then
			offset:set(plateOffset())
		end
	end)
	-- S33: hunting ground profile of the monster's area (set before the model replicates).
	local areaProfile = AreaProfiles.get(model:GetAttribute("AreaProfile") :: string?)
	local band = scope:Computed(function(use): LevelBand.Band
		local mine = use(playerLevel)
		return LevelBand.of(use(level) or 1, if type(mine) == "number" then mine else 1)
	end)

	scope:New("BillboardGui")({
		Name = `Plate_{model:GetAttribute("EntityId")}`,
		Parent = folder,
		Adornee = adornee,
		-- Always on top (S18): plates used to hide behind the model and trees.
		AlwaysOnTop = true,
		LightInfluence = 0,
		MaxDistance = 130,
		ResetOnSpawn = false,
		Size = UDim2.fromOffset(260, 62),
		StudsOffsetWorldSpace = scope:Computed(function(use): Vector3
			return Vector3.new(0, use(offset), 0)
		end),
		Enabled = scope:Computed(function(use): boolean
			return use(gone) ~= true
		end),
		[Children] = {
			scope:New("UIScale")({ Scale = entry.scale }),
			-- walka-A: the small bright arrow over the target (never red: red is a threat)
			scope:New("TextLabel")({
				Name = "Marker",
				AnchorPoint = Vector2.new(0.5, 1),
				Position = UDim2.new(0.5, 0, 0, -2),
				Size = UDim2.fromOffset(28, 22),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(view).marker
				end),
				Text = "▼",
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Brass.Bright,
				TextStrokeColor3 = Theme.Shade,
				TextStrokeTransparency = 0.3,
			}),
			-- S136: the name on an iron plate with a brass edge, as on the players' nameplates
			scope:New("TextLabel")({
				Name = "Name",
				AnchorPoint = Vector2.new(0.5, 0),
				Position = UDim2.fromScale(0.5, 0),
				Size = UDim2.fromOffset(0, 28),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundColor3 = Theme.Iron.Surface,
				BackgroundTransparency = Theme.HudAlpha,
				Text = nameText,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextTransparency = scope:Computed(function(use): number
					return if use(view).returning then 0.35 else 0
				end),
				TextColor3 = scope:Computed(function(use): Color3
					return VARIANT_COLORS[use(view).nameRole] or VARIANT_COLORS.normal
				end),
				TextStrokeColor3 = Theme.Shade,
				TextStrokeTransparency = 0.2,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Color = Theme.Brass.Line,
						Thickness = Theme.Stroke.Thin,
					}),
					scope:New("UIPadding")({
						PaddingLeft = scope:Computed(function(use): UDim
							return UDim.new(0, Theme.Padding.Small + use(markWidth))
						end),
						PaddingRight = UDim.new(0, Theme.Padding.Small),
					}),
					VariantMark(scope, {
						Variant = variant,
						Returning = scope:Computed(function(use): boolean
							return use(view).returning
						end),
						Strong = strong,
						Side = MARK,
						AnchorPoint = Vector2.new(0, 0.5),
						Position = scope:Computed(function(use): UDim2
							return UDim2.new(0, -use(markWidth), 0.5, 0)
						end),
						Transparency = scope:Computed(function(use): number
							return if use(view).returning then 0.35 else 0
						end),
					}),
				},
			}),
			scope:New("Frame")({
				Name = "Row",
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(view).showRow
				end),
				Position = UDim2.fromOffset(0, 32),
				Size = UDim2.new(1, 0, 0, 22),
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						HorizontalAlignment = Enum.HorizontalAlignment.Center,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 4),
					}),
					-- Level badge in the level difference colour (grey / green / white / yellow / red).
					scope:New("TextLabel")({
						Name = "Level",
						LayoutOrder = 1,
						Size = UDim2.fromOffset(36, 20),
						BackgroundColor3 = Theme.Iron.Sunken,
						BackgroundTransparency = Theme.BadgeAlpha,
						Text = scope:Computed(function(use): string
							return tostring(use(level) or 1)
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = scope:Computed(function(use): Color3
							return Theme.readable((LevelBand.COLORS :: any)[use(band)], "iron")
						end),
						[Children] = {
							scope:New("UICorner")({ CornerRadius = UDim.new(0, 3) }),
							scope:New("UIStroke")({
								ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
								Thickness = 1,
								Color = scope:Computed(function(use): Color3
									return Theme.tint((LevelBand.COLORS :: any)[use(band)])
								end),
							}),
						},
					}),
					-- Hunting ground profile icon (S33).
					if areaProfile
						then scope:New("TextLabel")({
							Name = "Profile",
							LayoutOrder = 2,
							Visible = scope:Computed(function(use): boolean
								return use(view).showProfile
							end),
							Size = UDim2.fromOffset(20, 20),
							BackgroundColor3 = Theme.Iron.Sunken,
							BackgroundTransparency = Theme.BadgeAlpha,
							Text = scope:Computed(function(use): string
								return if UiArtState.ready(use, UiArt.profile(areaProfile.id))
									then ""
									else areaProfile.icon
							end),
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Caption,
							TextColor3 = Theme.readable(areaProfile.color, "iron", 3),
							[Children] = {
								scope:New("UICorner")({ CornerRadius = UDim.new(0, 3) }),
								-- S119: the profile's tile once loaded.
								ArtIcon.Image(scope, {
									Key = UiArt.profile(areaProfile.id),
									Size = UDim2.fromOffset(18, 18),
									Position = UDim2.fromScale(0.5, 0.5),
									AnchorPoint = Vector2.new(0.5, 0.5),
									Corner = UDim.new(0, 3),
								}),
							},
						})
						else nil :: any,
					-- Group size badge (monster groups, S19): "xN"; walka-A: plain text (red is kept for threats).
					scope:New("TextLabel")({
						Name = "Group",
						LayoutOrder = 2,
						Size = UDim2.fromOffset(32, 20),
						Visible = scope:Computed(function(use): boolean
							return use(view).groupSize ~= nil
						end),
						BackgroundColor3 = Theme.Iron.Sunken,
						BackgroundTransparency = Theme.BadgeAlpha,
						Text = scope:Computed(function(use): string
							return `×{use(view).groupSize or 1}`
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Iron.Text,
						[Children] = {
							scope:New("UICorner")({ CornerRadius = UDim.new(0, 3) }),
						},
					}),
					scope:New("Frame")({
						Name = "HpBar",
						LayoutOrder = 3,
						Visible = scope:Computed(function(use): boolean
							return use(view).showBar
						end),
						Size = scope:Computed(function(use): UDim2
							return if use(view).wideBar then UDim2.fromOffset(160, 18) else UDim2.fromOffset(140, 12)
						end),
						BackgroundColor3 = Theme.Resource.Track,
						BackgroundTransparency = Theme.BadgeAlpha,
						[Children] = {
							scope:New("UICorner")({ CornerRadius = UDim.new(0, 3) }),
							scope:New("UIStroke")({
								Color = scope:Computed(function(use): Color3
									return if use(view).wideBar then Theme.Brass.Bright else Theme.Brass.Line
								end),
								Thickness = 1,
							}),
							scope:New("Frame")({
								Name = "Trail",
								BackgroundColor3 = Theme.Plate.Trail,
								Size = scope:Computed(function(use): UDim2
									return UDim2.fromScale(math.max(use(trail), use(ratio)), 1)
								end),
								[Children] = {
									scope:New("UICorner")({ CornerRadius = UDim.new(0, 3) }),
								},
							}),
							scope:New("Frame")({
								Name = "Fill",
								BackgroundColor3 = Theme.Resource.Hp,
								Size = scope:Computed(function(use): UDim2
									return UDim2.fromScale(use(ratio), 1)
								end),
								[Children] = {
									scope:New("UICorner")({ CornerRadius = UDim.new(0, 3) }),
								},
							}),
							scope:New("TextLabel")({
								Name = "HpText",
								BackgroundTransparency = 1,
								Size = UDim2.fromScale(1, 1),
								ZIndex = 2,
								Visible = scope:Computed(function(use): boolean
									return use(view).showHpNumbers
								end),
								Text = hpText,
								FontFace = Theme.Fonts.BodyBold,
								TextSize = Theme.TextSize.Caption,
								TextColor3 = Theme.Iron.Text,
								TextStrokeColor3 = Theme.Shade,
								TextStrokeTransparency = 0.2,
							}),
						},
					}),
				},
			}),
		},
	})
end

-- walka-A: the camera distance and size of every plate (as NameplateController.checkPlate): a value is set only when
-- the size step or the side of the detail cut changes.
local function checkPlates()
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	local eye = camera.CFrame.Position
	for _, entry in live do
		local anchor = entry.anchor
		local distance: number? = if anchor then (anchor.Position - eye).Magnitude else nil
		local scale = Nameplate.scale(distance)
		if scale ~= Fusion.peek(entry.scale) then
			entry.scale:set(scale)
		end
		local old: number? = Fusion.peek(entry.distance)
		local wasFar = old ~= nil and old > CFG.detailDistance
		local isFar = distance ~= nil and distance > CFG.detailDistance
		if (old == nil) ~= (distance == nil) or wasFar ~= isFar then
			entry.distance:set(if distance then math.floor(distance) else nil)
		end
	end
end

function MonsterPlateController.Init(registry)
	TargetController = registry.Get("TargetController")
	MonsterView = registry.Get("MonsterViewController")
	folder = Instance.new("Folder")
	folder.Name = "Vaelthorn_MonsterPlates"
	folder.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
end

local function safeBuild(model: Instance)
	local ok, err = pcall(function()
		build(model :: any)
	end)
	if not ok then
		warn(`[MonsterPlateController] plate for {model:GetFullName()} failed: {err}`)
	end
end

function MonsterPlateController.Start()
	-- No timeout warning spam: the folder comes from the server's MonsterService and may arrive late.
	local monsters = Workspace:FindFirstChild("Monsters")
	while not monsters do
		Workspace.ChildAdded:Wait()
		monsters = Workspace:FindFirstChild("Monsters")
	end
	for _, child in monsters:GetChildren() do
		task.spawn(safeBuild, child)
	end
	monsters.ChildAdded:Connect(function(child)
		-- Attributes replicate with the instance; wait a frame for streaming to settle.
		task.defer(safeBuild, child)
	end)
	-- walka-A: plate sizes, at most every Config.Nameplate.checkEvery s (a low graphics level: less often)
	local checkTimer = 0
	RunService.Heartbeat:Connect(function(dt)
		checkTimer += dt
		local every =
			math.max(CFG.checkEvery, GraphicsLevel.get(State.Get({ "account", "settings", "quality" })).plateEvery)
		if checkTimer >= every then
			checkTimer = 0
			checkPlates()
		end
	end)
end

return MonsterPlateController
