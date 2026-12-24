import sys
from playwright.sync_api import sync_playwright
def fill(p,d,i=0):
    o=p.locator('#osoby .osoba').nth(i)
    for k,v in d.items():
        e=o.locator(f'[data-pole={k}]')
        if k in('jmeno_nezname','rok_nevim'): 
            if v: e.check()
        elif k=='vztah': e.evaluate("(el,v)=>{el.value=v;el.dispatchEvent(new Event('change',{bubbles:true}))}",v)
        else:
            if k in('otec','matka','snatek','rok'): e.evaluate("(e,v)=>{e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))}",v)
            else: e.fill(v)
CASES=[
 ("Marie 1908 Frýdek",dict(jmeno='Marie',prijmeni='Morysová Nováková',rok='1908',misto='Frýdek'),None,50),
 ("pradědeček rok nevím + obec",dict(jmeno='Jan',prijmeni='Novák',rok_nevim=True,misto='Kolín',vztah='pradědeček'),None,35),
 ("rok asi + obec",dict(jmeno='Jan',prijmeni='Novák',rok='asi 1900',misto='Kolín'),None,43),
 ("jen okres",dict(jmeno='Jan',prijmeni='Novák',rok='1900',misto='okres Kolín'),None,40),
 ("narozen 1940 bez rodičů",dict(jmeno='Jan',prijmeni='Novák',rok='1940',misto='Kolín'),None,15),
 ("1920 s rodiči a sňatkem",dict(jmeno='Jan',prijmeni='Novák',rok='1920',misto='Kolín',otec='Josef Novák',matka='Anna Nováková',snatek='Kolín 1915'),None,80),
 ("vše",dict(jmeno='Jan',prijmeni='Novák',rok='1880',misto='Kolín',otec='Josef Novák',matka='Anna Nováková',snatek='Kolín 1875'),None,80),
 ("vše + doklad",dict(jmeno='Jan',prijmeni='Novák',rok='1880',misto='Kolín',otec='Josef Novák',matka='Anna Nováková',snatek='Kolín 1875'),True,95),
]
with sync_playwright() as pw:
    b=pw.chromium.launch();ctx=b.new_context(viewport={'width':1100,'height':900});
    bad=0
    for name,d,doklad,exp in CASES:
        p=ctx.new_page();errs=[];p.on('pageerror',lambda e:errs.append(str(e)))
        p.route("**/*",lambda r:r.continue_() if 'localhost' in r.request.url else r.abort())
        p.goto('http://localhost:8765/index.html');p.evaluate("localStorage.clear()");p.reload()
        fill(p,d)
        if doklad: p.set_input_files('#fotky',{'name':'a.png','mimeType':'image/png','buffer':bytes.fromhex('89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d4944415478da63fcffff3f0300050001a5f645400000000049454e44ae426082')}); p.wait_for_timeout(500)
        p.wait_for_timeout(300)
        v=int(p.input_value('#sanceOdhad'));chips=p.locator('#sanceCo button').all_inner_texts()
        ok=(v==exp);bad+=not ok
        print(('OK ' if ok else 'ŠPATNĚ '),name,v,'(čekáno',exp,')',chips,errs or '')
        p.close()
    # brzda
    p=ctx.new_page();p.route("**/*",lambda r:r.continue_() if 'localhost' in r.request.url else r.abort())
    p.goto('http://localhost:8765/index.html');p.evaluate("localStorage.clear()");p.reload()
    fill(p,dict(jmeno='Jan',prijmeni='Novák',rok_nevim=True,misto='Kolín',vztah='pradědeček'))
    p.click('#dal');p.wait_for_timeout(500)
    print('brzda viditelná:',p.is_visible('#brzda'),p.locator('#brzdaSeznam li').all_inner_texts(),'krok2 skryt:',p.locator('#krok2').is_hidden())
    p.locator('#brzda').scroll_into_view_if_needed();p.screenshot(path='/home/claude/brzda.png')
    p.click('#brzdaDoplnit');p.wait_for_timeout(600);print('po Doplnit: brzda skryta',p.is_hidden('#brzda'),'fokus:',p.evaluate("document.activeElement.dataset.pole||document.activeElement.id"),'rodice viditelní:',p.locator('.rodice').first.is_visible())
    p.click('#dal');p.wait_for_timeout(300);p.click('#brzdaDal');p.wait_for_timeout(500);print('po Pokračovat i tak: krok2 viditelný',p.locator('#krok2').is_visible(),'pole brzda=',p.input_value('#brzdaPole'))
    p.close();b.close()
print('chyb:',bad)
