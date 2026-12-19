# -*- coding: utf-8 -*-
"""
Upstream sync orchestrator for Red Light ES Kodi Repository.

Checks https://repo.redwizard.xyz/redwizardrepo/main/addons.xml for a new official
plugin.video.redlight release, downloads it, applies the ES/EN bilingual patch
(optionally auto-translating brand-new strings via GEMINI_API_KEY), validates all
Python & XML files, publishes the new ZIP, and rebuilds repo/addons.xml + .md5.
"""
import argparse
import json
import os
import sys
import tempfile
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SCRIPTS_DIR)
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import generate_repo
import patch_redlight_i18n

UPSTREAM_BASE = 'https://repo.redwizard.xyz/redwizardrepo/main'
UPSTREAM_ADDONS_XML = f'{UPSTREAM_BASE}/addons.xml'
KODI_UA = 'Kodi/21.0'


def fetch_bytes(url):
    req = urllib.request.Request(url, headers={'User-Agent': KODI_UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


def get_upstream_redlight_version():
    data = fetch_bytes(UPSTREAM_ADDONS_XML)
    root = ET.fromstring(data)
    for addon in root.findall('addon'):
        if addon.attrib.get('id') == 'plugin.video.redlight':
            return addon.attrib.get('version', '').strip()
    raise RuntimeError('plugin.video.redlight not found in upstream addons.xml')


def load_state(state_path):
    if os.path.isfile(state_path):
        with open(state_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}


def save_state(state_path, state):
    with open(state_path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
        f.write('\n')


def write_gh_output(key, value):
    out_file = os.environ.get('GITHUB_OUTPUT')
    if out_file:
        with open(out_file, 'a', encoding='utf-8') as f:
            f.write(f'{key}={value}\n')


def write_gh_summary(markdown_text):
    summary_file = os.environ.get('GITHUB_STEP_SUMMARY')
    if summary_file:
        with open(summary_file, 'a', encoding='utf-8') as f:
            f.write(markdown_text + '\n')


def main():
    ap = argparse.ArgumentParser(description='Sync official Red Light release and build bilingual ES/EN Kodi repo')
    ap.add_argument('--force', action='store_true', help='Rebuild even if upstream version matches state.json')
    ap.add_argument('--revision', type=int, default=None, help='Override 4th version segment (e.g. 2 -> 3.3.9.2)')
    ap.add_argument('--local-zip', default='', help='Optional local official zip path instead of downloading')
    args = ap.parse_args()

    state_path = os.path.join(ROOT_DIR, 'state.json')
    state = load_state(state_path)

    if args.local_zip:
        with zipfile.ZipFile(args.local_zip, 'r') as zf:
            ax = ET.fromstring(zf.read('plugin.video.redlight/addon.xml'))
            upstream_ver = ax.attrib['version'].strip()
    else:
        upstream_ver = get_upstream_redlight_version()

    prev_upstream = state.get('upstream_version', '')
    prev_rev = int(state.get('revision', 0))

    print(f'[INFO] Upstream plugin.video.redlight: {upstream_ver} (last synced: {prev_upstream or "none"})')

    if not args.force and upstream_ver == prev_upstream:
        print('[INFO] Already up to date. Nothing to do.')
        write_gh_output('updated', 'false')
        write_gh_summary(f'### Red Light ES Sync\n- Official version `{upstream_ver}` is already synced as `{state.get("published_version")}`.')
        return

    if args.revision is not None:
        rev = args.revision
    elif upstream_ver == prev_upstream:
        rev = prev_rev + 1
    else:
        rev = 1

    published_ver = f'{upstream_ver}.{rev}'
    print(f'[INFO] Building bilingual release: {published_ver} (from official {upstream_ver})')

    rl_repo_dir = os.path.join(ROOT_DIR, 'repo', 'plugin.video.redlight')
    os.makedirs(rl_repo_dir, exist_ok=True)
    out_zip_name = f'plugin.video.redlight-{published_ver}.zip'
    out_zip_path = os.path.join(rl_repo_dir, out_zip_name)

    api_key = os.environ.get('GEMINI_API_KEY', '').strip()

    with tempfile.TemporaryDirectory(prefix='rl_sync_') as tmp:
        if args.local_zip:
            src_zip = args.local_zip
        else:
            zip_url = f'{UPSTREAM_BASE}/plugin.video.redlight/plugin.video.redlight-{upstream_ver}.zip'
            print(f'[INFO] Downloading {zip_url} ...')
            src_zip = os.path.join(tmp, f'plugin.video.redlight-{upstream_ver}.zip')
            with open(src_zip, 'wb') as f:
                f.write(fetch_bytes(zip_url))

        tmp_out_zip = os.path.join(tmp, out_zip_name)
        stats = patch_redlight_i18n.patch_zip(
            input_zip=src_zip,
            output_zip=tmp_out_zip,
            published_version=published_ver,
            translations_dir=os.path.join(SCRIPTS_DIR, 'translations'),
            templates_dir=os.path.join(SCRIPTS_DIR, 'templates'),
            api_key=api_key,
            save_dicts=True,
        )

        # Remove older zip versions in repo/plugin.video.redlight/ to keep git lean
        for fn in os.listdir(rl_repo_dir):
            if fn.endswith('.zip') and fn != out_zip_name:
                os.remove(os.path.join(rl_repo_dir, fn))

        # Copy validated zip & extract addon.xml, icon.png, fanart.jpg for Kodi repo metadata
        with open(tmp_out_zip, 'rb') as r, open(out_zip_path, 'wb') as w:
            w.write(r.read())

        with zipfile.ZipFile(out_zip_path, 'r') as zf:
            with open(os.path.join(rl_repo_dir, 'addon.xml'), 'wb') as f:
                f.write(zf.read('plugin.video.redlight/addon.xml'))
            for src_asset, dst_rel in (
                ('plugin.video.redlight/resources/media/addon_icons/icon.png', 'icon.png'),
                ('plugin.video.redlight/resources/media/fanart.jpg', 'fanart.jpg'),
                ('plugin.video.redlight/resources/media/addon_icons/icon.png', 'resources/media/addon_icons/icon.png'),
                ('plugin.video.redlight/resources/media/fanart.jpg', 'resources/media/fanart.jpg'),
            ):
                if src_asset in zf.namelist():
                    dst_full = os.path.join(rl_repo_dir, *dst_rel.split('/'))
                    os.makedirs(os.path.dirname(dst_full), exist_ok=True)
                    with open(dst_full, 'wb') as f:
                        f.write(zf.read(src_asset))

    # Rebuild repo/addons.xml, repo/addons.xml.md5, repository.redlight.es-1.0.0.zip, and index.html
    generate_repo.rebuild_repository(ROOT_DIR)

    # Save state.json
    new_state = {
        'upstream_version': upstream_ver,
        'revision': rev,
        'published_version': published_ver,
        'stats': {
            'py_files': stats['py_files'],
            'xml_files': stats['xml_files'],
            'setting_ids': stats['setting_ids'],
            'untranslated_labels': len(stats['untranslated_labels']),
            'untranslated_descs': len(stats['untranslated_descs']),
        },
    }
    save_state(state_path, new_state)

    write_gh_output('updated', 'true')
    write_gh_output('upstream_version', upstream_ver)
    write_gh_output('published_version', published_ver)

    untr_note = ''
    if stats['untranslated_labels'] or stats['untranslated_descs']:
        untr_note = (
            f'\n- **Pendientes de traducir** (añade `GEMINI_API_KEY` en Secrets para traducirlas automáticamente): '
            f'{len(stats["untranslated_labels"])} etiquetas, {len(stats["untranslated_descs"])} descripciones'
        )
    summary = (
        f'### Red Light ES publicado: `{published_ver}` (oficial `{upstream_ver}`)\n'
        f'- Python validados: `{stats["py_files"]}` | XML validados: `{stats["xml_files"]}` | Ajustes: `{stats["setting_ids"]}`\n'
        f'- Traducidos automáticamente vía Gemini: `{stats["new_translated_labels"]}` etiquetas, `{stats["new_translated_descs"]}` descripciones'
        f'{untr_note}'
    )
    write_gh_summary(summary)
    print(f'[OK] Synced Red Light {upstream_ver} -> {published_ver} successfully!')
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
