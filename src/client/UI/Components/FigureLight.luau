--!strict
-- The one light of the still and turned character previews (2026-12-25: seen in the game, their fixed light came from
-- behind the head, so every face stood in the shade). It falls from the camera's side, its upper left, whichever way
-- the figure is turned. The full light over this ambient would burn a pale face out.

local FigureLight = {}

FigureLight.AMBIENT = Color3.fromRGB(150, 150, 158)
FigureLight.COLOR = Color3.fromRGB(165, 152, 135)

-- the way the light travels, as the camera sees it: to the right, down, away from it
local TRAVEL = Vector3.new(0.5, -0.35, -1)

-- ViewportFrame.LightDirection for a camera standing at `camera`.
function FigureLight.direction(camera: CFrame): Vector3
	return camera:VectorToWorldSpace(TRAVEL)
end

return FigureLight
