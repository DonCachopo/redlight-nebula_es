# -*- coding: utf-8 -*-
"""
Automated bilingual (Spanish default / English selectable) + Nebula Community (nebula.sarl)
+ AllDebrid/TorBox + isolated addon ID patcher for plugin.video.redlight -> plugin.video.redlight.nebulacom.

Uses Python 3 standard library only (zero pip dependencies).
Optionally calls Gemini REST API (when GEMINI_API_KEY is set) to auto-translate any
brand-new upstream settings labels/descriptions or option strings, saving them back
into scripts/translations/*.json for permanent caching.
"""
import argparse
import ast
import hashlib
import json
import os
import py_compile
import re
import shutil
import sys
import tempfile
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

TARGET_ADDON_ID = 'plugin.video.redlight'
TARGET_PROP_PREFIX = 'redlight'
TARGET_DISPLAY_NAME = '[COLOR red]Red Light[/COLOR] [COLOR FF7DD3FC]- Nebula Com[/COLOR]'
TARGET_HIGHLIGHT = 'FF7DD3FC'
TARGET_ICON_NAME = 'icon_nebulacom.png'

NEBULA_COM_BOOTSTRAP = {
    'f': '5e3201201b3f6408',
    'r': 'https://manager.nebula.sarl',
    'm': [
        'https://gitlab.com/NebulaCommunity/nebula2027/-/raw/main/',
    ],
    'ku': [
        'https://gitlab.com/NebulaCommunity/nebula-kodi-addon/-/raw/keys/key.json',
    ],
}


class HookError(RuntimeError):
    """Raised when an upstream code anchor no longer matches cleanly."""


def replace_once(text, old, new, label):
    cnt = text.count(old)
    if cnt != 1:
        raise HookError(f'Hook [{label}] expected 1 match, found {cnt}')
    return text.replace(old, new, 1)


def replace_all_exact(text, old, new, label, expected_min=1):
    cnt = text.count(old)
    if cnt < expected_min:
        raise HookError(f'Hook [{label}] expected >= {expected_min} matches, found {cnt}')
    return text.replace(old, new)


# ---------------------------------------------------------------------------
# Optional Gemini REST API translator (stdlib urllib only)
# ---------------------------------------------------------------------------

def gemini_translate_batch(strings, api_key, kind='settings UI'):
    """Translate a list of English Kodi addon UI strings into concise natural Spanish.
    Returns dict {en: es} for successfully translated strings, or {} on failure."""
    if not strings or not api_key:
        return {}
    prompt = (
        f'You are translating Kodi media addon UI strings ({kind}) for "Red Light" from English to natural Spanish (es-ES).\n'
        'Rules:\n'
        '- Return ONLY a valid JSON object mapping each exact English input string to its Spanish translation.\n'
        '- Preserve all Kodi formatting tags ([B], [/B], [I], [/I], [COLOR ...], [/COLOR], [CR], [UPPERCASE], [/UPPERCASE]),\n'
        '  leading indentation spaces/dashes (e.g. "    - "), and format placeholders (%s, %d, %%).\n'
        '- Keep proper names / technical terms as-is: Red Light, Kodi, Nebula, AllDebrid, Real-Debrid, Premiumize, TorBox,\n'
        '  Offcloud, EasyNews, AIOStreams, TMDb, IMDb, Trakt, Simkl, MDBList, PunchPlay, WeTrakr, HDR, HEVC, 4K, NZB, OSD.\n'
        '- Keep translations concise so they fit neatly in Kodi menus and settings rows.\n\n'
        'Input JSON array:\n'
        + json.dumps(strings, ensure_ascii=False, indent=2)
    )
    payload = {
        'contents': [{'parts': [{'text': prompt}]}],
        'generationConfig': {
            'temperature': 0.1,
            'responseMimeType': 'application/json',
        },
    }
    data = json.dumps(payload).encode('utf-8')
    models = ('gemini-2.5-flash', 'gemini-2.0-flash')
    last_err = None
    for model in models:
        url = f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent'
        req = urllib.request.Request(
            url,
            data=data,
            headers={'Content-Type': 'application/json', 'x-goog-api-key': api_key},
            method='POST',
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                body = json.loads(resp.read().decode('utf-8'))
            cand = body['candidates'][0]['content']['parts'][0]['text'].strip()
            if cand.startswith('```'):
                cand = re.sub(r'^```(?:json)?\s*|\s*```$', '', cand, flags=re.S)
            parsed = json.loads(cand)
            if isinstance(parsed, dict):
                out = {}
                for s in strings:
                    v = parsed.get(s)
                    if isinstance(v, str) and v.strip():
                        out[s] = v
                return out
        except Exception as exc:
            last_err = f'{model}: {exc}'
            continue
    print(f'[WARN] Gemini translation skipped ({last_err})')
    return {}


def gemini_translate_tips(tip_map, api_key):
    """Translate a dict {filename: english_text} of Kodi Tips for Use files into natural Spanish."""
    if not tip_map or not api_key:
        return {}
    prompt = (
        'You are translating "Tips for Use" help documents for the Kodi addon "Red Light" from English into clear, natural Spanish (es-ES).\n'
        'Rules:\n'
        '- Return ONLY a valid JSON object mapping each exact input filename to its complete Spanish translation.\n'
        '- Preserve paragraph breaks (blank lines) and bullet structure.\n'
        '- Preserve all Kodi formatting tags exactly: [B], [/B], [I], [/I], [COLOR ...], [/COLOR], [CR].\n'
        '- Preserve ALL literal Kodi code, tokens, property expressions, and commands verbatim without translating inside them:\n'
        '  e.g. $INFO[...], Window.Property(...), [RANDOM], RunPlugin(...), custom_key.*, plugin://..., redlight.*, URLs.\n'
        '- Keep product/service/technical names intact: Red Light, Kodi, Nebula, AllDebrid, Real-Debrid, Premiumize, TorBox,\n'
        '  Offcloud, EasyNews, AIOStreams, TMDb, TVDB, IMDb, Trakt, Simkl, MDBList, PunchPlay, WeTrakr, SubMaker, OpenSubtitles, Pastebin, NZB, UpNext.\n'
        '- Translate menu/setting names naturally to match the Spanish interface (e.g., Settings > Ajustes, Tools > Herramientas, Context Menu > Menú contextual, Shortcut Folders > Carpetas de accesos directos, Make Random > Hacer aleatoria, Remove Random > Quitar aleatoria).\n\n'
        'Input JSON object:\n'
        + json.dumps(tip_map, ensure_ascii=False, indent=2)
    )
    payload = {
        'contents': [{'parts': [{'text': prompt}]}],
        'generationConfig': {
            'temperature': 0.1,
            'responseMimeType': 'application/json',
        },
    }
    data = json.dumps(payload).encode('utf-8')
    models = ('gemini-2.5-flash', 'gemini-2.0-flash')
    last_err = None
    for model in models:
        url = f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent'
        req = urllib.request.Request(
            url,
            data=data,
            headers={'Content-Type': 'application/json', 'x-goog-api-key': api_key},
            method='POST',
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                body = json.loads(resp.read().decode('utf-8'))
            cand = body['candidates'][0]['content']['parts'][0]['text'].strip()
            if cand.startswith('```'):
                cand = re.sub(r'^```(?:json)?\s*|\s*```$', '', cand, flags=re.S)
            parsed = json.loads(cand)
            if isinstance(parsed, dict):
                out = {}
                for k in tip_map:
                    v = parsed.get(k)
                    if isinstance(v, str) and v.strip():
                        out[k] = v
                return out
        except Exception as exc:
            last_err = f'{model}: {exc}'
            continue
    print(f'[WARN] Gemini tip translation skipped ({last_err})')
    return {}


def build_tips_es(addon_dir, tips_es, api_key=''):
    """Generate resources/text/tips_es/*.txt from resources/text/tips/*.txt using cached translations
    and optional Gemini auto-translation for new or modified upstream tips."""
    tips_dir = os.path.join(addon_dir, 'resources', 'text', 'tips')
    tips_es_dir = os.path.join(addon_dir, 'resources', 'text', 'tips_es')
    if not os.path.isdir(tips_dir):
        return False, 0, 0

    os.makedirs(tips_es_dir, exist_ok=True)
    needed = {}
    hashes = {}
    tip_files = sorted(fn for fn in os.listdir(tips_dir) if fn.endswith('.txt'))
    for fn in tip_files:
        raw = open(os.path.join(tips_dir, fn), 'r', encoding='utf-8').read()
        sha = hashlib.sha256(raw.encode('utf-8')).hexdigest()[:12]
        hashes[fn] = sha
        entry = tips_es.get(fn)
        if not (isinstance(entry, dict) and entry.get('sha') == sha and isinstance(entry.get('text'), str) and entry['text'].strip()):
            needed[fn] = raw

    updated = False
    new_cnt = 0
    if needed and api_key:
        print(f'[INFO] Translating {len(needed)} Tips for Use files via Gemini...')
        keys = list(needed.keys())
        for i in range(0, len(keys), 3):
            chunk = {k: needed[k] for k in keys[i:i + 3]}
            tr_map = gemini_translate_tips(chunk, api_key)
            for k, v in tr_map.items():
                tips_es[k] = {'sha': hashes[k], 'text': v}
                new_cnt += 1
                updated = True

    untranslated = 0
    for fn in tip_files:
        entry = tips_es.get(fn)
        if isinstance(entry, dict) and isinstance(entry.get('text'), str) and entry['text'].strip():
            open(os.path.join(tips_es_dir, fn), 'w', encoding='utf-8', newline='\n').write(entry['text'])
        else:
            untranslated += 1
    return updated, new_cnt, untranslated


# ---------------------------------------------------------------------------
# Skin XML patching (13 small dialogs)
# ---------------------------------------------------------------------------

def _lbl_prop(key):
    return f'$INFO[Window(10000).Property(redlight.ui.lbl.{key})]'


SMALL_SKIN_MAP = {
    'color.xml': [
        ('<label>[B]Choose Highlight Color[/B]</label>', f'<label>{_lbl_prop("choose_color")}</label>'),
        ('<label>OK</label>', f'<label>{_lbl_prop("ok")}</label>'),
        ('<label>Cancel</label>', f'<label>{_lbl_prop("cancel")}</label>'),
        ('<label>[B]Enter Value[/B]</label>', f'<label>{_lbl_prop("enter_value")}</label>'),
    ],
    'discover.xml': [
        ('<label>[UPPERCASE][B]DISCOVER[/B][/UPPERCASE]</label>', f'<label>{_lbl_prop("discover")}</label>'),
        ('<label>Save and Exit</label>', f'<label>{_lbl_prop("save_and_exit")}</label>'),
        ('<label>Exit</label>', f'<label>{_lbl_prop("exit")}</label>'),
    ],
    'downloads_manager.xml': [
        ('Active Downloads:', _lbl_prop('active_downloads')),
        ('Queued Downloads:', _lbl_prop('queued_downloads')),
        ('<label>[UPPERCASE][I](select download for options)[/I][/UPPERCASE]</label>', f'<label>{_lbl_prop("select_download")}</label>'),
        ('<label>[UPPERCASE][B]Paused[/B][/UPPERCASE]</label>', f'<label>{_lbl_prop("paused")}</label>'),
        ('<label>[UPPERCASE][B]Queued[/B][/UPPERCASE]</label>', f'<label>{_lbl_prop("queued")}</label>'),
    ],
    'extras.xml': [
        ('[B]Cast ', f'[B]{_lbl_prop("cast")} '),
        ('[B]Recommended ', f'[B]{_lbl_prop("recommended")} '),
        ('[B]Related ', f'[B]{_lbl_prop("related")} '),
        ('[B]More Like This ', f'[B]{_lbl_prop("more_like_this")} '),
        ('[B]Similar ', f'[B]{_lbl_prop("similar")} '),
        ('[B]Reviews ', f'[B]{_lbl_prop("reviews")} '),
        ('[B]Comments ', f'[B]{_lbl_prop("comments")} '),
        ('[B]Trivia ', f'[B]{_lbl_prop("trivia")} '),
        ('[B]Blunders ', f'[B]{_lbl_prop("blunders")} '),
        ('[B]Parental Guide ', f'[B]{_lbl_prop("parental_guide")} '),
        ('[B]In Trakt Lists ', f'[B]{_lbl_prop("in_trakt_lists")} '),
        ('[B]Videos ', f'[B]{_lbl_prop("videos")} '),
        ('[B]More from Year ', f'[B]{_lbl_prop("more_from_year")} '),
        ('[B]More from Genres ', f'[B]{_lbl_prop("more_from_genres")} '),
        ('[B]More from Networks ', f'[B]{_lbl_prop("more_from_networks")} '),
    ],
    'people.xml': [
        ('<label>Press Info Button for More Info</label>', f'<label>{_lbl_prop("press_info")}</label>'),
        ('<label>Images</label>', f'<label>{_lbl_prop("images")}</label>'),
        ('<label>Tagged Images</label>', f'<label>{_lbl_prop("tagged_images")}</label>'),
        ('<label>More Images</label>', f'<label>{_lbl_prop("more_images")}</label>'),
        ('<label>Favorites Manager</label>', f'<label>{_lbl_prop("favorites_manager")}</label>'),
        ('<label>[B]Biography[/B]</label>', f'<label>{_lbl_prop("biography")}</label>'),
        ('[B]Movies Directed ', f'[B]{_lbl_prop("movies_directed")} '),
        ('[B]Movies ', f'[B]{_lbl_prop("movies")} '),
        ('[B]TV Shows ', f'[B]{_lbl_prop("tv_shows")} '),
        ('[B]Trivia ', f'[B]{_lbl_prop("trivia")} '),
    ],
    'playback_notifications.xml': [
        ('[B]Next Episode In ', f'[B]{_lbl_prop("next_episode_in")} '),
        ('[B]Waiting for Input ', f'[B]{_lbl_prop("waiting_for_input")} '),
        ('<label>[B]Keep Watching During Credits....[/B]</label>', f'<label>{_lbl_prop("keep_watching_credits")}</label>'),
        ('<label>Close</label>', f'<label>{_lbl_prop("close")}</label>'),
        ('<label>Play</label>', f'<label>{_lbl_prop("play")}</label>'),
        ('<label>Cancel</label>', f'<label>{_lbl_prop("cancel")}</label>'),
        ('<label>Yes</label>', f'<label>{_lbl_prop("yes")}</label>'),
        ('<label>No</label>', f'<label>{_lbl_prop("no")}</label>'),
        ('<label>During Credits Stinger</label>', f'<label>{_lbl_prop("during_credits")}</label>'),
        ('<label>After Credits Stinger</label>', f'<label>{_lbl_prop("after_credits")}</label>'),
    ],
    'progress.xml': [
        ('<label>[UPPERCASE]Press [B]BACK[/B] to Cancel[/UPPERCASE]</label>', f'<label>{_lbl_prop("back_to_cancel")}</label>'),
    ],
    'select.xml': [
        ('<label>OK</label>', f'<label>{_lbl_prop("ok")}</label>'),
        ('<label>Cancel</label>', f'<label>{_lbl_prop("cancel")}</label>'),
        ('<label>Select All</label>', f'<label>{_lbl_prop("select_all")}</label>'),
        ('<label>Deselect All</label>', f'<label>{_lbl_prop("deselect_all")}</label>'),
    ],
    'settings_manager_folders.xml': [
        ('<label>[UPPERCASE][B]Folder Sources Settings[/B][/UPPERCASE]</label>', f'<label>{_lbl_prop("folder_settings")}</label>'),
    ],
    'sources_info.xml': [
        ('[B]Provider: [/B]', f'[B]{_lbl_prop("provider")} [/B]'),
        ('[B]Quality: [/B]', f'[B]{_lbl_prop("quality")} [/B]'),
        ('[B]Size: [/B]', f'[B]{_lbl_prop("size")} [/B]'),
        ('[B]Title: [/B]', f'[B]{_lbl_prop("title")} [/B]'),
    ],
    'sources_playback.xml': [
        ('<label>[UPPERCASE]Press [B]BACK[/B] to Cancel[/UPPERCASE]</label>', f'<label>{_lbl_prop("back_to_cancel")}</label>'),
        ('<label>[UPPERCASE]Press [B]BACK[/B] to Cancel [B]|[/B] Press [B]RIGHT[/B] to Skip[/UPPERCASE]</label>', f'<label>{_lbl_prop("back_cancel_right_skip")}</label>'),
    ],
    'sources_results.xml': [
        ('[UPPERCASE]Results $INFO[Window.Property(filters_ignored)]', f'[UPPERCASE]{_lbl_prop("results")} $INFO[Window.Property(filters_ignored)]'),
        ('<label>[B]RUN SCRAPER SEARCH[/B]</label>', f'<label>{_lbl_prop("run_scraper_search")}</label>'),
        ('<label>[UPPERCASE][B]actions[/B][/UPPERCASE]</label>', f'<label>{_lbl_prop("actions")}</label>'),
        ('[B]Size: [/B]', f'[B]{_lbl_prop("size")} [/B]'),
        ('[B]Size:[/B]', f'[B]{_lbl_prop("size")}[/B]'),
        ('[B]Hoster: [/B]', f'[B]{_lbl_prop("hoster")} [/B]'),
        ('[B]Hoster:[/B]', f'[B]{_lbl_prop("hoster")}[/B]'),
        ('[B]Title: [/B]', f'[B]{_lbl_prop("title")} [/B]'),
        ('[B]Title:[/B]', f'[B]{_lbl_prop("title")}[/B]'),
    ],
    'thumbviewer.xml': [
        ('[UPPERCASE]Page $INFO[Window.Property(page_no)]', f'[UPPERCASE]{_lbl_prop("page")} $INFO[Window.Property(page_no)]'),
    ],
}


def xml_escape_text(text):
    return (
        text.replace('&', '&amp;')
        .replace('<', '&lt;')
        .replace('>', '&gt;')
    )


def build_settings_xmls(skin_dir, labels_es, descs_es, api_key=''):
    """1) Inject ui.language right at the top of Content -> General in settings_manager.xml.
    2) Generate settings_manager_es.xml structurally from settings_manager.xml.
    Returns (dict_updated, newly_translated_counts, still_untranslated_counts)."""
    en_path = os.path.join(skin_dir, 'settings_manager.xml')
    es_path = os.path.join(skin_dir, 'settings_manager_es.xml')
    raw_en = open(en_path, 'r', encoding='utf-8').read()

    # Inject Addon Interface Language at top of Content -> General (right after General separator)
    ui_lang_item = (
        '                      <item>\n'
        '                          <visible>Container(2000).HasFocus(30)</visible>\n'
        '                          <property name="setting_label">Addon Interface Language</property>\n'
        '                          <property name="setting_type">action</property>\n'
        '                          <property name="setting_value">$INFO[Window(10000).Property(redlight.ui.language_name)]</property>\n'
        '                          <property name="setting_description">Choose the language for Red Light menus, dialogs, and settings (Spanish or English). Changes apply immediately. Default Spanish.</property>\n'
        '                          <property name="setting_mode">set_from_list</property>\n'
        '                          <property name="setting_id">ui.language</property>\n'
        '                          <onclick>noop</onclick>\n'
        '                      </item>\n'
    )
    pattern = re.compile(
        r'(<!-- CONTENT 30 -->\s*<!-- General -->\s*<item>\s*<visible>Container\(2000\)\.HasFocus\(30\)</visible>\s*'
        r'<property name="setting_label">General</property>\s*<property name="setting_type">separator</property>\s*'
        r'<onclick>noop</onclick>\s*</item>\s*)',
        re.S,
    )
    m = pattern.search(raw_en)
    if not m:
        raise HookError('Could not locate Content -> General separator in settings_manager.xml')
    if 'ui.language' not in raw_en:
        raw_en = raw_en[:m.end()] + ui_lang_item + raw_en[m.end():]

    # Allow Nebula section to appear when EITHER AllDebrid OR TorBox is authorised & enabled
    nb_start = raw_en.find('<!-- Nebula:')
    nb_end = raw_en.find('<!-- EasyNews:', nb_start) if nb_start != -1 else -1
    if nb_start == -1 or nb_end == -1:
        raise HookError('Could not locate Nebula block inside settings_manager.xml')
    nb_block = raw_en[nb_start:nb_end]
    ad_vis_rx = re.compile(
        r'([ \t]*)<visible>!String\.IsEqual\(Window\(10000\)\.Property\(redlight\.ad\.token\),empty_setting\)</visible>\r?\n'
        r'[ \t]*<visible>String\.IsEqual\(Window\(10000\)\.Property\(redlight\.ad\.enabled\),true\)</visible>'
    )
    nb_block_new, n_vis = ad_vis_rx.subn(
        r'\g<1><visible>[!String.IsEqual(Window(10000).Property(redlight.ad.token),empty_setting) + String.IsEqual(Window(10000).Property(redlight.ad.enabled),true)] | [!String.IsEqual(Window(10000).Property(redlight.tb.token),empty_setting) + String.IsEqual(Window(10000).Property(redlight.tb.enabled),true)]</visible>',
        nb_block,
    )
    if n_vis < 6:
        raise HookError(f'Hook [settings_manager.nebula_ad_or_tb_visible] expected >= 6 matches, found {n_vis}')
    raw_en = raw_en[:nb_start] + nb_block_new + raw_en[nb_end:]
    open(en_path, 'w', encoding='utf-8').write(raw_en)

    # Parse XML to inspect all translatable strings
    root = ET.fromstring(raw_en)
    needed_labels = []
    needed_descs = []

    def _lookup_label(txt):
        if txt in labels_es:
            return labels_es[txt]
        stripped = txt.lstrip()
        prefix = txt[:len(txt) - len(stripped)]
        if stripped in labels_es:
            return prefix + labels_es[stripped]
        return None

    for item in root.iter('item'):
        lbl = item.find('label')
        if lbl is not None and lbl.text and not lbl.text.startswith('$'):
            if _lookup_label(lbl.text) is None and lbl.text not in needed_labels:
                needed_labels.append(lbl.text)
        for p in item.findall('property'):
            n = p.attrib.get('name')
            t = p.text or ''
            if not t or t.startswith('$'):
                continue
            if n == 'setting_label':
                if _lookup_label(t) is None and t not in needed_labels:
                    needed_labels.append(t)
            elif n == 'setting_description':
                if t not in descs_es and t not in needed_descs:
                    needed_descs.append(t)

    dict_updated = False
    new_lbl_cnt = 0
    new_desc_cnt = 0

    if needed_labels and api_key:
        print(f'[INFO] Translating {len(needed_labels)} new settings labels via Gemini...')
        tr_map = gemini_translate_batch(needed_labels, api_key, kind='settings labels')
        for k, v in tr_map.items():
            labels_es[k] = v
            new_lbl_cnt += 1
            dict_updated = True

    if needed_descs and api_key:
        print(f'[INFO] Translating {len(needed_descs)} new settings descriptions via Gemini...')
        # Batch in chunks of 30 to stay well within output token limits
        for i in range(0, len(needed_descs), 30):
            chunk = needed_descs[i:i + 30]
            tr_map = gemini_translate_batch(chunk, api_key, kind='settings descriptions')
            for k, v in tr_map.items():
                descs_es[k] = v
                new_desc_cnt += 1
                dict_updated = True

    # Build settings_manager_es.xml by replacing text inside XML tags cleanly (preserves formatting & comments!)
    raw_en = raw_en.replace('REDLIGHT - SETTINGS', 'RED LIGHT - NEBULA COM | SETTINGS')
    open(en_path, 'w', encoding='utf-8').write(raw_en)
    es_xml = raw_en.replace('RED LIGHT - NEBULA COM | SETTINGS', 'RED LIGHT - NEBULA COM | AJUSTES')

    untranslated_labels = []
    untranslated_descs = []

    def _repl_section_label(match):
        raw_inner = match.group(1)
        unesc = raw_inner.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
        if not unesc or unesc.startswith('$') or unesc.startswith('['):
            return match.group(0)
        hit = _lookup_label(unesc)
        if hit is not None:
            return f'<label>{xml_escape_text(hit)}</label>'
        return match.group(0)

    def _repl_prop(match):
        name = match.group(1)
        raw_inner = match.group(2)
        unesc = raw_inner.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
        if not unesc or unesc.startswith('$'):
            return match.group(0)
        if name == 'setting_label':
            hit = _lookup_label(unesc)
            if hit is not None:
                return f'<property name="setting_label">{xml_escape_text(hit)}</property>'
            untranslated_labels.append(unesc)
            return match.group(0)
        if name == 'setting_description':
            hit = descs_es.get(unesc)
            if hit is not None:
                return f'<property name="setting_description">{xml_escape_text(hit)}</property>'
            untranslated_descs.append(unesc)
            return match.group(0)
        return match.group(0)

    es_xml = re.sub(r'<label>([^<]+)</label>', _repl_section_label, es_xml)
    es_xml = re.sub(r'<property name="(setting_label|setting_description)">([^<]*)</property>', _repl_prop, es_xml)

    # Validate generated ES XML
    ET.fromstring(es_xml)
    open(es_path, 'w', encoding='utf-8').write(es_xml)

    return dict_updated, (new_lbl_cnt, new_desc_cnt), (sorted(set(untranslated_labels)), sorted(set(untranslated_descs)))


def extract_new_settings_options(settings_cache_text, existing_i18n_keys, ui_extra):
    """Find any new settings_options display values in settings_cache.py not yet translated."""
    found = []
    for m in re.finditer(r"'settings_options'\s*:\s*(\{[^}]+\})", settings_cache_text):
        try:
            d = ast.literal_eval(m.group(1))
            if isinstance(d, dict):
                for val in d.values():
                    if isinstance(val, str) and val and val not in existing_i18n_keys and val not in ui_extra:
                        if not val.isdigit() and val not in found:
                            found.append(val)
        except Exception:
            continue
    return found


def patch_python_and_meta(addon_dir, published_version, templates_dir, ui_extra, api_key=''):
    lib = os.path.join(addon_dir, 'resources', 'lib')

    # 1. Inspect settings_cache.py for any brand-new settings_options values
    sc_path = os.path.join(lib, 'caches', 'settings_cache.py')
    sc_text = open(sc_path, 'r', encoding='utf-8').read()

    # Build i18n.py with merged ui_extra
    i18n_tmpl = open(os.path.join(templates_dir, 'i18n.py'), 'r', encoding='utf-8').read()
    existing_keys = set(re.findall(r"^\t'([^']+)':", i18n_tmpl, re.M))
    new_opts = extract_new_settings_options(sc_text, existing_keys, ui_extra)
    ui_updated = False
    if new_opts and api_key:
        print(f'[INFO] Translating {len(new_opts)} new settings option labels via Gemini...')
        tr_opts = gemini_translate_batch(new_opts, api_key, kind='settings dropdown options')
        for k, v in tr_opts.items():
            ui_extra[k] = v
            ui_updated = True

    if ui_extra:
        extra_lines = '\n'.join(f'\t{k!r}: {v!r},' for k, v in sorted(ui_extra.items()) if k not in existing_keys)
        if extra_lines:
            i18n_tmpl = replace_once(
                i18n_tmpl,
                "\t'Restart Kodi to finish updating Red Light settings': 'Reinicia Kodi para terminar de actualizar los ajustes de Red Light',\n}",
                "\t'Restart Kodi to finish updating Red Light settings': 'Reinicia Kodi para terminar de actualizar los ajustes de Red Light',\n"
                + extra_lines + '\n}',
                'i18n.py extra UI strings',
            )
    open(os.path.join(lib, 'modules', 'i18n.py'), 'w', encoding='utf-8').write(i18n_tmpl)

    # 2. strings.po + resources/settings.xml
    en_po_dir = os.path.join(addon_dir, 'resources', 'language', 'resource.language.en_gb')
    es_po_dir = os.path.join(addon_dir, 'resources', 'language', 'resource.language.es_es')
    os.makedirs(en_po_dir, exist_ok=True)
    os.makedirs(es_po_dir, exist_ok=True)
    shutil.copy2(os.path.join(templates_dir, 'strings_en.po'), os.path.join(en_po_dir, 'strings.po'))
    shutil.copy2(os.path.join(templates_dir, 'strings_es.po'), os.path.join(es_po_dir, 'strings.po'))

    sxml_path = os.path.join(addon_dir, 'resources', 'settings.xml')
    sxml = open(sxml_path, 'r', encoding='utf-8').read()
    sxml = replace_once(
        sxml,
        '\t<category label="General">\n'
        '\t\t<setting label="Red Light uses it\'s own settings window." type="text" enable="false" />\n'
        '\t\t<setting label="Open Red Light Settings..." type="action" option="close" action="RunPlugin(plugin://plugin.video.redlight/?mode=open_settings)" />\n'
        '\t</category>',
        '\t<category label="32000">\n'
        '\t\t<setting label="32001" type="text" enable="false" />\n'
        '\t\t<setting label="32002" type="action" option="close" action="RunPlugin(plugin://plugin.video.redlight/?mode=open_settings)" />\n'
        '\t</category>',
        'resources/settings.xml',
    )
    open(sxml_path, 'w', encoding='utf-8').write(sxml)

    # 3. settings_cache.py (4 hooks)
    sc_text = replace_once(
        sc_text,
        "\t\t\tkodi_utils.set_property('redlight.%s' % setting_id, display)",
        "\t\t\tif setting_id.endswith('_name') and not setting_id.endswith('.display_name') and setting_id not in ('use_season_name', 'playback.submaker_language_name'):\n"
        "\t\t\t\ttry:\n"
        "\t\t\t\t\tfrom modules.i18n import tr\n"
        "\t\t\t\t\tdisplay = tr(display)\n"
        "\t\t\t\texcept: pass\n"
        "\t\t\tkodi_utils.set_property('redlight.%s' % setting_id, display)",
        'settings_cache.set_memory_cache',
    )
    _apply_rx = re.compile(
        r'(def _apply_settings_properties_from_db\([^)]*\):\r?\n'
        r'\td_settings = default_settings\(\)\r?\n'
        r'\tdefaultsettings_ids = _defaultsettings_ids\(d_settings\)\r?\n'
        r'\tdefaults_map = _get_defaults_map\(\)\r?\n'
        r'\tcurrentsettings = settings_cache\.get_all\(\)\r?\n)'
        r'(\tfor setting_id, value in currentsettings\.items\(\):)'
    )
    sc_text, _n_apply = _apply_rx.subn(
        r'\g<1>'
        "\tui_lang_val = currentsettings.get('ui.language') or 'es'\n"
        "\tif ui_lang_val not in ('es', 'en'):\n"
        "\t\tui_lang_val = 'es'\n"
        "\tkodi_utils.set_property('redlight.ui.language', ui_lang_val)\n"
        '\ttry:\n'
        '\t\tfrom modules.i18n import publish_xml_labels\n'
        '\t\tpublish_xml_labels()\n'
        '\texcept: pass\n'
        r'\g<2>',
        sc_text,
        count=1,
    )
    if _n_apply != 1:
        raise HookError(f'Hook [settings_cache._apply_settings_properties_from_db] expected 1 match, found {_n_apply}')
    sc_text = replace_once(
        sc_text,
        "\tset_setting(setting_id, setting_value)\n\tif setting_id == 'external_scraper.run_mode':",
        "\tset_setting(setting_id, setting_value)\n"
        "\tif setting_id == 'ui.language':\n"
        '\t\ttry:\n'
        "\t\t\tkodi_utils.set_property('redlight.ui.language', str(setting_value))\n"
        '\t\t\t_apply_settings_properties_from_db()\n'
        '\t\t\tfrom modules.i18n import publish_xml_labels\n'
        '\t\t\tpublish_xml_labels()\n'
        "\t\t\tkodi_utils.set_property('redlight.reopen_settings_section', 'content')\n"
        '\t\texcept:\n'
        '\t\t\tpass\n'
        "\tif setting_id == 'external_scraper.run_mode':",
        'settings_cache.set_from_list',
    )
    sc_text = replace_once(
        sc_text,
        "\t\tif setting_id == 'provider.nebula' and str(setting_value) == 'true' and prev_nebula != 'true':\n"
        "\t\t\ttry:\n"
        "\t\t\t\tfrom apis.nebula_api import schedule_sync\n"
        "\t\t\t\tschedule_sync()\n"
        "\t\t\texcept: pass",
        "\t\tif (setting_id == 'provider.nebula' and str(setting_value) == 'true' and prev_nebula != 'true') or (\n"
        "\t\t\tsetting_id in ('ad.enabled', 'ad.token', 'tb.enabled', 'tb.token') and str(setting_value) not in ('', 'false', 'empty_setting')\n"
        "\t\t):\n"
        "\t\t\ttry:\n"
        "\t\t\t\tfrom apis.nebula_api import schedule_sync\n"
        "\t\t\t\tschedule_sync()\n"
        "\t\t\texcept: pass",
        'settings_cache.nebula_sync_on_debrid',
    )
    sc_text = replace_once(
        sc_text,
        "{'setting_id': 'addon_icon_choice', 'setting_type': 'string', 'setting_default': 'resources/media/addon_icons/icon.png'},",
        f"{{'setting_id': 'addon_icon_choice', 'setting_type': 'string', 'setting_default': 'resources/media/addon_icons/{TARGET_ICON_NAME}'}},",
        'settings_cache.default_settings.addon_icon_choice',
    )
    sc_text = replace_once(
        sc_text,
        "{'setting_id': 'addon_icon_choice_name', 'setting_type': 'string', 'setting_default': 'icon.png'},",
        f"{{'setting_id': 'addon_icon_choice_name', 'setting_type': 'string', 'setting_default': '{TARGET_ICON_NAME}'}},",
        'settings_cache.default_settings.addon_icon_choice_name',
    )
    sc_text = replace_once(
        sc_text,
        "{'setting_id': 'meta_language', 'setting_type': 'string', 'setting_default': 'en'},",
        "{'setting_id': 'meta_language', 'setting_type': 'string', 'setting_default': 'es'},\n"
        "{'setting_id': 'ui.language', 'setting_type': 'action', 'setting_default': 'es', 'settings_options': {'es': 'Español', 'en': 'English'}},",
        'settings_cache.default_settings.meta_language',
    )
    sc_text = replace_once(
        sc_text,
        "{'setting_id': 'meta_language_display_name', 'setting_type': 'string', 'setting_default': 'English'},",
        "{'setting_id': 'meta_language_display_name', 'setting_type': 'string', 'setting_default': 'Spanish'},",
        'settings_cache.default_settings.meta_language_display_name',
    )
    sc_text = replace_once(
        sc_text,
        "{'setting_id': 'provider.nebula', 'setting_type': 'boolean', 'setting_default': 'false'},",
        "{'setting_id': 'provider.nebula', 'setting_type': 'boolean', 'setting_default': 'true'},",
        'settings_cache.default_settings.provider.nebula',
    )
    sc_text = replace_once(
        sc_text,
        "{'setting_id': 'check.nebula', 'setting_type': 'boolean', 'setting_default': 'false'},",
        "{'setting_id': 'check.nebula', 'setting_type': 'boolean', 'setting_default': 'true'},",
        'settings_cache.default_settings.check.nebula',
    )
    sc_text = replace_once(
        sc_text,
        "{'setting_id': 'results.sort_nebula_first', 'setting_type': 'boolean', 'setting_default': 'false'},",
        "{'setting_id': 'results.sort_nebula_first', 'setting_type': 'boolean', 'setting_default': 'true'},",
        'settings_cache.default_settings.results.sort_nebula_first',
    )
    sc_text = replace_once(
        sc_text,
        "{'setting_id': 'nebula.priority', 'setting_type': 'action', 'setting_default': '6', 'min_value': '1', 'max_value': '10'},",
        "{'setting_id': 'nebula.priority', 'setting_type': 'action', 'setting_default': '1', 'min_value': '1', 'max_value': '10'},",
        'settings_cache.default_settings.nebula.priority',
    )
    sc_text = replace_once(
        sc_text,
        "{'setting_id': 'provider.nebula_highlight', 'setting_type': 'string', 'setting_default': 'FFB79CFF'},",
        f"{{'setting_id': 'provider.nebula_highlight', 'setting_type': 'string', 'setting_default': '{TARGET_HIGHLIGHT}'}},",
        'settings_cache.default_settings.provider.nebula_highlight',
    )
    open(sc_path, 'w', encoding='utf-8').write(sc_text)

    # 3b. modules/settings.py (Nebula works with AllDebrid OR TorBox + consistent defaults)
    st_path = os.path.join(lib, 'modules', 'settings.py')
    st_text = open(st_path, 'r', encoding='utf-8').read()
    st_text = replace_once(
        st_text,
        "if enabled_debrids_check('ad') and get_setting('redlight.provider.nebula', 'false') == 'true':",
        "if (enabled_debrids_check('ad') or enabled_debrids_check('tb')) and get_setting('redlight.provider.nebula', 'true') == 'true':",
        'settings.provider.nebula_fallback',
    )
    st_text = replace_once(
        st_text,
        "nebula_priority = int(get_setting('redlight.nebula.priority', '6'))",
        "nebula_priority = int(get_setting('redlight.nebula.priority', '1'))",
        'settings.nebula_priority_fallback',
    )
    st_text = replace_once(
        st_text,
        "nebula_highlight = get_setting('redlight.provider.nebula_highlight', 'FFB79CFF')",
        f"nebula_highlight = get_setting('redlight.provider.nebula_highlight', '{TARGET_HIGHLIGHT}')",
        'settings.nebula_highlight_fallback',
    )
    st_text = replace_once(
        st_text,
        "return get_setting('redlight.meta_language', 'en') or 'en'",
        "return get_setting('redlight.meta_language', 'es') or 'es'",
        'settings.meta_language_fallback',
    )
    open(st_path, 'w', encoding='utf-8').write(st_text)

    # 4. windows/settings_manager.py
    sm_path = os.path.join(lib, 'windows', 'settings_manager.py')
    sm_text = open(sm_path, 'r', encoding='utf-8').read()
    sm_text = replace_once(
        sm_text,
        "\t\t\tif mode == 'set_boolean' and new_value:\n\t\t\t\tself._refresh_boolean_row(item, params.get('setting_id'), new_value)",
        "\t\t\tif mode == 'set_boolean' and new_value:\n"
        "\t\t\t\tself._refresh_boolean_row(item, params.get('setting_id'), new_value)\n"
        "\t\t\tif params.get('setting_id') == 'ui.language':\n"
        '\t\t\t\tfrom modules.kodi_utils import get_property\n'
        "\t\t\t\tif get_property('redlight.reopen_settings_section'):\n"
        '\t\t\t\t\tself.close()',
        'windows/settings_manager.py',
    )
    open(sm_path, 'w', encoding='utf-8').write(sm_text)

    # 5. windows/base_window.py
    bw_path = os.path.join(lib, 'windows', 'base_window.py')
    bw_text = open(bw_path, 'r', encoding='utf-8').read()
    bw_text = replace_once(
        bw_text,
        '\ttry:\n\t\tfunction = manual_function_import(*import_info)',
        '\ttry:\n'
        "\t\tif not kodi_utils.get_property('redlight.ui.lbl.ok'):\n"
        '\t\t\ttry:\n'
        '\t\t\t\tfrom modules.i18n import publish_xml_labels\n'
        '\t\t\t\tpublish_xml_labels()\n'
        '\t\t\texcept: pass\n'
        '\t\tfunction = manual_function_import(*import_info)',
        'windows/base_window.py',
    )
    open(bw_path, 'w', encoding='utf-8').write(bw_text)

    # 6. modules/kodi_utils.py
    ku_path = os.path.join(lib, 'modules', 'kodi_utils.py')
    ku_text = open(ku_path, 'r', encoding='utf-8').read()

    # Translate extras_button_label_values, extras_items, context_menu_items, rescrape_items via clean wrapper pattern
    def _wrap_return_dict_of_dicts(src, func_name):
        rx = re.compile(rf'(def {func_name}\(\):\r?\n)\treturn (\{{.*?\}}\}})(?=\r?\n\r?\ndef )', re.S)
        m = rx.search(src)
        if not m:
            raise HookError(f'kodi_utils.{func_name} not matched')
        repl = (
            f'{m.group(1)}\tfrom modules.i18n import tr\n'
            f'\tdata = {m.group(2)}\n'
            f'\treturn {{mtype: {{k: tr(v) for k, v in vals.items()}} for mtype, vals in data.items()}}'
        )
        return src[:m.start()] + repl + src[m.end():]

    def _wrap_return_list_of_named(src, func_name):
        rx = re.compile(rf'(def {func_name}\(\):\r?\n)\treturn (\[.*?\])(?=\r?\n\r?\ndef )', re.S)
        m = rx.search(src)
        if not m:
            raise HookError(f'kodi_utils.{func_name} not matched')
        repl = (
            f'{m.group(1)}\tfrom modules.i18n import tr\n'
            f'\titems = {m.group(2)}\n'
            f"\treturn [{{'name': tr(i['name']), 'value': i['value']}} for i in items]"
        )
        return src[:m.start()] + repl + src[m.end():]

    ku_text = _wrap_return_dict_of_dicts(ku_text, 'extras_button_label_values')
    ku_text = _wrap_return_list_of_named(ku_text, 'extras_items')
    ku_text = _wrap_return_list_of_named(ku_text, 'context_menu_items')
    ku_text = _wrap_return_list_of_named(ku_text, 'rescrape_items')

    ku_text = replace_once(
        ku_text,
        "def add_dir(handle, url_params, list_name, icon_image='folder', fanart_image=None, isFolder=True):\n"
        '\tfanart = fanart_image or get_addon_fanart()\n'
        '\ticon = get_icon(icon_image)\n'
        '\turl = build_url(url_params)\n'
        '\tlistitem = make_listitem()\n'
        '\tlistitem.setLabel(list_name)',
        "def add_dir(handle, url_params, list_name, icon_image='folder', fanart_image=None, isFolder=True):\n"
        '\tfrom modules.i18n import tr\n'
        '\tfanart = fanart_image or get_addon_fanart()\n'
        '\ticon = get_icon(icon_image)\n'
        '\turl = build_url(url_params)\n'
        '\tlistitem = make_listitem()\n'
        '\tlistitem.setLabel(tr(list_name))',
        'kodi_utils.add_dir',
    )
    ku_text = replace_once(
        ku_text,
        'def set_category(handle, label):\n\txbmcplugin.setPluginCategory(handle, label)',
        'def set_category(handle, label):\n\tfrom modules.i18n import tr\n\txbmcplugin.setPluginCategory(handle, tr(label))',
        'kodi_utils.set_category',
    )
    ku_text = replace_once(
        ku_text,
        "\t\tsection_indexes = {\n"
        "\t\t\t'torrent': 6, 'torrent_scrapers': 6, 'torrent_sources': 6, '63': 6,\n"
        "\t\t\t'torrent_accounts': 5, 'debrid_accounts': 5, 'debrid': 5, 'accounts': 5, '61': 5,\n"
        "\t\t\t'direct': 7, 'direct_sources': 7, '62': 7,\n"
        "\t\t}\n"
        "\t\tfocus_key = str(section or '').strip().lower()\n"
        "\t\tif focus_key in section_indexes:\n"
        "\t\t\tset_property('redlight.settings_manager.focus_index', str(section_indexes[focus_key]))\n"
        "\t\telse:\n"
        "\t\t\tclear_property('redlight.settings_manager.focus_index')\n"
        "\t\tif panel:\n"
        "\t\t\tset_property('redlight.settings_manager.focus_panel', str(panel))\n"
        "\t\telse:\n"
        "\t\t\tclear_property('redlight.settings_manager.focus_panel')\n"
        "\t\tfrom windows.base_window import open_window\n"
        "\t\topen_window(('windows.settings_manager', 'SettingsManager'), 'settings_manager.xml', opening_token=opening_token)\n"
        "\tfinally:\n"
        "\t\trelease_settings_opening(opening_token)\n"
        "\t\tclear_property('redlight.settings_manager.focus_index')\n"
        "\t\tclear_property('redlight.settings_manager.focus_panel')",
        "\t\tsection_indexes = {\n"
        "\t\t\t'content': 2, '30': 2,\n"
        "\t\t\t'torrent': 6, 'torrent_scrapers': 6, 'torrent_sources': 6, '63': 6,\n"
        "\t\t\t'torrent_accounts': 5, 'debrid_accounts': 5, 'debrid': 5, 'accounts': 5, '61': 5,\n"
        "\t\t\t'direct': 7, 'direct_sources': 7, '62': 7,\n"
        "\t\t}\n"
        "\t\tfocus_key = str(section or '').strip().lower()\n"
        "\t\tfrom windows.base_window import open_window\n"
        "\t\tfrom modules.i18n import is_spanish, publish_xml_labels\n"
        "\t\tclear_property('redlight.reopen_settings_section')\n"
        "\t\tlang_changed = False\n"
        "\t\twhile True:\n"
        "\t\t\tif focus_key in section_indexes:\n"
        "\t\t\t\tset_property('redlight.settings_manager.focus_index', str(section_indexes[focus_key]))\n"
        "\t\t\telse:\n"
        "\t\t\t\tclear_property('redlight.settings_manager.focus_index')\n"
        "\t\t\tif panel:\n"
        "\t\t\t\tset_property('redlight.settings_manager.focus_panel', str(panel))\n"
        "\t\t\telse:\n"
        "\t\t\t\tclear_property('redlight.settings_manager.focus_panel')\n"
        "\t\t\tpublish_xml_labels()\n"
        "\t\t\txml_name = 'settings_manager_es.xml' if is_spanish() else 'settings_manager.xml'\n"
        "\t\t\topen_window(('windows.settings_manager', 'SettingsManager'), xml_name, opening_token=opening_token)\n"
        "\t\t\treopen_section = get_property('redlight.reopen_settings_section')\n"
        "\t\t\tif not reopen_section:\n"
        "\t\t\t\tbreak\n"
        "\t\t\tlang_changed = True\n"
        "\t\t\tclear_property('redlight.reopen_settings_section')\n"
        "\t\t\tfocus_key = str(reopen_section).strip().lower()\n"
        "\t\t\tpanel = None\n"
        "\t\t\topening_token = None\n"
        "\tfinally:\n"
        "\t\trelease_settings_opening(opening_token)\n"
        "\t\tclear_property('redlight.reopen_settings_section')\n"
        "\t\tclear_property('redlight.settings_manager.focus_index')\n"
        "\t\tclear_property('redlight.settings_manager.focus_panel')\n"
        "\t\tif lang_changed:\n"
        "\t\t\ttry: clear_plugin_dir_cache()\n"
        "\t\t\texcept: pass\n"
        "\t\t\ttry: container_refresh()\n"
        "\t\t\texcept: pass",
        'kodi_utils.open_settings',
    )
    ku_text = replace_once(
        ku_text,
        "def select_dialog(function_list, **kwargs):\n"
        '\tfrom windows.base_window import open_window\n'
        "\talt_function_list = kwargs.pop('alt_function_list', None)\n"
        "\tselection = open_window(('windows.default_dialogs', 'Select'), 'select.xml', **kwargs)",
        "def select_dialog(function_list, **kwargs):\n"
        '\tfrom windows.base_window import open_window\n'
        '\tfrom modules.i18n import tr, tr_list_items\n'
        "\talt_function_list = kwargs.pop('alt_function_list', None)\n"
        "\tif kwargs.get('heading'):\n"
        "\t\tkwargs['heading'] = tr(kwargs['heading'])\n"
        "\tif kwargs.get('items'):\n"
        "\t\tkwargs['items'] = tr_list_items(kwargs['items'])\n"
        "\tselection = open_window(('windows.default_dialogs', 'Select'), 'select.xml', **kwargs)",
        'kodi_utils.select_dialog',
    )
    ku_text = replace_once(
        ku_text,
        "def confirm_dialog(heading='', text='Are you sure?', ok_label='OK', cancel_label='Cancel', default_control=11, scroll=False, third_label=None, force_scroll=False):\n"
        '\tfrom windows.base_window import open_window',
        "def confirm_dialog(heading='', text='Are you sure?', ok_label='OK', cancel_label='Cancel', default_control=11, scroll=False, third_label=None, force_scroll=False):\n"
        '\tfrom windows.base_window import open_window\n'
        '\tfrom modules.i18n import tr\n'
        '\theading, text, ok_label, cancel_label = tr(heading), tr(text), tr(ok_label), tr(cancel_label)\n'
        "\tthird_label = tr(third_label) if third_label else ''",
        'kodi_utils.confirm_dialog',
    )
    ku_text = replace_once(
        ku_text,
        "def ok_dialog(heading='', text='No Results', ok_label='OK', scroll=False):\n"
        '\tfrom windows.base_window import open_window',
        "def ok_dialog(heading='', text='No Results', ok_label='OK', scroll=False):\n"
        '\tfrom windows.base_window import open_window\n'
        '\tfrom modules.i18n import tr\n'
        '\theading, text, ok_label = tr(heading), tr(text), tr(ok_label)',
        'kodi_utils.ok_dialog',
    )
    ku_text = replace_once(
        ku_text,
        "\tif settle_ms: sleep(settle_ms)\n\tkodi_dialog().notification('Red Light', line1, icon or addon_icon_mini(), time, False)",
        "\tif settle_ms: sleep(settle_ms)\n"
        '\ttry:\n'
        '\t\tfrom modules.i18n import tr\n'
        '\t\tline1 = tr(line1)\n'
        '\texcept: pass\n'
        "\tkodi_dialog().notification('Red Light - Nebula Com', line1, icon or addon_icon_mini(), time, False)",
        'kodi_utils.notification',
    )
    ku_text = replace_once(
        ku_text,
        "\t\tnew_xml = str(root.toxml()).replace('<?xml version=\"1.0\" ?>', '')\n\t\twith open(addon_xml, 'w') as f: f.write(new_xml)",
        "\t\tnew_xml = str(root.toxml()).replace('<?xml version=\"1.0\" ?>', '')\n\t\twith open(addon_xml, 'w', encoding='utf-8') as f: f.write(new_xml)",
        'kodi_utils.sync_addon_xml_utf8',
    )
    ku_text = replace_once(
        ku_text,
        "\t\t\ttarget = str(icon_setting).strip()\n\t\t\tif node and current != target:\n\t\t\t\tnode.data = target\n\t\t\t\tchanged = True",
        f"\t\t\ttarget = str(icon_setting).strip()\n\t\t\tif node and current != target and not (current.endswith('/{TARGET_ICON_NAME}') and target.endswith(('/icon.png', '/icon_nebula.png'))):\n\t\t\t\tnode.data = target\n\t\t\t\tchanged = True",
        'kodi_utils.sync_addon_xml_keep_nebula_icon',
    )
    ku_text = replace_once(
        ku_text,
        "\t\t\ticon_mismatch = current != target",
        f"\t\t\ticon_mismatch = (current != target) and not (current.endswith('/{TARGET_ICON_NAME}') and target.endswith(('/icon.png', '/icon_nebula.png')))",
        'kodi_utils.addon_xml_diff_keep_nebula_icon',
    )
    # Translate TextViewer heading & fix upstream BBCode wrapping bug ONLY in Spanish mode (English stays 100% upstream)
    ku_text = replace_once(
        ku_text,
        "\theading = heading.replace('[B]', '').replace('[/B]', '')",
        "\tfrom modules.i18n import is_spanish, tr\n"
        "\t_rl_es = is_spanish()\n"
        "\theading = tr(heading.replace('[B]', '').replace('[/B]', '').strip()) if _rl_es else heading.replace('[B]', '').replace('[/B]', '')",
        'kodi_utils.show_text_heading',
    )
    for old_snip, new_snip in (
        (
            "\tbbcode_re = re.compile(r'\\[/?[^\\[\\]]+\\]')",
            "\tbbcode_re = re.compile(r'\\[/?(?:B|I|LIGHT|UPPERCASE|LOWERCASE|CAPITALIZE|CR|COLOR(?:(?:\\s|=)[^\\]]+)?)\\]', re.I) if _rl_es else re.compile(r'\\[/?[^\\[\\]]+\\]')",
        ),
        (
            "\tbbcode_tag_re = re.compile(r'\\[(/?)([^\\]]+)\\]')",
            "\tbbcode_tag_re = re.compile(r'\\[(/?)(B|I|LIGHT|UPPERCASE|LOWERCASE|CAPITALIZE|COLOR(?:(?:\\s|=)[^\\]]+)?)\\]', re.I) if _rl_es else re.compile(r'\\[(/?)([^\\]]+)\\]')",
        ),
        (
            "\t\tdefault_width, max_px = 19, 1190",
            "\t\tdefault_width, max_px = (19, 1120) if _rl_es else (19, 1190)",
        ),
        (
            "\t\tdefault_width, max_px = 14, 1190",
            "\t\tdefault_width, max_px = (14, 1120) if _rl_es else (14, 1190)",
        ),
    ):
        if old_snip in ku_text:
            ku_text = ku_text.replace(old_snip, new_snip, 1)
    open(ku_path, 'w', encoding='utf-8').write(ku_text)

    # 6b. indexers/dialogs.py (UTF-8 safe writes for addon.xml + don't force ad.enabled on Nebula selection)
    dlg_path = os.path.join(lib, 'indexers', 'dialogs.py')
    dlg_text = open(dlg_path, 'r', encoding='utf-8').read()
    dlg_text = replace_all_exact(
        dlg_text,
        "with open(addon_xml, 'w') as f: f.write(new_xml)",
        "with open(addon_xml, 'w', encoding='utf-8') as f: f.write(new_xml)",
        'dialogs.addon_xml_utf8',
        expected_min=2,
    )
    dlg_text = replace_once(
        dlg_text,
        "cloud_scrapers = {'ad_cloud': 'ad.enabled', 'nebula': 'ad.enabled', 'oc_cloud': 'oc.enabled', 'pm_cloud': 'pm.enabled',",
        "cloud_scrapers = {'ad_cloud': 'ad.enabled', 'oc_cloud': 'oc.enabled', 'pm_cloud': 'pm.enabled',",
        'dialogs.nebula_not_ad_only',
    )
    open(dlg_path, 'w', encoding='utf-8').write(dlg_text)

    # 7. indexers/navigator.py
    nav_path = os.path.join(lib, 'indexers', 'navigator.py')
    nav_text = open(nav_path, 'r', encoding='utf-8').read()
    nav_text = replace_once(
        nav_text,
        'from modules import kodi_utils as k, settings as s',
        'from modules import kodi_utils as k, settings as s\nfrom modules.i18n import tr, tr_cm',
        'navigator.import',
    )
    nav_text = replace_once(
        nav_text,
        "\t\t\t\t\tlistitem.setLabel(item.get('name', ''))\n"
        '\t\t\t\t\tinfo_tag = listitem.getVideoInfoTag()\n'
        "\t\t\t\t\tinfo_tag.setPlot(' ')\n"
        '\t\t\t\t\tk.set_list_item_art(listitem, icon, fanart=self.fanart)\n'
        '\t\t\t\t\tif not self.is_external: listitem.addContextMenuItems(cm_items)',
        "\t\t\t\t\tlistitem.setLabel(tr(item.get('name', '')))\n"
        '\t\t\t\t\tinfo_tag = listitem.getVideoInfoTag()\n'
        "\t\t\t\t\tinfo_tag.setPlot(' ')\n"
        '\t\t\t\t\tk.set_list_item_art(listitem, icon, fanart=self.fanart)\n'
        '\t\t\t\t\tif not self.is_external: listitem.addContextMenuItems(tr_cm(cm_items))',
        'navigator.main',
    )
    nav_text = replace_once(
        nav_text,
        '\t\tlistitem.setLabel(list_name)\n'
        '\t\tinfo_tag = listitem.getVideoInfoTag()\n'
        "\t\tinfo_tag.setPlot(' ')\n"
        '\t\tk.set_list_item_art(listitem, icon, fanart=self.fanart)\n'
        '\t\tif not self.is_external:\n'
        '\t\t\tif isFolder:\n'
        '\t\t\t\tshortcut_params = dict(url_params)\n'
        "\t\t\t\tshortcut_params.update({'iconImage': iconImage, 'name': list_name})\n"
        "\t\t\t\tfolder_item = ('[B]Add to Shortcut Folder[/B]', self.run_plugin % self.build_url({'mode': 'menu_editor.shortcut_folder_add_known', 'url': self.build_url(shortcut_params)}))\n"
        '\t\t\t\tif cm_items: cm_items.append(folder_item)\n'
        '\t\t\t\telse: cm_items = [folder_item]\n'
        '\t\t\tlistitem.addContextMenuItems(cm_items)',
        '\t\tlistitem.setLabel(tr(list_name))\n'
        '\t\tinfo_tag = listitem.getVideoInfoTag()\n'
        "\t\tinfo_tag.setPlot(' ')\n"
        '\t\tk.set_list_item_art(listitem, icon, fanart=self.fanart)\n'
        '\t\tif not self.is_external:\n'
        '\t\t\tif isFolder:\n'
        '\t\t\t\tshortcut_params = dict(url_params)\n'
        "\t\t\t\tshortcut_params.update({'iconImage': iconImage, 'name': list_name})\n"
        "\t\t\t\tfolder_item = ('[B]Add to Shortcut Folder[/B]', self.run_plugin % self.build_url({'mode': 'menu_editor.shortcut_folder_add_known', 'url': self.build_url(shortcut_params)}))\n"
        '\t\t\t\tif cm_items: cm_items.append(folder_item)\n'
        '\t\t\t\telse: cm_items = [folder_item]\n'
        '\t\t\tlistitem.addContextMenuItems(tr_cm(cm_items))',
        'navigator.add',
    )
    nav_text = replace_once(
        nav_text,
        "self.end_directory(cache_to_disc=bool(results), skip_view_mode=(self.list_name == 'RootList'))",
        "self.end_directory(cache_to_disc=False, skip_view_mode=(self.list_name == 'RootList'))",
        'navigator.main.cache_to_disc',
    )
    nav_text = replace_once(
        nav_text,
        "def end_directory(self, cache_to_disc=True, update_listing=False, skip_view_mode=False, content=None, view_type='view.main'):",
        "def end_directory(self, cache_to_disc=False, update_listing=False, skip_view_mode=False, content=None, view_type='view.main'):",
        'navigator.end_directory.cache_to_disc',
    )
    nav_text = replace_once(
        nav_text,
        "\tdef tips(self):\n"
        "\t\ttips_location = 'special://home/addons/plugin.video.redlight/resources/text/tips'\n"
        "\t\tfiles = sorted(k.list_dirs(tips_location)[1])\n"
        "\t\ttips_location += '/%s'\n"
        "\t\ttips_list = []\n"
        "\t\ttips_append = tips_list.append\n"
        "\t\tfor item in files:\n"
        "\t\t\ttip = item.replace('.txt', '')[4:]\n"
        "\t\t\tif '!!HELP!!' in tip: tip, sort_order = tip.replace('!!HELP!!', '[COLOR crimson][B]HELP!!![/B][/COLOR] '), 0\n"
        "\t\t\telif '!!NEW!!' in tip: tip, sort_order = tip.replace('!!NEW!!', '[COLOR chartreuse][B]NEW!![/B][/COLOR] '), 1\n"
        "\t\t\telif '!!SPOTLIGHT!!' in tip: tip, sort_order = tip.replace('!!SPOTLIGHT!!', '[COLOR orange][B]SPOTLIGHT![/B][/COLOR] '), 2\n"
        "\t\t\telse: sort_order = 3\n"
        "\t\t\tparams = {'mode': 'show_text', 'heading': tip, 'file': k.translate_path(tips_location % item), 'font_size': 'large', 'isFolder': 'false'}",
        "\tdef tips(self):\n"
        "\t\tfrom modules.i18n import is_spanish\n"
        "\t\ttips_location = 'special://home/addons/plugin.video.redlight/resources/text/tips'\n"
        "\t\ttips_es_location = 'special://home/addons/plugin.video.redlight/resources/text/tips_es'\n"
        "\t\tfiles = sorted(k.list_dirs(tips_location)[1])\n"
        "\t\tes_files = set(k.list_dirs(tips_es_location)[1]) if is_spanish() else set()\n"
        "\t\ttips_location += '/%s'\n"
        "\t\ttips_es_location += '/%s'\n"
        "\t\ttips_list = []\n"
        "\t\ttips_append = tips_list.append\n"
        "\t\tfor item in files:\n"
        "\t\t\ttip = item.replace('.txt', '')[4:]\n"
        "\t\t\tif '!!HELP!!' in tip: tip, sort_order = tip.replace('!!HELP!!', '[COLOR crimson][B]HELP!!![/B][/COLOR] '), 0\n"
        "\t\t\telif '!!NEW!!' in tip: tip, sort_order = tip.replace('!!NEW!!', '[COLOR chartreuse][B]NEW!![/B][/COLOR] '), 1\n"
        "\t\t\telif '!!SPOTLIGHT!!' in tip: tip, sort_order = tip.replace('!!SPOTLIGHT!!', '[COLOR orange][B]SPOTLIGHT![/B][/COLOR] '), 2\n"
        "\t\t\telse: sort_order = 3\n"
        "\t\t\ttip_path = tips_es_location % item if item in es_files else tips_location % item\n"
        "\t\t\tparams = {'mode': 'show_text', 'heading': tip, 'file': k.translate_path(tip_path), 'font_size': 'large', 'isFolder': 'false'}",
        'navigator.tips_es',
    )
    open(nav_path, 'w', encoding='utf-8').write(nav_text)

    # 7b. windows/discover.py (translate Discover filter parameters, dialogs & displayed values)
    disc_path = os.path.join(lib, 'windows', 'discover.py')
    if os.path.isfile(disc_path):
        disc_text = open(disc_path, 'r', encoding='utf-8').read()
        disc_text = replace_once(
            disc_text,
            'from modules import meta_lists',
            'from modules import meta_lists\nfrom modules.i18n import tr\n\ndef _tr_disc_val(val):\n\tif not val or not isinstance(val, str): return val\n\tif \', \' in val: return \', \'.join(tr(p.strip()) for p in val.split(\', \'))\n\treturn tr(val)',
            'discover.import',
        )
        disc_text = replace_once(
            disc_text,
            "label = kodi_dialog().input('List Name', defaultt=self.label)",
            "label = kodi_dialog().input(tr('List Name'), defaultt=self.label)",
            'discover.list_name_input',
        )
        disc_text = replace_once(
            disc_text,
            "listitem.setProperty('label1', values['label'])\n\t\t\t\ttry: listitem.setProperty('label2', self.get_attribute(self, values['display_key']))",
            "listitem.setProperty('label1', tr(values['label']))\n\t\t\t\ttry: listitem.setProperty('label2', _tr_disc_val(self.get_attribute(self, values['display_key'])))",
            'discover.make_menu',
        )
        disc_text = replace_all_exact(
            disc_text,
            "kodi_dialog().input(self.chosen_item['label'])",
            "kodi_dialog().input(tr(self.chosen_item['label']))",
            'discover.input_label',
            expected_min=2,
        )
        disc_text = replace_once(
            disc_text,
            "choice = kodi_dialog().input('Range [B]%s - %s[/B].' % (min_value, max_value), type=1)",
            "choice = kodi_dialog().input(tr('Range [B]%s - %s[/B].' % (min_value, max_value)), type=1)",
            'discover.votes_input',
        )
        disc_text = replace_once(
            disc_text,
            "self.list_item.setProperty('label2', display_key_content)",
            "self.list_item.setProperty('label2', _tr_disc_val(display_key_content))",
            'discover.set_key_values',
        )
        open(disc_path, 'w', encoding='utf-8').write(disc_text)

    # 8. indexers/movies.py, tvshows.py, seasons.py, episodes.py
    for rel_idx, min_hits in (('movies.py', 1), ('tvshows.py', 1), ('episodes.py', 3)):
        p = os.path.join(lib, 'indexers', rel_idx)
        t = open(p, 'r', encoding='utf-8').read()
        t = replace_all_exact(
            t,
            'listitem.addContextMenuItems(cm)',
            'from modules.i18n import tr_cm; listitem.addContextMenuItems(tr_cm(cm))',
            f'indexers/{rel_idx}',
            expected_min=min_hits,
        )
        open(p, 'w', encoding='utf-8').write(t)

    sea_path = os.path.join(lib, 'indexers', 'seasons.py')
    sea_text = open(sea_path, 'r', encoding='utf-8').read()
    sea_text = replace_once(
        sea_text,
        '\t\t\t\tlistitem.setLabel(title)',
        '\t\t\t\tfrom modules.i18n import tr, tr_cm\n\t\t\t\tlistitem.setLabel(tr(title))',
        'seasons.setLabel',
    )
    sea_text = replace_once(
        sea_text,
        '\t\t\t\tlistitem.addContextMenuItems(cm)',
        '\t\t\t\tlistitem.addContextMenuItems(tr_cm(cm))',
        'seasons.addContextMenuItems',
    )
    open(sea_path, 'w', encoding='utf-8').write(sea_text)

    # 9. windows/sources.py
    src_path = os.path.join(lib, 'windows', 'sources.py')
    src_text = open(src_path, 'r', encoding='utf-8').read()
    src_text = replace_once(
        src_text,
        'from modules.kodi_utils import get_icon, kodi_dialog, hide_busy_dialog, show_busy_dialog, close_dialog, addon_fanart, select_dialog, ok_dialog, notification, clear_property',
        'from modules.kodi_utils import get_icon, kodi_dialog, hide_busy_dialog, show_busy_dialog, close_dialog, addon_fanart, addon_icon_mini, select_dialog, ok_dialog, notification, clear_property\nfrom modules.i18n import tr',
        'sources.import',
    )
    src_text = replace_once(
        src_text,
        "'nebula': get_icon('alldebrid')}",
        "'nebula': addon_icon_mini()}",
        'sources.nebula_icon',
    )
    src_text = replace_once(
        src_text,
        "keywords = kodi_dialog().input('Enter Keyword (Comma Separated for Multiple)')",
        "keywords = kodi_dialog().input(tr('Enter Keyword (Comma Separated for Multiple)'))",
        'sources.filter_title',
    )
    src_text = replace_once(
        src_text,
        "listitem.setProperties({'label': item[0], 'filter_type': item[1], 'filter_value': item[2]})",
        "listitem.setProperties({'label': tr(item[0]), 'filter_type': item[1], 'filter_value': item[2]})",
        'sources.make_filter_items',
    )
    src_text = replace_once(
        src_text,
        "self.setProperty('filters_ignored', '| Filters Ignored' if self.filters_ignored else '')",
        "self.setProperty('filters_ignored', tr('| Filters Ignored') if self.filters_ignored else '')",
        'sources.filters_ignored',
    )
    src_text = replace_once(
        src_text,
        "self.setProperty('filter_info', '| Press [B]BACK[/B] to Cancel')",
        "self.setProperty('filter_info', tr('| Press [B]BACK[/B] to Cancel'))",
        'sources.filter_info',
    )
    src_text = replace_once(
        src_text,
        "plot = self.meta_get('tvshow_plot') or '* Hidden to Prevent Spoilers *'",
        "plot = self.meta_get('tvshow_plot') or tr('* Hidden to Prevent Spoilers *')",
        'sources.spoilers',
    )
    src_text = replace_once(
        src_text,
        "\t\tif cancel_noseek:\n"
        "\t\t\tself.setProperty('resume_btn_label', \"Resume (Cancel 'no seek')\")\n"
        "\t\telse:\n"
        "\t\t\tself.setProperty('resume_btn_label', 'Resume %s%%' % percent_str)\n"
        "\t\tself.setProperty('startover_btn_label', 'Start Over')\n"
        "\t\tself.setProperty('cancel_btn_label', 'Cancel')",
        "\t\tif cancel_noseek:\n"
        "\t\t\tself.setProperty('resume_btn_label', tr(\"Resume (Cancel 'no seek')\"))\n"
        "\t\telse:\n"
        "\t\t\tself.setProperty('resume_btn_label', tr('Resume %s%%' % percent_str))\n"
        "\t\tself.setProperty('startover_btn_label', tr('Start Over'))\n"
        "\t\tself.setProperty('cancel_btn_label', tr('Cancel'))",
        'sources.resume_buttons',
    )
    open(src_path, 'w', encoding='utf-8').write(src_text)

    # 10. service.py
    srv_path = os.path.join(lib, 'service.py')
    srv_text = open(srv_path, 'r', encoding='utf-8').read()
    srv_text = replace_once(
        srv_text,
        '\t\t_remember_addon_version(new_version)',
        '\t\ttry:\n\t\t\tfrom modules.i18n import publish_xml_labels\n\t\t\tpublish_xml_labels()\n\t\texcept: pass\n\t\t_remember_addon_version(new_version)',
        'service.publish_xml_labels',
    )
    srv_text = replace_once(
        srv_text,
        "if get_setting('redlight.provider.nebula', 'false') == 'true' and enabled_debrids_check('ad'):",
        "if get_setting('redlight.provider.nebula', 'true') == 'true' and (enabled_debrids_check('ad') or enabled_debrids_check('tb')):",
        'service.nebula_sync_ad_or_tb',
    )
    startup_notice_code = (
        "\n\nclass StartupNotice:\n"
        "\tFLAG_NAME = 'notice_seen_20261231_nebulacom.flag'\n"
        "\tHEADING = 'Cambio importante'\n"
        "\tTEXT = (\n"
        "\t\t'Buenas, compis, soy DonCachopo, la persona que os ha traído y adaptado este addon. '\n"
        "\t\t'Tristemente, he sido expulsado de Nebula HUB por razones que desconozco, '\n"
        "\t\t'pues lo único que he hecho es intentar ayudaros.[CR][CR]'\n"
        "\t\t'A partir de ahora el addon apuntará al auténtico NEBULA, y nuestro Telegram punto de encuentro '\n"
        "\t\t'será el del código QR. Os espero allí[CR][CR]'\n"
        "\t\t'[COLOR FF7DD3FC]https://t.me/+JC2T_cPwkn0yZDE0[/COLOR]'\n"
        "\t)\n"
        "\tQR_CAPTION = 'Escanea para unirte a Telegram'\n\n"
        "\tdef run(self, monitor):\n"
        "\t\ttry:\n"
        "\t\t\timport os\n"
        "\t\t\timport xbmc\n"
        "\t\t\tprofile = kodi_utils.translate_path(kodi_utils.addon_profile())\n"
        "\t\t\tflag_path = os.path.join(profile, self.FLAG_NAME)\n"
        "\t\t\tif os.path.isfile(flag_path):\n"
        "\t\t\t\treturn\n"
        "\t\t\tif monitor.waitForAbort(6):\n"
        "\t\t\t\treturn\n"
        "\t\t\tplayer = xbmc.Player()\n"
        "\t\t\twhile not monitor.abortRequested():\n"
        "\t\t\t\tbusy = player.isPlaying() or xbmc.getCondVisibility('Window.IsActive(busydialog) | Window.IsActive(okdialog) | Window.IsActive(yesnodialog)')\n"
        "\t\t\t\tif not busy:\n"
        "\t\t\t\t\tbreak\n"
        "\t\t\t\tif monitor.waitForAbort(5):\n"
        "\t\t\t\t\treturn\n"
        "\t\t\tif monitor.abortRequested() or os.path.isfile(flag_path):\n"
        "\t\t\t\treturn\n"
        "\t\t\tos.makedirs(profile, exist_ok=True)\n"
        "\t\t\twith open(flag_path, 'w', encoding='utf-8') as fh:\n"
        "\t\t\t\tfh.write('shown\\n')\n"
        "\t\t\tqr_path = os.path.join(kodi_utils.translate_path(kodi_utils.addon_path()), 'resources', 'media', 'notice_qr.png')\n"
        "\t\t\ttry:\n"
        "\t\t\t\tfrom windows.base_window import open_window\n"
        "\t\t\t\topen_window(\n"
        "\t\t\t\t\t('windows.default_dialogs', 'NoticeQR'),\n"
        "\t\t\t\t\t'notice_qr.xml',\n"
        "\t\t\t\t\theading=self.HEADING,\n"
        "\t\t\t\t\ttext=self.TEXT,\n"
        "\t\t\t\t\tqr_image=qr_path,\n"
        "\t\t\t\t\tqr_caption=self.QR_CAPTION,\n"
        "\t\t\t\t\tok_label='Aceptar',\n"
        "\t\t\t\t)\n"
        "\t\t\texcept Exception as exc:\n"
        "\t\t\t\tkodi_utils.logger('StartupNotice', str(exc))\n"
        "\t\t\t\tkodi_utils.ok_dialog(heading=self.HEADING, text=self.TEXT, ok_label='Aceptar')\n"
        "\t\texcept Exception as exc:\n"
        "\t\t\tkodi_utils.logger('StartupNotice', str(exc))\n"
    )
    srv_text = replace_once(
        srv_text,
        "\t\t_start_daemon(lambda: NebulaCatalogSync().run(self))",
        "\t\t_start_daemon(lambda: NebulaCatalogSync().run(self))\n\t\t_start_daemon(lambda: StartupNotice().run(self))",
        'service.start_startup_notice',
    )
    srv_text = replace_once(
        srv_text,
        "if __name__ == '__main__':",
        startup_notice_code + "\nif __name__ == '__main__':",
        'service.define_startup_notice',
    )
    open(srv_path, 'w', encoding='utf-8').write(srv_text)

    # 10a. One-time QR notice dialog (windows/default_dialogs.py + notice_qr.xml + notice_qr.png)
    dd_path = os.path.join(lib, 'windows', 'default_dialogs.py')
    dd_text = open(dd_path, 'r', encoding='utf-8').read()
    notice_qr_cls = (
        "\n\nclass NoticeQR(BaseDialog):\n"
        "\tdef __init__(self, *args, **kwargs):\n"
        "\t\tBaseDialog.__init__(self, *args)\n"
        "\t\tself.heading = kwargs.get('heading') or 'Aviso'\n"
        "\t\tself.text = kwargs.get('text') or ''\n"
        "\t\tself.qr_image = kwargs.get('qr_image') or ''\n"
        "\t\tself.qr_caption = kwargs.get('qr_caption') or ''\n"
        "\t\tself.ok_label = kwargs.get('ok_label') or 'Aceptar'\n"
        "\t\tself.set_properties()\n\n"
        "\tdef onInit(self):\n"
        "\t\tself.setFocusId(10)\n\n"
        "\tdef run(self):\n"
        "\t\tself.doModal()\n\n"
        "\tdef onClick(self, controlID):\n"
        "\t\tself.close()\n\n"
        "\tdef onAction(self, action):\n"
        "\t\tif action in self.closing_actions:\n"
        "\t\t\tself.close()\n\n"
        "\tdef set_properties(self):\n"
        "\t\tself.setProperty('heading', self.heading)\n"
        "\t\tself.setProperty('text', self.text)\n"
        "\t\tself.setProperty('qr_image', self.qr_image)\n"
        "\t\tself.setProperty('qr_caption', self.qr_caption)\n"
        "\t\tself.setProperty('ok_label', self.ok_label)\n"
    )
    if 'class NoticeQR(' not in dd_text:
        dd_text = dd_text.rstrip() + notice_qr_cls
        open(dd_path, 'w', encoding='utf-8').write(dd_text)

    notice_xml_src = os.path.join(templates_dir, 'notice_qr.xml')
    notice_png_src = os.path.join(templates_dir, 'notice_qr.png')
    if os.path.isfile(notice_xml_src):
        shutil.copy2(notice_xml_src, os.path.join(addon_dir, 'resources', 'skins', 'Default', '1080i', 'notice_qr.xml'))
    if os.path.isfile(notice_png_src):
        shutil.copy2(notice_png_src, os.path.join(addon_dir, 'resources', 'media', 'notice_qr.png'))

    # 10b. Nebula Community (nebula.sarl) bootstrap + schema v4 + AllDebrid/TorBox playback
    patch_nebula_community(addon_dir)

    # 11. addon.xml (update name, version, Spanish metadata & <news> while keeping upstream <requires> intact!)
    ax_path = os.path.join(addon_dir, 'addon.xml')
    ax_text = open(ax_path, 'r', encoding='utf-8').read()
    m_up = re.search(r'<addon\b[^>]*\bversion="([^"]+)"', ax_text)
    upstream_version = m_up.group(1) if m_up else published_version.rsplit('.', 1)[0]
    ax_text, n_name = re.subn(
        r'(<addon\b[^>]*\sname=")[^"]+(")',
        rf'\g<1>{TARGET_DISPLAY_NAME}\g<2>',
        ax_text,
        count=1,
    )
    if n_name != 1:
        raise HookError('Could not update name attribute in addon.xml')
    ax_text, n_ver = re.subn(r'(<addon\b[^>]*\bversion=")[^"]+(")', rf'\g<1>{published_version}\g<2>', ax_text, count=1)
    if n_ver != 1:
        raise HookError('Could not update version attribute in addon.xml')
    if 'lang="es_ES"' not in ax_text:
        ax_text = replace_once(
            ax_text,
            '<disclaimer lang="en">The author of this add-on does not host any content and has no affiliation with the content providers</disclaimer>',
            f'<summary lang="es_ES">{TARGET_DISPLAY_NAME} (ES/EN)</summary>\n'
            '        <description lang="es_ES">Red Light - Nebula Com con catálogo Nebula Community (nebula.sarl) integrado, soporte nativo para AllDebrid y TorBox e interfaz bilingüe Español / Inglés (conservando todos tus ajustes y widgets de Red Light).</description>\n'
            '        <disclaimer lang="en">The author of this add-on does not host any content and has no affiliation with the content providers</disclaimer>\n'
            '        <disclaimer lang="es_ES">El autor de este complemento no aloja ningún contenido ni tiene afiliación alguna con los proveedores de contenido</disclaimer>',
            'addon.xml Spanish metadata',
        )
    news_es = (
        f'v{published_version} (Red Light - Nebula Com ES sobre oficial {upstream_version}):\n'
        '- Nuevo catálogo integrado de Nebula Community (nebula.sarl) con clave diaria automática.\n'
        '- Compatible con AllDebrid y TorBox (WebDL).\n'
        '- Nuevo nombre «Red Light - Nebula Com» e icono azul cian (conservando tus ajustes, cuentas y widgets).\n'
        '- Interfaz y metadatos TMDb en Español por defecto (selector ES/EN arriba en Contenido &gt; General).\n'
        '- Nebula Com preconfigurado (Prioridad 1, Comprobar antes de búsqueda completa, Resultados arriba).'
    )
    ax_text, _ = re.subn(r'<news>.*?</news>', f'<news>{news_es}</news>', ax_text, count=1, flags=re.S)
    ax_text = ax_text.replace(
        '<icon>resources/media/addon_icons/icon.png</icon>',
        f'<icon>resources/media/addon_icons/{TARGET_ICON_NAME}</icon>',
    )
    open(ax_path, 'w', encoding='utf-8').write(ax_text)

    # 11b. Install custom Red Light - Nebula Com icon (512x512 PNG) under new + legacy names
    custom_icon = os.path.join(templates_dir, 'icon.png')
    if os.path.isfile(custom_icon):
        for rel_icon in (
            ('resources', 'media', 'addon_icons', TARGET_ICON_NAME),
            ('resources', 'media', 'addon_icons', 'minis', TARGET_ICON_NAME),
            ('resources', 'media', 'addon_icons', 'icon_nebula.png'),
            ('resources', 'media', 'addon_icons', 'minis', 'icon_nebula.png'),
            ('resources', 'media', 'addon_icons', 'icon.png'),
            ('resources', 'media', 'addon_icons', 'minis', 'icon.png'),
        ):
            dst_icon = os.path.join(addon_dir, *rel_icon)
            os.makedirs(os.path.dirname(dst_icon), exist_ok=True)
            shutil.copy2(custom_icon, dst_icon)

    # 12. Prepend Red Light - Nebula Com changelog header
    cl_path = os.path.join(addon_dir, 'resources', 'text', 'changelog.txt')
    if os.path.isfile(cl_path):
        cl_orig = open(cl_path, 'r', encoding='utf-8').read()
        es_header = (
            f'[COLOR red][B]Version {published_version} — Red Light - Nebula Com (base oficial {upstream_version})[/B][/COLOR]\n'
            '- [B]Catálogo Nebula Community (nebula.sarl)[/B]: sincronización cifrada autónoma con clave diaria automática (migra automáticamente desde el catálogo anterior).\n'
            '- [B]AllDebrid y TorBox[/B]: desbloqueo directo de enlaces de Nebula Com tanto con AllDebrid como con TorBox (WebDL).\n'
            '- [B]Conserva todos tus ajustes y widgets[/B]: mantiene el ID `plugin.video.redlight` con nuevo nombre e icono azul cian.\n'
            '- [B]Interfaz bilingüe Español / Inglés y metadatos TMDb en español[/B]: español activo por defecto (selector instantáneo en [B]Contenido > General > Idioma de la interfaz del addon[/B]).\n'
            '- [B]Nebula Com preconfigurado[/B]: activo en cuanto autorices AllDebrid o TorBox, con [B]Comprobar antes de la búsqueda completa[/B], '
            '[B]Mostrar resultados arriba[/B], [B]Prioridad 1[/B] y resaltado en [COLOR FF7DD3FC]azul cian[/COLOR].\n\n'
            '[COLOR yellow][B]--- Registro oficial de The Red Wizard ---[/B][/COLOR]\n\n'
        )
        open(cl_path, 'w', encoding='utf-8').write(es_header + cl_orig)

    return ui_updated


def patch_nebula_community(addon_dir):
    """Configure embedded Nebula Community (nebula.sarl) bootstrap, NBX1 schema v4 fix,
    strict isolation from external plugin.video.nebula, and AllDebrid + TorBox WebDL unlock."""
    # 1. Overwrite resources/nebula_sync.json with Nebula Community (nebula.sarl) bootstrap
    boot_path = os.path.join(addon_dir, 'resources', 'nebula_sync.json')
    os.makedirs(os.path.dirname(boot_path), exist_ok=True)
    with open(boot_path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(NEBULA_COM_BOOTSTRAP, f, ensure_ascii=False, indent=2)
        f.write('\n')

    # 2. Fix NBX1 schema v4 table unpacking + ignore stale nbx_code on fingerprint switch in apis/nebula_sync.py
    ns_path = os.path.join(addon_dir, 'resources', 'lib', 'apis', 'nebula_sync.py')
    ns_text = open(ns_path, 'r', encoding='utf-8').read()
    ns_text = replace_once(
        ns_text,
        "tt, tm, te = (_q(t['name']) for t in schema)",
        "tt, tm, te = (_q(t['name']) for t in schema[:3])",
        'nebula_sync.schema_v4_counts',
    )
    ns_text = replace_once(
        ns_text,
        "active_code = manual_code or normalize_code(local.get('nbx_code') or '')",
        "active_code = manual_code or (normalize_code(local.get('nbx_code') or '') if local.get('nbx_fpr') == boot['f'] else '')",
        'nebula_sync.fresh_code_on_fpr_switch',
    )
    open(ns_path, 'w', encoding='utf-8').write(ns_text)

    # 3. Patch apis/nebula_api.py:
    #    - Never fall back to external plugin.video.nebula DB or sync.json
    #    - Support both AllDebrid (/v4/link/unlock) and TorBox (/v1/api/webdl/*)
    na_path = os.path.join(addon_dir, 'resources', 'lib', 'apis', 'nebula_api.py')
    na_text = open(na_path, 'r', encoding='utf-8').read()

    na_text = replace_once(
        na_text,
        "DEFAULT_RESOLVER_URL = 'https://nebula.dns.army'",
        "DEFAULT_RESOLVER_URL = 'https://manager.nebula.sarl'",
        'nebula_api.default_resolver_url',
    )
    na_text = replace_once(
        na_text,
        "AD_BASE_URL = 'https://api.alldebrid.com/v4'",
        "AD_BASE_URL = 'https://api.alldebrid.com/v4'\nTB_BASE_URL = 'https://api.torbox.app/v1/api'",
        'nebula_api.tb_base_url',
    )

    na_text = replace_once(
        na_text,
        "def get_catalog_db_path():\n"
        "\town = get_own_db_path()\n"
        "\tif own and os.path.isfile(own):\n"
        "\t\treturn own\n"
        "\treturn _external_nebula_db_path()\n\n\n"
        "def account_ready():\n"
        "\t\"\"\"Nebula plays only through Red Light's authorised, enabled All Debrid account.\"\"\"\n"
        "\ttoken = (get_setting('redlight.ad.token', 'empty_setting') or '').strip()\n"
        "\tif not token or token == 'empty_setting':\n"
        "\t\treturn False\n"
        "\treturn get_setting('redlight.ad.enabled', 'false') == 'true'\n\n\n"
        "def nebula_enabled():\n"
        "\treturn get_setting('redlight.provider.nebula', 'false') == 'true'\n\n\n"
        "def get_alldebrid_apikey():\n"
        "\tif not account_ready():\n"
        "\t\treturn ''\n"
        "\treturn (get_setting('redlight.ad.token', 'empty_setting') or '').strip()\n\n\n"
        "def is_available():\n"
        "\treturn bool(nebula_enabled() and get_catalog_db_path() and get_alldebrid_apikey())",
        "def get_catalog_db_path():\n"
        "\t\"\"\"Use ONLY this addon's own Nebula Community SQLite catalog (never external plugin.video.nebula).\"\"\"\n"
        "\town = get_own_db_path()\n"
        "\tif own and os.path.isfile(own):\n"
        "\t\treturn own\n"
        "\treturn ''\n\n\n"
        "def ad_account_ready():\n"
        "\ttoken = (get_setting('redlight.ad.token', 'empty_setting') or '').strip()\n"
        "\tif not token or token == 'empty_setting':\n"
        "\t\treturn False\n"
        "\treturn get_setting('redlight.ad.enabled', 'false') == 'true'\n\n\n"
        "def tb_account_ready():\n"
        "\ttoken = (get_setting('redlight.tb.token', 'empty_setting') or '').strip()\n"
        "\tif not token or token == 'empty_setting':\n"
        "\t\treturn False\n"
        "\treturn get_setting('redlight.tb.enabled', 'false') == 'true'\n\n\n"
        "def account_ready():\n"
        "\t\"\"\"Nebula Com plays through an authorised, enabled AllDebrid or TorBox account.\"\"\"\n"
        "\treturn ad_account_ready() or tb_account_ready()\n\n\n"
        "def nebula_enabled():\n"
        "\treturn get_setting('redlight.provider.nebula', 'true') == 'true'\n\n\n"
        "def get_alldebrid_apikey():\n"
        "\tif not ad_account_ready():\n"
        "\t\treturn ''\n"
        "\treturn (get_setting('redlight.ad.token', 'empty_setting') or '').strip()\n\n\n"
        "def get_torbox_apikey():\n"
        "\tif not tb_account_ready():\n"
        "\t\treturn ''\n"
        "\treturn (get_setting('redlight.tb.token', 'empty_setting') or '').strip()\n\n\n"
        "def is_available():\n"
        "\treturn bool(nebula_enabled() and get_catalog_db_path() and account_ready())",
        'nebula_api.db_and_accounts',
    )

    # Isolate load_sync_bootstrap so external plugin.video.nebula NEVER overrides nebula.sarl bootstrap
    boot_rx = re.compile(
        r'def load_sync_bootstrap\(\):.*?(?=\r?\n\r?\ndef _manual_daily_key\(\):)',
        re.S,
    )
    boot_repl = (
        "def load_sync_bootstrap():\n"
        "\t\"\"\"Load Nebula Community (nebula.sarl) bootstrap config strictly from this addon's embedded nebula_sync.json.\"\"\"\n"
        "\trl_addon = _addon(REDLIGHT_ADDON_ID)\n"
        "\trl_candidates = []\n"
        "\tif rl_addon is not None:\n"
        "\t\ttry:\n"
        "\t\t\trl_candidates.append(os.path.join(_translate(rl_addon.getAddonInfo('path')), 'resources', 'nebula_sync.json'))\n"
        "\t\texcept Exception:\n"
        "\t\t\tpass\n"
        "\trl_candidates.append(os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nebula_sync.json')))\n"
        "\tfor path in rl_candidates:\n"
        "\t\tdata = _read_json_file(path)\n"
        "\t\tif data:\n"
        "\t\t\treturn dict(data)\n"
        "\treturn {}"
    )
    na_text, n_boot = boot_rx.subn(boot_repl, na_text, count=1)
    if n_boot != 1:
        raise HookError(f'Hook [nebula_api.load_sync_bootstrap] expected 1 match, found {n_boot}')

    na_text = replace_once(
        na_text,
        "xbmcgui.Dialog().notification('Nebula', 'Authorise and enable All Debrid first', time=4000)",
        "from modules.i18n import tr\n\t\t\txbmcgui.Dialog().notification('Nebula Com', tr('Authorise and enable All Debrid or TorBox first'), time=4000)",
        'nebula_api.account_ready_msg',
    )
    na_text = replace_once(
        na_text,
        "progress.create('Red Light - Nebula', 'Checking Nebula catalog...')",
        "progress.create('Red Light - Nebula Com', 'Checking Nebula Com catalog...')",
        'nebula_api.progress_title',
    )

    # Add TorBox WebDL unlock + dual AllDebrid / TorBox fallback in resolve_playback_url
    resolve_rx = re.compile(r'def resolve_playback_url\(item\):.*$', re.S)
    torbox_and_resolve = (
        "def _unlock_torbox(api_key, raw_url, timeout=30):\n"
        "\t\"\"\"Unlock a direct hoster link (e.g. 1fichier) via TorBox WebDL API.\"\"\"\n"
        "\tclean_url = _strip_fragment(raw_url)\n"
        "\tif not clean_url:\n"
        "\t\treturn '', 'EMPTY_URL'\n"
        "\theaders = {\n"
        "\t\t'Authorization': 'Bearer %s' % api_key,\n"
        "\t\t'User-Agent': 'Red Light for Kodi',\n"
        "\t\t'Accept': 'application/json',\n"
        "\t}\n"
        "\tsession = requests.Session()\n"
        "\ttry:\n"
        "\t\tresp = session.post(\n"
        "\t\t\t'%s/webdl/createwebdownload' % TB_BASE_URL,\n"
        "\t\t\theaders=headers,\n"
        "\t\t\tdata={'link': clean_url},\n"
        "\t\t\ttimeout=timeout,\n"
        "\t\t)\n"
        "\t\tpayload = resp.json() if resp.content else {}\n"
        "\texcept Exception as exc:\n"
        "\t\tlogger('nebula API', 'TorBox createwebdownload error: %s' % exc)\n"
        "\t\treturn '', 'TB_NETWORK'\n"
        "\tif _is_cancelled():\n"
        "\t\treturn '', 'CANCELLED'\n"
        "\tif not isinstance(payload, dict) or not payload.get('success'):\n"
        "\t\terr = (payload.get('error') or payload.get('detail') or 'TB_CREATE_FAILED') if isinstance(payload, dict) else 'TB_CREATE_FAILED'\n"
        "\t\tlogger('nebula API', 'TorBox createwebdownload rejected: %s' % err)\n"
        "\t\treturn '', str(err)\n"
        "\tdata = payload.get('data') or {}\n"
        "\tweb_id = None\n"
        "\tif isinstance(data, dict):\n"
        "\t\tfor key in ('webdownload_id', 'web_id', 'id'):\n"
        "\t\t\tif data.get(key) is not None:\n"
        "\t\t\t\tweb_id = data.get(key)\n"
        "\t\t\t\tbreak\n"
        "\tif web_id is None:\n"
        "\t\treturn '', 'TB_NO_WEB_ID'\n\n"
        "\tfile_id = None\n"
        "\tdeadline = time.monotonic() + 45.0\n"
        "\twhile time.monotonic() < deadline:\n"
        "\t\tif _is_cancelled():\n"
        "\t\t\treturn '', 'CANCELLED'\n"
        "\t\ttry:\n"
        "\t\t\tr_list = session.get(\n"
        "\t\t\t\t'%s/webdl/mylist' % TB_BASE_URL,\n"
        "\t\t\t\theaders=headers,\n"
        "\t\t\t\tparams={'id': str(web_id), 'bypass_cache': 'true'},\n"
        "\t\t\t\ttimeout=timeout,\n"
        "\t\t\t)\n"
        "\t\t\tpl = r_list.json() if r_list.content else {}\n"
        "\t\texcept Exception:\n"
        "\t\t\tpl = {}\n"
        "\t\tentry = pl.get('data') if isinstance(pl, dict) and pl.get('success') else None\n"
        "\t\tif isinstance(entry, list):\n"
        "\t\t\tentry = next((x for x in entry if isinstance(x, dict) and str(x.get('id')) == str(web_id)), entry[0] if entry else None)\n"
        "\t\tif isinstance(entry, dict):\n"
        "\t\t\tstate = str(entry.get('download_state') or '').lower()\n"
        "\t\t\tif state in ('error', 'failed', 'reported'):\n"
        "\t\t\t\treturn '', 'TB_DOWNLOAD_FAILED'\n"
        "\t\t\tfiles = entry.get('files') or []\n"
        "\t\t\tready = bool(entry.get('download_present') or entry.get('download_finished') or state in ('cached', 'completed', 'ready'))\n"
        "\t\t\tif files and ready:\n"
        "\t\t\t\tbest = max(files, key=lambda f: int(f.get('size') or 0) if isinstance(f, dict) else 0)\n"
        "\t\t\t\tif isinstance(best, dict) and best.get('id') is not None:\n"
        "\t\t\t\t\tfile_id = best.get('id')\n"
        "\t\t\t\t\tbreak\n"
        "\t\tif _sleep_cancelable(1.5):\n"
        "\t\t\treturn '', 'CANCELLED'\n\n"
        "\tif file_id is None:\n"
        "\t\tlogger('nebula API', 'TorBox webdl timed out waiting for file_id (web_id=%s)' % web_id)\n"
        "\t\treturn '', 'TB_TIMEOUT'\n\n"
        "\ttry:\n"
        "\t\tr_dl = session.get(\n"
        "\t\t\t'%s/webdl/requestdl' % TB_BASE_URL,\n"
        "\t\t\theaders=headers,\n"
        "\t\t\tparams={'token': api_key, 'web_id': str(web_id), 'file_id': str(file_id)},\n"
        "\t\t\ttimeout=timeout,\n"
        "\t\t)\n"
        "\t\tpl_dl = r_dl.json() if r_dl.content else {}\n"
        "\texcept Exception as exc:\n"
        "\t\tlogger('nebula API', 'TorBox requestdl error: %s' % exc)\n"
        "\t\treturn '', 'TB_REQUESTDL_ERR'\n"
        "\tif isinstance(pl_dl, dict) and pl_dl.get('success'):\n"
        "\t\td = pl_dl.get('data')\n"
        "\t\tif isinstance(d, str) and d.strip():\n"
        "\t\t\treturn d.strip(), ''\n"
        "\t\tif isinstance(d, dict):\n"
        "\t\t\tfor key in ('download', 'download_url', 'url', 'link'):\n"
        "\t\t\t\tif d.get(key):\n"
        "\t\t\t\t\treturn str(d[key]).strip(), ''\n"
        "\treturn '', 'TB_NO_LINK'\n\n\n"
        "def resolve_playback_url(item):\n"
        "\t\"\"\"Resolve a Nebula Com item into a direct stream URL via AllDebrid and/or TorBox.\"\"\"\n"
        "\tif not item or _is_cancelled():\n"
        "\t\treturn None\n"
        "\tad_key = get_alldebrid_apikey()\n"
        "\ttb_key = get_torbox_apikey()\n"
        "\tif not ad_key and not tb_key:\n"
        "\t\tlogger('nebula API', 'No AllDebrid or TorBox API key configured')\n"
        "\t\treturn None\n\n"
        "\traw_url = (item.get('url_dl') or item.get('url') or '').strip()\n"
        "\tprevious_url = (item.get('previous_url') or '').strip()\n"
        "\tif not raw_url:\n"
        "\t\treturn None\n\n"
        "\tprimary, previous = _resolve_nebula_ref(raw_url, fallback_previous=previous_url)\n"
        "\tif not primary or _is_cancelled():\n"
        "\t\treturn None\n\n"
        "\tif ad_key:\n"
        "\t\tdirect_url, err_code = _unlock_alldebrid(ad_key, primary)\n"
        "\t\tif direct_url:\n"
        "\t\t\treturn direct_url\n"
        "\t\tif err_code == 'CANCELLED':\n"
        "\t\t\treturn None\n"
        "\t\tif previous and err_code in ('LINK_DOWN', 'LINK_ERROR', 'LINK_HOST_UNAVAILABLE'):\n"
        "\t\t\tlogger('nebula API', 'AllDebrid primary link failed (%s), retrying previous_url' % err_code)\n"
        "\t\t\tdirect_url, err_code = _unlock_alldebrid(ad_key, previous)\n"
        "\t\t\tif direct_url:\n"
        "\t\t\t\treturn direct_url\n"
        "\t\t\tif err_code == 'CANCELLED':\n"
        "\t\t\t\treturn None\n\n"
        "\tif tb_key and not _is_cancelled():\n"
        "\t\tdirect_url, err_code = _unlock_torbox(tb_key, primary)\n"
        "\t\tif direct_url:\n"
        "\t\t\treturn direct_url\n"
        "\t\tif err_code == 'CANCELLED':\n"
        "\t\t\treturn None\n"
        "\t\tif previous:\n"
        "\t\t\tlogger('nebula API', 'TorBox primary link failed (%s), retrying previous_url' % err_code)\n"
        "\t\t\tdirect_url, _ = _unlock_torbox(tb_key, previous)\n"
        "\t\t\tif direct_url:\n"
        "\t\t\t\treturn direct_url\n"
        "\treturn None\n"
    )
    na_text, n_res = resolve_rx.subn(torbox_and_resolve, na_text, count=1)
    if n_res != 1:
        raise HookError(f'Hook [nebula_api.resolve_playback_url] expected 1 match, found {n_res}')

    open(na_path, 'w', encoding='utf-8').write(na_text)


def isolate_addon_identity(addon_dir):
    """Rewrite addon ID and Kodi Window(10000) property/alarm/cache prefixes across all
    text files so plugin.video.redlight.nebulacom coexists alongside plugin.video.redlight
    with zero collisions. Renames the top-level directory and returns the new path."""
    prop_rx = re.compile(r'(?<![/.a-zA-Z0-9_])redlight\.(?!py\b|bak\b)')
    for dp, dnames, fnames in os.walk(addon_dir):
        dnames[:] = [d for d in dnames if d != '__pycache__']
        for fn in fnames:
            if not fn.endswith(('.py', '.xml', '.txt')):
                continue
            fp = os.path.join(dp, fn)
            raw = open(fp, 'r', encoding='utf-8').read()
            new = raw.replace('plugin.video.redlight', TARGET_ADDON_ID)
            new = prop_rx.sub(f'{TARGET_PROP_PREFIX}.', new)
            new = new.replace("'redlight_%s_", f"'{TARGET_PROP_PREFIX}_%s_")
            new = new.replace('AlarmClock(redlight_', f'AlarmClock({TARGET_PROP_PREFIX}_')
            if new != raw:
                open(fp, 'w', encoding='utf-8').write(new)

    parent = os.path.dirname(addon_dir)
    new_dir = os.path.join(parent, TARGET_ADDON_ID)
    if os.path.abspath(addon_dir) != os.path.abspath(new_dir):
        os.rename(addon_dir, new_dir)
    return new_dir


def patch_small_skin_xmls(skin_dir):
    total = 0
    for fname, pairs in SMALL_SKIN_MAP.items():
        path = os.path.join(skin_dir, fname)
        if not os.path.exists(path):
            continue
        raw = open(path, 'r', encoding='utf-8').read()
        changed = 0
        for old, new in pairs:
            c = raw.count(old)
            if c:
                raw = raw.replace(old, new)
                changed += c
        if changed:
            open(path, 'w', encoding='utf-8').write(raw)
            total += changed
    return total


def validate_addon_tree(addon_dir):
    # 1. py_compile all .py files
    py_count = 0
    for dp, _, files in os.walk(addon_dir):
        for fn in files:
            if fn.endswith('.py'):
                py_compile.compile(os.path.join(dp, fn), doraise=True)
                py_count += 1
    # 2. ET.parse all .xml files
    xml_count = 0
    for dp, _, files in os.walk(addon_dir):
        for fn in files:
            if fn.endswith('.xml'):
                ET.parse(os.path.join(dp, fn))
                xml_count += 1
    # 3. Verify settings_manager.xml & settings_manager_es.xml setting_id parity
    skin_dir = os.path.join(addon_dir, 'resources', 'skins', 'Default', '1080i')

    def _sids(p):
        return [
            e.text.strip() for e in ET.parse(p).iter('property')
            if e.attrib.get('name') == 'setting_id' and e.text
        ]

    en_ids = _sids(os.path.join(skin_dir, 'settings_manager.xml'))
    es_ids = _sids(os.path.join(skin_dir, 'settings_manager_es.xml'))
    if en_ids != es_ids:
        raise HookError(f'setting_id mismatch between EN ({len(en_ids)}) and ES ({len(es_ids)})')
    if 'ui.language' not in en_ids:
        raise HookError('ui.language missing from settings_manager.xml')

    # 4. Verify every redlight_nc.ui.lbl.<key> referenced in skin XMLs exists in i18n.py
    i18n_src = open(os.path.join(addon_dir, 'resources', 'lib', 'modules', 'i18n.py'), encoding='utf-8').read()
    defined_lbls = set(re.findall(r"^\t'([a-z0-9_]+)':\s*\(", i18n_src, re.M))
    used_lbls = set()
    lbl_rx = re.compile(rf'{re.escape(TARGET_PROP_PREFIX)}\.ui\.lbl\.([a-z0-9_]+)')
    for fn in os.listdir(skin_dir):
        if fn.endswith('.xml'):
            used_lbls.update(lbl_rx.findall(open(os.path.join(skin_dir, fn), encoding='utf-8').read()))
    missing_lbls = used_lbls - defined_lbls
    if missing_lbls:
        raise HookError(f'Undefined {TARGET_PROP_PREFIX}.ui.lbl keys in skin XMLs: {sorted(missing_lbls)}')

    # 5. Verify embedded Nebula Community bootstrap is present and valid
    boot_check = json.load(open(os.path.join(addon_dir, 'resources', 'nebula_sync.json'), encoding='utf-8'))
    if boot_check.get('f') != NEBULA_COM_BOOTSTRAP['f'] or boot_check.get('r') != NEBULA_COM_BOOTSTRAP['r']:
        raise HookError(f'Unexpected nebula_sync.json content: {boot_check}')

    return py_count, xml_count, len(en_ids)


def pack_kodi_zip(addon_dir, out_zip):
    os.makedirs(os.path.dirname(os.path.abspath(out_zip)), exist_ok=True)
    parent_dir = os.path.dirname(addon_dir)
    dir_count = 0
    file_count = 0
    with zipfile.ZipFile(out_zip, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for dp, dnames, fnames in os.walk(addon_dir):
            dnames[:] = sorted(d for d in dnames if d != '__pycache__')
            rel_dir = os.path.relpath(dp, parent_dir).replace('\\', '/').rstrip('/') + '/'
            zi = zipfile.ZipInfo(rel_dir)
            zi.external_attr = (0o40755 << 16) | 0x10
            zf.writestr(zi, '')
            dir_count += 1
            for fn in sorted(fnames):
                if fn.endswith(('.pyc', '.pyo')):
                    continue
                fp = os.path.join(dp, fn)
                rel = os.path.relpath(fp, parent_dir).replace('\\', '/')
                zf.write(fp, rel)
                file_count += 1
    with zipfile.ZipFile(out_zip, 'r') as zf:
        bad = zf.testzip()
        if bad is not None:
            raise RuntimeError(f'Corrupt zip member: {bad}')
        infos = zf.infolist()
        expected_root = f'{TARGET_ADDON_ID}/'
        if not infos or not infos[0].is_dir() or infos[0].filename != expected_root:
            raise RuntimeError(f'ZIP root directory entry {expected_root} missing!')
    return dir_count, file_count


def patch_zip(input_zip, output_zip, published_version, translations_dir, templates_dir, api_key='', save_dicts=True):
    labels_path = os.path.join(translations_dir, 'settings_labels_es.json')
    descs_path = os.path.join(translations_dir, 'settings_descriptions_es.json')
    ui_path = os.path.join(translations_dir, 'ui_strings_es.json')
    tips_path = os.path.join(translations_dir, 'tips_es.json')

    labels_es = json.load(open(labels_path, encoding='utf-8'))
    descs_es = json.load(open(descs_path, encoding='utf-8'))
    ui_extra = json.load(open(ui_path, encoding='utf-8'))
    tips_es = json.load(open(tips_path, encoding='utf-8')) if os.path.isfile(tips_path) else {}

    with tempfile.TemporaryDirectory(prefix='rl_nc_patch_') as tmp:
        with zipfile.ZipFile(input_zip, 'r') as zf:
            zf.extractall(tmp)
        addon_dir = os.path.join(tmp, 'plugin.video.redlight')
        if not os.path.isdir(addon_dir):
            raise HookError('Input zip does not contain top-level plugin.video.redlight/ directory')

        skin_dir = os.path.join(addon_dir, 'resources', 'skins', 'Default', '1080i')
        dict_updated, (new_lbls, new_descs), (untr_lbls, untr_descs) = build_settings_xmls(
            skin_dir, labels_es, descs_es, api_key=api_key
        )
        xml_repls = patch_small_skin_xmls(skin_dir)
        ui_updated = patch_python_and_meta(addon_dir, published_version, templates_dir, ui_extra, api_key=api_key)
        tips_updated, new_tips, untr_tips = build_tips_es(addon_dir, tips_es, api_key=api_key)
        py_cnt, xml_cnt, sid_cnt = validate_addon_tree(addon_dir)
        dir_cnt, file_cnt = pack_kodi_zip(addon_dir, output_zip)

        if save_dicts and dict_updated:
            json.dump(labels_es, open(labels_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2, sort_keys=True)
            json.dump(descs_es, open(descs_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2, sort_keys=True)
        if save_dicts and ui_updated:
            json.dump(ui_extra, open(ui_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2, sort_keys=True)
        if save_dicts and tips_updated:
            json.dump(tips_es, open(tips_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2, sort_keys=True)

        return {
            'published_version': published_version,
            'py_files': py_cnt,
            'xml_files': xml_cnt,
            'setting_ids': sid_cnt,
            'small_xml_repls': xml_repls,
            'zip_dirs': dir_cnt,
            'zip_files': file_cnt,
            'new_translated_labels': new_lbls,
            'new_translated_descs': new_descs,
            'untranslated_labels': untr_lbls,
            'untranslated_descs': untr_descs,
            'new_translated_tips': new_tips,
            'untranslated_tips': untr_tips,
            'dicts_updated': bool(dict_updated or ui_updated or tips_updated),
        }


def main():
    ap = argparse.ArgumentParser(description='Patch official Red Light ZIP with ES/EN bilingual UI')
    ap.add_argument('--input-zip', required=True)
    ap.add_argument('--output-zip', required=True)
    ap.add_argument('--version', required=True)
    ap.add_argument('--translations-dir', default=os.path.join(os.path.dirname(__file__), 'translations'))
    ap.add_argument('--templates-dir', default=os.path.join(os.path.dirname(__file__), 'templates'))
    ap.add_argument('--no-save-dicts', action='store_true')
    args = ap.parse_args()

    api_key = os.environ.get('GEMINI_API_KEY', '').strip()
    stats = patch_zip(
        args.input_zip,
        args.output_zip,
        args.version,
        args.translations_dir,
        args.templates_dir,
        api_key=api_key,
        save_dicts=not args.no_save_dicts,
    )
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
