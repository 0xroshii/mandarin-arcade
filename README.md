# Mandarin Arcade

**Play Live:** https://0xroshii.github.io/mandarin-arcade/

Beginner Mandarin browser arcade with four mini-games - Night Market ordering, Pet Corner measure words, Number Dojo listening arithmetic, and Picture Words.

## Highlights
- **Night Market:** order drinks and food with 我要 / 请给我, handle prices to 100, 两 vs 二, and measure words
- **Pet Corner:** illustrated scenes with clear near/far and reaction cues for 这只 / 那只, 很可爱 vs 很多, and 喜欢 / 很喜欢 / 不喜欢
- **Number Dojo:** listening-only spoken arithmetic and tricky sound pairs (liù/jiǔ, jiā/jiǎn, bēi/bǎi)
- **Picture Words (75 illustrated cards + HSK 1 decks):** selectable decks covering Starter Notes, Drinks & Food, Transport, HSK 1 People, HSK 1 Things, HSK 1 Places & Weather, and HSK 1 Actions, plus illustrated sentence matching and browser `zh-CN` speech synthesis
- **HSK 1 Sentences (deck in Picture Words):** 72 sentences in 24 look-alike sets of three, using only HSK 1 words. Cards alternate between English to Chinese and listening. Edit `scripts/hsk1_sentences.py`, run it, then run `scripts/test_hsk1_sentences.py` after `scripts/build_offline.py`.
- **Pattern Reflex (`pattern-reflex.html`):** 108 sentence-pattern drills in 18 chapters, as reading or listening rounds. It is one standalone file, so open it directly; no build is needed. Missed drills are saved on the device and export as Markdown. Edit `scripts/pattern_reflex.py`, run it, then run `scripts/test_pattern_reflex.py`.

## Run Locally & Offline Build
No build step or backend required — serve the repo root locally:

```bash
python3 -m http.server 8080
```

To bundle all 83 WebP illustrations inline into a single offline `.html` file:

```bash
python3 scripts/build_offline.py --strict --output mandarin-arcade-offline.html
```

## License
[MIT License](LICENSE)
