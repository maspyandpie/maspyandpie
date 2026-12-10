-- EP01 v3 director (LocalScript in StarterPlayerScripts). Viral re-cut: midnight-bus rule, 22 shots.
-- Recording controls (workspace attributes): Run (number, new value = new take), StartShot, EndShot, Slow,
-- Durations (comma list), Settle (seconds), WaitCapture + CaptureOn (handshake), FlashTime, Rotate (camera rolled 90deg).
local RS = game:GetService("ReplicatedStorage")
local TS = game:GetService("TweenService")
local Players = game:GetService("Players")
local Lighting = game:GetService("Lighting")
local SG = game:GetService("StarterGui")
local plr = Players.LocalPlayer
local cam = workspace.CurrentCamera

pcall(function() SG:SetCoreGuiEnabled(Enum.CoreGuiType.All, false) end)
pcall(function() SG:SetCore("TopbarEnabled", false) end)
local gui = Instance.new("ScreenGui"); gui.IgnoreGuiInset = true; gui.ResetOnSpawn = false; gui.DisplayOrder = 100
gui.Parent = plr:WaitForChild("PlayerGui")
local cover = Instance.new("Frame"); cover.Size = UDim2.fromScale(1, 1); cover.BackgroundColor3 = Color3.new(0, 0, 0)
cover.BorderSizePixel = 0; cover.Parent = gui

local char = plr.Character or plr.CharacterAdded:Wait()
task.wait(1)
for _, p in ipairs(char:GetDescendants()) do if p:IsA("BasePart") then p.Anchored = true; p.Transparency = 1 end end
char:PivotTo(CFrame.new(0, -300, 0))
cam.CameraType = Enum.CameraType.Scriptable

local SLOW = 1
local ROT = false
local D = {}
local stage = Instance.new("Folder"); stage.Name = "Stage"; stage.Parent = workspace
local castSrc = RS:WaitForChild("Cast")
local A = {idle = 507766388, walk = 913402848, run = 913376220, sit = 2506281703, point = 507770453,
	wave = 507770239, zwalk = 616168032, zidle = 616158929, zrun = 616163682}
local BASE = {walk = 8, run = 16, zwalk = 4, zrun = 13}
local V = Vector3.new

-- ground finding (ignore stage, camera body, baseplate and vehicles)
local rayParams = RaycastParams.new(); rayParams.FilterType = Enum.RaycastFilterType.Exclude
local basePlate = workspace:FindFirstChild("Baseplate")
local ignoreList = {stage, char, basePlate}
for _, m in ipairs(workspace:GetDescendants()) do
	if m:IsA("Model") and (m.Name:find("Sedan") or m.Name:find("SUV") or m.Name:find("SchoolBus") or m.Name:find("PoliceCar")
		or m.Name:find("Truck") or m.Name:find("Ambulance") or m.Name:find("DinerCar")) then table.insert(ignoreList, m) end
end
rayParams.FilterDescendantsInstances = ignoreList
local function groundY(x, z, sy)
	local best
	for _, o in ipairs({{0, 0}, {0.8, 0}, {-0.8, 0}, {0, 0.8}, {0, -0.8}, {1.6, 0}, {-1.6, 0}, {0, 1.6}, {0, -1.6}}) do
		local r = workspace:Raycast(V(x + o[1], sy or 60, z + o[2]), V(0, -150, 0), rayParams)
		if r and r.Instance ~= basePlate and (not best or r.Position.Y > best) then best = r.Position.Y end
	end
	return best or 2.0
end

-- actors
local actors = {}
local function actor(name, srcName)
	local src = castSrc:FindFirstChild(srcName or name)
	if not src then warn("missing cast " .. tostring(srcName or name)); return nil end
	local m = src:Clone(); m.Name = name; m.Parent = stage
	local hum = m:FindFirstChildOfClass("Humanoid")
	hum.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	local hrp = m:FindFirstChild("HumanoidRootPart")
	for _, p in ipairs(m:GetDescendants()) do
		if p:IsA("BasePart") then p.CanCollide = false; p.CanQuery = false end
		if p:IsA("BallSocketConstraint") then p.Enabled = false end
	end
	hrp.Anchored = true
	for _, s in ipairs({Enum.HumanoidStateType.FallingDown, Enum.HumanoidStateType.Ragdoll, Enum.HumanoidStateType.Physics,
		Enum.HumanoidStateType.Freefall, Enum.HumanoidStateType.Seated}) do pcall(function() hum:SetStateEnabled(s, false) end) end
	local tx, tz = m:GetAttribute("TiltX"), m:GetAttribute("TiltZ")
	if tx then
		local neck = m:FindFirstChild("Neck", true)
		if neck and neck:IsA("Motor6D") then neck.C0 = neck.C0 * CFrame.Angles(math.rad(tx), 0, math.rad(tz)) end
		local waist = m:FindFirstChild("Waist", true)
		if waist and waist:IsA("Motor6D") then waist.C0 = waist.C0 * CFrame.Angles(math.rad(-10), 0, 0) end
	end
	local animator = hum:FindFirstChildOfClass("Animator") or Instance.new("Animator", hum)
	local cf, size = m:GetBoundingBox()
	local head = m:FindFirstChild("Head")
	local a = {m = m, hum = hum, hrp = hrp, animator = animator, tracks = {}, head = head,
		fc = head and head:FindFirstChildOfClass("FaceControls"),
		off = hrp.Position.Y - (cf.Position.Y - size.Y / 2),
		hoff = head and (head.Position.Y - hrp.Position.Y) or 2}
	actors[name] = a
	hrp.CFrame = CFrame.new(0, -500, 0)
	return a
end
local function H(a) return a.hrp.Position + V(0, a.hoff, 0) end
local function hide(a) if a then a.hrp.CFrame = CFrame.new(math.random(-50, 50), -500, 0) end end
local function place(a, x, z, lx, lz, sy, yAdd)
	if not a then return end
	a.yAdd = yAdd or 0
	local y = groundY(x, z, sy) + a.off + a.yAdd
	a.hrp.CFrame = CFrame.lookAt(V(x, y, z), V(lx, y, lz))
end
local function play(a, anim, speed)
	if not a then return end
	for _, t in ipairs(a.tracks) do t:Stop(0.15 * SLOW) end
	local an = Instance.new("Animation"); an.AnimationId = "rbxassetid://" .. A[anim]
	local t = a.animator:LoadAnimation(an)
	t.Looped = anim ~= "point"
	t:Play(0.15 * SLOW)
	t:AdjustSpeed((speed or 1) / SLOW)
	a.tracks = {t}; a.anim = anim
	return t
end
local function move(a, x, z, dur, keepFacing, sy)
	if not a then return end
	local cur = a.hrp.CFrame
	local y = groundY(x, z, sy) + a.off + (a.yAdd or 0)
	local target = V(x, y, z)
	local dir = V(x - cur.X, 0, z - cur.Z)
	local goal
	if keepFacing or dir.Magnitude < 0.01 then
		goal = CFrame.new(target) * (cur - cur.Position)
	else
		a.hrp.CFrame = CFrame.lookAt(cur.Position, cur.Position + dir)
		goal = CFrame.lookAt(target, target + dir)
	end
	TS:Create(a.hrp, TweenInfo.new(dur, Enum.EasingStyle.Linear), {CFrame = goal}):Play()
	local base = a.anim and BASE[a.anim]
	if base and a.tracks[1] and dur > 0 then
		local v = (V(x, 0, z) - V(cur.X, 0, cur.Z)).Magnitude / (dur / SLOW)
		local sp = math.clamp(v / base, 0.45, 1.8)
		if a.tracks[1].Speed < 0 then sp = -sp end
		a.tracks[1]:AdjustSpeed(sp / SLOW)
	end
end
-- turn in place (dur in story seconds); snap=true uses a sharp Back easing
local function turn(a, lx, lz, dur, snap)
	if not a then return end
	local p = a.hrp.Position
	local goal = CFrame.lookAt(p, V(lx, p.Y, lz))
	TS:Create(a.hrp, TweenInfo.new(math.max(0.001, dur * SLOW), snap and Enum.EasingStyle.Back or Enum.EasingStyle.Sine, Enum.EasingDirection.Out), {CFrame = goal}):Play()
end
local function eyes(a, on)
	if not a then return end
	for _, d in ipairs(a.m:GetDescendants()) do
		if d.Name == "GlowEye" then d.Transparency = on and 0 or 1 end
		if d:IsA("PointLight") and d.Parent and d.Parent.Name == "Head" then d.Enabled = on end
	end
end

-- facial expressions (dynamic heads)
local FACES = {
	neutral = {},
	fear = {JawDrop = 0.2, LeftEyeUpperLidRaiser = 0.9, RightEyeUpperLidRaiser = 0.9, LeftInnerBrowRaiser = 1, RightInnerBrowRaiser = 1, Corrugator = 0.6, LeftLipStretcher = 0.8, RightLipStretcher = 0.8},
	shock = {JawDrop = 0.8, LeftEyeUpperLidRaiser = 1, RightEyeUpperLidRaiser = 1, LeftOuterBrowRaiser = 1, RightOuterBrowRaiser = 1, LeftInnerBrowRaiser = 1, RightInnerBrowRaiser = 1, LeftLowerLipDepressor = 0.5, RightLowerLipDepressor = 0.5},
	decide = {LeftBrowLowerer = 1, RightBrowLowerer = 1, Corrugator = 0.5, LeftEyeClosed = 0.3, RightEyeClosed = 0.3, LipPresser = 0.9, LeftLipCornerDown = 0.5, RightLipCornerDown = 0.5, ChinRaiser = 0.4},
	creepy = {LeftLipCornerPuller = 1, RightLipCornerPuller = 1, LeftCheekRaiser = 1, RightCheekRaiser = 1, LeftEyeClosed = 0.4, RightEyeClosed = 0.4, LeftBrowLowerer = 0.9, RightBrowLowerer = 0.9, LeftDimpler = 0.8, RightDimpler = 0.8, JawDrop = 0.12, LeftUpperLipRaiser = 0.4, RightUpperLipRaiser = 0.4},
	reading = {EyesLookDown = 1, LeftInnerBrowRaiser = 0.8, RightInnerBrowRaiser = 0.8, Corrugator = 0.5, LeftLipCornerDown = 0.4, RightLipCornerDown = 0.4},
	blank = {LeftEyeUpperLidRaiser = 0.4, RightEyeUpperLidRaiser = 0.4, JawDrop = 0.1},
}
local FACE_KEYS = {}
for _, p in pairs(FACES) do for k in pairs(p) do FACE_KEYS[k] = true end end
local function face(a, name, dur)
	if not a or not a.fc then return end
	local p = FACES[name] or {}
	local goal = {}
	for k in pairs(FACE_KEYS) do goal[k] = p[k] or 0 end
	if dur and dur > 0 then
		TS:Create(a.fc, TweenInfo.new(dur * SLOW, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), goal):Play()
	else
		for k, v in pairs(goal) do pcall(function() a.fc[k] = v end) end
	end
end

-- camera (optionally rolled 90 degrees so the vertical frame uses the full window height)
local DOF = Lighting:FindFirstChildOfClass("DepthOfFieldEffect")
local function camCF(p, l)
	local cf = CFrame.lookAt(p, l)
	if ROT then cf = cf * CFrame.Angles(0, 0, math.rad(-90)) end
	return cf
end
local function setFov(fov)
	if ROT then
		local vs = cam.ViewportSize
		local aspect = vs.X / math.max(1, vs.Y)
		cam.FieldOfView = math.deg(2 * math.atan(math.tan(math.rad(fov) / 2) / aspect))
	else
		cam.FieldOfView = fov
	end
end
local function shot(p1, l1, p2, l2, dur, fov, style, dir)
	cam.CameraType = Enum.CameraType.Scriptable
	setFov(fov or 60)
	cam.CFrame = camCF(p1, l1)
	if DOF then
		local dist = ((p2 or p1) - (l2 or l1)).Magnitude
		if dist < 25 then
			DOF.Enabled = true; DOF.FocusDistance = dist; DOF.InFocusRadius = math.max(2.5, dist * 0.4)
			DOF.FarIntensity = 0.5; DOF.NearIntensity = 0
		else
			DOF.Enabled = false
		end
	end
	if p2 then
		TS:Create(cam, TweenInfo.new(dur, style or Enum.EasingStyle.Sine, dir or Enum.EasingDirection.InOut), {CFrame = camCF(p2, l2)}):Play()
	end
end

-- lighting: one cold night look for the whole film
local ATM = Lighting:FindFirstChildOfClass("Atmosphere")
local CC = Lighting:FindFirstChildOfClass("ColorCorrectionEffect")
local BLOOM = Lighting:FindFirstChildOfClass("BloomEffect")
local function night()
	Lighting.ClockTime = 0.2
	Lighting.OutdoorAmbient = Color3.fromRGB(78, 90, 135)
	Lighting.Ambient = Color3.fromRGB(44, 48, 76)
	Lighting.ExposureCompensation = 0.15
	if ATM then ATM.Density = 0.38; ATM.Offset = 0.1; ATM.Haze = 1.8; ATM.Glare = 0
		ATM.Color = Color3.fromRGB(80, 92, 130); ATM.Decay = Color3.fromRGB(30, 36, 60) end
	if CC then CC.TintColor = Color3.fromRGB(205, 218, 255); CC.Saturation = -0.1; CC.Contrast = 0.22; CC.Brightness = 0 end
	if BLOOM then BLOOM.Intensity = 0.9; BLOOM.Size = 28; BLOOM.Threshold = 1.15 end
end

-- props
local function prop(name, pos)
	local p = Instance.new("Part"); p.Name = name; p.Anchored = true; p.CanCollide = false; p.CanQuery = false
	p.Transparency = 1; p.Size = V(1, 1, 1); p.Position = pos; p.Parent = stage
	return p
end
-- warm light inside the house, revealed when the door swings open
local doorGlow = prop("DoorGlow", V(0, 5, -30.5))
local dl = Instance.new("PointLight"); dl.Range = 18; dl.Brightness = 0; dl.Color = Color3.fromRGB(255, 140, 70); dl.Parent = doorGlow
local homeGen = workspace:FindFirstChild("Maple Hollow at Dusk") and workspace["Maple Hollow at Dusk"]:FindFirstChild("North Blue Home_001")
homeGen = homeGen and homeGen:FindFirstChild("Generated")
local doorMain = homeGen and homeGen:FindFirstChild("Box_203")
local doorGlass = homeGen and homeGen:FindFirstChild("Box_205")
local doorCF0 = doorMain and doorMain.CFrame
local glassCF0 = doorGlass and doorGlass.CFrame
local hinge = doorMain and doorCF0 * CFrame.new(-doorMain.Size.X / 2, 0, 0)
local doorAngle = Instance.new("NumberValue"); doorAngle.Value = 0
doorAngle.Changed:Connect(function(v)
	if not doorMain then return end
	local rot = CFrame.Angles(0, math.rad(v), 0)
	doorMain.CFrame = hinge * rot * hinge:ToObjectSpace(doorCF0)
	if doorGlass then doorGlass.CFrame = hinge * rot * hinge:ToObjectSpace(glassCF0) end
end)
local function doorSet(angle) doorAngle.Value = angle end
local function doorSwing(angle, dur) TS:Create(doorAngle, TweenInfo.new(dur, Enum.EasingStyle.Quad, Enum.EasingDirection.InOut), {Value = angle}):Play() end

-- bus
local bi = workspace:FindFirstChild("BusInterior")
local busLights = {}
if bi then for _, d in ipairs(bi:GetDescendants()) do if d:IsA("PointLight") then table.insert(busLights, d) end end end
local function busLight(mode)
	for _, l in ipairs(busLights) do
		if mode == "red" then l.Color = Color3.fromRGB(255, 40, 30); l.Brightness = 2.2
		elseif mode == "dim" then l.Color = Color3.fromRGB(190, 205, 255); l.Brightness = 0.55
		else l.Color = Color3.fromRGB(255, 235, 200); l.Brightness = 3 end
	end
end
local clockLabel = bi and bi:FindFirstChild("Clock", true) and bi:FindFirstChild("Clock", true):FindFirstChild("Time", true)
for _, z in ipairs({20, 28}) do
	local h = Instance.new("Part"); h.Anchored = true; h.CanCollide = false; h.CanQuery = false; h.Material = Enum.Material.Neon
	h.Color = Color3.fromRGB(255, 245, 200); h.Size = V(0.3, 1.2, 1.6); h.Position = V(302.3, 4.55, z); h.Parent = stage
	local s = Instance.new("SpotLight"); s.Face = Enum.NormalId.Left; s.Range = 45; s.Angle = 60; s.Brightness = 5; s.Parent = h
end

-- cast
local Max = actor("Max")
local Leo = actor("Leo")
local Mom = actor("Mom")
local Grady = actor("Grady", "Mr Grady")
local Z = {}
for i = 1, 8 do Z[i] = actor("Z" .. i, "Zombie" .. i) end
local Patel = Z[4]
eyes(Leo, false)
-- Mom's eyes: two glowing spheres welded to her face, faded in on cue
local momEyes = {}
if Mom and Mom.head then
	local hcf = Mom.head.CFrame
	for _, sx in ipairs({-0.24, 0.24}) do
		local e = Instance.new("Part"); e.Name = "MomEye"; e.Shape = Enum.PartType.Ball; e.Size = V(0.17, 0.17, 0.17)
		e.Material = Enum.Material.Neon; e.Color = Color3.fromRGB(255, 45, 25); e.CanCollide = false; e.CanQuery = false
		e.Massless = true; e.Anchored = false; e.Transparency = 1; e.CastShadow = false
		e.CFrame = hcf * CFrame.new(sx, 0.13, -Mom.head.Size.Z / 2 + 0.03)
		local w = Instance.new("WeldConstraint"); w.Part0 = Mom.head; w.Part1 = e; w.Parent = e
		e.Parent = Mom.m
		table.insert(momEyes, e)
	end
end
local momLight = Instance.new("PointLight"); momLight.Color = Color3.fromRGB(255, 40, 20); momLight.Range = 3; momLight.Brightness = 0
if Mom and Mom.head then momLight.Parent = Mom.head end
local function momEyesOn(dur)
	for _, e in ipairs(momEyes) do TS:Create(e, TweenInfo.new(math.max(0.001, dur), Enum.EasingStyle.Quad), {Transparency = 0}):Play() end
	TS:Create(momLight, TweenInfo.new(math.max(0.001, dur)), {Brightness = 1.5}):Play()
end
local function momEyesOff() for _, e in ipairs(momEyes) do e.Transparency = 1 end; momLight.Brightness = 0 end

local function hideAll() for _, a in pairs(actors) do hide(a) end end

-- bus seating
local function seatPos(row, side)
	local m = bi and bi.Seats:FindFirstChild("Seat_" .. row .. "_" .. side)
	return m and m.Position
end
local SEAT_Y = 1.35
local function seat(a, row, side, lookWindow)
	local p = seatPos(row, side); if not p or not a then return end
	local y = p.Y + SEAT_Y
	local pos = V(p.X, y, p.Z)
	local look = lookWindow and V(side == "L" and p.X - 5 or p.X + 5, y, p.Z) or V(p.X, y, p.Z - 5)
	a.hrp.CFrame = CFrame.lookAt(pos, look)
	play(a, "sit")
end
local SEATED = {{1, 0, "L"}, {2, 0, "R"}, {3, 1, "L"}, {5, 2, "L"}, {6, 2, "R"}, {7, 3, "L"}, {8, 3, "R"}}
local function busScene(lights, facingWindow, eyesOn)
	hideAll(); night(); busLight(lights)
	if clockLabel then clockLabel.Text = eyesOn and "12:00" or "11:59" end
	for _, s in ipairs(SEATED) do
		local a = Z[s[1]]
		seat(a, s[2], s[3], facingWindow)
		eyes(a, eyesOn)
	end
	seat(Mom, 6, "L", false)
end
-- every seated zombie snaps its head to the front of the bus (towards camera)
local function snapAll(dur)
	busLight("red")
	if clockLabel then clockLabel.Text = "12:00" end
	for _, s in ipairs(SEATED) do
		local a = Z[s[1]]
		if a then
			local p = a.hrp.Position
			TS:Create(a.hrp, TweenInfo.new(math.max(0.001, dur), Enum.EasingStyle.Back, Enum.EasingDirection.Out), {CFrame = CFrame.lookAt(p, p + V(0, 0, -5))}):Play()
			eyes(a, true)
		end
	end
end
-- close-up of one seated zombie snapping round
local function snapClose(idx, side, d)
	busScene("dim", true, false)
	local a = Z[idx]
	local h = H(a)
	local sx = side == "L" and 1.25 or -1.25
	shot(h + V(sx, 0.05, -2.5), h, h + V(sx * 0.8, 0.02, -1.9), h, d, 45, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
	task.delay(d * 0.3, function() snapAll(0.12 * SLOW) end)
end

-- 22 shots
local SHOTS = {
	-- 1-3 HOOK: close-ups, heads snap round
	function(d) snapClose(1, "L", d) end,
	function(d) snapClose(2, "R", d) end,
	function(d) snapClose(3, "L", d) end,
	-- 4 HOOK wide: the whole aisle staring at camera, slow push
	function(d)
		busScene("red", false, true)
		momEyesOff(); hide(Mom)
		shot(V(600, 6.3, -21.5), V(600, 5.2, 8), V(600, 6.0, -18.5), V(600, 5.2, 8), d, 55)
	end,
	-- 5 three hours earlier: walking home at night, phones buzz
	function(d)
		hideAll(); night()
		place(Max, -72, 17, -50, 17); place(Leo, -72, 20, -50, 20)
		play(Max, "walk"); play(Leo, "walk"); face(Max, "neutral"); face(Leo, "neutral")
		move(Max, -61, 17, d); move(Leo, -61, 20, d)
		task.delay(d * 0.55, function() face(Max, "fear", 0.3) end)
		shot(V(-50, 5.6, 18.5), V(-66, 4.8, 18.5), V(-52, 5.5, 18.5), V(-63, 4.8, 18.5), d, 55)
	end,
	-- 6 Max reads the alert: fear, push in
	function(d)
		hideAll(); night()
		place(Max, -60, 17, -40, 17); play(Max, "idle"); face(Max, "fear")
		place(Leo, -60, 20, -40, 20); play(Leo, "idle")
		local h = H(Max)
		shot(h + V(4.2, 0.2, -1.0), h, h + V(2.4, 0.1, -0.6), h, d, 45)
	end,
	-- 7 Mrs Patel bursts out of her house straight at camera
	function(d)
		hideAll(); night()
		place(Patel, -72, 31, -72, 0); play(Patel, "zrun"); move(Patel, -72, 21.5, d)
		shot(V(-71.2, 4.2, 15.5), V(-72, 5.2, 26), V(-71.5, 4.4, 16.5), V(-72, 5.4, 22), d, 55, Enum.EasingStyle.Quad)
	end,
	-- 8 her glowing eyes, fast push
	function(d)
		hideAll(); night()
		place(Patel, -72, 21.5, -72, 0); play(Patel, "zidle")
		local h = H(Patel)
		shot(h + V(0, 0.15, -5), h, h + V(0, 0.05, -2.4), h, d, 42, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
	end,
	-- 9 we ran (zombies charging behind)
	function(d)
		hideAll(); night()
		place(Max, -25, 3, 10, 3); place(Leo, -25, 7, 10, 7)
		play(Max, "run"); play(Leo, "run"); face(Max, "fear"); face(Leo, "neutral")
		move(Max, 4, 3, d); move(Leo, 4, 7, d)
		for i, zz in ipairs({1, 2, 3, 5, 6}) do
			local zoff = (i - 3) * 2.6
			local lag = (i % 2) * 3
			place(Z[zz], -40 - i * 2 - lag, 5 + zoff, 10, 5 + zoff); play(Z[zz], "zrun"); move(Z[zz], -12 - i * 2 - lag, 5 + zoff, d)
			eyes(Z[zz], true)
		end
		shot(V(-15.5, 4.9, 5), V(-26, 4.4, 5), V(13.5, 4.9, 5), V(3, 4.4, 5), d, 60, Enum.EasingStyle.Linear)
	end,
	-- 10 TWIST 1: the front door creaks open by itself, warm light spills out
	function(d)
		hideAll(); night()
		doorSet(0); dl.Brightness = 0
		place(Max, -2.6, -20.5, 0, -27); place(Leo, -1.0, -19.2, 0, -27); play(Max, "idle"); play(Leo, "idle")
		face(Max, "fear")
		doorSwing(-100, d * 0.75)
		TS:Create(dl, TweenInfo.new(d * 0.75), {Brightness = 3}):Play()
		shot(V(6.2, 4.7, -19.5), V(0.4, 4.3, -27), V(5.0, 4.6, -20.8), V(0.4, 4.3, -27), d, 55)
	end,
	-- 11 Max: shock
	function(d)
		hideAll(); night(); doorSet(-100); dl.Brightness = 3
		place(Max, -2.6, -20.5, 0, -27); play(Max, "idle"); face(Max, "fear")
		task.delay(d * 0.15, function() face(Max, "shock", 0.15) end)
		local h = H(Max); local lv = Max.hrp.CFrame.LookVector
		shot(h + lv * 3.4 + V(0, 0.05, 0), h, h + lv * 2.3, h, d, 45, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
	end,
	-- 12 Max reads Mom's note (note composited in the edit)
	function(d)
		hideAll(); night(); doorSet(-100); dl.Brightness = 3
		place(Max, -2.6, -20.5, 0, -27); play(Max, "idle"); face(Max, "reading")
		local h = H(Max); local lv = Max.hrp.CFrame.LookVector
		shot(h + lv * 3.3 + V(0.2, -0.1, 0), h - V(0, 0.15, 0), h + lv * 2.6 + V(0.1, -0.1, 0), h - V(0, 0.15, 0), d, 45)
	end,
	-- 13 Leo's creepy smile, fast push
	function(d)
		hideAll(); night(); doorSet(-100); dl.Brightness = 3
		place(Leo, -1.0, -19.2, -6, -15); play(Leo, "idle"); face(Leo, "neutral")
		task.delay(d * 0.2, function() face(Leo, "creepy", 0.6) end)
		local h = H(Leo); local lv = Leo.hrp.CFrame.LookVector
		shot(h + lv * 4.4 + V(0, 0.1, 0), h, h + lv * 2.2 + V(0, 0.05, 0), h, d, 42, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
	end,
	-- 14 hiding behind the car; zombies pass close, one stops and sniffs
	function(d)
		hideAll(); night()
		place(Max, -53.5, 13.6, -53.5, 0, nil, -0.9); place(Leo, -50, 13.6, -50, 0, nil, -0.9)
		play(Max, "idle"); play(Leo, "idle"); face(Max, "fear"); face(Leo, "blank")
		for i, zz in ipairs({2, 3, 5, 6}) do
			local zx = -34 - i * 5
			place(Z[zz], zx, 1.8 - (i % 2) * 2.6, -90, 2); play(Z[zz], "zwalk"); move(Z[zz], zx - 20, 1.8 - (i % 2) * 2.6, d)
			eyes(Z[zz], true)
		end
		place(Z[1], -39, 3.2, -90, 3.2); play(Z[1], "zwalk"); eyes(Z[1], true)
		move(Z[1], -47.5, 3.2, d * 0.45)
		task.delay(d * 0.45, function()
			play(Z[1], "zidle")
			turn(Z[1], -50, 13.6, 0.12, true)
			task.delay(d * 0.2, function() turn(Z[1], -46, 13.6, 0.08) end)
			task.delay(d * 0.3, function() turn(Z[1], -51, 13.6, 0.08) end)
		end)
		shot(V(-44.0, 4.6, 16.8), V(-51, 4.3, 3), V(-44.6, 4.5, 16.2), V(-50.5, 4.3, 3), d, 55)
	end,
	-- 15 TWIST 2: it comes round the car to Leo... Leo points... it walks away
	function(d)
		hideAll(); night()
		place(Max, -53.5, 13.6, -50, 13.6, nil, -0.9); place(Leo, -50, 13.6, -44, 12, nil, -0.9)
		play(Max, "idle"); play(Leo, "idle"); face(Max, "fear"); face(Leo, "creepy")
		place(Z[1], -41, 3, -46, 12); play(Z[1], "zwalk"); eyes(Z[1], true); move(Z[1], -45.7, 12.6, d * 0.35)
		task.delay(d * 0.32, function() play(Leo, "point") end)
		task.delay(d * 0.38, function() play(Z[1], "zidle") end)
		task.delay(d * 0.6, function() play(Z[1], "zwalk"); move(Z[1], -37, 1, d * 0.42) end)
		task.delay(d * 0.5, function() face(Max, "shock", 0.15) end)
		shot(V(-47.9, 5.3, 20.6), V(-47.9, 4.7, 12), V(-47.9, 5.1, 19.6), V(-47.9, 4.7, 12), d, 62)
	end,
	-- 16 Max backs away from his brother
	function(d)
		hideAll(); night()
		place(Max, -53.5, 13.6, -50, 13.6, nil, -0.9); place(Leo, -50, 13.6, -53.5, 13.6, nil, -0.9)
		play(Leo, "idle"); face(Leo, "creepy"); play(Max, "walk", -0.6); face(Max, "shock")
		move(Max, -56.5, 14.4, d * 0.7, true)
		task.delay(d * 0.7, function() play(Max, "idle") end)
		shot(V(-50.2, 5.5, 19.5), V(-54.5, 4.9, 13.8), V(-51.2, 5.3, 18.5), V(-55.2, 4.9, 14), d, 55)
	end,
	-- 17 midnight: the bus stops, Mr Grady waves them in
	function(d)
		hideAll(); night()
		place(Grady, 316, 34, 300, 55); play(Grady, "wave"); face(Grady, "creepy")
		place(Max, 299, 60, 305, 44); place(Leo, 302.5, 60, 308, 44)
		play(Max, "walk"); play(Leo, "walk"); face(Max, "fear"); move(Max, 304, 46, d); move(Leo, 307.5, 46, d)
		shot(V(294, 7.5, 68), V(314, 5, 30), V(297, 6.8, 63), V(314, 5, 30), d, 55)
	end,
	-- 18 aisle: everyone perfectly still (dim, readable faces)
	function(d)
		busScene("dim", true, false); momEyesOff()
		shot(V(600, 6.4, -21.5), V(600, 5.0, 8), V(600, 6.1, -17.5), V(600, 5.0, 8), d, 55)
	end,
	-- 19 TWIST 3: the clock hits twelve, every head snaps round
	function(d)
		busScene("dim", true, false); momEyesOff()
		task.delay(d * 0.18, function() snapAll(0.12 * SLOW) end)
		shot(V(600, 6.3, -20.5), V(600, 5.0, 8), V(600, 6.0, -16.5), V(600, 5.0, 8), d, 55, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
	end,
	-- 20 Leo's eyes ignite, fast push
	function(d)
		busScene("red", false, true); momEyesOff()
		place(Leo, 600, -12, 600, -30, 6); play(Leo, "idle"); face(Leo, "creepy"); eyes(Leo, false)
		task.delay(d * 0.2, function() eyes(Leo, true) end)
		local h = H(Leo)
		shot(h + V(0, 0.15, -5), h, h + V(0, 0.05, -2.2), h, d, 40, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
	end,
	-- 21 Mom in the last seat, eyes slowly light up
	function(d)
		busScene("red", false, true); momEyesOff()
		face(Mom, "blank")
		task.delay(d * 0.25, function() momEyesOn(d * 0.5) end)
		local h = H(Mom)
		shot(h + V(0.15, 0.25, -2.6), h, h + V(0.1, 0.15, -2.0), h, d, 42)
	end,
	-- 22 Max: it stopped for me. Snaps round to camera, determined.
	function(d)
		busScene("red", false, true)
		place(Max, 600, -16.5, 600, 10, 6); play(Max, "idle"); face(Max, "fear")
		task.delay(d * 0.2, function() turn(Max, 600, -30, 0.14, true); face(Max, "decide", 0.2) end)
		local h = H(Max)
		shot(h + V(0, 0.15, -4), h, h + V(0, 0.05, -2.3), h, d, 42, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
	end,
}

cover.Visible = true
local ready = Instance.new("BoolValue"); ready.Name = "DirectorReady"; ready.Parent = workspace
local function resetState()
	busLight("normal"); doorSet(0); dl.Brightness = 0; momEyesOff()
	if clockLabel then clockLabel.Text = "11:59" end
	for i = 1, 8 do eyes(Z[i], true) end
	eyes(Leo, false)
	for _, a in pairs(actors) do
		for _, t in ipairs(a.tracks) do t:Stop(0) end; a.tracks = {}; a.yAdd = 0
		face(a, "neutral")
	end
	hideAll()
end
local lastRun = nil
while true do
	while not (workspace:GetAttribute("Run") and workspace:GetAttribute("Run") ~= lastRun) do task.wait(0.05) end
	lastRun = workspace:GetAttribute("Run")
	workspace:SetAttribute("Started", nil); workspace:SetAttribute("Done", nil)
	cover.BackgroundColor3 = Color3.new(0, 0, 0); cover.Visible = true
	local durStr = workspace:GetAttribute("Durations")
	if durStr then local i = 0; for v in string.gmatch(durStr, "[^,]+") do i += 1; D[i] = tonumber(v) end end
	ROT = workspace:GetAttribute("Rotate") and true or false
	local START = workspace:GetAttribute("StartShot") or 1
	local STOP = workspace:GetAttribute("EndShot") or START
	resetState()
	-- pre-position the shot and let the lighting settle (local lights fade in over several seconds)
	SLOW = 0.02
	SHOTS[START](0.02); task.wait(0.1)
	local settle = workspace:GetAttribute("Settle")
	if settle and settle > 0 then task.wait(settle) end
	resetState()
	SLOW = workspace:GetAttribute("Slow") or 1
	workspace:SetAttribute("Started", true)
	if workspace:GetAttribute("WaitCapture") then
		local t0 = os.clock()
		while workspace:GetAttribute("CaptureOn") ~= lastRun and os.clock() - t0 < 60 do task.wait(0.03) end
		task.wait(0.4)
	end
	cover.BackgroundColor3 = Color3.new(1, 1, 1)
	task.wait(SLOW > 1 and (workspace:GetAttribute("FlashTime") or 1.0) or 0.3)
	cover.Visible = false; cover.BackgroundColor3 = Color3.new(0, 0, 0)
	for i = START, STOP do
		local dd = (D[i] or 2) * SLOW
		local t0 = os.clock()
		SHOTS[i](dd)
		local left = dd - (os.clock() - t0)
		if left > 0 then task.wait(left) end
	end
	cover.Visible = true
	workspace:SetAttribute("Done", true)
end
