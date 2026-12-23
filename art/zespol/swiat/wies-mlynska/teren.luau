-- Teren Doliny Młyńskiej do renderów (build.py --teren): lune run teren.luau /tmp/teren.json
local LT = require("../../../../src/shared/Logic/LandTerrain")
local LG = require("../../../../src/shared/Logic/LandGen")
local MF = require("../../../../src/shared/Logic/ModelFrame")
local fs = require("@lune/fs")
local serde = require("@lune/serde")
local L = LT.get("millvale")
local place = { x = -160, z = -258, y = 3.9, rot = 45 }
local function grid(x0, x1, y0, y1, st)
  local rows = {}
  for y = y0, y1, st do for x = x0, x1, st do
    local mx, mz = MF.point(place, x, y)
    local w = L.water(mx, mz)
    local function r(v) return math.floor(v * 100 + 0.5) / 100 end
    table.insert(rows, r(L.height(mx, mz) - 3.9)); table.insert(rows, if w then r(w - 3.9) else 99); table.insert(rows, r(math.min(L.T.roadDistance(mx, mz), 90)))
  end end
  return { x0 = x0, x1 = x1, y0 = y0, y1 = y1, st = st, d = rows }
end
local trees = {}
local g = LG.get("millvale")
for _, t in g.trees do local x, y = MF.toLocal(place, t.x, t.z); table.insert(trees, { x, y }) end
fs.writeFile(require("@lune/process").args[1], serde.encode("json", { near = grid(-130, 130, -130, 150, 2), far = grid(-560, 560, -560, 560, 10), trees = trees }))
