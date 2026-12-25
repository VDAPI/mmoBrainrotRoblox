"""Wstawia Cytadelę Lawy do świata: cztery wpisy w Data/WorldModels i w tests/fixtures/preparedModels.luau.

    python3 art/zespol/swiat/cytadela-lawy/wstaw.py [--x 3560] [--z -2470] [--y 24] [--root .]

x, z: punkt początku modelu w studach świata (ląd `emberlands`), y: poziom dziedzińców nad poziomem lądu. Ponowne
uruchomienie podmienia poprzedni blok. Uruchamiać na gałęzi, na której jest już ląd `emberlands`."""
import argparse
import os
import re

A = argparse.ArgumentParser()
A.add_argument('--x', type=float, default=3560)
A.add_argument('--z', type=float, default=-2470)
A.add_argument('--y', type=float, default=24)
A.add_argument('--root', default='.')
a = A.parse_args()
num = lambda v: ('%g' % v)

BLOCK = '''-- prepared: cytadela-lawy
-- 2026-12-25: the Lava Citadel (ashen_lavacitadel, a party's ground): one art in four files at one origin, on the
-- axis of the way in at the courtyards' level; the gate (Blender -Y) south to the road (art/zespol/swiat/cytadela-lawy)
for _, part in { "gate", "yard", "forge", "keep" } do
	local model = `world_lava_citadel_{part}_01`
	table.insert(PLACEMENTS, {
		id = `lava_citadel_{part}`,
		model = model,
		map = "ashen",
		land = "emberlands",
		role = "landmark",
		world = { x = %s, z = %s },
		rot = 180,
		ground = { y = %s },
		-- the ground inside the Elite's terrace, 7 up (the Elite's place: party.elite.floor of the ground = the level + 7)
		pads = if part == "keep" then { { x = 0, y = 129, rIn = 25, rOut = 29, h = 6.8, material = "Basalt" } } else {},
		clear = if part == "gate" then 170 else nil,
		clears = if part == "gate"
			then { { 0, -100, 140 }, { 0, -20, 140 }, { 0, 70, 152 }, { 0, 150, 125 }, { 0, -200, 45 } }
			else nil,
		throughRoad = if part == "gate" then 1 else nil, -- the main road ends in the gate
		persistent = false,
		sites = { "lavaCitadel" },
	})
end
GEO.world_lava_citadel_gate_01 = require("@self/Models/world_lava_citadel_gate_01") :: any
GEO.world_lava_citadel_yard_01 = require("@self/Models/world_lava_citadel_yard_01") :: any
GEO.world_lava_citadel_forge_01 = require("@self/Models/world_lava_citadel_forge_01") :: any
GEO.world_lava_citadel_keep_01 = require("@self/Models/world_lava_citadel_keep_01") :: any
-- (end cytadela-lawy)

''' % (num(a.x), num(a.z), num(a.y))

FIX = '''-- prepared: cytadela-lawy
PREPARED.lava_citadel_gate = {} -- four files of one art at one origin (tests/world_lava_citadel.spec)
PREPARED.lava_citadel_yard = {}
PREPARED.lava_citadel_forge = {}
PREPARED.lava_citadel_keep = {}
-- (end cytadela-lawy)

'''


def put(path, block, before):
    p = os.path.join(a.root, path)
    s = open(p).read()
    s = re.sub(r'-- prepared: cytadela-lawy\n.*?-- \(end cytadela-lawy\)\n\n', '', s, flags=re.S)
    assert s.count(before) == 1, path
    open(p, 'w').write(s.replace(before, block + before))
    print('OK', path)


put('src/shared/Data/WorldModels/init.luau', BLOCK, "-- 2026-12-24: the seats' props (swiat.ozdoby-siedzib)")
put('tests/fixtures/preparedModels.luau', FIX, 'return PREPARED\n')
