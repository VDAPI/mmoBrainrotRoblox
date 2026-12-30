--!strict
-- The cameras, figures and packs of the map scenes of /film (Data/FilmScenes) as numbers for tools/maps/filmview.py:
--   lune run tools/maps/filmcams.luau cams.json
local fs = require("@lune/fs")
local serde = require("@lune/serde")
local F = require("../../src/shared/Data/FilmScenes")
local S = require("../../src/shared/Logic/FilmStage")
local P = require("../../src/shared/Logic/FilmPath")
local M = require("../../src/shared/Logic/MapTerrain")
local out = {}
for _, sc in F.list do
	if sc.map then
		local figs = {}
		for _, f in S.figures(sc) do
			if #f.path > 0 then
				local p = S.at(f, 0, S.turns(sc, f))
				table.insert(figs, { p.x, p.z, f.hero and 1 or 0 })
			end
		end
		local tk = {}
		for _, t in sc.takes do
			local h = sc.heroes[1]
			local ks = {}
			for i = 0, 8 do
				local u = i / 8
				local tt = (t.from or 0) + u * t.seconds
				local e = P.ease(t.ease, u)
				local p = S.at(h, tt)
				local g = (M.height(sc.map, p.x, p.z) or 0) + 3
				local c, l
				local cam = t.camera
				if cam.pos then
					c = P.sample(cam.pos, e)
					l = P.sample(cam.look, e)
					local gy = M.height(sc.map, l.x, l.z) or 0
					c = { x = c.x, y = c.y + gy, z = c.z }
					l = { x = l.x, y = l.y + gy, z = l.z }
				elseif cam.follow then
					c, l = P.follow(cam.follow, { x = p.x, y = g, z = p.z }, { x = p.dx, y = 0, z = p.dz }, e)
				else
					c, l = P.orbit(cam.orbit, { x = p.x, y = g, z = p.z }, { x = p.dx, y = 0, z = p.dz }, e)
				end
				local clear = 99
				for k = 0, 10 do
					local q = k / 10 * 0.9
					local x, z = c.x + (p.x - c.x) * q, c.z + (p.z - c.z) * q
					local y = c.y + (g + 0 - c.y) * q
					clear = math.min(clear, y - (M.height(sc.map, x, z) or 0))
				end
				table.insert(
					ks,
					{ c.x, c.y - (M.height(sc.map, c.x, c.z) or 0), c.z, l.x, l.z, p.x, p.z, clear, c.y, l.y, P.blend(
						t.fov,
						e,
						60
					), g }
				)
			end
			table.insert(tk, ks)
		end
		local pk = {}
		for _, q in sc.packs or {} do
			table.insert(pk, { q.at[1], q.at[2], q.spread })
		end
		table.insert(out, { n = sc.n, map = sc.map, figs = figs, takes = tk, packs = pk, stand = sc.stand })
	end
end
fs.writeFile(require("@lune/process").args[1] or "cams.json", serde.encode("json", out))
