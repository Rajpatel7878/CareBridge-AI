$ErrorActionPreference = "Continue"
$log = "D:\carebridge-ai\.runtime\docker_install\features.log"
$exitFile = "D:\carebridge-ai\.runtime\docker_install\features.exit"
"Starting feature enable as $(whoami) at $(Get-Date)" | Out-File -FilePath $log -Encoding UTF8
$results = @()
foreach ($feature in @("Microsoft-Windows-Subsystem-Linux", "VirtualMachinePlatform")) {
    "Enabling $feature" | Out-File -FilePath $log -Append -Encoding UTF8
    & dism.exe /online /enable-feature /featurename:$feature /all /norestart 2>&1 | Out-File -FilePath $log -Append -Encoding UTF8
    $results += "$feature exit=$LASTEXITCODE"
}
$results | Out-File -FilePath $log -Append -Encoding UTF8
$results -join "`n" | Out-File -FilePath $exitFile -Encoding UTF8
