#!/usr/bin/env python3
"""The rooms of the caves modelled in Blender (docs/zespol, area "jaskinie"): from the art to the game.

    python3 tools/kit/cave_models.py [--only rocks,moss] [--no-glb]

Reads art/zespol/jaskinie/<area>/*.glb, place.json (the placements), light.json (the light and the ground colours) and
writes
  * art/zespol/jaskinie/do_importu/cave_pack_<theme>_01.glb: every model of a theme in ONE file for Import 3D; each mesh
    is its own node under its own name `<model>_<part>__<Material>` where Blender left it, plus the marker cube
    `<pack>__ref` (tools/studio/sort_imports.luau moves the import to ReplicatedStorage.Assets.Kit.cave by it),
  * src/shared/Data/CaveModels/Models/<theme>.luau: the centre and size of every mesh, its colour, material and
    transparency, the invisible collision boxes and the flames of every model (Blender units and axes),
  * src/shared/Data/CaveModels/Maps/<map>.luau: the placements, the generator's Builds they stand for, light, colours.

Then run `stylua` over the data (scripts/check.sh checks it). A new cave: art in its folder, a row in PACKS (its models),
a row in MAPS (its map, the Builds it replaces) and in SOLID; then `require` both files in Data/CaveModels/init.luau.

Axes: a model is Blender's (x right, y back, z up, the front to -Y). A placement is the game's: `p` map studs, `rot` as
CFrame.Angles(0, rot, 0) of the point (x, z, -y), as tools/maps/caveview.py and cavespots.py draw it; `s` along Blender's
x, y, z. Logic/CaveModels turns both into the map.
"""
import argparse, glob, json, math, os, re, sys

import bpy
import bmesh  # after bpy, which brings it
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'art/zespol/miasto/okna'))
from odwroc import closed  # noqa: E402
from sprawdz_belki import judge, pieces  # noqa: E402
ART = os.path.join(ROOT, 'art/zespol/jaskinie')
OUT = os.path.join(ART, 'do_importu')
DATA = os.path.join(ROOT, 'src/shared/Data/CaveModels')

# theme -> the art's folder (its cave_*.glb files)
PACKS = {
    'rocks': 'skaly',
    'forge': 'kuznia',
    'smugglers': 'kryjowka',
    'grotto': 'grota',
    'warren': 'kopiec',
    'moss': 'mchy',
    'lair': 'leze',
    'den': 'nora',
    'barrow': 'kurhan',
    'crypt': 'krypta',
    'heart': 'serce',
    'hold': 'twierdza',
    'mine': 'kopalnia',
}

# map -> the art's folder with place.json and light.json, the pack of its own models, and the dressing's Builds
# (Logic/CaveDress) the models stand for; a name ending in * is a prefix (the art's WPISY.md, "Co zastepuje")
MAPS = {
    # R03 (Ashen Wastes). Left standing: the exit's portal, the gate of the deep, the bridges, all of the engine's lava, the
    # ore veins and the captives' posts of the story
    'ashen_cave': ('kuznia', 'forge', [
        'GateKings', 'DwarfPacks', 'Runes_*', 'GreatCrucible', 'ForgeBay_*', 'ChiselledKings', 'BasaltColumns_*',
        'GulletLake', 'RoomTorch_*', 'SmelterCrucible', 'IngotMoulds', 'SmelterProps_*', 'SmelterChimney', 'GolemFrame_*',
        'FoundryCrane', 'CastingPit', 'Armoury_*', 'TornBanners', 'ArmouryLantern_*', 'ForgeHeart', 'FirstSmithAnvil',
        'MetalBowl', 'HeartKings', 'ChainedKings', 'FireBaskets', 'HelmetOffering', 'LavaFace_*']),
    'meadows_hideout': ('kryjowka', 'smugglers', [
        'SmugglersDoorway', 'RoomTorch_5', 'Lookout', 'LookoutLantern', 'Jetty', 'Contraband_*', 'Sinkhole', 'CouncilTable', 'BoarStakes', 'LookoutRail',
        'CouncilLantern', 'ChiefLoot_*', 'ChiefChandelier', 'BoarPen', 'PenLantern']),
    # R04 (Frost Peaks). Left standing: the ore veins; the haunches on the hooks go with KingDen_1
    'frostpeak_grotto': ('grota', 'grotto', [
        'Icefall_*', 'YetiIceHole', 'HarpyChimney', 'HarpyNests', 'MountainThrone', 'MammothWindow', 'KingDen_*',
        'WolfBurrows', 'TrappersCamp', 'IcicleFangs', 'SnowTracks', 'RoomTorch_*']),
    'meadows_burrow': ('kopiec', 'warren', [
        'JunkDoorway', 'JunkGate', 'JunkShack_*', 'VillageCauldron', 'VillageLadders', 'Diggings', 'DiggingsWebs', 'ChiefShaft',
        'ChoppingStump', 'ScrapThrone', 'SpiderPit', 'RoomTorch_5']),
    'meadows_cave': ('mchy', 'moss', [
        'GrottoShore', 'GrottoFire', 'GoblinTent_*', 'BarracksDrum', 'BannerAvenue', 'BearDen', 'Barracks_*', 'QueenWeb',
        'QueenAltar', 'QueenThreads', 'SpiderHall', 'GoblinBarricade', 'ShamanShrine', 'ShrineMarks', 'MossGlow_*',
        'TunnelMarks', 'MossWarningTotem', 'MossEntrance', 'GoblinMaw']),
    # R03 (Ashen Wastes). Left standing: the lava with its lights, the vents, the ore veins
    'ashen_lair': ('leze', 'lair', [
        'QueenNest', 'QueenTreasure', 'WyvernNests', 'ClawPillar_*', 'RoomTorch_*', 'WyvernSkeleton', 'ScorpionBurrows',
        'SandFall', 'CultHarnesses', 'Crack_*', 'Larder_*', 'ImpNest_*', 'SootPrints', 'ScorchedMaw', 'CrackedEgg', 'BlownSand',
        'WyvernRibs']),
    # R02 (Duskwood). Left standing: the crypt's boss lintel, the ore veins
    'duskwood_den': ('nora', 'den', [
        'RootArch', 'Roots_*', 'HuntersBivouac', 'FeedingPit', 'GreatDen', 'DenBed_*', 'FallenTrunk', 'MoonChamber', 'MoonTrophies',
        'WetDen']),
    'duskwood_barrow': ('kurhan', 'barrow', [
        'Dolmen', 'FreshOffering', 'RiteCircle', 'Menhir_*', 'CultRobes', 'BurialNiches', 'Coffin_*', 'GhoulHoles',
        'BarrowAltar', 'GhoulDen', 'FloodedCrypt', 'RoomTorch_*']),
    'duskwood_cave': ('krypta', 'crypt', [
        'CryptGate', 'CryptMourners', 'HallPillar_*', 'PillarTorch_*', 'AisleSarcophagus_*', 'FamilyCandles',
        'EmptyNiche', 'DeadBier_*', 'GuardBanner', 'BarracksTorch', 'SoulWell', 'WellChains', 'SkullPyramid_*',
        'BoneChandelier', 'SpecterGallery', 'NobleStatue_*', 'GreenBasket_*', 'NecroProp_*', 'SummoningRunes',
        'SealKnights', 'CandlePath', 'MorvaneSeal', 'RoomTorch_*']),
    # R04 (Frost Peaks). Left standing: the shards round the exit, the ore veins, Ilvar's bare footprints, the boss gate
    'frostpeak_cave': ('serce', 'heart', [
        'CrevasseThreshold', 'ColossalCrystal_*', 'GuardianBirth_*', 'DragonEggs_*', 'EggShells', 'IceOrgan', 'Icefall_*',
        'WyrmTraces', 'RoomTorch_*', 'IceHoard_*', 'DragonSkeleton', 'DragonSkull', 'YoungNest_*', 'VaelgrathTraces',
        'ClawGate', 'ColdBaskets', 'HeartVeins_*', 'IceShards']),
    # R04 (Frost Peaks). Left standing: the ore veins
    'frostpeak_hold': ('twierdza', 'hold', [
        'FrozenPortcullis', 'GuardNiches', 'GateGlacier', 'BlueTorch_*', 'GiantsFire', 'GiantsSeat', 'BreachGlacier',
        'CourtyardArcades', 'FrostFlower', 'FrozenWell', 'ElementalCrystals_*', 'IceAltar', 'ChapelWindow_*',
        'ChapelProps_*', 'Barracks_*', 'BarracksBreach', 'GiantFootprints', 'CommanderChair', 'WallOfTheFallen_*',
        'FrozenFeast', 'BlueBasket_*']),
    # R03 (Ashen Wastes). Left standing: the exit's frame (Adit), the ore veins, the memorial and the crates of cold iron
    'ashen_mine': ('kopalnia', 'mine', [
        'OrcBarricade', 'HyenaStake_*', 'Rails_*', 'LiftHeadframe', 'LiftHall_*', 'OrcBanners', 'PumpWheel', 'OrcTents',
        'CampFire', 'ChiefThrone', 'MithrilVein', 'VultureShaft', 'Breakthrough', 'HyenaKennel_*', 'RoomTorch_5']),
}

# Collision: theme -> (parts that hold the player, models without any, how many boxes a model may take). `low` keeps
# only what stands under that height (the galleries: their posts and stairs, the decks are decoration).
SOLID = {
    'forge': (r'dark|stone|iron|steel|wood|brass|bowl',
              r'vault|crucible|heartcore|bridge|bigchain|swag|seal|runs|road|castfloor|paving|hammers|spill', 6),
    'rocks': (r'skala', r'rubble|hang', 4),
    'smugglers': (r'bal|deska2?|siano', r'bridge|hub|garland|hang|moon|chandelier|ledger|floor|runner|rug', 8),
    'grotto': (r'ice|ice_d|rock|rock_d|wood',
               r'icicles|floe|ground|bankdrift|shards|tracks|bones|furbed|rift|shaft', 6),
    'warren': (r'belki|deski\w*|beczka|metal|ziemia\w*|kamien2|kolo|ruda|drewno|osmol',
               r'rope_bridge|hang_rail|high_rail|roots_|web_|cocoons|cage|boards|track|bones|eggs|mushrooms|frost_chest|bridge_post', 8),
    'moss': (r'rock\w*|stem|bark\w*|stake|hide\w*|drum|bone',
             r'wall|curtain|stars|carpet|cocoons|web|lair|amulet|lantern|bowls', 8),
    'lair': (r'bas\w*|crust|bone\w*|char\w*|plank|iron|burnt|shield',
             r'causeway|gate|hang|fissure|backdrop|litter|ribs|nest|roost|sandfall|scales|shaft|sky|slag|wing', 6),
    'den': (r'rock\w*|moon|bark\w*|plank|canvas|stem',
            r'vault_|wolf|beam|litter|floorroots|ferns|wallroots|antlers|bed|comblet|beast|pawprints', 8),
    'barrow': (r'stone\w*|king\w*|wood\w*|clay|bronze|iron|earth',
               r'floor|drape|charms|roots|rootwall|rib_|ribs_|bowl|reeds', 8),
    'crypt': (r'stone|dark|pale|wood|bone|iron',
              r'rib_|arcade|chandelier|banner|oculus|floorstrip|roundel|candles|brazier|spearhead', 8),
    'heart': (r'deep|mid|navy|light|violet|bone2?|wood|stone|gold|scale',
              r'heart_heart|beam|slit|spine|ribs_02|druse|icicles|ledge|shedskin|floes|crack|prints|spill|lantern|wing|scales|vault|digger|icehoard|icearms', 6),
    'hold': (r'slate|trim|dark|ice\d|deep|wood|timber|iron|steel|silver',
             r'flower|roots|truss_|brow|gapwall|hang|hoar|standards|pennant|crest|rosette|oathring|floe|lane|steps|snowfield|causeway|seam|torch', 6),
    'mine': (r'wood|old|ore|iron|rust|steel|dark', r'adit|airshaft|pipes|shaftlight|track|turntable|vein', 3),
}
LOW = {'smugglers': (r'gallery', 10.0), 'den': (r'nest', 7.0)}
# Boxes by hand: only the beast's skull is solid (it lies askew: three steps), not its ribs and tusks
BOXES = {
    # the goblins' house of the Mossy Grotto: the great trunk, the small one, the firewood
    'cave_moss_home_01': [(-9.5, -9, -1, 10.5, 9.5, 14), (-24, -6.5, -1, -14, 3.5, 13), (15.5, -8, -1, 21.5, -2, 3)],
    # the way out: the roots with their boulders at both sides (27 wide between them); the guard post: the blockhouse, the palisade in steps
    'cave_moss_mouth_01': [(-36, -6, -1, -13.6, 9, 14), (14, -4, -1, 36, 9, 14), (22, -8.5, -1, 29.5, -4, 14)],
    'cave_moss_watch_01': [(-18, -5, -1, -2, 7, 14), (-2, 2, -1, 14, 7.5, 12), (14, -1.5, -1, 23.5, 5, 12), (23.5, -5, -1, 30.5, 1.5, 12)],
    # the Crypt: the two wall piers of a rib (the arch over them is out of reach)
    'cave_crypt_rib_02': [(-44.8, -2.8, -1, -39.4, 2.8, 14), (39.4, -2.8, -1, 44.8, 2.8, 14)],
    # the king's shrine: its dais and the block with the shafts; the founder: the upper step, the tomb, four piers
    'cave_crypt_kingbay_01': [(-17.2, -5.9, -1, 17.2, 13, 2.6), (-18.6, -4.6, -1, 18.6, 13, 14)],
    'cave_crypt_canopy_01': [(-12.8, -9.4, -1, 12.8, 10.7, 2), (-8, -4, -1, 8, 4, 9)]
    + [(x - 1.9, y - 1.9, -1, x + 1.9, y + 1.9, 14) for x in (-10.8, 10.8) for y in (-7.4, 7.4)],
    # half a side of the Hall of Columns: the wall, three piers, the plinths of two guards; the antechamber's three piers
    'cave_crypt_aisle_01': [(-20, 9, -1, 20, 13, 14)] + [(x - 4, -4, -1, x + 4, 4, 16) for x in (-31, 0, 31)]
    + [(x - 7.5, -6.2, -1, x + 7.5, 6.2, 14) for x in (-15.5, 15.5)],
    'cave_crypt_aisle_02': [(-20, 9, -1, 20, 13, 14)] + [(x - 4, -4, -1, x + 4, 4, 16) for x in (-31, 0, 31)]
    + [(x - 7.5, -6.2, -1, x + 7.5, 6.2, 14) for x in (-15.5, 15.5)],
    'cave_crypt_columns_01': [(x - 4, -4, -1, x + 4, 4, 16) for x in (-35, 0, 35)],
    # the skull on its step (seen from the front, its back in the rock); the armoury: its wall, the racks, the leaning shields
    'cave_crypt_crownskull_01': [(-10.5, -6.5, -1, 10.5, 8, 14), (-21, -4, -1, -10.5, 8, 14), (10.5, -4, -1, 21, 8, 14)],
    # the group at the Well of Souls: the steps with the faces, the tomb, the two mourners
    'cave_crypt_soulshrine_01': [(-24, 7, -1, 24, 16, 14), (-12.5, -6.5, -1, 12.5, 7, 9)]
    + [(x - 5.6, -14, -1, x + 5.6, -2, 14) for x in (-34, 34)],
    # the archive's wall and the scribe's stand; the leaves of the great door
    'cave_crypt_archive_01': [(-21.5, -4.9, -1, 21.5, 0.6, 14), (-4.3, -8.4, -1, 4.3, -4.9, 7)],
    'cave_crypt_greatdoor_01': [(-10.6, 0.4, -1, 10.6, 2, 14)],
    'cave_crypt_armory_01': [(-21.5, -2.2, -1, 21.5, 3, 14), (-20.5, -4.4, -1, -4.6, -2.2, 9), (4.6, -4.4, -1, 20.5, -2.2, 9)],
    # the goblins' court: its rows of benches in steps along the arc
    'cave_warren_court_stand_01': [(-7, -8.4, -1, 7, 3, 9)]
    + [(min(k * a, k * b), y, -1, max(k * a, k * b), y + 11, 9) for k in (-1, 1) for a, b, y in ((7, 13, -9), (13, 18.8, -10.2))],
    # the Smugglers' Hideout: the quay, its jetty and the crane's staging are walked on (0.95 over the floor); the goods on
    # them, the lantern and mooring posts
    'cave_smugglers_dock_01': [(-26.3, 0, -1, -9, 9, 0.95), (-18.7, 9, -1, -11.3, 31.4, 0.95), (17.2, 0.3, -1, 26.8, 9.7, 0.95),
                               (-26.1, 0.5, -1, -20.2, 8.2, 9.7), (21.9, 0.3, -1, 24.8, 5.2, 3.95),
                               (-17.2, 23.2, -1, -14.2, 29.2, 4.15), (-20.2, 5.2, -1, -17.2, 8.2, 3.75)],
    # the lugger on its trestles, the mast on its blocks
    'cave_smugglers_repair_01': [(-19.5, -5.8, -1, 18.5, 5.8, 13), (-22, -9.6, -1, 21.5, -7.6, 3)],
    # the great gable; the stalls of the two wings in steps along the arc
    'cave_smugglers_boarhouse_01': [(-12, -6.6, -1, 12, 8, 14), (-19.5, -6, -1, -12, 8, 12), (12, -6, -1, 19.5, 8, 12)]
    + [(min(s * 19.5, s * 27.5), -9.8, -1, max(s * 19.5, s * 27.5), 6, 12) for s in (-1, 1)]
    + [(min(s * 27.5, s * 33), -13, -1, max(s * 27.5, s * 33), 2, 12) for s in (-1, 1)]
    + [(-18.6, -11.4, -1, -10.4, -7.4, 2)],
    # the pack's den: the slab with its boulders closes the hole, the heads in it, the roots at its sides; the old bear:
    # its body, the head on its paws, the haunch, the foot of the trunk, the root on the right
    'cave_den_packden_01': [(-19, -5, -1, 19, 8, 13), (-26, -3, -1, -19, 6, 7), (19, -3, -1, 26, 6, 6), (-5, -8.4, -1, 9, -5, 6),
                            (-17.5, -10.5, -1, -6.5, -5, 10), (17.5, -10, -1, 22.5, -3, 12)],
    'cave_den_oldbear_01': [(-17, -5, -1, 11, 8, 12), (7.5, -13.5, -1, 21, -3, 9), (-13, -10.5, -1, -2, -5, 5),
                            (-25, -10, -1, -17, 2, 8), (19, -7, -1, 23.5, -1, 12)],
    # the way out: the piles with the open leaves and what stands before them; the grandstand in steps along its arc
    'cave_smugglers_exitgate_01': [(-23.5, -7, -1, -11.6, 4, 14), (11.6, -7.5, -1, 23.5, 4, 14), (-24.6, -10, -1, -15, -6, 6),
                                   (18.6, -9.6, -1, 25.2, -5.4, 4)],
    'cave_smugglers_tribune_01': [(-6.5, -7.6, -1, 6.5, 2.5, 14)]
    + [(min(k * a, k * b), y, -1, max(k * a, k * b), 2.5, 9) for k in (-1, 1) for a, b, y in ((6.5, 12, -8), (12, 17.5, -9.2))],
    'cave_den_beast_01': [(-20.5, -1.5, -1, -13, 5.5, 9.5), (-23.5, -5.5, -1, -17.5, -1.5, 7), (-26.6, -8.2, -1, -21.5, -4.5, 6.5)],
    # the Abandoned Mine
    # the shaft's collar with its middle, the four legs, the two back stays
    'cave_mine_headframe_01': [(-11.2, -10, -1, 11.2, 10, 2.6)]
    + [(x - 1.7, y - 1.6, -1, x + 1.7, y + 1.6, 14) for x in (-11.6, 11.6) for y in (-9.4, 9.4)]
    + [(19.5, -8.3, -1, 23.2, -6.3, 7), (19.5, 7.2, -1, 23.2, 9.2, 7)],
    'cave_mine_winder_01': [(-16, -7, -1, 16, 8, 1.8), (-13.5, -6.5, -1, 10.5, 7, 20), (3.5, -13.6, -1, 13.5, -7, 10)],
    # the bents of the high line (their braces close them), the decks are out of reach
    'cave_mine_trestle_01': [(-1, -5.4, -1, 1, 5.4, 12)],
    'cave_mine_trestle_02': [(-14.4, -5.4, -1, -12.4, 5.4, 12), (12.4, -5.4, -1, 14.4, 5.4, 12)],
    'cave_mine_trestle_03': [(4, -5.4, -1, 6, 5.4, 12), (-14, -3.6, -1, -7, 3.4, 2.4)],
    'cave_mine_gateway_01': [(-18.2, -3, -1, -9.5, 3.4, 14), (9.5, -3, -1, 18.2, 3.4, 14)],
    'cave_mine_props_01': [(-10.5, -0.9, -1, -8.7, 0.9, 15), (8.7, -0.9, -1, 10.5, 0.9, 15)],
    'cave_mine_tipple_01': [(-15.2, -8.2, -1, -11.2, 7.2, 19), (11.2, -8.2, -1, 15.2, 7.2, 19),
                            (-16.2, -19.8, -1, -10.6, -12.3, 6.5), (-17.6, -11.4, -1, -14.4, -9.8, 14)],
    'cave_mine_pump_01': [(-20.5, -6.5, -1, 20.5, 8.5, 1.7), (-12, -5.6, -1, 12, 8.5, 9),
                          (-23, -5.5, -1, -12, 5.7, 16.5), (12, -5.5, -1, 23, 5.7, 9)],
    # the floor one walks in on with its three steps; walls, posts, desk, crate, safe, chests; the hoist and its wagon,
    # the foot of the stair, the basket of fire
    'cave_mine_office_01': [
        (-18.5, -7.2, -1, 18.5, 9.2, 1.35), (-1.1, -9.9, -2, 7.9, -7.2, 0.6), (-1.7, -11.4, -3, 8.5, -9.9, -0.9),
        (-18, 6.2, 1, 18, 7.2, 13), (-18, -5.6, 1, -17.2, 6.2, 13), (17.2, -5.6, 1, 18, 6.2, 13)]
    + [(x - 0.8, -7, 1, x + 0.8, -5.4, 13) for x in (-17, -6.4, 6.4, 17)]
    + [(-9.5, -4.4, 1, -4.2, 0.4, 5), (-4.2, -2.2, 1, 1, 2.4, 5), (1.8, 2.8, 1, 5.4, 6, 4.4), (7.6, -0.7, 1, 15.6, 5.2, 9.2),
       (-15.8, -4.6, 1, -10.2, -0.6, 5.2), (-16, 1, 1, -11.2, 4.4, 4.6), (19.7, -5.9, -1, 21.5, -4.1, 14),
       (17, -13.7, 3.5, 24.2, -8.3, 9.5), (-22, -8.3, -1, -18.5, -4.5, 8), (-17.2, -13.5, -1, -13.6, -10, 3)],
    'cave_mine_stamps_01': [(-16.5, -5.5, -1, 16.5, 7.5, 1.4), (-15.5, -5, -1, 9, 7.2, 26), (8.6, -10.5, -1, 12.6, -3.6, 20),
                            (12.6, -3.6, -1, 16.6, 4, 20), (-11, -10.4, -1, -1, -5, 1.8)],
    # three pens, the middle one open (its door hangs aside)
    'cave_mine_pens_01': [(-16.5, -5.5, -1, 16.5, 7.5, 0.6), (-16.5, 6.4, 0, 16.5, 7.4, 13), (-17, -7.5, 12.4, 17, 7.4, 13.8),
                          (-15.6, -5.5, 0, -5.2, -4.5, 10), (5.2, -5.5, 0, 15.6, -4.5, 10),
                          (-4.6, -8.9, -1, -2.4, -5.5, 9), (-2.6, -12.6, -1, -0.4, -8.9, 9)]
    + [(x - 0.6, -5.6, 0, x + 0.6, 6.4, 13) for x in (-15.6, -5.2, 5.2, 15.6)],
    # the ring (clear 19 wide), the masonry at its right, the torn door, the cooled lava behind the pool
    'cave_mine_bulkhead_01': [(-17.7, -2.6, -1, -9.5, 3, 25), (9.5, -2.6, -1, 17.7, 3, 25), (-9.5, -2, -1, -7, 2, 3), (7, -2, -1, 9.5, 2, 3),
                              (17, -1.5, -1, 23.5, 3.6, 20), (12.6, -4.6, -1, 19, 0, 19), (19, -7.6, -1, 25, -2.6, 19),
                              (25, -11, -1, 31.5, -5.6, 18), (-21, 5, -1, -16, 20, 27), (-17, 17, -1, -3, 26, 27),
                              (-3, 15, -1, 4, 25, 27), (4, 9.5, -1, 21.5, 14, 27)],
    # the Ice Grotto: most models lean on a wall, their backs open in the rock: a wall of boxes, then what stands before it
    'cave_grotto_arch_01': [(-67, -8, -1, -53, 8, 20), (53, -8, -1, 67, 8, 20)],
    'cave_grotto_bivouac_01': [(-13.5, -1.5, -1, 12.5, 8.5, 12), (-9, -4, -1, 10, -1.5, 10)],
    'cave_grotto_burrow_02': [(-12, -4, -1, 12, 7.5, 11)],
    # the sledge, the tent, the crates, the hide on its frame
    'cave_grotto_camp_01': [(-11.3, -6, -1, -8.4, 3, 3), (-13.9, -6, -1, -11.3, -3, 2.4), (-8.4, 0, -1, -5.4, 4.8, 3),
                            (-1, -3, -1, 9.6, 8.6, 9), (-5.4, 5.9, -1, -1, 8.4, 3.6), (12.8, -0.2, -1, 15.6, 2.4, 2.2)],
    'cave_grotto_column_01': [(-5.6, -3.2, -1, 5.6, 3.2, 20), (-3.2, -5.6, -1, 3.2, 5.6, 20)],
    'cave_grotto_crag_01': [(-9.5, -2.5, -1, 9.5, 6, 14), (-6, -5.5, -1, 6, -2.5, 7)],
    'cave_grotto_curtain_01': [(-12.5, -7, -1, 12.5, 2, 20)],
    'cave_grotto_curtain_02': [(-13.5, -7, -1, 12.5, 2, 20)],
    # R09: the boat with the ice that holds her stern; the harpies' tree: its root, the trunk that rises, the rock it leans on
    'cave_grotto_boatden_01': [(-24, -8, -1, -8, 11, 20), (-8, -5.6, -1, 18.5, 11, 14)],
    'cave_grotto_roost_01': [(-19, -5, -1, -4, 7, 11), (-4, -2.4, -1, 5, 8, 14), (5, -3.6, -1, 21, 9, 14)],
    # the ways in and out: their middle stays free (32 and 29 wide)
    'cave_grotto_door_01': [(-26, -6.5, -1, -16.5, 6.5, 20), (16.5, -6.5, -1, 26, 6.5, 20)],
    'cave_grotto_fangs_01': [(-27, -7.5, -1, -15, 5, 15), (15, -7.5, -1, 27, 5, 15)],
    'cave_grotto_fall_great_01': [(-29.5, -12.5, -1, 30, 0, 20)],
    'cave_grotto_fall_left_01': [(-15, -6, -1, 15.5, 2, 20), (-13, -10.5, -1, 12, -6, 14)],
    'cave_grotto_fall_right_01': [(-15, -7, -1, 16.5, 3, 20), (4, -10.5, -1, 16, -7, 14), (-10, -9.5, -1, -5, -7, 8)],
    'cave_grotto_hump_01': [(-13, -2.8, -1, 14, 5, 12), (-10, -5, -1, 10, -2.8, 5)],
    'cave_grotto_mammoth_01': [(-30, -4, -1, 30, 6.5, 30), (-22, -8, -1, -14, -4, 7)],
    # the pack's wall: its holes are closed (the beds in them are only seen)
    'cave_grotto_packden_01': [(-39, -4, -1, 39.5, 14, 36), (13, -10.5, -1, 34, -4, 12), (7, -11.5, -1, 13, -4, 10),
                               (-39, -7.5, -1, -31, -4, 9)],
    'cave_grotto_serac_01': [(-13, -2, -1, 15.5, 4.5, 14), (-12, -5, -1, -5, -2, 6), (1, -7.5, -1, 11, -2, 10)],
    'cave_grotto_serac_02': [(-12.5, -3, -1, 15, 5, 14), (-10.5, -6, -1, -4, -3, 5), (2, -6, -1, 12, -3, 6)],
    'cave_grotto_stone_01': [(-11, -3.5, -1, 10.5, 5.5, 14), (-5, -6.5, -1, 7, -3.5, 8)],
    # the heap in three ledges, the wall behind the seat; the tusks hold nobody
    'cave_grotto_throne_01': [(-11, -6.5, -1, 13, 5.5, 2.2), (-9, -3.5, -1, 8, 5.5, 4.4), (-6.5, -1, -1, 7.5, 5.5, 7.2),
                              (-17, 5.5, -1, 18.5, 9.7, 18)],
    # R09: the landing's bents (the hatch and the bucket between the last two), the loading stage: its wagons, the bin on its legs, under the skip way
    'cave_mine_gallery_01': [(-15.6, -11.2, -1, -13.4, 0, 14), (-6, -11.2, -1, -4, 0, 14), (4.5, -11.2, -1, 6.5, 0, 14), (13.4, -11.2, -1, 15.6, 0, 14)],
    'cave_mine_loader_01': [(3, -11.6, -1, 19, -7, 6.5), (1, -7, -1, 13.4, 3.6, 17), (-14.2, -5.8, -1, 1, 3, 14)],
    'cave_mine_buffer_01': [(-1.3, -4.3, -1, 6.2, 4.3, 5)],
    'cave_mine_rack_01': [(-8.8, -1.6, -1, 8.8, 1.7, 11)],
    'cave_mine_tent_01': [(x - 0.6, -5.6, -1, x + 0.6, -4.4, 10) for x in (-8.4, 0, 8.4)],
    'cave_mine_firepit_01': [(-3, -3, -1, 3, 3, 2.9)],
    'cave_mine_lamppost_01': [(-0.8, -0.8, -1, 0.8, 0.8, 11)],
    # the Wyvern Lair
    # the Wyvern Lair: a passage's two sides (its middle stays free), the tower of the stone wyvern, the crate of the cult
    'cave_lair_arch_01': [(-22, -5, -1, -12, 5, 20), (12, -5, -1, 22, 5, 20)],
    'cave_lair_sentinel_01': [(-7.6, -7.6, -1, 7.6, 7.6, 20)],
    # the Cultist Barrow, R09: the slab with the painters' trestle, the slab on its sledge, the king's hand and the diggers' trestle
    'cave_barrow_sign_slab_01': [(-9, -2.6, -1, 9, 3, 26)],
    'cave_barrow_trestle_01': [(-8, -8.4, -1, 8, -2.6, 8)],
    'cave_barrow_sledge_01': [(-11.5, -4, -1, 11, 4, 6)],
    # R10: the dolmen round the exit portal, 22.6 clear between its stones
    'cave_barrow_exitgate_01': [(-20.6, -8.6, -1, -11.3, 11, 19), (11.4, -8.3, -1, 20.8, 11, 19), (-27, 0, -1, -20.6, 10, 14), (20.8, 0, -1, 27.6, 10, 14)],
    'cave_barrow_hand_01': [(-23, 2.6, -1, 23, 6.4, 20), (-12, -2, -1, 12, 3, 18), (-21, -2.2, -1, -12, 2.6, 4.5)],
    'cave_barrow_digging_01': [(12, -3.4, -1, 21.4, 2.6, 14)],
    # the ledges: only their long columns by the wall and under the middle reach the ground
    'cave_lair_roost_01': [(-13.5, 4.5, -34, 13.5, 12, 0), (-11, -8.5, -34, 11, 4.5, 0)],
    # R09: the crag with the nest, the rock with the shed skin, the hunters' breastwork beside the clawed slab
    'cave_lair_perch_01': [(-21, -5.2, -1, 20, 9, 14)],
    'cave_lair_moult_01': [(-14, -5, -1, 13.5, 8, 14)],
    'cave_lair_redoubt_01': [(-19, -2.4, -1, -4, 6, 20), (-4, -3.4, -1, 19, 3.8, 9)],
    'cave_lair_fallen_01': [(-12, -3.5, -1, 12, 5.5, 9)],
    'cave_lair_brood_01': [(-10.5, -4.5, -1, 11, 7, 7)],
    # the great fumarole: the spires, the foot of the great one before them (the pool is flat)
    'cave_lair_chimney_02': [(-17, -3.5, -1, 16, 9, 14), (-6, -6.5, -1, 6, -3.5, 9)],
    # its rock with the silver streak: only the back half, the ore node before it stays free
    'cave_lair_seam_01': [(-13, -5, -1, 11, 7, 14), (11, -2, -1, 16, 6, 13.8), (-16, 2, -1, -13, 6.3, 7.2), (14.2, -8.9, -1, 20, -6.4, 5)],
    'cave_lair_harness_01': [(-3.1, -1.3, -1, 1.9, 2.3, 2.5)],
    # the columns that hold the wagon, the load before them
    'cave_lair_wagon_01': [(-14, -4, -1, 15.5, 11, 11), (-7, -8.2, -1, 7, -4, 3)],
    'cave_lair_carcass_01': [(-11, -6, -1, 11, 5, 6)],
    # the great skeleton: its hip; the columns under the skull and the skull (askew: three steps); the wall of the nest
    'cave_lair_dragon_body_01': [(-33, 4, -1, -20, 20, 14)],
    'cave_lair_dragon_head_01': [(20.5, -12, -1, 35.5, 2, 10), (10.5, -22, 7, 17, -14.5, 19), (15.5, -19, 7, 22.5, -11.5, 19),
                                 (21, -15, 7, 28, -8, 19)],
    'cave_lair_queennest_01': [(-13, -13, -1, 13, 13, 5)],
    # the Heart of the Glacier: nothing on the Dragon's Way (z = 0) lower than 14
    # R09: the ice walls (the hollow is closed in front: nobody walks into it), the frozen fall round the exit
    'cave_heart_icewall_01': [(-28, -3, -1, -15, 8, 20), (-15, -4.6, -1, 14, 6, 20), (14, -3, -1, 28, 8, 20)],
    'cave_heart_icetomb_01': [(-31, -4.2, -1, -12, 6, 20), (-12, -2.8, -1, 12, 4, 20), (12, -2.6, -1, 27, 6, 18)],
    'cave_heart_exitfall_01': [(-36, -5, -1, -14.4, 9, 20), (14.4, -5, -1, 36, 9, 20)],
    'cave_heart_burrow_01': [(-20, -1.5, -1, -11, 6, 14), (-11, -3, -1, 20, 6, 14)],
    'cave_heart_shells_01': [(-12, -4, -1, 1.5, 9, 14), (3.5, -3, -1, 16, 9, 8), (-17.5, -7, -1, -11, -1.5, 5)],
    'cave_heart_claws_01': [(-52, -13, -1, -34, 3, 20), (34, -13, -1, 52, 3, 20)],
    'cave_heart_cliff_01': [(-21, -3.5, -1, 21, 8, 20)],
    'cave_heart_cliff_02': [(-21, -3.5, -1, 21, 8, 20)],
    # the colossal crystals: the whole body (nobody walks into its hollow), then the smaller crystals at its sides
    'cave_heart_colossus_01': [(-28, -7, -1, -17, 2, 14), (17, -9, -1, 27, 2, 14)],
    'cave_heart_colossus_02': [(17, -9, -1, 33, 6, 14)],
    'cave_heart_colossus_03': [(17, -10, -1, 33, 3, 14)],
    'cave_heart_colossus_04': [(-27, -4.5, -1, -17, 7.5, 14), (17, -10, -1, 27, 1.5, 14)],
    'cave_heart_cradle_01': [(-21, -3.5, -1, 19, 6.5, 20), (-17, -7.5, -1, 10.5, -3.5, 14)],
    'cave_heart_gnawed_01': [(-5.6, -4, -6, 5.6, 4, 20), (-3.6, -5.6, -6, 3.2, 5.6, 20)],
    'cave_heart_grove_01': [(-26, -3.2, -6, 24, 4.6, 14), (-22, -6, -6, -17, -3.2, 8), (19, -6, -6, 23.5, -3.2, 8)],
    'cave_heart_hoard_01': [(-18, -7, -1, 18, 15, 14), (-28, -8.5, -1, -8, -3, 6), (7, -9, -1, 27, -3, 6),
                            (-30, -3, -1, -18, 8, 12), (18, -3, -1, 32, 8, 12)],
    # the ways in: 26 and 24 wide in the middle
    'cave_heart_mouth_01': [(-22, -3.7, -1, -13, 4.7, 20), (13, -3.7, -1, 22, 4.7, 20)],
    'cave_heart_mouth_02': [(-27, -5.2, -1, -12.7, 5, 20), (13.2, -6, -1, 25, 5, 20)],
    # (what stands on a slope by the wall reaches deeper)
    'cave_heart_nest_01': [(-13, -6, -6, 12, 14, 14), (-8, -8.6, -6, 7, -6, 8), (-18, -5, -6, -13, -2, 10), (12, -6, -6, 17, 4, 11)],
    'cave_heart_nest_02': [(-7.5, -6, -1, 8.5, 10, 9), (-10.6, -6, -1, -7.5, 1.5, 6), (8.5, -4.3, -1, 11.1, 4.3, 5),
                           (-7.5, -10, -1, 4.5, -6, 4)],
    'cave_heart_organ_01': [(-26, -4.5, -1, 26, 6, 20), (-15, -10, -1, -5, -4.5, 14), (5, -10, -1, 10, -4.5, 14)],
    'cave_heart_pipes_01': [(-11, -4.2, -6, 10.5, 5.8, 20)],
    'cave_heart_prow_01': [(-16.5, -7, -1, 19, 9.5, 14), (-5, 9.5, -1, 13.5, 15.5, 14), (-8, -12, -1, -2, -7, 8)],
    'cave_heart_ribs_01': [(-61.4, -4, -1, -55.5, 3.6, 14), (55.5, -4, -1, 61.4, 3.6, 14)],
    'cave_heart_scales_01': [(-11, -4.5, -1, 13, 4.5, 4)],
    'cave_heart_slashes_01': [(-17, -2, -1, 17, 4.4, 20)],
    'cave_heart_sleeper_01': [(-22, -4.5, -1, 22, 7, 20)],
    'cave_heart_strata_01': [(-25, -5, -6, -14.5, 9, 14), (-14.5, -1.5, -6, 11, 9, 14), (11, -4, -6, 25, 9, 14)],
    'cave_heart_stumps_01': [(-60.8, -5.6, -1, -54, 3.8, 14), (54, -5.6, -1, 60.8, 3.8, 14)],
    'cave_heart_warden_01': [(-6.2, -3.3, -1, 6.5, 4, 12)],
    # the Frozen Hold: a wall of boxes, then what stands before it; what hangs or leans over 14 holds nobody
    # the arcades: four piers and the wall behind them (the gallery over them is only seen)
    'cave_hold_arcade_01': [(-14.1, 7, -1, 14.1, 9.1, 14)]
    + [(a, -2, -1, b, 2, 14) for a, b in ((-14.1, -11.2), (-6.5, -2.5), (2.6, 6.6), (11.2, 14.1))],
    'cave_hold_arcadex_01': [(-14.1, 7, -1, 0, 9.1, 14), (-0.3, -4.6, -1, 14.2, 9.1, 14), (-14.1, -2, -1, -11.2, 2, 14),
                             (-6.5, -2, -1, -2.5, 2, 14)],
    'cave_hold_bigshield_01': [(-8.6, -3, -1, 9.6, 8.6, 20), (-12.5, -1, -1, -8.6, 3.5, 14)],
    'cave_hold_bonfire_01': [(-7, -3, -1, 7, 3, 2.2), (-3, -7, -1, 3, 7, 2.2), (-5, -5, -1, 5, 5, 2.2),
                             (-3.4, -3, -1, 3.6, 3, 8)],
    # the wall with its hole (closed by the rubble), the two bunks thrown out of it
    'cave_hold_breakout_01': [(-45, -9.5, -1, -26, -1.5, 20), (24, -9.5, -1, 36, -1.5, 20), (36, -6.5, -1, 45, -1.5, 20),
                              (-28, -14, -1, 28, -1.5, 7), (-32, -1.5, -1, 30, 8, 14), (-45, -20.8, -1, -35, -9.5, 9),
                              (18, -17.8, -1, 30, -9.5, 8.5)],
    'cave_hold_bunks_01': [(-14.5, -1.2, -1, 13.5, 8, 14)],
    'cave_hold_bunksx_01': [(-14.5, -1.2, -1, 13.5, 8, 14)],
    'cave_hold_curtain_01': [(-21, -2.6, -1, 21, 6, 20)],
    'cave_hold_curtainb_01': [(-21, -3, -1, 21, 6, 20)],
    'cave_hold_curtainx_01': [(-21, -2.6, -1, 21, 6, 20), (-11, -8.5, -1, -5.5, -2.6, 2.2), (7, -9, -1, 13, -2.6, 2.4)],
    'cave_hold_dado_01': [(-22.5, -3, -1, 22.1, 5, 14)],
    'cave_hold_fallen_01': [(-46.5, -9.5, -1, 47, 12.8, 30)],
    # the ways: 21 and 23 wide in the middle
    'cave_hold_gate_01': [(-18.5, -4.4, -1, -10.6, 5.6, 20), (10.6, -4.4, -1, 18.5, 5.6, 20)],
    'cave_hold_gatex_01': [(-20, -6.4, -1, -10.8, 5.6, 20), (10.8, -6.4, -1, 18.6, 5.6, 20), (11, -7.7, -1, 19.6, -6.4, 10),
                           (18.6, -7.5, -1, 22.5, 2.6, 10)],
    'cave_hold_portgate_01': [(-25, -5, -1, -11.5, 8, 20), (11.5, -5, -1, 25, 8, 20), (-11.5, 7.2, -1, 11.5, 10, 15)],
    # the steps of the chair, the seat, its back; the frozen folds of the cloak, the staff
    'cave_hold_highchair_01': [(-5.1, -4.2, -1, 4.9, -1, 5), (-5.1, -1, -1, 5, 1.5, 9), (-5.1, 1.5, -1, 12, 5.8, 18),
                               (5, -3, -1, 11, 1.5, 7), (-9.1, -0.5, -1, -7.3, 1.7, 20)],
    # the swallowed keep: its cliff of ice, the tower, the crags before them
    'cave_hold_keep_01': [(-34, -2.5, -1, -6, 10, 12), (-8, -1, -1, 19, 20, 30), (19, 0, -1, 28, 8, 16), (26, -7, -1, 34, 0, 12),
                          (18, -14, -1, 30, -7, 7), (-26, -13, -1, -20, -2.5, 8), (-20, -14, -1, -14, -8, 6), (-15, -8, -1, -8, -2.5, 8)],
    'cave_hold_lantern_01': [(-3.6, -1.3, -1, -1.5, 1.2, 9)],
    # the lean-to's back, the bed of furs, its two posts, the giant's club
    'cave_hold_lean_01': [(-14, 2.5, -1, 14, 8, 8), (-10, -4.5, -1, 8, 0.5, 2.2), (-17.9, -10.2, -1, -10, -5.5, 14),
                          (10, -10.2, -1, 16.3, -3.5, 3.2)],
    'cave_hold_maptable_01': [(-9.9, -6.5, -1, 9.5, 6.5, 7), (-12.9, -3.5, -1, -9.9, -0.5, 6)],
    'cave_hold_oathsword_01': [(-16.4, -6, -1, -6, 1, 8.5), (-6, -4.5, -1, 6, 1, 12), (6, -6.5, -1, 16, 1, 5.5),
                               (-18.4, 1, -1, 18.3, 14, 14)],
    'cave_hold_oathwin_01': [(-15.7, -2.6, -1, 14.3, 9.9, 20), (-15.7, -7, -1, -7, -2.6, 9), (4.5, -8, -1, 14.3, -2.6, 9)],
    'cave_hold_oathwinb_01': [(-14.1, -2.6, -1, 14, 9.9, 20), (-14.1, -6.5, -1, -7, -2.6, 9), (6, -9, -1, 15, -2.6, 9)],
    'cave_hold_pier_01': [(-24, -13.4, -1, -9, 5, 20), (-14, 5, -1, -9, 38, 8), (-14, 38, -1, -9, 42, 4)],
    'cave_hold_rack_01': [(-8.5, -1.5, -1, 8.5, 1.7, 14)],
    'cave_hold_seat_01': [(-23, -4, -1, -7, 4, 7), (-7, -7, -1, 11, 4, 8.6), (10, -6, -1, 17, 0, 5), (20.5, -8, -1, 26.7, 1.5, 3),
                          (-13.5, 3, -1, -8, 6, 12), (0, 3, -1, 6, 6, 16)],
    'cave_hold_sentinel_01': [(-7.6, -3.6, -1, 7.6, 5, 19)],
    'cave_hold_towerx_01': [(-12, -5, -1, 12, 5, 20), (-5, -11, -1, 6, 13, 20), (-9.5, -9.5, -1, 9.5, 9.5, 20),
                            (-13.5, -14.5, -1, -4, -10, 5), (8, -11, -1, 15, -7, 6)],
    'cave_hold_tower_01': [(-13, -5, -1, 13, 5, 20), (-5, -13, -1, 5, 13, 20), (-9.5, -9.5, -1, 9.5, 9.5, 20)],
    # the roof beams: only their piers
    'cave_hold_trussb_01': [(44.5, -3, -1, 53, 3, 15)],
    'cave_hold_trussc_01': [(-53, -3, -1, -44.5, 3, 15), (44.5, -3, -1, 53, 3, 15)],
    # the frozen fall: its two upper blocks in the breach, the third, the foot; the torn walls at both sides
    'cave_hold_wave_01': [(-32, -9, -1, 35, 10, 20), (-45, -27, -1, -24, -4, 20), (-24, -20, -1, -16.6, -4, 20), (-16.6, -17, -1, 15, -4, 14),
                          (-52, -43, -1, -43.6, -30, 6), (-43.6, -37, -1, -37, -26, 10), (-37, -34, -1, -31.6, -26, 9), (-31.6, -26.5, -1, -18, -18, 6),
                          (-18, -24, -1, -1.6, -16, 6), (-1.6, -25, -1, 21.4, -9, 11), (21.4, -25, -1, 34, -9, 7.5),
                          (-52, -38, -1, -43, -29, 20), (-44, -32, -1, -36, -22, 20), (25, -28, -1, 52, -19, 20)],
    'cave_hold_well_01': [(-3.8, -5.1, -1, 4.2, 3, 9), (-6.8, -4, -1, 6, 4, 2), (-4, -7, -1, 4, 6, 2)],
    # the rubble of the fallen wall, the stump of the turret, the crag behind the vein of ore, the pier under the high end
    'cave_hold_wreck_01': [(-38, -8.5, -1, -24, 7, 11), (-38.9, -11.2, -1, -26, -8.5, 4), (-24, -10, -1, -20.5, -3, 3),
                           (-18, 7, -1, -1, 14.5, 20), (-13.5, 2.3, -1, -5.5, 19.2, 20), (-16, 4.5, -1, -3.5, 17, 20), (0, 17, -1, 12.5, 24.5, 9),
                           (35.5, -6, -1, 48.5, 3, 20)],
    # Deepforge
    # Deepforge: the giants' plinths and legs, the frames of the ways (clear 21 and 30 wide), the cheeks of the hearths
    'cave_forge_kneeler_01': [(-8.5, -8, -1, 8.5, 8, 1.4), (-7, -6.5, 1, 7, 7.5, 14)],
    'cave_forge_hearth_01': [(-13.2, -4.6, -1, -7, 5.5, 14), (7, -4.6, -1, 13.2, 5.5, 14), (-7, -3.5, -1, 7, 5.5, 14),
                             (14.2, -8.6, -1, 19.2, -4.4, 5)],
    'cave_forge_furnace_01': [(-7.8, -7.8, -1, 7.8, 7.8, 20), (-5.8, -11.6, -1, 5.8, -7.8, 10), (9.8, -0.2, -1, 12.2, 2.2, 14)],
    'cave_forge_tiltpot_01': [(-20.8, -6.2, -1, -13.2, 7.2, 25), (13.2, -6.2, -1, 20.8, 7.2, 25)],
    'cave_forge_bossframe_01': [(-25, -4.4, -1, -15, 5, 31), (15, -4.4, -1, 25, 5, 31)],
    'cave_forge_gantry_01': [(-16.2, -2.2, -1, -9.8, 4.2, 22), (9.8, -2.2, -1, 16.2, 4.2, 22)],
    'cave_forge_mould_01': [(-15, 0, -1, 15, 8.3, 28)],
    'cave_forge_shieldwall_01': [(-14.5, -2.5, -1, 14.5, 5.5, 22)],
    # the fallen gallery: its wall in three steps, the pilaster, the drum and the fist; the leaves of a cleft; the giant in the lava
    'cave_forge_ruin_01': [(-14.5, -3.8, -1, -7.5, 5, 20), (-7.5, -.8, -1, 5, 5, 14), (5, -.8, -1, 14.5, 5, 7), (-5, -8.5, -1, 1, -2.5, 4.5), (6.5, -7.6, -1, 12.5, -.8, 5)],
    # the fallen mill: two columns, the stump, the wheel, the trip hammer; the three furnaces and their gutter's basin; the ore bin
    'cave_forge_millhall_01': [(-25, -4.4, -1, -16.2, 6, 25), (-7.9, -4.4, -1, .8, 6, 25), (17.6, -5, -1, 26.4, 6, 9), (.8, -5, -1, 17.6, 6, 18), (-16.2, -6.6, -1, -7.9, 6, 12)],
    'cave_forge_battery_01': [(-29, -8.6, -1, -12, 9, 20), (-12, -11.4, -1, 12, 12, 24), (12, -8.6, -1, 28, 8, 20)],
    'cave_forge_hopper_01': [(-7, -4.6, -1, 7, 5, 22), (-4.6, -9.4, -1, 4.6, -4.6, 5)],
    'cave_forge_cleft_01': [(-14.5, -2.8, -1, 14.5, 4, 14), (-7, -5.4, -1, 7, -2.8, 14)],
    'cave_forge_colossus_01': [(-6, -4.2, 9, 6, 6, 30)],
    'cave_forge_pier_01': [(-6, -4.8, -1, 6, 4.8, 33)],
    'cave_forge_golem_01': [(-13.5, -8.5, -1, 13.5, 8.5, 1.4), (-8.5, -4, 1, 8.5, 6, 14)]
    + [(x - 0.7, y - 0.7, -1, x + 0.7, y + 0.7, 20) for x in (-19.6, 19.6) for y in (-8.6, 6.4)],
    # the steps, the anvil, the head of the hammer; the rim round the pool of metal (its middle is lava), the spout's wall
    'cave_forge_firstanvil_01': [(-12.5, -8, -1, 14.5, 8, 1.2), (-10, -6, 1, 12, 6, 3.6), (-6.5, -4.4, 3.5, 7, 4.4, 13.6),
                                 (14.5, -9.5, -1, 24.5, 1.5, 9)],
    'cave_forge_basin_01': [(-10, 11.5, -1, 10, 17, 25)]
    + [(x - 1.4, -4.5, -1, x + 1.4, 4.5, 2.4) for x in (-8, 8)] + [(-4.5, y - 1.4, -1, 4.5, y + 1.4, 2.4) for y in (-8, 8)]
    + [(x - 1.5, y - 1.5, -1, x + 1.5, y + 1.5, 2.4) for x in (-5.8, 5.8) for y in (-5.8, 5.8)],
}
for n in ('01', '02', '03', '04'):
    BOXES[f'cave_heart_colossus_{n}'][:0] = [(-17, -9.5, -1, 17, 8, 30), (-9, -13.5, -1, 9, -9.5, 24), (-9.5, 8, -1, 9.5, 14, 30)]
for n in ('atlant', 'atlantb'):
    BOXES[f'cave_forge_{n}_01'] = [(-8, -6.5, -1, 8, 6.5, 3.7), (-5.5, -4.5, 3, 5.5, 5, 20)]
for n in ('gateway', 'gatewayb'):
    BOXES[f'cave_forge_{n}_01'] = [(-17.4, -4.4, -1, -10.6, 3.6, 22), (10.6, -4.4, -1, 17.4, 3.6, 22)]
for n in ('armor', 'armorb', 'armorx'):
    BOXES[f'cave_forge_{n}_01'] = [(-9, -3.6, -1, 9, 6, 22)]

# Transparency the importer drops, the behaviour (TownFx) of a mesh; keys = part names, or `<theme or model>:<part>`,
# which wins (0 / '' = none)
CLEAR = {'plotno': 0.66, 'ksiezyc': 0.95, 'veil': 0.72, 'mist': 0.84, 'water': 0.06,
         'den:beam': 0.87, 'barrow:frost': 0.45, 'crypt:veil': 0.8, 'crypt:beam': 0.98,
         # the Abandoned Mine
         'cave_mine_shaftlight_01:beam': 0.965, 'cave_mine_airshaft_01:ray': 0.98,
         # the Wyvern Lair
         'cave_lair_shaft_01:beam': 0.98,
         # Deepforge
         # the Frozen Hold: the clear ice before the Fallen
         'cave_hold_fallen_01:pane': 0.9,
         # the Ice Grotto: the last clear ice before the mammoth
         'cave_grotto_mammoth_01:pane': 0.93,
         # the Heart of the Glacier: thin ice before what sleeps in it and a wing's skin
         'heart:skin': 0.88, 'heart:membrane': 0.58,
         }
FX = {'frost': 'glow', 'mroz': 'glow', 'foam': 'foam',
      'cave_lair_queennest_01:egg': 'glow', 'cave_lair_queennest_01:egg_m': 'glow',
      'cave_lair_brood_01:egg': 'glow', 'cave_lair_fissure_01:egg': 'glow', 'cave_lair_fissure_01:egg_m': 'glow', 'cave_lair_chimney_02:egg': 'glow', 'cave_lair_seam_01:egg_m': 'glow',
      'moss:fall': 'waterfall',  # one narrow thread: the game lays its beam over the whole mesh
      'den:water': '', 'den:fall': 'waterfall', 'den:fall2': 'waterfall', 'den:honey': 'glow', 'den:moon_g': 'glow', 'den:moon_s': 'glow', 'den:gill': 'glow',
      'barrow:frost': '', 'barrow:vein': 'glow', 'cave_barrow_menhirs_01:sign': 'glow',
      'forge:hot': 'glow', 'forge:ember': 'glow', 'forge:rune': 'glow',
      # orange metal and coals that must not breathe: the dark half of the breath shows them red
      'cave_forge_tiltpot_01:hot': '', 'cave_forge_furnace_01:hot': '', 'cave_forge_moulds_01:hot': '', 'cave_forge_mould_01:hot': '', 'cave_forge_golem_01:hot': '',
      'cave_forge_brazier_01:hot': '', 'cave_forge_hearth_01:ember': '',
      'cave_barrow_menhirs_02:sign': 'glow', 'cave_barrow_floor_01:sign': 'glow',
      'cave_barrow_brazier_01:fire_m': 'fire', 'cave_barrow_bowl_01:fire_m': 'fire',
      'cave_barrow_altar_01:fire_m': 'fire', 'cave_barrow_king_02:fire_m': 'fire',
      'crypt:soul': 'glow', 'crypt:ghost': 'glow', 'crypt:veil': 'glow', 'cave_crypt_brazier_01:flame': 'fire',
      # one heart beats in the whole glacier; the large glowing walls behind the sleepers beat softly
      'cave_heart_heart_01:vglow': 'heart', 'cave_heart_heart_01:vhot': 'heart', 'cave_heart_heart_01:vdim': 'heart',
      'cave_heart_colossus_01:glow2': 'heartSoft', 'cave_heart_colossus_02:glow2': 'heartSoft',
      'cave_heart_colossus_03:vglow': 'heartSoft', 'cave_heart_colossus_03:vmid': 'heartSoft',
      'cave_heart_colossus_04:glow2': 'heartSoft', 'cave_heart_colossus_04:glow': 'heart',
      'cave_heart_nest_01:vglow': 'heart', 'cave_heart_nest_01:vhot': 'heart',
      'cave_heart_nest_02:vglow': 'heart', 'cave_heart_nest_02:vhot': 'heart',
      'cave_heart_cradle_01:vglow': 'heart', 'cave_heart_crack_01:glow': 'heart', 'cave_heart_spine_01:glow': 'heart',
      'cave_heart_cliff_01:dim': 'heart', 'cave_heart_cliff_02:dim': 'heart', 'cave_heart_slashes_01:glow': 'heart',
      # the Frozen Hold: the Frost Flower breathes, the Guard's blue flames
      'cave_hold_flower_01:glow': 'glow', 'cave_hold_flower_01:core': 'glow', 'cave_hold_brazier_01:blue': 'fire',
      'cave_mine_vein_1:mith': 'glow', 'cave_mine_vein_2:mith': 'glow', 'cave_mine_pump_01:fire': 'glow'}
# The behaviour of a model's lights (TownFx; else by their colour, Logic/TownModels.lightTag); daylight never beats
LIGHT_FX = {
    'cave_heart_heart_01': 'heart', 'cave_heart_skull_01': 'heart', 'cave_heart_cradle_01': 'heart',
    'cave_heart_nest_01': 'heart', 'cave_heart_nest_02': 'heart',
    'cave_heart_colossus_01': 'heart', 'cave_heart_colossus_02': 'heart', 'cave_heart_colossus_03': 'heart',
    'cave_heart_colossus_04': 'heart',
}
DAYLIGHT = '#B8DCF2'
# Particles beside the models: the dressing's life points that go with the old pieces (map -> kinds
# or names of Builds), and the
# points a model brings instead (model -> (kind of WorldLifeController, x, y, z, radius) in model points; a copy scaled
# under 0.55 keeps only the first, a thin one: kind + 'Small')
STILL = {
    # the Abandoned Mine
    'ashen_mine': ['CampFire'],
    # the Wyvern Lair
    'ashen_lair': ['ImpNest_*'],
    # the Ice Grotto: the snow falls through the new shaft
    'frostpeak_grotto': ['HarpyChimney'],
    # Deepforge
    'ashen_cave': ['ForgeBay_*', 'SmelterChimney', 'Armoury_*'],
    # the Heart of the Glacier: the glints go to the hanging heart
    'frostpeak_cave': ['ColossalCrystal_*'],
    # the Frozen Hold: the smoke and the sparks go with the giants' fire
    'frostpeak_hold': ['GiantsFire'],
}
LIFE = {
    'cave_moss_home_01': [('smoke', 9.5, 0.5, 48, 1)],
    'cave_moss_mouth_01': [('dustBeam', 0, -4, 12, 8), ('mist', 0, 0, 1, 8)],
    # the Abandoned Mine
    'cave_mine_firepit_01': [('smoke', 0, 0, 7, 1.5)],
    # the Ice Grotto: the shaft stands at the rim of the hole, 57 over the floor
    'cave_grotto_shaft_01': [('snowBeam', 0, 0, -20, 11), ('dustBeam', 0, 0, -42, 9)],
    # the Wyvern Lair
    'cave_lair_chimney_01': [('fumarole', 1.6, 1, 25, 1), ('fumarole', -7.8, -0.6, 19, 0.8), ('fumarole', 7.8, 0, 14.5, 0.8)],
    'cave_lair_chimney_02': [('fumarole', 1.8, 4, 42, 1), ('fumarole', -13, 3, 27, 0.8), ('fumarole', 12.8, 2.4, 20.5, 0.8)],
    # the Heart of the Glacier
    'cave_heart_heart_01': [('sparkle', 0, 0, 34, 12)],
    # the Frozen Hold
    'cave_hold_bonfire_01': [('embers', 0, 0, 3, 2), ('smoke', 0, 0, 10, 2)],
    # Deepforge
}
# Where a flame's particles rise (model points); a small `fire` mesh gets its own
FIRES = {
    'cave_warren_cauldron_01': [(0, -1, 2)],
    'cave_forge_brazier_01': [(0, 0, 8.2)], 'cave_forge_hearth_01': [(-2, -1, 5), (2.4, -1, 5)],
    'cave_hold_bonfire_01': [(0, 0, 3), (-1.6, 1, 2.4), (1.6, -1, 2.4)],
    'cave_warren_throne_01': [(-7, -5, 4), (7, -5, 4)],
    'cave_warren_palisade_01': [(-15.8, -6.4, 4)],
    'cave_smugglers_banners_01': [(0, -3, 6)],
    'cave_mine_office_01': [(-15.4, -11.8, 3)],
}


def srgb(c):
    v = 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
    return max(0, min(255, round(v * 255)))


def of(table, theme, model, part):
    for key in (f'{model}:{part}', f'{theme}:{part}', part):
        if key in table:
            return table[key]
    return None


def num(v):
    v = round(float(v), 3)
    return str(int(v)) if v == int(v) else repr(v)


def vec(v):
    return '{ ' + ', '.join(num(x) for x in v) + ' }'


def quote(s):
    return '"' + s + '"'


# --- collision -------------------------------------------------------------------------------------------------------

STEP = 0.5   # sampling grid (studs)
REACH = 7.0  # what stands between the knee and this height stops a player (a beam higher up is walked under)
KNEE = 1.4   # lower than this is walked over


def surface(tris):
    """Points on the triangles, at most STEP / 2 apart."""
    out = []
    for a, b, c in tris:
        n = max(1, int(math.ceil(max(np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(c - b)) / (STEP * 0.7))))
        n = min(n, 60)
        i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing='ij')
        keep = i + j <= n
        u, v = i[keep] / n, j[keep] / n
        out.append(a + np.outer(u, b - a) + np.outer(v, c - a))
    return np.concatenate(out) if out else np.zeros((0, 3))


def fill(mask):
    """Cells closed in by the mask (inside of a barrel, a tent) are the mask's too."""
    h, w = mask.shape
    out = np.zeros((h + 2, w + 2), bool)
    grid = np.pad(mask, 1)
    todo = [(0, 0)]
    out[0, 0] = True
    while todo:
        i, j = todo.pop()
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b = i + di, j + dj
            if 0 <= a < h + 2 and 0 <= b < w + 2 and not out[a, b] and not grid[a, b]:
                out[a, b] = True
                todo.append((a, b))
    return ~out[1:-1, 1:-1]


def rects(mask):
    """The mask cut into the largest rectangles first."""
    left = mask.copy()
    out = []
    while left.any():
        best = (0, None)
        h = np.zeros(left.shape[1], int)
        for i in range(left.shape[0]):
            h = np.where(left[i], h + 1, 0)
            for j in range(len(h)):
                low = h[j]
                for k in range(j, len(h)):
                    low = min(low, h[k])
                    if low == 0:
                        break
                    area = low * (k - j + 1)
                    if area > best[0]:
                        best = (area, (i - low + 1, j, i + 1, k + 1))
        i0, j0, i1, j1 = best[1]
        left[i0:i1, j0:j1] = False
        out.append((best[0], i0, j0, i1, j1))
    return out


def boxes(tris, limit, low):
    """At most `limit` axis-aligned boxes { x0, y0, z0, x1, y1, z1 } round what a player would walk into."""
    pts = surface(tris)
    top = low or 14.0
    body = pts[(pts[:, 2] > KNEE) & (pts[:, 2] < min(REACH, top))]
    if len(body) == 0:
        return []
    x0, y0 = body[:, 0].min(), body[:, 1].min()
    nx = int((body[:, 0].max() - x0) / STEP) + 1
    ny = int((body[:, 1].max() - y0) / STEP) + 1
    fine = np.zeros((nx, ny), bool)
    fine[((body[:, 0] - x0) / STEP).astype(int), ((body[:, 1] - y0) / STEP).astype(int)] = True
    fine = fill(fine)
    under = pts[pts[:, 2] < top]
    for k in (2, 3, 4, 5, 6, 8, 10, 12):  # coarser cells until the boxes are few enough
        cx, cy = -(-nx // k), -(-ny // k)
        big = np.zeros((cx * k, cy * k))
        big[:nx, :ny] = fine
        share = big.reshape(cx, k, cy, k).mean(axis=(1, 3))
        found = rects(share >= 0.4)
        cell = k * STEP
        if len(found) <= limit:
            break
    found = sorted(found, reverse=True)[:limit]
    out = []
    for _, i0, j0, i1, j1 in found:
        a0, a1, b0, b1 = x0 + i0 * cell, x0 + i1 * cell, y0 + j0 * cell, y0 + j1 * cell
        a1, b1 = min(a1, x0 + nx * STEP), min(b1, y0 + ny * STEP)
        inside = under[(under[:, 0] >= a0) & (under[:, 0] <= a1) & (under[:, 1] >= b0) & (under[:, 1] <= b1)]
        if len(inside) == 0 or a1 - a0 < 0.4 or b1 - b0 < 0.4:
            continue
        # tighten to the surface, then stand it in the floor
        lo, hi = inside.min(axis=0), inside.max(axis=0)
        out.append((max(a0, lo[0]), max(b0, lo[1]), -1.0, min(a1, hi[0]), min(b1, hi[1]), hi[2]))
    return out


HOLDS = set()  # models with collision


def holds(name):
    """Has the model collision? (its written data, when this run did not make it)"""
    if not HOLDS:
        for path in glob.glob(os.path.join(DATA, 'Models', '*.luau')):
            for found, body in re.findall(r'^models\.(\w+) = \{(.*?)^\}', open(path).read(), re.S | re.M):
                if re.search(r'collide = \{\s*\{', body):
                    HOLDS.add(found)
    return name in HOLDS


# --- the models ------------------------------------------------------------------------------------------------------

def mesh_name(name):
    """A mesh's name in its pack: Roblox takes no mesh named with more than 50 characters (Import 3D leaves it out)."""
    return name[:50]


# parts that are looked INTO (a shaft, a hollow, a socket): their walls face inwards on purpose
INNER = re.compile(r'hole|void|pit|gap|abyss|sky|day|beam|ray|crack|mouth|deep0')


def turn_out(ob):
    """Turns the closed solids of a mesh that came inside out (Roblox draws a mesh from its front only, Blender both
    sides, so nobody saw it in a render). Open sheets are left: tools/studio/sort_imports.luau draws those both ways."""
    P = np.array([tuple(x.co) for x in ob.data.vertices])
    ob.data.calc_loop_triangles()
    F = np.array([tuple(x.vertices) for x in ob.data.loop_triangles])
    face_of = {}
    for x, f in zip(ob.data.loop_triangles, F.tolist()):
        face_of[tuple(f)] = x.polygon_index
    wrong = set()
    for T in pieces(P, F):
        if closed(P, T) and judge(P, T) < 0 and np.ptp(P[T.ravel()], axis=0).min() >= 0.05:
            wrong.update(face_of[tuple(f)] for f in T.tolist())
    if wrong:
        me = ob.data
        normal = {(p.index, me.loops[i].vertex_index): -me.corner_normals[i].vector if p.index in wrong
                  else me.corner_normals[i].vector.copy() for p in me.polygons for i in p.loop_indices}
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bm.faces.ensure_lookup_table()
        bmesh.ops.reverse_faces(bm, faces=[bm.faces[i] for i in sorted(wrong)])
        bm.to_mesh(ob.data)
        bm.free()
        me.normals_split_custom_set([normal[p.index, me.loops[i].vertex_index] for p in me.polygons for i in p.loop_indices])
    return len(wrong)


def load(theme):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    models, objects = {}, []
    for path in sorted(glob.glob(os.path.join(ART, PACKS[theme], 'cave_*.glb'))):
        name = os.path.basename(path)[:-4]
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=path)
        models[name] = []
        for ob in sorted(set(bpy.data.objects) - before, key=lambda o: o.name):
            if ob.type != 'MESH' or len(ob.data.polygons) == 0:
                bpy.data.objects.remove(ob)  # an empty node (a rock with no dark layer)
                continue
            assert re.fullmatch(re.escape(name) + r'_\w+__\w+', ob.name), f'{path}: node {ob.name}'
            whole, short = ob.name, mesh_name(ob.name)
            ob.name = ob.data.name = short
            assert ob.name == short, f'{path}: two meshes named {short}'
            if not INNER.search(whole[len(name) + 1:].rsplit('__', 1)[0]):
                turned = turn_out(ob)
                if turned:
                    print(f'  turned right side out: {short}, {turned} faces')
            mw = np.array(ob.matrix_world)
            v = np.array([tuple(x.co) for x in ob.data.vertices])
            v = v @ mw[:3, :3].T + mw[:3, 3]
            ob.data.calc_loop_triangles()
            t = v[np.array([tuple(x.vertices) for x in ob.data.loop_triangles])]
            bsdf = next(n for n in ob.data.materials[0].node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            col = bsdf.inputs['Base Color'].default_value
            part, material = whole[len(name) + 1:].rsplit('__', 1)
            models[name].append({'name': ob.name, 'part': part, 'material': material, 'v': v, 't': t,
                                 'color': '#%02X%02X%02X' % tuple(srgb(c) for c in col[:3])})
            objects.append(ob)
    return models, objects


def write_models(theme, models):
    parts, none, limit = SOLID[theme]
    low_name, low_z = LOW.get(theme, (None, None))
    out = ['--!strict', f'-- Generated by tools/kit/cave_models.py from art/zespol/jaskinie/{PACKS[theme]}. Do not edit.',
           'local models: { [string]: any } = {}']
    count = 0
    for name, meshes in models.items():
        out.append(f'models.{name} = {{')
        out.append('\t\tmeshes = {')
        for m in meshes:
            lo, hi = m['v'].min(axis=0), m['v'].max(axis=0)
            row = [f'n = {quote(m["name"])}', f'part = {quote(m["part"])}', f'c = {vec((lo + hi) / 2)}',
                   f's = {vec(np.maximum(hi - lo, 0.05))}', f'color = {quote(m["color"])}', f'm = {quote(m["material"])}']
            clear, fx = of(CLEAR, theme, name, m['part']), of(FX, theme, name, m['part'])
            if clear:
                row.append(f't = {num(clear)}')
            if fx:
                row.append(f'fx = {quote(fx)}')
            out.append('\t\t\t{ ' + ', '.join(row) + ' } :: any,')
        out.append('\t\t},')
        solid = [m['t'] for m in meshes if re.fullmatch(parts, m['part'])]
        found = BOXES.get(name, [])
        if not found and solid and not re.search(none, name):
            low = low_z if low_name and re.search(low_name, name) else None
            found = boxes(np.concatenate(solid), limit, low)
        count += len(found)
        if found:
            HOLDS.add(name)
        out.append('\t\tcollide = {')
        out += [f'\t\t\t{vec(b)},' for b in found]
        out.append('\t\t},')
        fires = list(FIRES.get(name, []))
        for m in meshes:  # one modelled flame of a camp: its particles from its middle
            lo, hi = m['v'].min(axis=0), m['v'].max(axis=0)
            if m['part'] == 'fire' and max(hi[0] - lo[0], hi[1] - lo[1]) <= 6:
                fires.append((lo + hi) / 2)
        if fires:
            out.append('\t\tfires = { ' + ', '.join(vec(p) for p in fires) + ' },')
        out.append('} :: any')
        print(f'  {name}: {len(meshes)} meshes, {sum(len(m["t"]) for m in meshes)} tris, {len(found)} boxes')
    out.append('return models')
    write(os.path.join(DATA, 'Models', theme + '.luau'), out)


def write_pack(theme, objects):
    name = f'cave_pack_{theme}_01'
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.5))
    marker = bpy.context.active_object
    marker.name = marker.data.name = name + '__ref'
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objects + [marker]:
        ob.select_set(True)
    path = os.path.join(OUT, name + '.glb')
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True,
                              export_apply=True, export_materials='EXPORT')
    print(f'GLB {path}: {len(objects)} meshes, {os.path.getsize(path) / 1e6:.2f} MB')


# --- the maps --------------------------------------------------------------------------------------------------------

def map_point(e, s, p):
    """The map point of a model's point (Logic/CaveModels.point)."""
    x, y, z = p[0] * s[0], p[1] * s[1], p[2] * s[2]
    c, n = math.cos(math.radians(e.get('rot', 0))), math.sin(math.radians(e.get('rot', 0)))
    return e['p'][0] + x * c - y * n, e['p'][1] + z, e['p'][2] - x * n - y * c


def hang(lone, place):
    """The lights of an entry without a model go to the nearest placement, in its own frame."""
    for l in lone['lights']:
        at = [a + b for a, b in zip(lone['p'], (l['p'][0], l['p'][2], -l['p'][1]))]
        e = min(place, key=lambda q: math.dist(q['p'], at))
        s = e.get('s', 1)
        s = s if isinstance(s, list) else [s, s, s]
        c, n = math.cos(math.radians(e.get('rot', 0))), math.sin(math.radians(e.get('rot', 0)))
        dx, dy, dz = (a - b for a, b in zip(at, e['p']))
        p = [(dx * c - dz * n) / s[0], (-dx * n - dz * c) / s[1], dy / s[2]]
        assert math.dist(map_point(e, s, p), at) < 0.01
        e['lights'].append(dict(l, p=p))


# 2026-12-24 (screenshots of the game): Roblox shows the rooms far darker than Blender did (floors at 5-20 of 255), so
# the drawn light is lifted in its own hue: the ambient light and the ground colours to a least luminance, and a soft
# fill light over the middle of every room (Logic/CaveModels.fills).
AMBIENT, OUTDOOR, GROUND = 0.36, 0.24, 0.09
FILL = {'frostpeak_cave': 0.8, 'frostpeak_grotto': 0.8, 'meadows_cave': 0.66}
DARK = {'frostpeak_cave': 0.04}  # the ground stays darker here: the monsters are of the ice's own colour
PALE = {'frostpeak_cave': 0.27, 'frostpeak_grotto': 0.27}  # ice and snow throw more of it back


def lift(color, least, soft=False):
    rgb = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    lum = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    if lum >= least:
        return color
    if soft:  # the darker of two dark grounds stays the darker one
        least *= 0.6 + 0.4 * lum / least
    lin = [min(c * least / lum, 1) for c in lin]
    rgb = [c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055 for c in lin]
    return '#' + ''.join(f'{round(c * 255):02X}' for c in rgb)


def write_map(map_id, known):
    folder, theme, replaces = MAPS[map_id]
    place = json.load(open(os.path.join(ART, folder, 'place.json')))
    light = json.load(open(os.path.join(ART, folder, 'light.json')))
    lone = [e for e in place if 'glb' not in e]  # a light of its own: hung on the nearest model
    place = [dict(e, lights=list(e.get('lights', []))) for e in place if 'glb' in e]
    for e in lone:
        hang(e, [q for q in place if q.get('lod') != 'fine'])
    paints, posts, life, rows = {}, [], [], []
    for e in place:
        posts += e.get('posts', [])
        name = os.path.basename(e['glb'])[:-4]
        assert name in known, f'{map_id}: no model {name}'
        s = e.get('s', 1)
        s = s if isinstance(s, list) else [s, s, s]
        assert min(s) > 0, f'{map_id}: {name} mirrored'
        row = [f'model = {quote(name)}', f'p = {vec(e["p"])}', f'rot = {num(e.get("rot", 0))}', f's = {vec(s)}']
        if e.get('paint'):
            key = json.dumps(e['paint'], sort_keys=True)
            row.append(f'paint = {paints.setdefault(key, len(paints) + 1)}')
        if e.get('lod') == 'fine' and not holds(name):  # never an invisible wall at low detail
            row.append('fine = true')
        fine = 'fine = true' in row
        points = [] if fine else LIFE.get(name, [])
        for kind, x, y, z, r in points[:1] if s[0] < 0.55 else points:
            p, q = map_point(e, s, (x, y, z)), kind + 'Small' if s[0] < 0.55 else kind
            life.append(f'\t\t{{ kind = {quote(q)}, x = {num(p[0])}, y = {num(p[1])}, z = {num(p[2])}, r = {num(r * s[0])} }},')
        if e.get('lights'):
            row.append('lights = { ' + ', '.join(
                f'{{ p = {vec(l["p"])}, color = {quote(l["c"])}, range = {num(l["range"])}, brightness = {num(l["b"])}'
                + (f', tag = {quote(LIGHT_FX[name])}' if name in LIGHT_FX and l['c'] != DAYLIGHT else '') + ' }'
                for l in e['lights']) + ' }')
        rows.append('\t\t{ ' + ', '.join(row) + ' } :: any,')
    packs = ['cave_pack_rocks_01', f'cave_pack_{theme}_01']
    out = ['--!strict', f'-- Generated by tools/kit/cave_models.py from art/zespol/jaskinie/{folder}. Do not edit.', 'return {']
    out.append('\tpacks = { ' + ', '.join(map(quote, packs)) + ' },')
    out.append('\treplaces = { ' + ', '.join(map(quote, replaces)) + ' },')
    if map_id in STILL:
        out.append('\tstill = { ' + ', '.join(map(quote, STILL[map_id])) + ' },')
    if life:
        out += ['\tlife = {'] + life + ['\t},']
    ambient = PALE.get(map_id, AMBIENT)
    light['ambient'] = lift(light['ambient'], ambient)
    light['outdoorAmbient'] = lift(light['outdoorAmbient'], ambient * OUTDOOR / AMBIENT)
    light['colors'] = {k: lift(v, DARK.get(map_id, GROUND), True) for k, v in light['colors'].items()}
    out.append(f'\tfill = {{ color = {quote(lift(light["ambient"], 0.6))}, brightness = {num(FILL.get(map_id, 1.1))} }},')
    a = light['atmosphere']
    out.append('\tlight = {')
    for k in ('ambient', 'outdoorAmbient', 'fogColor', 'tint'):
        out.append(f'\t\t{k} = {quote(light[k])},')
    for k in ('fogEnd', 'saturation'):
        if k in light:
            out.append(f'\t\t{k} = {num(light[k])},')
    out.append(f'\t\tatmosphere = {{ density = {num(a["density"])}, haze = {num(a["haze"])}, glare = {num(a["glare"])}, '
               f'color = {quote(a["color"])}, decay = {quote(a["decay"])} }},')
    out.append('\t},')
    out.append('\tterrainColors = { ' + ', '.join(f'{k} = {quote(v)}' for k, v in light['colors'].items()) + ' },')
    out.append('\tpaints = {')
    for key in paints:
        out.append('\t\t{ ' + ', '.join(f'{k} = {{ color = {quote(v[0])}, m = {quote(v[1])} }}'
                                        for k, v in json.loads(key).items()) + ' } :: any,')
    out.append('\t},')
    out.append('\tposts = { ' + ', '.join(vec(p) for p in posts) + ' },')
    out.append('\tplace = {')
    out += rows
    out += ['\t},', '}']
    write(os.path.join(DATA, 'Maps', map_id + '.luau'), out)
    print(f'{map_id}: {len(rows)} placements, {len(paints)} paints, {len(posts)} posts')


def write(path, lines):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', help='themes, comma separated (the maps are always written)')
    ap.add_argument('--no-glb', action='store_true')
    a = ap.parse_args()
    for theme in (a.only.split(',') if a.only else PACKS):
        print(theme)
        models, objects = load(theme)
        write_models(theme, models)
        if not a.no_glb:
            write_pack(theme, objects)
    HOLDS.clear()  # the maps read every theme's written data
    known = {os.path.basename(p)[:-4] for d in PACKS.values() for p in glob.glob(os.path.join(ART, d, 'cave_*.glb'))}
    for map_id in MAPS:
        write_map(map_id, known)


if __name__ == '__main__':  # tools/kit/boss_halls.py takes the helpers
    main()
