<p align="center"><img src="banner.svg" width="100%" alt="ClaudeBerry10 · BlackBerry Classic Q20"></p>

<h1 align="center">ClaudeBerry Link</h1>
<p align="center"><strong>One laptop. One Classic. The same Claude Code terminal.</strong></p>
<p align="center"><a href="#pair-once">Pair once</a> · <a href="#use-the-trackpad">Trackpad</a> · <a href="PORT.md">Build and troubleshooting</a> · <a href="#trust-and-limitations">Privacy</a></p>

> **0.3.0 experimental** · Rooted BlackBerry Classic Q20 with BB10 10.3.x Android runtime and a Linux laptop. Physical device validation pending.

| [Download Q20 BAR](https://github.com/Kaiser9820/ClaudeBerry10/raw/refs/heads/main/ClaudeBerry10-Q20.bar) | [Alternative APK](https://github.com/Kaiser9820/ClaudeBerry10/raw/refs/heads/main/ClaudeBerry10.apk) | [Linux bridge.py](https://github.com/Kaiser9820/ClaudeBerry10/raw/refs/heads/main/bridge.py) | [Checksums](SHA256SUMS) |
| --- | --- | --- | --- |

Open the app and continue a coding session from your pocket. Claude runs on the laptop, where your project and Claude account live. Link sends terminal output to the phone and returns your keystrokes to the same process. It starts a dedicated Claude Code CLI session and does not mirror a graphical Claude Desktop window.

<p align="center"><img src="home.png" width="47%" alt="Pair laptop on the Q20"> <img src="terminal.png" width="47%" alt="Example Claude Code approval prompt"></p>
<p align="center"><em>Desktop renders of the Q20 screen code. The prompt is a scripted example.</em></p>

## Pair once

1. On Linux, install Python 3.10+, tmux, util-linux, OpenSSL and Claude Code. Sign in to Claude Code and open your project once. Download **bridge.py** to your Downloads folder.
2. On the Q20, sideload the unsigned BAR. If the wrapper fails, open the signed APK instead. Both contain the same app.
3. Put both devices on the same trusted Wi-Fi. In a laptop terminal, open the folder you want Claude to work in and run

   ```sh
   python3 ~/Downloads/bridge.py
   ```

4. Choose **Pair laptop** on the Classic. Compare all four groups of characters. If they match, select **Match** on the phone and type **yes** on the laptop. Answer **Y** to start the bridge at boot. From then on, both devices connect by themselves: turn the laptop on, open the app on the phone.
5. In another laptop terminal, join the same live session with

   ```sh
   python3 ~/Downloads/bridge.py attach
   ```

If something does not connect, run `python3 ~/Downloads/bridge.py doctor`. It names what to fix, including the one firewall command (`sudo ufw allow from <your Wi-Fi network> to any port 42720`).
Open the app to reconnect. If discovery fails, use **Menu → Link by address**. To restart the foreground bridge later, use `python3 ~/Downloads/bridge.py serve`.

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
