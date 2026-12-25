--!strict
-- A preview figure that stands like the character in the game and plays a tried-on gesture (owner 2026-12-09, the
-- wardrobe: "the previews glitch"): the wardrobe showed a frozen copy of the character caught in whatever it was doing
-- (mid-stride, astride a mount, mid-swing). A ViewportFrame solves no joints, so this places every part itself, from
-- the root outwards, once a frame:
--   * the body's joints (a Motor6D, or the AnimationConstraint of the avatar joints) at rest plus a pose turned into
--     their Transform by Anim/JointPose, as Controllers/AnimationController poses the characters in the world;
--   * welds (accessories, the held weapon, the swinging kit cloth) at their frames;
--   * weld constraints (kit pieces, garments, the face) at the offset they were built with.
-- The pose: the held weapon's rest grip (Data/WeaponLooks.REST_POSES, the game's own), a slow breath, and a tried-on
-- gesture (Data/Emotes through Logic/SkillPose) played again and again with a short rest between.
-- Of two joints between the same parts the AnimationConstraint wins (the avatar joint upgrade; AnimationController's
-- jointRank does the same). PreviewRig.prepare puts the kit's swinging cloth back at rest before the figure is shown.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local ArmFrames = require(ReplicatedStorage.Shared.Util.ArmFrames)
local ClothSway = require(ReplicatedStorage.Shared.Logic.ClothSway)
local Emotes = require(ReplicatedStorage.Shared.Data.Emotes)
local HandFit = require(ReplicatedStorage.Shared.Logic.HandFit)
local JointPose = require(script.Parent.JointPose)
local SkillPose = require(ReplicatedStorage.Shared.Logic.SkillPose)
local TwoHands = require(ReplicatedStorage.Shared.Logic.TwoHands)
local WeaponLooks = require(ReplicatedStorage.Shared.Data.WeaponLooks)

local PreviewRig = {}

type Pose = { [string]: { number } }

type Link = {
	p0: BasePart,
	p1: BasePart,
	c0: CFrame,
	c1: CFrame,
	joint: string?, -- the posed joint it is (a JointPose.NAMES key)
	rot: CFrame, -- the joint's own frame
	back: boolean, -- placed from p1: p0 = p1 * c1 * T^-1 * c0^-1
}

export type Rig = {
	-- a gesture played again and again (nil stops it); `fromStart` plays the same one again from its beginning
	play: (emoteId: string?, fromStart: boolean?) -> (),
	-- start-R02 kreator: a motion (Data/SkillMotions format) played once from its start, then the rest pose again
	-- (`class`: whose skill it is, Logic/HandFit.skillLine)
	playOnce: (motion: SkillPose.Motion, class: string?) -> (),
	stop: () -> (),
}

local BREATH = 3.6 -- seconds per breath
local GAP = 0.9 -- seconds at rest between two plays of a gesture
local LOOP_FOR = 3.2 -- seconds a looping gesture keeps its loop in the preview
local GRIP_BLEND = 0.3 -- seconds the weapon's grip takes to come back after a gesture (REST_BLEND in the world)

local JOINT_OF: { [string]: string } = {}
for joint, names in JointPose.NAMES do
	for _, name in names do
		JOINT_OF[name] = joint
	end
end

-- Every link between two parts of `model`, in the order that places each part once from the root outwards.
local function linksOf(model: Model, root: BasePart): { Link }
	local animated: { Link } = {} -- AnimationConstraints first: they win over a Motor6D between the same parts
	local links: { Link } = {}
	for _, item in model:GetDescendants() do
		if item:IsA("JointInstance") then
			local j = item :: JointInstance
			local p0, p1 = j.Part0, j.Part1
			if p0 and p1 and j.Enabled then
				table.insert(links, {
					p0 = p0,
					p1 = p1,
					c0 = j.C0,
					c1 = j.C1,
					joint = if item:IsA("Motor6D") then JOINT_OF[item.Name] else nil,
					rot = j.C0.Rotation,
					back = false,
				})
			end
		elseif item:IsA("AnimationConstraint") then
			local c = item :: AnimationConstraint
			local a0, a1 = c.Attachment0, c.Attachment1
			local p0 = if a0 then a0.Parent else nil
			local p1 = if a1 then a1.Parent else nil
			if c.Enabled and a0 and a1 and p0 and p1 and p0:IsA("BasePart") and p1:IsA("BasePart") then
				table.insert(animated, {
					p0 = p0 :: BasePart,
					p1 = p1 :: BasePart,
					c0 = a0.CFrame,
					c1 = a1.CFrame,
					joint = JOINT_OF[item.Name],
					rot = a0.CFrame.Rotation,
					back = false,
				})
			end
		elseif item:IsA("WeldConstraint") then
			local w = item :: WeldConstraint
			local p0, p1 = w.Part0, w.Part1
			if p0 and p1 and w.Enabled then
				table.insert(links, {
					p0 = p0,
					p1 = p1,
					c0 = p0.CFrame:ToObjectSpace(p1.CFrame),
					c1 = CFrame.identity,
					joint = nil,
					rot = CFrame.identity,
					back = false,
				})
			end
		end
	end
	table.move(links, 1, #links, #animated + 1, animated)
	local placed: { [BasePart]: boolean } = { [root] = true }
	local order: { Link } = {}
	local open = animated
	local moved = true
	while moved do
		moved = false
		local waiting: { Link } = {}
		for _, link in open do
			local has0, has1 = placed[link.p0], placed[link.p1]
			if has0 and not has1 then
				placed[link.p1] = true
				table.insert(order, link)
				moved = true
			elseif has1 and not has0 then
				link.back = true
				placed[link.p0] = true
				table.insert(order, link)
				moved = true
			elseif not has0 and not has1 then
				table.insert(waiting, link)
			end
		end
		open = waiting
	end
	return order
end

local function typeOf(model: Model, slot: string): string?
	local held = model:FindFirstChild(slot)
	local kind = if held then held:GetAttribute("WeaponType") else nil
	return if type(kind) == "string" then kind else nil
end

-- The rest grip of what the figure holds (as in AnimationController), the hands fitted to it, nil without a weapon or
-- an off-hand.
local function gripOf(model: Model, weapon: string?): Pose?
	local pose: Pose? = WeaponLooks.hold(weapon, typeOf(model, "VaelthornOffhand"))
	return if pose and weapon then TwoHands.fit(pose, weapon, ArmFrames.of(model)) else pose
end

-- The grip (at `share`) and a breath at `clock` seconds: the chest rises a little, the head and the arms follow.
local function basePose(grip: Pose?, share: number, clock: number): Pose
	local s = math.sin(clock * 2 * math.pi / BREATH)
	local out: Pose = {
		waist = { -1.1 * s, 0, 0 },
		neck = { 0.7 * s, 0, 0 },
		lShoulder = { 0, 0, -1.2 * s },
		rShoulder = { 0, 0, 1.2 * s },
	}
	if grip and share > 0 then
		for joint, a in grip do
			local b = out[joint] or { 0, 0, 0 }
			out[joint] = {
				(a[1] or 0) * share + (b[1] or 0),
				(a[2] or 0) * share + (b[2] or 0),
				(a[3] or 0) * share + (b[3] or 0),
			}
		end
	end
	return out
end

-- Before `model` goes into a viewport: its swinging cloth back at its own C0 (a copy of the character was caught
-- mid-swing) and untagged, so Controllers/ClothController leaves the copy alone.
function PreviewRig.prepare(model: Model)
	for _, item in model:GetDescendants() do
		if item:HasTag(ClothSway.TAG) then
			local rest = item:GetAttribute(ClothSway.REST)
			if typeof(rest) == "CFrame" and item:IsA("Weld") then
				(item :: Weld).C0 = rest
			end
			item:RemoveTag(ClothSway.TAG)
		end
	end
end

-- Poses `model` (in a viewport, every part anchored) every frame until stopped; nil without a root.
function PreviewRig.start(model: Model): Rig?
	local root = model:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") then
		return nil
	end
	local order = linksOf(model, root)
	local r6 = model:FindFirstChild("Torso") ~= nil and model:FindFirstChild("UpperTorso") == nil
	local weapon = typeOf(model, "VaelthornWeapon")
	local wrist = if r6 then nil else HandFit.joint(weapon)
	local grip = if r6 then nil else gripOf(model, weapon)
	local onceLine: HandFit.Line? = nil
	local clock = 0
	local gripShare = 1
	local emote: Emotes.Emote? = nil
	local once: SkillPose.Motion? = nil -- start-R02 kreator: a motion played a single time
	local started = 0

	local function apply(base: Pose, over: Pose?, weight: number)
		for _, link in order do
			local t = CFrame.identity
			local key = link.joint
			if key then
				local b = base[key]
				local o = if over then over[key] else nil
				if b then
					t = JointPose.transform(key, b, link.rot, r6, base)
				end
				if o and over then
					if key == wrist and weapon then
						o = HandFit.wrist(weapon, o, weight, if once then onceLine else nil)
					end
					t = t:Lerp(CFrame.identity, weight) * JointPose.transform(key, o, link.rot, r6, over)
				end
			end
			if link.back then
				link.p0.CFrame = link.p1.CFrame * link.c1 * t:Inverse() * link.c0:Inverse()
			else
				link.p1.CFrame = link.p0.CFrame * link.c0 * t * link.c1:Inverse()
			end
		end
	end

	local function step(dt: number)
		clock += dt
		local over: Pose? = nil
		local weight = 0
		local playing = emote
		local single = once
		if single then
			local t = clock - started
			if t <= SkillPose.duration(single, nil) then
				local p, w, done = SkillPose.sample(single, t, nil)
				if not done then
					over, weight = p :: any, w
				end
			else
				once = nil
			end
		elseif playing then
			local motion = playing.motion
			local loopUntil = if motion.loop then LOOP_FOR else nil
			local duration = SkillPose.duration(motion, loopUntil)
			local t = clock - started
			if t > duration + GAP then
				started = clock
				t = 0
			end
			if t <= duration then
				local p, w, done = SkillPose.sample(motion, t, { loopUntil = loopUntil })
				if not done then
					over, weight = p :: any, w
				end
			end
		end
		-- the grip gives way to a gesture and settles back after it (as in the world)
		local want = if over then 0 else 1
		local rate = if dt > 0 then dt / GRIP_BLEND else 1
		gripShare = if want > gripShare then math.min(want, gripShare + rate) else math.max(want, gripShare - rate)
		apply(basePose(grip, gripShare, clock), over, weight)
	end

	step(0)
	local connection = RunService.RenderStepped:Connect(function(dt: number)
		if model.Parent then
			step(dt)
		end
	end)

	return {
		play = function(emoteId: string?, fromStart: boolean?)
			local found = if emoteId then Emotes.get(emoteId) else nil
			if found ~= emote or fromStart then
				emote = found
				once = nil
				started = clock
			end
		end,
		playOnce = function(motion: SkillPose.Motion, class: string?)
			once = motion
			onceLine = HandFit.skillLine(class)
			started = clock
		end,
		stop = function()
			connection:Disconnect()
		end,
	}
end

return PreviewRig
