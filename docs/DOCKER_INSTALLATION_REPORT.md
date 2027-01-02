# Docker Desktop Installation Report — CareBridge AI

**Date:** 2027-01-02
**Status:** Installation completed; **reboot pending** to activate WSL2 features. Runtime verification not yet done.

## 1. Authorization

The user explicitly authorized:
- administrator elevation (UAC) for installation and Windows feature changes;
- enabling `Microsoft-Windows-Subsystem-Linux` and `VirtualMachinePlatform`;
- installing/configureing WSL2;
- installing Docker Desktop;
- rebooting if Windows requires it.

## 2. Download and Signature Verification

| Step | Evidence |
|---|---|
| Official source URL | `https://desktop.docker.com/win/main/amd64/Docker%20Desktop%20Installer.exe` (linked from Docker's official download page) |
| Local file | `.runtime/docker_install/Docker Desktop Installer.exe` (ignored by Git) |
| Size | 619,714,480 bytes |
| SHA-256 | `F4466956220AFA71A3FAABA6EE37B695DBA9EC5E26F8E59081556F107DD9F81A` |
| Authenticode status | **Valid** |
| Signer | `CN=Docker Inc, O=Docker Inc, L=Palo Alto, S=California, C=US` |
| Issuer | `CN=DigiCert Trusted G4 Code Signing RSA4096 SHA384 2021 CA1, O="DigiCert, Inc.", C=US` |

## 3. Windows Features Enabled (Elevated)

Script: `.runtime/docker_install/enable_features.ps1` executed elevated via UAC.

| Feature | Command | Result |
|---|---|---|
| `Microsoft-Windows-Subsystem-Linux` | `dism.exe /online /enable-feature /featurename:Microsoft-Windows-Subsystem-Linux /all /norestart` | Completed successfully; exit **3010** (reboot required) |
| `VirtualMachinePlatform` | `dism.exe /online /enable-feature /featurename:VirtualMachinePlatform /all /norestart` | Completed successfully; exit **3010** (reboot required) |

- `HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending` = **True**.
- No antivirus, firewall, Defender, or security controls were changed. No BIOS/virtualization settings were changed.

## 4. Docker Desktop Installation (Elevated)

Script: `.runtime/docker_install/install_docker.ps1` executed elevated via UAC.

Command executed by script:
```
"Docker Desktop Installer.exe" install --quiet --accept-license --backend=wsl-2
```
| Item | Evidence |
|---|---|
| Installer exit code | **0** |
| Install path present | `C:\Program Files\Docker\Docker\Docker Desktop.exe` = True |
| Docker Desktop version | 4.103.0.249122 |
| Docker CLI | `C:\Program Files\Docker\Docker\resources\bin\docker.exe --version` → **Docker version 29.10.2, build 57d3ebd** |
| Docker Compose | `docker.exe compose version` → **Docker Compose version v5.8.1** |
| `com.docker.service` | Installed, StartType Manual, Status Stopped (before reboot/start) |

## 5. Pending Action

A system reboot is required (exit 3010 / RebootPending=True) to activate the WSL2 features and complete setup.
After reboot:
1. Set up/verify WSL2 (`wsl --install` / `wsl --update`, default distro as needed).
2. Start Docker Desktop and wait for the engine (`docker info`, `docker ps`).
3. Build images, start the CareBridge stack, and perform runtime security, persistence, integration, E2E, and
   image-scan verification.
4. Complete the remaining EXT-12 reports and update the blocker register only if every acceptance criterion passes.
