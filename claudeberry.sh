#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
# Also usable directly from Term49. All state belongs to this app's home.
set -f
umask 077
: "${HOME:?Missing home directory}"
export TERM=xterm-256color
state=$HOME/.claudeberry10
mkdir -p "$state" || exit 1
client=ssh
if [ -x "$HOME/../app/native/root/bin/ssh" ]; then
    client=$HOME/../app/native/root/bin/ssh
fi
valid() {
    case "$target" in
        ''|-*|@*|*@|*@-*|*@*@*|*[!a-zA-Z0-9._@-]*|*[!a-zA-Z0-9._-]@*) return 1 ;;
        *@*) ;;
        *) return 1 ;;
    esac
    case "$port" in ''|0*|*[!0-9]*|??????*) return 1 ;; esac
    [ "$port" -le 65535 ]
}
configure() {
    printf 'Login (user@host): '
    IFS= read -r target || exit
    printf 'Port [22]: '
    IFS= read -r port || exit
    port=${port:-22}
    if ! valid; then
        printf 'Use user@hostname or user@IPv4 and a port from 1 to 65535.\n'
        target=
        return 1
    fi
    printf '%s %s\n' "$target" "$port" > "$state/server"
}
remote='if command -v tmux >/dev/null 2>&1; then exec tmux -u new-session -A -s bb; else echo "No tmux. This shell will end on disconnect."; exec "${SHELL:-/bin/sh}" -l; fi'
target=
if [ -r "$state/server" ]; then
    read -r target port < "$state/server"
    valid || target=
fi
printf '\033[2J\033[H\033[38;5;209m  >_  ClaudeBerry10\033[0m    Q20 / 0.1\n'
printf '  Tap top left for Meta. E Esc, T Tab, HJKL arrows.\n  Verify the SSH fingerprint before accepting.\n'
while :; do
    if [ -z "$target" ]; then
        configure || continue
    fi
    printf '\n\033[36m%s : %s\033[0m  /  bb\n' "$target" "$port"
    printf '[Enter] Connect   [E] Edit   [K] Key   [Q] Quit\n> '
    IFS= read -r key || exit 0
    case "$key" in
        q|Q) exit 0 ;;
        e|E) target=; continue ;;
        k|K)
            if [ ! -f "$state/phone" ]; then
                ssh-keygen -t ed25519 -f "$state/phone" -C ClaudeBerry10 || continue
            fi
            cat "$state/phone.pub"
            continue ;;
        '') ;;
        *) continue ;;
    esac
    set -- -tt -F /dev/null -p "$port" -o ConnectTimeout=15 \
        -o ServerAliveInterval=30 -o ServerAliveCountMax=3 \
        -o StrictHostKeyChecking=ask -o GlobalKnownHostsFile=/dev/null \
        -o "UserKnownHostsFile=$state/known_hosts" -o ForwardAgent=no \
        -o ForwardX11=no -o IdentitiesOnly=yes
    if [ -f "$state/phone" ]; then set -- "$@" -i "$state/phone"; fi
    "$client" "$@" "$target" "$remote"
    result=$?
    printf '\033[0m\nSSH closed (%s). Press Enter to reconnect.\n' "$result"
done
