#!/usr/bin/env python3
"""Cross-game HSK 1 (HSK 3.0 Level 1, 300 words) coverage audit + Playwright E2E for the 4 staged builds.

Coverage is read structurally from each deploy candidate (not substring search):
  photo-market      concepts flagged hsk=1 in the Mandarin Snap bundle, each with a pack entry and a real WebP
  mandarin-arcade   W cards referenced by HSK1_IDS + the hsk-rehomes deck
  mandarin-blueprint  window.HSK1_TRACK words (Magnet Rail Desk levels 10-14)
  street-talk       zh-CN lexicon tokens on lines of chapters playable in zh-CN

Then each game is loaded in Chromium desktop (1280x800), Chromium mobile (390x844) and WebKit mobile, an HSK 1
path is played, and any console error, page error, failed or external request fails the run.

Usage: uv run --no-project --with playwright python scripts/verify_hsk1_300.py [--no-e2e]
Set ARCADE_BUILD=/path/to/build.html to test an Arcade build from a worktree.
"""
import base64
import collections
import json
import os
import re
import sys
from pathlib import Path

MANIFEST = (Path.home() / 'Obsidian/AI Company Brain/Plans/Mandarin/hsk1-master-map.json')
BUILDS = {
    'photo-market': (Path.home() / 'dev/photo-market/mandarin/index.html'),
    'mandarin-arcade': Path(os.environ.get('ARCADE_BUILD', Path.home() / 'dev/mandarin-arcade/dist/mandarin-arcade-offline.html')),
    'mandarin-blueprint': (Path.home() / 'dev/magnet-rail-desk/dist/magnet-rail-desk-offline.html'),
    'street-talk': (Path.home() / 'dev/vacation-games/street-talk-mandarin/dist/street-talk-mandarin-offline.html'),
}
EXPECTED = {'photo-market': 59, 'mandarin-arcade': 95, 'mandarin-blueprint': 105, 'street-talk': 41}


# ---------- structural extraction ----------
def photo_market(text):
    data = json.loads(re.search(r'const data = (\{.*?\});\n', text, re.S).group(1))
    files = {k: base64.b64decode(v[1]) for k, v in data.items()}
    concepts = json.loads(files['data/concepts.json'])['concepts']
    entries = json.loads(files['data/packs/zh-CN.json'])['entries']
    deck = None
    for m in re.finditer(r'<script src="data:text/javascript;base64,([^"]+)"></script>', text):
        src = base64.b64decode(m.group(1)).decode()
        if 'let DECK = ' in src:
            deck = json.loads(re.search(r'^  let DECK = (\{.*\});$', src, re.M).group(1))
    rules_hsk = {c[0] for c in deck['concepts'] if len(c) > 3 and c[3] == 1}
    out, problems = set(), []
    for c in concepts:
        if c.get('hsk') != 1:
            continue
        photo = files.get(c['photo'], b'')
        if not (photo[:4] == b'RIFF' and photo[8:12] == b'WEBP'):
            problems.append(f"{c['id']}: photo missing/not WebP")
        if c['id'] not in rules_hsk:
            problems.append(f"{c['id']}: not in rules HSK 1 shift")
        out.add(entries[c['id']]['native'])
    return out, problems


def arcade(text):
    cards = {}
    for m in re.finditer(r"^ ([a-z0-9_]+):\{hz:(['\"])(.*?)\2,py:(['\"])(.*?)\4,en:(['\"])(.*?)\6", text, re.M):
        cards.setdefault(m.group(1), m.group(3))
    ids = json.loads(re.sub(r'([,{])(numbers|calendar|people|adjectives):', r'\1"\2":',
                            re.search(r'const HSK1_IDS=(\{[^;]+\});', text).group(1)))
    rehomes = re.findall(r"'([^']+)'", re.search(r"id:'hsk-rehomes'.*?ids:\[([^]]+)\]", text).group(1))
    referenced = [i for group in ids.values() for i in group] + rehomes
    problems = [f'{i}: card missing' for i in referenced if i not in cards]
    for deck, expr in [('hsk-numbers', r'\.\.\.HSK1_IDS\.numbers,\.\.\.HSK1_IDS\.calendar'),
                       ('hsk-people', r'HSK1_IDS\.people'), ('hsk-opposites', r'HSK1_IDS\.adjectives')]:
        if not re.search(r"id:'" + deck + r"'[^}]*?ids:\[?" + expr, text):
            problems.append(f'deck {deck} not wired to HSK1_IDS')
    return {cards[i] for i in referenced if i in cards}, problems


def blueprint(text):
    track = json.loads(re.search(r'window\.HSK1_TRACK = (\{.*?\});', text, re.S).group(1))
    problems = [] if 'LEVEL_STARTS' in text else ['rules missing LEVEL_STARTS']
    return {w['hanzi'] for w in track['words']}, problems


def street_talk(text):
    raw = re.search(r'window\.__STREET_TALK_DATA__=(\{scenarios:.*?\});\n', text, re.S).group(1)
    raw = re.sub(r'^\{scenarios:', '{"scenarios":', raw).replace(',packs:{', ',"packs":{', 1)
    data = json.loads(re.sub(r"'([a-z]{2,3}-[A-Z]{2})':", r'"\1":', raw))
    pack, scenarios = data['packs']['zh-CN'], data['scenarios']
    active = {c['id'] for c in scenarios['chapters'] if c.get('packLang') in (None, 'zh-CN')}
    out, problems = set(), []
    for scene in scenarios['scenes']:
        if scene['chapterId'] not in active:
            continue
        for st in scene['turns']:
            turn = pack['turns'][st['id']]
            for side in ('partnerLine', 'targetLine'):
                line, cursor = turn[side], 0
                for tok in line.get('tokens') or []:
                    word = pack['lexicon'][tok]['native']
                    index = line['native'].find(word, cursor)
                    if index < 0:
                        problems.append(f"{st['id']}.{side}: token {tok} ({word}) not in order")
                        continue
                    cursor = index + len(word)
                    out.add(word)
    if pack['lexicon']['dian']['native'] != '点':
        problems.append('lexicon dian is not 点 (o\'clock regression)')
    if len(data['packs']) != 13:
        problems.append(f"{len(data['packs'])} language packs bundled, expected 13")
    return out, problems


EXTRACT = {'photo-market': photo_market, 'mandarin-arcade': arcade, 'mandarin-blueprint': blueprint,
           'street-talk': street_talk}


def coverage():
    manifest = json.loads(MANIFEST.read_text())
    words = manifest['words']
    natives = [w['native'] for w in words]
    assert len(words) == manifest['total_words'] == 300, len(words)
    assert len(set(natives)) == 300, [n for n, c in collections.Counter(natives).items() if c > 1]
    assigned = collections.defaultdict(set)
    for w in words:
        assigned[w['primary_game']].add(w['native'])
    ok = True
    covered_any = set()
    print(f'Manifest {manifest["version"]} ({manifest["updated_at"]}): {len(words)} words, 300 unique')
    print(f'{"game":20} {"assigned":>8} {"covered":>8} {"missing":>8}  build')
    for game, path in BUILDS.items():
        found, problems = EXTRACT[game](path.read_text(encoding='utf-8'))
        mine = assigned[game]
        missing = sorted(mine - found)
        covered_any |= found & set(natives)
        ok &= len(mine) == EXPECTED[game] and not missing and not problems
        print(f'{game:20} {len(mine):>8} {len(mine & found):>8} {len(missing):>8}  {path}')
        for item in missing + problems:
            print(f'    ! {item}')
    primary_total = sum(len(assigned[g] & EXTRACT[g](BUILDS[g].read_text(encoding="utf-8"))[0]) for g in BUILDS)
    orphans = sorted(set(natives) - covered_any)
    print(f'TOTAL primary coverage: {primary_total}/300 · orphans (taught nowhere): {len(orphans)} {orphans[:10]}')
    ok &= primary_total == 300 and not orphans
    return ok


# ---------- Playwright E2E ----------
def e2e():
    from playwright.sync_api import sync_playwright

    def watch(page):
        errors = []
        page.on('console', lambda m: errors.append('console: ' + m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: errors.append('page: ' + str(e)))
        page.on('requestfailed', lambda r: errors.append('failed: ' + r.url[:100]))
        page.on('request', lambda r: errors.append('external: ' + r.url[:100])
                if not r.url.startswith(('file:', 'data:', 'blob:')) else None)
        return errors

    def broken_images(page):
        return page.evaluate("[...document.images].filter(i=>i.getClientRects().length&&(!i.complete||!i.naturalWidth)).length")

    def photo_market_path(page):
        page.goto(BUILDS['photo-market'].as_uri())
        page.wait_for_selector('#shiftRow button[data-shift=hsk1]:visible, #shiftPicker:visible')
        if page.locator('#shiftRow button[data-shift=hsk1]').is_visible():
            page.locator('#shiftRow button[data-shift=hsk1]').click()
        else:  # phones get a <select> instead of the shift buttons
            label = page.locator('#shiftPicker option').filter(has_text='HSK 1').first.inner_text()
            page.locator('#shiftPicker').select_option(label=label)
        page.locator('#startBtn').click()
        page.wait_for_function("window.__GA__ && window.__GA__.state().shift === 'hsk1' && window.__GA__.state().order")
        assert len(page.evaluate('window.__GA__.state().pool')) == 59
        served = set()
        for _ in range(12):
            state = page.evaluate('window.__GA__.state()')
            if page.evaluate('window.__GA__.status()') != 'playing':
                break
            order = state['order']
            served.add(order['target'])
            page.locator(f'[data-ga-action="slot-{order["cards"].index(order["target"])}"]').click()
            page.wait_for_function('s => window.__GA__.state().served > s', arg=state['served'], timeout=10000)
        assert len(served) >= 10 and broken_images(page) == 0
        return f'HSK 1 shift (59-card pool), {len(served)} orders served'

    def arcade_path(page):
        page.goto(BUILDS['mandarin-arcade'].as_uri())
        page.locator('[data-act=open][data-v=dojo]').click()
        page.locator('[data-act=dmode][data-v=hskCalendar]').click()
        answer = page.locator('.dojo-guide .hz').inner_text()
        opt = page.locator('[data-act=dans]').evaluate_all(
            '(n, a) => n.find(x => x.querySelector(".hz")?.textContent.trim() === a)?.dataset.v', answer)
        page.locator(f'[data-act=dans][data-v="{opt}"]').click()
        assert page.locator('[data-act=dnext]').count() == 1
        page.locator('[data-act=hub]').first.click()
        page.locator('[data-act=open][data-v=album]').click()
        for deck, n in [('hsk-numbers', 41), ('hsk-people', 20), ('hsk-opposites', 16), ('hsk-rehomes', 18)]:
            page.locator(f'[data-act=adeck][data-v={deck}]').click()
            assert f'({n} cards)' in page.locator('.deck-meta').inner_text(), deck
        page.locator('[data-act=aans]:not([disabled])').first.click()
        assert broken_images(page) == 0
        return 'Dojo calendar answered; 4 HSK decks (41/20/16/18) open'

    def blueprint_path(page):
        page.goto(BUILDS['mandarin-blueprint'].as_uri())
        page.wait_for_function('window.__GA_READY__ === true')
        page.locator('#hsk-open').click()
        assert page.locator('#level-grid-hsk .level-card').count() == 5
        page.locator('#level-grid-hsk .level-card[data-level="13"]').click()
        page.wait_for_function("document.documentElement.dataset.gaState === 'playing'")
        state = page.evaluate('window.__GA__.env.api.state()')
        assert state['waveIndex'] == 84 and state['quota'] == 30
        for tile_id in state['commuters'][0]['match']:
            rack = page.evaluate('window.__GA__.env.api.state().rack')
            page.locator(f'[data-ga-action="tile-{next(i for i, t in enumerate(rack) if t["id"] == tile_id)}"]').click()
        page.locator('[data-ga-action="dispatch"]').click()
        assert page.evaluate('window.__GA__.env.api.state().cleared') == 1
        return 'HSK 1 Track button -> level 14 (verbs & modals) first sentence dispatched'

    def street_talk_path(page):
        page.goto(BUILDS['street-talk'].as_uri())
        page.locator('#chapterGrid [data-chapter-id]').first.wait_for()
        assert page.locator('#chapterGrid [data-chapter-id]').count() == 10
        played = []
        for chapter in ['ch9_hsk1_school_work', 'ch10_hsk1_daily_talk', 'ch5_time']:
            page.locator(f'[data-chapter-id="{chapter}"]').click()
            page.locator('#startBtn').click()
            page.wait_for_function('c => window.__GA__?.state()?.chapterId === c', arg=chapter)
            for _ in range(3):
                cur = page.evaluate('__GA__.state()')['current']
                if cur['mode'] == 'chunk_build':
                    for chunk in cur['expectedChunks']:
                        bank = page.evaluate('__GA__.state()')['current']['bank']
                        page.locator(f'[data-ga-action="tile-{next(i for i, b in enumerate(bank) if b["chunkId"] == chunk)}"]').click()
                    page.locator('[data-ga-action="submit"]').click()
                else:
                    page.locator(f'[data-ga-action="choice-{next(i for i, o in enumerate(cur["options"]) if o["correct"])}"]').click()
                page.wait_for_function("__GA__.state().subphase === 'feedback'")
                if chapter == 'ch5_time':
                    assert page.locator('[data-word="dian_shop"]').count() == 0, '店 token leaked into Chapter 5'
                page.locator('[data-ga-action="next"]').click()
            played.append(chapter)
            page.reload()
            page.locator('#chapterGrid [data-chapter-id]').first.wait_for()
        assert broken_images(page) == 0
        return 'ch9 + ch10 HSK scenes and ch5 time scene played (3 turns each)'

    paths = {'photo-market': photo_market_path, 'mandarin-arcade': arcade_path,
             'mandarin-blueprint': blueprint_path, 'street-talk': street_talk_path}
    results, ok = [], True
    with sync_playwright() as p:
        devices = [('chromium desktop 1280x800', p.chromium, dict(viewport={'width': 1280, 'height': 800})),
                   ('chromium mobile 390x844', p.chromium, dict(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, device_scale_factor=3)),
                   ('webkit mobile 390x844', p.webkit, dict(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, device_scale_factor=3))]
        for label, engine, opts in devices:
            browser = engine.launch(headless=True)
            for game, path in paths.items():
                context = browser.new_context(**opts)
                page = context.new_page()
                errors = watch(page)
                try:
                    detail = path(page)
                    page.wait_for_timeout(300)
                    status = 'PASS' if not errors else 'FAIL'
                except Exception as exc:  # noqa: BLE001 - report every game/device
                    detail, status = f'{type(exc).__name__}: {str(exc)[:160]}', 'FAIL'
                ok &= status == 'PASS'
                results.append((label, game, status, len(errors), detail))
                print(f'{status} {label:26} {game:20} errors={len(errors)}  {detail}')
                for e in errors[:5]:
                    print(f'      {e}')
                context.close()
            browser.close()
    print(f'E2E: {sum(r[2] == "PASS" for r in results)}/{len(results)} game x device runs passed, '
          f'{sum(r[3] for r in results)} console/page/network errors')
    return ok


if __name__ == '__main__':
    passed = coverage()
    if '--no-e2e' not in sys.argv:
        passed = e2e() and passed
    print('RESULT:', 'PASS' if passed else 'FAIL')
    sys.exit(0 if passed else 1)
