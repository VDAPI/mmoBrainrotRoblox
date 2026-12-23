--!strict
-- A part's Position and Size from the rectangle a layout gives it (Logic/LookLayout), in virtual pixels.
--   local at, extent = RectPlace.new(scope, function(use) return use(layout).preview end)

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local WindowFrame = require(ReplicatedStorage.Shared.Logic.WindowFrame)

type Scope = Fusion.Scope<typeof(Fusion)>

local RectPlace = {}

function RectPlace.new(
	scope: Scope,
	pick: (use: Fusion.Use) -> WindowFrame.Rect
): (Fusion.Computed<UDim2>, Fusion.Computed<UDim2>)
	return scope:Computed(function(use): UDim2
		local r = pick(use)
		return UDim2.fromOffset(r.left, r.top)
	end),
		scope:Computed(function(use): UDim2
			local r = pick(use)
			return UDim2.fromOffset(r.right - r.left, r.bottom - r.top)
		end)
end

return RectPlace
