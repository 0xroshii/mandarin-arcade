#!/usr/bin/env python3
"""Source of the Pattern Reflex drills: 18 chapters, 6 transformation drills each.

Base and target sentences come from the vault note "Grammar Reflex Drills (18 Chapters).md". Wrong options,
"why not" lines and extra accepted answers were written for this game. Words are separated by spaces; pinyin is
generated from LEXICON, with tone changes for 不 and 一. Write 词=pinyin to override one reading (得=děi).

  python3 scripts/pattern_reflex.py          refresh the drills and embedded WebP art in pattern-reflex.html
  python3 scripts/pattern_reflex.py --check  fail if pattern-reflex.html is out of date
"""
import base64
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / 'pattern-reflex.html'
ART = ROOT / 'assets' / 'pattern-reflex'
BLOCK = re.compile(r'/\* __PATTERN_START__ \*/.*?/\* __PATTERN_END__ \*/', re.S)

LEXICON = dict(w.split('=') for w in """
我=wǒ 你=nǐ 他=tā 她=tā 我们=wǒmen 喝=hē 茶=chá 早上=zǎoshang 在=zài 家=jiā 家里=jiāli 去=qù 中国=Zhōngguó 看=kàn
朋友=péngyou 吃=chī 饭=fàn 用=yòng 筷子=kuàizi 面=miàn 明天=míngtiān 下雨=xià_yǔ 下雪=xià_xuě 会=huì 高=gāo 很=hěn 是=shì
比=bǐ 书=shū 新=xīn 的=de 问题=wèntí 简单=jiǎndān 胖=pàng 胖胖=pàngpàng 这=zhè 只=zhī 猫=māo 可爱=kě’ài 多=duō
三=sān 本=běn 条=tiáo 鱼=yú 双=shuāng 张=zhāng 两=liǎng 二=èr 票=piào 把=bǎ 伞=sǎn 件=jiàn 鞋=xié
唱=chàng 歌=gē 说=shuō 工作=gōngzuò 累=lèi 找=zhǎo 钥匙=yàoshi 找到=zhǎodào 到=dào 了=le 完=wán
吃面=chī_miàn 看书=kàn_shū 正在=zhèngzài 明年=míngnián 昨天=zuótiān 来=lái 早饭=zǎofàn 还=hái 没=méi 不=bù
回家=huí_jiā 睡觉=shuìjiào 就=jiù 推=tuī 开=kāi 门=mén 推开=tuīkāi 打开=dǎkāi 打不开=dǎbukāi 这么=zhème 菜=cài
吃得完=chīdewán 吗=ma 得=de 跑=pǎo 出=chū 出去=chuqu 出来=chulai 请=qǐng 进=jìn 进来=jìnlai 进去=jìnqu
酒=jiǔ 天气=tiānqì 冷=lěng 学=xué 年=nián 中文=Zhōngwén 太=tài 好=hǎo 碗=wǎn 吃不了=chībuliǎo 快=kuài 地=de
慢慢=mànmàn 开车=kāi_chē 一点儿=yìdiǎnr 有点儿=yǒudiǎnr 非常=fēicháng 舒服=shūfu 总是=zǒngshì 迟到=chídào 迟=chí 过=guo 早=zǎo
总=zǒng 妈妈=māma 认真=rènzhēn 小心=xiǎoxīn 做=zuò 做饭=zuò_fàn 星期天=xīngqītiān 开心=kāixīn 喜欢=xǐhuan
咖啡=kāfēi 去不去=qùbuqù 喜不喜欢=xǐbuxǐhuan 喜=xǐ 有没有=yǒuméiyǒu 有=yǒu 超市=chāoshì 哪儿=nǎr 还是=háishi
或者=huòzhě 和=hé 买=mǎi 人=rén 那儿=nàr 喝茶=hē_chá 爱=ài 住=zhù 那个=nàge 饭店=fàndiàn 上个=shàngge
星期=xīngqī 打破=dǎpò 花瓶=huāpíng 因为=yīnwèi 所以=suǒyǐ 虽然=suīrán 但是=dànshì 可是=kěshì 贵=guì
好吃=hǎochī 如果=rúguǒ 时间=shíjiān 聪明=cōngming 不但=búdàn 而且=érqiě 努力=nǔlì 坐=zuò 地铁=dìtiě
打车=dǎ_chē 想=xiǎng 没有=méiyǒu 一会儿=yíhuìr 走=zǒu 要=yào 这个=zhège 个=ge 八=bā 十=shí 点=diǎn 才=cái
难=nán 越来越=yuèláiyuè 漂亮=piàoliang 电视=diànshì 一边=yìbiān 便宜=piányi 又=yòu 坐下=zuòxià 老板=lǎobǎn
打电话=dǎ_diànhuà 关=guān 关上=guānshang 扔=rēng 掉=diào 扔掉=rēngdiào 垃圾=lājī 放=fàng 桌子=zhuōzi 上=shang
忘=wàng 作业=zuòyè 问=wèn 叫=jiào 那里=nàlǐ 水果=shuǐguǒ 卖=mài 给=gěi 杯=bēi 水=shuǐ 高兴=gāoxìng 有空=yǒu_kòng
吧=ba 呢=ne 啊=a 只是=zhǐshì 看看=kànkan 而已=éryǐ 一=yī
""".split())
PUNCT = {'。': '.', '？': '?', '，': ',', '！': '!', '/': ' /'}


def first_tone(py):
    found = [(p, t) for t, marks in enumerate(('āēīōūǖ', 'áéíóúǘ', 'ǎěǐǒǔǚ', 'àèìòùǜ'), 1)
             for p, c in enumerate(py.lower()) if c in marks]
    return min(found)[1] if found else 0


def parse(spaced):
    """'我 得=děi 走' -> (characters, pinyin)."""
    toks = [t.split('=') for t in spaced.split()]
    words = [t[0] for t in toks]
    base = [t[1] if len(t) > 1 else LEXICON.get(t[0], t[0] if t[0] in PUNCT else None) for t in toks]
    missing = [w for w, p in zip(words, base) if p is None]
    assert not missing, f'no pinyin for {missing} in {spaced}'
    out = []
    for i, (w, py) in enumerate(zip(words, base)):
        if w in PUNCT:
            out[-1] += PUNCT[w]
            continue
        nxt = base[i + 1] if i + 1 < len(words) else ''
        if w == '不' and len(toks[i]) == 1:
            py = 'bú' if first_tone(nxt) == 4 else 'bù'
        if w == '一' and len(toks[i]) == 1:
            py = 'yí' if first_tone(nxt) == 4 or words[i + 1] == '个' else 'yì'
        out.append(py.replace('_', ' '))
    s = ' '.join(out)
    return ''.join(words).replace('/', ' / '), s[0].upper() + s[1:]


CHAPTERS = []


def chapter(title, core, *drills):
    CHAPTERS.append((title, core, drills))


def D(instr, base, base_en, target, en, rule, w1, why1, w2, why2, also=(), note='', bad=False):
    return dict(instr=instr, base=base, base_en=base_en, target=target, en=en, rule=rule,
                wrong=[(w1, why1), (w2, why2)], also=list(also), note=note, bad=bad)


chapter('Three Core Patterns', 'Subject + Time + Place + Verb + Object. Verbs go in real-life order.',
    D('Add the time: in the morning', '我 喝 茶', 'I drink tea', '我 早上 喝 茶', 'I drink tea in the morning',
      'Time goes right after the subject, never at the end.',
      '我 喝 茶 早上', 'Time cannot go at the end.', '我 喝 早上 茶', 'Time cannot split the verb from its object.',
      also=['早上 我 喝 茶']),
    D('Add the place: at home', '我 早上 喝 茶', 'I drink tea in the morning', '我 早上 在 家 喝 茶', 'I drink tea at home in the morning',
      'Order: subject, time, place (在 + place), then the verb.',
      '我 早上 喝 茶 在 家', 'The place where you do something goes before the verb.', '我 早上 家 在 喝 茶', '在 comes before the place: 在家.',
      also=['早上 我 在 家 喝 茶']),
    D('Chain a second action: to see friends', '我 去 中国', 'I go to China', '我 去 中国 看 朋友', 'I’m going to China to see friends',
      'No word for “to”: put the verbs in the order they happen.',
      '我 看 朋友 去 中国', 'This puts the seeing before the going.', '我 去 看 中国 朋友', 'This means going to see Chinese friends, not going to China.'),
    D('Add the tool first: with chopsticks', '我 吃 饭', 'I eat', '我 用 筷子 吃 饭', 'I eat with chopsticks',
      '用 + tool comes before the main verb.',
      '我 筷子 用 吃 饭', '用 comes before the tool: 用筷子.', '我 吃 用 筷子 饭', '用筷子 cannot split 吃 from 饭.',
      also=['我 吃 饭 用 筷子'],
      note='我吃饭用筷子 is also natural: it means “I use chopsticks to eat”, as a habit.'),
    D('Make it happening now: I’m eating noodles', '我 吃 面', 'I eat noodles', '我 在 吃 面', 'I’m eating noodles',
      '在 before the verb = -ing. The verb itself never changes.',
      '我 吃 在 面', '在 goes before the verb, not after it.', '我 吃 面 在', '在 cannot end the sentence here.',
      also=['我 正在 吃 面', '我 在 吃 面 呢']),
    D('Make it a prediction: it will rain', '明天 下雨', 'It rains tomorrow', '明天 会 下雨', 'It will rain tomorrow',
      '会 before the verb = will.',
      '明天 下雨 会', '会 goes before the verb.', '会 明天 下雨', '会 goes after the time word, right before the verb.'),
)

chapter('Adjectives', 'Adjectives act like verbs: use 很, not 是. A one-syllable adjective can sit straight on a noun.',
    D('Join them into “He is tall”', '他 / 高', 'he / tall', '他 很 高', 'He is tall',
      '很 links subject and adjective. A plain 是 does not.',
      '他 是 高', '是 does not link a person to an adjective.', '他 高 很', '很 goes before the adjective.',
      note='You may hear 是 + adjective with stress (“he IS tall, but…”). It is not a plain statement.'),
    D('Compare: I’m taller than him', '我 很 高', 'I am tall', '我 比 他 高', 'I’m taller than him',
      'A 比 B + adjective. Drop 很 in a comparison.',
      '我 比 他 很 高', '很 cannot be used inside a 比 comparison.', '他 比 我 高', 'This says he is taller than me.'),
    D('Put the adjective in front: a new book', '书 / 新', 'book / new', '新 书', 'a new book',
      'A one-syllable adjective sticks straight onto the noun.',
      '书 新', 'The describing word goes before the noun.', '书 的 新', 'This means “the newness of the book”.',
      also=['新 的 书']),
    D('Put the adjective in front: a simple question', '问题 / 简单', 'question / simple', '简单 的 问题', 'a simple question',
      'With a two-syllable adjective, 的 before the noun is the safe choice.',
      '问题 简单 的', 'The describing word and 的 go before the noun.', '问题 的 简单', 'This means “the simplicity of the question”.',
      also=['简单 问题']),
    D('Soften it to “chubby” by doubling', '他 很 胖', 'He is fat', '他 胖胖 的', 'He’s chubby',
      'AA的 makes an adjective softer and cuter.',
      '他 很 胖胖 的', 'A doubled adjective does not take 很.', '他 是 胖胖', 'Use AA的, not 是 + AA.'),
    D('Say “This cat is cute” (trap: no 多)', '这 只 猫 / 可爱', 'this cat / cute', '这 只 猫 很 可爱', 'This cat is cute',
      '很 + adjective. 很多 means “many”: 很多猫 = lots of cats.',
      '这 只 猫 很 多 可爱', '很多 means “many” and cannot sit before 可爱.', '这 只 猫 是 可爱', '是 does not link a noun to an adjective.'),
)

chapter('Measure Words', 'Number or 这/那 + measure word + noun. Default 个.',
    D('Count them: three cats', '猫', 'cat', '三 只 猫', 'three cats', '只 is the measure word for many animals.',
      '三 猫', 'A number needs a measure word before the noun.', '三 本 猫', '本 is for books.'),
    D('Count it: one fish', '鱼', 'fish', '一 条 鱼', 'one fish', '条 is for long, narrow things: fish, roads, trousers.',
      '一 本 鱼', '本 is for books.', '一 双 鱼', '双 means a pair, so this is two fish.'),
    D('Count them: two tickets', '票', 'ticket', '两 张 票', 'two tickets', '张 is for flat things. 两, not 二, before a measure word.',
      '二 张 票', 'Use 两, not 二, before a measure word.', '两 只 票', '只 is for animals and single items of a pair, not tickets.'),
    D('Point at it: this book', '书', 'book', '这 本 书', 'this book', '这/那 + measure word + noun. 本 is for things with a spine.',
      '本 这 书', '这 comes before the measure word.', '这 只 书', '只 is not used for books.'),
    D('Ask for one: an umbrella', '伞', 'umbrella', '一 把 伞', 'an umbrella', '把 is for things with a handle.',
      '一 本 伞', '本 is for books.', '一 件 伞', '件 is for clothes and matters.'),
    D('Count the set: a pair of shoes', '鞋', 'shoe', '一 双 鞋', 'a pair of shoes', '双 for a working pair; 只 for one of the pair.',
      '一 只 鞋', 'This is one shoe, not the pair.', '一 条 鞋', '条 is for long, narrow things.'),
)

chapter('Basic Verbs and Verb Phrases', 'Actions often take a default object (唱歌). A plain statement needs no 是 before an adjective, 在, or -ing.',
    D('Make it the everyday activity: I sing (songs)', '我 唱', 'I sing', '我 唱 歌', 'I sing',
      'Many verbs need a default object: 唱歌, 吃饭, 睡觉.',
      '我 歌', '歌 is a noun (song); it needs the verb 唱.', '我 说 歌', '说 is “speak”; songs are sung with 唱.'),
    D('Say it as a plain statement', '他 是 在 工作', 'He is working', '他 在 工作', 'He is working',
      'No 是 before 在 + verb in a plain statement.',
      '他 在 是 工作', '是 cannot go between 在 and the verb.', '他 工作 在', '在 goes before the verb.',
      note='他是在工作 is only right with stress, to push back: “he IS working”.', bad=True),
    D('Say it as a plain statement', '我 是 很 累', 'I am tired', '我 很 累', 'I’m tired',
      'A plain statement is 很 + adjective, with no 是.',
      '我 累 很', '很 goes before the adjective.', '我 很 累 是', '是 cannot end the sentence.',
      note='我是很累 is only right with stress: “I AM tired, really”.', bad=True),
    D('Say it as a plain statement', '我们 是 在 家', 'We are at home', '我们 在 家', 'We’re at home',
      '在 already means “be at”.',
      '我们 在 是 家', '是 cannot go between 在 and the place.', '我们 是 家', 'This says “we are a home”.',
      note='我们是在家 is only right with stress: “we ARE at home”.', bad=True),
    D('Add the result: I found my keys', '我 找 钥匙', 'I look for my keys', '我 找到 钥匙 了', 'I found my keys',
      '找 = look for. 找到 = found (result added).',
      '我 找 钥匙 了', 'Without 到 this only says you looked.', '我 找 钥匙 到 了', 'The result 到 sticks to the verb: 找到.',
      also=['我 找到 了 钥匙', '我 把 钥匙 找到 了']),
    D('Add the result: I finished eating', '我 吃 了', 'I ate', '我 吃 完 了', 'I’ve finished eating',
      '完 = finished. It sticks to the verb, before 了.',
      '我 完 吃 了', 'The result 完 goes after the verb.', '我 吃 了 完', '完 goes before 了: 吃完了.',
      also=['我 吃 好 了']),
)

chapter('Time and Aspect', 'No conjugation: time word after the subject, then 了 / 在 / 会 / 还没.',
    D('Flip to done: I ate noodles', '我 吃 面', 'I eat noodles', '我 吃 了 面', 'I ate noodles',
      '了 right after the verb = completed.',
      '我 了 吃 面', '了 goes after the verb.', '我 吃 面 过', '过 goes right after the verb, not after the object.',
      also=['我 吃 面 了'], note='On its own, 我吃面了 sounds more finished than 我吃了面.'),
    D('Flip to right now: I’m in the middle of reading', '我 看 书', 'I read', '我 正在 看 书', 'I’m reading right now',
      '正在 before the verb = right in the middle of it.',
      '我 看 正在 书', '正在 cannot split the verb from its object.', '我 看 书 正在', '正在 goes before the verb.',
      also=['我 在 看 书']),
    D('Add: next year, will', '我 去 中国', 'I go to China', '我 明年 会 去 中国', 'I’ll go to China next year',
      'Time after the subject, 会 before the verb.',
      '我 会 去 中国 明年', 'The time word cannot go at the end.', '我 明年 去 会 中国', '会 goes before the verb.',
      also=['明年 我 会 去 中国']),
    D('Make it past and done', '他 昨天 来', 'He comes yesterday', '他 昨天 来 了', 'He came yesterday',
      'The time word sets the past; 了 marks it done.',
      '他 来 了 昨天', 'The time word goes before the verb.', '他 昨天 了 来', '了 goes after the verb.',
      also=['昨天 他 来 了']),
    D('Change to “not yet”', '我 没 吃 早饭', 'I didn’t eat breakfast', '我 还 没 吃 早饭', 'I haven’t had breakfast yet',
      '还没 = not yet. No 了 after 没.',
      '我 没 还 吃 早饭', 'The order is 还没, not 没还.', '我 还 不 吃 早饭', 'This says “I’m still not eating breakfast” (by choice or habit).',
      also=['我 还 没 吃 早饭 呢']),
    D('Join them: as soon as I get home, I sleep', '我 回家 / 我 睡觉', 'I go home / I sleep', '我 一 回家 就 睡觉', 'As soon as I get home, I sleep',
      '一 + action 1, 就 + action 2.',
      '我 就 回家 一 睡觉', '一 goes on the first action and 就 on the second.', '我 一 回家 睡觉 就', '就 goes before the second verb.'),
)

chapter('Five Verb Frameworks', 'Result, separable, direction, and 得/不 in the middle for can and can’t.',
    D('Add the result: pushed it open', '我 推 门', 'I push the door', '我 推开 了 门', 'I pushed the door open',
      'Verb + result, then 了.',
      '我 推 了 开 门', '了 cannot split the verb from its result.', '我 开 推 了 门', 'The action comes first, then the result: 推开.',
      also=['我 把 门 推开 了']),
    D('Say you can’t: I can’t open the door', '我 打开 门', 'I open the door', '我 打不开 门', 'I can’t open the door',
      '不 between verb and result = can’t.',
      '我 不 打开 门', 'This says you don’t or won’t open it.', '我 打开 不 门', '不 goes between 打 and 开.',
      also=['门 我 打不开']),
    D('Ask with 得: can you finish it?', '这么 多 菜', 'So much food', '你 吃得完 吗 ？', 'Can you finish it all?',
      '得 between verb and result = can.',
      '你 吃 完 得 吗 ？', '得 goes between the verb and the result.', '你 得=děi 吃 完 吗 ？', '得 before the verb is děi: “do you have to finish?”'),
    D('Split the verb with 了: I ate', '我 吃 饭', 'I eat a meal', '我 吃 了 饭', 'I ate (a meal)',
      'Separable verbs split: 吃了饭, 睡了觉, 唱了歌.',
      '我 了 吃 饭', '了 goes after the verb.', '我 吃 了 的 饭', 'This means “the food I ate”, not “I ate”.',
      also=['我 吃 饭 了']),
    D('Add direction: he ran out (away from me)', '他 跑', 'He runs', '他 跑 出去 了', 'He ran out',
      'Direction + 去 = away from the speaker.',
      '他 跑 出来 了', '来 means toward the speaker.', '他 出 跑 去 了', 'The main verb 跑 comes before the direction.',
      also=['他 跑 了 出去']),
    D('Make it toward me: please come in', '请 进', 'Please enter', '请 进来', 'Please come in',
      '来 = toward the speaker.',
      '请 进去', '去 sends the person away from you.', '进 请 来', '请 comes first.'),
)

chapter('Le (了)', 'Done (verb + 了), new situation (了 at the end), can’t finish (verb + 不了).',
    D('Completed action: I ate breakfast', '我 吃 早饭', 'I eat breakfast', '我 吃 了 早饭', 'I ate breakfast',
      '了 after the verb: the action is complete.',
      '我 了 吃 早饭', '了 goes after the verb.', '我 吃 早 了 饭', '了 cannot split the word 早饭.',
      also=['我 吃 早饭 了']),
    D('Change of state: I don’t drink any more', '我 不 喝 酒', 'I don’t drink', '我 不 喝 酒 了', 'I don’t drink any more',
      '了 at the end: the situation has changed.',
      '我 不 了 喝 酒', '了 cannot sit between 不 and the verb.', '我 不 喝 了 酒', 'For a change of state, 了 goes at the end.',
      also=['我 不 再=zài 喝 酒 了']),
    D('Change of state: it’s turned cold', '天气 冷', 'The weather is cold', '天气 冷 了', 'It’s got cold',
      '了 at the end = new state.',
      '天气 了 冷', '了 goes after the adjective.', '天气 很 冷', 'This says it is cold, not that it has turned cold.'),
    D('Two 了: I’ve been learning for three years (and still am)', '我 学 中文 三 年', 'I study Chinese three years', '我 学 了 三 年 中文 了', 'I’ve been learning Chinese for three years',
      'Verb + 了 … 了 = this long so far and still going.',
      '我 三 年 学 了 中文 了', 'How long something lasts goes after the verb.', '我 学 了 三 年 中文', 'Without the last 了 it sounds finished.',
      also=['我 学 中文 三 年 了']),
    D('Strong reaction: Great!', '太 好', 'Too good', '太 好 了 ！', 'Great!',
      '太 + adjective + 了 = strong feeling.',
      '太 了 好 ！', '了 goes after the adjective.', '太 是 好 ！', 'No 是 between an adverb and an adjective.'),
    D('Say you can’t eat any more', '我 吃 了 三 碗 饭', 'I ate three bowls of rice', '我 吃不了 了', 'I can’t eat any more',
      '不了 (liǎo) = can’t manage it. The last 了 = that’s the new situation.',
      '我 吃 了 不 了=liǎo', '不了 sticks to the verb: 吃不了.', '我 不 吃 了', 'This says you have decided to stop, not that you can’t.',
      also=['我 吃不下=chībuxià 了']),
)

chapter('Adverbs', 'Adverbs go before the verb or adjective. 有点儿 before (complaint), 一点儿 after (comparison).',
    D('Score it with 得: he runs fast', '他 跑 / 快', 'he runs / fast', '他 跑 得 很 快', 'He runs fast',
      'Verb + 得 + how well.',
      '他 跑 地 很 快', '地 goes before a verb; the score after a verb needs 得.', '他 得=děi 跑 很 快', 'This says “he has to run fast”.'),
    D('Put the manner first with 地: drive slowly', '开车 / 慢慢', 'drive / slowly', '慢慢 地 开车', 'Drive slowly',
      'Manner + 地 goes before the verb.',
      '开车 慢慢 地', '地 phrases go before the verb.', '慢慢 得 开车', 'Before the verb use 地, not 得.',
      also=['慢慢 开车']),
    D('Add: just a little', '我 比 他 高', 'I’m taller than him', '我 比 他 高 一点儿', 'I’m a little taller than him',
      '一点儿 goes after the adjective.',
      '我 比 他 一点儿 高', '一点儿 goes after the adjective.', '我 比 他 有点儿 高', '有点儿 cannot be used in a 比 comparison.'),
    D('Complain gently: a bit tired', '我 累', 'I’m tired', '我 有点儿 累', 'I’m a bit tired',
      '有点儿 goes before the adjective, for something unwelcome.',
      '我 累 有点儿', '有点儿 goes before the adjective.', '我 累 一点儿', '一点儿 after the adjective means “a bit more tired”.'),
    D('Say: I’m really not well (order trap)', '我 舒服', 'I’m comfortable', '我 非常 不 舒服', 'I feel really unwell',
      'Degree first, then 不: 非常不舒服.',
      '我 不 非常 舒服', 'The degree word goes before 不.', '我 非常 舒服 不', '不 goes before the adjective.',
      also=['我 很 不 舒服']),
    D('Add: always', '他 迟到', 'He is late', '他 总是 迟到', 'He’s always late',
      'Frequency adverbs sit right before the verb.',
      '他 迟到 总是', '总是 goes before the verb.', '他 迟 总是 到', '总是 cannot split the word 迟到.'),
)

chapter('De Particles (的, 地, 得)', '的 goes before nouns, 地 before verbs, 得 after verbs to score them.',
    D('Make it possessive: my mom', '我 / 妈妈', 'I / mom', '我 的 妈妈', 'my mom', '的 = ’s. Close family can drop it: 我妈妈.',
      '妈妈 的 我', 'The owner comes first.', '我 地 妈妈', 'Before a noun use 的, not 地.', also=['我 妈妈']),
    D('Make it possessive: his cat', '他 / 猫', 'he / cat', '他 的 猫', 'his cat', '的 goes before the noun it describes.',
      '猫 的 他', 'The owner comes first.', '他 得 猫', 'Before a noun use 的, not 得.'),
    D('Manner before the verb: work carefully', '认真 / 工作', 'serious / work', '认真 地 工作', 'work conscientiously', '地 = how, before the verb.',
      '认真 得 工作', 'Before the verb use 地, not 得.', '工作 地 认真', 'With 地 the manner comes before the verb.',
      also=['认真 工作']),
    D('Manner before the verb: drive carefully', '小心 / 开车', 'careful / drive', '小心 地 开车', 'drive carefully', '地 joins the manner word to the verb.',
      '小心 得 开车', 'Before the verb use 地, not 得.', '开车 地 小心', 'With 地 the manner comes before the verb.',
      also=['小心 开车']),
    D('Score it after the verb: he sings well', '他 唱 / 好', 'he sings / good', '他 唱 得 很 好', 'He sings well', '得 after the verb, then the score.',
      '他 唱 地 很 好', 'After the verb use 得, not 地.', '他 唱 很 好', '得 is needed between the verb and the score.',
      also=['他 唱 歌 唱 得 很 好']),
    D('Score it: he speaks Chinese very well', '他 中文 说 / 好', 'his Chinese, speaks / good', '他 中文 说 得 很 好', 'He speaks Chinese very well',
      'Put the object first, then verb + 得.',
      '他 说 中文 得 很 好', '得 must follow the verb directly, not the object.', '他 中文 说 很 好', '得 is needed between the verb and the score.',
      also=['他 说 中文 说 得 很 好', '他 的 中文 说 得 很 好']),
)

chapter('Word Order', 'Subject + Time + Place + Manner + Verb + Object. Questions keep the same order.',
    D('Add time: on Sunday', '我 做饭', 'I cook', '我 星期天 做饭', 'I cook on Sunday', 'Time after the subject.',
      '我 做饭 星期天', 'The time word cannot go at the end.', '星期天 做饭 我', 'The subject comes before the verb.',
      also=['星期天 我 做饭']),
    D('Add place: at home', '我 星期天 做饭', 'I cook on Sunday', '我 星期天 在 家 做饭', 'I cook at home on Sunday', 'Place after time, before the verb.',
      '我 星期天 做饭 在 家', 'The place goes before the verb.', '我 做饭 星期天 在 家', 'Time and place both go before the verb.',
      also=['星期天 我 在 家 做饭']),
    D('Add manner: happily', '我 星期天 在 家 做饭', 'I cook at home on Sunday', '我 星期天 在 家 开心 地 做饭', 'I happily cook at home on Sunday',
      'Manner + 地 goes before the verb.',
      '我 星期天 在 家 做饭 开心 地', '地 phrases go before the verb.', '我 星期天 在 家 开心 得 做饭', 'Before the verb use 地, not 得.',
      also=['我 星期天 开心 地 在 家 做饭']),
    D('Flip to done: I cooked (add 了)', '我 星期天 在 家 做饭', 'I cook at home on Sunday', '我 星期天 在 家 做饭 了', 'I cooked at home on Sunday',
      'Nothing moves. Just add 了.',
      '我 星期天 在 了 家 做饭', '了 does not go after 在 here.', '我 了 星期天 在 家 做饭', '了 cannot follow the subject.',
      also=['我 星期天 在 家 做 了 饭']),
    D('Negate it: I didn’t cook', '我 星期天 在 家 做饭 了', 'I cooked at home on Sunday', '我 星期天 没 在 家 做饭', 'I didn’t cook at home on Sunday',
      'Past negation is 没, and 了 drops out.',
      '我 星期天 不 在 家 做饭 了', 'This says you no longer cook at home on Sundays.', '我 星期天 在 家 做 没 饭', '没 goes before the verb phrase.',
      also=['我 星期天 在 家 没 做饭']),
    D('Turn it into a question with 吗', '你 星期天 在 家 做饭', 'You cook at home on Sunday', '你 星期天 在 家 做饭 吗 ？', 'Do you cook at home on Sundays?',
      'Same order, add 吗 at the end.',
      '吗 你 星期天 在 家 做饭 ？', '吗 goes at the end.', '你 星期天 在 家 吗 做饭 ？', '吗 goes at the very end.'),
)

chapter('Eight Question Patterns', 'Don’t move words to ask: add 吗, use V不V or 有没有, swap in a question word, or use 还是.',
    D('Add 吗', '你 喜欢 咖啡', 'You like coffee', '你 喜欢 咖啡 吗 ？', 'Do you like coffee?', 'Statement + 吗 = yes/no question.',
      '你 吗 喜欢 咖啡 ？', '吗 goes at the end.', '你 喜欢 吗 咖啡 ？', '吗 cannot split the verb from its object.'),
    D('Verb-not-verb: go or not?', '你 去', 'You go', '你 去不去 ？', 'Are you going or not?', 'V不V. No 吗 with it.',
      '你 去不去 吗 ？', 'V不V is already a question, so no 吗.', '你 不 去 去 ？', 'The order is verb, 不, verb.'),
    D('Verb-not-verb with a two-syllable verb', '你 喜欢 猫', 'You like cats', '你 喜不喜欢 猫 ？', 'Do you like cats?', 'Two-syllable verb: 喜不喜欢.',
      '你 喜不喜欢 猫 吗 ？', 'V不V is already a question, so no 吗.', '你 喜欢 不 喜 猫 ？', 'The full verb comes second: 喜不喜欢.',
      also=['你 喜欢 不 喜欢 猫 ？']),
    D('Ask with 有没有', '你 吃 饭 了 吗 ？', 'Have you eaten?', '你 有没有 吃 饭 ？', 'Have you eaten?', '有没有 + verb = did you / have you.',
      '你 有没有 吃 饭 了 吗 ？', '有没有 already asks the question, so no 了吗.', '你 有 不 有 吃 饭 ？', '有 is negated with 没, never 不.',
      also=['你 吃 饭 了 没有 ？']),
    D('Ask where', '你 去 超市', 'You go to the supermarket', '你 去 哪儿 ？', 'Where are you going?', 'Put the question word where the answer goes.',
      '哪儿 去 你 ？', 'Keep statement order: subject, verb, question word.', '你 去 哪儿 吗 ？', 'With 吗 this asks “are you going anywhere?”',
      also=['你 去 哪里=nǎlǐ ？']),
    D('Offer a choice: coffee or tea?', '你 喝 咖啡 / 茶', 'You drink coffee / tea', '你 喝 咖啡 还是 茶 ？', 'Coffee or tea?', 'Questions use 还是. Statements use 或者.',
      '你 喝 咖啡 或者 茶 ？', '或者 is the “or” for statements, not for choice questions.', '你 喝 咖啡 还是 茶 吗 ？', '还是 already makes a question, so no 吗.',
      also=['你 喝 咖啡 还是 喝 茶 ？']),
)

chapter('Five Levels of Chinese', 'Every description goes before the noun, joined with 的.',
    D('Say: the book I bought', '书 / 我 买 的', 'book / that I bought', '我 买 的 书', 'the book I bought', 'Clause + 的 + noun.',
      '我 的 买 书', '的 goes between the description and the noun.', '书 的 我 买', 'The description comes before 的, the noun after.'),
    D('Say: the person drinking tea over there', '人 / 在 那儿 喝茶', 'person / drinking tea over there', '在 那儿 喝茶 的 人', 'the person drinking tea over there',
      'The whole “who” description comes first.',
      '喝茶 在 那儿 的 人', 'The place goes before the verb, even inside a description.', '的 在 那儿 喝茶 人', '的 comes right before the noun.'),
    D('Describe it: the cat I love', '这 是 猫', 'This is a cat', '这 是 我 爱 的 猫', 'This is the cat I love', '我爱的 sits before 猫.',
      '这 是 猫 我 爱 的', 'The description goes before the noun.', '这 是 我 爱 猫 的', '的 goes between the description and 猫.'),
    D('Say: my friend who lives in China', '我 的 朋友 / 住 在 中国', 'my friend / lives in China', '我 住 在 中国 的 朋友', 'my friend who lives in China',
      'Description first, noun last.',
      '我 的 朋友 住 在 中国', 'This is a full sentence: “My friend lives in China.”', '我 住 在 中国 朋友 的', '的 goes before the noun.'),
    D('Add: the one you told me about', '我 喜欢 那个 饭店', 'I like that restaurant', '我 喜欢 你 说 的 那个 饭店', 'I like that restaurant you mentioned',
      'The description + 的 goes before the noun (before or after 那个).',
      '我 喜欢 那个 饭店 的 你 说', 'The description goes before the noun.', '我 喜欢 你 说 那个 的 饭店', '的 must follow 说 to close the description.',
      also=['我 喜欢 那个 你 说 的 饭店']),
    D('Say: the vase you broke last week', '花瓶 / 你 上个 星期 打破', 'vase / you broke last week', '你 上个 星期 打破 的 花瓶', 'the vase you broke last week',
      'Never put a “that…” clause after the noun.',
      '花瓶 的 你 上个 星期 打破', 'The noun goes after 的.', '你 打破 上个 星期 的 花瓶', 'This says you broke “last week’s vase”.',
      also=['上个 星期 你 打破 的 花瓶']),
)

chapter('Connectors', '因为…所以, 虽然…但是, 如果…就, 不但…而且, 或者.',
    D('Because… so… (the cause is not sleeping)', '我 很 累 / 我 没 睡觉', 'I’m tired / I didn’t sleep', '因为 没 睡觉 ， 所以 我 很 累', 'I didn’t sleep, so I’m tired',
      'Cause with 因为, result with 所以.',
      '所以 没 睡觉 ， 因为 我 很 累', '所以 marks the result, 因为 the cause.', '因为 我 很 累 ， 所以 没 睡觉', 'This swaps cause and result.',
      also=['因为 我 没 睡觉 ， 所以 很 累']),
    D('Although… but…', '很 贵 / 很 好吃', 'expensive / tasty', '虽然 很 贵 ， 但是 很 好吃', 'It’s expensive, but it’s tasty', '虽然 … 但是 come as a pair.',
      '虽然 很 贵 ， 所以 很 好吃', '虽然 pairs with 但是 or 可是, not 所以.', '但是 很 贵 ， 虽然 很 好吃', '虽然 opens the first part, 但是 the second.',
      also=['虽然 很 贵 ， 可是 很 好吃']),
    D('If… then… (如果 goes first)', '你 有 时间 / 我们 去 吃 饭', 'you have time / we go eat', '如果 你 有 时间 ， 我们 就 去 吃 饭', 'If you have time, we’ll go eat',
      '如果 starts; 就 goes after the second subject.',
      '如果 你 有 时间 ， 就 我们 去 吃 饭', '就 goes after the subject, never before it.', '就 如果 你 有 时间 ， 我们 去 吃 饭', '就 belongs in the second part, after its subject.'),
    D('Not only… but also…', '她 聪明 / 她 努力', 'she’s smart / she works hard', '她 不但 聪明 ， 而且 努力', 'She’s not only smart but hard-working',
      'One subject: 不但 then 而且.',
      '她 不但 聪明 ， 但是 努力', '不但 pairs with 而且, not 但是.', '她 而且 聪明 ， 不但 努力', '不但 comes first, 而且 second.',
      also=['她 不但 聪明 ， 而且 很 努力']),
    D('Give options in a statement: or', '坐 地铁 / 打车', 'take the subway / take a taxi', '坐 地铁 或者 打车 。', 'Take the subway or a taxi',
      'Statements use 或者; questions use 还是.',
      '坐 地铁 还是 打车 。', '还是 is the “or” of a choice question.', '坐 地铁 和 打车 。', '和 means “and” and does not join actions this way.'),
    D('Join with “but” (可是)', '我 想 去 / 我 没有 时间', 'I want to go / I have no time', '我 想 去 ， 可是 我 没有 时间', 'I want to go, but I don’t have time',
      '可是 = but, a bit lighter than 但是.',
      '我 想 去 ， 所以 我 没有 时间', '所以 means “so”, not “but”.', '可是 我 想 去 ， 我 没有 时间', '可是 goes on the second part.',
      also=['我 想 去 ， 但是 我 没有 时间']),
)

chapter('Jiu (就)', '就 = small gap: early, right away, exactly, only. 才 = later or more than expected.',
    D('Say you’ll be right there', '我 来 / 一会儿', 'I come / in a moment', '我 一会儿 就 来', 'I’ll be there in a moment', '就 = soon, right away.',
      '我 一会儿 才 来', '才 says you won’t come until later.', '我 一会儿 来 就', '就 goes before the verb.'),
    D('Right after eating, leave', '吃 完 / 走', 'finish eating / leave', '吃 完 就 走', 'We leave right after eating', 'A, then 就 B.',
      '吃 完 才 走', '才 means “not until we finish”, not “right after”.', '就 吃 完 走', '就 goes before the second action.',
      also=['吃 完 了 就 走']),
    D('Stress it: this is exactly what I want', '我 要 这个', 'I want this', '我 要 的 就 是 这个', 'This is exactly what I want', '就是 = exactly that.',
      '我 要 就 的 是 这个', '的 sticks to 我要, before 就是.', '我 要 的 是 就 这个', '就 goes before 是.',
      also=['我 就 要 这个']),
    D('Shrink it: only two people', '两 个 人', 'two people', '就 两 个 人', 'Just two people', '就 = only.',
      '两 就 个 人', '就 cannot split a number from its measure word.', '两 个 就 人', '就 cannot split the measure word from the noun.',
      also=['才 两 个 人', '只=zhǐ 有 两 个 人']),
    D('Earlier than expected (就)', '她 八 点 来', 'She comes at eight', '她 八 点 就 来 了', 'She came as early as eight', '就 = earlier than expected, often with 了.',
      '她 八 点 才 来', '才 says eight was late.', '她 八 点 来 就 了', '就 goes before the verb.'),
    D('Later than expected (才)', '她 十 点 来', 'She comes at ten', '她 十 点 才 来', 'She didn’t come until ten', '才 = later than expected, and no 了.',
      '她 十 点 就 来 了', '就…了 says ten was early.', '她 十 点 才 来 了', 'This 才 does not take 了.'),
)

chapter('Five Everyday Sentence Patterns', '越来越, 一边…一边, 又…又, 一…就, 不但…而且.',
    D('Say: more and more difficult', '难', 'hard', '越来越 难', 'harder and harder', '越来越 + adjective.',
      '越来越 很 难', 'No 很 after 越来越.', '很 越来越 难', '很 cannot modify 越来越.'),
    D('She’s getting prettier and prettier', '她 漂亮', 'She is pretty', '她 越来越 漂亮', 'She’s getting prettier', 'No 很 with 越来越.',
      '她 越来越 很 漂亮', 'No 很 after 越来越.', '她 漂亮 越来越', '越来越 goes before the adjective.',
      also=['她 越来越 漂亮 了']),
    D('I like it more and more', '我 喜欢 说 中文', 'I like speaking Chinese', '我 越来越 喜欢 说 中文', 'I like speaking Chinese more and more',
      '越来越 also goes before feeling verbs.',
      '我 喜欢 越来越 说 中文', '越来越 goes before 喜欢, the thing that is growing.', '我 越来越 很 喜欢 说 中文', 'No 很 after 越来越.',
      also=['我 越来越 喜欢 说 中文 了']),
    D('Two actions at once: 一边…一边', '他 吃 饭 / 他 看 电视', 'he eats / he watches TV', '他 一边 吃 饭 ， 一边 看 电视', 'He watches TV while eating',
      'One subject, two actions at once.',
      '他 一边 吃 饭 ， 看 电视 一边', '一边 goes before each verb.', '他 吃 饭 一边 ， 看 电视 一边', '一边 goes before each verb, not after.',
      also=['他 一边 看 电视 ， 一边 吃 饭']),
    D('Both at once: cheap and tasty', '便宜 / 好吃', 'cheap / tasty', '又 便宜 又 好吃', 'Cheap and tasty', '又 A 又 B for two qualities.',
      '又 便宜 和 好吃', '和 does not join adjectives like this; repeat 又.', '便宜 又 好吃 又', '又 goes before each adjective.',
      also=['又 好吃 又 便宜']),
    D('Instant reaction: the moment I sat down, the boss called', '我 坐下 / 老板 打电话', 'I sit down / the boss calls', '我 一 坐下 ， 老板 就 打电话', 'The moment I sat down, the boss called',
      'The second subject goes before 就.',
      '我 一 坐下 ， 就 老板 打电话', '就 goes after the second subject.', '我 坐下 一 ， 老板 就 打电话', '一 goes before the first verb.',
      also=['我 一 坐下 ， 老板 就 打电话 来 了'], note='For one past event, 老板就打电话来了 sounds more natural.'),
)

chapter('Ba (把)', 'Subject + 把 + object + verb + result. Don’t end on a bare verb.',
    D('Use 把 on the door', '关 门', 'close the door', '把 门 关上', 'Shut the door', '把 + object + verb + result.',
      '把 门 关', '把 cannot end on a bare verb.', '关 把 门 上', '把 and the object come before the verb.'),
    D('Use 把: throw the trash away', '扔 垃圾', 'throw trash', '把 垃圾 扔掉', 'Throw the trash away', '掉 = gone. A result is needed.',
      '把 垃圾 扔', '把 cannot end on a bare verb.', '垃圾 把 扔掉', '把 goes before the object.', also=['把 垃圾 扔 了']),
    D('Use 把: I put the book on the table', '我 放 书 / 桌子 上', 'I put the book / on the table', '我 把 书 放 在 桌子 上', 'I put the book on the table',
      '把 + thing + 放在 + place.',
      '我 把 书 在 桌子 上 放', 'With 把 the place comes after the verb.', '我 放 把 书 在 桌子 上', '把 + thing comes before the verb.',
      also=['我 把 书 放 桌子 上']),
    D('Fix it: don’t end on a bare verb', '我 把 饭 吃', 'I ate the food', '我 把 饭 吃 完 了', 'I finished the food', 'Add a result: 吃完了.',
      '我 把 饭 完 吃 了', 'The result goes after the verb.', '我 吃 完 把 饭 了', '把 + object comes before the verb.',
      also=['我 把 饭 吃 了'], bad=True),
    D('With 把: I left my keys at home', '我 忘 了 钥匙', 'I forgot my keys', '我 把 钥匙 忘 在 家里 了', 'I left my keys at home', '把 + thing + 忘在 + place + 了.',
      '我 忘 把 钥匙 在 家里 了', '把 + thing comes before the verb.', '我 把 忘 在 家里 钥匙 了', 'The thing follows 把 directly.',
      also=['我 把 钥匙 忘 家里 了']),
    D('Ask it with 把', '你 做 完 作业 了 吗 ？', 'Did you finish your homework?', '你 把 作业 做 完 了 吗 ？', 'Have you finished your homework?',
      'The object moves before the verb with 把.',
      '你 做 完 把 作业 了 吗 ？', '把 + object comes before the verb.', '你 把 作业 做 吗 ？', '把 cannot end on a bare verb.',
      also=['你 把 作业 做 完 了 没有 ？']),
)

chapter('Common Mistakes', '问 is for questions, 如果 goes first, 给 + person + thing, no plain 是 before adjectives.',
    D('Fix it: it’s a request, not a question', '他 问 我 明天 去 那里', 'He asked me to go there tomorrow', '他 叫 我 明天 去 那里', 'He told me to go there tomorrow',
      '问 = ask a question. 叫 / 请 = ask someone to do something.',
      '他 说 我 明天 去 那里', 'This says “he said I’m going there tomorrow”.', '他 叫 去 那里 我 明天', 'The order is 叫 + person + action.',
      also=['他 让=ràng 我 明天 去 那里'], bad=True),
    D('Fix it: 如果 goes first', '我 明天 不 开车 如果 下雪', 'I won’t drive tomorrow if it snows', '如果 明天 下雪 ， 我 就 不 开车', 'If it snows tomorrow, I won’t drive',
      'Condition first, then the result with 就.',
      '如果 明天 下雪 ， 就 我 不 开车', '就 goes after the subject.', '明天 下雪 如果 ， 我 就 不 开车', '如果 goes before what it conditions.',
      also=['明天 如果 下雪 ， 我 就 不 开车'], bad=True,
      note='In casual speech the 如果 part is sometimes added afterwards (…如果下雪的话). Put it first.'),
    D('Say: the person who sells fruit', '人 / 卖 水果', 'person / sells fruit', '卖 水果 的 人', 'the person who sells fruit', 'Description + 的 before the noun.',
      '人 卖 水果 的', 'The description goes before the noun.', '卖 的 水果 人', '的 goes right before the noun being described.'),
    D('Fix the order: give me a glass of water', '给 一 杯 水 我', 'Give a glass of water me', '给 我 一 杯 水', 'Give me a glass of water', '给 + person + thing.',
      '我 给 一 杯 水', 'This says “I give a glass of water”.', '给 一 杯 我 水', 'The person comes right after 给.',
      also=['请 给 我 一 杯 水'], bad=True),
    D('Fix it: pick one pattern', '请 给 我 要 一 杯 水', 'Please give me want a glass of water', '请 给 我 一 杯 水', 'A glass of water, please', 'Either 请给我… or 我要…, never both.',
      '请 我 给 一 杯 水', 'The order is 请 + 给 + person + thing.', '请 要 给 我 一 杯 水', '要 does not belong in 请给我.',
      also=['我 要 一 杯 水'], bad=True),
    D('Say it as a plain statement', '我 是 很 高兴', 'I am very happy', '我 很 高兴', 'I’m happy', '很 + adjective, no 是.',
      '我 高兴 很', '很 goes before the adjective.', '我 很 高兴 是', '是 cannot end the sentence.',
      note='我是很高兴 is only right with stress: “I AM happy”.', bad=True),
)

chapter('Sentence-Final Particles', '吗 asks, 吧 suggests, 呢 bounces back, 啊 adds feeling, 而已 downplays, 的 assures.',
    D('Ask a yes/no question', '你 明天 有空', 'You’re free tomorrow', '你 明天 有空 吗 ？', 'Are you free tomorrow?', '吗 = yes/no.',
      '吗 你 明天 有空 ？', '吗 goes at the end.', '你 吗 明天 有空 ？', '吗 goes at the end.'),
    D('Soften it into a suggestion', '我们 走', 'We go', '我们 走 吧', 'Let’s go', '吧 = let’s / shall we.',
      '我们 走 吗 ？', 'This asks “are we going?”', '吧 我们 走', '吧 goes at the end.'),
    D('Bounce it back: and you?', '我 很 好 / 你', 'I’m good / you', '我 很 好 ， 你 呢 ？', 'I’m good, and you?', 'Name + 呢 = what about…?',
      '我 很 好 ， 你 吗 ？', '吗 needs a whole statement before it.', '我 很 好 ， 呢 你 ？', '呢 goes after 你.'),
    D('Add feeling: wow, so pretty!', '好 漂亮', 'So pretty', '好 漂亮 啊 ！', 'Wow, so pretty!', '啊 adds emotion.',
      '好 漂亮 吗 ？', 'This asks whether it is very pretty.', '好 吗 漂亮 ！', 'A particle goes at the end, not in the middle.'),
    D('Downplay it: that’s all', '我 只是 看看', 'I’m just looking', '我 只是 看看 而已', 'I’m only looking, that’s all', '而已 = nothing more.',
      '我 而已 只是 看看', '而已 goes at the end.', '我 只是 而已 看看', '而已 goes at the end.'),
    D('Say it’s certain: he’ll definitely come', '他 会 来', 'He will come', '他 会 来 的', 'He will come, for sure', '会…的 = I assure you.',
      '他 会 来 吗 ？', 'This asks whether he will come.', '他 会 来 吧', '吧 makes it a guess, not a promise.'),
)


def build():
    data = []
    for c, (title, core, drills) in enumerate(CHAPTERS, 1):
        items = []
        for n, d in enumerate(drills, 1):
            def row(s):
                return list(parse(s))
            bzh, bpy = parse(d['base'])
            tzh, tpy = parse(d['target'])
            items.append({'id': f'{c}.{n}', 'ask': d['instr'], 'base': [bzh, bpy, d['base_en']], 'bad': d['bad'],
                          'ans': [tzh, tpy, d['en']], 'wrong': [row(w) + [why] for w, why in d['wrong']],
                          'also': [row(a) for a in d['also']], 'rule': d['rule'], 'note': d['note']})
        data.append({'n': c, 'title': title, 'core': core, 'items': items})
    return data


if __name__ == '__main__':
    data = build()
    rows = ',\n'.join(json.dumps(c, ensure_ascii=False, separators=(',', ':')) for c in data)
    block = f'/* __PATTERN_START__ */\nconst CHAPTERS=[\n{rows}\n];\n/* __PATTERN_END__ */'
    text = PAGE.read_text()
    assert len(BLOCK.findall(text)) == 1, 'marker block missing from pattern-reflex.html'
    new = BLOCK.sub(lambda _: block, text)
    for name in ('study-room', 'stamp-notebook'):
        encoded = base64.b64encode((ART / f'{name}.webp').read_bytes()).decode('ascii')
        # Only replace the two named CSS properties. The UI stays hand-authored.
        prop = f'--{name}:'
        new, hits = re.subn(prop + r'.*;$', f'{prop}url("data:image/webp;base64,{encoded}");', new, flags=re.M)
        assert hits == 1, f'expected one {prop} property in {PAGE.name}'
    if '--check' in sys.argv:
        assert new == text, 'pattern-reflex.html is out of date: run scripts/pattern_reflex.py'
    else:
        PAGE.write_text(new)
    print(f'{len(data)} chapters, {sum(len(c["items"]) for c in data)} drills')
