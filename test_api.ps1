# ============================================
# Manim Animation API - Test Examples
# ============================================
# Run these commands in PowerShell to test all endpoints
# Make sure the server is running: python main.py

# ============================================
# 1. CREATE ANIMATION JOB (POST /animations)
# ============================================
# Creates a new job with initial version (v1)

$createBody = @{
    owner_id = "user123"
    input_text = "Create a flowchart showing: Start -> Process Data -> Decision (Yes leads to Success, No leads to Retry) -> End"
    diagram_type = "flowchart"
    category = "flowchart"
    generate_video = $false
    engine = "manim"
} | ConvertTo-Json

$animation = Invoke-RestMethod -Uri "http://localhost:8000/animations" -Method POST -Body $createBody -ContentType "application/json"
Write-Host "=== 1. CREATE ANIMATION ===" -ForegroundColor Green
$animation | ConvertTo-Json
$jobId = $animation.job_id
Write-Host "Job ID: $jobId`n"

# Wait for processing
Start-Sleep -Seconds 5

# ============================================
# 2. GET JOB STATUS (GET /jobs/{job_id})
# ============================================

Write-Host "=== 2. GET JOB STATUS ===" -ForegroundColor Green
$jobStatus = Invoke-RestMethod -Uri "http://localhost:8000/jobs/$jobId" -Method GET
$jobStatus | ConvertTo-Json
Write-Host ""

# ============================================
# 3. LIST JOBS BY OWNER (GET /animations)
# ============================================

Write-Host "=== 3. LIST JOBS BY OWNER ===" -ForegroundColor Green
$jobs = Invoke-RestMethod -Uri "http://localhost:8000/animations?owner_id=user123" -Method GET
$jobs | ConvertTo-Json -Depth 5
Write-Host ""

# ============================================
# 4. LIST VERSIONS (GET /jobs/{job_id}/versions)
# ============================================

Write-Host "=== 4. LIST VERSIONS ===" -ForegroundColor Green
$versions = Invoke-RestMethod -Uri "http://localhost:8000/jobs/$jobId/versions" -Method GET
$versions | ConvertTo-Json -Depth 5
Write-Host ""

# ============================================
# 5. GET VERSION DETAILS (GET /jobs/{job_id}/versions/{version_id})
# ============================================

Write-Host "=== 5. GET VERSION DETAILS (v1) ===" -ForegroundColor Green
$version = Invoke-RestMethod -Uri "http://localhost:8000/jobs/$jobId/versions/v1" -Method GET
$version | ConvertTo-Json -Depth 5
Write-Host ""

# Show generated Manim code
Write-Host "=== GENERATED MANIM CODE ===" -ForegroundColor Cyan
Write-Host $version.manim_code
Write-Host ""

# ============================================
# 6. CREATE NEW VERSION WITH FEEDBACK (POST /jobs/{job_id}/versions)
# ============================================

$feedbackBody = @{
    feedback = "Make the boxes larger, use more vibrant colors (blue for process, green for success, red for retry), and add smooth fade-in animations"
    generate_video = $false
} | ConvertTo-Json

Write-Host "=== 6. CREATE NEW VERSION (v2) ===" -ForegroundColor Green
$newVersion = Invoke-RestMethod -Uri "http://localhost:8000/jobs/$jobId/versions" -Method POST -Body $feedbackBody -ContentType "application/json"
$newVersion | ConvertTo-Json
Write-Host ""

# Wait for processing
Start-Sleep -Seconds 5

# Get v2 details
Write-Host "=== VERSION 2 DETAILS ===" -ForegroundColor Cyan
$v2 = Invoke-RestMethod -Uri "http://localhost:8000/jobs/$jobId/versions/v2" -Method GET
$v2 | ConvertTo-Json -Depth 3
Write-Host ""

# ============================================
# 7. ADD FEW-SHOT EXAMPLE (POST /examples)
# ============================================

$exampleBody = @{
    owner_id = "user123"
    input_text = "Create a simple circle that grows and changes color"
    manim_code = @"
from manim import *

class GeneratedScene(Scene):
    def construct(self):
        circle = Circle(radius=0.5, color=BLUE, fill_opacity=0.5)
        self.play(Create(circle))
        self.play(circle.animate.scale(2).set_color(GREEN))
        self.play(circle.animate.set_fill(YELLOW, opacity=0.8))
        self.wait(1)
"@
    diagram_type = "generic"
    category = "basic"
} | ConvertTo-Json

Write-Host "=== 7. ADD FEW-SHOT EXAMPLE ===" -ForegroundColor Green
$example = Invoke-RestMethod -Uri "http://localhost:8000/examples" -Method POST -Body $exampleBody -ContentType "application/json"
$example | ConvertTo-Json
$exampleId = $example.example_id
Write-Host ""

# ============================================
# 8. LIST EXAMPLES (GET /examples)
# ============================================

Write-Host "=== 8. LIST EXAMPLES ===" -ForegroundColor Green
$examples = Invoke-RestMethod -Uri "http://localhost:8000/examples?owner_id=user123" -Method GET
$examples | ConvertTo-Json -Depth 5
Write-Host ""

# ============================================
# 9. UPDATE EXAMPLE (PUT /examples/{example_id})
# ============================================

$updateBody = @{
    input_text = "Create a circle animation with color transitions"
    description = "Basic animation showing circle creation and color changes"
} | ConvertTo-Json

Write-Host "=== 9. UPDATE EXAMPLE ===" -ForegroundColor Green
$updated = Invoke-RestMethod -Uri "http://localhost:8000/examples/$exampleId" -Method PUT -Body $updateBody -ContentType "application/json"
$updated | ConvertTo-Json
Write-Host ""

# ============================================
# 10. DELETE EXAMPLE (DELETE /examples/{example_id})
# ============================================

Write-Host "=== 10. DELETE EXAMPLE ===" -ForegroundColor Green
$deleted = Invoke-RestMethod -Uri "http://localhost:8000/examples/$exampleId" -Method DELETE
$deleted | ConvertTo-Json
Write-Host ""

# ============================================
# 11. HEALTH CHECK (GET /health)
# ============================================

Write-Host "=== 11. HEALTH CHECK ===" -ForegroundColor Green
$health = Invoke-RestMethod -Uri "http://localhost:8000/health" -Method GET
$health | ConvertTo-Json
Write-Host ""

Write-Host "=== ALL TESTS COMPLETED ===" -ForegroundColor Yellow
