#!/usr/bin/env python3
"""Patch a Steam appinfo launch entry using Steam Metadata Editor's appinfo.py."""
import argparse
import copy
import os
from pathlib import Path
import shutil
import sys
import tempfile
from datetime import datetime
import traceback

APPID = 1328670
EXE = 'Game/Launcher/MassEffectLauncher.exe'
WORKDIR = 'Game/Launcher'

def set_launch(appinfo, index):
    launch = find_launches(appinfo)
    if not isinstance(launch, dict):
        raise ValueError('No config/launch section found')
    entry = launch[index]
    if not isinstance(entry, dict):
        raise ValueError('Launch entry is not an object')
    entry['executable'] = EXE
    entry['workingdir'] = WORKDIR

def find_launches(value):
    if isinstance(value, dict):
        config = value.get('config')
        if isinstance(config, dict) and isinstance(config.get('launch'), dict):
            return config['launch']
        for child in value.values():
            found = find_launches(child)
            if found is not None:
                return found
    return None

def describe_launches(value):
    found = []
    def walk(node, path=''):
        if isinstance(node, dict):
            config = node.get('config')
            if isinstance(config, dict) and isinstance(config.get('launch'), dict):
                found.append((path + '/config/launch', copy.deepcopy(config['launch'])))
            for key, child in node.items():
                walk(child, path + '/' + str(key))
    walk(value)
    return found

def dump_ea_fields(value, path=''):
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = path + '/' + str(key)
            text = (str(key) + ' ' + repr(child)).lower()
            if any(term in text for term in ('ea', 'origin', 'installscript', 'install_script', 'dependency', 'redist', 'launch', 'runtime', 'command', 'process')):
                print(child_path, '=', repr(child)[:4000])
            dump_ea_fields(child, child_path)
    elif isinstance(value, list):
        for i, child in enumerate(value):
            dump_ea_fields(child, path + '/' + str(i))

def find_vdf(explicit):
    if explicit:
        return Path(explicit).expanduser().resolve()
    for p in (Path.home()/'.local/share/Steam/appcache/appinfo.vdf', Path.home()/'.steam/steam/appcache/appinfo.vdf'):
        if p.is_file():
            return p.resolve()
    raise FileNotFoundError('Steam appcache/appinfo.vdf not found; use --vdf PATH')

def main():
    parser = argparse.ArgumentParser(description='Inspect or patch Mass Effect LE Steam metadata. Fully close Steam before --apply.')
    parser.add_argument('--vdf', help='Path to appinfo.vdf')
    parser.add_argument('--index', help='Launch entry index, e.g. 0')
    parser.add_argument('--apply', action='store_true', help='Actually write changes; close Steam completely first')
    parser.add_argument('--dump-ea', action='store_true', help='Print EA/install-script fields without changing anything')
    parser.add_argument('--dump-runtime', action='store_true', help='Dump runtime/installer fields without changing anything')
    args = parser.parse_args()
    source = Path(__file__).resolve().parent / 'src'
    sys.path.insert(0, str(source))
    from appinfo import Appinfo
    path = find_vdf(args.vdf)
    app = Appinfo(str(path))
    if APPID not in app.parsedAppInfo:
        raise ValueError('AppID 1328670 not found in appinfo.vdf')
    sections = app.parsedAppInfo[APPID]['sections']
    if args.dump_ea:
        dump_path = Path('/sdcard/Download/ea-fields.txt')
        with dump_path.open('w', encoding='utf-8') as dump:
            import contextlib
            with contextlib.redirect_stdout(dump):
                dump_ea_fields(sections)
        print('EA field dump:', dump_path)
        return
    if args.dump_runtime:
        dump_path = Path('/sdcard/Download/runtime-fields.txt')
        with dump_path.open('w', encoding='utf-8') as dump:
            import contextlib
            with contextlib.redirect_stdout(dump):
                dump_ea_fields(sections)
        print('Runtime field dump:', dump_path)
        return
    entries = find_launches(sections)
    if entries is None:
        raise ValueError('No config/launch section found; no changes made')
    if not entries:
        raise ValueError('No launch entries found; no changes made')
    print('Steam metadata:', path)
    print('AppID:', APPID)
    for key, entry in entries.items():
        print('\nEntry', key)
        for field in ('description', 'executable', 'workingdir', 'arguments', 'config'):
            if field in entry: print(' ', field, '=', entry[field])
    print('\nRequested executable:', EXE, '\nRequested workingdir:', WORKDIR)
    if not args.apply:
        print('\nRead only. To edit choose an entry and run: python3 patch_mass_effect.py --index NUMBER --apply')
        return
    if args.index not in entries:
        raise ValueError('Specify an existing entry with --index; no changes made')
    print('\nSteam must be fully closed, including background processes.')
    print('Applying without confirmation because --apply was specified.')
    original = path.read_bytes()
    backup = path.with_name(path.name + '.backup-me-' + datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    with open(backup, 'xb') as out:
        out.write(original)
        out.flush()
        os.fsync(out.fileno())
    set_launch(sections, args.index)
    expected_launch = copy.deepcopy(entries[args.index])
    with log_path.open('a', encoding='utf-8') as log:
        log.write('\n--- before update ---\n')
        log.write(repr(describe_launches(sections)) + '\n')
    app.update_app(APPID)
    # appinfo.py mutates the parsed header during update_app; serialize the
    # already-updated byte buffer to a temporary file, then verify fields only.
    app.update_string_offset_and_count()
    fd, temp = tempfile.mkstemp(prefix='.appinfo-me-', dir=str(path.parent))
    try:
        with os.fdopen(fd, 'wb') as out:
            out.write(app.appinfoData)
            out.flush()
            os.fsync(out.fileno())
        with log_path.open('a', encoding='utf-8') as log:
            log.write('\n--- serialized temp ---\n')
            log.write(repr(describe_launches(Appinfo(temp).parsedAppInfo[APPID]['sections'])) + '\n')
        if path.read_bytes() != original:
            raise RuntimeError('appinfo.vdf changed since it was read; original not replaced')
        shutil.copymode(path, temp)
        os.replace(temp, path)
        temp = None
        verify_entries = find_launches(Appinfo(str(path)).parsedAppInfo[APPID]['sections'])
        with log_path.open('a', encoding='utf-8') as log:
            log.write('\n--- after replace ---\n')
            log.write(repr(describe_launches(Appinfo(str(path)).parsedAppInfo[APPID]['sections'])) + '\n')
        if (verify_entries is None or args.index not in verify_entries or
                verify_entries[args.index].get('executable') != EXE or
                verify_entries[args.index].get('workingdir') != WORKDIR):
            shutil.copy2(backup, path)
            raise RuntimeError('Post-write verification failed; restored original from: ' + str(backup))
    finally:
        if temp and os.path.exists(temp): os.unlink(temp)
    print('Saved and verified entry', args.index)
    print('Backup:', backup)
    print('Steam may overwrite appinfo.vdf later; run this script again if needed.')

if __name__ == '__main__':
    log_path = Path(__file__).with_name('patch_mass_effect.log')
    try: main()
    except Exception as exc:
        print('Error:', exc, file=sys.stderr)
        with log_path.open('a', encoding='utf-8') as log:
            log.write('\n--- error ---\n')
            traceback.print_exc(file=log)
        print('Full traceback:', log_path, file=sys.stderr)
        sys.exit(1)
