#!/usr/bin/env python3
"""Smoke staged Mandarin Arcade on desktop and mobile."""
import json
import re
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
URL = (ROOT / 'dist/mandarin-arcade-offline.html').as_uri()
words = [w for w in json.loads(Path('/Users/lucy/Obsidian/AI Company Brain/Plans/Mandarin/hsk1-master-map.json').read_text())['words'] if w['primary_game'] == 'mandarin-arcade']
assert len(words) == 95
original = [w for w in words if w['sub_group'] != 'arcade_photo_rehomes']
assert len(original) == 77
groups = {'numbers': 'arcade_numbers_money_time', 'calendar': 'arcade_calendar',
          'people': 'arcade_people_roles', 'adjectives': 'arcade_opposites_adjectives'}
for path in [ROOT / 'index.html', ROOT / 'dist/mandarin-arcade-offline.html']:
    text = path.read_text()
    assert not re.search(r'<link rel="manifest"', text) if path.name == 'mandarin-arcade-offline.html' else True
    entries = {native: key for key, native in re.findall(r'^\s*([a-z0-9_]+):\{hz:[\'\"]([^\'\"]+)[\'\"]', text, re.M)}
    rehomes = [w for w in words if w['sub_group'] == 'arcade_photo_rehomes']
    assert len(rehomes) == 18
    deck = re.search(r"id:'hsk-rehomes'.*?ids:\[([^]]+)\]", text)
    assert deck
    ids_rehomed = set(re.findall(r"'([^']+)'", deck.group(1)))
    assert {entries[w['native']] for w in rehomes} == ids_rehomed
    assigned = re.search(r'const HSK1_IDS=(\{[^;]+\});', text)
    assert assigned, path
    ids = json.loads(re.sub(r'([,{])(numbers|calendar|people|adjectives):', r'\1"\2":', assigned.group(1)))
    assert len({id for group in ids.values() for id in group}) == 77, path
    for group, sub_group in groups.items():
        expected = {entries.get(w['native']) for w in words if w['sub_group'] == sub_group}
        assert None not in expected and set(ids[group]) == expected, (path, group, expected - set(ids[group]))
    for deck, group in [('hsk-people', 'people'), ('hsk-opposites', 'adjectives')]:
        assert re.search(r"id:'" + deck + r"'.*?ids:HSK1_IDS\." + group, text), (path, deck)
    assert "ids:[...HSK1_IDS.numbers,...HSK1_IDS.calendar]" in text, path

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    for name, viewport in [('desktop', {'width': 1280, 'height': 800}), ('mobile', {'width': 390, 'height': 844})]:
        page = browser.new_page(viewport=viewport)
        errors = []
        page.on('console', lambda m: errors.append('console: ' + m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: errors.append('page: ' + str(e)))
        page.on('requestfailed', lambda r: errors.append('request: ' + r.url))
        page.on('response', lambda r: errors.append('http: ' + str(r.status) + ' ' + r.url) if r.status >= 400 else None)
        page.goto(URL, wait_until='load')
        assert page.locator('[data-act=open]').count() == 4
        for game in ['market', 'pets']:
            page.locator(f'[data-act=open][data-v={game}]').click()
            assert page.locator('main').count() == 1, (name, game)
            assert not page.evaluate('[...document.images].some(x=>!x.complete||!x.naturalWidth)'), (name, game)
            page.locator('[data-act=hub]').first.click()
        page.locator('[data-act=open][data-v=dojo]').click()
        for mode in ['hskNumbers', 'hskPrices', 'hskClock', 'hskCalendar']:
            page.locator(f'[data-act=dmode][data-v={mode}]').click()
            assert page.locator('.dojo-guide .shown').count() == 1
            assert page.locator('.dojo-guide .shown [class^=tone-]').count() >= 1
            assert page.locator('.dojo-guide > div:last-child').inner_text().strip()
            page.locator('[data-act=dplay]').click()
            answer = page.locator('.dojo-guide .hz').inner_text()
            option_ids = page.locator('[data-act=dans]').evaluate_all('(nodes, answer) => nodes.filter(n => n.querySelector(".hz")?.textContent.trim() === answer).map(n => n.dataset.v)', answer)
            assert len(option_ids) == 1, (mode, answer, option_ids)
            page.locator(f'[data-act=dans][data-v="{option_ids[0]}"]').click()
            assert page.locator('[data-act=dnext]').count() == 1
            page.locator('[data-act=hub]').first.click()
            page.locator('[data-act=open][data-v=dojo]').click()
        page.locator('[data-act=hub]').first.click()
        page.locator('[data-act=open][data-v=album]').click()
        for group, deck, count in [('people', 'hsk-people', 20), ('adjectives', 'hsk-opposites', 16), ('numbers', 'hsk-numbers', 41)]:
            page.locator(f'[data-act=adeck][data-v={deck}]').click()
            assert f'({count} cards)' in page.locator('.deck-meta').inner_text()
            page.locator('details.box summary').click()
            terms = [w['native'] for w in words if w['sub_group'] in (
                ['arcade_numbers_money_time', 'arcade_calendar'] if group == 'numbers' else [groups[group]])]
            for term in terms:
                page.locator('.notebook-search').fill(term)
                assert page.locator('.notebook-list button:not([hidden])').count() >= 1, (name, term)
                assert page.locator('.notebook-list button:not([hidden])').filter(has=page.locator('.hz', has_text=term)).count() >= 1, (name, term)
            page.locator('.notebook-list button:not([hidden])').first.click()
            page.locator('details.box summary').click()
            choices = page.locator('[data-act=aans]')
            assert choices.count() >= 2
            for _ in range(2):
                if page.locator('[data-act=anext]').count():
                    break
                page.locator('[data-act=aans]:not([disabled])').first.click()
            assert page.locator('[data-act=anext]').count() == 1, (name, deck)
            page.locator('[data-act=ahear]').first.click()
        page.wait_for_timeout(500)
        bad = page.evaluate("[...document.images].filter(x=>!x.complete||!x.naturalWidth).map(x=>x.src.slice(0,120))")
        assert not bad, f'{name}: broken images {bad}'
        assert not errors, f'{name}: {errors}'
        print(f'{name}: 77/77, four dojo modes, three decks, Notebook/audio, zero errors and broken images')
        page.close()
    browser.close()
