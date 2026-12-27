"""Turn the HTML results report into a block list the Word builder consumes."""
import json, re
from html.parser import HTMLParser

VOID = {"img","br","hr","meta","link","source"}

class Node:
    def __init__(s, tag, attrs=None):
        s.tag, s.attrs, s.kids = tag, dict(attrs or []), []
    def cls(s): return s.attrs.get("class","").split()
    def text(s):
        out=[]
        for k in s.kids:
            out.append(k if isinstance(k,str) else k.text())
        return "".join(out)

class Tree(HTMLParser):
    def __init__(s):
        super().__init__(convert_charrefs=True)
        s.root = Node("root"); s.stack=[s.root]
    def handle_starttag(s, tag, attrs):
        n = Node(tag, attrs); s.stack[-1].kids.append(n)
        if tag not in VOID: s.stack.append(n)
    def handle_startendtag(s, tag, attrs): s.stack[-1].kids.append(Node(tag, attrs))
    def handle_endtag(s, tag):
        if tag in VOID: return
        for i in range(len(s.stack)-1, 0, -1):
            if s.stack[i].tag == tag: del s.stack[i:]; return
    def handle_data(s, d): s.stack[-1].kids.append(d)

def runs(node, bold=False, ital=False, sub=False, sup=False):
    """Flatten an element's children into formatted text runs."""
    out=[]
    for k in node.kids:
        if isinstance(k,str):
            t = re.sub(r"\s+"," ",k)
            if t.strip() or (out and not out[-1]["text"].endswith(" ")):
                out.append({"text":t,"b":bold,"i":ital,"sub":sub,"sup":sup})
        elif k.tag in ("b","strong"): out += runs(k, True, ital, sub, sup)
        elif k.tag in ("em","i"):     out += runs(k, bold, True, sub, sup)
        elif k.tag == "sub":          out += runs(k, bold, ital, True, sup)
        elif k.tag == "sup":          out += runs(k, bold, ital, sub, True)
        elif k.tag == "br":           out.append({"text":" ","b":bold,"i":ital,"sub":sub,"sup":sup})
        else:                          out += runs(k, bold, ital, sub, sup)
    merged=[]
    for r in out:
        if merged and all(merged[-1][k]==r[k] for k in ("b","i","sub","sup")):
            merged[-1]["text"] += r["text"]
        else: merged.append(dict(r))
    for r in merged: r["text"] = re.sub(r"\s+"," ",r["text"])
    return [r for r in merged if r["text"].strip() or r["text"]==" "]

def cells(tr):
    return [runs(c) for c in tr.kids if isinstance(c,Node) and c.tag in ("td","th")]

def find(node, tag):
    for k in node.kids:
        if isinstance(k,Node):
            if k.tag==tag: return k
            r=find(k,tag)
            if r is not None: return r
    return None

def walk(node, blocks):
    for k in node.kids:
        if not isinstance(k,Node): continue
        c = k.cls()
        if k.tag=="h1": blocks.append({"t":"title","text":k.text().strip()})
        elif "standfirst" in c: blocks.append({"t":"standfirst","text":k.text().strip()})
        elif "meta" in c and k.tag=="div":
            blocks.append({"t":"meta","text":" · ".join(s.text().strip() for s in k.kids if isinstance(s,Node))})
        elif k.tag=="h2":
            num = ""
            for s in k.kids:
                if isinstance(s,Node) and "num" in s.cls(): num = s.text().strip()
            txt = k.text().strip()
            if num and txt.startswith(num): txt = txt[len(num):].strip()
            blocks.append({"t":"h2","num":num,"runs":runs(k) and [r for r in runs(k) if r["text"].strip()!=num]})
            blocks[-1]["text"]=txt
        elif k.tag=="h3": blocks.append({"t":"h3","text":k.text().strip()})
        elif "eq" in c: blocks.append({"t":"eq","runs":runs(k)})
        elif k.tag=="figure":
            img = find(k,"img"); cap = find(k,"figcaption")
            blocks.append({"t":"fig","src":img.attrs.get("src",""),
                           "alt":img.attrs.get("alt",""),
                           "cap":runs(cap) if cap else []})
        elif k.tag=="table":
            head=[]; rows=[]
            th = find(k,"thead"); tb = find(k,"tbody")
            if th:
                for tr in th.kids:
                    if isinstance(tr,Node) and tr.tag=="tr": head = cells(tr)
            if tb:
                for tr in tb.kids:
                    if isinstance(tr,Node) and tr.tag=="tr": rows.append(cells(tr))
            blocks.append({"t":"table","head":head,"rows":rows})
        elif "tcap" in c and k.tag=="p":
            blocks.append({"t":"tcap","runs":runs(k)})
        elif "note" in c and k.tag=="div":
            lab = ""; body=[]
            for s in k.kids:
                if isinstance(s,Node) and "label" in s.cls(): lab = s.text().strip()
                elif isinstance(s,Node) and s.tag=="p": body = runs(s)
            blocks.append({"t":"note","label":lab,"runs":body,"caution":"caution" in c})
        elif k.tag in ("ul","ol"):
            items=[runs(li) for li in k.kids if isinstance(li,Node) and li.tag=="li"]
            blocks.append({"t":"list","ordered":k.tag=="ol","items":items,
                           "summary":"summary" in (node.cls() if isinstance(node,Node) else [])})
        elif k.tag=="p" and "eyebrow" not in c:
            r = runs(k)
            if r: blocks.append({"t":"lede" if "lede" in c else "p","runs":r})
        elif k.tag in ("body","section","div","header","footer","main","article"):
            if "summary" in c: blocks.append({"t":"h2","num":"","text":"What the data show"}); walk(k, blocks)
            else: walk(k, blocks)

h = open("report/index.html").read()
body = h[h.index("<body"):]
t = Tree(); t.feed(body)
blocks=[]; walk(t.root, blocks)
blocks=[b for b in blocks if not (b["t"] in ("p","lede") and not "".join(r["text"] for r in b["runs"]).strip())]
# drop the duplicate "What the data show" heading the summary div already carries
seen=False; out=[]
for b in blocks:
    if b["t"]=="h2" and b.get("text")=="What the data show":
        if seen: continue
        seen=True
    out.append(b)
json.dump(out, open("/tmp/claude-0/s/881226347120/scratchpad/word/content.json","w"), indent=1)
from collections import Counter
print(Counter(b["t"] for b in out))
print("figures:", [b["src"] for b in out if b["t"]=="fig"])
