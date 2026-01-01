# ================================================
# MANIM ANIMATION API - QUICK TEST EXAMPLES
# ================================================
# Copy and paste these commands one by one in PowerShell
# Server must be running: python main.py
# API Docs: http://localhost:8000/docs
# ================================================


# ==== HEALTH CHECK ====
Invoke-RestMethod -Uri "http://localhost:8000/health" -Method GET


# ==== 1. CREATE ANIMATION (Flowchart) ====
$body = '{"owner_id":"user123","input_text":"Create a flowchart: Start -> Validate Input -> Decision (Valid? Yes->Process, No->Error) -> End","diagram_type":"flowchart","category":"flowchart","generate_video":false,"engine":"manim"}'
Invoke-RestMethod -Uri "http://localhost:8000/animations" -Method POST -Body $body -ContentType "application/json"


# ==== 2. CREATE ANIMATION (Sequence Diagram) ====
$body = '{"owner_id":"user123","input_text":"Create a sequence diagram showing: User sends request to Server, Server queries Database, Database returns data, Server sends response to User","diagram_type":"sequence","category":"sequence","generate_video":false,"engine":"manim"}'
Invoke-RestMethod -Uri "http://localhost:8000/animations" -Method POST -Body $body -ContentType "application/json"


# ==== 3. CREATE ANIMATION (Architecture) ====
$body = '{"owner_id":"user123","input_text":"Create an architecture diagram with 3 layers: Frontend (React, Next.js) -> API Gateway -> Backend Services (Auth, Users, Orders) -> Database","diagram_type":"architecture","category":"architecture","generate_video":false,"engine":"manim"}'
Invoke-RestMethod -Uri "http://localhost:8000/animations" -Method POST -Body $body -ContentType "application/json"


# ==== 4. LIST ALL JOBS ====
Invoke-RestMethod -Uri "http://localhost:8000/animations?owner_id=user123" -Method GET | ConvertTo-Json -Depth 5


# ==== 5. GET JOB STATUS (replace JOB_ID) ====
# $jobId = "your-job-id-here"
# Invoke-RestMethod -Uri "http://localhost:8000/jobs/$jobId" -Method GET


# ==== 6. GET VERSION DETAILS (replace JOB_ID) ====
# Invoke-RestMethod -Uri "http://localhost:8000/jobs/$jobId/versions/v1" -Method GET | ConvertTo-Json


# ==== 7. CREATE NEW VERSION WITH FEEDBACK (replace JOB_ID) ====
# $feedbackBody = '{"feedback":"Use brighter colors and larger text. Add smooth transitions between elements.","generate_video":false}'
# Invoke-RestMethod -Uri "http://localhost:8000/jobs/$jobId/versions" -Method POST -Body $feedbackBody -ContentType "application/json"


# ==== 8. ADD FEW-SHOT EXAMPLE ====
$exampleBody = @'
{
    "owner_id": "user123",
    "input_text": "Create a simple neural network visualization",
    "manim_code": "from manim import *\n\nclass GeneratedScene(Scene):\n    def construct(self):\n        # Input layer\n        input_neurons = VGroup(*[Circle(radius=0.3, color=BLUE) for _ in range(3)])\n        input_neurons.arrange(DOWN, buff=0.5)\n        input_neurons.shift(LEFT * 3)\n        \n        # Hidden layer\n        hidden_neurons = VGroup(*[Circle(radius=0.3, color=GREEN) for _ in range(4)])\n        hidden_neurons.arrange(DOWN, buff=0.5)\n        \n        # Output layer\n        output_neurons = VGroup(*[Circle(radius=0.3, color=RED) for _ in range(2)])\n        output_neurons.arrange(DOWN, buff=0.5)\n        output_neurons.shift(RIGHT * 3)\n        \n        self.play(Create(input_neurons), Create(hidden_neurons), Create(output_neurons))\n        self.wait(2)",
    "diagram_type": "architecture",
    "category": "neural_network"
}
'@
Invoke-RestMethod -Uri "http://localhost:8000/examples" -Method POST -Body $exampleBody -ContentType "application/json"


# ==== 9. LIST EXAMPLES ====
Invoke-RestMethod -Uri "http://localhost:8000/examples?owner_id=user123" -Method GET | ConvertTo-Json -Depth 5


# ==== 10. INTERACTIVE TEST WORKFLOW ====
# Run this to do a full test cycle:

function Test-FullWorkflow {
    Write-Host "`n🎬 Starting Full API Test Workflow...`n" -ForegroundColor Cyan
    
    # Step 1: Create animation
    Write-Host "1️⃣ Creating animation job..." -ForegroundColor Yellow
    $body = '{"owner_id":"test_user","input_text":"Create a simple animation showing a circle transforming into a square, then into a triangle","diagram_type":"generic","generate_video":false,"engine":"manim"}'
    $result = Invoke-RestMethod -Uri "http://localhost:8000/animations" -Method POST -Body $body -ContentType "application/json"
    $jobId = $result.job_id
    Write-Host "   Job ID: $jobId" -ForegroundColor Green
    Write-Host "   Status: $($result.status)" -ForegroundColor Green
    
    # Step 2: Wait and check status
    Write-Host "`n2️⃣ Waiting for processing..." -ForegroundColor Yellow
    Start-Sleep -Seconds 5
    $status = Invoke-RestMethod -Uri "http://localhost:8000/jobs/$jobId" -Method GET
    Write-Host "   Status: $($status.status)" -ForegroundColor Green
    Write-Host "   Stage: $($status.current_stage)" -ForegroundColor Green
    
    # Step 3: Get version details
    Write-Host "`n3️⃣ Getting generated code..." -ForegroundColor Yellow
    $version = Invoke-RestMethod -Uri "http://localhost:8000/jobs/$jobId/versions/v1" -Method GET
    Write-Host "   Code generated: $($version.manim_code.Length) characters" -ForegroundColor Green
    
    # Step 4: Create new version with feedback
    Write-Host "`n4️⃣ Creating v2 with feedback..." -ForegroundColor Yellow
    $feedbackBody = '{"feedback":"Add color transitions: blue circle -> green square -> red triangle. Make animations slower.","generate_video":false}'
    $v2 = Invoke-RestMethod -Uri "http://localhost:8000/jobs/$jobId/versions" -Method POST -Body $feedbackBody -ContentType "application/json"
    Write-Host "   Version: $($v2.version_id)" -ForegroundColor Green
    
    # Step 5: Wait and get v2
    Start-Sleep -Seconds 5
    $v2Details = Invoke-RestMethod -Uri "http://localhost:8000/jobs/$jobId/versions/v2" -Method GET
    Write-Host "   V2 Status: $($v2Details.status)" -ForegroundColor Green
    
    Write-Host "`n✅ Workflow completed!`n" -ForegroundColor Cyan
    Write-Host "Generated Manim Code (v2):" -ForegroundColor Magenta
    Write-Host $v2Details.manim_code
}

# Run the workflow:
# Test-FullWorkflow
