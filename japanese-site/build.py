import os, re, json, html, collections

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")

# ---------- load words: ja|zh|tier|pos|reading ----------
WORD = {}          # lower surface -> [surface, zh, tier, pos, reading]
with open(os.path.join(DATA, "words.txt"), encoding="utf-8") as f:
    for line in f:
        line = line.rstrip("\n")
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = line.split("|")
        ja = parts[0].strip()
        zh = parts[1].strip() if len(parts) > 1 else ""
        tier = int(parts[2]) if len(parts) > 2 and parts[2].strip().isdigit() else 5
        pos = parts[3].strip() if len(parts) > 3 else ""
        reading = parts[4].strip() if len(parts) > 4 and parts[4].strip() else ja
        WORD[ja.lower()] = [ja, zh, tier, pos, reading]

# ---------- extra story glosses ----------
EXTRA = json.load(open(os.path.join(DATA, "extra.json"), encoding="utf-8"))
for k, v in EXTRA.items():
    if k.lower() not in WORD:
        WORD[k.lower()] = [k, v, 0, "表达", k]

# ---------- generate inflected forms -> dictionary base ----------
FORMS = {}
def add_form(form, base):
    if not form:
        return
    fk, bk = form.lower(), base.lower()
    if bk in WORD and fk not in WORD:
        FORMS[fk] = bk

GODAN = {
    "う": ("い", "わ", "お", "える", "って", "った"),
    "つ": ("ち", "た", "と", "てる", "って", "った"),
    "る": ("り", "ら", "ろ", "れる", "って", "った"),
    "む": ("み", "ま", "も", "める", "んで", "んだ"),
    "ぶ": ("び", "ば", "ぼ", "べる", "んで", "んだ"),
    "ぬ": ("に", "な", "の", "ねる", "んで", "んだ"),
    "く": ("き", "か", "こ", "ける", "いて", "いた"),
    "ぐ": ("ぎ", "が", "ご", "げる", "いで", "いだ"),
    "す": ("し", "さ", "そ", "せる", "して", "した"),
}

def verb_forms(base, pos):
    out = []
    if pos == "动一" and base.endswith("る"):
        s = base[:-1]
        out = [s+"ます", s+"ました", s+"ません", s+"ませんでした",
               s+"て", s+"た", s+"ない", s+"なかった", s+"よう", s+"られる",
               s+"ますか", s+"ましたか", s+"ませんか"]
    elif pos == "动サ":
        pre = base[:-2] if base.endswith("する") else base
        out = [pre+"します", pre+"しました", pre+"しません", pre+"しませんでした",
               pre+"して", pre+"した", pre+"しない", pre+"しなかった", pre+"しよう", pre+"できる",
               pre+"しますか", pre+"しましたか", pre+"しませんか"]
    elif pos == "动カ":
        out = ["来ます", "来ました", "来ません", "来ませんでした", "来て", "来た",
               "来ない", "来なかった", "来よう", "来られる", "来ますか", "来ませんか",
               "きます", "きました", "きて", "きた", "こない", "こなかった"]
    elif pos == "动五" and base:
        last = base[-1]
        if base == "ある":
            out = ["あります", "ありました", "ありません", "ありませんでした", "あって", "あった",
                   "ない", "なかった", "あろう", "ありますか", "ありませんか"]
        elif last in GODAN:
            i, a, o, pot, te, ta = GODAN[last]
            s = base[:-1]
            if base == "行く":
                te, ta = "行って", "行った"
            out = [s+i+"ます", s+i+"ました", s+i+"ません", s+i+"ませんでした",
                   s+te, s+ta, s+a+"ない", s+a+"なかった", s+o+"う", s+pot,
                   s+i+"ますか", s+i+"ましたか", s+i+"ませんか"]
    if out:
        masu = out[0]
        if masu.endswith("ます"):
            out += [masu[:-2]+"ましょう", masu[:-2]+"ましょうか"]
        if len(out) > 5:
            out.append(out[5]+"り")
    return out

def adj_forms(base):
    if not base.endswith("い"):
        return []
    # いい and かっこいい use よかった/よくない rather than いかった/いくない.
    s = base[:-2] + "よ" if base.endswith("いい") else base[:-1]
    return [s+"くて", s+"かった", s+"くない", s+"くなかった",
            s+"くありません", s+"くありませんでした", s+"かったです", s+"くないです"]

for rec in list(WORD.values()):
    base, pos = rec[0], rec[3]
    if pos in ("动一", "动五", "动サ", "动カ"):
        for form in verb_forms(base, pos):
            add_form(form, base)
    elif pos == "形":
        for form in adj_forms(base):
            add_form(form, base)

# Manual high-frequency compounds and humble/polite forms used in the dialogues.
for form, base in {
    "聞き取れない": "聞き取る",
    "眠れませんでした": "眠る",
    "眠れました": "眠る",
    "みます": "てみる",
    "話せる": "話す",
    "話せます": "話す",
    "払えます": "払う",
    "払えますか": "払う",
    "使えます": "使う",
    "使えますか": "使う",
    "買えます": "買う",
    "買えますか": "買う",
    "作れます": "作る",
    "食べられません": "食べる",
    "食べられます": "食べる",
    "来たい": "来る",
    "行きたい": "行く",
    "帰りたい": "帰る",
    "見たい": "見る",
    "買いたい": "買う",
    "飲みたい": "飲む",
    "食べたい": "食べる",
    "したい": "する",
    "勉強したい": "勉強する",
    "あります": "ある",
    "ありません": "ある",
}.items():
    add_form(form, base)

# ---------- load phonetics & grammar ----------
phonetics = json.load(open(os.path.join(DATA, "phonetics.json"), encoding="utf-8"))
grammar = json.load(open(os.path.join(DATA, "grammar.json"), encoding="utf-8"))

# ---------- longest-match story segmentation ----------
MATCH = {k: k for k in WORD}
MATCH.update(FORMS)
MAXLEN = max(len(k) for k in MATCH)
ASCII_RE = re.compile(r"[A-Za-z0-9]+(?:[._+\-][A-Za-z0-9]+)*")
PUNCT = set(" \t\r\n、。・…？！!?，．,．「」『』（）()［］[]：:；;〜～—ー-+/")

def esc(t):
    return html.escape(t, quote=False)

def match_at(text, i):
    """Return (base record key, surface length) for longest dictionary match."""
    rem = len(text) - i
    for n in range(min(MAXLEN, rem), 0, -1):
        surface = text[i:i+n]
        key = surface.lower()
        if key in MATCH:
            return MATCH[key], n
    return None, 0

def highlight(text):
    out = []
    i = 0
    while i < len(text):
        m = ASCII_RE.match(text, i)
        if m:
            surface = m.group(0)
            key = surface.lower()
            if key in MATCH:
                base_key = MATCH[key]
                rec = WORD[base_key]
                tier = rec[2]
                out.append('<span class="w t%d" data-w="%s">%s</span>' %
                           (tier if tier <= 4 else 0, esc(rec[0]), esc(surface)))
            else:
                out.append(esc(surface))
            i = m.end()
            continue
        base_key, n = match_at(text, i)
        if base_key:
            surface = text[i:i+n]
            rec = WORD[base_key]
            tier = rec[2]
            out.append('<span class="w t%d" data-w="%s">%s</span>' %
                       (tier if tier <= 4 else 0, esc(rec[0]), esc(surface)))
            i += n
        else:
            out.append(esc(text[i]))
            i += 1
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
    paras = []
    core = set()
    ntok = 0
    for para in body:
        i = 0
        while i < len(para):
            m = ASCII_RE.match(para, i)
            if m:
                key = m.group(0).lower()
                if key in MATCH:
                    base_key = MATCH[key]
                    ntok += 1
                    story_cover[base_key].add(cid)
                    if WORD[base_key][2] <= 4:
                        core.add(WORD[base_key][0])
                i = m.end()
                continue
            base_key, n = match_at(para, i)
            if base_key:
                ntok += 1
                story_cover[base_key].add(cid)
                if WORD[base_key][2] <= 4:
                    core.add(WORD[base_key][0])
                i += n
            else:
                i += 1
        paras.append(highlight(para))
    chapters.append({"id": cid, "title": title, "intro": intro, "paras": paras,
                     "group": "情景对话 · 日常を生きる日本語",
                     "core": sorted(core), "ntok": ntok})
    total_tokens += ntok

# ---------- word rows ----------
coreVocab = sum(1 for k in WORD if WORD[k][2] <= 3)
covered_core = [k for k in WORD if WORD[k][2] <= 3 and k in story_cover]
word_rows = []
for k in WORD:
    rec = WORD[k]
    cov = story_cover.get(k, set())
    first = ""
    cnt = 0
    if cov:
        order = [c["id"] for c in chapters]
        first = sorted(cov, key=lambda x: order.index(x))[0]
        cnt = len(cov)
    word_rows.append([rec[0], rec[1], rec[2], rec[3], first, cnt, rec[4]])

# ---------- stats ----------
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
print("chapters:", [c["title"] for c in chapters])
print("covered core words in stories:", len(covered_core), "/", coreVocab)
