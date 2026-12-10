-- Classic look: 3D studs on the bricks and a 2007-style hint bar.
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")

local STUD_SIZE = Vector3.new(0.15, 0.6, 0.6) -- cylinders point along X
local STUD_STAGE_RANGE = 1 -- only draw studs this many stages away, to avoid lag
local HINT_TIME = 4

local player = Players.LocalPlayer
local stageValue = player:WaitForChild("leaderstats"):WaitForChild("Stage") :: IntValue

-- Studs ----------------------------------------------------------------------

type StudSet = { folder: Folder, connection: RBXScriptConnection }

local studSets: { [BasePart]: StudSet } = {}

local studTemplate = Instance.new("Part")
studTemplate.Name = "Stud"
studTemplate.Shape = Enum.PartType.Cylinder
studTemplate.Size = STUD_SIZE
studTemplate.Material = Enum.Material.Plastic
studTemplate.Anchored = true
studTemplate.CanCollide = false
studTemplate.CanTouch = false
studTemplate.CanQuery = false
studTemplate.CastShadow = false

local studsFolder = Instance.new("Folder")
studsFolder.Name = "Studs"
studsFolder.Parent = workspace

local function addStuds(part: BasePart)
	local folder = Instance.new("Folder")
	folder.Name = part.Name

	local columns = math.floor(part.Size.X)
	local rows = math.floor(part.Size.Z)
	local height = part.Size.Y / 2 + STUD_SIZE.X / 2
	for column = 1, columns do
		for row = 1, rows do
			local offset = Vector3.new(column - (columns + 1) / 2, height, row - (rows + 1) / 2)
			local stud = studTemplate:Clone()
			stud.Color = part.Color
			stud.Transparency = part.Transparency
			stud.CFrame = part.CFrame * CFrame.new(offset) * CFrame.Angles(0, 0, math.rad(90))
			stud.Parent = folder
		end
	end
	folder.Parent = studsFolder

	studSets[part] = {
		folder = folder,
		-- Disappearing bricks take their studs with them
		connection = part:GetPropertyChangedSignal("Transparency"):Connect(function()
			for _, stud in folder:GetChildren() do
				(stud :: BasePart).Transparency = part.Transparency
			end
		end),
	}
end

local function removeStuds(part: BasePart)
	local studSet = studSets[part]
	if studSet then
		studSets[part] = nil
		studSet.connection:Disconnect()
		studSet.folder:Destroy()
	end
end

local function updateStuds(part: BasePart)
	-- Parts live in folders named Stage01, Stage02, ...
	local stage = part.Parent and tonumber(string.match(part.Parent.Name, "^Stage(%d+)$"))
	local isNear = stage ~= nil and math.abs(stage - stageValue.Value) <= STUD_STAGE_RANGE

	if isNear and not studSets[part] then
		addStuds(part)
	elseif not isNear then
		removeStuds(part)
	end
end

local function updateAllStuds()
	for _, part in CollectionService:GetTagged("Studded") do
		updateStuds(part)
	end
end

CollectionService:GetInstanceAddedSignal("Studded"):Connect(updateStuds)
CollectionService:GetInstanceRemovedSignal("Studded"):Connect(removeStuds)
stageValue.Changed:Connect(updateAllStuds)
updateAllStuds()

-- Hint bar -------------------------------------------------------------------

local gui = Instance.new("ScreenGui")
gui.Name = "HintGui"
gui.ResetOnSpawn = false

local hintLabel = Instance.new("TextLabel")
hintLabel.Size = UDim2.new(1, 0, 0, 28)
hintLabel.BackgroundColor3 = Color3.new(0, 0, 0)
hintLabel.BackgroundTransparency = 0.3
hintLabel.BorderSizePixel = 0
hintLabel.Font = Enum.Font.Legacy
hintLabel.TextColor3 = Color3.new(1, 1, 1)
hintLabel.TextSize = 18
hintLabel.Visible = false
hintLabel.Parent = gui

gui.Parent = player:WaitForChild("PlayerGui")

local hintCount = 0

local function showHint()
	local text = player:GetAttribute("Hint")
	if not text then
		return
	end

	hintCount += 1
	local thisHint = hintCount
	hintLabel.Text = text
	hintLabel.Visible = true

	task.wait(HINT_TIME)
	if hintCount == thisHint then
		hintLabel.Visible = false
	end
end

player:GetAttributeChangedSignal("Hint"):Connect(showHint)
showHint()
