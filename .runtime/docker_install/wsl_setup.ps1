$ErrorActionPreference = "Continue"
$log = "D:\carebridge-ai\.runtime\docker_install\wsl_setup.log"
$exitFile = "D:\carebridge-ai\.runtime\docker_install\wsl_setup.exit"
"WSL setup as $(whoami) at $(Get-Date)" | Out-File -FilePath $log -Encoding UTF8
foreach ($feature in @("Microsoft-Windows-Subsystem-Linux", "VirtualMachinePlatform")) {
    "=== Feature $feature ===" | Out-File -FilePath $log -Append -Encoding UTF8
    & dism.exe /online /get-featureinfo /featurename:$feature 2>&1 | Select-String -Pattern "State|Feature Name|Display Name|Restart" | Out-File -FilePath $log -Append -Encoding UTF8
}
"=== wsl --install --no-distribution ===" | Out-File -FilePath $log -Append -Encoding UTF8
& wsl.exe --install --no-distribution *>&1 | Out-File -FilePath $log -Append -Encoding UTF8
$installCode = $LASTEXITCODE
"wsl_install_exit=$installCode" | Out-File -FilePath $log -Append -Encoding UTF8
"=== wsl --update ===" | Out-File -FilePath $log -Append -Encoding UTF8
& wsl.exe --update *>&1 | Out-File -FilePath $log -Append -Encoding UTF8
$updateCode = $LASTEXITCODE
"wsl_update_exit=$updateCode" | Out-File -FilePath $log -Append -Encoding UTF8
"=== wsl --version ===" | Out-File -FilePath $log -Append -Encoding UTF8
& wsl.exe --version *>&1 | Out-File -FilePath $log -Append -Encoding UTF8
"=== wsl --status ===" | Out-File -FilePath $log -Append -Encoding UTF8
& wsl.exe --status *>&1 | Out-File -FilePath $log -Append -Encoding UTF8
"wsl_install_exit=$installCode`nwsl_update_exit=$updateCode" | Out-File -FilePath $exitFile -Encoding UTF8
