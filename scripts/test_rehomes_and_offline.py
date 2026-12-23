#!/usr/bin/env python3
"""Regression smoke for rehomed HSK cards and disposed Dojo audio."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
HTML = ROOT / 'dist/mandarin-arcade-offline.html'
MANIFEST = Path('/Users/lucy/Obsidian/AI Company Brain/Plans/Mandarin/hsk1-master-map.json')
rows = [w for w in json.loads(MANIFEST.read_text())['words'] if w['sub_group'] == 'arcade_photo_rehomes']
assert len(rows) == 18
assert 'href="manifest.webmanifest"' not in HTML.read_text()
new = ['穿', '大学', '开', '看病', '晚饭', '早饭', '读书', '公司', '汉字']
assert set(new).issubset({w['native'] for w in rows})

with sync_playwright() as p:
    for name, engine, viewport in [('chromium', p.chromium, {'width': 1280, 'height': 800}),
                                    ('webkit', p.webkit, {'width': 390, 'height': 844})]:
        browser = engine.launch(headless=True)
        page = browser.new_page(viewport=viewport)
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
        page.on('requestfailed', lambda r: errors.append(r.url))
        page.goto(HTML.as_uri())
        page.locator('[data-act=open][data-v=dojo]').click()
        page.locator('[data-act=dmode][data-v=hskNumbers]').click()
        page.locator('[data-act=hub]').first.click()
        page.wait_for_timeout(400)
        page.locator('[data-act=open][data-v=dojo]').click()
        page.locator('[data-act=dmode][data-v=hskCalendar]').click()
        answer = page.locator('.dojo-guide .hz').inner_text()
        option = page.locator('[data-act=dans]').evaluate_all('(nodes, answer) => nodes.find(n => n.querySelector(".hz")?.textContent.trim() === answer)?.dataset.v', answer)
        page.locator(f'[data-act=dans][data-v="{option}"]').click()
        page.locator('[data-act=dnext]').click()
        page.locator('[data-act=hub]').first.click()
        page.wait_for_timeout(350)
        page.locator('[data-act=open][data-v=album]').click()
        ids = ['hsk_chuan_7a7f', 'hsk_daxue_59275b66', 'hsk_kai_5f00',
               'hsk_kanbing_770b75c5', 'hsk_wanfan_665a996d', 'hsk_zaofan_65e9996d',
               'hsk_dushu_8bfb4e66', 'hsk_gongsi_516c53f8', 'hsk_hanzi_6c495b57']
        for i, (term, card_id) in enumerate(zip(new, ids)):
            fraction = (i + .25) / 18
            page.evaluate('fraction => {let call = 0; Math.random = () => ++call === 1 ? 0 : call === 2 ? fraction : .5}', fraction)
            page.locator('[data-act=adeck][data-v=hsk-rehomes]').click()
            assert page.locator('.photo .type-art strong').inner_text() == term, (name, term)
            page.locator(f'[data-act=aans][data-v={card_id}]').click()
            assert page.locator('[data-act=anext]').count() == 1, (name, term)
            page.evaluate('Math.random = () => .4')
        page.wait_for_timeout(400)
        assert not errors, (name, errors)
        assert not page.evaluate('[...document.images].some(i=>i.getClientRects().length && (!i.complete || !i.naturalWidth))')
        print(f'{name}: nine rehomes played, Dojo navigation audio safe, no resource/page errors')
        browser.close()
