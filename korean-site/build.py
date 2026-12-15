# -*- coding: utf-8 -*-
"""韩语站构建脚本：谚文引擎 + 活用生成 + 最长匹配切分 + 数据注入"""
import os, re, json, html, collections

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")

# ============================================================
# 一、谚文引擎：音节 = (初声, 中声, 终声) 三维坐标
# ============================================================
LEADS  = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"          # 19
VOWELS = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ"        # 21
TAILS  = "ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ"  # 27 (+空=28)

def is_hg(c):
    return 0xAC00 <= ord(c) <= 0xD7A3

def dc(c):
    o = ord(c) - 0xAC00
    return o // 588, (o % 588) // 28, o % 28

def cp(l, v, t):
    return chr(0xAC00 + (l * 21 + v) * 28 + t)

T_SS, T_N, T_L, T_B = 20, 4, 8, 17     # ㅆ ㄹ ㄴ ㅂ 终声值
T_G, T_D, T_M = 1, 7, 16              # ㄱ ㄷ ㅁ 终声值

def add_jong(syll, t):
    l, v, _ = dc(syll)
    return cp(l, v, t)

def drop_jong(syll):
    l, v, _ = dc(syll)
    return cp(l, v, 0)

# ============================================================
# 二、罗马字转写（拼写 + 连音/鼻音化近似，仅作读音提示）
# ============================================================
RR_LEAD = dict(zip(LEADS, ["g","kk","n","d","tt","r","m","b","pp","s","ss","","j","jj","ch","k","t","p","h"]))
RR_VOW  = dict(zip(VOWELS, ["a","ae","ya","yae","eo","e","yeo","ye","o","wa","wae","oe","yo","u","wo","we","wi","yu","eu","ui","i"]))
RR_TAIL = dict(zip(TAILS, ["k","k","k","n","n","n","t","l","k","m","l","l","l","p","l","m","p","p","t","t","ng","t","t","k","t","p","t"]))
TAIL_ONSET = {  # 连音时收音转化为下一音节初声
    "ㄱ":"ㄱ","ㄲ":"ㄲ","ㄴ":"ㄴ","ㄹ":"ㄹ","ㅁ":"ㅁ","ㅂ":"ㅂ","ㅅ":"ㅅ","ㅆ":"ㅆ",
    "ㄷ":"ㄷ","ㅈ":"ㅈ","ㅊ":"ㅊ","ㅌ":"ㅌ","ㅋ":"ㅋ","ㅍ":"ㅍ","ㄳ":"ㄱ","ㄵ":"ㄴ",
    "ㄶ":"ㄴ","ㄺ":"ㄱ","ㄻ":"ㅁ","ㄼ":"ㄹ","ㄽ":"ㄹ","ㄾ":"ㄹ","ㄿ":"ㅍ","ㅀ":"ㄹ",
}
TAIL_NASAL = {"ㄱ":"ng","ㄲ":"ng","ㄷ":"n","ㅅ":"n","ㅆ":"n","ㅈ":"n","ㅊ":"n","ㅌ":"n","ㅎ":"n","ㅂ":"m","ㅍ":"m","ㄳ":"n","ㅄ":"m"}

def romanize(word):
    out = []
    n = len(word)
    for i, c in enumerate(word):
        if not is_hg(c):
            out.append(c)
            continue
        l, v, t = dc(c)
        lead = RR_LEAD[LEADS[l]]
        if i > 0 and l == LEADS.index("ㅇ"):          # 连音：前音节收音挪入
            prev = word[i-1]
            if is_hg(prev):
                pt = dc(prev)[2]
                if pt and TAILS[pt-1] in TAIL_ONSET:
                    lead = RR_LEAD[TAIL_ONSET[TAILS[pt-1]]]
        tail_s = ""
        if t:
            key = TAILS[t-1]
            nxt = word[i+1] if i+1 < n else ""
            if nxt and is_hg(nxt):
                nl = dc(nxt)[0]
                if nl in (LEADS.index("ㄴ"), LEADS.index("ㅁ")) and key in TAIL_NASAL:
                    tail_s = TAIL_NASAL[key]
                elif nl == LEADS.index("ㅇ"):
                    tail_s = ""                        # 收音已转移
                else:
                    tail_s = RR_TAIL[key]
            else:
                tail_s = RR_TAIL[key]
        out.append(lead + RR_VOW[VOWELS[v]] + tail_s)
    return "".join(out)

# ============================================================
# 三、词典加载：ko|zh|tier|pos（罗马字自动生成）
# ============================================================
WORD = {}
def load_words(path):
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        p = [x.strip() for x in line.split("|")]
        ko, zh = p[0], p[1]
        tier = int(p[2]) if len(p) > 2 and p[2].isdigit() else 5
        pos = p[3] if len(p) > 3 else ""
        if ko not in WORD:
            WORD[ko] = [ko, zh, tier, pos, romanize(ko)]

for fn in sorted(os.listdir(DATA)):
    if fn.startswith("words") and fn.endswith(".txt"):
        load_words(os.path.join(DATA, fn))

EXTRA = json.load(open(os.path.join(DATA, "extra.json"), encoding="utf-8"))
for k, v in EXTRA.items():
    if k not in WORD:
        WORD[k] = [k, v, 0, "表达", romanize(k)]

# ============================================================
# 四、活用引擎
# ============================================================
IRREG = {
    "춥다":"bu","덥다":"bu","어렵다":"bu","쉽다":"bu","반갑다":"bu","가깝다":"bu",
    "맵다":"bu","아름답다":"bu","무겁다":"bu","가볍다":"bu","뜨겁다":"bu","차갑다":"bu",
    "시끄럽다":"bu","더럽다":"bu","눕다":"bu","급하다":"bu",
    "돕다":"bo","곱다":"bo",
    "듣다":"d","걷다":"d","묻다":"d",
    "모르다":"ru","빠르다":"ru","부르다":"ru","고르다":"ru","다르다":"ru","목마르다":"ru",
    "짓다":"s","낫다":"s",
    "그렇다":"h","이렇다":"h","저렇다":"h","어떻다":"h","하얗다":"h",
    "쓰다":"eu","크다":"eu","아프다":"eu","슬프다":"eu","배고프다":"eu",
    "바쁘다":"eu","예쁘다":"eu","기쁘다":"eu","나쁘다":"eu",
    "살다":"l","알다":"l","멀다":"l","만들다":"l","팔다":"l","놀다":"l","울다":"l",
    "불다":"l","달다":"l","들다":"l","걸다":"l",
}

VOW_MERGE = {   # (词干末元音字母, 语尾元音字母) -> 合并元音
    ("ㅏ","ㅏ"):"ㅏ", ("ㅓ","ㅓ"):"ㅓ", ("ㅗ","ㅏ"):"ㅘ", ("ㅜ","ㅓ"):"ㅝ",
    ("ㅣ","ㅓ"):"ㅕ", ("ㅐ","ㅓ"):"ㅐ", ("ㅔ","ㅓ"):"ㅔ", ("ㅚ","ㅓ"):"ㅙ",
    ("ㅚ","ㅏ"):"ㅙ", ("ㅘ","ㅏ"):"ㅘ", ("ㅝ","ㅓ"):"ㅝ", ("ㅕ","ㅓ"):"ㅕ", ("ㅑ","ㅏ"):"ㅑ",
}

def harmony(stem, skip_last=False):
    s = stem[:-1] if skip_last else stem
    for c in reversed(s):
        if is_hg(c):
            v = VOWELS[dc(c)[1]]
            if v == "ㅡ":
                continue
            if v in ("ㅏ", "ㅗ", "ㅘ", "ㅙ"):
                return "ㅏ"
            return "ㅓ"
    return "ㅓ"

def merge_vowel(stem, sv):
    l, v, t = dc(stem[-1])
    key = (VOWELS[v], sv)
    if key in VOW_MERGE:
        return stem[:-1] + cp(l, VOWELS.index(VOW_MERGE[key]), 0)
    return stem + cp(LEADS.index("ㅇ"), VOWELS.index(sv), 0)

def aeo(stem, ircls, past):
    """아/어（母音语尾）骨架"""
    if stem.endswith("하"):
        return stem[:-1] + ("했" if past else "해")
    hv = "ㅓ" if stem in ("가깝", "아름답", "반갑") else harmony(stem, ircls == "ru")
    sv = "ㅏ" if hv == "ㅏ" else "ㅓ"                   # 字母级元音
    svs = "아" if hv == "ㅏ" else "어"                 # 音节级
    if ircls in ("bu", "bo"):
        l, v, t = dc(stem[-1])
        base = stem[:-1] + cp(l, v, 0) + ("우" if ircls == "bu" else "오")
        m = merge_vowel(base, sv)
        return (m[:-1] + add_jong(m[-1], T_SS)) if past else m
    if ircls == "d":
        l, v, t = dc(stem[-1])
        s2 = stem[:-1] + cp(l, v, T_L)
        return s2 + ("았" if sv == "ㅏ" else "었") if past else s2 + svs
    if ircls == "ru":
        l, v, t = dc(stem[-2])
        s2 = stem[:-2] + cp(l, v, T_L)
        rv = cp(LEADS.index("ㄹ"), VOWELS.index(sv), 0)
        return s2 + (add_jong(rv, T_SS) if past else rv)
    if ircls == "s":
        l, v, t = dc(stem[-1])
        s2 = stem[:-1] + cp(l, v, 0)
        return s2 + ("았" if sv == "ㅏ" else "었") if past else s2 + svs   # ㅅ脱落后不合并
    if ircls == "h":
        l, v, t = dc(stem[-1])
        nv = "ㅐ" if VOWELS[v] == "ㅓ" else "ㅒ"
        s2 = stem[:-1] + cp(l, VOWELS.index(nv), 0)
        return (s2[:-1] + add_jong(s2[-1], T_SS)) if past else s2
    if ircls == "eu":
        l, v, t = dc(stem[-1])
        if past:
            return stem[:-1] + cp(l, VOWELS.index(sv), T_SS)
        return stem[:-1] + cp(l, VOWELS.index(sv), 0)
    if dc(stem[-1])[2] == 0:      # 开音节
        m = merge_vowel(stem, sv)
        return (m[:-1] + add_jong(m[-1], T_SS)) if past else m
    return stem + ("았" if sv == "ㅏ" else "었") if past else stem + svs   # 闭音节

def adnom(stem, ircls):
    """冠形形 -은/ㄴ（形容词现在 / 动词过去）"""
    if stem.endswith("하"):
        return stem[:-1] + add_jong("하", T_N)
    t = dc(stem[-1])[2]
    if ircls in ("bu", "bo"):
        l, v, _ = dc(stem[-1])
        return stem[:-1] + cp(l, v, 0) + "운"
    if ircls == "h":
        l, v, _ = dc(stem[-1])
        return stem[:-1] + cp(l, v, T_N)
    if ircls == "s":
        l, v, _ = dc(stem[-1])
        return stem[:-1] + cp(l, v, 0) + "은"
    if ircls == "d":
        l, v, _ = dc(stem[-1])
        return stem[:-1] + cp(l, v, T_L) + "은"
    if t == T_L:                   # ㄹ 脱落 + ㄴ
        l, v, _ = dc(stem[-1])
        return stem[:-1] + cp(l, v, T_N)
    if t == 0:
        l, v, _ = dc(stem[-1])
        return stem[:-1] + cp(l, v, T_N)
    return stem + "은"

def verb_forms(base, pos):
    stem = base[:-1]
    ircls = IRREG.get(base)
    is_v = (pos == "动")
    a = aeo(stem, ircls, False)
    p = aeo(stem, ircls, True)
    stem_l = stem
    t = dc(stem[-1])[2]
    eo = "" if (t == 0 or t == T_L) else "으"
    out = []

    # 해요 体 + 아/어 系列
    out += [a+"요", a, a+"서", a+"도", a+"야", a+"야?", a+" 주세요", a+"야 해요",
            a+"야 돼요", a+"서요", a+"?", a+" 보세요"]
    # 과거
    out += [p+"어요", p+"다", p+"습니다", p+"지만", p+"는데", p+"네요", p+"어?",
            p+"어서", p+"는데요", p+"지요"]
    # 합니다 体（现在）
    if t == 0:
        out += [stem[:-1] + add_jong(stem[-1], T_B) + "니다",
                stem[:-1] + add_jong(stem[-1], T_B) + "니까"]
    elif t == T_L:
        out += [stem[:-1] + add_jong(drop_jong(stem[-1]), T_B) + "니다",
                stem[:-1] + add_jong(drop_jong(stem[-1]), T_B) + "니까"]
    else:
        out += [stem + "습니다", stem + "습니까"]
    # 冠形形
    out.append(adnom(stem, ircls))
    if is_v:
        out.append(stem_l + "는")                       # 动词现在冠形
        out.append(adnom(stem, ircls) + "데")           # 过去+데
    else:
        out.append(adnom(stem, ircls) + "데요")         # 形容词 -ㄴ데요
        out.append(adnom(stem, ircls) + "데")
    # 辅音语尾
    out += [stem+"고", stem+"고요", stem+"지만", stem+"네요", stem+"지요",
            stem+"거든요", stem+"잖아요", stem+"는데요", stem+"게"]
    # (으) 系列
    seyo = (l_drop(stem) + "세요") if t == T_L else (stem + eo + "세요")
    myeoneo = stem + "면" if t == T_L else stem + eo + "면"
    myeoneoyo = stem + "면요" if t == T_L else stem + eo + "면요"
    myeonseo = stem + "면서" if t == T_L else stem + eo + "면서"
    nikka = l_drop(stem) + "니까" if t == T_L else stem + eo + "니까"
    if is_v:
        out += [seyo, stem + "지 마세요", myeoneo, myeoneoyo, myeonseo, nikka]
        out.append(stem + eo + "려고")
        out.append(stem + eo + "려고 해요")
        out.append(stem + eo + "려고 하세요")
        out.append(stem + eo + "려고 하는데요")
        out.append(stem + eo + "십시오")
        if t == 0:
            out.append(stem[:-1] + add_jong(stem[-1], T_B) + "시다")
        elif t == T_L:
            out.append(stem[:-1] + add_jong(drop_jong(stem[-1]), T_B) + "시다")
        else:
            out.append(stem + "읍시다")
    else:
        out += [myeoneo, myeoneoyo]
    # (으)ㄹ 系列
    if t == T_L:
        out += [stem+"까요", stem+"게요", stem, stem+" 거예요", stem+" 거야",
                stem+" 수 있어요", stem+" 수 없어요", stem+" 수 있습니다",
                stem+"래요", stem+"걸"]
    else:
        ls = stem[:-1] + add_jong(stem[-1], T_L)
        out += [ls+"까요", ls+"게요", ls, ls+" 거예요", ls+" 거야",
                ls+" 수 있어요", ls+" 수 없어요", ls+" 수 있습니다", ls+"래요"]
    # -겠-
    out += [stem+"겠어요", stem+"겠습니다", stem+"겠어", stem+"겠네요", stem+"겠지요"]
    # 否定
    out += [stem+"지 않아요", stem+"지 않습니다", stem+"지 않았어요",
            stem+"지 않다", stem+"지 않아", stem+"지 않아?"]
    if is_v:
        out += [stem+"고 있어요", stem+"고 있습니다",
                stem+"고 싶어요", stem+"고 싶습니다", stem+"고 싶다", stem+"고 싶어"]
    return out

def l_drop(stem):
    if dc(stem[-1])[2] == T_L:
        return stem[:-1] + drop_jong(stem[-1])
    return stem

# -시- 缩约等引擎覆盖不了的词，手动补
MANUAL = {
    "계시다": ["계세요", "계셨어요", "계십니다", "계시네요", "계시지요", "계시거든요", "계시잖아요", "계신", "계시는데"],
    "드시다": ["드세요", "드셨어요", "드십니다", "드시네요", "드시지요", "드시거든요", "드시잖아요", "드시는", "드시는데"],
}

# ============================================================
# 五、形态归并表
# ============================================================
FORMS = {}
def add_form(form, base):
    if not form or form in WORD or form in FORMS:
        return
    if "?" in form:
        return
    if base in WORD:
        FORMS[form] = base

for base in MANUAL:                       # 例外词（-시- 缩约）优先注册，避免被规则形挤掉
    if base in WORD:
        for f in MANUAL[base]:
            add_form(f, base)

for rec in list(WORD.values()):
    base, pos = rec[0], rec[3]
    if pos in ("动", "形") and base.endswith("다") and len(base) > 1 and all(is_hg(c) for c in base[:-1]):
        for f in verb_forms(base, pos):
            add_form(f, base)

# 아니다
for f in ["아니에요","아닙니다","아니야","아니었어요","아닌데요","아니거든요",
          "아니니까","아닌가요","아니지요","아니네요","아니다","아니에요?"]:
    add_form(f.rstrip("?"), "아니다")
add_form("왜요", "왜")

# ============================================================
# 六、名词 + 助词 / 系词 复合
# ============================================================
PART_V = ["는","가","를","로","와","랑","야","나","네","처럼"]
PART_C = ["은","이","을","으로","과","이랑","이야","이나","이라"]
PART_BOTH = ["도","만","에","에서","에게","한테","부터","까지","처럼","보다","의",
             "밖에","에서는","에게는","에는","에서도","에게도","에도","보다는","만은"]
COP_V = ["예요","입니다","입니까","야","지요","네요","세요","였어요","이네요? drop","이시네요"]
COP_C = ["이에요","입니다","입니까","이야","이지요","이네요","이세요","이었어요",
         "이지만","이니까","이거든요","이면서","이요"]

for ko, rec in list(WORD.items()):
    pos = rec[3]
    if pos not in ("名", "代", "数", "量"):
        continue
    if not ko or not all(is_hg(c) for c in ko):
        continue
    t = dc(ko[-1])[2]
    vowel = (t == 0)
    for p in PART_BOTH + (PART_V if vowel else PART_C):
        if t == T_L and p == "으로":
            p = "로"
        add_form(ko + p, ko)
    cops = COP_V if vowel else COP_C
    for p in cops:
        if "?" in p:
            continue
        add_form(ko + p, ko)

# ============================================================
# 七、故事切分（最长匹配）
# ============================================================
MATCH = {k: k for k in WORD}
MATCH.update(FORMS)
MAXLEN = max(len(k) for k in MATCH)
PUNCT = set(" \t\r\n、。·…？！!?，,．「」『』（）()［］[]：:；;~-—/'\"“”")

def esc(t):
    return html.escape(t, quote=False)

def match_at(text, i):
    rem = len(text) - i
    for n in range(min(MAXLEN, rem), 0, -1):
        surface = text[i:i+n]
        if surface in MATCH:
            return MATCH[surface], n
    return None, 0

def highlight(text):
    out = []
    i = 0
    while i < len(text):
        c = text[i]
        if not is_hg(c) or c in PUNCT:
            out.append(esc(c))
            i += 1
            continue
        base_key, n = match_at(text, i)
        if base_key:
            surface = text[i:i+n]
            rec = WORD[base_key]
            tier = rec[2]
            out.append('<span class="w t%d" data-w="%s">%s</span>' %
                       (tier if 1 <= tier <= 4 else 0, esc(rec[0]), esc(surface)))
            i += n
        else:
            j = i
            while j < len(text) and is_hg(text[j]):
                j += 1
            out.append(esc(text[i:j]))
            i = j
    return "".join(out)

chapters = []
story_cover = collections.defaultdict(set)
total_tokens = 0
for fn in sorted(os.listdir(os.path.join(DATA, "story"))):
    if not fn.endswith(".txt"):
        continue
    cid = fn[:-4]
    text = open(os.path.join(DATA, "story", fn), encoding="utf-8").read()
    lines = text.split("\n")
    title = lines[0].replace("Title:", "", 1).strip()
    intro = lines[1].replace("Intro:", "", 1).strip() if len(lines) > 1 else ""
    body = [l for l in lines[2:] if l.strip()]
    paras, core = [], set()
    ntok = 0
    for para in body:
        i = 0
        while i < len(para):
            if not is_hg(para[i]):
                i += 1
                continue
            base_key, n = match_at(para, i)
            if base_key:
                ntok += 1
                story_cover[base_key].add(cid)
                if WORD[base_key][2] <= 4:
                    core.add(WORD[base_key][0])
                i += n
            else:
                j = i
                while j < len(para) and is_hg(para[j]):
                    j += 1
                i = j
        paras.append(highlight(para))
    chapters.append({"id": cid, "title": title, "intro": intro, "paras": paras,
                     "group": "情景对话 · 生活在首尔的韩语",
                     "core": sorted(core), "ntok": ntok})
    total_tokens += ntok

# ============================================================
# 八、词表行与统计
# ============================================================
coreVocab = sum(1 for k in WORD if WORD[k][2] <= 3)
covered_core = [k for k in WORD if WORD[k][2] <= 3 and k in story_cover]
word_rows = []
for k in WORD:
    rec = WORD[k]
    cov = story_cover.get(k, set())
    first, cnt = "", 0
    if cov:
        order = [c["id"] for c in chapters]
        first = sorted(cov, key=lambda x: order.index(x))[0]
        cnt = len(cov)
    word_rows.append([rec[0], rec[1], rec[2], rec[3], first, cnt, rec[4]])

phonetics = json.load(open(os.path.join(DATA, "phonetics.json"), encoding="utf-8"))
grammar = json.load(open(os.path.join(DATA, "grammar.json"), encoding="utf-8"))
phon_rules = sum(len(cat["rules"]) for cat in phonetics)
grammar_cards = (len(grammar["groups"]) + len(grammar["irregulars"]) +
                 len(grammar["tenses"]) + len(grammar["gender"]) + len(grammar["struct"]))

data = {
    "stats": {
        "words": len(WORD), "phonRules": phon_rules, "grammarCards": grammar_cards,
        "chapters": len(chapters), "tokens": total_tokens,
        "coreVocab": coreVocab, "covered": len(covered_core),
        "coveredPct": round(len(covered_core) / coreVocab * 100) if coreVocab else 0,
        "forms": len(FORMS),
    },
    "phonetics": phonetics,
    "grammar": grammar,
    "extra": EXTRA,
    "chapters": chapters,
    "words": word_rows,
}

DATA_JS = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
tpl = open(os.path.join(BASE, "template.html"), encoding="utf-8").read()
out = tpl.replace("__DATA__", DATA_JS)
with open(os.path.join(BASE, "index.html"), "w", encoding="utf-8") as f:
    f.write(out)
print("index.html:", len(out), "bytes")
print("stats:", data["stats"])
print("MATCH entries:", len(MATCH), "| max len:", MAXLEN)
for c in chapters:
    print(" ", c["id"], c["title"], "| tokens:", c["ntok"], "| core:", len(c["core"]))
