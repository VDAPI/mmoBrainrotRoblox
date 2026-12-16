--!strict
-- 2026-12-15 pvp_ochrona (audit pvp_strefy P2): taking the novice shield off for good. A press on the shield (the
-- portrait's PvP dot on PC, the PvP button on a touch screen) asks first in a danger dialog; the server writes
-- character.pvp.noviceOff (PvpService, DropNoviceShield) and the dot turns back to the zone's state.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Modal = require(script.Parent.Components.Modal)
local Net = require(ReplicatedStorage.Shared.Net)
local Sounds = require(script.Parent.Sounds)
local Text = require(script.Parent.Text)

local NoviceShield = {}

function NoviceShield.confirm(showModal: ((Modal.Spec) -> ())?)
	if not showModal then
		return
	end
	Sounds.play("click")
	showModal({
		Title = Text.now("pvp.novice.dropTitle"),
		Message = Text.now("pvp.novice.dropMessage", { level = Config.PvpProtection.noviceLevel }),
		ConfirmText = Text.now("pvp.novice.drop"),
		CancelText = Text.now("common.cancel"),
		Variant = "danger",
		OnConfirm = function(): (boolean, string?)
			local ok, err = Net.Invoke("DropNoviceShield")
			if ok then
				return true, nil
			end
			return false, Text.now(err or "error.internal")
		end,
	})
end

return NoviceShield
