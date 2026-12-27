--!strict
-- Round portrait tile with the portrait frame cosmetic (S123, DESIGN-17 §4): the HUD portrait, the character window
-- header, another player's profile and the wardrobe preview. Without a frame the tile has today's stroke in the class
-- colour (Theme.Stroke.Thick); with one the stroke takes the frame's colour with a gradient to stroke2, its thickness
-- scaled from the 84 px HUD portrait and a soft ring for `glow`. `Content` (the class emblem) sits inside.
-- Owner 2026-12-11 ("the frames are so-so"): a frame is drawn as a piece of metalwork instead of a coloured line with
-- font glyphs (some never drew): a dark outer edge, the band with a metal sheen (stroke -> stroke2 -> stroke), a bright
-- inner rim, and set on the band four studs (a plain frame) or four cut gems plus a bigger crest gem on top (a frame
-- with an ornament); the glow is a soft ring.
-- Owner 2026-12-12 ("still tragic"): the painted frame of the shop (UiArt kosmetyki/<id>, the same picture as the
-- wardrobe card) is drawn round the tile once loaded, FRAME_ART times the tile's side, the tile and its emblem inside
-- its opening; the metalwork above stays only as the stand-in until the picture loads.
-- HUD R02 postac (P1 medallion): `Ring` puts the HUD's forged iron ring round the tile (the atlas medallion
-- hudframes/medallion, 128 px with a 70-px opening, so RING times the tile's side; a code drawing until its sheet has an
-- id). A frame cosmetic replaces only that ring, in the same opening, so every shop frame fits without rescaling.
-- `Warn` reddens the ring (the player's low health; mild on purpose, the screen's vignette is red too).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.ArtIcon)
local CosmeticRules = require(ReplicatedStorage.Shared.Logic.CosmeticRules)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Theme = require(script.Parent.Parent.Theme)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>
type UsedAs<T> = Fusion.UsedAs<T>

export type Props = {
	Size: number, -- side in px
	FrameId: UsedAs<string?>, -- the equipped frame cosmetic (nil = the class stroke)
	ClassColor: UsedAs<Color3>,
	Position: UsedAs<UDim2>?,
	AnchorPoint: UsedAs<Vector2>?,
	LayoutOrder: number?,
	Name: string?,
	Background: Color3?,
	Visible: UsedAs<boolean>?,
	Content: any, -- what sits inside (the class emblem)
	Ring: boolean?, -- HUD R02: the iron medallion ring round the tile (hidden while a frame cosmetic is worn)
	Slim: boolean?, -- owner 2026-12-27 (the HUD frame without a panel): a thin brass ring in a dark contour instead of the iron
	Warn: UsedAs<boolean>?, -- HUD R02: the ring reddens (low health)
}

local BASE = CosmeticRules.FRAME_BASE -- the HUD portrait the thickness is given for
local DIAGONALS = { 45, 135, 225, 315 } -- degrees on the band, counter-clockwise from the right
local CREST = 90 -- the crest gem on top
-- HUD R02: the medallion ring's side over its opening (the atlas piece is 128 px with a 70-px opening)
local RING = 128 / 70
local RING_RIVETS = { 32, 128, 150, 212, 326 } -- degrees, clockwise from the right (as the mock-up's rivets)
local WARN_TINT = Theme.mix(Theme.Plain, Theme.Zone.Red, 0.32) -- the ring's tint on low health (an image multiply)

type FrameDef = { stroke: string, stroke2: string?, thickness: number, ornament: string?, glow: boolean? }

local function PortraitFrame(scope: Scope, props: Props): Instance
	local size = props.Size
	local frame = scope:Computed(function(use)
		return CosmeticRules.frameOf(use(props.FrameId))
	end)
	local artKey = scope:Computed(function(use): string?
		local id = use(props.FrameId)
		return if use(frame) and type(id) == "string" then UiArt.cosmetic(id) else nil
	end)
	local painted = ArtIcon.Shown(scope, artKey)
	-- the drawn frame (stand-in) only while there is no picture
	local drawn = scope:Computed(function(use)
		return if use(painted) then nil else use(frame)
	end)
	local function thickness(use: Fusion.Use): number
		local f = use(frame)
		if use(painted) then
			return 0
		end
		if not f then
			return if props.Slim then 0 else CosmeticRules.FRAME_PLAIN
		end
		return math.max(1, f.thickness * size / BASE)
	end
	local function main(f: FrameDef): Color3
		return Theme.tint(f.stroke)
	end
	local function second(f: FrameDef): Color3
		return Theme.tint(f.stroke2 or f.stroke)
	end
	-- the brighter of the two colours, lifted towards white: the rim, the gems' light side
	local function bright(f: FrameDef): Color3
		local a, b = main(f), second(f)
		local la = a.R + a.G + a.B
		local lb = b.R + b.G + b.B
		return (if lb >= la then b else a):Lerp(Theme.Plain, 0.35)
	end

	-- a stud or a gem on the band at `angle` degrees (`crest`: the bigger one on top, only on a frame with an ornament)
	local function setting(index: number, angle: number, crest: boolean): Instance
		local rad = math.rad(angle)
		local gemmed = scope:Computed(function(use): boolean
			local f = use(frame)
			return f ~= nil and f.ornament ~= nil
		end)
		local side = scope:Computed(function(use): number
			local t = thickness(use)
			if use(gemmed) then
				return math.max(7, math.floor(t * (if crest then 3.2 else 2.3)))
			end
			return math.max(4, math.floor(t * 1.5))
		end)
		return scope:New("Frame")({
			Name = if crest then "Crest" else `Setting{index}`,
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = scope:Computed(function(use): UDim2
				local r = size / 2 + thickness(use) / 2
				return UDim2.new(0.5, math.cos(rad) * r, 0.5, -math.sin(rad) * r)
			end),
			Size = scope:Computed(function(use): UDim2
				local n = use(side)
				return UDim2.fromOffset(n, n)
			end),
			Rotation = scope:Computed(function(use): number
				return if use(gemmed) then 45 else 0
			end),
			BackgroundColor3 = Theme.Plain,
			ZIndex = 4,
			Visible = scope:Computed(function(use): boolean
				local f = use(drawn)
				if not f then
					return false
				end
				return if crest then f.ornament ~= nil else true
			end),
			[Children] = {
				scope:New("UICorner")({
					CornerRadius = scope:Computed(function(use): UDim
						return if use(gemmed) then UDim.new(0, 2) else UDim.new(1, 0)
					end),
				}),
				scope:New("UIGradient")({
					Rotation = -45,
					Color = scope:Computed(function(use): ColorSequence
						local f = use(frame)
						if not f then
							return ColorSequence.new(Theme.Plain)
						end
						if use(gemmed) then
							-- a cut stone: light facet, its colour, a deep facet
							return ColorSequence.new({
								ColorSequenceKeypoint.new(0, bright(f)),
								ColorSequenceKeypoint.new(0.45, second(f)),
								ColorSequenceKeypoint.new(1, second(f):Lerp(Theme.Shade, 0.45)),
							})
						end
						-- a metal stud: the band's colours, lit from the top left
						return ColorSequence.new(bright(f), main(f):Lerp(Theme.Shade, 0.3))
					end),
				}),
				scope:New("UIStroke")({
					Thickness = 1,
					Color = Theme.Shade,
					Transparency = 0.25,
				}),
			},
		})
	end
	local settings: { Instance } = {}
	for i, angle in DIAGONALS do
		table.insert(settings, setting(i, angle, false))
	end
	table.insert(settings, setting(0, CREST, true))

	-- HUD R02: the medallion ring (only with `Ring`, never with a frame cosmetic)
	local ring: Instance? = nil
	if props.Slim then
		local hot = scope:Computed(function(use): boolean
			return props.Warn ~= nil and use(props.Warn) == true
		end)
		local function band(name: string, grow: number, width: number, z: number, color: any, inside: any): Instance
			return scope:New("Frame")({
				Name = name,
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.new(1, grow, 1, grow),
				BackgroundTransparency = 1,
				ZIndex = z,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					scope:New("UIStroke")({ Thickness = width, Color = color, [Children] = inside }),
				},
			})
		end
		ring = scope:New("Frame")({
			Name = "Ring",
			Size = UDim2.fromScale(1, 1),
			BackgroundTransparency = 1,
			ZIndex = 3,
			Visible = scope:Computed(function(use): boolean
				return use(frame) == nil
			end),
			[Children] = {
				band("Contour", 0, 4.5, 3, Theme.Resource.Track, nil),
				band(
					"Brass",
					2,
					2,
					4,
					Theme.Plain,
					scope:New("UIGradient")({
						Rotation = 45,
						Color = scope:Computed(function(use): ColorSequence
							if use(hot) then
								return ColorSequence.new(Theme.mix(Theme.Zone.Red, Theme.Plain, 0.25), Theme.Zone.Red)
							end
							return ColorSequence.new({
								ColorSequenceKeypoint.new(0, Theme.Brass.Light),
								ColorSequenceKeypoint.new(0.5, Theme.Brass.Frame),
								ColorSequenceKeypoint.new(1, Theme.Brass.Dark),
							})
						end),
					})
				),
			},
		})
	elseif props.Ring then
		local ringShown = scope:Computed(function(use): boolean
			return use(frame) == nil
		end)
		local warn = scope:Computed(function(use): boolean
			return props.Warn ~= nil and use(props.Warn) == true
		end)
		local side = math.floor(size * RING + 0.5)
		local id, region = UiArt.regionArt(UiArt.hudFrame("medallion"))
		if id and region then
			ring = scope:New("ImageLabel")({
				Name = "Ring",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.fromOffset(side, side),
				BackgroundTransparency = 1,
				Image = id,
				ImageRectOffset = Vector2.new(region.x, region.y),
				ImageRectSize = Vector2.new(region.w, region.h),
				ImageColor3 = scope:Computed(function(use): Color3
					return if use(warn) then WARN_TINT else Theme.Plain
				end),
				ZIndex = 3,
				Visible = ringShown,
			})
		else
			-- the stand-in: hammered iron (a thick stroke lit from the top left), the bronze band, rivets on the iron
			local iron = (side - size) / 2
			local rivets: { Instance } = {}
			for i, angle in RING_RIVETS do
				local rad = math.rad(angle)
				local r = size / 2 + iron * 0.72
				table.insert(
					rivets,
					scope:New("Frame")({
						Name = `Rivet{i}`,
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.new(0.5, math.cos(rad) * r, 0.5, math.sin(rad) * r),
						Size = UDim2.fromOffset(4, 4),
						BackgroundColor3 = Theme.Brass.Light,
						ZIndex = 4,
						[Children] = {
							scope:New("UICorner")({ CornerRadius = UDim.new(1, 0) }),
							scope:New("UIStroke")({ Thickness = 1, Color = Theme.Shade, Transparency = 0.3 }),
						},
					})
				)
			end
			ring = scope:New("Frame")({
				Name = "Ring",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				ZIndex = 3,
				Visible = ringShown,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(1, 0) }),
					-- the iron
					scope:New("UIStroke")({
						Thickness = iron,
						Color = Theme.Plain,
						[Children] = scope:New("UIGradient")({
							Rotation = 50,
							Color = scope:Computed(function(use): ColorSequence
								local hot = use(warn)
								local light = if hot
									then Theme.mix(Theme.Zone.Red, Theme.Shade, 0.15)
									else Theme.Iron.Hover
								local dark = if hot
									then Theme.mix(Theme.Zone.Red, Theme.Shade, 0.75)
									else Theme.Iron.Sunken
								return ColorSequence.new({
									ColorSequenceKeypoint.new(0, light:Lerp(Theme.Plain, 0.35)),
									ColorSequenceKeypoint.new(0.35, light),
									ColorSequenceKeypoint.new(1, dark),
								})
							end),
						}),
					}),
					-- the bronze band in the iron and the dark seam inside it
					scope:New("Frame")({
						Name = "Band",
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.fromScale(0.5, 0.5),
						Size = UDim2.new(1, 4, 1, 4),
						BackgroundTransparency = 1,
						ZIndex = 3,
						[Children] = {
							scope:New("UICorner")({ CornerRadius = UDim.new(1, 0) }),
							scope:New("UIStroke")({
								Thickness = math.max(2, math.floor(iron * 0.3)),
								Color = Theme.Plain,
								[Children] = scope:New("UIGradient")({
									Rotation = 45,
									Color = ColorSequence.new({
										ColorSequenceKeypoint.new(0, Theme.Brass.Light),
										ColorSequenceKeypoint.new(0.45, Theme.Brass.Bright),
										ColorSequenceKeypoint.new(1, Theme.Brass.Dark),
									}),
								}),
							}),
						},
					}),
					rivets :: any,
				},
			})
		end
	end

	return scope:New("Frame")({
		Name = props.Name or "PortraitFrame",
		Position = props.Position,
		AnchorPoint = props.AnchorPoint,
		LayoutOrder = props.LayoutOrder,
		Visible = props.Visible,
		Size = UDim2.fromOffset(size, size),
		BackgroundColor3 = props.Background or Theme.Iron.Sunken,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			-- the band: the class stroke without a frame, a metal sheen with one
			scope:New("UIStroke")({
				Thickness = scope:Computed(thickness),
				Color = scope:Computed(function(use): Color3
					local f = use(frame)
					return if f then Theme.Plain else use(props.ClassColor)
				end),
				[Children] = {
					scope:New("UIGradient")({
						Rotation = 45,
						Enabled = scope:Computed(function(use): boolean
							return use(frame) ~= nil
						end),
						Color = scope:Computed(function(use): ColorSequence
							local f = use(frame)
							if not f then
								return ColorSequence.new(Theme.Plain)
							end
							return ColorSequence.new({
								ColorSequenceKeypoint.new(0, main(f)),
								ColorSequenceKeypoint.new(0.3, bright(f)),
								ColorSequenceKeypoint.new(0.5, second(f)),
								ColorSequenceKeypoint.new(0.7, bright(f)),
								ColorSequenceKeypoint.new(1, main(f)),
							})
						end),
					}),
				},
			}),
			-- the dark outer edge round the band
			scope:New("Frame")({
				Name = "Edge",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = scope:Computed(function(use): UDim2
					local t = thickness(use) * 2
					return UDim2.new(1, t, 1, t)
				end),
				BackgroundTransparency = 1,
				ZIndex = 0,
				Visible = scope:Computed(function(use): boolean
					return use(drawn) ~= nil
				end),
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					scope:New("UIStroke")({ Thickness = 1.5, Color = Theme.Shade, Transparency = 0.2 }),
				},
			}),
			-- the bright inner rim
			scope:New("Frame")({
				Name = "Rim",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				ZIndex = 2,
				Visible = scope:Computed(function(use): boolean
					return use(drawn) ~= nil
				end),
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = 1,
						Transparency = 0.15,
						Color = scope:Computed(function(use): Color3
							local f = use(frame)
							return if f then bright(f) else Theme.Plain
						end),
					}),
				},
			}),
			-- the glow: a wider, see-through ring around the tile
			scope:New("Frame")({
				Name = "Glow",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				ZIndex = 0,
				Visible = scope:Computed(function(use): boolean
					local f = use(drawn)
					return f ~= nil and f.glow == true
				end),
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					scope:New("UIStroke")({
						Transparency = 0.55,
						Thickness = scope:Computed(function(use): number
							return thickness(use) * CosmeticRules.FRAME_GLOW
						end),
						Color = scope:Computed(function(use): Color3
							local f = use(frame)
							return if f then second(f) else Theme.Brass.Line
						end),
					}),
				},
			}),
			settings :: any,
			-- the painted frame round the tile (under the emblem)
			ArtIcon.Image(scope, {
				Name = "FrameArt",
				Key = artKey,
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.fromScale(CosmeticRules.FRAME_ART, CosmeticRules.FRAME_ART),
				ZIndex = 0,
				Visible = painted,
			}),
			props.Content,
			ring :: any,
		} :: any,
	})
end

return PortraitFrame
