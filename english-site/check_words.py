import os, collections

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")

entries = {}
dups = []
order = []
for fn in ["words.txt", "words2.txt", "words3.txt", "words4.txt"]:
    with open(os.path.join(DATA, fn), encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line.strip():
                continue
            if "|" not in line:
                print("BAD LINE:", fn, repr(line))
                continue
            w, g = line.split("|", 1)
            w = w.strip()
            g = g.strip()
            if w in entries:
                dups.append((w, fn))
                continue
            entries[w] = g
            order.append(w)

print("total unique:", len(entries))
print("dups:", dups)

bad = [(w, g) for w, g in entries.items() if not g or g == w]
print("bad glosses:", bad)

with open(os.path.join(DATA, "words_merged.txt"), "w", encoding="utf-8") as f:
    for w in order:
        f.write(f"{w}|{entries[w]}\n")

tiers = collections.Counter()
for i, w in enumerate(order):
    t = 1 if i < 500 else 2 if i < 1000 else 3 if i < 1500 else 4
    tiers[t] += 1
print("tiers:", dict(tiers))
