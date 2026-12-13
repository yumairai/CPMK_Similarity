$ErrorActionPreference = "Stop"
$icons = @("orbit","layout-dashboard","network","git-compare-arrows","brain-circuit",
           "chart-no-axes-combined","file-down","database","graduation-cap","scan","arrow-up-right")
New-Item -ItemType Directory -Force -Path "assets\icons" | Out-Null
foreach ($name in $icons) {
    $url = "https://raw.githubusercontent.com/lucide-icons/lucide/main/icons/$name.svg"
    Invoke-WebRequest -Uri $url -OutFile "assets\icons\$name.svg"
    Write-Host "Downloaded $name.svg"
}
Write-Host "Lucide icons ready."
