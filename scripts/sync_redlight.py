# -*- coding: utf-8 -*-
"""
Upstream sync orchestrator for Red Light ES Kodi Repository.

1) Checks https://repo.redwizard.xyz/redwizardrepo/main/addons.xml for a new official
   plugin.video.redlight release, downloads it, applies the ES/EN bilingual patch
   (optionally auto-translating brand-new strings via GEMINI_API_KEY), validates all
   Python & XML files, and publishes plugin.video.redlight-<ver>.<rev>.zip.
2) Checks https://a4k-openproject.github.io/a4kSubtitles/packages/addons.xml for the
   latest official service.subtitles.a4ksubtitles release, downloads its archive,
   repackages it cleanly as service.subtitles.a4ksubtitles-<ver>.zip with explicit
   directory entries, and mirrors it into repo/service.subtitles.a4ksubtitles/.
3) Rebuilds repo/addons.xml, repo/addons.xml.md5, repository.redlight.es-1.0.0.zip,
   and index.html whenever either addon updates.
"""
import argparse
import hashlib
import io
import json
import os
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
A4K_ADDONS_XML = 'https://a4k-openproject.github.io/a4kSubtitles/packages/addons.xml'
A4K_ARCHIVE_TMPL = 'https://github.com/a4k-openproject/a4kSubtitles/archive/service.subtitles.a4ksubtitles/service.subtitles.a4ksubtitles-{ver}.zip'
A4K_ADDON_ID = 'service.subtitles.a4ksubtitles'
ADAMS_BASE = 'https://raw.githubusercontent.com/adamsbuilds/repo/master/zips'
ADAMS_ADDONS_XML = f'{ADAMS_BASE}/addons.xml'
JURIAL_RAW_BASE = 'https://raw.githubusercontent.com/jurialmunkey/repository.jurialmunkey/master'
KODI_UA = 'Kodi/21.0'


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


def sync_a4ksubtitles(state, force=False):
    """Sync latest official service.subtitles.a4ksubtitles into repo/."""
    upstream_ver = get_addon_version_from_xml(A4K_ADDONS_XML, A4K_ADDON_ID)
    prev_ver = state.get('a4ksubtitles_version', '')
    a4k_repo_dir = os.path.join(ROOT_DIR, 'repo', A4K_ADDON_ID)
    out_zip_name = f'{A4K_ADDON_ID}-{upstream_ver}.zip'
    out_zip_path = os.path.join(a4k_repo_dir, out_zip_name)

    print(f'[INFO] Upstream {A4K_ADDON_ID}: {upstream_ver} (last synced: {prev_ver or "none"})')
    if not force and upstream_ver == prev_ver and os.path.isfile(out_zip_path):
        print(f'[INFO] {A4K_ADDON_ID} already up to date.')
        return False, upstream_ver

    archive_url = A4K_ARCHIVE_TMPL.format(ver=upstream_ver)
    print(f'[INFO] Downloading {archive_url} ...')
    raw_zip = fetch_bytes(archive_url)

    os.makedirs(a4k_repo_dir, exist_ok=True)
    skip_top = {'.github', '.gitignore', 'packages', 'tests'}

    # Repackage GitHub archive cleanly with top-level folder service.subtitles.a4ksubtitles/
    with zipfile.ZipFile(io.BytesIO(raw_zip), 'r') as z_in:
        names = z_in.namelist()
        if not names or '/' not in names[0]:
            raise RuntimeError('Unexpected a4kSubtitles archive structure')
        prefix = names[0].split('/', 1)[0] + '/'

        seen_dirs = set()
        tmp_zip_path = out_zip_path + '.tmp'
        with zipfile.ZipFile(tmp_zip_path, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z_out:
            def _ensure_dir(d):
                d = d.rstrip('/') + '/'
                if d not in seen_dirs:
                    seen_dirs.add(d)
                    zi = zipfile.ZipInfo(d)
                    zi.external_attr = (0o40755 << 16) | 0x10
                    z_out.writestr(zi, '')

            _ensure_dir(A4K_ADDON_ID)
            for info in z_in.infolist():
                if not info.filename.startswith(prefix):
                    continue
                rel = info.filename[len(prefix):]
                if not rel:
                    continue
                top_seg = rel.split('/', 1)[0]
                if top_seg in skip_top or '__pycache__' in rel or rel.endswith(('.pyc', '.pyo')):
                    continue
                if info.is_dir():
                    _ensure_dir(f'{A4K_ADDON_ID}/{rel}')
                else:
                    parent = os.path.dirname(rel)
                    if parent:
                        acc = A4K_ADDON_ID
                        for part in parent.split('/'):
                            acc = f'{acc}/{part}'
                            _ensure_dir(acc)
                    z_out.writestr(f'{A4K_ADDON_ID}/{rel}', z_in.read(info.filename))

        # Validate repackaged ZIP and extract repo metadata + artwork
        with zipfile.ZipFile(tmp_zip_path, 'r') as z_check:
            bad = z_check.testzip()
            if bad is not None:
                raise RuntimeError(f'Corrupt a4kSubtitles zip member: {bad}')
            ax_bytes = z_check.read(f'{A4K_ADDON_ID}/addon.xml')
            ET.fromstring(ax_bytes)
            with open(os.path.join(a4k_repo_dir, 'addon.xml'), 'wb') as f:
                f.write(ax_bytes)
            for asset in ('icon.png', 'screenshot-01.png', 'screenshot-02.png', 'screenshot-03.png'):
                src_member = f'{A4K_ADDON_ID}/{asset}'
                if src_member in z_check.namelist():
                    with open(os.path.join(a4k_repo_dir, asset), 'wb') as f:
                        f.write(z_check.read(src_member))

        # Remove older zip versions and commit new zip
        for fn in os.listdir(a4k_repo_dir):
            if fn.endswith('.zip') and fn != out_zip_name:
                os.remove(os.path.join(a4k_repo_dir, fn))
        os.replace(tmp_zip_path, out_zip_path)

    print(f'[OK] Mirrored {A4K_ADDON_ID} {upstream_ver} -> {out_zip_name}')
    return True, upstream_ver


def sync_nimbus_plus(state, force=False):
    """Mirror ONLY Nimbus Plus (skin.nimbus) + its required helper (script.nimbus.helper)
    from https://raw.githubusercontent.com/adamsbuilds/repo/master/zips/."""
    raw_xml = fetch_bytes(ADAMS_ADDONS_XML)
    root = ET.fromstring(raw_xml)
    all_addons = {a.attrib['id']: a for a in root.findall('addon') if a.attrib.get('id')}

    # Clean up any previously mirrored unwanted adamsbuilds skins/helpers
    for obsolete in ('skin.existenz', 'skin.onyx', 'skin.rotary', 'skin.shortfuse', 'script.existenz.helper', 'script.shortfuse.helper'):
        obs_dir = os.path.join(ROOT_DIR, 'repo', obsolete)
        if os.path.isdir(obs_dir):
            shutil.rmtree(obs_dir)

    # Transitive closure starting strictly from skin.nimbus
    queue = ['skin.nimbus'] if 'skin.nimbus' in all_addons else []
    selected = set(queue)
    while queue:
        aid = queue.pop(0)
        for imp in all_addons[aid].findall('./requires/import'):
            dep = imp.attrib.get('addon')
            if dep in all_addons and dep not in selected:
                selected.add(dep)
                queue.append(dep)

    prev_map = dict(state.get('nimbus_versions') or {})
    new_map = {}
    updated_items = []

    for aid in sorted(selected):
        addon_elem = all_addons[aid]
        ver = addon_elem.attrib.get('version', '').strip()
        addon_dir = os.path.join(ROOT_DIR, 'repo', aid)
        zip_name = f'{aid}-{ver}.zip'
        zip_path = os.path.join(addon_dir, zip_name)

        if not force and prev_map.get(aid) == ver and os.path.isfile(zip_path):
            print(f'[INFO] Nimbus Plus {aid} {ver} already up to date.')
            new_map[aid] = ver
            continue

        zurl = f'{ADAMS_BASE}/{aid}/{zip_name}'
        print(f'[INFO] Downloading {zurl} ...')
        zbytes = fetch_bytes(zurl)

        os.makedirs(addon_dir, exist_ok=True)
        tmp_zip = zip_path + '.tmp'
        with open(tmp_zip, 'wb') as f:
            f.write(zbytes)

        with zipfile.ZipFile(tmp_zip, 'r') as zf:
            bad = zf.testzip()
            if bad is not None:
                raise RuntimeError(f'Corrupt zip member in {zip_name}: {bad}')
            members = set(zf.namelist())
            ax_member = f'{aid}/addon.xml'
            if ax_member not in members:
                raise RuntimeError(f'{ax_member} missing from {zip_name}')
            ax_bytes = zf.read(ax_member)
            ax_root = ET.fromstring(ax_bytes)
            with open(os.path.join(addon_dir, 'addon.xml'), 'wb') as f:
                f.write(ax_bytes)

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
                        f.write(zf.read(src_m))

        for fn in os.listdir(addon_dir):
            if fn.endswith('.zip') and fn != zip_name:
                os.remove(os.path.join(addon_dir, fn))
        os.replace(tmp_zip, zip_path)
        new_map[aid] = ver
        updated_items.append((aid, ver))
        print(f'[OK] Mirrored Nimbus Plus {aid} {ver}')

    return updated_items, new_map


def _write_filtered_index(out_dir, elements):
    """Write a small Kodi addons.xml + addons.xml.md5 containing only `elements`. Returns True if changed."""
    os.makedirs(out_dir, exist_ok=True)
    blocks = [ET.tostring(e, encoding='unicode').strip() for e in elements]
    xml_text = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<addons>\n' + '\n'.join(blocks) + '\n</addons>\n'
    ET.fromstring(xml_text)
    md5_hex = hashlib.md5(xml_text.encode('utf-8')).hexdigest()

    xml_path = os.path.join(out_dir, 'addons.xml')
    md5_path = os.path.join(out_dir, 'addons.xml.md5')
    prev_md5 = open(md5_path, 'r', encoding='utf-8').read().strip() if os.path.isfile(md5_path) else ''
    if prev_md5 == md5_hex and os.path.isfile(xml_path):
        return False

    with open(xml_path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(xml_text)
    with open(md5_path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(md5_hex)
    return True


def sync_arctic_fuse_3(state, force=False):
    """Build lightweight filtered Kodi indexes (repo/jurial_common, jurial_omega, jurial_piers)
    exposing ONLY skin.arctic.fuse.3 and its exact required dependencies, while Kodi downloads
    the heavy ZIPs directly from jurialmunkey's GitHub datadir (zero repo bloat!)."""
    def _load_dir(sub):
        data = fetch_bytes(f'{JURIAL_RAW_BASE}/{sub}/zips/addons.xml')
        root = ET.fromstring(data)
        return {a.attrib['id']: a for a in root.findall('addon') if a.attrib.get('id')}

    common_a = _load_dir('repo')
    omega_a = _load_dir('omega')
    piers_a = _load_dir('piers')

    # Resolve full transitive dependency closure for skin.arctic.fuse.3 across omega + common
    merged = {k: ('common', v) for k, v in common_a.items()}
    for k, v in omega_a.items():
        merged[k] = ('omega', v)

    target = 'skin.arctic.fuse.3'
    if target not in merged:
        raise RuntimeError('skin.arctic.fuse.3 not found in jurialmunkey omega repository')

    queue = [target]
    selected = {target}
    while queue:
        cur = queue.pop(0)
        _, elem = merged[cur]
        for imp in elem.findall('./requires/import'):
            dep = imp.attrib.get('addon')
            if dep in merged and dep not in selected:
                selected.add(dep)
                queue.append(dep)

    common_elems = [common_a[k] for k in sorted(selected) if merged[k][0] == 'common']
    omega_elems = [omega_a[k] for k in sorted(selected) if merged[k][0] == 'omega']
    piers_elems = [piers_a[target]] if target in piers_a else []

    c1 = _write_filtered_index(os.path.join(ROOT_DIR, 'repo', 'jurial_common'), common_elems)
    c2 = _write_filtered_index(os.path.join(ROOT_DIR, 'repo', 'jurial_omega'), omega_elems)
    c3 = _write_filtered_index(os.path.join(ROOT_DIR, 'repo', 'jurial_piers'), piers_elems)

    new_map = {k: merged[k][1].attrib.get('version', '') for k in sorted(selected)}
    if target in piers_a:
        new_map['skin.arctic.fuse.3 (piers)'] = piers_a[target].attrib.get('version', '')

    prev_map = state.get('arctic_fuse_3_versions') or {}
    changed = bool(force or c1 or c2 or c3 or new_map != prev_map)
    if changed:
        print(f'[OK] Updated Arctic Fuse 3 filtered indexes (v{new_map.get(target)}, {len(selected)} packages total)')
    else:
        print(f'[INFO] Arctic Fuse 3 v{new_map.get(target)} already up to date.')
    return changed, new_map


def main():
    ap = argparse.ArgumentParser(description='Sync Red Light (ES/EN) and a4kSubtitles into Kodi repo')
    ap.add_argument('--force', action='store_true', help='Rebuild even if upstream versions match state.json')
    ap.add_argument('--revision', type=int, default=None, help='Override Red Light 4th version segment (e.g. 2 -> 3.3.9.2)')
    ap.add_argument('--local-zip', default='', help='Optional local official Red Light zip path instead of downloading')
    args = ap.parse_args()

    state_path = os.path.join(ROOT_DIR, 'state.json')
    state = load_state(state_path)

    # --- 1. Red Light (ES/EN bilingual) ---
    if args.local_zip:
        with zipfile.ZipFile(args.local_zip, 'r') as zf:
            ax = ET.fromstring(zf.read('plugin.video.redlight/addon.xml'))
            upstream_ver = ax.attrib['version'].strip()
    else:
        upstream_ver = get_addon_version_from_xml(UPSTREAM_ADDONS_XML, 'plugin.video.redlight')

    prev_upstream = state.get('upstream_version', '')
    prev_rev = int(state.get('revision', 0))
    rl_updated = False
    rl_stats = None
    published_ver = state.get('published_version', '')

    print(f'[INFO] Upstream plugin.video.redlight: {upstream_ver} (last synced: {prev_upstream or "none"})')

    if args.force or upstream_ver != prev_upstream:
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

    # --- 2. a4kSubtitles (official mirror) ---
    a4k_updated, a4k_ver = sync_a4ksubtitles(state, force=args.force)
    if a4k_updated:
        state['a4ksubtitles_version'] = a4k_ver

    # --- 3. Nimbus Plus (skin.nimbus + script.nimbus.helper) ---
    nimbus_updated, nimbus_map = sync_nimbus_plus(state, force=args.force)
    if nimbus_updated:
        state['nimbus_versions'] = nimbus_map
    state.pop('adamsbuilds_versions', None)

    # --- 4. Arctic Fuse 3 (filtered jurialmunkey indexes: zero repo bloat!) ---
    af3_updated, af3_map = sync_arctic_fuse_3(state, force=args.force)
    if af3_updated:
        state['arctic_fuse_3_versions'] = af3_map

    # Also detect if repository addon version itself bumped (e.g. 1.0.0 -> 1.1.0)
    repo_ver_changed = state.get('repo_addon_version') != generate_repo.REPO_ADDON_VERSION
    if repo_ver_changed:
        state['repo_addon_version'] = generate_repo.REPO_ADDON_VERSION

    # --- 5. Rebuild repo index if anything changed ---
    if not rl_updated and not a4k_updated and not nimbus_updated and not af3_updated and not repo_ver_changed:
        print('[INFO] All addons are up to date. Nothing to do.')
        write_gh_output('updated', 'false')
        write_gh_summary(
            f'### Red Light ES Sync\n'
            f'- `plugin.video.redlight`: `{published_ver}` (oficial `{upstream_ver}`) — al día\n'
            f'- `service.subtitles.a4ksubtitles`: `{a4k_ver}` — al día\n'
            f'- `skin.nimbus`: `{nimbus_map.get("skin.nimbus", "?")}` — al día\n'
            f'- `skin.arctic.fuse.3`: `{af3_map.get("skin.arctic.fuse.3", "?")}` — al día'
        )
        return

    generate_repo.rebuild_repository(ROOT_DIR)
    save_state(state_path, state)

    write_gh_output('updated', 'true')
    write_gh_output('upstream_version', upstream_ver)
    write_gh_output('published_version', published_ver)
    write_gh_output('a4ksubtitles_version', a4k_ver)

    lines = ['### Red Light ES Repo actualizado']
    if rl_updated and rl_stats:
        lines.append(
            f'- **Red Light:** `{published_ver}` (oficial `{upstream_ver}`) — '
            f'`{rl_stats["py_files"]}` `.py`, `{rl_stats["xml_files"]}` `.xml`, `{rl_stats["setting_ids"]}` ajustes '
            f'(Gemini: +{rl_stats["new_translated_labels"]} etiquetas, +{rl_stats["new_translated_descs"]} descripciones)'
        )
    if a4k_updated:
        lines.append(f'- **a4kSubtitles:** `{a4k_ver}` (espejo oficial)')
    if nimbus_updated:
        skins_str = ', '.join(f'`{aid}` `{v}`' for aid, v in nimbus_updated)
        lines.append(f'- **Nimbus Plus:** {skins_str}')
    if af3_updated:
        lines.append(f'- **Arctic Fuse 3:** `{af3_map.get("skin.arctic.fuse.3", "?")}` (+ dependencias jurialmunkey)')
    if repo_ver_changed:
        lines.append(f'- **Repo addon:** `repository.redlight.es` `{generate_repo.REPO_ADDON_VERSION}`')
    write_gh_summary('\n'.join(lines))
    print('[OK] Repository sync finished successfully!')


if __name__ == '__main__':
    main()
