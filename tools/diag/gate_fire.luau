-- The fires of the nearest boss gate, CLIENT datamodel (Studio MCP execute_luau), standing before the gate: where each
-- one is and whether anything keeps it from showing. Reads only.
local from = workspace.CurrentCamera.CFrame.Position
local gate, best = nil, math.huge
for _, model in game:GetService("CollectionService"):GetTagged("DungeonEntrance") do
	local d = (model:GetPivot().Position - from).Magnitude
	if d < best then
		gate, best = model, d
	end
end
print(`[gate] {gate and gate:GetFullName()} at {best}`)
for _, e in gate and gate:GetDescendants() or {} do
	if e:IsA("ParticleEmitter") and (e.Name == "GateFlame" or e.Name == "GateEmbers") then
		local at = e.Parent
		local _, seen = workspace.CurrentCamera:WorldToViewportPoint(at.WorldPosition)
		print(
			`[gate] {e.Name} at {at.WorldPosition} up {at.WorldAxis} on screen {seen} enabled {e.Enabled} rate {e.Rate}`
				.. ` ltm {e.LocalTransparencyModifier} texture {e.Texture} scale {e.TimeScale}`
		)
	end
end
