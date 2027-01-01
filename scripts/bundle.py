"""Build on-the-fly.html, the whole game in one file. Run from the repo root: python3 scripts/bundle.py"""
import base64,json,pathlib,re,sys
sys.path.insert(0,'game')
from cast import CAST
P=pathlib.Path('game'); h=(P/'index.html').read_text().replace('  <a href="tour">The tour</a>\n',''); g=(P/'game.js').read_text(); c=(P/'case.js').read_text()
made=[c for f in sorted((P/'cases').glob('*.json')) if not f.name.startswith('draft-') for c in [json.loads(f.read_text())] if c.get('order',{}).get('who')!='link']
imgs={f.stem:'data:image/webp;base64,'+base64.b64encode(f.read_bytes()).decode() for f in (P/'assets').glob('*.webp') if not f.name.startswith(('card-','share','faces-','home-icon','take-home-'))} # the offline file leaves the faces out
old='src: "assets/" + file + ".webp"'; assert g.count(old)==1
g=g.replace(old,'src: ART[file.replace("card-", "city-")]') # one size is enough offline
g=g.replace('"assets/take-home-"','""') # the offline file has no music to take home
g=g.replace('"assets/share-tour.webp"','""') # nor the tour
score=(P/'score.js').read_text(); old='MUSIC = "assets/music-"'; assert score.count(old)==1; score=score.replace(old,'MUSIC = ""') # the offline file has only the trio
def js(s): return s.replace('</script','<\\/script')
for name,body in (('case.js',c),('case-2.js',(P/'case-2.js').read_text()),('score.js',score),('settings.js',(P/'settings.js').read_text()),('game.js','const ART = '+json.dumps(imgs)+';\n'+g)):
    h,n=re.subn(r'<script[^>]*src="(?:\./)?'+re.escape(name)+r'"[^>]*></script>',lambda m:'<script>\n'+js(body)+'\n</script>',h); assert n==1,name
h=h.replace('<script>CASES.push(globalThis.CASE);</script>','<script>CASES.push(globalThis.CASE, ...'+js(json.dumps(made))+');</script>')
assert h.count('id="people">[]<')==1; h=h.replace('id="people">[]<','id="people">'+json.dumps(CAST)+'<')
for page,link in (('./','#home'),('mysteries','#mysteries'),('how','#how'),('privacy','#privacy'),('whats-new','#whats-new')): assert h.count(f'href="{page}"')==1,page; h=h.replace(f'href="{page}"',f'href="{link}"') # no server
h=re.sub(r'<meta (?:property="og:|name="twitter:)[^>]*>\n','',h) # a file on disk has no link preview
h=re.sub(r'<link rel="apple-touch-icon"[^>]*>\n','',h) # and no place on a home screen
h=re.sub(r'url\("/(assets/font-[a-z-]+\.woff2)"\)',lambda m:'url("data:font/woff2;base64,'+base64.b64encode((P/m[1]).read_bytes()).decode()+'")',h)
for f in sorted((P/'assets').glob('font-*-licence.txt')): h=h.replace('</head>','<!--\n'+re.sub('-{2,}','',f.read_text())+'-->\n</head>',1) # the licence of a font goes where the font goes. A comment cannot hold two hyphens
assert 'assets/' not in re.sub(r'base64,[^"]+','',h), 'leftover asset path'
pathlib.Path('on-the-fly.html').write_text(h)
