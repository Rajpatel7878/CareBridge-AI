$ErrorActionPreference = "Continue"
$log = "D:\carebridge-ai\.runtime\docker_install\install.log"
$exitFile = "D:\carebridge-ai\.runtime\docker_install\install.exit"
"Starting Docker Desktop install as $(whoami) at $(Get-Date)" | Out-File -FilePath $log -Encoding UTF8
$installer = "D:\carebridge-ai\.runtime\docker_install\Docker Desktop Installer.exe"
& $installer install --quiet --accept-license --backend=wsl-2 *>&1 | Out-File -FilePath $log -Append -Encoding UTF8
$code = $LASTEXITCODE
"InstallerExit=$code" | Out-File -FilePath $log -Append -Encoding UTF8
"DockerDesktopPresent=$(Test-Path 'C:\Program Files\Docker\Docker\Docker Desktop.exe')" | Out-File -FilePath $log -Append -Encoding UTF8
"InstallerExit=$code" | Out-File -FilePath $exitFile -Encoding UTF8
