--!strict
-- 2026-12-16: the Hall of Fame on the Champions' Square model (Logic/ChampionSquare). When World/Layouts/city has
-- placed the square (Util/TownModels: Assets.Kit.city.city_champions_01 present), this builds on it what the two
-- generated Hall of Fame props carried before (they are skipped then, `props` in Data/Town/models.luau):
--   * the two boards: parts on the steles' fields, tagged "ArenaFameBoard" / "TourneyFameBoard" (ArenaService and
--     TourneyService set the record, ArenaFameController / TourneyFameController write it, 1v1 in front, 3v3 behind),
--   * the eight plaques: thin carved-stone parts on the plinths' fronts, tagged "ArenaFamePlinth" /
--     "TourneyFamePlinth" with `Plinth` = the bracket index and `Square` = true (the controllers write the bracket and
--     the champion's name, or "Czeka na czempiona"),
--   * under each plaque a banner in the champion's class colour (the hall's bronze or gold while empty),
--   * on each plinth the bronze statue of the champion's class (Assets.Kit.city.city_champion_<class>), following the
--     plaque's `ClassKey`; an empty plinth stays empty. A missing statue model leaves the plinth empty too.
-- Nothing here collides (the model's collision has the plinths and the steles). No yield.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local ChampionSquare = require(Shared.Logic.ChampionSquare)
local KitAssets = require(Shared.Util.KitAssets)
local Log = require(Shared.Util.Log)
local TownModels = require(Shared.Util.TownModels)

local log = Log.new("ChampionSquare")

local World = {}

local STONE = Color3.fromHex("#2B2622") -- the boards' and plaques' dark carved stone (the old halls' board colour)

local function part(name: string, size: Vector3, cf: CFrame, parent: Instance): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Size = size
	p.CFrame = cf
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	p.Material = Enum.Material.Slate
	p.Color = STONE
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = parent
	return p
end

-- The statue of `class` on the plinth (replacing the one there), or none for an empty plinth / a missing model.
local function setStatue(fame: any, plinth: any, frame: CFrame, holder: Instance, class: string?)
	local old = holder:FindFirstChild("Statue")
	if old then
		old:Destroy()
	end
	if not class then
		return
	end
	local data = fame.statues[class]
	local spot, rot = ChampionSquare.statueSpot(fame, plinth, class)
	if not data or not spot or not TownModels.present(data.model) then
		return
	end
	local template, height = KitAssets.model(data.model)
	if not template or height <= 0 then
		return
	end
	-- the template's pivot is its box's bottom centre (Util/KitAssets); like the square, it stands half turned in the
	-- building's frame (Logic/ModelFrame), then takes the plinth's turn
	local pivot = frame
		* CFrame.new(TownModels.pos(spot))
		* CFrame.Angles(0, math.rad(rot), 0)
		* CFrame.Angles(0, math.pi, 0)
	local statue = KitAssets.place({
		template = template,
		cframe = pivot,
		scale = data.height / height,
		extent = height,
	}, holder)
	statue.Name = "Statue"
	TownModels.paint(fame.statueColors, statue)
	for _, d in statue:GetDescendants() do
		if d:IsA("BasePart") then
			d.CanCollide = false
			d.CanQuery = false
			d.CanTouch = false
		end
	end
end

-- Builds the halls on the placed square (`origin` the map's origin, `parent` the city's map folder). Returns how many
-- plaques it made (0 when the square's model is not placed or has no Hall of Fame data).
function World.build(origin: Vector3, parent: Instance): number
	local model = ChampionSquare.model()
	local fame = model and model.geo.fame
	local frame = TownModels.frame(ChampionSquare.ID, origin)
	if not model or not fame or not frame then
		return 0
	end
	local folder = Instance.new("Folder")
	folder.Name = "ChampionSquareFame"
	folder.Parent = parent
	for _, b in fame.boards do
		local name = ChampionSquare.HALLS[b.hall]
		if not name then
			continue
		end
		-- the field's centre; the part's Front (-Z) is Blender -Y, the stele's face to the stair; both faces just out
		-- of the stone (the 3v3 is written on the Back)
		local board =
			part(`{name}Board`, Vector3.new(b.w, b.h, b.d + 0.06), frame * CFrame.new(TownModels.pos(b.p)), folder)
		CollectionService:AddTag(board, `{name}Board`)
	end
	local count = 0
	for _, p in fame.plinths do
		local name = ChampionSquare.HALLS[p.hall]
		if not name then
			continue
		end
		local q = p.plaque
		local turn = CFrame.Angles(0, math.rad(p.rot), 0)
		local holder = Instance.new("Model")
		holder.Name = `{name}Plinth_{p.index}_Figure`
		holder.Parent = folder
		local plaque = part(
			`{name}Plinth_{p.index}`,
			Vector3.new(q.w, q.h, 0.08),
			frame * CFrame.new(TownModels.pos(q.p)) * turn,
			holder
		)
		plaque:SetAttribute("Plinth", p.index)
		plaque:SetAttribute("Square", true)
		local banner = part(
			"Banner",
			Vector3.new(q.w * 0.42, 1.3, 0.05),
			plaque.CFrame * CFrame.new(0, -q.h / 2 - 0.75, -0.02),
			holder
		)
		banner.Material = Enum.Material.Fabric
		local function refresh()
			local class = ChampionSquare.classOf(plaque:GetAttribute("ClassKey"))
			banner.Color = Color3.fromHex(ChampionSquare.bannerColor(p.hall, class))
			xpcall(setStatue, function(err)
				log:warn("statue on %s %d: %s", p.hall, p.index, tostring(err))
			end, fame, p, frame, holder, class)
		end
		refresh()
		plaque:GetAttributeChangedSignal("ClassKey"):Connect(refresh)
		-- tagged last: the services set the champion right away (ArenaService.showHof / TourneyService)
		CollectionService:AddTag(plaque, `{name}Plinth`)
		count += 1
	end
	log:info("Champions' Square: %d plaques, %d boards", count, #fame.boards)
	return count
end

return World
