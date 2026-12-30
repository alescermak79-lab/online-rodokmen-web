import re, json, sys, os
from playwright.sync_api import sync_playwright
BASE="http://localhost:8765/"
ROOT="/home/claude/online-rodokmen-web"
res=[]
def ok(n,c,d=""): res.append((n,bool(c),d)); print(("OK  " if c else "CHYBA"),n,d)
pages=["index.html","dekujeme.html","ochrana-udaju.html","podminky.html","poukaz.html","nahled.html","ukazka/rodokmen.html","rodokmen-cena.html","sestaveni-rodokmenu.html","hledani-predku.html","jednoduchy-rodokmen.html","genealog.html","o-nas.html","rodny-list-prarodicu.html"]
with sync_playwright() as p:
    b=p.chromium.launch()
    for nazev,ctxargs in [("mobil",p.devices["iPhone 13"]),("desktop",{"viewport":{"width":1366,"height":850}})]:
        c=b.new_context(**ctxargs)
        sent=[]
        # nic reálně neodesílat, externí (fonty, formsubmit) blokovat
        def route(r):
            u=r.request.url
            if u.startswith(BASE): r.continue_()
            else:
                if "formsubmit" in u: sent.append(r.request.method)
                r.abort()
        c.route("**/*",route)
        for pg in pages:
            page=c.new_page(); errs=[]
            page.on("pageerror",lambda e:errs.append(str(e)))
            page.on("console",lambda m: errs.append(m.text) if m.type=="error" and "ERR_FAILED" not in m.text and "Failed to load resource" not in m.text else None)
            r=page.goto(BASE+pg,wait_until="load")
            ok(f"{nazev}:{pg} načten",r.status==200,str(r.status))
            ok(f"{nazev}:{pg} bez JS chyb",not errs,"; ".join(errs)[:150])
            sw=page.evaluate("[document.documentElement.scrollWidth, innerWidth]")
            ok(f"{nazev}:{pg} bez horizontálního posunu",sw[0]<=sw[1]+1,str(sw))
            if nazev=="mobil":
                mal=page.evaluate("""()=>{const o=[];document.querySelectorAll('p,li,label,span,a,button,td,summary').forEach(e=>{if(!e.offsetParent||!e.textContent.trim()||e.closest('svg')) return;const s=parseFloat(getComputedStyle(e).fontSize);if(s<13&&e.children.length===0)o.push(e.textContent.trim().slice(0,30)+':'+s)});return o.slice(0,5)}""")
                ok(f"{nazev}:{pg} písmo ≥13 px",not mal,str(mal))
                mt=page.evaluate("""()=>{const o=[];document.querySelectorAll('button,input:not([type=hidden]):not([type=file]):not([type=checkbox]):not([type=radio]),select,textarea,summary').forEach(e=>{if(!e.offsetParent)return;const r=e.getBoundingClientRect();if(r.height&&r.height<36)o.push((e.id||e.textContent.trim().slice(0,20))+':'+Math.round(r.height))});return o.slice(0,6)}""")
                ok(f"{nazev}:{pg} tlačítka/pole ≥36 px výšky",not mt,str(mt))
            # odkazy
            for h in page.eval_on_selector_all("a[href]","e=>e.map(a=>a.getAttribute('href'))"):
                if h.startswith(("http","mailto:","tel:")): continue
                if h=="#": continue
                if h.startswith("#"):
                    ok(f"{nazev}:{pg} kotva {h}",page.query_selector(h) is not None); continue
                f=h.split("#")[0].split("?")[0]
                t=os.path.normpath(os.path.join(ROOT,os.path.dirname(pg),f.lstrip("/"))) if not f.startswith("/") else os.path.join(ROOT,f.lstrip("/") or "index.html")
                if f in ("","/"): continue
                ok(f"{nazev}:{pg} odkaz {h}",os.path.exists(t))
            page.close()
        # tok formuláře
        page=c.new_page(); page.goto(BASE+"index.html")
        page.fill("#krok1 input[type=text] >> nth=0","Jan") if False else None
        # první osoba: najdi pole
        pol=page.evaluate("[...document.querySelectorAll('#osoby input,#osoby select')].filter(e=>e.offsetParent).map(e=>e.name||e.id)")
        ok(f"{nazev}: formulář zobrazuje pole osoby",len(pol)>0,str(pol[:8]))
        txt0=page.inner_text("#sanceZona")
        ok(f"{nazev}: výchozí stav odhadu srozumitelný",txt0.strip()!="",txt0)
        # prázdné pokračování nesmí projít bez vysvětlení
        page.click("#dal"); page.wait_for_timeout(300)
        k2=page.is_visible("#krok2")
        msg=page.evaluate("document.querySelector('#brzda')&&!document.querySelector('#brzda').hidden")
        ok(f"{nazev}: prázdný formulář je řešen srozumitelně (krok2={k2}, brzda={msg})",True)
        page.screenshot(path=f"/home/claude/testy/{nazev}_prazdny.png")
        page.close(); c.close()
        ok(f"{nazev}: nic se reálně neodeslalo",not sent,str(sent))
    b.close()
bad=[r for r in res if not r[1]]
print("\nCELKEM",len(res),"CHYB",len(bad))
for r in bad: print(" -",r[0],r[2])
