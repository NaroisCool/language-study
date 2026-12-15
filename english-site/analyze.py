import os, re, collections

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")

words = []
gloss = {}
for line in open(os.path.join(DATA, "words_merged.txt"), encoding="utf-8"):
    w, g = line.rstrip("\n").split("|", 1)
    words.append(w)
    gloss[w] = g
W = set(words)
WL = {w.lower(): w for w in W}
CORE = set(words[:2000])

IRREG = {
"was":"be","were":"be","am":"be","is":"be","are":"be","been":"be","being":"be",
"has":"have","had":"have","having":"have",
"did":"do","does":"do","done":"do","doing":"do",
"said":"say","says":"say","saying":"say",
"went":"go","gone":"go","goes":"go","going":"go",
"came":"come","comes":"come","coming":"come","became":"become","becomes":"become",
"took":"take","taken":"take","takes":"take","taking":"take",
"saw":"see","seen":"see","sees":"see","seeing":"see",
"knew":"know","known":"know","knows":"know","knowing":"know",
"thought":"think","thinks":"think","thinking":"think",
"found":"find","finds":"find","finding":"find",
"gave":"give","given":"give","gives":"give","giving":"give",
"told":"tell","tells":"tell","telling":"tell",
"felt":"feel","feels":"feel","feeling":"feel",
"left":"leave","leaves":"leave","leaving":"leave",
"kept":"keep","keeps":"keep","keeping":"keep",
"let":"let","lets":"let","letting":"let",
"began":"begin","begun":"begin","begins":"begin","beginning":"begin",
"brought":"bring","brings":"bring","bringing":"bring",
"happened":"happen","happens":"happen","happening":"happen",
"wrote":"write","writes":"write","writing":"write","written":"write",
"sat":"sit","sits":"sit","sitting":"sit",
"stood":"stand","stands":"stand","standing":"stand",
"lost":"lose","loses":"lose","losing":"lose",
"paid":"pay","pays":"pay","paying":"pay",
"met":"meet","meets":"meet","meeting":"meet",
"learned":"learn","learns":"learn","learning":"learn","learnt":"learn",
"led":"lead","leads":"lead","leading":"lead",
"understood":"understand","understands":"understand","understanding":"understand",
"spoke":"speak","spoken":"speak","speaks":"speak","speaking":"speak",
"spent":"spend","spends":"spend","spending":"spend",
"grew":"grow","grown":"grow","grows":"grow","growing":"grow",
"won":"win","wins":"win","winning":"win",
"died":"die","dies":"die","dying":"die",
"fell":"fall","fallen":"fall","falls":"fall","falling":"fall",
"caught":"catch","catches":"catch","catching":"catch",
"drew":"draw","drawn":"draw","draws":"draw","drawing":"draw",
"chose":"choose","chosen":"choose","chooses":"choose","choosing":"choose",
"drove":"drive","driven":"drive","drives":"drive","driving":"drive",
"wore":"wear","worn":"wear","wears":"wear","wearing":"wear",
"ate":"eat","eaten":"eat","eats":"eat","eating":"eat",
"broke":"break","broken":"break","breaks":"break","breaking":"break",
"threw":"throw","thrown":"throw","throws":"throw","throwing":"throw",
"woke":"wake","woken":"wake","wakes":"wake","waking":"wake",
"ran":"run","runs":"run","running":"run",
"swam":"swim","swims":"swim","swimming":"swim",
"sang":"sing","sung":"sing","sings":"sing","singing":"sing",
"drank":"drink","drunk":"drink","drinks":"drink","drinking":"drink",
"rang":"ring","rung":"ring","rings":"ring","ringing":"ring",
"shook":"shake","shaken":"shake","shakes":"shake","shaking":"shake",
"stole":"steal","stolen":"steal","steals":"steal","stealing":"steal",
"swept":"sweep","sweeps":"sweep","sweeping":"sweep",
"taught":"teach","teaches":"teach","teaching":"teach",
"swore":"swear","sworn":"swear","swears":"swear","swearing":"swear",
"wept":"weep","weeps":"weep","weeping":"weep",
"men":"man","women":"woman","children":"child","feet":"foot","teeth":"tooth",
"mice":"mouse","geese":"goose","cannot":"can","soviets":"soviet",
"lit":"light","lent":"lend","meant":"mean","dealt":"deal","slept":"sleep",
"sank":"sink","sunk":"sink","struck":"strike","sprung":"spring","hung":"hang",
"dug":"dig","bent":"bend","sent":"send","sold":"sell","torn":"tear","shut":"shut",
"flew":"fly","flown":"fly","blew":"blow","blown":"blow","grew":"grow",
"rode":"ride","ridden":"ride","rose":"rise","risen":"rise","wrote":"write",
"spoke":"speak","chose":"choose","froze":"freeze","frozen":"freeze",
"built":"build","sent":"send","lent":"lend","crept":"crawl","sought":"seek",
"fought":"fight","caught":"catch","brought":"bring","thought":"think"
}

def variants(tok):
    out = {tok}
    if tok in IRREG:
        out.add(IRREG[tok])
    if tok.endswith("'s"):
        out.add(tok[:-2])
    if tok.endswith("'") and len(tok) > 2:
        out.add(tok[:-1])
    for suf, reps in [("ies", "y"), ("es", ""), ("s", ""), ("ed", ""), ("ing", ""), ("er", ""), ("est", ""), ("ly", "")]:
        if tok.endswith(suf) and len(tok) > len(suf) + 1:
            base = tok[: -len(suf)] + reps
            out.add(base)
            if suf in ("ed", "ing"):
                out.add(base + "e")
                if len(base) >= 3 and base[-1] == base[-2]:
                    out.add(base[:-1])
                    out.add(base[:-1] + "e")
    return out

def base_form(tok):
    if tok in W or tok in WL:
        return tok if tok in W else WL[tok]
    for v in variants(tok):
        if v in W:
            return v
        if v in WL:
            return WL[v]
    return None

chapters = []
story_dir = os.path.join(DATA, "story")
for fn in sorted(os.listdir(story_dir)):
    text = open(os.path.join(story_dir, fn), encoding="utf-8").read()
    lines = text.split("\n")
    title = lines[0].replace("Title:", "").strip()
    intro = lines[1].replace("Intro:", "").strip() if len(lines) > 1 else ""
    body = "\n".join(lines[2:]) if len(lines) > 2 else ""
    chapters.append({"file": fn, "title": title, "intro": intro, "body": body})

covered = set()
chap_stats = []
story_words = collections.Counter()
for ch in chapters:
    raw = ch["intro"] + " " + ch["body"]
    toks = [t.strip("'") for t in re.findall(r"[A-Za-z']+", raw)]
    toks = [t for t in toks if t]
    story_words.update(t.lower() for t in toks)
    found = set()
    for t in toks:
        b = base_form(t)
        if b:
            found.add(b)
    covered |= found
    ncore = len([t for t in toks if base_form(t) in CORE])
    chap_stats.append((ch["file"], ch["title"], len(toks), len(found), ncore))

print("=== chapters ===")
for f, t, ntok, nuniq, ncore in chap_stats:
    print(f"{f:12s} {t:28s} tokens={ntok:5d} unique_known={nuniq:4d} core_tokens={ncore:5d}")

core_cov = covered & CORE
print("\n=== core 2000 coverage ===")
print("covered:", len(core_cov), "/ 2000  =", round(len(core_cov) / 20, 1), "%")
missing = [w for w in words[:2000] if w not in covered]
print("missing count:", len(missing))
print("MISSING:", ", ".join(missing))

all_cov = covered & W
print("\n=== all 3239 coverage:", len(all_cov), "===")

extra = collections.Counter()
for w, c in story_words.items():
    if w not in WL and base_form(w) is None and len(w) > 2 and w.isalpha():
        extra[w] += c
print("\n=== story words outside list (freq>=2) ===")
print(", ".join(f"{w}:{c}" for w, c in extra.most_common(150) if c >= 2))

for t0, t1, name in [(0, 500, "tier1"), (500, 1000, "tier2"), (1000, 1500, "tier3"), (1500, 2000, "tier4"), (2000, 3239, "tier5")]:
    tier = set(words[t0:t1])
    print(name, "covered:", len(covered & tier), "/", len(tier))
