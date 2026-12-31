# -*- coding: utf-8 -*-
"""
Generates Kodi repository artifacts for DonCachopo/redlight-nebula_es:
- repo/repository.redlight.es/addon.xml + repository.redlight.es-<ver>.zip
- root repository.redlight.es-<ver>.zip
- repo/addons.xml + repo/addons.xml.md5 (Red Light - Nebula Com + repo addons only)
- root index.html (Kodi File Manager compatible directory listing)
"""
import hashlib
import os
import re
import shutil
import xml.etree.ElementTree as ET
import zipfile

GITHUB_USER = 'DonCachopo'
GITHUB_REPO = 'redlight-nebula_es'
PAGES_BASE = f'https://{GITHUB_USER.lower()}.github.io/{GITHUB_REPO}'
REPO_ADDON_ID = 'repository.redlight.es'
REPO_ADDON_VERSION = '1.2.0'

INDEX_EXTRA_ORDER = (
    'repository.adamsbuilds',
    'repository.jurialmunkey',
    'repository.a4ksubtitles',
    'plugin.video.redlight',
)


def build_repo_addon_xml():
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<addon id="{REPO_ADDON_ID}" name="[COLOR red]Red Light ES[/COLOR] Repo" version="{REPO_ADDON_VERSION}" provider-name="{GITHUB_USER}">\n'
        '    <extension point="xbmc.addon.repository" name="Red Light ES Repo">\n'
        '        <dir>\n'
        f'            <info compressed="false">{PAGES_BASE}/repo/addons.xml</info>\n'
        f'            <checksum>{PAGES_BASE}/repo/addons.xml.md5</checksum>\n'
        f'            <datadir zip="true">{PAGES_BASE}/repo/</datadir>\n'
        '        </dir>\n'
        '    </extension>\n'
        '    <extension point="xbmc.addon.metadata">\n'
        '        <summary lang="es_ES">Repositorio en Español para Red Light - Nebula Com y accesos a los repos oficiales de Nimbus Plus, Arctic Fuse 3 y a4kSubtitles</summary>\n'
        '        <summary lang="en_GB">Spanish / English repository for Red Light - Nebula Com plus official repos for Nimbus Plus, Arctic Fuse 3 and a4kSubtitles</summary>\n'
        '        <description lang="es_ES">Actualizaciones automáticas de Red Light - Nebula Com (Español por defecto, catálogo Nebula Community nebula.sarl con AllDebrid y TorBox), junto con los repositorios oficiales de Nimbus Plus (adamsbuilds), Arctic Fuse 3 (jurialmunkey) y a4kSubtitles.</description>\n'
        '        <description lang="en_GB">Automatic updates of bilingual Red Light - Nebula Com (Spanish default, Nebula Community nebula.sarl catalog with AllDebrid &amp; TorBox), plus the official repositories for Nimbus Plus (adamsbuilds), Arctic Fuse 3 (jurialmunkey) and a4kSubtitles.</description>\n'
        '        <platform>all</platform>\n'
        '        <assets>\n'
        '            <icon>icon.png</icon>\n'
        '            <fanart>fanart.jpg</fanart>\n'
        '        </assets>\n'
        '    </extension>\n'
        '</addon>\n'
    )


def pack_repo_addon_zip(repo_addon_dir, out_zip):
    with zipfile.ZipFile(out_zip, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        root_dir = f'{REPO_ADDON_ID}/'
        zi = zipfile.ZipInfo(root_dir)
        zi.external_attr = (0o40755 << 16) | 0x10
        zf.writestr(zi, '')
        for fn in ('addon.xml', 'icon.png', 'fanart.jpg'):
            fp = os.path.join(repo_addon_dir, fn)
            if os.path.exists(fp):
                zf.write(fp, f'{REPO_ADDON_ID}/{fn}')


def rebuild_repository(root_dir):
    repo_root = os.path.join(root_dir, 'repo')
    repo_addon_dir = os.path.join(repo_root, REPO_ADDON_ID)
    rl_dir = os.path.join(repo_root, 'plugin.video.redlight')
    os.makedirs(repo_addon_dir, exist_ok=True)

    # Copy icon/fanart from plugin.video.redlight if available
    for asset in ('icon.png', 'fanart.jpg'):
        src = os.path.join(rl_dir, asset)
        dst = os.path.join(repo_addon_dir, asset)
        if os.path.exists(src):
            shutil.copy2(src, dst)

    # Write repository addon.xml & pack its ZIP (both inside repo/ and at site root)
    repo_xml = build_repo_addon_xml()
    ET.fromstring(repo_xml)
    with open(os.path.join(repo_addon_dir, 'addon.xml'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(repo_xml)

    repo_zip_name = f'{REPO_ADDON_ID}-{REPO_ADDON_VERSION}.zip'
    for d_clean in (repo_addon_dir, root_dir):
        for fn in os.listdir(d_clean):
            if fn.startswith(f'{REPO_ADDON_ID}-') and fn.endswith('.zip') and fn != repo_zip_name:
                os.remove(os.path.join(d_clean, fn))
    repo_zip_in_repo = os.path.join(repo_addon_dir, repo_zip_name)
    pack_repo_addon_zip(repo_addon_dir, repo_zip_in_repo)
    shutil.copy2(repo_zip_in_repo, os.path.join(root_dir, repo_zip_name))

    # Build repo/addons.xml + repo/addons.xml.md5 from all addon subdirectories in repo/
    addon_xml_blocks = []
    rl_version = None
    zip_by_addon = {}
    for entry in sorted(os.listdir(repo_root)):
        sub = os.path.join(repo_root, entry)
        ax = os.path.join(sub, 'addon.xml')
        if not os.path.isdir(sub) or not os.path.isfile(ax):
            continue
        raw = open(ax, 'r', encoding='utf-8').read().strip()
        raw = re.sub(r'^<\?xml[^>]*\?>\s*', '', raw)
        ET.fromstring(raw)  # validate fragment
        addon_xml_blocks.append(raw)
        if entry == 'plugin.video.redlight':
            m = re.search(r'\bversion="([^"]+)"', raw)
            if m:
                rl_version = m.group(1)
        zips = sorted(f for f in os.listdir(sub) if f.endswith('.zip'))
        if zips:
            zip_by_addon[entry] = (f'repo/{entry}/{zips[-1]}', zips[-1])

    addons_xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<addons>\n' + '\n'.join(addon_xml_blocks) + '\n</addons>\n'
    ET.fromstring(addons_xml)
    addons_xml_path = os.path.join(repo_root, 'addons.xml')
    with open(addons_xml_path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(addons_xml)

    md5_hex = hashlib.md5(addons_xml.encode('utf-8')).hexdigest()
    with open(os.path.join(repo_root, 'addons.xml.md5'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(md5_hex)

    # Keep empty valid addons.xml stubs for legacy v1.1.0 jurial_* dirs so existing
    # Kodi installs running repository.redlight.es-1.1.0 don't hit HTTP 404 and abort refresh
    empty_xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<addons>\n</addons>\n'
    empty_md5 = hashlib.md5(empty_xml.encode('utf-8')).hexdigest()
    for legacy_dir in ('jurial_common', 'jurial_omega', 'jurial_piers'):
        ld_path = os.path.join(repo_root, legacy_dir)
        os.makedirs(ld_path, exist_ok=True)
        with open(os.path.join(ld_path, 'addons.xml'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(empty_xml)
        with open(os.path.join(ld_path, 'addons.xml.md5'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(empty_md5)

    # Write Kodi File Manager compatible index.html at site root
    links = [f'<li><a href="{repo_zip_name}">{repo_zip_name}</a></li>']
    for aid in INDEX_EXTRA_ORDER:
        if aid in zip_by_addon:
            rel_href, label = zip_by_addon[aid]
            links.append(f'<li><a href="{rel_href}">{label}</a></li>')

    index_html = (
        '<!DOCTYPE html>\n'
        '<html lang="es">\n'
        '<head>\n'
        '  <meta charset="utf-8">\n'
        '  <title>Red Light ES Kodi Repository</title>\n'
        '</head>\n'
        '<body>\n'
        '<h1>Red Light ES Kodi Repository</h1>\n'
        '<ul>\n'
        + '\n'.join('  ' + l for l in links) + '\n'
        '</ul>\n'
        '</body>\n'
        '</html>\n'
    )
    with open(os.path.join(root_dir, 'index.html'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(index_html)

    print(f'[OK] Rebuilt repo/addons.xml ({len(addon_xml_blocks)} addons, md5={md5_hex[:12]}...), {repo_zip_name}, index.html (Red Light={rl_version})')
    return {'addons': len(addon_xml_blocks), 'md5': md5_hex, 'redlight_version': rl_version}


if __name__ == '__main__':
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    rebuild_repository(root)
