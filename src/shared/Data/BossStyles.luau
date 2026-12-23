--!strict
-- The registry of the bosses' own animation styles: each boss lives in his own file since 2026-12-23 (Data/GrimrokStyle,
-- MorvaneStyle, AzgorStyle, HrimvaldStyle; Vaelgrath is the `wyvern` of Data/BipedStyles, Data/VaelgrathStyle). They play
-- on the biped template (Logic/BipedMotion, client/Anim/BipedRig); Data/BipedStyles registers these
-- styles by the boss's id (Data/MonsterAssets `motion`); the conventions are that file's (keys in the segments A, S,
-- F, R of a timeline whose strike ends exactly on the server's hit, distances in leg lengths). What a boss adds:
-- * `boss` (Data/BipedStyles.BossLayer): the weight of its walk (the mocap walk at full weight however slow a giant's
--   stride, the pelvis dropping after each footfall onto planted feet), a stance never quite let go out of the fight,
--   a slow head scan, deep breathing, the enraged and shielded stances, how little a hit stirs a big cast, its roars;
-- * channels (`channel`): the blow held for the run's `hold` (keys in segment "H": a spiral pours out, a breath sweeps,
--   bombs and javelins fly one after another), the body turning with the cast (the run's `turn`);
-- * a leap (`leap`) flying the boss's own arc (Data/BossMotions arc) over its last part to where the server lands it;
-- * meta controls in keys: `tremble` (a gathering strain), `spin` (the whirlwind's turns), `air` (a hop).
-- Every attack of Data/Bosses and every pattern of Data/BossMotions maps to an action (`abilities`); a roar into each
-- phase, the rage, the stagger of a broken channel and a long death (the look's clone plays it on, MonsterViewController).

local AzgorStyle = require("./AzgorStyle")
local GrimrokStyle = require("./GrimrokStyle")
local HrimvaldStyle = require("./HrimvaldStyle")
local MorvaneStyle = require("./MorvaneStyle")

local BossStyles = {}

BossStyles.STYLES = {
	grimrok = GrimrokStyle :: any,
	morvane = MorvaneStyle,
	azgor = AzgorStyle,
	hrimvald = HrimvaldStyle,
} :: { [string]: any }

-- The states AnimLab `mob <id> <state>` shows for a boss besides Data/BipedStyles' (`boss <id> <attack or pattern>`
-- shows the rest by their server timing).
BossStyles.LAB_STATES = {
	"chop",
	"hack",
	"overhead",
	"sweep",
	"whirlwind",
	"splitter",
	"boulder",
	"axeThrow",
	"axeFan",
	"bombs",
	"rage",
	"stagger",
	"dismiss",
	"soulOrbs",
	"soulVolley",
	"curse",
	"deathRing",
	"soulReap",
	"brand",
	"requiem",
	"spiral",
	"hew",
	"rend",
	"smash",
	"flameWall",
	"meteor",
	"inferno",
	"eruption",
	"volcano",
	"fireballs",
	"magma",
	"fist",
	"backfist",
	"hammer",
	"fistSlam",
	"stomp",
	"spikes",
	"avalanche",
	"shatter",
	"winter",
	"shardRain",
	"javelins",
	"walls",
	"leap",
	"enraged",
	"shielded",
}

return BossStyles
