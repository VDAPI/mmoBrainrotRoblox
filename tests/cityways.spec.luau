--!strict
-- The owner's reports of 2026-12-27: Katedralna broke off in grass before the cathedral, the road round the arena was
-- scraps, and the Huntmaster's hides stood on the way north off the Rynek.

local T = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownFurniture = require("../src/shared/Logic/TownFurniture")
local TownGeom = require("../src/shared/Logic/TownGeom")
local TownModels = require("../src/shared/Logic/TownModels")
local TownTerrain = require("../src/shared/Logic/TownTerrain")
local city = require("../src/shared/Data/Town/city")

local HARD = { Pavement = true, Cobblestone = true, Ground = true }

local function material(x: number, z: number): string
	return TownTerrain.materialAt(x, z, TownTerrain.heightAt(x, z), 0)
end

T.describe("the city's ways", function()
	T.it("takes Katedralna from Zamkowa to the quay without a break", function()
		local way = { { -182, -50 }, { -182, -80 }, { -66, -80 }, { -58, -78 } }
		for i = 1, #way - 1 do
			local a, b = way[i], way[i + 1]
			local steps = math.ceil(math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2) / 2)
			for k = 0, steps do
				local x, z = a[1] + (b[1] - a[1]) * k / steps, a[2] + (b[2] - a[2]) * k / steps
				T.expect({ x, z, HARD[material(x, z)] == true }).toEqual({ x, z, true })
			end
		end
	end)

	T.it("runs an even road all the way round the arena", function()
		local arena = city.arena
		for degrees = 0, 355, 5 do
			local dx, dz = math.cos(math.rad(degrees)), math.sin(math.rad(degrees))
			-- the outline of the building is an octagon: 72 to its sides, 104 as |x| + |z| at its cut corners
			local wall = math.min(72 / math.max(math.abs(dx), math.abs(dz)), 104 / (math.abs(dx) + math.abs(dz)))
			for out = 0, 6, 2 do
				local x, z = arena.x + dx * (wall + out), arena.z + dz * (wall + out)
				T.expect({ degrees, out, HARD[material(x, z)] == true }).toEqual({ degrees, out, true })
			end
		end
	end)

	T.it("lets no model, NPC or street furniture stand on a street or a walk", function()
		local ways: { { pts: { { number } }, half: number } } = {}
		for _, street in city.streets do
			table.insert(ways, { pts = street.pts, half = street.w / 2 })
		end
		for _, paving: any in city.paving do
			if paving.pts and paving.mat == "Pavement" then
				table.insert(ways, { pts = paving.pts, half = paving.w / 2 })
			end
		end
		local function onWay(x: number, z: number): boolean
			for _, way in ways do
				if TownGeom.lineDist(way.pts :: any, x, z) < way.half - 2.2 then
					return true
				end
			end
			return false
		end
		local function free(what: string, x: number, z: number)
			if onWay(x, z) then
				T.expect({ what, x, z }).toEqual({ what, "off the ways" })
			end
		end
		for _, model in Town.models do
			local geo = Town.geo(model.model)
			if not geo or model.id == "pomnik" then -- the monument is where the Rynek's walks meet
				continue
			end
			for _, box: any in geo.collide do
				if not box.x then
					continue
				end
				for i = 0, 2 do
					for j = 0, 2 do
						local x, z = TownModels.point(model, {
							box.x[1] + (box.x[2] - box.x[1]) * i / 2,
							box.y[1] + (box.y[2] - box.y[1]) * j / 2,
						})
						local ground = TownTerrain.heightAt(x, z)
						if model.y + box.z[2] > ground + 1 and model.y + box.z[1] < ground + 5 then
							free(model.id, x, z)
						end
					end
				end
			end
		end
		for id, spot in Town.allNpcSpots() do
			free(id, spot.x, spot.z)
		end
		for _, piece in Town.city.furniture or {} do
			for _, s in TownFurniture.samples(piece.kind, piece.x, piece.z, piece.rot) do
				free(piece.id, s[1], s[2])
			end
		end
	end)
end)
