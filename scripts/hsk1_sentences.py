#!/usr/bin/env python3
"""Source of the HSK 1 Sentences deck: 24 sets of 3 look-alike sentences built only from the 300 HSK 1 words.

Words are separated by spaces so every one can be checked against the manifest. Pinyin is generated from the
manifest, with tone changes for 不 and 一, so it cannot drift from the other three games.

  python3 scripts/hsk1_sentences.py          rewrite the block in index.html
  python3 scripts/hsk1_sentences.py --check  fail if index.html is out of date
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = (Path.home() / 'Obsidian/AI Company Brain/Plans/Mandarin/hsk1-master-map.json')
BLOCK = re.compile(r'/\* __HSK_SENT_START__ \*/.*?/\* __HSK_SENT_END__ \*/', re.S)

SETS = [
    ('Doing, done, wanting', ['我 在 吃 饭 。|I am eating.', '我 吃 饭 了 。|I have eaten.', '我 想 吃 饭 。|I want to eat.']),
    ('On, under', ['书 在 桌子 上 。|The book is on the table.', '书 在 椅子 上 。|The book is on the chair.', '书 在 桌子 下 。|The book is under the table.']),
    ('Whose teacher', ['他 是 我 的 老师 。|He is my teacher.', '你 是 我 的 老师 。|You are my teacher.', '我 是 他 的 老师 。|I am his teacher.']),
    ('What do you want', ['你 要 喝 什么 ？|What do you want to drink?', '你 要 吃 什么 ？|What do you want to eat?', '你 要 买 什么 ？|What do you want to buy?']),
    ('Where', ['你 去 哪儿 ？|Where are you going?', '你 在 哪儿 ？|Where are you?', '你 住 哪儿 ？|Where do you live?']),
    ('Speaking Chinese', ['我 会 说 汉语 。|I can speak Chinese.', '我 不 会 说 汉语 。|I cannot speak Chinese.', '我 想 学习 汉语 。|I want to study Chinese.']),
    ('Time of day', ['我 上午 去 书店 。|I am going to the bookstore in the morning.', '我 下午 去 书店 。|I am going to the bookstore in the afternoon.', '我 晚上 去 书店 。|I am going to the bookstore in the evening.']),
    ('Have, have not', ['我 有 一 个 弟弟 。|I have a younger brother.', '我 没有 弟弟 。|I do not have a younger brother.', '你 有 弟弟 吗 ？|Do you have a younger brother?']),
    ('Weather', ['今天 天气 很 好 。|The weather is good today.', '昨天 天气 很 好 。|The weather was good yesterday.', '今天 天气 不 好 。|The weather is bad today.']),
    ('This, that, whose', ['这 是 谁 的 手机 ？|Whose phone is this?', '那 是 谁 的 手机 ？|Whose phone is that?', '这 是 我 的 手机 。|This is my phone.']),
    ('How hot', ['今天 有点儿 热 。|It is a little hot today.', '今天 太 热 了 。|It is too hot today.', '今天 不 热 。|It is not hot today.']),
    ('Work', ['他 在 医院 工作 。|He works at a hospital.', '他 在 学校 工作 。|He works at a school.', '他 没有 工作 。|He does not have a job.']),
    ('Daily routine', ['我 七 点 起床 。|I get up at seven.', '我 八 点 上班 。|I start work at eight.', '我 十 点 睡觉 。|I go to sleep at ten.']),
    ('Knowing people', ['我 认识 他 。|I know him.', '我 不 认识 他 。|I do not know him.', '你 认识 他 吗 ？|Do you know him?']),
    ('Right now', ['妈妈 正在 做饭 。|Mom is cooking.', '妈妈 正在 打电话 。|Mom is on the phone.', '妈妈 正在 看 电视 。|Mom is watching TV.']),
    ('Asking about food', ['这个 多少 钱 ？|How much is this?', '这个 好吃 吗 ？|Is this tasty?', '这个 怎么 吃 ？|How do you eat this?']),
    ('Inside, outside', ['他 在 房间 里 。|He is in the room.', '他 在 外边 。|He is outside.', '他 不 在 家 。|He is not at home.']),
    ('All of us', ['我们 都 是 学生 。|We are all students.', '他们 都 是 学生 。|They are all students.', '我们 都 不 是 学生 。|None of us are students.']),
    ('Excuse me', ['请问 ， 你 叫 什么 名字 ？|Excuse me, what is your name?', '请问 ， 现在 几 点 ？|Excuse me, what time is it now?', '请问 ， 医院 在 哪里 ？|Excuse me, where is the hospital?']),
    ('Opinions', ['我 觉得 很 好看 。|I think it looks good.', '我 觉得 不 好看 。|I do not think it looks good.', '你 觉得 怎么样 ？|What do you think?']),
    ('Class', ['我们 去 上课 。|We are going to class.', '我们 下课 了 。|Our class is over.', '我们 今天 没有 课 。|We have no class today.']),
    ('Seeing', ['我 看见 他 了 。|I saw him.', '我 没有 看见 他 。|I did not see him.', '你 看见 他 了 吗 ？|Did you see him?']),
    ('Please give me', ['请 给 我 一 个 面包 。|Please give me a bread roll.', '请 给 我 一些 水果 。|Please give me some fruit.', '请 给 我 一 本 书 。|Please give me a book.']),
    ('May I', ['我 可以 坐 这儿 吗 ？|May I sit here?', '你 可以 坐 这儿 。|You may sit here.', '你 不 能 坐 这儿 。|You cannot sit here.']),
]
PUNCT = {'。': '.', '？': '?', '，': ','}


def first_tone(py):
    found = [(p, t) for t, marks in enumerate(('āēīōūǖ', 'áéíóúǘ', 'ǎěǐǒǔǚ', 'àèìòùǜ'), 1)
             for p, c in enumerate(py.lower()) if c in marks]
    return min(found)[1] if found else 0


def pinyin(words, table):
    out = []
    for i, w in enumerate(words):
        if w in PUNCT:
            out[-1] += PUNCT[w]
            continue
        py = table[w]
        nxt = table.get(words[i + 1], '') if i + 1 < len(words) else ''
        if w == '不':
            py = 'bú' if first_tone(nxt) == 4 else 'bù'
        if w == '一':
            py = 'yí' if first_tone(nxt) == 4 or words[i + 1] == '个' else 'yì'
        out.append(py)
    s = ' '.join(out)
    return s[0].upper() + s[1:]


def build():
    table = {w['native']: w['pinyin'].split('/')[0] for w in json.loads(MANIFEST.read_text())['words']}
    table.update({'学生': 'xuésheng', '哪里': 'nǎli'})  # everyday spoken form, as on the Arcade's own cards
    unknown = sorted({w for _, rows in SETS for r in rows for w in r.split('|')[0].split() if w not in table and w not in PUNCT})
    assert not unknown, f'not HSK 1 words: {unknown}'
    data = []
    for name, rows in SETS:
        s = []
        for r in rows:
            zh, en = r.split('|')
            s.append([zh.replace(' ', ''), pinyin(zh.split(), table), en])
        assert len({x[0] for x in s}) == len({x[1] for x in s}) == len({x[2] for x in s}) == 3, name
        data.append([name, s])
    flat = [x[0] for _, s in data for x in s]
    assert len(flat) == len(set(flat)), 'duplicate sentence'
    return data


def words_used():
    return {w for _, rows in SETS for r in rows for w in r.split('|')[0].split()} - set(PUNCT)


if __name__ == '__main__':
    data = build()
    rows = ',\n'.join(' ' + json.dumps(d, ensure_ascii=False, separators=(',', ':')) for d in data)
    block = f'/* __HSK_SENT_START__ */\nconst HSK_SENT=[\n{rows}\n];\n/* __HSK_SENT_END__ */'
    page = ROOT / 'index.html'
    text = page.read_text()
    assert len(BLOCK.findall(text)) == 1, 'marker block missing from index.html'
    new = BLOCK.sub(lambda _: block, text)
    if '--check' in sys.argv:
        assert new == text, 'index.html is out of date: run scripts/hsk1_sentences.py'
    else:
        page.write_text(new)
    print(f'{len(data)} sets, {sum(len(s) for _, s in data)} sentences, {len(words_used())} HSK 1 words')
