#!/usr/bin/env python3
"""Install ClaudeBerry Link from the local checkout over BlackBerry USB."""
import argparse
import ipaddress
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import threading

Q20 = Path(__file__).resolve().parent
sys.path.insert(0, str(Q20))
import bridge

HOST = '169.254.0.2'
PHONE = '169.254.0.1'
SHA = '9f8d7b473d3cbab74ef7cbe7fe395c00ca579827c4463644e8196135b1bf4ed9'


def package():
    data = (Q20 / 'ClaudeBerry10.apk').read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA:
        raise SystemExit('APK checksum mismatch. Installation stopped.')
    return data


class Download(BaseHTTPRequestHandler):
    def do_HEAD(self):
        if ipaddress.ip_address(self.client_address[0]) not in self.server.network:
            self.send_error(403)
            return
        if self.path not in ('/', '/ClaudeBerry10.apk'):
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header('Content-Type', 'application/vnd.android.package-archive')
        self.send_header('Content-Disposition', 'attachment; filename="ClaudeBerry10.apk"')
        self.send_header('Content-Length', str(len(self.server.apk)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        return True

    def do_GET(self):
        if self.do_HEAD():
            self.wfile.write(self.server.apk)


def lan_interface(address):
    # Only use a locally assigned private IPv4 interface and its actual prefix.
    lines = sp.check_output(['ip', '-o', '-4', 'addr', 'show', 'up'], text=True)
    for line in lines.splitlines():
        interface = ipaddress.IPv4Interface(line.split()[3])
        if (str(interface.ip) == address and bridge.local(address)
                and interface.ip.is_private and not interface.ip.is_loopback
                and not interface.ip.is_link_local and interface.network.prefixlen >= 8):
            return interface
    raise SystemExit('Choose an active private LAN address. Available: ' + bridge.addresses())


def install_phone(host, network, port):
    data = package()
    with ThreadingHTTPServer((host, port), Download) as server:
        server.network = network
        server.apk = data
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            print(f'On the BlackBerry browser open http://{host}:{port}/')
            print('Open the download, tap Install, then open ClaudeBerry10.')
            print('A GET line below means the request reached the laptop.')
            input('Press Enter here only when you see Pair laptop on the phone. ')
        finally:
            server.shutdown()


def main():
    os.umask(0o077)
    for var in ('TMUX', 'TMUX_PANE'):
        os.environ.pop(var, None)
    for tool in ('claude', 'tmux', 'openssl', 'setsid'):
        if not shutil.which(tool):
            raise SystemExit('Missing program: ' + tool)
    claude = shutil.which('claude')
    sessions = json.loads(sp.check_output([claude, 'agents', '--json'], cwd=Path.home()))
    count = sum(row['kind'] == 'background' for row in sessions)
    print(f'Found {count} background and {len(sessions)-count} interactive sessions across projects.')
    print('To bring a regular terminal session into the list, use /bg inside it.')
    package()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--lan', metavar='LAPTOP_IP', help='Use a trusted local network for both download and pairing')
    parser.add_argument('--installed', action='store_true', help='Skip download and pair an installed APK')
    args = parser.parse_args()
    host, network, port = HOST, ipaddress.ip_network(PHONE), 8080
    if args.lan:
        interface = lan_interface(args.lan)
        host, network, port = str(interface.ip), interface.network, 8081
        print(f'Using {host}. Anyone on {network} can download the public APK until you press Enter.')
    if args.check:
        print('APK checksum and laptop dependencies OK. No changes made.')
        return
    root = bridge.ROOT
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not (root / 'phone').exists():
        if not args.installed:
            install_phone(host, network, port)
        print('On the Q20 choose Menu → Link by address →', host)
        print('Only if all four groups match, tap Match and type yes here.')
        print('Pairing enables Link at login on USB and private networks.')
        if not bridge.serve(host, True):
            raise SystemExit('Pairing timed out. Run setup again.')
    # Existing device identity is preserved while upgrading to the session list.
    bridge.save('project', json.dumps({'claude': claude, 'agents': True}).encode())
    try:
        bridge.install()
        sp.run(['systemctl', '--user', 'is-active', '--quiet', 'claudeberry-link'], check=True)
    except (OSError, sp.CalledProcessError):
        print('Login service unavailable. Keep this terminal open for Link.')
        bridge.serve('0.0.0.0', False)
        return
    print('Link enabled. Open Resume Claude Code if needed. Use ↑ ↓ and Enter to choose a session.')


if __name__ == '__main__':
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        sys.exit('Setup interrupted.')
    except OSError as error:
        sys.exit(f'{error}. Check the selected network and run setup in a laptop terminal.')
