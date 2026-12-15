--!strict
-- The bar of a boss's channel to break (S134, shared since S149b by the dungeon boss bar and the world boss panel
-- Hud/WorldBossPanel): the share of the damage that breaks it already dealt (fill), the seconds left (text). `Channel`
-- is the `channel` of the state branch ({ id, endsAt, need, done }) or nil (the bar hides); `Now` the clock the
-- branch's `endsAt` is measured in.
-- HUD R02 hud.cel (P2): drawn by Components/CastLine as its "channel" kind (purple, the spell's name, "BREAK IT" by
-- the seconds); `Boss` names the boss whose attack names the spell (Logic/BossCast.nameKeys), else "Spell".

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local BossCast = require(ReplicatedStorage.Shared.Logic.BossCast)
local CastLine = require(script.Parent.CastLine)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local Text = require(script.Parent.Parent.Text)

type UsedAs<T> = Fusion.UsedAs<T>

export type Props = {
	Channel: UsedAs<any>,
	Now: UsedAs<number>,
	Boss: UsedAs<string?>?, -- R02: the boss id (the spell's name)
	Position: UsedAs<UDim2>?,
	Size: UsedAs<UDim2>?,
	LayoutOrder: number?,
	Name: string?,
	ZIndex: number?,
	Visible: UsedAs<boolean>?,
}

-- The name of channel `id` of boss `bossId` (the first key that exists), or "Spell".
local function spellName(use: Fusion.Use, bossId: string?, id: string?): string
	for _, key in BossCast.nameKeys(bossId, id, nil) do
		if Locale.has(key) then
			return Text.get(use, key)
		end
	end
	return Text.get(use, "hud.cast.channel")
end

local function ChannelBar(scope: Fusion.Scope<typeof(Fusion)>, props: Props): Instance
	local cast = scope:Computed(function(use): CastLine.Cast?
		local channel = use(props.Channel)
		if type(channel) ~= "table" then
			return nil
		end
		local boss: string? = if props.Boss ~= nil then use(props.Boss :: any) else nil
		return {
			name = spellName(use, boss, if type(channel.id) == "string" then channel.id else nil),
			kind = "channel",
			endsAt = tonumber(channel.endsAt) or 0,
			need = tonumber(channel.need) or 1,
			done = tonumber(channel.done) or 0,
		}
	end)
	return CastLine(scope, {
		Name = props.Name or "ChannelBar",
		Cast = cast,
		Now = props.Now,
		Position = props.Position,
		Size = props.Size,
		LayoutOrder = props.LayoutOrder,
		ZIndex = props.ZIndex,
		Visible = props.Visible,
	})
end

return ChannelBar
