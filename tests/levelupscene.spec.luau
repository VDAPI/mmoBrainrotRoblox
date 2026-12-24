--!strict
-- The level-up scenes (Logic/LevelUpScene, 2026-12-23): every cosmetic has a scene of its own, inside the budget of
-- docs/zespol/postac/DODATKI.md §2; nothing is left at the end; the figure is hidden only for a moment.

local CosmeticRules = require("../src/shared/Logic/CosmeticRules")
local Cosmetics = require("../src/shared/Data/Cosmetics")
local LevelUpScene = require("../src/shared/Logic/LevelUpScene")
local Test = require("./Test")
local VfxMeshes = require("../src/shared/Data/VfxMeshes")
local VfxTextures = require("../src/shared/Data/VfxTextures")

local describe, it, expect = Test.describe, Test.it, Test.expect

local HEX = "^#%x%x%x%x%x%x$"
local STEP = 1 / 60

local looks: { { id: string, look: CosmeticRules.LevelUpLook } } =
	{ { id = "nothing worn", look = CosmeticRules.levelUpStyle(nil) } }
for _, def in Cosmetics.list do
	if def.kind == "levelup" then
		table.insert(looks, { id = def.id, look = CosmeticRules.levelUpStyle(def) })
	end
end

local function finite(...: number): boolean
	for _, v in { ... } do
		if v ~= v or math.abs(v) > 200 then
			return false
		end
	end
	return true
end

describe("LevelUpScene", function()
	it("every level-up has a scene no other one plays", function()
		local by: { [string]: string } = {}
		for _, entry in looks do
			local style = entry.look.style
			if not LevelUpScene.has(style) then
				error(`{entry.id}: no scene {style}`)
			end
			if by[style] then
				error(`{entry.id} plays the scene of {by[style]}`)
			end
			by[style] = entry.id
		end
		expect(#looks).toBe(#LevelUpScene.STYLES)
	end)

	it("lasts 1.8-2.5 s with its climax inside, the light within the limits, known textures and meshes", function()
		for _, entry in looks do
			local s = LevelUpScene.build(entry.look, true)
			local fine = s.seconds >= 1.8 and s.seconds <= 2.5 and s.peak > 0.5 and s.peak < s.seconds - 0.5
			fine = fine
				and s.light.range <= LevelUpScene.LIGHT.range
				and s.light.brightness <= LevelUpScene.LIGHT.brightness
			if not fine then
				error(`{entry.id}: time or light`)
			end
			local used: { [string]: boolean } = {}
			for _, a in s.actors do
				if string.match(a.color, HEX) == nil or (a.color2 and string.match(a.color2, HEX) == nil) then
					error(`{entry.id}: colour`)
				end
				if a.texture then
					used[a.texture] = true
				end
				if a.mesh and not VfxMeshes.meshes[a.mesh] then
					error(`{entry.id}: mesh {a.mesh}`)
				end
				expect((a.kind == "band") == (a.node ~= nil)).toBe(true)
				expect((a.kind ~= "band") == (a.pose ~= nil)).toBe(true)
			end
			for _, b in s.bursts do
				used[b.texture] = true
				if b.at >= s.seconds then
					error(`{entry.id}: a burst after the end`)
				end
			end
			for key in used do
				-- until its upload a texture is drawn by its stand-in, so the game has something for every key
				if not VfxTextures.get(key) or not VfxTextures.idOf(key) then
					error(`{entry.id}: texture {key}`)
				end
			end
		end
	end)

	it("keeps the budget, whole and reduced", function()
		for _, entry in looks do
			local s = LevelUpScene.build(entry.look, true)
			for _, reduced in { false, true } do
				local budget: { [string]: number } = if reduced
					then LevelUpScene.BUDGET.reduced
					else LevelUpScene.BUDGET.full
				for name, n in LevelUpScene.cost(s, reduced) do
					if n > budget[name] then
						error(
							`{entry.id} ({if reduced then "reduced" else "full"}): {n} {name}, at most {budget[name]}`
						)
					end
				end
			end
		end
	end)

	it("the plain level-up leaves room for the glowing parts of a worn light or weapon (15 a player)", function()
		local s = LevelUpScene.build(CosmeticRules.levelUpStyle(nil), true)
		expect(LevelUpScene.cost(s, false).neon <= 10).toBe(true)
	end)

	it(
		"the wave of light on the ground (texture ring) is in at most three scenes; every scene leaves a mark of its own",
		function()
			local waves = 0
			for _, entry in looks do
				for _, reduced in { false, true } do
					local s = LevelUpScene.build(entry.look, true)
					local flat, ring = false, false
					for _, a in s.actors do
						if a.kind == "flat" and a.pose and not (reduced and a.extra) then
							flat = true
							ring = ring or a.texture == "ring"
						end
					end
					if not flat then
						error(`{entry.id}: nothing on the ground`)
					end
					waves += if ring and not reduced then 1 else 0
				end
			end
			expect(waves <= 3).toBe(true)
		end
	)

	it("a style without its pictures plays the effect of before, and its own scene once they are uploaded", function()
		for style, needs in LevelUpScene.NEEDS do
			expect(LevelUpScene.has(style)).toBe(true)
			local look = { style = style, color = "#D8E0F8", color2 = "#8A7AC8" }
			local ready = true
			for _, key in needs.pictures do
				local entry = VfxTextures.get(key)
				ready = ready and entry ~= nil and entry.id ~= ""
			end
			local s = LevelUpScene.build(look)
			expect(s.style).toBe(if ready then style else needs.before)
			expect(LevelUpScene.build(look, true).style).toBe(style)
			for i, a in s.actors do
				if a.pose then
					local _, _, _, _, _, _, _, _, _, seen = a.pose(s.seconds)
					if seen > 0.06 then
						error(`{style} actor {i} of before is cut off at the end`)
					end
				end
				if a.texture and not VfxTextures.idOf(a.texture) then
					error(`{style}: {a.texture} of before is not uploaded`)
				end
			end
		end
	end)

	it("every actor moves within the room of the view, starts and ends hidden, and is seen in between", function()
		for _, entry in looks do
			local s = LevelUpScene.build(entry.look, true)
			for i, a in s.actors do
				local most = 0
				local pose, node = a.pose, a.node
				local function sample(t: number): number
					local best = 0
					if pose then
						local x, y, z, p, w, r, sx, sy, sz, seen = pose(t)
						if not finite(x, y, z, p, w, r, sx, sy, sz, seen) or seen < 0 or seen > 1.001 then
							error(`{entry.id} actor {i} at {t}: a bad number`)
						end
						best = if math.max(sx, sy, sz) < 0.05 then 0 else seen
						if best > 0.2 and (math.abs(x) > 9 or y > 14.5 or y < -2.5) then
							error(`{entry.id} actor {i} at {t}: far away ({x}, {y})`)
						end
					elseif node then
						for u = 0, 1, 0.25 do
							local x, y, z, width, seen, wx, wy, wz = node(t, u)
							if not finite(x, y, z, width, seen, wx, wy, wz) or seen < 0 or seen > 1.001 then
								error(`{entry.id} band {i} at {t}: a bad number`)
							end
							best = math.max(best, if width < 0.02 then 0 else seen)
						end
					end
					return best
				end
				for t = 0, s.seconds, STEP do
					most = math.max(most, sample(t))
				end
				if most < (if a.texture == "glow" or a.texture == "dustRing" then 0.09 else 0.2) then
					error(`{entry.id} actor {i} ({a.kind}) never shows`)
				end
				if sample(s.seconds) > 0.06 then
					error(`{entry.id} actor {i} ({a.kind}) is cut off at the end ({sample(s.seconds)})`)
				end
			end
			for _, b in s.bursts do
				if b.at + b.life[2] > s.seconds + 0.35 then
					error(`{entry.id}: particles outlive the scene`)
				end
			end
		end
	end)

	it("nothing big stands before the figure for more than half a second", function()
		-- the figure from the camera: x within 1, y 0.5 to 6; a picture or a solid nearer than its back hides it
		for _, entry in looks do
			local s = LevelUpScene.build(entry.look, true)
			local hidden = 0
			for t = 0, s.seconds, STEP do
				local covered = false
				for _, a in s.actors do
					if a.pose and (a.kind == "image" or a.kind == "solid") then
						local x, y, z, _, _, _, sx, sy, _, seen = a.pose(t)
						if z > -0.2 and seen > 0.4 and math.abs(x) < 1.2 and y > 0.5 and y < 6 and sx * sy > 3 then
							covered = true
						end
					end
				end
				hidden += if covered then STEP else 0
			end
			if hidden > 0.5 then
				error(`{entry.id}: the figure is covered for {hidden} s`)
			end
		end
	end)
end)
