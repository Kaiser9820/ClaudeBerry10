<p align="center"><img src="banner.svg" width="100%" alt="ClaudeBerry10 · BlackBerry Classic Q20"></p>

<h1 align="center">ClaudeBerry Link</h1>
<p align="center"><strong>One laptop. One Classic. The same Claude Code terminal.</strong></p>
<p align="center"><a href="#pair-once">Pair once</a> · <a href="#use-the-trackpad">Trackpad</a> · <a href="PORT.md">Build and troubleshooting</a> · <a href="#trust-and-limitations">Privacy</a></p>

> **0.3.5 experimental** · Rooted BlackBerry Classic Q20 with BB10 10.3.x Android runtime and a Linux laptop. Physical device validation pending.

| [Download Q20 BAR](https://github.com/Kaiser9820/ClaudeBerry10/raw/refs/heads/main/ClaudeBerry10-Q20.bar) | [Alternative APK](https://github.com/Kaiser9820/ClaudeBerry10/raw/refs/heads/main/ClaudeBerry10.apk) | [Linux bridge.py](https://github.com/Kaiser9820/ClaudeBerry10/raw/refs/heads/main/bridge.py) | [Checksums](SHA256SUMS) |
| --- | --- | --- | --- |

Open the app and continue a coding session from your pocket. Claude runs on the laptop, where your project and Claude account live. Link sends terminal output to the phone and returns your keystrokes to the same process. The USB setup opens Claude Code’s agent view across projects. The updated helper also opens the session list. Neither mirrors the graphical Claude Desktop window.

<p align="center"><img src="home.png" width="47%" alt="Pair laptop on the Q20"> <img src="terminal.png" width="47%" alt="Example Claude Code approval prompt"></p>
<p align="center"><em>Desktop renders of the Q20 screen code. The prompt is a scripted example.</em></p>

## Pair once

### USB setup with session discovery

Use this checkout with the signed v0.3 APK in `ClaudeBerry10.apk` and a Linux laptop with Python 3.10+, tmux, util-linux, OpenSSL and a signed-in Claude Code supporting `claude agents --json`. Connect the Classic with USB networking active. Run `python3 setup.py --check` for a dry run or `python3 setup.py` to begin.

1. Open `http://169.254.0.2:8080/ClaudeBerry10.apk` in the phone browser. Install and launch the app. Only the Q20 address `169.254.0.1` can fetch the APK. Press Enter on the laptop to close the download server.
2. On the Classic choose **Menu → Link by address** and enter `169.254.0.2`. Compare all four groups before tapping **Match** and typing **yes** on the laptop. This enables the user login service for USB and private networks.
3. Use ↑ and ↓ to select a background session, Enter to join and ← at an empty prompt to return. For an ordinary interactive session, run `/bg` inside it first. See [Claude Code agent view](https://code.claude.com/docs/en/agent-view).
4. To join the phone view locally, run `python3 bridge.py attach`. To remove access, run `python3 bridge.py revoke`, then **Forget laptop** on the phone. Remove the login service with `python3 bridge.py uninstall`.

### If the USB download stalls

If the terminal shows no GET request, stop setup with Ctrl+C. Connect the Q20 to the same trusted network as the laptop, then run `python3 setup.py --lan LAPTOP_IP` with the laptop’s current private IPv4 address. Open the displayed HTTP address on the phone. The temporary server offers only the public APK to devices on that subnet over TCP 8081. Press Enter after installation. Pair with the same laptop address over TCP 42720. Add `--installed` to skip downloading on a retry.

### Standalone v0.3 helper for one project

1. On Linux, install Python 3.10+, tmux, util-linux, OpenSSL and Claude Code. Sign in to Claude Code and open your project once. Download **bridge.py** to your Downloads folder.
2. On the Q20, sideload the unsigned BAR. If the wrapper fails, open the signed APK instead. Both contain the same app.
3. Put both devices on the same trusted Wi-Fi. In a laptop terminal, open the folder you want Claude to work in and run

   ```sh
   python3 ~/Downloads/bridge.py pair
   ```

4. Choose **Pair laptop** on the Classic. Compare all four groups of characters. If they match, select **Match** on the phone and type **yes** on the laptop. Choose whether to start the bridge and Claude at login. With no service installed, leave that terminal running.
5. In another laptop terminal, join the same live session with

   ```sh
   python3 ~/Downloads/bridge.py attach
   ```

Open the app again to reconnect. If discovery fails, use **Menu → Link by address**. To restart the foreground bridge later, use `python3 ~/Downloads/bridge.py serve`.

## Use the trackpad

| Control | Result |
| --- | --- |
| Move up or down | Highlight a list item or move through a Claude prompt |
| Center click | Select the focused item or send Enter to Claude |
| Left or right | Move the cursor or navigate the quick panel |
| Back | Send Escape in Link or close the quick panel |
| Menu → Disconnect | Leave the laptop session running |

Read the current prompt before clicking. A click goes directly to the live terminal. There is no automatic approval, separate approval queue or background notification. Voice is available only through the manual SSH workflow.

## Trust and limitations

Pairing stores one laptop identity on the phone and one phone secret on the laptop. This is a software pairing. Anyone with the phone's copied credentials may have full terminal access. Use an unprivileged test account. To remove access, run `python3 ~/Downloads/bridge.py revoke` on the laptop and choose **Forget laptop** on the phone.

The laptop must be awake and reachable. Discovery works on a local network. Away from home, use an existing private route such as a VPN and enter the private address. Do not expose port 42720 to the public internet. A phone disconnect preserves the tmux session. Restarting the laptop starts a fresh process if you enabled login startup.

## Build and test

See [PORT.md](PORT.md) for the architecture, setup and test notes. The build verifies the pinned upstream ZIP, runs the upstream Java suites, renders the screens and packages the APK and BAR. Run `python3 test_bridge.py` from the directory containing the Linux helper to exercise TLS over local pipes and a pseudoterminal. Wi-Fi discovery, real Claude sessions, microphone and physical Q20 input still need device tests.

## Credits

Adapted by [Kaiser9820](https://github.com/Kaiser9820) from [ClaudeBerry](https://github.com/0xProbabillity/claudeberry) by 0xProbabillity, [berryssh](https://github.com/cobanov/berryssh) by Mert Cobanov and BBSSH by Marc Paradise. The upstream archive contains the full source and notices. GPL-2.0-or-later. Independent project, unaffiliated with Anthropic or BlackBerry.

The original 0.1 [Term49 launcher](claudeberry.sh) and [legacy builder](build.py) remain available for the earlier SSH-only workflow.


## Reconnection in 0.3.4

The app searches for the laptop when opened, including first launch. Start the laptop helper with `python3 bridge.py`, compare the pairing code once, and accept automatic startup. Existing installations can upgrade the helper with `python3 bridge.py install` without pairing again. The bridge opens Claude Code agent view across projects. Use /bg in a regular Claude terminal to make its session available.

The phone remembers the laptop identity and reconnects when the app is opened or resumed. The laptop service retries after failures. Boot startup depends on system permission to enable user lingering. USB insertion alone does not currently launch the phone app. An AirPods-style operating-system popup is not implemented. Physical Q20 validation is still required.

Screen transitions use a short fade respecting the system animation scale. Touch feedback uses the system haptic setting. Glass blur, USB-triggered phone launch and physical haptic validation remain unfinished.


## Experimental USB launch and visual polish in 0.3.5

The Android receiver checks USB power on a power-connected event and requests app launch. BB10 delivery of this event has not been validated. Open the app manually if no launch occurs. One-time pairing still requires matching the codes. A USB charger that reports USB power can also trigger launch.

Menus have rounded gradient panels and subtle highlights. This is a glass-inspired treatment without live blur or refraction. Selection feedback uses the system haptic setting on touch and Enter or trackpad click. Screen fades respect the system animation scale and never delay terminal input. Hardware vibration, frame rate and USB activation require testing on the Q20.

Build checks passed. This release does not claim full AirPods-style OS integration.
