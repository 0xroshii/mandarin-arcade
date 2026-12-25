#!/usr/bin/env python3
"""Play the HSK 1 Sentences deck in the offline build: three screens, with and without a Chinese voice.

Usage: python3 scripts/build_offline.py && uv run --no-project --with playwright python scripts/test_hsk1_sentences.py [shots_dir]
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from playwright.sync_api import sync_playwright

import hsk1_sentences as src

URL = (src.ROOT / 'dist/mandarin-arcade-offline.html').as_uri()
SHOTS = Path(sys.argv[1]) if len(sys.argv) > 1 else None
ROWS = [r for _, s in src.build() for r in s]
BY_EN, BY_ZH = {r[2]: r for r in ROWS}, {r[0]: r for r in ROWS}
VOICE = """window.__said=[];
Object.defineProperty(window,'speechSynthesis',{value:{getVoices:()=>[{lang:'zh-CN',name:'Test',localService:true}],speak:u=>__said.push(u.text),cancel(){},addEventListener(){},speaking:false}});
window.SpeechSynthesisUtterance=function(t){this.text=t};"""
NO_VOICE = "Object.defineProperty(window,'speechSynthesis',{value:{getVoices:()=>[],speak(){},cancel(){},addEventListener(){}}});"


def play(engine, size, voice, english):
    label = f"{engine} {size[0]}px {'voice' if voice else 'no voice'} {'English on' if english else 'English off'}"
    with sync_playwright() as p:
        browser = getattr(p, engine).launch()
        page = browser.new_page(viewport={'width': size[0], 'height': size[1]})
        errors = []
        page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('request', lambda r: errors.append('request ' + r.url[:90]) if r.url.startswith('http') else None)
        page.add_init_script(VOICE if voice else NO_VOICE)
        page.goto(URL)
        if not english:
            page.evaluate("localStorage.setItem('nme-opts',JSON.stringify({hz:true,eng:false}))")
            page.reload()
        page.locator('[data-act=open][data-v=album]').click()
        page.locator('[data-act=adeck][data-v=hsk-sentences]').click()
        assert '(72 cards)' in page.locator('.deck-meta').inner_text()
        kinds, first_try = {'read': 0, 'hear': 0}, 0
        for i in range(10):
            hear = page.locator('.ear').count() == 1
            kinds['hear' if hear else 'read'] += 1
            if hear:
                page.wait_for_timeout(350)
                right = BY_ZH[page.evaluate('__said.at(-1)')]
            else:
                right = BY_EN[page.locator('.hsk-cue strong').inner_text()]
            opts = page.locator('[data-act=aans]')
            assert opts.count() == 3, label
            shown = right[2] if hear and english else right[0]
            texts = opts.all_inner_texts()
            good = [n for n, t in enumerate(texts) if shown in t.split('\n')]
            assert len(good) == 1, (label, shown, texts)
            assert not page.locator('.answer').count() and not page.locator('.opts .right').count()
            boxes = [b.bounding_box() for b in opts.all()]
            assert all(b['height'] >= 44 and b['x'] >= 0 and b['x'] + b['width'] <= size[0] for b in boxes), (label, boxes)
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'), f'{label}: sideways scroll'
            page.evaluate('scrollTo(0,0)')
            assert opts.last.evaluate('e=>e.getBoundingClientRect().bottom<=innerHeight'), f'{label}: choices start below the fold'
            if SHOTS and english and i < 2:
                page.screenshot(path=SHOTS / f"{engine}-{size[0]}-{'voice' if voice else 'novoice'}-{i}.png")
            if i == 4:  # one miss, then the right answer: no point, no mastery
                opts.nth((good[0] + 1) % 3).click()
                assert page.locator('.opts .wrong').count() == 1 and page.locator('[data-act=anext]').count() == 0
                opts.nth(good[0]).click()
            else:
                opts.nth(good[0]).click()
                first_try += 1
            assert page.locator('.opts .right').count() == 1 and right[0] in page.locator('.opts .right').inner_text()
            if voice:
                assert page.evaluate('__said.at(-1)') == right[0], label
            assert f'{first_try}/72' in page.locator('.deck-meta').inner_text(), label
            page.locator('[data-act=anext]').click()
        assert '9/10' in page.locator('#ovc').inner_text()
        page.locator('[data-act=aagain]').click()
        assert '(72 cards)' in page.locator('.deck-meta').inner_text()
        expect = {'read': 10, 'hear': 0} if not voice else ({'read': 5, 'hear': 5} if english else {'read': 0, 'hear': 10})
        assert kinds == expect, (label, kinds)
        assert not errors, (label, errors)
        browser.close()
    return f'{label}: 10 cards, {kinds}, 0 errors'


if __name__ == '__main__':
    runs = [('chromium', (1280, 800), True, True), ('chromium', (390, 844), True, True), ('webkit', (390, 844), True, True),
            ('webkit', (390, 844), True, False), ('webkit', (390, 844), False, True), ('chromium', (390, 844), False, False)]
    with ThreadPoolExecutor(3) as pool:
        for line in pool.map(lambda r: play(*r), runs):
            print(line)
