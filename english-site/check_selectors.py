import re

html = open("index.html", encoding="utf-8").read()
tpl = open("template.html", encoding="utf-8").read()
script = re.search(r"<script>(.*)</script>", html, re.S).group(1)

ids_used = set(re.findall(r'\$\("#([a-zA-Z0-9_-]+)"\)', script)) | set(re.findall(r'\$\$\("#([a-zA-Z0-9_-]+)', script))
ids_def = set(re.findall(r'id="([a-zA-Z0-9_-]+)"', tpl))
missing = ids_used - ids_def
print("ids used in JS:", sorted(ids_used))
print("missing in HTML:", sorted(missing) if missing else "NONE - all good")

dyn = set(re.findall(r'id="([a-zA-Z0-9_-]+)"', script))
print("dynamic ids created in JS:", sorted(dyn))

cls_used = set(re.findall(r'\$\$\((?:("[^"]*")|(\'[^\']*\'))', script))
flat = set()
for a, b in cls_used:
    s = a or b
    for m in re.findall(r"\.([a-zA-Z0-9_-]+)", s):
        flat.add(m)
print("class selectors used:", sorted(flat))
css = re.search(r"<style>(.*?)</style>", tpl, re.S).group(1)
for c in sorted(flat):
    in_css = ("." + c) in css
    in_html = ("class=" + chr(34) + c) in html or ("class=" + chr(39) + c) in html
    print("  .%s: css=%s html=%s" % (c, in_css, in_html))

# check data-* attributes referenced in JS exist in built data
for attr in ["data-w", "data-p", "data-i", "data-ch", "data-o", "data-t", "data-root"]:
    n = html.count(attr)
    print("attr", attr, "occurrences:", n)
