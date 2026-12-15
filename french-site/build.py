import os, re, json, html, collections

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")

# ---------- load words ----------
WORD = {}          # lower -> [fr, zh, tier, gender]
ORDER = []         # original fr order (for nothing critical)
with open(os.path.join(DATA, "words.txt"), encoding="utf-8") as f:
    for line in f:
        line = line.rstrip("\n")
        if not line.strip():
            continue
        parts = line.split("|")
        fr = parts[0].strip()
        zh = parts[1].strip() if len(parts) > 1 else ""
        tier = int(parts[2]) if len(parts) > 2 and parts[2].strip().isdigit() else 5
        gender = parts[3].strip() if len(parts) > 3 else ""
        WORD[fr.lower()] = [fr, zh, tier, gender]
        ORDER.append(fr)

W = set(WORD.keys())
WL = {k: WORD[k][0] for k in W}

# ---------- extra story-word glosses ----------
EXTRA = json.load(open(os.path.join(DATA, "extra.json"), encoding="utf-8"))
for k, v in EXTRA.items():
    if k.lower() not in WORD:
        WORD[k.lower()] = [k, v, 0, ""]
        W.add(k.lower())

# ---------- irregular verb map (form -> infinitive in WORD) ----------
IRREG = {}
def reg(form, infin):
    if infin.lower() in WORD:
        IRREG[form.lower()] = infin.lower()
for f, i in {
    "suis":"être","es":"être","est":"être","sommes":"être","êtes":"être","sont":"être",
    "étais":"être","était":"être","étions":"être","étiez":"être","étaient":"être",
    "serai":"être","seras":"être","sera":"être","serons":"être","serez":"être","seront":"être",
    "ai":"avoir","as":"avoir","avons":"avoir","avez":"avoir","ont":"avoir",
    "avait":"avoir","avais":"avoir","avions":"avoir","aviez":"avoir","avaient":"avoir",
    "aurai":"avoir","aura":"avoir","aurons":"avoir","aurez":"avoir","auront":"avoir","eu":"avoir",
    "vais":"aller","vas":"aller","va":"aller","allons":"aller","allez":"aller","vont":"aller",
    "allais":"aller","allait":"aller","allions":"aller","alliez":"aller","allaient":"aller",
    "irai":"aller","iras":"aller","ira":"aller","irons":"aller","irez":"aller","iront":"aller",
    "fais":"faire","fait":"faire","font":"faire","faisais":"faire","faisait":"faire","faites":"faire",
    "ferai":"faire","feras":"faire","fera":"faire","ferons":"faire","ferez":"faire","feront":"faire",
    "peux":"pouvoir","peut":"pouvoir","pouvons":"pouvoir","pouvez":"pouvoir","peuvent":"pouvoir",
    "pouvais":"pouvoir","pouvait":"pouvoir",
    "pourrai":"pouvoir","pourras":"pouvoir","pourra":"pouvoir","pourrons":"pouvoir","pourrez":"pouvoir","pourront":"pouvoir",
    "veux":"vouloir","veut":"vouloir","voulons":"vouloir","voulez":"vouloir","veulent":"vouloir",
    "voulais":"vouloir","voulait":"vouloir",
    "voudrai":"vouloir","voudras":"vouloir","voudra":"vouloir","voudrons":"vouloir","voudrez":"vouloir","voudront":"vouloir",
    "voudrais":"vouloir","voudrait":"vouloir",
    "dois":"devoir","doit":"devoir","devons":"devoir","devez":"devoir","doivent":"devoir",
    "devais":"devoir","devait":"devoir",
    "devrai":"devoir","devras":"devoir","devra":"devoir","devrons":"devoir","devrez":"devoir","devront":"devoir",
    "devrais":"devoir","devrait":"devoir",
    "sais":"savoir","sait":"savoir","savons":"savoir","savez":"savoir","savent":"savoir",
    "savais":"savoir","savait":"savoir",
    "saurai":"savoir","auras":"savoir",
    "viens":"venir","vient":"venir","venons":"venir","venez":"venir","viennent":"venir",
    "venais":"venir","venait":"venir","venions":"venir","veniez":"venir","venaient":"venir",
    "viendrai":"venir","viendras":"venir","viendra":"venir","viendrons":"venir","viendrez":"venir","viendront":"venir",
    "vois":"voir","voit":"voir","voyons":"voir","voyez":"voir","voient":"voir",
    "voyais":"voir","voyait":"voir",
    "verrai":"voir","verras":"voir","verra":"voir","verrons":"voir","verrez":"voir","verront":"voir","vu":"voir",
    "dis":"dire","dit":"dire","disons":"dire","dites":"dire","disent":"dire",
    "disais":"dire","disait":"dire",
    "dirai":"dire","diras":"dire","dira":"dire","dirons":"dire","direz":"dire","diront":"dire",
    "mets":"mettre","met":"mettre","mettons":"mettre","mettez":"mettre","mettent":"mettre",
    "mettais":"mettre","mettait":"mettre",
    "mettrai":"mettre","mettras":"mettre","mettra":"mettre","mettrons":"mettre","mettrez":"mettre","mettront":"mettre",
    "prends":"prendre","prend":"prendre","prenons":"prendre","prenez":"prendre","prennent":"prendre",
    "prenais":"prendre","prenait":"prendre",
    "prendrai":"prendre","prendras":"prendre","prendra":"prendre","prendrons":"prendre","prendrez":"prendre","prendront":"prendre",
    "aime":"aimer","aimes":"aimer","aiment":"aimer","aimais":"aimer","aimait":"aimer",
    "aimerais":"aimer","aimerait":"aimer",
    "parle":"parler","parles":"parler","parlez":"parler","parlent":"parler",
    "parlais":"parler","parlait":"parler",
    "parlerai":"parler","parleras":"parler","parlera":"parler",
    "finis":"finir","finit":"finir","finissons":"finir","finissez":"finir","finissent":"finir","finirai":"finir",
    "vends":"vendre","vend":"vendre","vendons":"vendre","vendez":"vendre","vendent":"vendre",
    "mange":"manger","manges":"manger","mangez":"manger","mangent":"manger",
    "bois":"boire","boit":"boire","buvons":"boire","buvez":"boire","boivent":"boire","bu":"boire","boirai":"boire",
    "appelle":"appeler","appelles":"appeler","appelons":"appeler","appelez":"appeler","appellent":"appeler",
    "cherche":"chercher","cherches":"chercher","cherchez":"chercher","cherchent":"chercher",
    "essaie":"essayer","essaies":"essayer","essayez":"essayer","essaient":"essayer",
    "paie":"payer","paies":"payer","payez":"payer","paient":"payer",
    "habite":"habiter","habites":"habiter","habitez":"habiter","habitent":"habiter",
    "tourne":"tourner","tournes":"tourner","tournez":"tourner","tournent":"tourner",
    "rappelle":"rappeler","rappelles":"rappeler","rappelez":"rappeler","rappellent":"rappeler",
    "oublie":"oublier","oublies":"oublier","oubliez":"oublier","oublient":"oublier",
    "tousse":"tousser","tousses":"tousser","tousser":"tousser","toussez":"tousser","toussent":"tousser",
    "repose":"reposer","reposes":"reposer","reposez":"reposer","reposent":"reposer",
    "coûte":"coûter","coûtes":"coûter","coûtent":"coûter",
    "sens":"sentir","sent":"sentir","sentons":"sentir","sentez":"sentir","sentent":"sentir",
    "envoie":"envoyer","envoies":"envoyer","envoyez":"envoyer","envoient":"envoyer",
    "espère":"espérer","espères":"espérer","espérez":"espérer","espèrent":"espérer","espérais":"espérer",
    "faut":"falloir",
}.items():
    reg(f, i)

# ---------- French lemmatizer ----------
VERB_SUF = ["assions","assiez","assent","issons","issez","issent","erions","eriez","eraient",
            "erais","erait","ions","iez","aient","âmes","âtes","èrent",
            "ais","ait","ont","ons","ez","ent","é","ée","és","ées","ant",
            "is","it","as","ât","a","es","e","s","x"]
NOUN_SUF = ["nes","ne","es","s","x"]
VERB_EXT = ["","er","ir","re","e","es","é","ée"]

def normalize(tok):
    t = tok.lower()
    if t == "aujourd'hui":
        return "aujourd'hui" if "aujourd'hui" in WORD else None
    if "'" in t or "’" in t:
        parts = re.split("['’]", t)
        t = parts[-1] if parts[-1] else t
    if not t:
        return None
    if t in WORD:
        return WORD[t][0]
    if t in IRREG:
        return WORD[IRREG[t]][0]
    for suf in VERB_SUF:
        if t.endswith(suf) and len(t) - len(suf) >= 2:
            c = t[:-len(suf)]
            for ext in VERB_EXT:
                cc = c + ext
                if cc in WORD:
                    return WORD[cc][0]
    for suf in NOUN_SUF:
        if t.endswith(suf) and len(t) - len(suf) >= 2:
            c = t[:-len(suf)]
            if c in WORD:
                return WORD[c][0]
    return None

# ---------- load phonetics & grammar ----------
phonetics = json.load(open(os.path.join(DATA, "phonetics.json"), encoding="utf-8"))
grammar = json.load(open(os.path.join(DATA, "grammar.json"), encoding="utf-8"))

# ---------- story ----------
TOKEN_RE = re.compile(r"[A-Za-zÀ-ÿ]+(?:['’\-][A-Za-zÀ-ÿ]+)*")
def esc(t):
    return html.escape(t, quote=False)

def highlight(text):
    def repl(m):
        tok = m.group(0)
        base = normalize(tok)
        if base:
            rec = WORD[base.lower()]
            tier = rec[2]
            if tier <= 4:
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
            b = normalize(tk)
            if b:
                story_cover[b.lower()].add(cid)
                if WORD[b.lower()][2] <= 4:
                    core.add(b)
        paras.append(highlight(para))
    chapters.append({"id": cid, "title": title, "intro": intro, "paras": paras,
                     "group": "情景对话 · Conversations du quotidien",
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
