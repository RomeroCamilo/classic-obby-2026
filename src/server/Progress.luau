-- Spawning, checkpoints, falling, the leaderboard and saving.
local CollectionService = game:GetService("CollectionService")
local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")

local getTouchingPlayer = require(script.Parent.getTouchingPlayer)

local RESPAWN_DELAY = 1
local FALL_DISTANCE = 25 -- studs below your checkpoint before you reset

type Session = {
	stage: number,
	wins: number,
	canSave: boolean, -- false if loading failed, so we never overwrite a real save
	spawned: boolean, -- false while a character is still being placed
	stageValue: IntValue,
	winsValue: IntValue,
}

local Progress = {}

local checkpoints: { [number]: SpawnLocation } = {}
local sessions: { [Player]: Session } = {}
local pendingSaves = 0

-- Saving needs a published game (and "Studio Access to API Services" when
-- testing in Studio). Without it the obby still works, it just won't save.
local storeOk, store = pcall(function()
	return DataStoreService:GetDataStore("ClassicObbyProgress_v1")
end)
if not storeOk then
	warn("[Obby] Progress will not be saved:", store)
end

local function keyFor(player: Player): string
	return "player_" .. player.UserId
end

local function setStage(player: Player, session: Session, stage: number)
	session.stage = stage
	session.stageValue.Value = stage

	local name = checkpoints[stage]:GetAttribute("StageName")
	if stage == #checkpoints then
		player:SetAttribute("Hint", "You win! Congratulations, " .. player.DisplayName .. "!")
	else
		player:SetAttribute("Hint", "Stage " .. stage .. ": " .. name)
	end
end

local function spawnCharacter(player: Player)
	local session = sessions[player]
	while session and sessions[player] == session do
		session.spawned = false
		player.RespawnLocation = checkpoints[session.stage]

		local ok, err = pcall(function()
			player:LoadCharacterAsync()
		end)
		if ok then
			session.spawned = true
			return
		end

		warn("[Obby] Could not spawn", player.Name, err)
		task.wait(1)
	end
end

local function onCharacterAdded(player: Player, character: Model)
	local humanoid = character:WaitForChild("Humanoid") :: Humanoid
	humanoid.Died:Once(function()
		task.wait(RESPAWN_DELAY)
		if player.Character == character then
			spawnCharacter(player)
		end
	end)
end

local function onPlayerAdded(player: Player)
	if sessions[player] then
		return
	end

	local leaderstats = Instance.new("Folder")
	leaderstats.Name = "leaderstats"

	local stageValue = Instance.new("IntValue")
	stageValue.Name = "Stage"
	stageValue.Value = 1
	stageValue.Parent = leaderstats

	local winsValue = Instance.new("IntValue")
	winsValue.Name = "Wins"
	winsValue.Parent = leaderstats

	local session: Session = {
		stage = 1,
		wins = 0,
		canSave = false,
		spawned = false,
		stageValue = stageValue,
		winsValue = winsValue,
	}
	sessions[player] = session
	leaderstats.Parent = player

	player.CharacterAdded:Connect(function(character)
		onCharacterAdded(player, character)
	end)

	if storeOk then
		local ok, data = pcall(function()
			return store:GetAsync(keyFor(player))
		end)
		if sessions[player] ~= session then
			return -- left while loading
		end
		if ok then
			session.canSave = true
			if type(data) == "table" then
				session.stage = math.clamp(data.stage or 1, 1, #checkpoints)
				session.wins = data.wins or 0
				winsValue.Value = session.wins
			end
		else
			warn("[Obby] Could not load progress for", player.Name, data)
		end
	end

	setStage(player, session, session.stage)
	spawnCharacter(player)
end

local function endSession(player: Player)
	local session = sessions[player]
	sessions[player] = nil
	if not session or not session.canSave then
		return
	end

	pendingSaves += 1
	local ok, err = pcall(function()
		store:SetAsync(keyFor(player), { stage = session.stage, wins = session.wins })
	end)
	pendingSaves -= 1
	if not ok then
		warn("[Obby] Could not save progress for", player.Name, err)
	end
end

local function setupCheckpoint(checkpoint: SpawnLocation, stage: number)
	checkpoint.Touched:Connect(function(hit)
		local player = getTouchingPlayer(hit)
		local session = player and sessions[player]
		-- Only move forward. Skipping a pad is fine, so nobody gets stuck.
		if not player or not session or not session.spawned or stage <= session.stage then
			return
		end

		setStage(player, session, stage)
		if stage == #checkpoints then
			session.wins += 1
			session.winsValue.Value = session.wins
		end
	end)
end

local function setupRestart(part: BasePart)
	part.Touched:Connect(function(hit)
		local player = getTouchingPlayer(hit)
		local session = player and sessions[player]
		if not player or not session or not session.spawned or session.stage ~= #checkpoints then
			return
		end

		setStage(player, session, 1)
		spawnCharacter(player)
	end)
end

local function resetFallenPlayers()
	for player, session in sessions do
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
		local humanoid = character and character:FindFirstChildOfClass("Humanoid")
		if not session.spawned or not root or not humanoid or humanoid.Health <= 0 then
			continue
		end

		if root.Position.Y < checkpoints[session.stage].Position.Y - FALL_DISTANCE then
			humanoid.Health = 0
		end
	end
end

function Progress.start()
	for _, checkpoint in CollectionService:GetTagged("Checkpoint") do
		if checkpoint:IsDescendantOf(workspace) then
			checkpoints[checkpoint:GetAttribute("Stage")] = checkpoint
		end
	end
	assert(#checkpoints > 0, "[Obby] No checkpoints found. Is the Obby folder in Workspace?")

	for stage, checkpoint in checkpoints do
		setupCheckpoint(checkpoint, stage)
	end
	for _, part in CollectionService:GetTagged("Restart") do
		setupRestart(part)
	end

	Players.PlayerAdded:Connect(onPlayerAdded)
	Players.PlayerRemoving:Connect(endSession)
	for _, player in Players:GetPlayers() do
		task.spawn(onPlayerAdded, player)
	end

	game:BindToClose(function()
		for player in table.clone(sessions) do
			task.spawn(endSession, player)
		end
		while pendingSaves > 0 do
			task.wait()
		end
	end)

	task.spawn(function()
		while true do
			task.wait(0.1)
			resetFallenPlayers()
		end
	end)

	print(`[Obby] Ready with {#checkpoints - 1} stages`)
end

return Progress
