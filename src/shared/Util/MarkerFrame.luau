--!strict
-- The frame of a model exported from Blender with three marker parts (owner 2026-12-07): a part named `…__ref` (a
-- 1-stud cube at the origin), `…__up` (2 studs up) and `…__fwd` (2 studs forward). Whatever scale and axes the import
-- did, `read` gives the model's frame (origin at the ref marker, Y up, -Z forward) and the factor that turns the
-- import's studs back into the modelled ones. Used by the Blender class kits (Util/AvatarBuild.placeKit) and the
-- gathering node meshes (GatherService).

local MarkerFrame = {}

export type Markers = { ref: string, up: string, fwd: string }

-- A part's name without the ".001" Blender adds to duplicates.
function MarkerFrame.baseName(name: string): string
	return (string.gsub(name, "%.%d+$", ""))
end

local function endsWith(name: string, suffix: string): boolean
	return string.sub(name, -#suffix) == suffix
end

-- Whether `name` is one of the three markers.
function MarkerFrame.isMarker(name: string, markers: Markers): boolean
	local base = MarkerFrame.baseName(name)
	return endsWith(base, markers.ref) or endsWith(base, markers.up) or endsWith(base, markers.fwd)
end

-- The first part under `model` whose name ends with `suffix`.
function MarkerFrame.find(model: Instance, suffix: string): BasePart?
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") and endsWith(MarkerFrame.baseName(item.Name), suffix) then
			return item
		end
	end
	return nil
end

-- Whether all three markers are under `model`.
function MarkerFrame.has(model: Instance, markers: Markers): boolean
	return MarkerFrame.find(model, markers.ref) ~= nil
		and MarkerFrame.find(model, markers.up) ~= nil
		and MarkerFrame.find(model, markers.fwd) ~= nil
end

-- (frame, scale) of `model`, or nil when a marker is missing. A piece at `item.CFrame` stands at
-- `frame:ToObjectSpace(item.CFrame)` in the model's frame, with positions and sizes times `scale` in studs.
function MarkerFrame.read(model: Instance, markers: Markers): (CFrame?, number)
	local ref = MarkerFrame.find(model, markers.ref)
	local up = MarkerFrame.find(model, markers.up)
	local fwd = MarkerFrame.find(model, markers.fwd)
	if not ref or not up or not fwd then
		return nil, 1
	end
	local scale = 1 / math.max(1e-3, ref.Size.X)
	local yAxis = (up.Position - ref.Position).Unit
	local zAxis = -(fwd.Position - ref.Position).Unit
	return CFrame.fromMatrix(ref.Position, yAxis:Cross(zAxis), yAxis, zAxis), scale
end

return MarkerFrame
