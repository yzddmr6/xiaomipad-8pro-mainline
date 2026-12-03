#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Assemble the existing device userspace and Mesa into local Debian packages.

The firmware package, piano-local-firmware, is built by build-firmware-deb.py.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

from lib.app_center_input import stage_app_center

PROJECT = '2026 yzddmr6 (adapted sources: NOTICE in this directory)'
# Licences whose full text Debian ships in /usr/share/common-licenses; the others are included.
# Root imports the private modules in /usr/lib/piano/boot (piano_bootslot, initramfs_archive, gki)
# and writes their byte code beside them. Package files all carry mtime 0, so a module that changes
# but keeps its size would still match its old .pyc after an upgrade. As Debian does for private
# module directories, drop the byte code on configure and before removal or an upgrade.
BOOT_PYCACHE = (' find "$DPKG_ROOT/usr/lib/piano/boot" -depth -type d -name __pycache__'
                ' -exec rm -rf -- {} + 2>/dev/null || true\n')
COMMON_LICENSES = {'GPL-2.0-only': 'GPL-2', 'GPL-2.0-or-later': 'GPL-2', 'Apache-2.0': 'Apache-2.0'}


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def spdx(path):
    """SPDX expression of a repository file; files without one are MIT (LICENSE)."""
    m = re.search(rb'SPDX-License-Identifier:\s*(.+?)\s*(?:\*/|-->)?\s*$', path.read_bytes()[:4096], re.M)
    return m.group(1).decode() if m else 'MIT'


def copyright_file(repo, paragraphs):
    """machine-readable debian/copyright: Files paragraphs, then one text per licence used."""
    def text(body):
        return ''.join(f' {line}\n' if line.strip() else ' .\n' for line in body.strip('\n').splitlines())
    mit = (repo / 'LICENSE').read_text().split('Permission is hereby granted', 1)[1].split('\n\nFiles carrying', 1)[0]
    bsd = (repo / 'LICENSES/alsa-ucm-conf-BSD-3-Clause.txt').read_text().split('All rights reserved.', 1)[1]
    full = {'MIT': 'Permission is hereby granted' + mit, 'BSD-3-Clause': bsd}
    # A licence text in LICENSES/ whose name is the SPDX identifier itself is the
    # text of that identifier. The other names there belong to a single import.
    for path in sorted((repo / 'LICENSES').glob('*.txt')):
        if re.fullmatch(r'[A-Za-z0-9.+-]+', path.stem) and path.stem not in full:
            full[path.stem] = path.read_text()
    out = 'Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/\n'
    used = []
    for files, holders, licence, comment in paragraphs:
        out += f'\nFiles: {" ".join(sorted(files))}\nCopyright: {holders}\nLicense: {licence}\n'
        if comment:
            out += 'Comment:\n' + text(comment)
        used += [i for i in re.split(r'\s+(?:AND|OR)\s+|[()]', licence) if i and i not in used]
    for licence in used:
        if licence in COMMON_LICENSES:
            body = f'On Debian systems the full text is in /usr/share/common-licenses/{COMMON_LICENSES[licence]}.'
            if licence.endswith('-or-later'):
                body = ('This program is free software; you can redistribute it and/or modify it under\n'
                        'the terms of the GNU General Public License as published by the Free Software\n'
                        'Foundation; either version 2 of the License, or (at your option) any later version.\n\n'
                        + body)
        elif licence in full:
            body = full[licence]
        else:
            raise ValueError(f'No licence text for {licence}')
        out += f'\nLicense: {licence}\n' + text(body)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True)
    for name in ('thp-live', 'mesa-build', 'busybox', 'avbtool'):
        ap.add_argument('--' + name, type=Path)
    ap.add_argument('--snap-graphics-build', type=Path, help='Verified build-mesa-root.py output')
    ap.add_argument('--version', required=True)
    ap.add_argument('--release-version', help='Project release advertised by the desktop notifier; defaults to --version')
    ap.add_argument('--mesa-ubuntu-inputs', type=Path, help='Original Ubuntu libdrm downloads')
    ap.add_argument('--release-id', help='Versioned local APT batch ID; required when packaging host Mesa')
    select = ap.add_mutually_exclusive_group()
    select.add_argument('--ram-debug-only', action='store_true', help='Build only the opt-in RAM diagnostics package; never part of the product set')
    select.add_argument('--support-only', action='store_true', help='Rebuild only the small device integration package')
    select.add_argument('--desktop-only', action='store_true', help='Build desktop policy without rebuilding locked support/Mesa inputs')
    select.add_argument('--mesa-only', action='store_true', help='Build only the verified desktop Mesa package')
    select.add_argument('--snap-graphics-only', action='store_true', help='Build only piano-snap-graphics')
    select.add_argument('--virtualization-only', action='store_true', help='Build optional VM userspace packages')
    ap.add_argument('--crosvm-build', type=Path)
    ap.add_argument('--windows-build', type=Path)
    a = ap.parse_args()
    if a.virtualization_only:
        if a.crosvm_build is None:
            ap.error('--virtualization-only requires --crosvm-build')
        subprocess.run(['python3', str(Path(__file__).resolve().parent / 'build-virtualization-debs.py'),
                        '--output', str(a.output), '--version', a.version,
                        '--crosvm-build', str(a.crosvm_build),
                        *(['--windows-build', str(a.windows_build)] if a.windows_build else [])], check=True)
        return
    if a.snap_graphics_only and not a.snap_graphics_build:
        ap.error('--snap-graphics-only requires --snap-graphics-build')
    if a.mesa_build and (not a.release_id or not a.mesa_ubuntu_inputs):
        ap.error('--mesa-build requires --release-id and --mesa-ubuntu-inputs')
    if a.mesa_only and not a.mesa_build:
        ap.error('--mesa-only requires --mesa-build')
    if not (a.desktop_only or a.snap_graphics_only or a.mesa_only or a.ram_debug_only):
        # The support package carries the device integration only; the desktop
        # package needs the verified Mesa build, so --support-only does not.
        required = ('thp_live', 'busybox', 'avbtool')
        if not a.support_only:
            required += ('mesa_build',)
        for name in required:
            if getattr(a, name) is None:
                ap.error('--' + name.replace('_', '-') + ' is required unless --desktop-only, '
                         '--snap-graphics-only or --mesa-only')
    repo = Path(__file__).resolve().parents[1]
    if a.avbtool is not None:
        avb_pin = json.loads((repo / 'tools/aosp-avb.json').read_text())
        if sha(a.avbtool) != avb_pin['avbtool_sha256']:
            ap.error('--avbtool differs from tools/aosp-avb.json; run tools/fetch-aosp-avb.sh')
    a.output.mkdir(parents=True, exist_ok=False)
    stages = a.output / 'stages'
    stages.mkdir()
    receipts = {}
    licences = {}  # stage root -> {installed path: SPDX expression} of files taken from this repository

    def copy(src, root, dest, mode=None):
        target = root / dest
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, target)
        target.chmod(mode if mode is not None else 0o644)
        if Path(src).resolve().is_relative_to(repo) and not Path(src).resolve().is_relative_to(repo / 'tools/local'):
            licences.setdefault(root, {})[dest] = spdx(Path(src))

    # Bytecode the tests leave next to the packaged scripts (git-ignored) is not part of a package.
    untracked = shutil.ignore_patterns('__pycache__')

    def tree(src, root, dest):
        for p in sorted(src.rglob('*')):
            if p.is_file() and not p.is_symlink() and '__pycache__' not in p.relative_to(src).parts:
                licences.setdefault(root, {})[str(Path(dest) / p.relative_to(src))] = spdx(p)

    def package(name, root, depends, description, postinst=None, recommends=None, third_party=(),
                prerm=None, postrm=None, conffiles=(), conflicts=None, preinst=None):
        """third_party: (files, copyright, licence, comment) paragraphs for files not from this repository;
        every other regular file is attributed to this repository under its SPDX header or MIT."""
        docs = root / 'usr/share/doc' / name
        docs.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(repo / 'NOTICE', docs / 'NOTICE')
        claimed = {f for paragraph in third_party for f in paragraph[0]}
        own = {}
        for p in root.rglob('*'):
            rel = str(p.relative_to(root))
            if p.is_file() and not p.is_symlink() and not any(rel == c or rel.startswith(c.rstrip('*'))
                                                              for c in claimed) and rel != f'usr/share/doc/{name}/NOTICE':
                own.setdefault(licences.get(root, {}).get(rel, 'MIT'), []).append(rel)
        paragraphs = [(files, PROJECT, licence, None) for licence, files in sorted(own.items())]
        paragraphs += [((f'usr/share/doc/{name}/NOTICE',), PROJECT, 'MIT', None), *third_party]
        (docs / 'copyright').write_text(copyright_file(repo, paragraphs))
        control = root / 'DEBIAN'
        control.mkdir()
        (control / 'control').write_text(
            f'Package: {name}\nVersion: {a.version}\nArchitecture: arm64\n'
            'Maintainer: Piano local build <piano@localhost>\n'
            f'Depends: {depends}\n' + (f'Recommends: {recommends}\n' if recommends else '') +
            (f'Conflicts: {conflicts}\n' if conflicts else '') +
            f'Description: {description}\n')
        if conffiles:
            for path in conffiles:
                if not (root / path.lstrip('/')).is_file():
                    raise ValueError(f'Missing conffile: {path}')
            (control / 'conffiles').write_text(''.join(path + '\n' for path in conffiles))
        for name_script, body in (('preinst', preinst), ('postinst', postinst), ('prerm', prerm), ('postrm', postrm)):
            if body:
                (control / name_script).write_text(body)
                (control / name_script).chmod(0o755)
        # Directories and executables ship 0755, other files 0644, whatever the
        # build host's umask and checkout modes were.
        for p in (root, *root.rglob('*')):
            if not p.is_symlink():
                p.chmod(0o755 if p.is_dir() or p.stat().st_mode & 0o111 else 0o644)
        owned = {str(p.relative_to(root)): sha(p) for p in root.rglob('*')
                 if p.is_file() and not p.is_symlink() and not p.is_relative_to(control)}
        deb = a.output / f'{name}_{a.version}_arm64.deb'
        subprocess.run(['dpkg-deb', '--root-owner-group', '-Zxz', '-z1', '--build', str(root), str(deb)],
                       check=True, env=dict(os.environ, SOURCE_DATE_EPOCH=os.environ.get('SOURCE_DATE_EPOCH', '0')))
        receipts[name] = {'file': deb.name, 'sha256': sha(deb), 'files': owned}

    if a.ram_debug_only:
        debug = stages / 'piano-ram-debug'
        shutil.copytree(repo / 'packaging/piano-ram-debug', debug, ignore=untracked)
        tree(repo / 'packaging/piano-ram-debug', debug, '.')
        for p in debug.rglob('*'):
            if p.is_file() and p.read_bytes().startswith(b'#!'):
                p.chmod(0o755)
        package('piano-ram-debug', debug, 'piano-device-support (>= 1.2.0)',
                'Explicit RAM-only development console assets (not a product dependency)')
        (a.output / 'manifest.json').write_text(json.dumps(receipts, indent=2) + '\n')
        return

    if a.snap_graphics_build:
        build = a.snap_graphics_build
        manifest = json.loads((build / 'manifest.json').read_text())
        source = json.loads((repo / 'mesa/source.json').read_text())
        if manifest['source'] != source or manifest['build']['profile'] != 'gpu-2404':
            raise ValueError('snap provider does not match the piano Mesa source lock/profile')
        snap = build / manifest['package']['file']
        if snap.name != manifest['package']['file'] or sha(snap) != manifest['package']['sha256']:
            raise ValueError('snap provider hash/path mismatch')
        metadata = json.loads(subprocess.check_output(['unsquashfs', '-cat', str(snap), 'meta/snap.yaml']))
        if (metadata['name'] != 'piano-mesa-2404' or metadata['base'] != 'core24'
                or metadata['architectures'] != ['arm64'] or metadata['version'] != manifest['version']
                or metadata['slots'] != {'gpu-2404': {'interface': 'content', 'read': ['$SNAP']}}):
            raise ValueError('incompatible snap provider metadata')
        graphics = stages / 'piano-snap-graphics'
        shutil.copytree(repo / 'packaging/piano-snap-graphics', graphics, ignore=untracked)
        tree(repo / 'packaging/piano-snap-graphics', graphics, '.')
        payload = 'usr/share/piano/snaps/'
        copy(snap, graphics, payload + 'piano-mesa-2404.snap')
        (graphics / payload / 'provider.json').write_text(json.dumps(
            {'name': metadata['name'], 'version': metadata['version'], 'sha256': sha(snap)}, indent=2) + '\n')
        copy(build / 'manifest.json', graphics, 'usr/share/doc/piano-snap-graphics/provider-build.json')
        package('piano-snap-graphics', graphics, 'python3, snapd, init-system-helpers',
                'Adreno 830 Mesa content provider for core24 gpu-2404 snaps',
                '#!/bin/sh\nset -e\nif [ "$1" = configure ]; then\n'
                ' rm -f /var/lib/piano/snap-graphics-configured\n'
                ' deb-systemd-helper enable piano-snap-graphics.service >/dev/null\nfi\n',
                third_party=[((payload + 'piano-mesa-2404.snap',),
                              'Mesa, GLVND, Vulkan, Ubuntu runtime and provider-tool contributors',
                              'GPL-2.0-only', 'This is an aggregate, not a relicensing of Mesa/runtime libraries.\n'
                              'The stock mesa-2404 payload retains its MIT metadata and per-library licences.\n'
                              'Full upstream notices and source/build provenance are inside the snap at\n'
                              '/usr/share/doc/piano-mesa-2404/; see provider-build.json beside this file.')],
                prerm='#!/bin/sh\nset -e\nif [ "$1" = remove ]; then\n'
                      ' deb-systemd-invoke stop piano-snap-graphics.service >/dev/null || true\n'
                      ' deb-systemd-helper disable piano-snap-graphics.service >/dev/null\nfi\n',
                postrm='#!/bin/sh\nset -e\nif [ "$1" = purge ]; then\n'
                       ' deb-systemd-helper purge piano-snap-graphics.service >/dev/null\n'
                       ' rm -f /var/lib/piano/snap-graphics-configured\nfi\n'
                       'if [ -d /run/systemd/system ]; then\n'
                       ' systemctl --system daemon-reload >/dev/null || true\nfi\n')
        if a.snap_graphics_only:
            (a.output / 'manifest.json').write_text(json.dumps(receipts, indent=2) + '\n')
            return

    if not (a.desktop_only or a.mesa_only):
        support = stages / 'piano-device-support'
        shutil.copytree(repo / 'packaging/piano-device-support', support, ignore=untracked)
        tree(repo / 'packaging/piano-device-support', support, '.')
        # Trees the OnePlus Pad 2 Pro packages byte for byte: charge policy and text input.
        for shared in (repo / 'device/charge-policy', repo / 'device/text-input'):
            shutil.copytree(shared, support, dirs_exist_ok=True, ignore=untracked)
            tree(shared, support, '.')
            # Package the shared files with the same modes on both boards, regardless of checkout umask.
            for source in shared.rglob('*'):
                if source.is_file():
                    installed = support / source.relative_to(shared)
                    installed.chmod(0o755 if source.stat().st_mode & 0o111 else 0o644)
        for p in support.rglob('*'):
            if p.is_file() and p.read_bytes().startswith(b'#!'):
                p.chmod(0o755)
        copy(repo / 'device/virtualization/piano-gunyah-load', support, 'usr/libexec/piano/piano-gunyah-load', 0o755)
        copy(repo / 'device/check/piano-check', support, 'usr/bin/piano-check', 0o755)
        # Keyboard cover authentication (device/keyboard/auth): cross-compiled with fixed flags against the
        # vendored sources, headers and static libraries; the stock devauth TA beside it.
        auth = repo / 'device/keyboard/auth'
        daemon = support / 'usr/libexec/piano-keyboard-auth'
        daemon.parent.mkdir(parents=True, exist_ok=True)
        mink = 'minkipc/listeners'
        subprocess.run(['aarch64-linux-gnu-gcc', '-O2', '-pthread', f'-ffile-prefix-map={auth}=.', '-o', str(daemon), 'main.c',
                        *sorted(str(f.relative_to(auth)) for f in (auth / mink / 'librpmbservice').glob('*.c')),
                        f'{mink}/listenercbo/src/CListenerCBO.c', '-Igenerated', f'-I{mink}/listenercbo/include', '-Iinclude',
                        '-Iminkipc/libminkadaptor/include', '-Llib', '-lminkadaptor', '-lqcomtee', '-lqcbor'], cwd=auth, check=True)
        daemon.chmod(0o755)
        copy(auth / 'devauth.mbn', support, 'usr/lib/piano-keyboard-auth/devauth.mbn', 0o644)
        copy(auth / 'README.md', support, 'usr/share/doc/piano-device-support/keyboard-auth.md', 0o644)
        copy(repo / 'device/boot/piano-emergency-android', support, 'usr/libexec/piano/piano-emergency-android', 0o755)
        copy(repo / 'device/boot/piano-boot-switch', support, 'usr/sbin/piano-boot-switch', 0o755)
        copy(repo / 'device/boot/piano-slot-success', support, 'usr/sbin/piano-slot-success', 0o755)
        copy(repo / 'device/boot/switch-common.sh', support, 'usr/lib/piano/boot/switch-common.sh', 0o644)
        copy(repo / 'device/boot/piano_bootslot.py', support, 'usr/lib/piano/boot/piano_bootslot.py', 0o644)
        copy(a.thp_live, support, 'usr/libexec/piano/piano-thp-live', 0o755)
        copy(a.busybox, support, 'usr/libexec/piano/busybox', 0o755)
        copy(repo / 'device/platform/piano-physical-platform', support, 'usr/libexec/piano/piano-physical-platform', 0o755)
        copy(repo / 'device/bluetooth/bluetooth-address.py', support, 'usr/libexec/piano/bluetooth-address', 0o755)
        copy(repo / 'device/bluetooth/piano-pen-radio.py', support, 'usr/libexec/piano/piano-pen-radio', 0o755)
        copy(repo / 'device/bluetooth/p81c-radio.json', support, 'usr/share/piano/pen/p81c-radio.json', 0o644)
        copy(repo / 'initramfs/usb-diag', support, 'usr/libexec/piano/usb-diag', 0o755)
        network = json.loads((repo / 'initramfs/network.json').read_text())
        (support / 'etc/piano-network').write_text(''.join(f'PIANO_{k.upper()}={v}\n' for k, v in network.items()))
        # build-persistent-boot.py imports initramfs_archive from its own directory.
        for source, name in [(repo / 'tools/build-persistent-boot.py', 'build-persistent-boot.py'),
                             (repo / 'tools/initramfs_archive.py', 'initramfs_archive.py'),
                             (repo / 'tools/local/aosp-mkbootimg/mkbootimg.py', 'mkbootimg.py'),
                             (a.avbtool, 'avbtool.py')]:
            copy(source, support, 'usr/lib/piano/boot/' + name, 0o755)
        shutil.copytree(repo / 'tools/local/aosp-mkbootimg/gki', support / 'usr/lib/piano/boot/gki',
                        ignore=shutil.ignore_patterns('__pycache__', '*test*'))
        # piano-boot-update runs the packaged copy: it must import from the package alone.
        subprocess.run(['python3', '-E', '-s', '-B', str((support / 'usr/lib/piano/boot/build-persistent-boot.py').resolve()), '--help'],
                       check=True, stdout=subprocess.DEVNULL, cwd='/')
        busybox = re.search(r'^package=busybox-static_(\S+)_arm64\.deb$',
                            (repo / 'tools/fetch-busybox-arm64.sh').read_text(), re.M).group(1)
        support_third_party = [
            (('usr/share/gnome-shell/extensions/kimpanel@kde.org/*',
              'usr/share/glib-2.0/schemas/org.gnome.shell.extensions.kimpanel.gschema.xml'),
             'Weng Xuetian and the kimpanel contributors', 'GPL-2.0-or-later',
             'The kimpanel GNOME Shell extension, wengxt/gnome-shell-extension-kimpanel b1e7718, as its\n'
             'CMake install lays it out (metadata.json from metadata.json.in); see NOTICE.'),
            (('usr/libexec/piano-keyboard-auth',),
             'map220v; ianchb; Qualcomm Technologies, Inc. and/or its subsidiaries; Qualcomm Innovation Center, Inc.; '
             'Laurence Lundblade and the QCBOR contributors; ' + PROJECT, 'BSD-3-Clause-Clear AND BSD-3-Clause',
             'Built from device/keyboard/auth: main.c adapted from ianchb/sheng_devauth bac03b5 (map220v, ianchb);\n'
             'the RPMB and listener sources of qualcomm/minkipc ff9eaf9 (BSD-3-Clause-Clear); the static libminkadaptor,\n'
             'libqcomtee and libqcbor of sheng_devauth bac03b5 (minkipc, quic-teec, QCBOR; see lib/LICENSE). See NOTICE.'),
            (('usr/lib/piano-keyboard-auth/devauth.mbn',), 'Respective rights holders of the stock firmware',
             'LicenseRef-Proprietary-Firmware', 'The stock devauth trusted application (modem_a, OS3.0.303.0.WPYCNXM), unmodified.'),
            (('usr/libexec/piano/piano-pen-radio',), 'slwyts; ' + PROJECT,
             'BSD-2-Clause-Patent', 'Command sequencing adapted from Project-SunUEFI; see NOTICE.'),
            (('usr/share/piano/pen/p81c-radio.json',),
             'Respective rights holders of the stock configuration; slwyts (transcription)',
             'LicenseRef-Stock-Pen-Parameters', 'Generic stock radio parameters, without per-unit identities; see NOTICE.'),
            (('usr/libexec/piano/bluetooth-address',), 'slwyts and piano mainline contributors', 'MIT',
             'Adapted from slwyts/Project-SunUEFI 6a8763d010adb00b18911d6d12e6dd02869f98b9;\n'
             'linux/bsp/common/usr/lib/piano/bluetooth-address.py (see NOTICE).'),
            (('usr/lib/piano/boot/mkbootimg.py', 'usr/lib/piano/boot/gki/*'), 'The Android Open Source Project',
             'Apache-2.0', 'AOSP platform/system/tools/mkbootimg, the checkout pinned by tools/fetch-aosp-mkbootimg.sh;\n'
             'unmodified, tests excluded.'),
            (('usr/lib/piano/boot/avbtool.py',), 'The Android Open Source Project', 'MIT',
             'AOSP platform/external/avb avbtool.py, unmodified; its MIT notice is in the file header.'),
            (('usr/libexec/piano/busybox',),
             'Erik Andersen, Rob Landley, Denys Vlasenko and other BusyBox contributors', 'GPL-2.0-only',
             f'The busybox-static {busybox} arm64 binary from Ubuntu, unmodified (pinned by\n'
             'tools/fetch-busybox-arm64.sh). Its corresponding source is the Ubuntu source package\n'
             f'busybox {busybox}: https://launchpad.net/ubuntu/+source/busybox/{busybox}'),
            (('usr/libexec/piano/piano-thp-live',), 'ianchb; slwyts; Niels Lohmann; ' + PROJECT,
             'Apache-2.0 AND MIT AND BSD-2-Clause-Patent', 'Built from device/piano-thp: files adapted from ianchb/xiaomi-sheng-thp are\n'
             'Apache-2.0; SunUEFI pen framing is BSD-2-Clause-Patent (see NOTICE); it includes the MIT nlohmann JSON headers.'),
        ]
        package('piano-device-support', support,
                'python3, python3-gi, python3-pyudev, libsystemd0, ir-keytable, openssl, device-tree-compiler, dracut, kmod, init-system-helpers, udev, systemd, libpam-modules, pkexec, polkitd, '
                'piano-local-firmware (>= 0.9+os3.0.303.0)',
                'Piano platform, touchscreen and persistent boot integration',
                '#!/bin/sh\nset -e\nif [ "$1" = configure ]; then\n' + BOOT_PYCACHE +
                ' systemd-sysusers /usr/lib/sysusers.d/piano-gunyah.conf /usr/lib/sysusers.d/piano-pen.conf\n'
                ' if [ -d /run/udev ] && [ "$(stat -Lc %d:%i /)" = "$(stat -Lc %d:%i /proc/1/root 2>/dev/null || true)" ]; then\n'
                '  udevadm control --reload-rules\n'
                '  if [ -e /sys/class/misc/gunyah ]; then udevadm trigger --action=change /sys/class/misc/gunyah; fi\n'
                ' fi\n'
                # piano-thp.service is udev-activated only; remove the multi-user.target link
                # and deb-systemd-helper state left by versions that enabled it.
                ' deb-systemd-helper purge piano-thp.service >/dev/null\n'
                # Retire the old default console and its persistent enablement.
                ' deb-systemd-invoke stop piano-debug.service >/dev/null || true\n'
                ' deb-systemd-helper purge piano-debug.service >/dev/null\n'
                ' deb-systemd-helper enable piano-slot-success.service '
                'piano-debug-timeout.service piano-emergency-android.service piano-pen-radio.service piano-keyboard-auth.service piano-wlan-region.service tablet-charge-sample.timer tablet-charge-events.service >/dev/null\n'
                # Shipped unit files change between versions (restart policy, dependencies);
                # the running manager must read them before the next activation.
                ' if [ -d /run/systemd/system ]; then systemctl --system daemon-reload >/dev/null || true; fi\n'
                ' if [ -d /run/systemd/system ]; then deb-systemd-invoke start tablet-charge-sample.timer tablet-charge-events.service >/dev/null || true; fi\n'
                'fi\n',
                prerm='#!/bin/sh\nset -e\ncase "$1" in remove|upgrade|deconfigure)\n' + BOOT_PYCACHE + ';;\nesac\n'
                      'if [ "$1" = remove ]; then\n'
                      ' deb-systemd-invoke stop piano-emergency-android.service piano-pen-radio.service piano-keyboard-auth.service tablet-charge-sample.timer tablet-charge-events.service >/dev/null || true\n'
                      ' deb-systemd-helper disable piano-emergency-android.service piano-pen-radio.service piano-keyboard-auth.service piano-wlan-region.service tablet-charge-sample.timer tablet-charge-events.service >/dev/null\nfi\n',
                postrm='#!/bin/sh\nset -e\nif [ "$1" = purge ]; then\n'
                       ' deb-systemd-helper purge piano-emergency-android.service piano-pen-radio.service piano-keyboard-auth.service piano-wlan-region.service tablet-charge-sample.timer tablet-charge-events.service >/dev/null\n'
                       ' rm -- /var/lib/tablet-charge/behaviour 2>/dev/null || true\n'
                       ' rmdir /var/lib/tablet-charge 2>/dev/null || true\nfi\n',
                recommends='openssh-server',  # developer mode only; piano-devmode refuses without sshd
                third_party=support_third_party,
                conffiles=['/etc/security/limits.d/90-piano-gunyah.conf', '/etc/dracut.conf.d/91-piano-gunyah.conf'],
                conflicts='piano-mipps-auth')
        if a.support_only:
            (a.output / 'manifest.json').write_text(json.dumps(receipts, indent=2) + '\n')
            return

    if not a.desktop_only:
        subprocess.run(['python3', str(repo / 'tools/package-mesa.py'),
                        '--mesa-build', str(a.mesa_build), '--output', str(a.output),
                        '--version', a.version, '--release-id', a.release_id,
                        '--ubuntu-inputs', str(a.mesa_ubuntu_inputs)], check=True)
        receipts['piano-mesa'] = json.loads((a.output / 'mesa-package.json').read_text())
        if a.mesa_only:
            (a.output / 'manifest.json').write_text(json.dumps(receipts, indent=2) + '\n')
            return

    desktop = stages / 'piano-ubuntu-desktop'
    shutil.copytree(repo / 'packaging/piano-ubuntu-desktop', desktop, ignore=untracked)
    tree(repo / 'packaging/piano-ubuntu-desktop', desktop, '.')
    stage_app_center(desktop / 'usr/share/tablet-app-center')
    release_file = desktop / 'usr/share/mainline-release/version'
    release_file.parent.mkdir(parents=True, exist_ok=True)
    release_file.write_text((a.release_version or a.version) + '\n')
    shutil.copytree(repo / 'packaging/firefox-snap-migration', desktop, dirs_exist_ok=True, ignore=untracked)
    tree(repo / 'packaging/firefox-snap-migration', desktop, '.')
    copy(repo / 'device/keyboard/README.md', desktop,
         'usr/share/doc/piano-ubuntu-desktop/keyboard.md')
    # Distribution-specific configuration consumes the board profiles once.
    tuned = repo / 'device/power/tuned'
    for profile in sorted((tuned / 'profiles').glob('piano-*/tuned.conf')):
        copy(profile, desktop, 'usr/lib/tuned/profiles/' + str(profile.relative_to(tuned / 'profiles')))
    # Ubuntu tuned-ppd owns ppd.conf; a service mount supplies our separate conffile.
    copy(tuned / 'ppd.conf', desktop, 'etc/tuned/piano-ppd.conf')
    copy(tuned / 'README.md', desktop, 'usr/share/doc/piano-ubuntu-desktop/power-profiles.md')
    # ALSA UCM for the internal-microphone card (device/audio/ucm2, MIT/BSD-3-Clause, see NOTICE);
    # its conf.d entry is a relative symlink, kept as one.
    shutil.copytree(repo / 'device/audio/ucm2', desktop / 'usr/share/alsa/ucm2', symlinks=True)
    tree(repo / 'device/audio/ucm2', desktop, 'usr/share/alsa/ucm2')
    # The speaker up-mix is a stream property: the same file for PulseAudio and native PipeWire clients.
    upmix = 'usr/share/pipewire/pipewire-pulse.conf.d/50-piano-speaker-upmix.conf'
    copy(repo / 'packaging/piano-ubuntu-desktop' / upmix, desktop,
         'usr/share/pipewire/client.conf.d/50-piano-speaker-upmix.conf')
    (desktop / 'usr/libexec/piano/gunyahvm-favorite').chmod(0o755)
    # fake-hwclock: the RTC cannot be set; it restores the time saved at shutdown or hourly.
    cohort = json.loads((repo / 'packaging/desktop-packages.json').read_text())
    depends = [f"{name} ({version if version.startswith('>= ') else '= ' + version})"
               for name, version in cohort.items()]
    # A package the desktop set pins exactly (gnome-shell while the brightness backport is carried)
    # takes the pin in place of the floor below; the floor returns when the pin leaves the set.
    floors = ['wireplumber (>= 0.5.13-1ubuntu1.1)', 'gdm3', 'gnome-shell (>= 50)', 'colord', 'colord-data',
              'python3-gi', 'fake-hwclock', 'python3', 'console-setup', 'snapd', 'init-system-helpers',
              'tuned-ppd (>= 2.25.1)', 'showtime', 'gstreamer1.0-plugins-base', 'gstreamer1.0-plugins-good',
              'gstreamer1.0-plugins-bad', 'gstreamer1.0-libav']
    depends = ', '.join(depends + [floor for floor in floors if floor.split()[0] not in cohort])
    retire_pins = ('dpkg-maintscript-helper rm_conffile /etc/apt/preferences.d/piano-resources '
                   '1.6.0-2~ piano-ubuntu-desktop -- "$@"\n'
                   'dpkg-maintscript-helper rm_conffile /etc/apt/preferences.d/piano-power-button-lock '
                   '1.6.0-2~ piano-ubuntu-desktop -- "$@"\n')
    package('piano-ubuntu-desktop', desktop, depends,
            'Piano Ubuntu desktop defaults: graphics, clock without RTC, speaker up-mix and UCM, '
            'GNOME Shell 50 on-screen keyboard guard',
            '#!/bin/sh\nset -e\n' + retire_pins + 'if [ "$1" = configure ]; then\n'
            ' if ! grep -q "^CHASSIS=" /etc/machine-info 2>/dev/null; then\n'
            '  if [ ! -e /etc/machine-info ]; then\n'
            '   install -m 0644 /dev/null /etc/machine-info\n'
            '  fi\n'
            '  sed -i -e \'$a\\\' /etc/machine-info\n'
            '  printf "CHASSIS=convertible\\n" >> /etc/machine-info\n'
            ' fi\n'
            ' deb-systemd-helper --user purge mainline-release-notifier.timer >/dev/null\n'
            ' systemd-tmpfiles --create piano-kernel-retention.conf\n'
            ' deb-systemd-helper enable tablet-app-center-install.service >/dev/null\n'
            ' deb-systemd-helper enable piano-firefox-snap-remove.service >/dev/null\n'
            ' deb-systemd-helper --user enable piano-panel-srgb.service >/dev/null\n deb-systemd-helper --user enable piano-speaker-rotation.service >/dev/null\n'
            'fi\n',
            preinst='#!/bin/sh\nset -e\n' + retire_pins,
            prerm='#!/bin/sh\nset -e\nif [ "$1" = remove ]; then\n'
                  ' deb-systemd-helper disable tablet-app-center-install.service >/dev/null\n'
            ' deb-systemd-helper --user disable piano-panel-srgb.service >/dev/null\n deb-systemd-helper --user disable piano-speaker-rotation.service >/dev/null\n'
                  'fi\n',
            postrm='#!/bin/sh\nset -e\n' + retire_pins + 'if [ "$1" = purge ]; then\n'
                   ' if [ -f /etc/machine-info ]; then\n'
                   '  sed -i \'/^CHASSIS=convertible$/d\' /etc/machine-info\n'
                   '  if [ ! -s /etc/machine-info ]; then rm -f /etc/machine-info; fi\n'
                   ' fi\n'
                   ' rm -f /etc/apt/apt.conf.d/90-piano-kernel-retention\n'
                   ' deb-systemd-helper purge tablet-app-center-install.service >/dev/null\n'
            ' deb-systemd-helper --user purge piano-panel-srgb.service >/dev/null\n deb-systemd-helper --user purge piano-speaker-rotation.service >/dev/null\n'
                   'fi\n',
            conffiles=['/etc/tuned/piano-ppd.conf',
                       '/etc/xdg/mimeapps.list'],
            third_party=[(('usr/share/alsa/ucm2/*',),
                          '2026 bluseliu50 and piano mainline contributors; '
                          '2019 Advanced Linux Sound Architecture (ALSA) project', 'MIT AND BSD-3-Clause',
                          'device/audio/ucm2, adapted from blu-sharky/debian-piano and alsa-ucm-conf (see NOTICE).')])
    (a.output / 'manifest.json').write_text(json.dumps(receipts, indent=2) + '\n')
    print('Local packages created; no packages installed or device accessed')


if __name__ == '__main__':
    main()
