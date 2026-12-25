#!/usr/bin/env python3
"""Data checks and phone play-through for pattern-reflex.html.

Usage: uv run --no-project --with playwright python scripts/test_pattern_reflex.py [shots_dir] [--data-only]
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import pattern_reflex as src

ROOT = src.ROOT
PAGE = src.PAGE
URL = PAGE.as_uri()
KEY = 'mandarin-pattern-reflex-v1'
NOTE = (Path.home() / 'Obsidian/AI Company Brain/Plans/Mandarin/Grammar Reflex Drills (18 Chapters).md')
ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
SHOTS = Path(ARGS[0]) if ARGS else None
DATA = src.build()
ITEMS = {it['id']: it for c in DATA for it in c['items']}
HAN = re.compile(r'[\u4e00-\u9fff]')


def norm(s):
    return re.sub(r'[\s.,?!，。？！/…]', '', s).lower()


def check_data():
    assert [c['n'] for c in DATA] == list(range(1, 19)), 'chapters 1-18'
    assert all(c['title'] and c['core'] and len(c['items']) == 6 for c in DATA)
    assert len(ITEMS) == 108
    for i, it in ITEMS.items():
        assert it['ask'] and it['rule'], i
        rows = [it['base'], it['ans'], *it['wrong'], *it['also']]
        for row in rows:
            zh, py = row[0], row[1]
            assert HAN.search(zh), (i, 'characters', row)
            assert py and not HAN.search(py) and re.search(r'[a-z]', py, re.I), (i, 'pinyin', row)
        assert it['base'][2] and it['ans'][2], (i, 'English')
        assert len(it['wrong']) == 2 and all(w[2] for w in it['wrong']), (i, 'two wrong options with reasons')
        opts = [norm(it['ans'][0])] + [norm(w[0]) for w in it['wrong']]
        assert len(set(opts)) == 3, (i, 'options must be unique')
        accepted = {opts[0]} | {norm(a[0]) for a in it['also']}
        assert not accepted & set(opts[1:]), (i, 'a wrong option is listed as accepted')

    # base, target, pinyin and English must match the source note exactly (spacing and punctuation aside)
    seen = set()
    for line in NOTE.read_text().splitlines():
        m = re.match(r'\| (\d+\.\d+) \| (.*?) \| .*? \| (.*?) \| .*? \|$', line)
        if not m:
            continue
        i, base, target = m.groups()
        b = re.match(r'(.+?) \*(.+?)\*', base)
        t = re.match(r'\*\*(.+?)\*\* \*(.+?)\*: (.*)', target)
        it = ITEMS[i]
        assert [norm(b[1]), norm(b[2])] == [norm(x) for x in it['base'][:2]], (i, 'base differs from note')
        assert [norm(t[1]), norm(t[2])] == [norm(x) for x in it['ans'][:2]], (i, 'target differs from note')
        assert t[3].rstrip('.!?') == it['ans'][2].rstrip('.!?'), (i, 'English differs from note')
        seen.add(i)
    assert seen == set(ITEMS), 'every source drill is in the game'

    subprocess.run([sys.executable, str(ROOT / 'scripts/pattern_reflex.py'), '--check'], check=True, capture_output=True)
    html = PAGE.read_text()
    assert not re.search(r'https?://|\bfetch\(|XMLHttpRequest|WebSocket|sendBeacon|<script[^>]+src=|<link[^>]+href="(?!data:)', html)
    assert "default-src 'none'" in html
    print('data: 18 chapters, 108 drills, match the source note, unique options, page up to date, no external references')


VOICE = """window.__said=[];
Object.defineProperty(window,'speechSynthesis',{value:{getVoices:()=>[{lang:'zh-CN',name:'Test'}],speak:u=>__said.push(u.text),cancel(){}}});
window.SpeechSynthesisUtterance=function(t){this.text=t};"""
NO_VOICE = "Object.defineProperty(window,'speechSynthesis',{value:{getVoices:()=>[],speak(){},cancel(){}}});"
CLIP = "window.__clip=null;Object.defineProperty(navigator,'clipboard',{value:{writeText:async t=>{window.__clip=t}}});"
BROKEN = """for(const m of ['getItem','setItem','removeItem'])Storage.prototype[m]=()=>{throw new DOMException('blocked','SecurityError')};"""
OTHER_KEYS = {'nme-progress': '{"stars":[3,2,1]}', 'nme-opts': '{"hz":true}', 'mz-weights': '{"liu":9}'}


def fits(page, label):
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'), f'{label}: sideways scroll'
    bad = page.evaluate("""[...document.querySelectorAll('button,select,summary,textarea,.cue,.answer')].filter(e=>e.offsetParent)
        .map(e=>[e.textContent.slice(0,30),e.getBoundingClientRect()]).filter(([t,r])=>r.left<0||r.right>innerWidth+.5).map(x=>x[0])""")
    assert not bad, (label, 'off screen', bad)
    small = page.evaluate("""[...document.querySelectorAll('button,select,summary')].filter(e=>e.offsetParent)
        .filter(e=>e.getBoundingClientRect().height<43.5).map(e=>e.textContent)""")
    assert not small, (label, 'small touch targets', small)


def shot(page, name):
    if SHOTS:
        page.screenshot(path=SHOTS / f'{name}.png', full_page=True)


def play_round(page, label, mode, voice, miss_at=None, reveal_at=None, say_first=True, shots=False):
    """Play one round from the menu. Returns the ids missed."""
    page.locator(f'[data-act=start][data-v={mode}]').click()
    total = int(re.search(r'1/(\d+)', page.locator('#progress').inner_text())[1])
    missed = []
    for n in range(total):
        it = ITEMS[page.evaluate('R.queue[R.i].id')]
        cue = page.locator('.cue')
        if mode == 'listen' and voice:
            assert page.evaluate('__said.at(-1)') == it['base'][0].replace(' / ', '，'), (label, it['id'], 'spoken base')
            assert it['base'][0] not in cue.inner_text() and it['base'][1] not in cue.inner_text(), (label, 'base hidden')
            before = page.evaluate('__said.length')
            page.locator('[data-act=play]').click()
            assert page.evaluate('__said.length') == before + 1
        else:
            assert it['base'][1] in cue.inner_text(), (label, it['id'], 'base pinyin shown')
        if mode == 'listen' and not voice:
            assert 'No Chinese voice' in page.locator('main').inner_text()
        assert not page.locator('.answer').count()
        if say_first:
            assert not page.locator('[data-act=pick]').count(), 'choices hidden until asked'
        fits(page, f'{label} {it["id"]} question')
        if shots and n == 0:
            shot(page, f'{label}-{mode}-1-question')
        if reveal_at == n:
            page.locator('[data-act=reveal]').click()
            missed.append(it['id'])
        else:
            if say_first:
                page.locator('[data-act=open]').click()
            opts = page.locator('[data-act=pick]')
            assert opts.count() == 3
            zh = opts.locator('.hz').all_text_contents()
            assert sorted(zh) == sorted([it['ans'][0]] + [w[0] for w in it['wrong']]), (label, it['id'], zh)
            right = zh.index(it['ans'][0])
            if miss_at == n:
                wrong = (right + 1) % 3
                opts.nth(wrong).click()
                why = next(w[2] for w in it['wrong'] if w[0] == zh[wrong])
                assert why in page.locator('.why').inner_text()
                assert not page.locator('.answer').count()
                missed.append(it['id'])
                fits(page, f'{label} wrong')
                if shots:
                    shot(page, f'{label}-{mode}-2-wrong')
            opts.nth(right).click()
        answer = page.locator('.answer').inner_text()
        assert it['ans'][1] in answer and it['rule'] in answer and it['ans'][2] in answer, (label, it['id'])
        if voice:
            assert page.evaluate('__said.at(-1)') == it['ans'][0].replace(' / ', '，')
        fits(page, f'{label} {it["id"]} answer')
        if shots and n == 0:
            shot(page, f'{label}-{mode}-3-answer')
        page.locator('[data-act=next]').click()
    assert f'{total - len(missed)}/{total} first try' in page.locator('#summary').inner_text(), label
    fits(page, f'{label} summary')
    if shots:
        shot(page, f'{label}-{mode}-4-summary')
    return missed


def watch(page):
    problems = []
    page.on('console', lambda m: problems.append(m.text) if m.type in ('error', 'warning') else None)
    page.on('pageerror', lambda e: problems.append(str(e)))
    page.on('request', lambda r: problems.append('request ' + r.url[:100]) if r.url != URL and not r.url.startswith(('data:', 'blob:')) else None)
    page.on('requestfailed', lambda r: problems.append('failed ' + r.url[:100]))
    return problems


def browser_run(p, engine, voice):
    label = f'{engine}-{"voice" if voice else "novoice"}'
    browser = getattr(p, engine).launch()
    opts = dict(p.devices['iPhone 13']) if engine == 'webkit' else {'viewport': {'width': 390, 'height': 844}, 'has_touch': True}
    opts.pop('default_browser_type', None)
    context = browser.new_context(accept_downloads=True, **opts)
    context.add_init_script((VOICE if voice else NO_VOICE) + CLIP)
    page = context.new_page()
    problems = watch(page)
    page.goto(URL)
    assert page.viewport_size['width'] == 390
    page.evaluate('o=>{for(const [k,v] of Object.entries(o))localStorage.setItem(k,v)}', OTHER_KEYS)
    page.reload()
    if not voice:
        page.get_by_text('No Chinese voice on this device').wait_for()
    fits(page, label)
    assert page.locator('#scope option').count() == 19
    shot(page, f'{label}-0-menu')

    read_missed = play_round(page, label, 'read', voice, miss_at=2, shots=True)
    page.locator('#summary [data-act=home]').click()
    listen_missed = play_round(page, label, 'listen', voice, miss_at=1, reveal_at=3, shots=True)
    page.locator('#summary [data-act=home]').click()

    page.reload()
    stored = json.loads(page.evaluate(f"localStorage.getItem('{KEY}')"))['miss']
    missed = set(read_missed + listen_missed)
    assert set(stored) == missed and len(missed) >= 2, (label, stored, missed)
    home = page.locator('main').inner_text()
    assert f'Missed drills ({len(missed)})' in home
    assert all(ITEMS[i]['ans'][1] in home for i in missed)

    page.locator('[data-act=export]').click()
    md = page.locator('#md').input_value()
    assert '| Item / Pair | Error / Hesitation Pattern | First Logged | Last Seen | Coaching Fix / Hook | Status |' in md
    rows = [r for r in md.splitlines() if r.startswith('| **')]
    assert len(rows) == len(missed) and all(len(re.findall(r'(?<!\\)\|', r)) == 7 for r in rows), md
    page.locator('[data-act=copy]').click()
    page.locator('#note').get_by_text('Copied').wait_for()
    assert page.evaluate('__clip') == md and 'Copied' in page.locator('#note').inner_text()
    with page.expect_download() as info:
        page.locator('[data-act=download]').click()
    assert re.fullmatch(r'pattern-reflex-misses-\d{4}-\d\d-\d\d\.md', info.value.suggested_filename)
    assert Path(info.value.path()).read_text() == md
    fits(page, f'{label} export')
    shot(page, f'{label}-5-export')

    # missed-only rounds: two clean passes clear the list
    for attempt in range(2):
        page.locator('#scope').select_option('missed')
        assert not play_round(page, label, 'read', voice)
        page.locator('#summary [data-act=home]').click()
    assert 'Nothing missed yet' in page.locator('main').inner_text()

    # one chapter, choices shown at once, hanzi hidden: 的/地/得 choices must stay readable
    page.locator('[data-act=sayfirst]').click()
    page.locator('[data-act=hz]').click()
    page.locator('#scope').select_option('9')
    page.locator('[data-act=start][data-v=read]').click()
    for n in range(6):
        it = ITEMS[page.evaluate('R.queue[R.i].id')]
        assert it['id'].startswith('9.')
        same = len({it['ans'][1], *[w[1] for w in it['wrong']]}) < 3
        assert page.locator('[data-act=pick] .hz').first.is_visible() == same, (label, it['id'], same)
        fits(page, f'{label} ch9')
        zh = page.locator('[data-act=pick] .hz').all_text_contents()
        page.locator('[data-act=pick]').nth(zh.index(it['ans'][0])).click()
        page.locator('[data-act=next]').click()
    assert {k: page.evaluate('k=>localStorage.getItem(k)', k) for k in OTHER_KEYS} == OTHER_KEYS, 'other games untouched'
    page.wait_for_timeout(1700)
    assert not problems, (label, problems)
    browser.close()
    print(f'{label}: reading + listening rounds, miss remembered after reload, copy + download export, missed-only clear, 390px fit, 0 console errors, 0 network requests')


def every_drill(p):
    """Render all 108 drills in both states at 390px."""
    browser = p.webkit.launch()
    page = browser.new_page(viewport={'width': 390, 'height': 664})
    page.add_init_script(VOICE)
    problems = watch(page)
    page.goto(URL)
    page.evaluate("DB.sayFirst=false;R={mode:'read',scope:'all',queue:ITEMS,i:0,score:0,times:[],missed:[]};SCREEN='drill'")
    for n, i in enumerate(ITEMS):
        page.evaluate('n=>{R.i=n;card()}', n)
        fits(page, i)
        page.evaluate('R.c.opts.map((o,k)=>[o,k]).sort((a,b)=>a[0].right-b[0].right).forEach(([o,k])=>pick(k))')
        assert ITEMS[i]['ans'][1] in page.locator('.answer').inner_text()
        fits(page, i + ' answered')
    assert not problems, problems
    browser.close()
    print('all 108 drills render and answer at 390px, 0 errors')


def storage_failures(p):
    for label, script in [('storage throws', BROKEN), ('corrupt save', f"localStorage.setItem('{KEY}','{{oops')"),
                          ('odd save', f"localStorage.setItem('{KEY}',JSON.stringify({{miss:{{'99.9':1,'1.1':null}},scope:7}}))")]:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={'width': 390, 'height': 844})
        context.add_init_script(VOICE + CLIP + script)
        page = context.new_page()
        problems = watch(page)
        page.goto(URL)
        missed = play_round(page, label, 'read', True, miss_at=0)
        assert page.locator('#storage').count() == (1 if script == BROKEN else 0)
        page.locator('[data-act=export]').click()
        assert ITEMS[missed[0]]['ans'][0] in page.locator('#md').input_value()
        assert not problems, (label, problems)
        browser.close()
        print(f'{label}: a full round and export still work')


if __name__ == '__main__':
    check_data()
    if '--data-only' not in sys.argv:
        from playwright.sync_api import sync_playwright
        if SHOTS:
            SHOTS.mkdir(parents=True, exist_ok=True)
        with sync_playwright() as p:
            for engine in ('webkit', 'chromium'):
                for voice in (True, False):
                    browser_run(p, engine, voice)
            every_drill(p)
            storage_failures(p)
