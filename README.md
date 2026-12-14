# ClaudeBerry10

Drive Claude Code from the physical keyboard of a BlackBerry Classic Q20. Experimental unsigned BAR for rooted BlackBerry 10.3.x. **Device testing pending.**

This is a reimplementation of the [ClaudeBerry](https://github.com/0xProbabillity/claudeberry) SSH and tmux workflow on [Term49](https://github.com/BerryFarm/Term49). The OS 7 Java ME app cannot run directly on BB10. Claude Code runs on your SSH server. No BerryCore, Android runtime or API key in the app is needed.

## Try in Term49

1. On a trusted SSH server, install tmux and Claude Code and sign in as an unprivileged user.
2. Copy [claudeberry.sh](claudeberry.sh) to shared downloads on the phone. In Term49 with shared file access run `sh /accounts/1000/shared/downloads/claudeberry.sh`.
3. Type user@host and the SSH port (default 22). Press Enter to connect. Check the first fingerprint against the server before accepting it.
4. Change to your project folder and run `claude`. Reconnect with Enter to resume tmux session **bb**. Without tmux, a normal login shell opens and sessions will not persist.

Tap the top left corner for Meta mode. E sends Escape, T sends Tab, C selects Ctrl and H/J/K/L navigate. Ctrl+B then D detaches tmux. At the launcher, E edits your server, K creates or displays a public Ed25519 key and Q quits. Use a passphrase when creating a key.

## Build a separate BAR

Download [Term49-0.4.1.8.bar](https://github.com/BerryFarm/Term49/releases/download/0.4.1.8/Term49-0.4.1.8.bar) from BerryFarm. Install Python 3.9+ and ImageMagick 7. From this repository run

    python3 build.py ~/Downloads/Term49-0.4.1.8.bar
    python3 test.py

The builder verifies the source SHA-256, generates a terminal icon, preserves the ARM executable and notices, and requests only internet access and native execution. Sideload **ClaudeBerry10.bar** with your unsigned BAR installer. It has a separate app ID. If it opens a local shell, run `sh ../app/native/claudeberry.sh` and report your OS version and whether that worked.

## Limitations

The bundled SSH client is legacy OpenSSH 7.1p2. Use a trusted lab machine on a private network, avoid sensitive workloads and do not weaken SSH server settings. The destination, known hosts and optional key live in $HOME/.claudeberry10. Root access can expose keys. There is no voice input, custom touch toolbar or IPv6 literal support yet.

## Credits

Inspired by 0xProbabillity's ClaudeBerry and Mert Cobanov's berryssh. New source is GPL-2.0-or-later. [Term49](https://github.com/BerryFarm/Term49/tree/0.4.1.8) builds on Todd Mortimer's Term48. Runtime components keep their licenses in native/NOTICE and native/LICENSE. Independent project, unaffiliated with BlackBerry or Anthropic.
