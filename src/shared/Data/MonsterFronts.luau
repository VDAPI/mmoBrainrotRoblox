--!strict
-- 2026-12-26 (owner: the Elite rabbit hits with its rump): the seven monsters whose boned models were swapped in by
-- tools/studio/swap_rigs_2026_12_23.luau. That script never looked which way an import was turned, while Studio turns
-- every FBX of ours half round (the later scripts, import_*.luau, met 180 degrees each time and undid it). Per model a
-- bone of its front and one of its back; server/World/MonsterFronts reads them and turns a model that stands backward.
-- Pure: tests/monsterassets.spec checks the pairs against tools/anim/rigs/<model>_v2.json (front -Z).

export type Pair = { front: string, back: string }

local MonsterFronts: { [string]: Pair } = {
	lynx = { front = "Head", back = "HL_Paw" }, -- (the snow leopard wears it too)
	rabbit = { front = "Head", back = "Tail1" },
	swampToad = { front = "Head", back = "Pelvis" },
	basilisk = { front = "Head", back = "Tail6" },
	salamander = { front = "Head", back = "Flame" },
	bogSerpent = { front = "Coil_4", back = "Coil_9" },
	rotEnt = { front = "RootF1_2", back = "RootB_2" },
}

return MonsterFronts
