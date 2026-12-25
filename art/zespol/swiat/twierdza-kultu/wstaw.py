"""Wstawia Twierdzę Kultu do świata: cztery wpisy w Data/WorldModels i w tests/fixtures/preparedModels.luau.

    python3 art/zespol/swiat/twierdza-kultu/wstaw.py [--x -2360] [--z -2468] [--y 18] [--root .]

x, z: punkt początku modelu w studach świata (lądu `oldwood`), y: poziom dziedzińców nad poziomem lądu. Ponowne
uruchomienie podmienia poprzedni blok. Uruchamiać na gałęzi, na której jest już ląd `oldwood`."""
import argparse
import os
import re

A = argparse.ArgumentParser()
A.add_argument('--x', type=float, default=-2360)
A.add_argument('--z', type=float, default=-2468)
A.add_argument('--y', type=float, default=18)
A.add_argument('--root', default='.')
a = A.parse_args()
num = lambda v: ('%g' % v)

BLOCK = '''-- prepared: twierdza-kultu
-- 2026-12-25: the cult's fortress (duskwood_cultfortress, a party's ground): one art in four files at one origin, on the
-- axis of the way in at the courtyards' level; the gate (Blender -Y) south to the road (art/zespol/swiat/twierdza-kultu)
for _, part in { "gate", "yard", "ritual", "keep" } do
	local model = `world_cult_fortress_{part}_01`
	table.insert(PLACEMENTS, {
		id = `cult_fortress_{part}`,
		model = model,
		map = "duskwood",
		land = "oldwood",
		role = "landmark",
		world = { x = %s, z = %s },
		rot = 180,
		ground = { y = %s },
		pads = {},
		clear = if part == "gate" then 170 else nil,
		clears = if part == "gate"
			then { { 0, -100, 140 }, { 0, -20, 140 }, { 0, 70, 152 }, { 0, 150, 125 }, { 0, -200, 45 } }
			else nil,
		throughRoad = if part == "gate" then 1 else nil, -- the main road ends in the gate
		persistent = false,
		sites = { "cultFortress" },
	})
end
GEO.world_cult_fortress_gate_01 = require("@self/Models/world_cult_fortress_gate_01") :: any
GEO.world_cult_fortress_yard_01 = require("@self/Models/world_cult_fortress_yard_01") :: any
GEO.world_cult_fortress_ritual_01 = require("@self/Models/world_cult_fortress_ritual_01") :: any
GEO.world_cult_fortress_keep_01 = require("@self/Models/world_cult_fortress_keep_01") :: any
-- (end twierdza-kultu)

''' % (num(a.x), num(a.z), num(a.y))

FIX = '''-- prepared: twierdza-kultu
PREPARED.cult_fortress_gate = {} -- four files of one art at one origin (tests/world_cult_fortress.spec)
PREPARED.cult_fortress_yard = {}
PREPARED.cult_fortress_ritual = {}
PREPARED.cult_fortress_keep = {}
-- (end twierdza-kultu)

'''


def put(path, block, before):
    p = os.path.join(a.root, path)
    s = open(p).read()
    s = re.sub(r'-- prepared: twierdza-kultu\n.*?-- \(end twierdza-kultu\)\n\n', '', s, flags=re.S)
    assert s.count(before) == 1, path
    open(p, 'w').write(s.replace(before, block + before))
    print('OK', path)


put('src/shared/Data/WorldModels/init.luau', BLOCK, "-- 2026-12-24: the seats' props (swiat.ozdoby-siedzib)")
put('tests/fixtures/preparedModels.luau', FIX, 'return PREPARED\n')
