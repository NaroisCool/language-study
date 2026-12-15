import os, re, json, html, collections

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")

# ---------- load words ----------
words = []
gloss = {}
for line in open(os.path.join(DATA, "words_merged.txt"), encoding="utf-8"):
    w, g = line.rstrip("\n").split("|", 1)
    words.append(w)
    gloss[w] = g
W = set(words)
WL = {w.lower(): w for w in W}

def tier_of(i):
    return 1 if i < 500 else 2 if i < 1000 else 3 if i < 1500 else 4 if i < 2000 else 5

WT = {w: tier_of(i) for i, w in enumerate(words)}

IRREG = {
"was":"be","were":"be","am":"be","is":"be","are":"be","been":"be","being":"be",
"has":"have","had":"have","having":"have","does":"do","did":"do","done":"do","doing":"do",
"said":"say","says":"say","saying":"say","went":"go","gone":"go","goes":"go","going":"go",
"came":"come","comes":"come","coming":"come","became":"become","becomes":"become","becoming":"become",
"took":"take","taken":"take","takes":"take","taking":"take","saw":"see","seen":"see","sees":"see","seeing":"see",
"knew":"know","known":"know","knows":"know","knowing":"know","thought":"think","thinks":"think","thinking":"think",
"found":"find","finds":"find","finding":"find","gave":"give","given":"give","gives":"give","giving":"give",
"told":"tell","tells":"tell","telling":"tell","felt":"feel","feels":"feel","feeling":"feel",
"left":"leave","leaves":"leave","leaving":"leave","kept":"keep","keeps":"keep","keeping":"keep",
"began":"begin","begun":"begin","begins":"begin","beginning":"begin","brought":"bring","brings":"bring","bringing":"bring",
"happened":"happen","happens":"happen","happening":"happen","wrote":"write","writes":"write","writing":"write","written":"write",
"sat":"sit","sits":"sit","sitting":"sit","stood":"stand","stands":"stand","standing":"stand",
"lost":"lose","loses":"lose","losing":"lose","paid":"pay","pays":"pay","paying":"pay",
"met":"meet","meets":"meet","meeting":"meet","learned":"learn","learns":"learn","learning":"learn","learnt":"learn",
"led":"lead","leads":"lead","leading":"lead","understood":"understand","understands":"understand","understanding":"understand",
"spoke":"speak","spoken":"speak","speaks":"speak","speaking":"speak","spent":"spend","spends":"spend","spending":"spend",
"grew":"grow","grown":"grow","grows":"grow","growing":"grow","won":"win","wins":"win","winning":"win",
"died":"die","dies":"die","dying":"die","fell":"fall","fallen":"fall","falls":"fall","falling":"fall",
"caught":"catch","catches":"catch","catching":"catch","drew":"draw","drawn":"draw","draws":"draw","drawing":"draw",
"chose":"choose","chosen":"choose","chooses":"choose","choosing":"choose","drove":"drive","driven":"drive","drives":"drive","driving":"drive",
"wore":"wear","worn":"wear","wears":"wear","wearing":"wear","ate":"eat","eaten":"eat","eats":"eat","eating":"eat",
"broke":"break","broken":"break","breaks":"break","breaking":"break","threw":"throw","thrown":"throw","throws":"throw","throwing":"throw",
"woke":"wake","woken":"wake","wakes":"wake","waking":"wake","ran":"run","runs":"run","running":"run",
"swam":"swim","swims":"swim","swimming":"swim","sang":"sing","sung":"sing","sings":"sing","singing":"sing",
"drank":"drink","drunk":"drink","drinks":"drink","drinking":"drink","rang":"ring","rung":"ring","rings":"ring","ringing":"ring",
"shook":"shake","shaken":"shake","shakes":"shake","shaking":"shake","stole":"steal","stolen":"steal","steals":"steal","stealing":"steal",
"swept":"sweep","sweeps":"sweep","sweeping":"sweep","taught":"teach","teaches":"teach","teaching":"teach",
"swore":"swear","sworn":"swear","swears":"swear","swearing":"swear","wept":"weep","weeps":"weep","weeping":"weep",
"men":"man","women":"woman","children":"child","feet":"foot","teeth":"tooth","mice":"mouse","geese":"goose",
"cannot":"can","lit":"light","lent":"lend","meant":"mean","dealt":"deal","slept":"sleep","sank":"sink","sunk":"sink",
"struck":"strike","sprung":"spring","hung":"hang","dug":"dig","bent":"bend","flew":"fly","flown":"fly",
"blew":"blow","blown":"blow","rode":"ride","ridden":"ride","rose":"rise","risen":"rise","froze":"freeze","frozen":"freeze",
"built":"build","sent":"send","sold":"sell","torn":"tear","crept":"crawl","sought":"seek","fought":"fight",
"shone":"shine","laid":"lay","lying":"lie","cried":"cry","cries":"cry","tried":"try","tries":"try",
"carried":"carry","carries":"carry","heard":"hear","hears":"hear","made":"make","makes":"make","making":"make",
"held":"hold","holds":"hold","bought":"buy","buys":"buy","got":"get","gets":"get","gotten":"get","beaten":"beat","beat":"beat",
"swam":"swim","stole":"steal","chose":"choose","wore":"wear","tore":"tear","mistook":"mistake","withdrew":"withdraw",
"rebuilt":"rebuild","overheard":"overhear","underwent":"undergo","overtook":"overtake","undertook":"undertake","withheld":"withhold"
}

def variants(tok):
    out = {tok}
    if tok in IRREG:
        out.add(IRREG[tok])
    if tok.endswith("'s") and len(tok) > 3:
        out.add(tok[:-2])
    if tok.endswith("'") and len(tok) > 2:
        out.add(tok[:-1])
    for suf, reps in [("ies", "y"), ("es", ""), ("s", ""), ("ed", ""), ("ing", ""), ("er", ""), ("est", ""), ("ly", "")]:
        if tok.endswith(suf) and len(tok) > len(suf) + 1:
            b = tok[: -len(suf)] + reps
            out.add(b)
            if suf in ("ed", "ing"):
                out.add(b + "e")
                if len(b) >= 3 and b[-1] == b[-2]:
                    out.add(b[:-1]); out.add(b[:-1] + "e")
    return out

def base_form(tok):
    for v in (tok, tok.lower()):
        if v in W:
            return v
        if v in WL:
            return WL[v]
    for v in variants(tok.lower()):
        if v in W:
            return v
        if v in WL:
            return WL[v]
    return None

# ---------- extra story-word glosses ----------
EXTRA = json.load(open(os.path.join(DATA, "extra.json"), encoding="utf-8"))

# ---------- load roots ----------
ROOTS = []
word2root = {}
PREFIXES = ["trans","inter","super","under","over","counter","fore","pre","pro","con","com","col","cor",
            "de","dis","ex","in","im","il","ir","ob","oc","of","op","re","sub","suc","sup","un","a","ab","ad","be","en","em",
            "anti","auto","bio","geo","tele","micro","macro","hyper","hypo","mono","poly","syn","photo","post","para","peri"]

def root_variants(root):
    vs = set()
    for part in root.split("/"):
        p = part.strip()
        if p:
            vs.add(p)
    return vs

for fn in ["roots.txt", "roots2.txt"]:
    for line in open(os.path.join(DATA, fn), encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        r, m, o, ex = line.split("|", 3)
        exs = []
        for e in ex.split(";"):
            e = e.strip()
            if not e:
                continue
            parts = e.split(" ", 1)
            w = parts[0]
            g = parts[1] if len(parts) > 1 else ""
            exs.append([w, g])
            if w not in word2root:
                word2root[w] = len(ROOTS)
        ROOTS.append({"root": r, "meaning": m, "origin": o, "examples": exs, "variants": sorted(root_variants(r))})

ROOT_BY_VAR = {}
for i, r in enumerate(ROOTS):
    for v in r["variants"]:
        if len(v) >= 3:
            ROOT_BY_VAR.setdefault(v, i)

def find_root(word):
    if word in word2root:
        return word2root[word]
    for p in PREFIXES:
        if word.startswith(p) and len(word) > len(p) + 2:
            stem = word[len(p):]
            for v, i in ROOT_BY_VAR.items():
                if stem.startswith(v):
                    return i
    return None

for w in words:
    if w not in word2root:
        ri = find_root(w)
        if ri is not None:
            word2root[w] = ri

# ---------- particles ----------
particles = json.load(open(os.path.join(DATA, "particles.json"), encoding="utf-8"))

# ---------- story ----------
NOVEL = {f"ch{i:02d}" for i in range(1, 11)}
TOKEN_RE = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")

def esc(t):
    return html.escape(t, quote=False)

def highlight(text):
    def repl(m):
        tok = m.group(0)
        base = base_form(tok)
        if base and WT.get(base, 5) <= 4:
            return '<span class="w t%d" data-w="%s">%s</span>' % (WT[base], base, tok)
        low = tok.lower()
        if low in EXTRA:
            return '<span class="w t0" data-w="%s">%s</span>' % (low, tok)
        return tok
    return TOKEN_RE.sub(repl, esc(text))

chapters = []
story_cover = collections.defaultdict(set)
total_tokens = 0

for fn in sorted(os.listdir(os.path.join(DATA, "story"))):
    cid = fn[:-4]
    text = open(os.path.join(DATA, "story", fn), encoding="utf-8").read()
    lines = text.split("\n")
    title = lines[0].replace("Title:", "").strip()
    intro = lines[1].replace("Intro:", "").strip() if len(lines) > 1 else ""
    body_lines = [l for l in lines[2:] if l.strip()]
    paras = []
    core = set()
    ntok = 0
    for para in body_lines:
        toks = TOKEN_RE.findall(para)
        ntok += len(toks)
        for t in toks:
            b = base_form(t)
            if b:
                story_cover[b].add(cid)
                if WT.get(b, 5) <= 4:
                    core.add(b)
        paras.append(highlight(para))
    group = "小说 · The Lighthouse Code" if cid in NOVEL else "短篇集 · Village and City Stories"
    chapters.append({"id": cid, "title": title, "intro": intro, "paras": paras,
                     "group": group, "core": sorted(core), "ntok": ntok})
    total_tokens += ntok

covered_core = [w for w in words[:2000] if story_cover.get(w)]

word_rows = []
for w in words:
    t = WT[w]
    cov = story_cover.get(w, set())
    first = ""
    if cov:
        order = [c["id"] for c in chapters]
        first = sorted(cov, key=lambda x: order.index(x))[0]
    word_rows.append([w, gloss[w], t, first, len(cov)])

data = {
    "stats": {
        "words": len(words), "roots": len(ROOTS),
        "rootEx": sum(len(r["examples"]) for r in ROOTS),
        "particles": len(particles), "chapters": len(chapters), "tokens": total_tokens,
        "core": 2000, "covered": len(covered_core),
        "coveredPct": round(len(covered_core) / 20, 1),
    },
    "particles": particles,
    "roots": [[r["root"], r["meaning"], r["origin"], r["examples"]] for r in ROOTS],
    "wordRoot": {w: [ROOTS[i]["root"], ROOTS[i]["meaning"], ROOTS[i]["origin"]] for w, i in word2root.items()},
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
print("wordRoot mapped:", len(word2root))
print("extra glosses:", len(EXTRA))
