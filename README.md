# Last Light: Endless Defense

**Last Light: Endless Defense** is a 100% vibe-coded endless desktop tower defense game built with Python and Pygame by **MuddyOCAU**. It is a small, self-contained Windows game with procedurally rendered visuals and synthesized sound effects.

Get the companion release and Windows installer from [muddyoc.au/gaming](https://muddyoc.au/gaming/).

## Why I Built It

MuddyOCAU wanted an endless tower defense game with the feel of classic browser and desktop time-killers: straightforward and relaxing to ease into during the early waves, then scaling into absolute chaos the deeper you push. The game was built without a traditional game-development background, using prompt-driven development and a local AI workflow.

## Core Gameplay & Features

### Defense Network

Build and upgrade five turret types: **Single Shooter**, **Rocket Launcher**, **Tesla Arc**, **Railgun Sniper**, and the orbital **Obelisk**, unlocked at Wave 100. Obelisk damage has additional overdrive scaling beyond Damage Level 15, and its plasma impacts create burning ground that slows zombies by 50% while they are inside the active zone.

Turrets automatically target the enemy furthest along the route within range. Tesla Arc chains between enemies, rockets deal splash damage, and Railgun Sniper shots pierce targets.

### Endgame Waves & Bosses

Defend against endless, increasingly difficult waves. Choose **1x**, **2x**, or **3x** game speed. A Milestone Boss appears every 25 waves, with two bosses on every 50th wave. A-10 Close Air Support (CAS) strafing runs can clear enemies, but CAS is offline during Milestone Boss waves.

### Base Fortifications & Repairs

Click the Base at the end of the route to open its status panel. Repair it in **+15 HP** increments, starting at **$1,000,000**; the repair price scales up with each repair used.

Temporary five-wave defenses can be purchased from the Base panel:

- **Plated Armour**: $500,000 and 150 durability. The Base takes on a metallic silver appearance while it is active.
- **Energy Shield**: $750,000 and 200 durability. A translucent light-blue shield dome surrounds the Base while it is active.

Milestone Boss breaches deal direct Base damage based on active fortifications: 25 HP with neither defense, 20 with Plated Armour, 15 with Energy Shield, or 5 with both. A Milestone Boss breach shatters both defenses at the start of the next wave.

### Controls & Quality of Life

- **Left-click** a shop item to select it, then left-click a valid grid tile to build. Left-click existing turrets or the Base to inspect them.
- **Shift + left-click** to keep the selected turret type active for repeated placement.
- **Right-click** to cancel turret placement or exit turret move mode.
- **Arrow keys** to navigate between selected turrets.
- **Space** to start the first wave, send the next wave during the inter-wave break, or pause/resume during a wave.
- **N** to send the next wave during the inter-wave break.
- **Q** to cycle between 1x, 2x, and 3x game speed.
- **Esc** to close the Info overlay, cancel the current placement/move mode, or deselect.
- Hover over a shop turret for **1.5 seconds** to reveal its tooltip.
- Click the **Info** icon for the pauseable in-game instructions and credits overlay. Click the speaker icon to mute or unmute audio.

## Forged on Ironspire

The game was developed with a three-stage local AI workflow running on the **Ironspire** homelab cluster: **Aetherforge**, **Brasswick**, **Cinderwick**, **Emberwick**, **Ironclad**, **Steamvault**, and **Tinkerforge**.

1. **Concept & Ideas**: Gemma 4 e4b (**Aeris**)
2. **Architecture & Planning**: Qwen 2.5 Coder 7B (**Nyra**)
3. **Code Execution**: Qwen 2.5 Coder 14B (**Morgana**)

A big thank-you to **Wizz** and **Seri** for playtesting and helping tune the game.

## Running from Source & Building the Windows Installer

The project targets Windows and uses Python, Pygame, and PyInstaller. The versions declared in `requirements.txt` are `pygame>=2.6.1,<3` and `pyinstaller>=6.11,<7`. Install [Inno Setup 6](https://jrsoftware.org/isinfo.php) separately to compile the installer.

From PowerShell at the repository root:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

To build the onedir application, run:

```powershell
pyinstaller --clean --noconfirm --onedir --windowed --name "LastLight" main.py
```

This produces `dist\LastLight\LastLight.exe`. Compile `installer.iss` with Inno Setup 6 to create `installer_output\LastLight_Setup.exe`:

```powershell
& "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" installer.iss
```

The installer script packages the contents of `dist\LastLight\` into the Windows installer. Build the onedir application before compiling the installer.
