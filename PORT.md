# ClaudeBerry10 for the BlackBerry Classic

**0.3.0 experimental Link build** · BB10 10.3.x · Q20 · Android runtime required

This edition runs the [ClaudeBerry 0.12.2](https://github.com/0xProbabillity/claudeberry/tree/6d7395d9fb56c8c6c10cb06cf1a40be03c3a1ea3) Java screen, SSH, terminal and keyboard code. It is separate from the older Term49 launcher. The app ID is io.github.kaiser9820.claudeberry10.

| Home | Settings | About |
| --- | --- | --- |
| ![Home](home.png) | ![Settings](settings.png) | ![About](about.png) |
| Terminal | Quick keys | Symbols |
| ![Terminal](terminal.png) | ![Quick keys](panel.png) | ![Symbols](symbols.png) |

These are Java2D renders of the upstream screens with example content at 720 × 720, not phone captures. Android provides proportional text, command dialogs and text fields. Actual font metrics and available screen area may vary. Full screen is always enabled.

## First launch

1. Try ClaudeBerry10-Q20.bar with an installer that accepts unsigned development BARs. It wraps a v1-signed Android application. If the wrapper fails, open ClaudeBerry10.apk directly on BB10. Choose one installation route. Both contain the same app.
2. For **ClaudeBerry Link**, see the pairing instructions below. For independent SSH, select **New connection...** and set the name, server, port and user. Tap the menu hint at the bottom or press Menu, then Save.
3. Choose the saved server. Verify the SSH host key against your server before accepting. Start with a dedicated low-privilege lab account. Leave Save password off. Saved credentials and private keys are encoded in local app preferences without encryption.
4. Type `claude` in the remote terminal. The server needs SSH, tmux and a configured Claude Code installation. The bottom-right ellipsis opens the panel. S opens symbols. For optional voice input, install [the upstream server helper](https://github.com/0xProbabillity/claudeberry/blob/6d7395d9fb56c8c6c10cb06cf1a40be03c3a1ea3/docs/voice.md). Tap Mic again to send the recording to your server over SSH. Audio is limited to about one minute per recording.

## ClaudeBerry Link

Run the Linux helper from the project you intend to use. It requires Python 3.10+, tmux, OpenSSL, util-linux (setsid) and an installed, signed-in Claude Code CLI. Use a regular user account. Run Claude Code once from the project first to handle sign-in and project trust on the laptop.

    python3 ~/Downloads/bridge.py pair

Select **Pair laptop** on the Classic. Compare all four groups of characters on both devices. Only if they match, select **Match** and type **yes** on the laptop. Never share keys or edit SSH configuration. The bridge offers to install a systemd user service at login. Declining keeps the foreground bridge in that terminal. Use another terminal for the laptop view.

    python3 ~/Downloads/bridge.py attach

Both screens now control the same Claude Code CLI process. An existing standalone CLI or Claude Desktop GUI session is not imported. Use Up and Down to move through a Claude prompt and click the trackpad to submit the highlighted choice. Back sends Escape. The three-dot panel supports all four directions and center click. Use Menu → Disconnect to leave the session running. No background approval notifications or automatic decisions are implemented. Linked sessions support keyboard input, and voice is limited to manual SSH mode.

After pairing, open the app to reconnect. If discovery is blocked, use Menu → Link by address. Allow TCP and UDP port 42720 only on trusted private networks. The bridge accepts private IPv4 sources. Automatic discovery uses local broadcasts. Away from the LAN, supply a reachable private address over a private route such as a VPN. No relay is included. Do not expose this port to the public internet. The laptop must be awake and online. Losing the phone connection preserves the tmux process. A laptop reboot starts a new Claude process at login if the service was enabled. It cannot preserve a running process through power loss.

### Laptop commands

| Command after python3 bridge.py | Result |
| --- | --- |
| pair | Accept one new phone within two minutes |
| serve | Run an already paired bridge in the foreground |
| attach | Join the same session from a laptop terminal |
| install | Enable the systemd user service after pairing |
| status | Report whether a phone identity is saved |
| revoke | Remove the paired phone secret and end remote access |
| uninstall | Disable the service without deleting the pairing |

For a replacement device, run **revoke**, stop any foreground service and choose **Forget laptop** in the phone menu. If installed, stop the user service before pairing again. To switch projects, revoke and stop the old session, quit Claude in the old tmux session, and pair again from the desired project.

### Trust model

The bridge creates a local certificate, pins it on the phone and uses TLS 1.2 with a fresh challenge and HMAC proof. Pairing compares a code derived from the certificate, the phone commitment and the server nonce. The bridge stores a single phone secret under ~/.local/share/claudeberry-link, and the app stores one Link identity in Android private preferences. These are software identities. Copying a rooted device's secrets could clone its access. This is a prototype without a security audit. Treat the phone as having full terminal access to the laptop account. Use a dedicated test account without sensitive data and revoke promptly if the phone is lost.

## Build and verification

Use Linux with JDK 17, Python 3, zip, unzip, Android SDK platform 34 and Build Tools 34.0.0. Set ANDROID_HOME if the SDK is outside ~/Android/Sdk. From this folder, run `bash build.sh /path/to/claudeberry-main.zip`. Use the original archive in the source bundle. SHA-256 is checked before extraction. No preset or password is included. Default signing uses your existing ~/.android/debug.keystore. For another signing key set KEYSTORE, KEY_ALIAS and KS_PASS. Keep signing keys private.

Run `python3 test_bridge.py` from the directory containing bridge.py for the Linux TLS, authentication and PTY tests. The build script runs the upstream tests, renders the screens, tests home selection, Escape and the quick panel, verifies the APK signature and checks the BAR payload. Device installation, trackpad, SSH interoperability, microphone and reconnect still need hardware testing. Avoid production use.

## Source and credits

GPL-2.0-or-later. Original work by 0xProbabillity, built on Mert Cobanov's berryssh and Marc Paradise's BBSSH. See the upstream LICENSE and NOTICE.md. This port supplies an Android adapter for the MIDP interfaces, uses Android SecureRandom to seed the existing entropy pool, implements PCM audio capture, and changes the device label, badge and About link. All upstream graphics, fonts and other code remain subject to their original notices. Version 0.3 adds the Link protocol, login service, automatic reconnect, navigation and trackball handling. The source bundle includes the full upstream archive and the port changes. No affiliation with Anthropic or BlackBerry.
