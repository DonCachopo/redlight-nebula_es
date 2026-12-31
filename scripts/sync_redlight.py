# -*- coding: utf-8 -*-
"""
Upstream sync orchestrator for Red Light ES Kodi Repository.

1) Checks https://repo.redwizard.xyz/redwizardrepo/main/addons.xml for a new official
   plugin.video.redlight release, downloads it, applies the Nebula Community (nebula.sarl)
   + AllDebrid/TorBox + ES/EN bilingual patch (optionally auto-translating brand-new
   strings via GEMINI_API_KEY), validates all Python & XML files, and publishes
   repo/plugin.video.redlight/plugin.video.redlight-<ver>.<rev>.zip.
2) Mirrors ONLY the 3 official companion repository addons (not the heavy skins/addons):
   - repository.adamsbuilds (Nimbus Plus official repo)
   - repository.jurialmunkey (Arctic Fuse 3 official repo)
   - repository.a4ksubtitles (a4kSubtitles official repo)
3) Rebuilds repo/addons.xml, repo/addons.xml.md5, repository.redlight.es-<ver>.zip,
   and index.html whenever anything updates.
"""
import argparse
import io
import json
import os
import re
import shutil
import sys
import tempfile
import time
import urllib.error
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

COMPANION_REPOS = (
    ('repository.adamsbuilds', 'https://adamsbuilds.github.io/repo/'),
    ('repository.jurialmunkey', 'https://jurialmunkey.github.io/repository.jurialmunkey/'),
    ('repository.a4ksubtitles', 'https://a4k-openproject.github.io/a4kSubtitles/packages/'),
)

OBSOLETE_REPO_DIRS = (
    'service.subtitles.a4ksubtitles',
    'skin.nimbus',
    'script.nimbus.helper',
    'jurial_common',
    'jurial_omega',
    'jurial_piers',
    'skin.existenz',
    'skin.onyx',
    'skin.rotary',
    'skin.shortfuse',
    'script.existenz.helper',
    'script.shortfuse.helper',
)


def fetch_bytes(url, retries=3):
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': KODI_UA})
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.read()
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, OSError) as exc:
            last_err = exc
            if isinstance(exc, urllib.error.HTTPError) and exc.code < 500 and exc.code != 429:
                raise
            if attempt < retries:
                wait = attempt * 3
                print(f'[WARN] Fetch failed ({exc}) for {url}; retrying in {wait}s ({attempt}/{retries})...')
                time.sleep(wait)
    raise last_err


def get_addon_version_from_xml(addons_xml_url, addon_id):
    data = fetch_bytes(addons_xml_url)
    root = ET.fromstring(data)
    for addon in root.findall('addon'):
        if addon.attrib.get('id') == addon_id:
            return addon.attrib.get('version', '').strip()
    raise RuntimeError(f'{addon_id} not found in {addons_xml_url}')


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


def cleanup_obsolete_repo_dirs():
    removed = []
    for name in OBSOLETE_REPO_DIRS:
        p = os.path.join(ROOT_DIR, 'repo', name)
        if os.path.isdir(p):
            shutil.rmtree(p)
            removed.append(name)
    return removed


def sync_companion_repos(state, force=False):
    """Mirror the 3 official companion repository addons cleanly (repackaged with
    explicit <addon_id>/ directory entries and stripped of __MACOSX/ junk)."""
    prev_map = dict(state.get('companion_repos') or {})
    new_map = {}
    updated_items = []

    for expected_id, index_url in COMPANION_REPOS:
        html = fetch_bytes(index_url).decode('utf-8', 'ignore')
        zips = re.findall(r'href="([^"]+\.zip)"', html, re.I)
        candidates = [z for z in zips if 'repository' in z.lower()] or zips
        if not candidates:
            raise RuntimeError(f'No repository ZIP found at {index_url}')
        href = candidates[-1]
        zip_url = href if href.startswith('http') else index_url.rstrip('/') + '/' + href.lstrip('/')

        raw_zip = fetch_bytes(zip_url)
        with zipfile.ZipFile(io.BytesIO(raw_zip), 'r') as z_in:
            ax_members = [m for m in z_in.namelist() if m.endswith('/addon.xml') and not m.startswith('__MACOSX/')]
            if not ax_members:
                raise RuntimeError(f'addon.xml not found in {zip_url}')
            ax_member = sorted(ax_members, key=len)[0]
            src_prefix = ax_member[:-len('addon.xml')]
            ax_bytes = z_in.read(ax_member)
            ax_root = ET.fromstring(ax_bytes)
            aid = ax_root.attrib.get('id', '').strip()
            ver = ax_root.attrib.get('version', '').strip()
            if aid != expected_id:
                raise RuntimeError(f'Expected addon id {expected_id} from {zip_url}, got {aid}')

            addon_dir = os.path.join(ROOT_DIR, 'repo', aid)
            out_zip_name = f'{aid}-{ver}.zip'
            out_zip_path = os.path.join(addon_dir, out_zip_name)
            new_map[aid] = ver

            if not force and prev_map.get(aid) == ver and os.path.isfile(out_zip_path) and os.path.isfile(os.path.join(addon_dir, 'addon.xml')):
                print(f'[INFO] Companion repo {aid} {ver} already up to date.')
                continue

            os.makedirs(addon_dir, exist_ok=True)
            tmp_zip = out_zip_path + '.tmp'
            seen_dirs = set()
            with zipfile.ZipFile(tmp_zip, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z_out:
                def _ensure_dir(d):
                    d = d.rstrip('/') + '/'
                    if d not in seen_dirs:
                        seen_dirs.add(d)
                        zi = zipfile.ZipInfo(d)
                        zi.external_attr = (0o40755 << 16) | 0x10
                        z_out.writestr(zi, '')

                _ensure_dir(aid)
                for info in z_in.infolist():
                    if info.filename.startswith('__MACOSX/') or not info.filename.startswith(src_prefix):
                        continue
                    rel = info.filename[len(src_prefix):]
                    if not rel or '/._' in rel or rel.startswith('._'):
                        continue
                    if info.is_dir():
                        _ensure_dir(f'{aid}/{rel}')
                    else:
                        parent = os.path.dirname(rel)
                        if parent:
                            acc = aid
                            for part in parent.split('/'):
                                acc = f'{acc}/{part}'
                                _ensure_dir(acc)
                        z_out.writestr(f'{aid}/{rel}', z_in.read(info.filename))

            # Validate repackaged ZIP & extract addon.xml + artwork for repo/
            with zipfile.ZipFile(tmp_zip, 'r') as z_check:
                bad = z_check.testzip()
                if bad is not None:
                    raise RuntimeError(f'Corrupt zip member in {out_zip_name}: {bad}')
                with open(os.path.join(addon_dir, 'addon.xml'), 'wb') as f:
                    f.write(z_check.read(f'{aid}/addon.xml'))
                members = set(z_check.namelist())
                asset_rels = set()
                for assets_el in ax_root.iter('assets'):
                    for child in assets_el:
                        if child.text and child.text.strip():
                            asset_rels.add(child.text.strip().lstrip('/'))
                for fallback_art in ('icon.png', 'fanart.jpg'):
                    if f'{aid}/{fallback_art}' in members:
                        asset_rels.add(fallback_art)
                for rel in asset_rels:
                    src_m = f'{aid}/{rel}'
                    if src_m in members:
                        dst_f = os.path.join(addon_dir, *rel.split('/'))
                        os.makedirs(os.path.dirname(dst_f), exist_ok=True)
                        with open(dst_f, 'wb') as f:
                            f.write(z_check.read(src_m))

            for fn in os.listdir(addon_dir):
                if fn.endswith('.zip') and fn != out_zip_name:
                    os.remove(os.path.join(addon_dir, fn))
            os.replace(tmp_zip, out_zip_path)
            updated_items.append((aid, ver))
            print(f'[OK] Mirrored companion repo {aid} {ver} -> {out_zip_name}')

    return updated_items, new_map


def main():
    ap = argparse.ArgumentParser(description='Sync Red Light - Nebula Com and companion repositories')
    ap.add_argument('--force', action='store_true', help='Rebuild Red Light even if upstream version matches state.json')
    ap.add_argument('--repos-only', action='store_true', help='Only update companion repository addons and repo index (do not rebuild Red Light)')
    ap.add_argument('--revision', type=int, default=None, help='Override Red Light 4th version segment')
    ap.add_argument('--local-zip', default='', help='Optional local official Red Light zip path instead of downloading')
    args = ap.parse_args()

    state_path = os.path.join(ROOT_DIR, 'state.json')
    state = load_state(state_path)

    removed_obs = cleanup_obsolete_repo_dirs()
    for stale_key in ('a4ksubtitles_version', 'nimbus_versions', 'arctic_fuse_3_versions', 'adamsbuilds_versions'):
        state.pop(stale_key, None)

    rl_updated = False
    rl_stats = None
    upstream_ver = state.get('upstream_version', '')
    published_ver = state.get('published_version', '')

    # --- 1. Red Light - Nebula Com (ES/EN bilingual) ---
    if not args.repos_only:
        if args.local_zip:
            with zipfile.ZipFile(args.local_zip, 'r') as zf:
                ax = ET.fromstring(zf.read('plugin.video.redlight/addon.xml'))
                upstream_ver = ax.attrib['version'].strip()
        else:
            upstream_ver = get_addon_version_from_xml(UPSTREAM_ADDONS_XML, 'plugin.video.redlight')

        prev_upstream = state.get('upstream_version', '')
        prev_rev = int(state.get('revision', 0))
        print(f'[INFO] Upstream plugin.video.redlight: {upstream_ver} (last synced: {prev_upstream or "none"})')

        if args.force or upstream_ver != prev_upstream:
            if args.revision is not None:
                rev = args.revision
            elif upstream_ver == prev_upstream:
                rev = prev_rev + 1
            else:
                rev = 1

            published_ver = f'{upstream_ver}.{rev}'
            print(f'[INFO] Building bilingual Nebula Com release: {published_ver} (from official {upstream_ver})')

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
                rl_stats = patch_redlight_i18n.patch_zip(
                    input_zip=src_zip,
                    output_zip=tmp_out_zip,
                    published_version=published_ver,
                    translations_dir=os.path.join(SCRIPTS_DIR, 'translations'),
                    templates_dir=os.path.join(SCRIPTS_DIR, 'templates'),
                    api_key=api_key,
                    save_dicts=True,
                )

                for fn in os.listdir(rl_repo_dir):
                    if fn.endswith('.zip') and fn != out_zip_name:
                        os.remove(os.path.join(rl_repo_dir, fn))

                with open(tmp_out_zip, 'rb') as r, open(out_zip_path, 'wb') as w:
                    w.write(r.read())

                with zipfile.ZipFile(out_zip_path, 'r') as zf:
                    with open(os.path.join(rl_repo_dir, 'addon.xml'), 'wb') as f:
                        f.write(zf.read('plugin.video.redlight/addon.xml'))
                    for src_asset, dst_rel in (
                        ('plugin.video.redlight/resources/media/addon_icons/icon_nebulacom.png', 'icon.png'),
                        ('plugin.video.redlight/resources/media/fanart.jpg', 'fanart.jpg'),
                        ('plugin.video.redlight/resources/media/addon_icons/icon_nebulacom.png', 'resources/media/addon_icons/icon_nebulacom.png'),
                        ('plugin.video.redlight/resources/media/addon_icons/icon_nebula.png', 'resources/media/addon_icons/icon_nebula.png'),
                        ('plugin.video.redlight/resources/media/addon_icons/icon.png', 'resources/media/addon_icons/icon.png'),
                        ('plugin.video.redlight/resources/media/fanart.jpg', 'resources/media/fanart.jpg'),
                    ):
                        if src_asset in zf.namelist():
                            dst_full = os.path.join(rl_repo_dir, *dst_rel.split('/'))
                            os.makedirs(os.path.dirname(dst_full), exist_ok=True)
                            with open(dst_full, 'wb') as f:
                                f.write(zf.read(src_asset))

            state['upstream_version'] = upstream_ver
            state['revision'] = rev
            state['published_version'] = published_ver
            state['stats'] = {
                'py_files': rl_stats['py_files'],
                'xml_files': rl_stats['xml_files'],
                'setting_ids': rl_stats['setting_ids'],
                'untranslated_labels': len(rl_stats['untranslated_labels']),
                'untranslated_descs': len(rl_stats['untranslated_descs']),
            }
            rl_updated = True
        else:
            print('[INFO] plugin.video.redlight already up to date.')

    # --- 2. Companion official repository addons ---
    comp_updated, comp_map = sync_companion_repos(state, force=args.force)
    if comp_updated or state.get('companion_repos') != comp_map:
        state['companion_repos'] = comp_map

    repo_ver_changed = state.get('repo_addon_version') != generate_repo.REPO_ADDON_VERSION
    if repo_ver_changed:
        state['repo_addon_version'] = generate_repo.REPO_ADDON_VERSION

    # --- 3. Rebuild repo index if anything changed ---
    if not rl_updated and not comp_updated and not repo_ver_changed and not removed_obs:
        print('[INFO] Repository is up to date. Nothing to do.')
        write_gh_output('updated', 'false')
        write_gh_summary(
            f'### Red Light ES Sync\n'
            f'- `plugin.video.redlight`: `{published_ver}` (oficial `{upstream_ver}`) — al día\n'
            f'- Repos acompañantes: ' + ', '.join(f'`{k}` `{v}`' for k, v in comp_map.items())
        )
        return

    generate_repo.rebuild_repository(ROOT_DIR)
    save_state(state_path, state)

    write_gh_output('updated', 'true')
    write_gh_output('upstream_version', upstream_ver)
    write_gh_output('published_version', published_ver)

    lines = ['### Red Light ES Repo actualizado']
    if rl_updated and rl_stats:
        lines.append(
            f'- **Red Light - Nebula Com:** `{published_ver}` (oficial `{upstream_ver}`) — '
            f'`{rl_stats["py_files"]}` `.py`, `{rl_stats["xml_files"]}` `.xml`, `{rl_stats["setting_ids"]}` ajustes'
        )
    if comp_updated:
        lines.append('- **Repositorios acompañantes:** ' + ', '.join(f'`{aid}` `{v}`' for aid, v in comp_updated))
    if removed_obs:
        lines.append('- **Limpiados del repo:** ' + ', '.join(f'`{x}`' for x in removed_obs))
    if repo_ver_changed:
        lines.append(f'- **Repo addon:** `{generate_repo.REPO_ADDON_ID}` `{generate_repo.REPO_ADDON_VERSION}`')
    write_gh_summary('\n'.join(lines))
    print('[OK] Repository sync finished successfully!')


if __name__ == '__main__':
    main()
