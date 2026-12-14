<p align="center"><img src="banner.svg" width="100%" alt="ClaudeBerry10 on a BlackBerry Classic Q20. Illustrated launcher preview." /></p>

<h1 align="center">ClaudeBerry10</h1>
<p align="center"><strong>Leave your laptop at home. Pick up the same Claude Code session on your Classic.</strong></p>
<p align="center"><a href="#quick-start">Quick start</a> · <a href="#server-setup">Server setup</a> · <a href="#build-the-bar">Build the BAR</a> · <a href="#key-guide">Key guide</a> · <a href="#device-testing">Device testing</a></p>
<p align="center">By <a href="https://github.com/Kaiser9820">@Kaiser9820</a> · Inspired by <a href="https://github.com/0xProbabillity/claudeberry">ClaudeBerry</a> · Powered by <a href="https://github.com/BerryFarm/Term49">Term49</a></p>

> **Experimental · 0.1 · Rooted BlackBerry 10.3.x**  
> The banner is an illustration. Installation, keyboard input and live SSH still need testing on a physical Q20.

## What it does

Start a code review on your computer, detach, then open the same terminal on your BlackBerry. The phone speaks SSH directly to your server. A tmux session named `bb` keeps the work alive when Wi-Fi drops. Press Enter to reconnect.

Claude Code runs on the server and uses its normal account and network connection. The phone needs no Anthropic API key, Android runtime or BerryCore. The launcher adds no relay or telemetry.

## Quick start

Already have Term49? Try the launcher before installing a second app.

1. [Prepare your server](#server-setup). Copy [claudeberry.sh](claudeberry.sh) to the phone's shared downloads folder.
2. In Term49 with shared file access, run the command below.

   ```sh
   sh /accounts/1000/shared/downloads/claudeberry.sh
   ```

3. Type your login, for example `alex@192.168.1.25`. Press Enter for port 22, then Enter to connect. Verify the host fingerprint before accepting it.
4. Change to your project directory and run `claude`. Detach with Ctrl+B then D. Press Enter at the launcher to return.

## Server setup

Use a trusted Linux machine with SSH enabled and a dedicated unprivileged user. Sign in to Claude Code there. Check the tools and the server's Ed25519 fingerprint locally.

```sh
tmux -V
claude --version
ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
```

To start on your computer first, run `tmux new-session -A -s bb`. An existing session with that name will be reused. Without tmux you get a normal shell that ends on disconnect.

## Build the BAR

Download [Term49-0.4.1.8.bar](https://github.com/BerryFarm/Term49/releases/download/0.4.1.8/Term49-0.4.1.8.bar) from BerryFarm. Install Python 3.9+ and ImageMagick 7. From this repository run

    python3 build.py ~/Downloads/Term49-0.4.1.8.bar
    python3 test.py

The builder verifies the source SHA-256, generates a terminal icon, preserves the ARM executable and notices, and requests only internet access and native execution. Sideload **ClaudeBerry10.bar** with your unsigned BAR installer. It has a separate app ID. If it opens a local shell, run `sh ../app/native/claudeberry.sh` and report your OS version and whether that worked.

## Key guide

| Where | Key | Action |
| --- | --- | --- |
| Launcher | **Enter** | Connect or reconnect |
| Launcher | **E** | Edit the saved destination |
| Launcher | **K** | Generate an Ed25519 key if needed and show the public key |
| Launcher | **Q** | Return to the local shell |
| Terminal | **Tap upper left** | Toggle Term49 Meta mode |
| Meta | **E** / **T** / **C** | Escape / Tab / Ctrl |
| Meta | **H J K L** | Left, down, up, right |

## Device testing

The original OS 7 app uses Java ME. This BB10 implementation uses Term49's renderer, fonts and Meta keys. The original touch bar, themes and Whisper recording are absent. The offline checks cover ARM files, package digests, input validation, saved settings and simulated reconnects.

[Report a Q20 test](https://github.com/Kaiser9820/ClaudeBerry10/issues/new) with your OS version, whether the launcher opened automatically, and whether reconnecting restored the session. Redact hostnames and never post credentials or keys.

## Security

The bundled SSH client is legacy OpenSSH 7.1p2. Use a trusted lab machine on a private network, avoid sensitive workloads and do not weaken SSH server settings. The destination, known hosts and optional key live in $HOME/.claudeberry10. Root access can expose keys. Use a passphrase and enroll only the public key on your server. Use a hostname or IPv4 address.

## Credits

Inspired by 0xProbabillity's ClaudeBerry and Mert Cobanov's berryssh. New source is GPL-2.0-or-later. [Term49](https://github.com/BerryFarm/Term49/tree/0.4.1.8) builds on Todd Mortimer's Term48. Runtime components keep their licenses in native/NOTICE and native/LICENSE. Independent project, unaffiliated with BlackBerry or Anthropic.
