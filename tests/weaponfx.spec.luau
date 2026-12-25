--!strict
-- The signatures of the weapon effects (Data/WeaponFx, Logic/WeaponFxMotion; docs/zespol/postac/DODATKI.md D5): the budget,
-- a seat for every weapon, and pieces that stay in one piece, near the weapon and without a jump.

local luau = require("@lune/luau")
local fs = require("@lune/fs")
local roblox = require("@lune/roblox")
local Test = require("./Test")
local ClassKits = require("../src/shared/Data/ClassKits")
local CosmeticStyles = require("../src/shared/Data/CosmeticStyles")
local Cosmetics = require("../src/shared/Data/Cosmetics")
local VfxTextures = require("../src/shared/Data/VfxTextures")
local WeaponFx = require("../src/shared/Data/WeaponFx")
local WeaponFxMotion = require("../src/shared/Logic/WeaponFxMotion")
local WeaponLooks = require("../src/shared/Data/WeaponLooks")
local WeaponMount = require("../src/shared/Logic/WeaponMount")
local WeaponWork = require("../src/shared/Logic/WeaponWork")
local WorkData = require("../src/shared/Data/WeaponWork")
local AttackMotions = require("../src/shared/Data/AttackMotions")

local describe, it, expect = Test.describe, Test.it, Test.expect

local function dot(a: { number }, b: { number }): number
	return a[1] * b[1] + a[2] * b[2] + a[3] * b[3]
end

local function far(a: { number }, b: { number }): number
	return math.sqrt((a[1] - b[1]) ^ 2 + (a[2] - b[2]) ^ 2 + (a[3] - b[3]) ^ 2)
end

-- The working part of the Part look of `kind`.
local function seatOf(kind: string): WeaponFx.Seat
	local look = WeaponLooks.get(kind)
	if not look then -- (a dagger: a type without a look yet)
		return WeaponWork.of(kind, { -0.3, -0.42, -0.15 }, { 0.3, 1.33, 0.15 })
	end
	local span = WeaponMount.lookSpan(look, WeaponLooks.MOUNTS[kind])
	return WeaponWork.of(kind, span.min, span.max)
end

describe("WeaponFx", function()
	it("every signature belongs to a weapon effect that keeps its old look until the models are in", function()
		for id, sign in WeaponFx.list do
			local def = Cosmetics.get(id) :: any
			expect({ id, def and def.kind }).toEqual({ id, "weapon" })
			expect({ id, CosmeticStyles.before[id] ~= nil }).toEqual({ id, true })
			local names = WeaponFx.modelsOf(sign)
			local tails: { number } = sign.tails
			expect(#names <= WeaponFx.MAX_PIECES and #tails <= WeaponFx.MAX_TAILS).toBe(true)
			for _, i in tails do
				expect(i <= WeaponFx.fixedOf(sign)).toBe(true)
			end
			local loose = sign.loose
			if loose then
				-- all of them are down again before the round ends
				expect(loose.step * (loose.count - 1) + loose.life < sign.every).toBe(true)
			end
			for _, name in names do
				expect({ name, WeaponFx.models[name] ~= nil }).toEqual({ name, true })
			end
		end
		for id, old in CosmeticStyles.before do
			expect({ id, WeaponFx.get(id) ~= nil }).toEqual({ id, true })
			for _, style in { old, CosmeticStyles.get(id, "weapon") :: any } do
				for _, l in style.layers do
					expect(VfxTextures.idOf(l.texture) ~= nil).toBe(true) -- no layer waits for an upload
				end
			end
		end
	end)

	it("at most 25 particles live at a time, whatever the emitters roll", function()
		for id in WeaponFx.list do
			local alive = 0
			for _, l in (CosmeticStyles.get(id, "weapon") :: any).layers do
				alive += math.ceil(l.rate * l.life[2])
			end
			expect({ id, alive <= WeaponFx.MAX_ALIVE }).toEqual({ id, true })
		end
	end)

	it("an off-hand's marks fit in the same 25 particles", function()
		local count = 0
		for _, def in Cosmetics.list do
			local id = def.id
			local style = if def.kind == "weapon" then CosmeticStyles.get(id, "weapon") :: any else nil
			if style and style.marks then
				count += 1
				local alive = 0
				for _, l in style.layers do
					alive += math.ceil(l.rate * (if l.sign then 1 else 1 - WorkData.OFFHAND.share) * l.life[2])
				end
				local beats = 0
				for _, spot in WorkData.SPOTS do
					beats += spot[2]
				end
				for _, l in style.marks do
					alive += math.ceil(l.rate * beats * l.life[2])
				end
				expect({ id, alive <= WeaponFx.MAX_ALIVE }).toEqual({ id, true })
			end
		end
		expect(count).toBe(4)
	end)

	it("a bow's wings and sickles leave the hand free, one on each limb", function()
		local seat = WeaponWork.of("bow", { -0.8, -2.1, -0.15 }, { 0.3, 2.1, 0.15 })
		for _, id in { "weapon_holy", "weapon_gladiator" } do
			local sign = WeaponFx.get(id) :: any
			local sides = { [1] = 0, [-1] = 0 }
			for i = 1, if id == "weapon_holy" then 6 else 4 do
				local pose = WeaponFxMotion.pose(sign, seat, i, sign.still)
				if pose.size > WeaponFxMotion.GONE then
					expect({ id, i, math.abs(pose.at[2]) > 0.5 }).toEqual({ id, i, true })
					sides[if pose.at[2] > 0 then 1 else -1] += 1
				end
			end
			expect(sides[1] == sides[-1] and sides[1] > 0).toBe(true)
		end
	end)

	it("at most 15 glowing parts, the weapon's own copies among them", function()
		for id, sign in WeaponFx.list do
			local glow = (CosmeticStyles.get(id, "weapon") :: any).glow
			local neon = (if glow.material == "Neon" then 1 else 0) + (if glow.edge then 1 else 0)
			for _, name in WeaponFx.modelsOf(sign) do
				for _, part in WeaponFx.models[name].parts do
					neon += if part.material == "Neon" then 1 else 0
				end
			end
			expect({ id, neon <= WeaponFx.MAX_NEON }).toEqual({ id, true })
		end
	end)

	it("the gladiator's great blades never close into a ring", function()
		local sign = WeaponFx.get("weapon_gladiator") :: any
		local seat = seatOf("sword1h")
		for k = 0, 60 * sign.every do
			local a = WeaponFxMotion.pose(sign, seat, 1, k / 60)
			local b = WeaponFxMotion.pose(sign, seat, 2, k / 60)
			expect(far(a.at, b.at) > 0.3).toBe(true)
		end
	end)

	it("a trimmed ribbon ends where the weapon turned back", function()
		-- a blow along an arc after a wind-up the other way
		local points, ages = {}, {}
		for k = 0, 9 do
			local a = math.rad(if k < 6 then 60 - 15 * k else -15 + 12 * (k - 5))
			points[k + 1] = { 3 * math.cos(a), 3 * math.sin(a), if k < 6 then 0 else 0.2 * (k - 5) }
			ages[k + 1] = k / 60
		end
		local bows = WeaponFxMotion.arc(points, ages, 1, 9, true)
		expect(#bows).toBe(5)
		expect(bows[#bows].ub).toBe(1)
		expect(#WeaponFxMotion.arc(points, ages, 1, 9)).toBe(9)
	end)

	it("every weapon a player attacks with has its seat", function()
		for kind in AttackMotions.byWeapon do
			expect({ kind, WeaponFx.SEATS[kind] ~= nil }).toEqual({ kind, true })
		end
	end)

	it("the pieces keep square axes, stay by the weapon and never jump", function()
		local STEP = 1 / 60
		for id, sign in WeaponFx.list do
			for kind in WeaponFx.SEATS do
				local seat = seatOf(kind)
				local long = seat.to
				for i in WeaponFx.modelsOf(sign) do
					local last: WeaponFxMotion.Pose? = nil
					for k = 0, 60 * 9 do
						local pose = WeaponFxMotion.pose(sign, seat, i, k * STEP)
						local where = `{id} {kind} {i} {k}`
						local ok = math.abs(dot(pose.up, pose.up) - 1) < 1e-6
							and math.abs(dot(pose.face, pose.face) - 1) < 1e-6
							and math.abs(dot(pose.up, pose.face)) < 1e-6
							and pose.size > 0
							and pose.size < 1.6 * math.max(1, seat.size / 1.15)
							and far(pose.at, { 0, 0, 0 }) < long + (if i > WeaponFx.fixedOf(sign) then 5 else 2.4)
						-- a stub that grows back in its root may move while it is small
						if i > WeaponFx.fixedOf(sign) then
							last = nil -- (a loose one is born and gone in the air)
						end
						if last and pose.size > 0.35 and last.size > 0.35 then
							ok = ok
								and far(pose.at, last.at) < 0.25
								and math.abs(pose.size - last.size) < 0.25 * math.max(1, seat.size)
						end
						if not ok then
							expect(where).toBe("steady")
						end
						last = pose
					end
				end
			end
		end
	end)

	it("a swing is felt only over its threshold and lets go slowly", function()
		expect(WeaponFxMotion.swing(0, WeaponFx.SWING.from, 0.1)).toBe(0)
		local up = WeaponFxMotion.swing(0, WeaponFx.SWING.full, 1 / 60)
		expect(up > 0.2 and up < 1).toBe(true)
		expect(WeaponFxMotion.swing(1, 0, 1 / 60) > 0.9).toBe(true)
	end)

	it("the broadhead's shards stay within 0.3 studs of a bow's limbs", function()
		local sign = WeaponFx.get("weapon_thorn_head") :: any
		local seat = seatOf("bow")
		for i, limb in { 1, -1 } do
			for k = 0, 60 * 3 do
				local pose = WeaponFxMotion.pose(sign, seat, i, k / 60)
				local foot = sign.foot * pose.size
				local root = { pose.at[1] - pose.up[1] * foot, pose.at[2] - pose.up[2] * foot, pose.at[3] }
				expect(far(root, { seat.wide - seat.sag, limb * (if limb > 0 then seat.to else seat.low), 0 }) < 0.301).toBe(
					true
				)
			end
		end
	end)

	it("the wings fold to 15 degrees and beat open to 70", function()
		local sign = WeaponFx.get("weapon_holy") :: any
		local low, high = 1, 0
		for k = 0, 60 * sign.every do
			local spread = WeaponFxMotion.spread(sign, k / 60)
			low, high = math.min(low, spread), math.max(high, spread)
		end
		local last = #sign.open
		expect(sign.shut[last] + (sign.open[last] - sign.shut[last]) * low <= 15).toBe(true)
		expect(sign.shut[last] + (sign.open[last] - sign.shut[last]) * high >= 70).toBe(true)
	end)

	it("a swing's ribbon is round: few points of a circle give the circle back", function()
		local points, ages = {}, {}
		for k = 0, 5 do
			local a = math.rad(34 * k)
			points[k + 1] = { 3 * math.cos(a), 3 * math.sin(a), 1 }
			ages[k + 1] = k / 30
		end
		local bows = WeaponFxMotion.arc(points, ages, 1, 6)
		expect(#bows).toBe(5)
		for n, bow in bows do
			for j = 0, 10 do
				local u = j / 10
				local v = 1 - u
				local at = {}
				for x = 1, 3 do
					at[x] = bow.a[x] * v ^ 3
						+ (bow.a[x] + bow.da[x] * bow.reach) * 3 * u * v * v
						+ (bow.b[x] - bow.db[x] * bow.reach) * 3 * u * u * v
						+ bow.b[x] * u ^ 3
				end
				expect(math.abs(math.sqrt(at[1] ^ 2 + at[2] ^ 2) - 3) < 0.01).toBe(true)
			end
			if bows[n + 1] then
				expect(dot(bow.db, bows[n + 1].da) > 0.9999).toBe(true)
			end
		end
		expect(#WeaponFxMotion.arc({ { 0, 0, 0 } }, { 0 }, 1, 6)).toBe(0)
		expect(#WeaponFxMotion.arc({ { 0, 0, 0 }, { 0, 0, 0 } }, { 0, 0.1 }, 1, 6)).toBe(0)
	end)
end)

-- The game's own Util/CosmeticLook and Util/WeaponFxLook on Lune's instances, with `assets` in ReplicatedStorage.
local function game3d(storage: any): (any, any, { any })
	local tagged: { any } = {}
	local services: { [string]: any } = {
		ReplicatedStorage = storage,
		CollectionService = {
			AddTag = function(_, item: any)
				table.insert(tagged, item)
			end,
		},
	}
	local loaded: { [string]: any } = {
		["../Data/ClassKits"] = ClassKits,
		["../Data/CosmeticStyles"] = CosmeticStyles,
		["../Data/Cosmetics"] = Cosmetics,
		["../Data/VfxTextures"] = VfxTextures,
		["../Data/WeaponFx"] = WeaponFx,
		["../Data/WeaponLooks"] = WeaponLooks,
		["../Logic/WeaponFxMotion"] = WeaponFxMotion,
		["../Logic/WeaponMount"] = WeaponMount,
		["../Logic/WeaponWork"] = WeaponWork,
		["../Data/WeaponWork"] = WorkData,
	}
	local function load(name: string): any
		return luau.load(fs.readFile(`src/shared/Util/{name}.luau`), {
			debugName = name,
			environment = {
				game = {
					GetService = function(_, service: string): any
						return services[service]
					end,
				},
				require = function(path: string): any
					return loaded[path] or {}
				end,
				typeof = roblox.typeof or typeof,
				Instance = roblox.Instance,
				Enum = roblox.Enum,
				Vector3 = roblox.Vector3,
				Vector2 = roblox.Vector2,
				CFrame = roblox.CFrame,
				Color3 = roblox.Color3,
				ColorSequence = roblox.ColorSequence,
				NumberRange = roblox.NumberRange,
				NumberSequence = roblox.NumberSequence,
				NumberSequenceKeypoint = roblox.NumberSequenceKeypoint,
			},
		})()
	end
	-- (Lune's parts have no Position, so the frame cannot be read: every model here was imported straight)
	local markers = load("MarkerFrame")
	markers.read = function(model: any): (any, number)
		return model:FindFirstChild(model.Name .. ClassKits.MARKERS.ref).CFrame, 1
	end
	loaded["./MarkerFrame"] = markers
	loaded["./LookBuild"] = load("LookBuild")
	loaded["./WornLight"] = load("WornLight")
	loaded["./WeaponFxLook"] = load("WeaponFxLook")
	return load("CosmeticLook"), loaded["./WeaponFxLook"], tagged
end

-- A character with a sword of one mesh, as Util/WeaponBuild makes it.
local function armed(): (any, any)
	local model: any = roblox.Instance.new("Model")
	local weapon: any = roblox.Instance.new("MeshPart")
	weapon.Name = "VaelthornWeapon"
	weapon.Size = roblox.Vector3.new(0.5, 4, 0.2)
	weapon:SetAttribute("WeaponType", "sword1h")
	for name, y in { VaelthornGrip = -1.5, VaelthornTip = 2 } do
		local at: any = roblox.Instance.new("Attachment")
		at.Name = name
		-- the hand's axes at the palm: a sword points along the hand's -Z, its edge up (WeaponLooks.MOUNTS)
		local V = roblox.Vector3
		local hand = roblox.CFrame.fromMatrix(V.zero, V.new(0, 1, 0), V.new(0, 0, -1), V.new(-1, 0, 0)):Inverse()
		at.CFrame = roblox.CFrame.new(0, y, 0) * hand
		at.Parent = weapon
	end
	weapon.Parent = model
	return model, weapon
end

-- What tools/studio/import_weapon_fx.luau leaves for the effect `id`.
local function imported(folder: any, id: string)
	for _, name in WeaponFx.modelsOf(WeaponFx.get(id) :: any) do
		if folder:FindFirstChild(name) then
			continue
		end
		local model: any = roblox.Instance.new("Model")
		model.Name = name
		local M = ClassKits.MARKERS
		for suffix, at in { [M.ref] = { 0, 0, 0 }, [M.up] = { 0, 2, 0 }, [M.fwd] = { 0, 0, -2 } } do
			local mark: any = roblox.Instance.new("MeshPart")
			mark.Name = name .. suffix
			mark.Size = roblox.Vector3.new(1, 1, 1)
			mark.CFrame = roblox.CFrame.new(at[1], at[2], at[3])
			mark.Parent = model
		end
		for _, part in WeaponFx.models[name].parts do
			local mesh: any = roblox.Instance.new("MeshPart")
			mesh.Name = `{name}_{part.mesh}`
			mesh.Parent = model
		end
		model.Parent = folder
	end
end

local function storageWith(): (any, any)
	local storage: any = roblox.Instance.new("Folder")
	local assets: any = roblox.Instance.new("Folder")
	assets.Name = "Assets"
	assets.Parent = storage
	local folder: any = roblox.Instance.new("Folder")
	folder.Name = WeaponFx.FOLDER
	folder.Parent = assets
	return storage, folder
end

local function countOf(weapon: any, class: string): number
	local n = 0
	for _, item in weapon:GetDescendants() do
		n += if item.ClassName == class then 1 else 0
	end
	return n
end

local function neonOf(weapon: any): number
	local n = 0
	for _, item in weapon:GetDescendants() do
		if item:IsA("BasePart") and item.Material == roblox.Enum.Material.Neon then
			n += 1
		end
	end
	return n
end

describe("WeaponFx on a held weapon", function()
	-- (nothing imported, no folder of signatures at all, one mesh of a model lost by the import)
	local function old(id: string, storage: any)
		local CosmeticLook, WeaponFxLook, tagged = game3d(storage)
		local before = CosmeticStyles.before[id]
		expect({ id, WeaponFxLook.ready(id) }).toEqual({ id, false })
		expect(WeaponFxLook.styleOf(id) == before).toBe(true)
		local model, weapon = armed()
		CosmeticLook.applyWeapon(model, id)
		expect({ id, countOf(weapon, "ParticleEmitter") }).toEqual({ id, #before.layers })
		expect(countOf(weapon, "Trail")).toBe(0)
		local ribbons = 0 -- the mark for the client's one ribbon in a swing
		for _, item in tagged do
			ribbons += if item.ClassName == "Attachment" and item:GetAttribute("FxId") == id then 1 else 0
		end
		expect({ id, ribbons }).toEqual({ id, 1 })
		expect(countOf(weapon, "MeshPart")).toBe(1) -- the glow's copy, no pieces and no burning edge
		for _, item in tagged do
			expect(item:GetAttribute("FxPiece") == nil).toBe(true)
		end
		expect(#WeaponFxLook.build(id, "x")).toBe(0)
	end

	it("keeps the old look while its models are not in the place", function()
		for id in WeaponFx.list do
			old(id, roblox.Instance.new("Folder"))
			local storage, folder = storageWith()
			old(id, storage)
			imported(folder, id)
			local sign: any = WeaponFx.get(id)
			local name = WeaponFx.modelsOf(sign)[1]
			local lost = folder:FindFirstChild(name):FindFirstChild(`{name}_{WeaponFx.models[name].parts[1].mesh}`)
			lost:Destroy()
			old(id, storage)
		end
	end)

	it("with its models: every piece and at most 15 glowing parts", function()
		for id, sign in WeaponFx.list do
			local storage, folder = storageWith()
			imported(folder, id)
			local CosmeticLook, WeaponFxLook, tagged = game3d(storage)
			expect({ id, WeaponFxLook.ready(id) }).toEqual({ id, true })
			local model, weapon = armed()
			CosmeticLook.applyWeapon(model, id)
			local pieces = 0
			for _, item in tagged do
				pieces += if item:GetAttribute("FxPiece") then 1 else 0
			end
			expect({ id, pieces }).toEqual({ id, #WeaponFx.modelsOf(sign) })
			local neon = neonOf(weapon)
			expect({ id, neon > 0 and neon <= WeaponFx.MAX_NEON }).toEqual({ id, true })
			expect(countOf(weapon, "ParticleEmitter")).toBe(#(CosmeticStyles.get(id, "weapon") :: any).layers)
			expect(countOf(weapon, "Trail")).toBe(0) -- its ribbons are the client's
		end
	end)

	it("a rare weapon's ornament is neither measured nor lit", function()
		local CosmeticLook, WeaponFxLook = game3d(roblox.Instance.new("Folder"))
		local model, weapon = armed()
		local plain = WeaponFxLook.hold(weapon).seat
		local ornament: any = roblox.Instance.new("MeshPart")
		ornament.Name = "Ornament"
		ornament.Size = roblox.Vector3.new(3, 9, 3)
		ornament.Parent = weapon
		expect(WeaponFxLook.hold(weapon).seat).toEqual(plain)
		CosmeticLook.applyWeapon(model, "weapon_flame")
		expect(#ornament:GetChildren()).toBe(0)
		expect(neonOf(weapon)).toBe(1)
	end)

	it("a model's row gives the exact working part of the held weapon", function()
		local row: any = { model = "test_blade", length = 4, grip = 0.375 }
		row.work = { from = { 0, 0.8, 0 }, to = { 0, 2.2, 0 }, width = 0.24 }
		(WeaponLooks.assets :: any).test_blade = row
		local _, WeaponFxLook = game3d(roblox.Instance.new("Folder"))
		local _, weapon = armed()
		weapon:SetAttribute("WeaponModel", "test_blade")
		local seat = WeaponFxLook.hold(weapon).seat;
		(WeaponLooks.assets :: any).test_blade = nil
		expect(math.abs(seat.from - 0.8) < 1e-6 and math.abs(seat.to - 2.2) < 1e-6).toBe(true)
	end)

	it("an off-hand shares the effect: the same particles in all, one light, no pieces of its own", function()
		local function total(model: any): (number, number)
			local rate, lights = 0, 0
			for _, item in model:GetDescendants() do
				if item.ClassName == "ParticleEmitter" then
					rate += item.Rate
				elseif item.ClassName == "PointLight" then
					lights += 1
				end
			end
			return rate, lights
		end
		for id in WeaponFx.list do
			local storage, folder = storageWith()
			imported(folder, id)
			local CosmeticLook = game3d(storage)
			local alone, weapon = armed()
			CosmeticLook.applyWeapon(alone, id)
			local before = total(alone)
			local fitted = 0
			for _, item in weapon:GetDescendants() do
				-- the parts the particles are born on: over the fist, not past the tip
				if item.ClassName == "Part" and item:FindFirstChildOfClass("ParticleEmitter") then
					fitted += 1
					expect({ id, item.Size.Y > 1 and item.Size.Y < 3.2 }).toEqual({ id, true })
				end
			end
			expect({ id, fitted }).toEqual({ id, 1 })
			for _, kind in { "shield", "orb", "tome", "quiver" } do
				local model, main = armed()
				local second: any = roblox.Instance.new("MeshPart")
				second.Name = "VaelthornOffhand"
				second.Size = roblox.Vector3.new(0.4, 1.4, 1.2)
				second:SetAttribute("WeaponType", kind)
				local palm: any = roblox.Instance.new("Attachment")
				palm.Name = "VaelthornGrip"
				palm.Parent = second
				second.Parent = model
				CosmeticLook.applyWeapon(model, id)
				local rate, lights = total(model)
				expect({ id, kind, rate <= before + 1e-3 }).toEqual({ id, kind, true })
				expect(lights).toBe(1)
				expect({ id, kind, countOf(second, "MeshPart") }).toEqual({
					id,
					kind,
					if kind == "quiver" then 0 else 1,
				})
				expect({ id, kind, neonOf(main) + neonOf(second) <= WeaponFx.MAX_NEON }).toEqual({ id, kind, true })
			end
		end
	end)
end)
