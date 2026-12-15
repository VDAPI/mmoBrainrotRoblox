--!strict
-- Grimrok, Goblin Warchief (DESIGN §16), the first boss and the school of bosses (lochy-R01). The data drives the fight
-- (Data/Bosses, BossTuning): phase 1 only the sweep (cone at the tank) and the leap on a random player (with its shock
-- ring); phase 2 (70 %) a shield wave of goblin scouts (4 solo, 8 from two) while he throws fans
-- of axes from the centre, then the ground splitter, the bombs and the axes at a kiting fighter; phase 3 (35 %) the
-- same wave again, the chieftain's boulder (stand together in the golden circle), the whirlwind with its axes and
-- +25 % speed. A fighter who never beat him gets a short hint under the boss bar at each first threat. The red war
-- paint of phase 3 is in Data/MonsterLooks (phases), applied by clients when the Phase attribute changes (S24).

local Grimrok = {}

return Grimrok
