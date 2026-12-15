import os, re, json, html, collections

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")

# ---------- load words ----------
WORD = {}          # lower -> [word, zh, tier, pos]
with open(os.path.join(DATA, "words.txt"), encoding="utf-8") as f:
    for line in f:
        line = line.rstrip("\n")
        if not line.strip():
            continue
        parts = line.split("|")
        w = parts[0].strip()
        zh = parts[1].strip() if len(parts) > 1 else ""
        tier = int(parts[2]) if len(parts) > 2 and parts[2].strip().isdigit() else 5
        pos = parts[3].strip() if len(parts) > 3 else ""
        WORD[w.lower()] = [w, zh, tier, pos]

# ---------- extra story-word glosses ----------
EXTRA = json.load(open(os.path.join(DATA, "extra.json"), encoding="utf-8"))
for k, v in EXTRA.items():
    if k.lower() not in WORD:
        WORD[k.lower()] = [k, v, 0, "助"]

# ---------- Indonesian de-affixation stemmer ----------
# prefixes: (prefix, letters to try restoring in front of the remainder)
PRES = [
    ("menge", [""]),
    ("meng",  ["", "k"]),
    ("meny",  ["s"]),
    ("mem",   ["", "p"]),
    ("men",   ["", "t"]),
    ("me",    [""]),
    ("peng",  ["", "k"]),
    ("peny",  ["s"]),
    ("pem",   ["", "p"]),
    ("pen",   ["", "t"]),
    ("per",   [""]),
    ("pe",    [""]),
    ("bel",   [""]),
    ("ber",   [""]),
    ("be",    [""]),
    ("ter",   [""]),
    ("te",    [""]),
    ("di",    [""]),
    ("ke",    [""]),
    ("se",    [""]),
]
SUFS = ["nya", "lah", "kah", "pun", "kan", "an", "mu", "ku", "i"]

def transforms(x):
    out = []
    for s in SUFS:
        if x.endswith(s) and len(x) - len(s) >= 3:
            out.append(x[:-len(s)])
    for pre, restores in PRES:
        if x.startswith(pre) and len(x) - len(pre) >= 3:
            r = x[len(pre):]
            out.append(r)
            for L in restores:
                if L:
                    out.append(L + r)
    if "-" in x:
        p = x.split("-")
        if len(p) == 2 and p[0] == p[1] and len(p[0]) >= 3:
            out.append(p[0])
    return out

def stem(tok):
    """BFS: exact -> depth1 -> depth2 -> depth3; first hit in WORD wins."""
    t = tok.lower()
    if t in WORD:
        return WORD[t][0]
    frontier = [t]
    seen = {t}
    for _ in range(3):
        nxt = []
        for x in frontier:
            for y in transforms(x):
                if y not in seen:
                    seen.add(y)
                    if y in WORD:
                        return WORD[y][0]
                    nxt.append(y)
        frontier = nxt
    return None

# ---------- load phonetics & grammar ----------
phonetics = json.load(open(os.path.join(DATA, "phonetics.json"), encoding="utf-8"))
grammar = json.load(open(os.path.join(DATA, "grammar.json"), encoding="utf-8"))

# ---------- story ----------
TOKEN_RE = re.compile(r"[A-Za-z]+(?:-[A-Za-z]+)*")
def esc(t):
    return html.escape(t, quote=False)

def highlight(text):
    def repl(m):
        tok = m.group(0)
        base = stem(tok)
        if base:
            rec = WORD[base.lower()]
            tier = rec[2]
            if 1 <= tier <= 4:
                return '<span class="w t%d" data-w="%s">%s</span>' % (tier, base, tok)
            return '<span class="w t0" data-w="%s">%s</span>' % (base, tok)
        return tok
    return TOKEN_RE.sub(repl, esc(text))

chapters = []
story_cover = collections.defaultdict(set)
total_tokens = 0
for fn in sorted(os.listdir(os.path.join(DATA, "story"))):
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
        toks = TOKEN_RE.findall(para)
        ntok += len(toks)
        for tk in toks:
            b = stem(tk)
            if b:
                story_cover[b.lower()].add(cid)
                if WORD[b.lower()][2] <= 4:
                    core.add(b)
        paras.append(highlight(para))
    chapters.append({"id": cid, "title": title, "intro": intro, "paras": paras,
                     "group": "情景对话 · Percakapan sehari-hari",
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
    word_rows.append([rec[0], rec[1], rec[2], rec[3], first, cnt])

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

# ---------- coverage check: unhighlighted tokens in stories ----------
missing = collections.Counter()
for fn in sorted(os.listdir(os.path.join(DATA, "story"))):
    text = open(os.path.join(DATA, "story", fn), encoding="utf-8").read()
    for para in [l for l in text.split("\n")[2:] if l.strip()]:
        for tk in TOKEN_RE.findall(para):
            if not stem(tk):
                missing[tk] += 1
if missing:
    print("tokens with no dict match:", dict(missing))
else:
    print("all story tokens covered")
