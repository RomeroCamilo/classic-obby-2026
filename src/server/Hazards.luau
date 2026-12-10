-- Brings the tagged parts of the map to life.
local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local getTouchingPlayer = require(script.Parent.getTouchingPlayer)

local FADE_TIME = 1
local HIDDEN_TIME = 2.5

local Hazards = {}

local function setupKill(part: BasePart)
	part.Touched:Connect(function(hit)
		local _, humanoid = getTouchingPlayer(hit)
		if humanoid then
			humanoid.Health = 0
		end
	end)
end

local function setupConveyor(part: BasePart)
	-- An anchored part with a velocity pushes whatever stands on it.
	part.AssemblyLinearVelocity = part:GetAttribute("Velocity")
end

local function setupFadeBrick(part: BasePart)
	local busy = false

	part.Touched:Connect(function(hit)
		if busy or not getTouchingPlayer(hit) then
			return
		end
		busy = true

		local tween = TweenService:Create(part, TweenInfo.new(FADE_TIME, Enum.EasingStyle.Linear), { Transparency = 1 })
		tween:Play()
		tween.Completed:Wait()
		part.CanCollide = false

		task.wait(HIDDEN_TIME)
		part.Transparency = 0
		part.CanCollide = true
		busy = false
	end)
end

local function setupMover(part: BasePart)
	local origin = part.Position
	local travel: Vector3 = part:GetAttribute("Travel")
	local period: number = part:GetAttribute("Period")

	local attachment = Instance.new("Attachment")
	attachment.Parent = part

	-- Moved by physics (not by setting CFrame) so players ride along with it.
	local position = Instance.new("AlignPosition")
	position.Mode = Enum.PositionAlignmentMode.OneAttachment
	position.Attachment0 = attachment
	position.MaxForce = math.huge
	position.Responsiveness = 200
	position.Position = origin
	position.Parent = part

	local orientation = Instance.new("AlignOrientation")
	orientation.Mode = Enum.OrientationAlignmentMode.OneAttachment
	orientation.Attachment0 = attachment
	orientation.RigidityEnabled = true
	orientation.CFrame = part.CFrame.Rotation
	orientation.Parent = part

	part.CustomPhysicalProperties = PhysicalProperties.new(10, 1, 0)
	part.Anchored = false
	part:SetNetworkOwner(nil)

	local startTime = os.clock()
	RunService.PreSimulation:Connect(function()
		local angle = (os.clock() - startTime) / period * 2 * math.pi
		position.Position = origin + travel * (0.5 - 0.5 * math.cos(angle))
	end)
end

local function setupSpinner(part: BasePart)
	-- Hinges turn around their attachments' X axis, so point that straight up.
	local upright = CFrame.Angles(0, 0, math.rad(90))

	local pivot = Instance.new("Attachment")
	pivot.Name = "SpinnerPivot"
	pivot.Parent = workspace.Terrain
	pivot.WorldCFrame = part.CFrame * upright

	local attachment = Instance.new("Attachment")
	attachment.CFrame = upright
	attachment.Parent = part

	local hinge = Instance.new("HingeConstraint")
	hinge.Attachment0 = pivot
	hinge.Attachment1 = attachment
	hinge.ActuatorType = Enum.ActuatorType.Motor
	hinge.MotorMaxTorque = math.huge
	hinge.AngularVelocity = part:GetAttribute("Speed")
	hinge.Parent = part

	part.Anchored = false
	part:SetNetworkOwner(nil)
end

local SETUP = {
	Kill = setupKill,
	Conveyor = setupConveyor,
	FadeBrick = setupFadeBrick,
	Mover = setupMover,
	Spinner = setupSpinner,
}

function Hazards.start()
	for tag, setup in SETUP do
		for _, part in CollectionService:GetTagged(tag) do
			if part:IsDescendantOf(workspace) then
				setup(part)
			end
		end
	end
end

return Hazards
