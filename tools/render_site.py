#!/usr/bin/env python3
"""Regenerate committed static pages after editing site.json or page copy."""
from pathlib import Path
from html import escape as e
import json
ROOT=Path(__file__).resolve().parents[1]
S=json.loads((ROOT/'site.json').read_text())
STAT='<span class="stat-properties">'+e(S['properties_touched'])+' properties touched</span>'
POD=e(S['podcast_line'])
TEL='<a href="'+S['phone_tel']+'">'+S['phone_display']+'</a>'
CALL_OR_TEXT='Call or text '+S['phone_display']
AREA_TEL=f'<a href="{S["phone_tel"]}">{e(CALL_OR_TEXT)}</a>'
HERO_PHONE=f'<p class="hero-call">Or <a href="{S["phone_tel"]}">{e(CALL_OR_TEXT.lower())}</a></p>'
NAV=[('/sell/','Sell'),('/buy/','Buy'),('/areas/','Areas'),('/about/','About')]

def booking_link(key, classes='btn btn-secondary'):
    booking = S['booking'][key]
    return f'<a class="{classes}" href="{e(booking["url"])}" target="_blank" rel="noopener">{e(booking["label"])}</a>'

def header(path, phone_label=''):
    def link(href,label):
        a='<a href="'+href+'"'+(' aria-current="page"' if path.startswith(href) else '')+'>'+label+'</a>'
        if href!='/areas/': return a
        menu=''.join('<a href="/areas/'+slug+'/"'+(' aria-current="page"' if path=='/areas/'+slug+'/' else '')+'>'+city+'</a>' for slug,city,_ in ALL_AREAS)
        return '<div class="nav-areas">'+a+'<div class="nav-menu">'+menu+'</div></div>'
    links=''.join(link(href,label) for href,label in NAV)
    return ('<a class="skip-link" href="#main">Skip to content</a><header class="site-header"><div class="site-header-inner">'
        '<p class="site-name"><a href="/"><span class="site-name__name">Nick Giulioni</span><span class="site-name__place">Carmel · Westfield · Fishers · <span class="nowrap">North Indianapolis</span></span></a></p>'
        '<nav class="site-nav" aria-label="Primary">'+links+'</nav>'
        '<div class="site-actions"><a class="header-phone" href="'+S['phone_tel']+'"'+phone_label+'>'+S['phone_display']+'</a>'
        +booking_link('intro', 'contact-link header-booking')+
        '<a class="contact-link" href="/contact/"'+(' aria-current="page"' if path=='/contact/' else '')+'>Request a consult</a></div></div></header>')

def footer(phone_label=''):
    return ('<footer class="site-footer"><div class="footer-top">'
        '<div class="footer-brand"><p class="footer-name">Nick Giulioni</p><p class="footer-tag">Buyer and seller representation in Carmel, Westfield, Fishers, North Indianapolis, Noblesville, and Zionsville, Indiana.</p></div>'
        '<nav class="footer-nav" aria-label="Footer"><p class="footer-heading">Explore</p><a href="/sell/">Sell</a><a href="/buy/">Buy</a><a href="/areas/">Areas</a><a href="/about/">About</a><a href="/podcast/">Podcast</a><a href="/contact/">Contact</a></nav>'
        '<nav class="footer-areas" aria-label="Area guides"><p class="footer-heading">Area guides</p>'+''.join('<a href="/areas/'+slug+'/">'+city+'</a>' for slug,city in [('carmel','Carmel'),('westfield','Westfield'),('fishers','Fishers'),('north-indianapolis','North Indianapolis'),('noblesville','Noblesville'),('zionsville','Zionsville')])+'</nav>'
        '<div class="footer-contact"><p class="footer-heading">Contact</p><a href="'+S['phone_tel']+'"'+phone_label+'>'+S['phone_display']+'</a><a href="mailto:'+S['email']+'">'+S['email']+'</a></div>'
        '</div><div class="footer-legal">'
        '<p class="disclosure">Nick Giulioni is an Indiana real estate broker affiliated with T&amp;H Realty Services, <span class="nowrap">760 E. 52nd St</span>, <span class="nowrap">Indianapolis, IN 46205</span>, <span class="nowrap">317-255-7767</span>.</p>'
        '<p class="housing"><img src="/assets/equal-housing.svg" width="28" height="28" alt="Equal Housing Opportunity"> Equal Housing Opportunity.</p>'
        '</div><div class="footer-base"><div class="footer-links"><a href="/privacy/">Privacy</a><a href="https://www.linkedin.com/in/nickgiulioni">LinkedIn</a></div>'
        '<p class="copyright">© 2026 Nick Giulioni</p></div></footer>')


def form(source,review=False):
    fields=''
    contact_help=f'{source}-contact-help'
    for name,label,kind,auto,limit in [('name','Name','text','name',100),('email','Email','email','email',254),('phone','Phone','tel','tel',40),('location','Property address' if review else 'City or address (optional)','text','street-address',300)]:
        rules=' required' if name=='name' or (review and name=='location') else ''
        if name in ('email', 'phone'):
            rules+=f' aria-describedby="{contact_help}"'
        if name=='name':
            rules+=r' pattern=".*\S.*"'
        if name=='email':
            rules+=r' pattern="[^\s@]+@[^\s@]+\.[^\s@]+" title="Enter an email address such as name@example.com"'
        fields+=f'<label for="{source}-{name}">{label}<input id="{source}-{name}" name="{name}" type="{kind}" autocomplete="{auto}" maxlength="{limit}"{rules}></label>'
    intents='<input type="hidden" name="intent" value="Sell or rent review">' if review else '<fieldset class="intent-choices"><legend>What can I help with?</legend>'+''.join(f'<label class="choice"><input type="radio" name="intent" value="{v}" required> {v}</label>' for v in ['Buy','Sell','Both','Sell or rent review','Not sure'])+'</fieldset>'
    submit='Request my sell-or-rent review' if review else 'Request a consult'
    return f'<form method="post" action="/api/consult" class="consult-form"><input type="hidden" name="source" value="{source}"><p class="form-help" id="{contact_help}">Enter a phone number or email address so I can reply.</p><div class="form-grid">{fields}</div>{intents}<label for="{source}-message">Message (optional)<textarea id="{source}-message" name="message" rows="4" maxlength="2000"></textarea></label><label class="honeypot" aria-hidden="true">Company website<input name="company_website" type="text" tabindex="-1" autocomplete="off"></label><label class="choice consent"><input type="checkbox" name="consent" value="yes" required> <span>I agree that Nick Giulioni may contact me by call, email, or text about this request. Message and data rates may apply. Reply STOP to opt out. See the <a href="/privacy/">privacy policy</a>.</span></label><button class="btn btn-primary" type="submit">{submit}</button></form>'

def slot(source):
    return ('<section id="sell-or-rent" class="sell-or-rent"><div class="sell-or-rent__intro"><p class="section-label">A decision before a listing</p><h2>Sell it or rent it?</h2>'
        '<ol class="steps"><li><span>Tell me the address.</span></li><li><span>I compare what it could sell for with what it could rent for.</span></li><li><span>I send it to you myself.</span></li></ol>'
        '<p class="sell-or-rent__caveat">This is not an instant appraisal.</p>'
        '<div class="sell-or-rent__note"><a class="btn owner-calculator" href="https://ballpark.build/giulioni">Compare selling and renting</a>'
        '<p>Run your own numbers on Ballpark. No email needed unless you ask me to follow up.</p></div>'
        +booking_link('sell_or_rent', 'btn owner-calculator slot-booking')+'</div>'
        '<div class="sell-or-rent__embed">'+form(source,True)+'</div></section>')

def section(title,text,cls='editorial'): return '<section class="'+cls+'"><h2>'+title+'</h2><p>'+text+'</p></section>'

def cta(label='Request a consult', area=False):
    heading = '<p class="closing-title">Let’s talk through <em>your next move</em></p>'
    contact = 'Or call '+TEL+'.'
    if area:
        heading = '<h2 class="closing-title">Let\'s talk through <em>your next move</em></h2>'
        contact = AREA_TEL+f'<br><a href="mailto:{S["email"]}">Email {S["email"]}</a>'
    return ('<section class="closing-cta"><div class="closing-cta__inner">'+heading+
        '<div class="closing-actions"><a class="btn btn-primary btn-large" href="/contact/">'+label+'</a>'+booking_link('intro')+
        '<p class="closing-note">'+contact+'<span class="closing-promise">I respond personally, usually the same day.</span>'+'</p><p class="signoff"><span>Talk soon,</span>Nick</p></div></div></section>')


# Schematic line maps of places named in the copy. Decorative and not to scale; the
# same places are named in the adjacent text, so each drawing is hidden from assistive tech.
MAP_NOTE='<p class="map-caption">Schematic, not to scale</p>'
MAPS={
'carmel':('<svg class="map map--carmel" viewBox="0 0 480 300" aria-hidden="true" focusable="false">'
    '<rect class="map-ground" width="480" height="300"/>'
    '<path class="map-road map-road--minor" d="M0 62H480M0 238H480"/>'
    '<rect class="map-district" x="150" y="124" width="166" height="52" rx="3"/>'
    '<path class="map-road" d="M0 150H480M330 0V300"/>'
    '<path class="map-trail" d="M206 0C204 70 212 120 208 170S200 250 204 300"/>'
    '<circle class="map-roundabout" cx="330" cy="62" r="13"/><circle class="map-roundabout" cx="330" cy="150" r="15"/><circle class="map-roundabout" cx="330" cy="238" r="13"/>'
    '<circle class="map-point" cx="208" cy="166" r="5"/>'
    '<text class="map-label map-label--trail" x="192" y="28" text-anchor="end">Monon</text><text class="map-label map-label--trail" x="192" y="50" text-anchor="end">Greenway</text>'
    '<text class="map-label map-label--place" x="24" y="96">Arts &amp; Design</text><text class="map-label map-label--place" x="24" y="118">District</text>'
    '<text class="map-label" x="24" y="200">Main St</text>'
    '<text class="map-label" x="346" y="98">Range</text><text class="map-label" x="346" y="120">Line Rd</text>'
    '<text class="map-label map-label--muted" x="352" y="282">roundabouts</text></svg>'),
'westfield':('<svg class="map map--westfield" viewBox="0 0 480 300" aria-hidden="true" focusable="false">'
    '<rect class="map-ground" width="480" height="300"/>'
    '<path class="map-road map-road--minor" d="M0 286H480"/>'
    '<rect class="map-park" x="34" y="62" width="272" height="206" rx="4"/>'
    +''.join(f'<rect class="map-field" x="{52+c*62}" y="{82+r*60}" width="50" height="42" rx="2"/><path class="map-field-line" d="M{77+c*62} {82+r*60}v42"/><circle class="map-field-line" cx="{77+c*62}" cy="{103+r*60}" r="7"/>' for r in range(2) for c in range(4))
    +''.join(f'<path class="map-diamond" d="M{52+c*62} 250v-42a42 42 0 0 1 42 42z"/>' for c in range(4))+
    '<path class="map-trail" d="M366 0C362 80 370 150 364 210S358 270 362 300"/>'
    '<text class="map-label map-label--place" x="34" y="44">Grand Park</text>'
    '<text class="map-label map-label--trail" x="382" y="150">Monon</text><text class="map-label map-label--trail" x="382" y="172">Trail</text></svg>'),
'fishers':('<svg class="map map--fishers" viewBox="0 0 480 300" aria-hidden="true" focusable="false">'
    '<rect class="map-ground" width="480" height="300"/>'
    '<path class="map-road map-road--minor" d="M0 84H480M0 252H480"/>'
    '<path class="map-river" d="M60 0C108 70 30 130 64 196S110 260 94 300"/>'
    '<path class="map-highway" d="M380 300L480 110"/>'
    +''.join(f'<rect class="map-block" x="{x}" y="{y}" width="26" height="22" rx="2"/>' for x in [190,220,264,294] for y in [112,142,172])+
    '<path class="map-trail" d="M252 0V300"/>'
    '<rect class="map-district" x="336" y="154" width="70" height="44" rx="3"/>'
    '<text class="map-label map-label--river" x="102" y="150">White</text><text class="map-label map-label--river" x="102" y="172">River</text>'
    '<text class="map-label map-label--trail" x="266" y="34">Nickel Plate</text><text class="map-label map-label--trail" x="266" y="56">Trail</text>'
    '<text class="map-label" x="244" y="230" text-anchor="end">Downtown</text>'
    '<text class="map-label map-label--place" x="336" y="120">Fishers</text><text class="map-label map-label--place" x="336" y="142">District</text>'
    '<text class="map-label map-label--muted" x="420" y="282">I-69</text></svg>'),
}
MAPS['noblesville']=('<svg class="map map--noblesville" viewBox="0 0 480 300" aria-hidden="true" focusable="false">'
    '<rect class="map-ground" width="480" height="300"/>'
    '<path class="map-road map-road--minor" d="M0 60H480M0 270H480M420 0V300"/>'
    '<path class="map-river" d="M150 0C130 80 172 150 140 220S120 280 130 300"/>'
    +''.join(f'<rect class="map-block" x="{x}" y="{y}" width="34" height="30" rx="2"/>' for x in [220,262,304] for y in [100,140,180] if not (x==262 and y==140))+
    '<rect class="map-district" x="262" y="140" width="34" height="30" rx="2"/><circle class="map-point" cx="279" cy="155" r="5"/>'
    '<text class="map-label" x="220" y="90">Downtown</text>'
    '<text class="map-label map-label--place" x="220" y="236">Courthouse</text><text class="map-label map-label--place" x="220" y="258">square</text>'
    '<text class="map-label map-label--river" x="34" y="140">White</text><text class="map-label map-label--river" x="34" y="162">River</text></svg>')
MAPS['zionsville']=('<svg class="map map--zionsville" viewBox="0 0 480 300" aria-hidden="true" focusable="false">'
    '<rect class="map-ground" width="480" height="300"/>'
    '<path class="map-road map-road--minor" d="M0 270H480M0 118H140M330 118H480"/>'
    '<path class="map-trail map-trail--thin" d="M64 300C92 236 60 170 84 110S70 30 96 0"/>'
    +''.join(f'<rect class="map-block" x="{x}" y="{y}" width="30" height="26" rx="2"/>' for x in [168,232] for y in [62,96,130,164,198])+
    '<path class="map-brick" d="M215 40V250"/>'
    '<rect class="map-park" x="300" y="150" width="78" height="60" rx="3"/>'
    '<text class="map-label map-label--place" x="215" y="28" text-anchor="middle">Brick Main Street</text>'
    '<text class="map-label" x="300" y="96">The Village</text>'
    '<text class="map-label map-label--trail" x="300" y="236">Lincoln Park</text>'
    '<text class="map-label map-label--muted" x="104" y="232">trail</text></svg>')
COUNTY=('<svg class="map map--county" viewBox="0 0 480 360" role="img" aria-label="Schematic map, not to scale: Westfield sits north of Carmel along the Monon, and Fishers lies east of Carmel across the White River.">'
    '<rect class="map-ground" width="480" height="360"/>'
    '<rect class="map-town" x="34" y="24" width="252" height="138" rx="4"/>'
    '<rect class="map-town" x="34" y="176" width="196" height="160" rx="4"/>'
    '<rect class="map-town" x="276" y="176" width="172" height="160" rx="4"/>'
    '<path class="map-river" d="M352 0C330 70 300 120 262 168S246 280 254 360"/>'
    '<path class="map-trail" d="M150 360C148 250 154 160 150 0"/>'
    '<path class="map-trail map-trail--thin" d="M330 228V336"/>'
    '<circle class="map-point" cx="104" cy="112" r="5"/><circle class="map-point" cx="151" cy="262" r="5"/><circle class="map-point" cx="420" cy="300" r="5"/>'
    '<text class="map-town-name" x="52" y="62">Westfield</text><text class="map-town-name" x="52" y="214">Carmel</text><text class="map-town-name" x="294" y="214">Fishers</text>'
    '<text class="map-label" x="114" y="130">Grand Park</text>'
    '<text class="map-label" x="62" y="290">Arts &amp; Design</text><text class="map-label" x="62" y="312">District</text>'
    '<text class="map-label" x="410" y="306" text-anchor="end">Fishers</text><text class="map-label" x="410" y="328" text-anchor="end">District</text>'
    '<text class="map-label map-label--trail" x="160" y="154">Monon</text>'
    '<text class="map-label map-label--trail" x="340" y="254">Nickel</text><text class="map-label map-label--trail" x="340" y="276">Plate</text>'
    '<text class="map-label map-label--river" x="324" y="40">White River</text></svg>')

AREAS=[('carmel','Carmel','Start here if established neighborhoods and time on the Monon are on your list.'),('westfield','Westfield','Compare new-build plans with existing homes, and put Grand Park on your map.'),('fishers','Fishers','Compare downtown routines with life closer to Fishers District.'),
       ('north-indianapolis','North Indianapolis','Older homes from Meridian-Kessler to Nora, trail access in Broad Ripple, and homes around Geist.')]
MORE_AREAS=[('noblesville','Noblesville','Start at the courthouse square, then compare streets near the White River with newer neighborhoods.'),('zionsville','Zionsville','The Village’s brick Main Street, nearby parks and trails, and a range of home ages.')]
ALL_AREAS=AREAS+MORE_AREAS
def towns(level='h2'):
    return '<div class="town-ledger">'+''.join(
        f'<article class="town"><{level} class="town-name"><a href="/areas/{slug}/">{city} '
        f'<span aria-hidden="true">→</span></a></{level}><p>{desc}</p></article>'
        for slug,city,desc in AREAS
    )+'</div>'

def more_towns():
    return ('<div class="more-towns"><p class="more-towns__label">More area guides</p><ul>'+''.join(f'<li><a href="/areas/{slug}/"><span class="more-towns__name">{city}</span><span class="more-towns__desc">{desc}</span><span class="more-towns__more" aria-hidden="true">Read the guide <span>→</span></span></a></li>' for slug,city,desc in MORE_AREAS)+'</ul></div>')

def area_switch(current):
    return '<nav class="area-switch" aria-label="Area guides">'+''.join('<a href="/areas/'+slug+'/"'+(' aria-current="page"' if slug==current else '')+'>'+city+'</a>' for slug,city,_ in ALL_AREAS)+'</nav>'

def picture(sizes,cls='portrait',priority=False,caption=''):
    widths=[160,200,320,348,400,636]
    webp=', '.join(f'/assets/portrait-nick-{w}.webp {w}w' for w in widths)
    jpg=', '.join(f'/assets/portrait-nick-{w}.jpg {w}w' for w in widths)
    pri=' fetchpriority="high"' if priority else ' loading="lazy" decoding="async"'
    cap=f'<figcaption>{caption}</figcaption>' if caption else ''
    return f'<figure class="{cls}"><picture><source type="image/webp" srcset="{webp}" sizes="{sizes}"><img src="/assets/portrait-nick-400.jpg" srcset="{jpg}" sizes="{sizes}" width="636" height="954"{pri} alt="Nick Giulioni seated and looking out a window."></picture>{cap}</figure>'

def jpeg_size(path):
    data=path.read_bytes(); i=2
    while i<len(data):
        if data[i]!=0xFF: i+=1; continue
        marker=data[i+1]; length=int.from_bytes(data[i+2:i+4],'big')
        if marker in (0xC0,0xC1,0xC2): return int.from_bytes(data[i+7:i+9],'big'),int.from_bytes(data[i+5:i+7],'big')
        i+=2+length
    raise ValueError(path)

# Photo slots (all optional, all driven by site.json; an empty slot renders nothing or falls back):
#   "hero_photo":   null | {"id","alt"}                                    -> /assets/nick/<id>-<size>.<ext>  (home hero; falls back to the existing portrait)
#   "about_photos": [] | up to three {"id","alt","caption"?,"credit"?,"fit"?} -> /assets/nick/<id>-<size>.<ext>  (About page; "fit": "contain" = never crop)
#   "area_photos":  {"<area-slug>": null | {"id","alt","caption","credit","license"?,"license_url"?,"source_url"?}} -> /assets/areas/<id>-<size>.<ext>
# <size> is the long edge in pixels. Provide AVIF, WebP and JPEG at each available size.
SLOT_SIZES=[440,600,800,1086,1200,1600,2400]
NICK_DIR='nick'; AREA_DIR='areas'
def photo_picture(folder,item,sizes,priority=False):
    found=[n for n in SLOT_SIZES if (ROOT/'assets'/folder/f'{item["id"]}-{n}.jpg').exists()]
    if not found: raise FileNotFoundError(f'assets/{folder}/{item["id"]}-<size>.jpg')
    for n in found:
        for ext in ['avif','webp']:
            if not (ROOT/'assets'/folder/f'{item["id"]}-{n}.{ext}').exists(): raise FileNotFoundError(f'assets/{folder}/{item["id"]}-{n}.{ext}')
    dims=[(jpeg_size(ROOT/'assets'/folder/f'{item["id"]}-{n}.jpg'),n) for n in found]
    (w,h),_=dims[-1]
    srcset=lambda ext: ', '.join(f'/assets/{folder}/{item["id"]}-{n}.{ext} {dw}w' for (dw,_),n in dims)
    load=' fetchpriority="high"' if priority else ' loading="lazy" decoding="async"'
    return (f'<picture><source type="image/avif" srcset="{srcset("avif")}" sizes="{sizes}"><source type="image/webp" srcset="{srcset("webp")}" sizes="{sizes}">'
        f'<img src="/assets/{folder}/{item["id"]}-{dims[0][1]}.jpg" srcset="{srcset("jpg")}" sizes="{sizes}" width="{w}" height="{h}" alt="{e(item["alt"])}"{load}></picture>')
def photo(folder,item,sizes,cls,priority=False,with_caption=True):
    pic=photo_picture(folder,item,sizes,priority)
    cap=''
    if with_caption and (item.get('caption') or item.get('credit')):
        credit=''
        if item.get('credit'):
            who=e(item['credit'])
            if item.get('source_url'): who=f'<a href="{e(item["source_url"])}">{who}</a>'
            lic=e(item.get('license','')) if item.get('license') else ''
            if lic and item.get('license_url'): lic=f'<a href="{e(item["license_url"])}">{lic}</a>'
            credit='<span class="photo-credit">Photo: '+who+(f' · {lic}' if lic else '')+'</span>'
        cap='<figcaption>'+(f'<span class="photo-caption">{e(item["caption"])}</span>' if item.get('caption') else '')+credit+'</figcaption>'
    return f'<figure class="{cls}">{pic}{cap}</figure>'

def flip_pair(pair_id, sizes):
    pair = S['work_gallery'][pair_id]
    frames = []
    for state in ('before', 'after'):
        item = {'id': f'{pair_id}-{state}', 'alt': pair[state]}
        frames.append(f'<div class="flip-frame"><p class="flip-label">{state.title()}</p>'
                      + photo_picture('work', item, sizes) + '</div>')
    caption = f'{e(pair["city"])} · {e(pair["room"])}'
    return ('<figure class="flip-pair"><div class="flip-frames">' + ''.join(frames)
            + f'</div><figcaption>{caption}</figcaption></figure>')


FLIP_INLINE_SIZES = '(max-width: 700px) 46vw, (max-width: 900px) 30vw, 350px'
FLIP_GALLERY_SIZES = '(max-width: 800px) 46vw, 290px'
FLIP_LEAD_SIZES = '(max-width: 1296px) 46vw, 600px'


def gallery(pair_ids, title, intro='', after=''):
    if not pair_ids:
        return ''
    pairs = [flip_pair(pair_id, FLIP_LEAD_SIZES if i == 0 else FLIP_GALLERY_SIZES)
             for i, pair_id in enumerate(pair_ids)]
    return ('<section id="properties-worked-on" class="work-gallery" aria-labelledby="work-gallery-title">'
            '<div class="work-head"><p class="section-label">Before and after</p>'
            f'<h2 id="work-gallery-title">{e(title)}</h2>{intro}</div>'
            '<div class="work-grid">' + ''.join(pairs) + '</div>' + after + '</section>')


def hero_figure():
    item=S.get('hero_photo')
    if item: return photo(NICK_DIR,item,HERO_SIZES,'portrait hero-portrait',priority=True,with_caption=False)
    return picture(HERO_SIZES,'portrait hero-portrait',True)

# About grid: two-up 4:5 portraits (full-width 3:2 below when three are listed); one column at or below ABOUT_STACK px.
# A photo with "fit": "contain" keeps its full frame (no crop, no object-position) at every size.
PAGE_WIDTH='calc(100vw - clamp(2.5rem, 8vw, 6rem))'
ABOUT_STACK=600
ABOUT_FITS={None,'cover','contain'}
def arts_district_portrait():
    item = S.get('hero_photo')
    sizes = '(max-width: 700px) 168px, (max-width: 900px) 220px, 330px'
    if item:
        return photo(NICK_DIR, item, sizes, 'portrait arts-portrait', priority=True)
    return picture(sizes, 'portrait arts-portrait', priority=True)


def about_sizes(count,index):
    if count==1: return f'(max-width: 856px) {PAGE_WIDTH}, 760px'
    if count==3 and index==2: return f'(max-width: 1296px) {PAGE_WIDTH}, 1200px'
    return f'(max-width: {ABOUT_STACK}px) {PAGE_WIDTH}, (max-width: 1296px) calc(({PAGE_WIDTH} - 1.25rem) / 2), 590px'

def about_photos():
    items=(S.get('about_photos') or [])[:3]
    if not items: return ''
    figures=[]
    for index,item in enumerate(items):
        fit=item.get('fit')
        if fit not in ABOUT_FITS: raise ValueError(f'about_photos.{item["id"]}.fit must be "cover" or "contain"')
        cls='about-photo'
        if len(items)==3 and index==2: cls+=' about-photo--wide'
        if fit=='contain': cls+=' about-photo--contain'
        figures.append(photo(NICK_DIR,item,about_sizes(len(items),index),cls))
    return '<section class="about-photos about-photos--'+str(len(items))+'">'+''.join(figures)+'</section>'

def area_photo(slug):
    item=(S.get('area_photos') or {}).get(slug)
    if not item: return ''
    if not item.get('credit'): raise ValueError('area_photos.'+slug+' needs a credit')
    return '<section class="town-photo">'+photo(AREA_DIR,item,'(max-width: 1240px) calc(100vw - 2.5rem), 1200px','town-photo__figure')+'</section>'

def guide_section(title, *items, prose=False):
    # Keep the normal paragraph and list margins for longer passages.
    item_class = '' if prose else ' class="guide-item"'
    body = '\n'.join(f'<div{item_class}>{item}</div>' for item in items)
    return f'<section class="guide-group"><h2>{e(title)}</h2><div class="guide-items">\n{body}\n</div></section>'


def guide_cta(current, title):
    others = [(f'/areas/{slug}/', city) for slug, city, _ in ALL_AREAS if slug != current]
    others.append(('/areas/', 'All area guides'))
    links = ''.join(f'<a class="guide-cta__link" href="{url}">{e(label)} <span aria-hidden="true">→</span></a>'
                    for url, label in others)
    return (f'<section class="guide-cta"><div class="guide-cta__text"><h2 class="guide-cta__title">{e(title)}</h2></div>'
            f'<div class="guide-cta__actions">{links}</div></section>')


def page(path,title,description,h1,body,card='home',noindex=False,hero=False,kicker='Central Indiana real estate',deck='',actions='',extra='',art='',variant=''):
    url='https://giulioni.com'+path
    head=f'<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><title>{e(title)}</title><meta name="description" content="{e(description)}">'
    if not noindex: head+=f'<link rel="canonical" href="{url}">'
    for prefix,key in [('property','og:title'),('property','og:description'),('property','og:url'),('property','og:type'),('property','og:image'),('property','og:image:width'),('property','og:image:height'),('property','og:image:alt'),('name','twitter:card'),('name','twitter:title'),('name','twitter:description'),('name','twitter:image'),('name','twitter:image:alt')]:
        value={'og:title':title,'og:description':description,'og:url':url,'og:type':'website','og:image':'https://giulioni.com/assets/og-'+card+'.png','og:image:width':'1200','og:image:height':'630','og:image:alt':'Nick Giulioni, Indiana real estate broker','twitter:card':'summary_large_image','twitter:title':title,'twitter:description':description,'twitter:image':'https://giulioni.com/assets/og-'+card+'.png','twitter:image:alt':'Nick Giulioni, Indiana real estate broker'}[key]
        head+=f'<meta {prefix}="{key}" content="{e(value)}">'
    head+='<meta name="theme-color" content="#1c3a2d"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="icon" href="/favicon.ico" sizes="any"><link rel="apple-touch-icon" href="/apple-touch-icon.png"><link rel="stylesheet" href="/styles.css">'
    head+='<script defer src="/assets/analytics.js"></script>'
    for font in ['instrument-serif-latin-normal','instrument-sans-latin-wght']: head+=f'<link rel="preload" href="/assets/fonts/{font}.woff2" as="font" type="font/woff2" crossorigin>'
    if noindex: head+='<meta name="robots" content="noindex">'
    if path in ['/', '/about/']:
        schema={'@context':'https://schema.org','@type':'RealEstateAgent','name':'Nick Giulioni','url':'https://giulioni.com/','email':S['email'],'telephone':'+1-463-223-9952','image':'https://giulioni.com/assets/portrait-nick-636.jpg','areaServed':[{'@type':'Place' if x=='North Indianapolis' else 'City','name':x+', Indiana'} for x in ['Carmel','Westfield','Fishers','North Indianapolis','Noblesville','Zionsville']],'worksFor':{'@type':'RealEstateAgent','name':'T&H Realty Services','address':{'@type':'PostalAddress','streetAddress':'760 E. 52nd St','addressLocality':'Indianapolis','addressRegion':'IN','postalCode':'46205'}}}
        head+='<script type="application/ld+json">'+json.dumps(schema)+'</script>'
    heading=''
    if not hero:
        cls='page-header'+(' page-header--'+variant if variant else '')
        inner='<div class="page-header__text"><p class="page-kicker">'+kicker+'</p><h1 class="page-title">'+e(h1)+'</h1>'+(f'<p class="page-deck">{deck}</p>' if deck else '')+(f'<div class="hero-actions">{actions}</div>' if actions else '')+extra+'</div>'
        heading='<header class="'+cls+'">'+inner+art+'</header>'
    slug=('home' if path=='/' else path.strip('/').replace('/','-').replace('.html',''))
    dest=ROOT/('404.html' if path=='/404.html' else path.lstrip('/')+'index.html'); dest.parent.mkdir(parents=True,exist_ok=True)
    main=(heading+body).replace('new-build','<span class="nowrap">new-build</span>')
    if '<form ' in body:
        head+='<script src="/assets/consult-form.js" defer></script>'
    phone_label = f' aria-label="{e(CALL_OR_TEXT)}"' if path.startswith('/areas/') and path != '/areas/' else ''
    dest.write_text('<!doctype html>\n<html lang="en"><head>'+head+'</head><body class="page-'+slug+'">'+header(path, phone_label)+'<main id="main" class="page-main">'+main+'</main>'+footer(phone_label)+'</body></html>\n')

def media_entries():
    entries = []
    for item in S['podcast_appearances']:
        date = '<p class="media-date">'+e(item['date'])+'</p>' if item.get('date') else ''
        entries.append('<article class="media-entry">\n'
            '      <div class="media-meta"><h2 class="show-name">'+e(item['show'])+'</h2>'+date+'</div>\n'
            '      <div class="entry-detail">\n'
            '        <p class="episode-title"><a href="'+e(item['url'], quote=True)+'">'+e(item['title'])+'</a></p>\n'
            '        <p>'+e(item['description'])+'</p>\n'
            '      </div>\n    </article>')
    return '\n'.join(entries)

HERO_SIZES='(max-width: 460px) calc(100vw - 2.5rem), (max-width: 700px) 400px, (max-width: 1200px) 35vw, 414px'
FACTS=(
    '<section class="facts" aria-label="At a glance"><ul class="facts-list">'
    f'<li class="fact"><span class="fact-figure">{e(S["properties_touched"])}</span>'
    '<span class="fact-label">properties touched through my own portfolio and flips</span></li>'
    '<li class="fact"><span class="fact-figure">Since 2017</span><span class="fact-label">Investing in Indianapolis</span></li>'
    '<li class="fact"><span class="fact-figure">Renovation and new builds</span><span class="fact-label">Years running the work</span></li>'
    '<li class="fact"><span class="fact-figure">Carmel</span><span class="fact-label">Where I live, serving the north side and suburbs</span></li>'
    '</ul></section>'
)
RENOVATION_INTRO=(
    "<p>When I walk a house, I see two versions of it: the one in front of me and the one it could be. "
    "As an investor, I've bought homes that needed real work and planned the renovation myself.</p>"
    '<ul class="renovation-notes">'
    "<li><strong>For sellers</strong> We separate repairs worth doing before listing from changes a buyer may want to make their own way.</li>"
    "<li><strong>For buyers</strong> We look past the finishes at systems, layout, and the cost of changes, alongside a professional inspection.</li>"
    "<li><strong>For owners deciding</strong> If you're weighing selling, fixing up first, or renting, I'll walk you through all three.</li>"
    '</ul>'
)
HOME=(
    '<section class="home-hero"><div class="hero-grid">'
    '<div class="hero-content"><p class="page-kicker">Indiana real estate broker<span class="kicker-sep"> · </span><span class="kicker-firm">T&amp;H Realty Services</span></p>'
    '<h1 class="hero-lede">I see what a house <em>needs.</em></h1>'
    "<p class=\"hero-targeting\">I help buyers spot expensive surprises and sellers decide what's actually worth fixing. "
    f"With {e(S['properties_touched'])} properties touched as an Indy investor, I bring that experience to your next move.</p>"
    '<div class="hero-actions"><a class="btn btn-primary btn-large" href="/contact/">Request a consult</a>'+booking_link('intro', 'btn btn-secondary btn-large')
    +HERO_PHONE+'</div></div>'+hero_figure()+'</div></section>'
    '<section class="home-paths"><h2>Buying or selling?</h2><div class="paths">'
    '<a class="path" href="/sell/"><span class="path-title">Selling</span>'
    '<span class="path-text">Before you list, let’s decide what’s worth fixing, what can wait, and whether selling or renting makes more sense.</span>'
    '<span class="path-arrow" aria-hidden="true">→</span></a>'
    '<a class="path" href="/buy/"><span class="path-title">Buying</span>'
    '<span class="path-text">I’ll help you compare towns and see past the finishes, so you know what a house will really need.</span>'
    '<span class="path-arrow" aria-hidden="true">→</span></a></div></section>'
    '<section class="home-case-study"><div class="work-head"><h2>Before and after</h2></div>'
    +flip_pair('flip-01-indianapolis-kitchen', '(max-width: 808px) 46vw, 384px')
    +f'<p class="case-study-caption">{e(S["home_case_study_caption"])}</p></section>'
    +slot('sell-or-rent-home')
    +FACTS+
    '<section class="approach"><h2>A practical eye for your next home</h2><div>'
    '<p class="approach-lead">I spent about ten years leading sales in e-commerce before real estate became my work. '
    'Since 2017 I’ve bought, held, renovated, and sold homes across Indianapolis. '
    'Running renovation and new-build work taught me to ask what sits behind a finish. '
    'I live in Carmel, and I bring that eye to every buyer and seller I work with.</p>'
    '<a class="text-link" href="/about/">More about me</a></div></section>'
    +gallery(
        ['flip-04-indianapolis-living', 'flip-07-westfield-bathroom'],
        'More renovation projects',
        RENOVATION_INTRO,
        '<div class="hero-actions"><a class="btn btn-primary" href="/contact/">Request a consult</a>'
        '<a class="text-link" href="/about/#properties-worked-on">See all seven before-and-after pairs</a></div>',
    )+
    '<section class="towns"><div class="towns-head"><h2>Find a place that fits your day</h2>'
    '<div class="towns-head__aside"><a class="text-link" href="/areas/">See every area guide</a></div></div>'
    +towns('h3')+more_towns()+'</section>'
    +section('The podcast', POD+' <a href="/podcast/">Podcast and earlier media</a>.')
    +cta()
)

AREA_ACTIONS = '<a class="btn btn-primary btn-large" href="/contact/">Request a consult</a>'+booking_link('intro')+'<p class="hero-call">'+AREA_TEL+'</p>'
SELLER_ACTIONS = ('<div class="hero-actions"><a class="btn btn-primary" href="/contact/">Request a seller consult</a>'
                  '<a class="hero-link" href="/sell/#sell-or-rent">Ask about sell or rent</a></div>')


NORTH_NEIGHBORHOODS = [
    ('meridian-kessler', 'Meridian-Kessler'),
    ('broad-ripple', 'Broad Ripple'),
    ('butler-tarkington', 'Butler-Tarkington'),
    ('nora', 'Nora'),
    ('geist', 'Geist'),
]
NORTH_JUMP_LINKS = (
    '<nav class="neighborhood-nav" aria-label="North Indianapolis neighborhoods">'
    '<p>Explore the neighborhoods</p><ul>'
    + ''.join(f'<li><a href="#{slug}">{name} <span aria-hidden="true">↓</span></a></li>'
              for slug, name in NORTH_NEIGHBORHOODS)
    + '</ul></nav>'
)


def area_page(slug, title, description, kicker, h1, lead, nearby, *sections, art=None):
    body = '\n'.join([area_photo(slug), *sections, guide_cta(slug, nearby), cta(area=True)])
    if art is None:
        art = '<div class="page-header__art">'+MAPS[slug]+MAP_NOTE+'</div>'
    page(f'/areas/{slug}/', title, description, h1, body, card='areas', kicker=e(kicker),
         deck=e(lead, quote=False), actions=AREA_ACTIONS, extra=area_switch(slug),
         art=art, variant='area')


def build():
    page('/', 'Nick Giulioni | Real estate in Carmel and North Indianapolis', 'Buyer and seller help in Carmel, Westfield, Fishers, North Indianapolis, Noblesville, and Zionsville from an investor with renovation experience and T&H Realty Services broker.', '', HOME, hero=True)
    page('/sell/', 'Selling a home on the north side of Indianapolis | Nick Giulioni',
         'A personal seller consult, preparation advice and a sell-versus-rent review for your home in Carmel, Westfield, Fishers, North Indianapolis, Noblesville, and Zionsville.',
         'Thinking about selling?',
         section('A listing consult starts with listening',
                 'We talk through your goals, walk the property, and identify the questions that need answering before a listing.', 'lede-block')
         +'<section class="pair"><div class="pair-item"><h2>Selling is one option</h2><p>Keeping a property means weighing rent, expenses, repair reserves, and the time you want to put into it. Selling means weighing preparation, timing, and what you would do with the proceeds. The numbers I share are not an appraisal.</p></div>'
         '<div class="pair-item"><h2>Fix what matters</h2><p>Years running renovation and new-build work help me ask useful questions about condition. We can separate work worth pricing before a listing from changes a buyer may prefer to make. An older home and a new build deserve different preparation conversations.</p>'
         +flip_pair('flip-02-indianapolis-front', FLIP_INLINE_SIZES)+'</div></section>'
         +'<section class="process-panel"><h2>A clear process, with me directly</h2><div class="process-body"><p>I am newly licensed as a broker. I bring '+STAT+' from my investing and renovation experience, and I live in Carmel. We agree on priorities, review the pricing rationale together, and set a communication plan before moving forward.</p>'
         '<p class="mgmt-referral">If you would rather keep the property and have it managed, I can introduce you to <a href="https://threaltyinc.com/">T&amp;H</a>.</p></div></section>'
         +slot('sell-or-rent-sell')+cta(),
         card='sell', kicker='Indiana real estate broker<span class="kicker-sep"> · </span><span class="kicker-firm">T&amp;H Realty Services</span>',
         deck='I help sellers in Carmel, Westfield, Fishers, North Indianapolis, Noblesville, and Zionsville decide what to fix and when to list.',
         actions='<a class="btn btn-primary btn-large" href="/contact/">Request a consult</a>'+booking_link('sell_or_rent')+HERO_PHONE+'<a class="hero-link hero-link--quiet" href="#sell-or-rent">Ask about sell or rent</a>',
         variant='band')
    page('/buy/', 'Buying a home in Carmel and North Indianapolis | Nick Giulioni',
         'Compare towns, home condition and new-build choices with a personal buyer consult for Indianapolis’ north side and suburbs from Nick Giulioni.',
         'Buying on the north side? Start with the area.',
         section('Choose your everyday routine',
                 'Compare <a href="/areas/carmel/">Carmel</a>, <a href="/areas/westfield/">Westfield</a>, <a href="/areas/fishers/">Fishers</a>, and <a href="/areas/north-indianapolis/">North Indianapolis</a>, plus <a href="/areas/noblesville/">Noblesville</a> and <a href="/areas/zionsville/">Zionsville</a>. Start with where you need to be and how much house you want to look after.', 'lede-block')
         +'<section class="pair"><div class="pair-item"><h2>Look beyond the finishes</h2><p>For an existing home, we can talk through condition, likely projects, and what to ask an inspector. For a new build, we can compare the base plan with options, timing, and the finished cost. My renovation background helps me spot questions to bring to a professional inspection.</p>'
         +flip_pair('flip-05-indianapolis-sunroom', FLIP_INLINE_SIZES)+'</div>'
         '<div class="pair-item"><h2>What a buyer consult covers</h2><p>We discuss your budget, timing, location, and tolerance for projects. Then we agree on the next steps, including financing conversations and a plan for seeing homes.</p></div></section>'
         +cta(), card='buy', kicker='Buying · Indianapolis north side &amp; suburbs',
         deck='Choose the everyday routine first. Then look beyond the finishes.',
         art='<div class="page-header__art">'+COUNTY+'</div>', variant='area')
    page('/areas/', 'Carmel, Westfield, Fishers, and North Indianapolis real estate guides | Nick Giulioni',
         'A practical starting point for choosing between Carmel, Westfield, Fishers, North Indianapolis, Noblesville, and Zionsville.',
         'North side and north suburbs',
         '<section class="towns towns--index">'+towns()+more_towns()+'</section>'+cta(),
         card='areas', kicker='Area guides · Central Indiana',
         deck='Compare the neighborhoods, the routes you’d use, and the homes you’ll find there.', variant='band')

    area_page(
        'carmel',
        'Carmel, Indiana Real Estate Agent and Area Guide | Nick Giulioni',
        f'Buying or selling in Carmel, Indiana? Work with Nick Giulioni, a Carmel resident and investor with {S["properties_touched"]} properties touched. Compare the Arts and Design District, older homes, and new builds.',
        'Area guide · Hamilton County, Indiana',
        'Carmel, Indiana real estate, from someone who lives here',
        "I'm Nick, a Carmel resident and an Indiana real estate broker with T&H Realty Services. Before I ever represented a buyer or seller, I spent years buying, renovating, and renting homes around Central Indiana. So when we look at a Carmel house together, I look past the finishes and ask what the house actually needs.",
        'Comparing Carmel with nearby areas?',
        guide_section('Is Carmel the right fit?',
            '<p>Start with the routine you want, not the address. If you picture coffee, galleries, and a walk through the Arts and Design District, spend real time there before you pick a home. If privacy and a bigger yard matter more than being close to the action, look beyond the district and compare the actual lots.</p>'
            '<p>Then test the drive. Go from each neighborhood on your list to work and your regular errands, at the time you would normally leave and the time you would normally come home. A house near a favorite spot still has to work for the rest of your week.</p>',
            prose=True,
        ),
        guide_section('The Arts and Design District and the Monon',
            '<p>The City of Carmel describes the Arts and Design District as sitting in the heart of Old Town Carmel, with the Monon Greenway running through its center and urban apartments and condos nearby. That makes it a natural starting point if you want less yard work and more walking.</p>'
            '<p>If you want to be able to walk there, check the actual route from each home, including crossings and the trip back. Being in Carmel and being a comfortable walk from the district are two different things.</p>'
            '<div class="guide-item"><p class="source">Source:<span class="source-list"><a href="https://www.carmel.in.gov/our-city/resident/arts-design-district">City of Carmel Arts and Design District</a></span></p></div>',
            prose=True,
        ),
        guide_section('A condo, an older home, or a new build?',
            '<ul>'
            '<li><p><strong>Condo or townhome near the district.</strong> Good if low upkeep matters most. Ask about HOA rules, fees, and reserves before you fall for the kitchen.</p></li>'
            "<li><p><strong>An existing house.</strong> Weigh the floor plan and condition against what it would take to change them. An updated kitchen doesn't tell you anything about the roof, the systems, or past alterations.</p></li>"
            '<li><p><strong>A new build.</strong> Ask which finishes, lot costs, and site work are included. Compare the full written total, not the advertised starting price.</p></li>'
            '</ul>'
            f"<p>I've touched {e(S['properties_touched'])} properties through my own portfolio and flipping, and I've spent years on renovation and new-build work. That means I can walk a Carmel house with you and separate the cosmetic wish list from the work that needs an inspection or a contractor's estimate.</p>",
            prose=True,
        ),
        guide_section('Selling a home in Carmel?',
            '<p>If you\'re thinking about selling, the first question isn\'t always "What\'s it worth?" It\'s "Should I sell, or should I keep it and rent it?" I\'ve been on both sides of that decision as an investor, and I\'ll walk through it with you honestly.</p>'
            "<p>Here's how I'd start:</p>"
            '<ol>'
            '<li><p>Walk the house together and list what buyers will notice first.</p></li>'
            "<li><p>Decide what's worth fixing before listing and what a buyer would rather handle.</p></li>"
            '<li><p>Talk through timing, and whether selling or renting makes more sense for this house and this year.</p></li>'
            '</ol>'
            + SELLER_ACTIONS,
            prose=True,
        ),
        guide_section('Before you commit',
            '<p><strong>Confirm the school boundary.</strong> Look up the specific address with Carmel Clay Schools and confirm enrollment details before you decide.</p>'
            '<p class="source">Source:<span class="source-list"><a href="https://www.ccs.k12.in.us/">Carmel Clay Schools</a></span></p>',
        ),
        guide_section('Carmel questions, answered',
            '<h3>Do you work with both buyers and sellers in Carmel?</h3>'
            "<p>Yes. I help buyers find and evaluate homes and help sellers decide how to prepare, price, and time a sale. I'm based in Carmel.</p>",
            "<h3>What does an investor's background change for me as a buyer?</h3>"
            "<p>I look at condition, layout, and the real cost of changes, not just the listing photos. If a house needs work, I'll help you figure out how much, and whether it's worth it.</p>",
            '<h3>Can you help me decide whether to sell or rent my Carmel home?</h3>'
            "<p>Yes. Send me the address and I'll review a sell-versus-rent comparison myself before it comes back to you. It's a starting point for a conversation, not an appraisal.</p>",
            "<h3>I'm moving to Carmel from out of state. Where do I start?</h3>"
            "<p>Start with a consult. Tell me how you want your week to look, and we'll narrow neighborhoods before we tour a single house.</p>",
        ),
        art=arts_district_portrait(),
    )

    area_page(
        'westfield',
        'Westfield, Indiana Real Estate Agent: New Builds and Existing Homes | Nick Giulioni',
        "Comparing a new build with an existing home in Westfield, Indiana? Nick Giulioni brings an investor's eye for finished cost, condition, and timing. Request a consult.",
        'Area guide · Hamilton County, Indiana',
        'Westfield, Indiana real estate: new build or existing home?',
        "A lot of Westfield searches come down to one choice: buy new, or buy a home that's already built. I'm Nick, a Carmel-based Indiana real estate broker with T&H Realty Services, and I've spent years on both sides of that choice as an investor and through renovation and new-build work. I'll help you compare the finished cost, not just the sticker.",
        'Comparing Westfield with nearby areas?',
        guide_section("Start with how you'd use Westfield",
            "<p>Put Westfield on your list if choosing a floor plan, or comparing a builder's proposal with an existing home, appeals to you. If Grand Park is part of your week, include it when you think about location. And if you need a home by a firm date, keep completed homes in the mix instead of counting on a proposed completion date.</p>"
            "<p>Drive the routes that matter: work, errands, and any regular sports commitments, at the hours you'd normally go. If a house fits your budget but the drive doesn't fit your schedule, widen the search before you compromise on your routine.</p>",
            prose=True,
        ),
        guide_section('Grand Park, downtown, and time outside',
            "<p>Use Grand Park's official site to check the campus and what's happening there when you plan a visit. Then spend time downtown, including Grand Junction Plaza, and look at the city's parks and trails to plan a route you'd actually use away from the campus. Treat these as separate stops when you compare locations.</p>"
            '<p class="source">Sources:<span class="source-list"><a href="https://grandpark.org/">Grand Park Sports Campus</a><a href="https://www.westfieldin.gov/">City of Westfield</a></span></p>',
        ),
        guide_section('Compare the finished cost, not the base price',
            '<ul>'
            '<li><p><strong>New build.</strong> Ask for a written breakdown of the lot, options, allowances, and any work due after closing.</p></li>'
            "<li><p><strong>Existing home.</strong> Price the repairs it needs now and any changes you'd want to make.</p></li>"
            "<li><p><strong>Side by side.</strong> Bring both totals to the same conversation, so a lower starting number doesn't hide a bigger project.</p></li>"
            '</ul>'
            f'<p>I\'ve touched {e(S["properties_touched"])} properties through my own portfolio and flipping. I know how fast "a few updates" can turn into a real budget, and I\'ll help you see that before you sign, not after.</p>',
            prose=True,
        ),
        guide_section('Timing matters as much as repairs',
            "<p>With a builder, ask how selections, walkthroughs, and changes to the delivery schedule are handled. With an existing Westfield home, decide which projects have to happen before you move in and which can wait. I'll help turn those questions into a practical list before we tour.</p>",
        ),
        guide_section('A bathroom renovation in Westfield',
            flip_pair('flip-07-westfield-bathroom', FLIP_INLINE_SIZES),
        ),
        guide_section('Selling a home in Westfield?',
            "<p>Selling an existing home in a town with a lot of new construction means buyers will compare your house with a builder's model. That's where prep matters.</p>"
            '<ol>'
            '<li><p>Walk the house and decide which updates buyers will actually pay for.</p></li>'
            '<li><p>Fix the items that could show up on an inspection and scare off offers.</p></li>'
            "<li><p>If you've thought about keeping it as a rental, let's compare selling and renting before you list.</p></li>"
            '</ol>'
            + SELLER_ACTIONS,
            prose=True,
        ),
        guide_section('Before you commit',
            "<p><strong>Verify enrollment for the property.</strong> Check the address and current enrollment process with Westfield Washington Schools. Don't assume an assignment from a listing.</p>"
            '<p class="source">Source:<span class="source-list"><a href="https://www.wws.k12.in.us/">Westfield Washington Schools</a></span></p>',
        ),
        guide_section('Westfield questions, answered',
            '<h3>Should I buy a new build or an existing home in Westfield?</h3>'
            "<p>It depends on your timeline, your budget for the finished home, and how much work you want to take on. We'll compare both with real totals.</p>",
            '<h3>Can you represent me when I buy from a builder?</h3>'
            "<p>Yes. It's worth having your own agent review the builder's paperwork and the full cost before you commit.</p>",
            '<h3>Do you help Westfield sellers?</h3>'
            "<p>Yes. I'll walk the home with you, help you decide what's worth fixing, and talk through pricing and timing.</p>",
            '<h3>Can you tell me if I should sell or rent my Westfield house?</h3>'
            "<p>Yes. Send the address, and I'll personally review a sell-versus-rent comparison before it comes back to you. It's not an appraisal.</p>",
        ),
    )

    area_page(
        'fishers',
        'Fishers, Indiana Real Estate Agent: Fishers District and Downtown | Nick Giulioni',
        'Buying or selling in Fishers, Indiana? Compare Fishers District, downtown Fishers, and the Nickel Plate Trail with Nick Giulioni, an agent and investor who has lived in Fishers.',
        'Area guide · Hamilton County, Indiana',
        'Fishers, Indiana real estate, from downtown to Fishers District',
        "I lived in Fishers before I moved to Carmel, so I know it as a neighbor, not just a map. I'm Nick, an Indiana real estate broker with T&H Realty Services, and I bring an investor's eye to every house: layout, condition, and what it would really take to make it yours.",
        'Comparing Fishers with nearby areas?',
        guide_section('Which version of your day are you buying?',
            "<p>If Fishers District is where you expect to spend an evening, visit it before you tour nearby homes. If downtown Fishers and the Nickel Plate Trail draw you in, start there instead. If walking from home matters, check the actual route before you count on it. A Fishers mailing address doesn't promise a walkable trip.</p>",
        ),
        guide_section('Try both the daily drive and the evening trip',
            "<p>Route your workday from each Fishers neighborhood on your shortlist, then try the trip to your favorite evening spot. Notice where you'd park or cross on foot. Keep those trips in the comparison, even when two homes look alike on paper.</p>",
        ),
        guide_section('Downtown, the District, and the trail',
            "<p>Visit downtown Fishers and Fishers District as two different destinations. The City of Fishers describes the Nickel Plate Trail as a 5-mile path that links neighborhoods, commercial areas, and the Nickel Plate District. Walk the part you'd actually use, and see how a particular home connects to it.</p>"
            '<p class="source">Source:<span class="source-list"><a href="https://fishersin.gov/nickel-plate-trail/">City of Fishers, Nickel Plate Trail</a></span></p>',
        ),
        guide_section('Looking near the water?',
            '<p>Geist Reservoir spans the Indianapolis and Fishers sides. If waterfront or nearby homes are part of your search, see <a href="/areas/north-indianapolis/#geist">what to check around Geist</a>.</p>',
        ),
        guide_section('The house itself',
            "<p>Compare the spaces you'll use every day: the entry, the kitchen, a workspace, and the outdoor area. For an existing house, ask whether a change you have in mind is a simple finish update or a layout project. For a new home, compare the plan and lot you picked with the final written specification, not just the model you toured.</p>"
            f"<p>Liking the neighborhood doesn't tell you what the house needs. I've touched {e(S['properties_touched'])} properties through my own portfolio and flipping, so we can list the work you can see, the questions for the inspector, and the projects you could put off. If the home is still being built, ask how the warranty and unfinished items are handled after handover.</p>",
            prose=True,
        ),
        guide_section('Selling a home in Fishers?',
            "<p>Before you list, let's figure out what your house needs and what it's worth doing.</p>"
            '<ol>'
            '<li><p>Walk through together and separate quick wins from bigger projects.</p></li>'
            '<li><p>Decide what to fix, what to refresh, and what to leave alone.</p></li>'
            '<li><p>If renting it out is on the table, compare sell versus rent with real numbers I review myself.</p></li>'
            '</ol>'
            + SELLER_ACTIONS,
            prose=True,
        ),
        guide_section('Before you commit',
            '<p><strong>Look up the school district for the address.</strong> Start with Hamilton Southeastern Schools and verify the boundary and enrollment details for the specific address.</p>'
            '<p class="source">Source:<span class="source-list"><a href="https://www.hseschools.org/">Hamilton Southeastern Schools</a></span></p>',
        ),
        guide_section('Fishers questions, answered',
            '<h3>Do you know Fishers well?</h3>'
            '<p>Yes. I lived in Fishers after moving to Indiana, and I live just up the road in Carmel now.</p>',
            '<h3>Can you help me compare Fishers with Carmel?</h3>'
            "<p>Yes. Bring your shortlist to a consult, and we'll compare the routines, the drives, and the homes themselves.</p>",
            '<h3>Do you work with Fishers sellers?</h3>'
            "<p>Yes. I'll help you decide what to fix before listing and whether selling or renting makes more sense.</p>",
            '<h3>Will you show me listings on your site?</h3>'
            '<p>Not yet. For now, the best way to see homes that fit is a consult, where we build your search together.</p>',
        ),
    )

    area_page(
        'north-indianapolis',
        'North Indianapolis Real Estate: Meridian-Kessler, Broad Ripple, Nora, Geist | Nick Giulioni',
        "Buying or selling on Indy's north side? Nick Giulioni is an agent and investor who knows what older homes need. Meridian-Kessler, Broad Ripple, Butler-Tarkington, Nora, and Geist.",
        'Area guide · Marion County, Indiana',
        'North Indianapolis real estate: older homes, real character, and what they need',
        "The north side of Indianapolis is full of older homes with character and a to-do list. I've renovated Indianapolis homes as an investor, so I can help you see past the finishes and plan for what a house actually needs.",
        'Comparing the north side with nearby areas?',
        guide_section('Explore five neighborhoods',
            '<h3 id="meridian-kessler">Meridian-Kessler</h3>'
            "<p>Between Meridian Street, Kessler Boulevard, the Monon Trail, and 38th Street, Meridian-Kessler has tree-lined streets and older homes in a range of styles. Walk a few blocks and notice how each street connects to the shops and errands you'd actually use.</p>"
            '<p class="source">Source:<span class="source-list"><a href="https://indyencyclopedia.org/meridian-kessler/">Encyclopedia of Indianapolis, Meridian-Kessler</a></span></p>',
            '<h3 id="broad-ripple">Broad Ripple</h3>'
            "<p>Broad Ripple Village sits where the Monon Trail and the Central Canal Towpath meet, with shops and restaurants close together. The towpath follows the historic Central Canal toward downtown. Visit at the times you'd really be there, including a weekend evening and a quiet weekday morning.</p>"
            '<p class="source">Sources:<span class="source-list"><a href="https://parks.indy.gov/facilities/central-canal-towpath-trail/">Indy Parks, Central Canal Towpath Trail</a><a href="https://www.visitindy.com/directory/monon-trail/">Visit Indy, Monon Trail</a></span></p>',
            '<h3 id="butler-tarkington">Butler-Tarkington</h3>'
            "<p>Just west of Meridian Street and next to Butler University, Butler-Tarkington grew as a residential neighborhood in the early 1900s. It takes its name from the university and author Booth Tarkington. Compare older homes street by street, and check how each one connects to the canal and the routes you'd use.</p>"
            '<p class="source">Source:<span class="source-list"><a href="https://indyencyclopedia.org/butler-tarkington/">Encyclopedia of Indianapolis, Butler-Tarkington</a></span></p>',
            '<h3 id="nora">Nora</h3>'
            "<p>Nora is farther north, around Westfield Boulevard and 86th Street, near the Carmel line. It mixes established neighborhoods with nearby shopping. Drive the routes you'd use most, at the hours you'd use them, before you compare homes.</p>"
            '<p class="source">Source:<span class="source-list"><a href="https://indyencyclopedia.org/nora/">Encyclopedia of Indianapolis, Nora</a></span></p>',
            '<h3 id="geist">Geist</h3>'
            "<p>Geist Reservoir sits mostly in northeast Indianapolis and southeast Fishers. You’ll find waterfront homes and neighborhoods off the water. If water access matters to you, ask about shoreline, dock, and HOA rules for the specific property.</p>"
            '<p class="source">Source:<span class="source-list"><a href="https://en.wikipedia.org/wiki/Geist_Reservoir">Wikipedia, Geist Reservoir</a></span></p>',
            '<p><strong>Also nearby.</strong> Castleton, around 82nd Street and I-69, is a useful landmark for the northeast side.</p>'
            '<p class="source">Source:<span class="source-list"><a href="https://indyencyclopedia.org/castleton/">Encyclopedia of Indianapolis, Castleton</a></span></p>',
        ),
        guide_section('Older homes deserve a closer look',
            '<p>An older home may have been updated more than once. Ask what was changed, when, and whether the work was permitted. Keep the inspection focused on systems, not just finishes: roof, electrical, plumbing, foundation, and heating and cooling.</p>'
            f"<p>A charming front porch doesn't tell you whether the layout works for how you live now. Compare the floor plan, storage, parking, and outdoor space with your daily life. I've touched {e(S['properties_touched'])} properties through my own portfolio and flipping, so we can list what you'd change and how big each project is before you write an offer.</p>",
            flip_pair('flip-03-indianapolis-interior', FLIP_INLINE_SIZES),
            prose=True,
        ),
        guide_section('Selling an older home on the north side?',
            '<p>Older homes can sell beautifully, but buyers notice deferred maintenance fast. You have three common paths: fix it up and list, sell it as it sits, or keep it and rent it.</p>'
            '<ol>'
            '<li><p>Walk the house and identify what buyers will flag.</p></li>'
            "<li><p>Price the repairs that matter against what they'd add to your sale.</p></li>"
            '<li><p>Compare selling now, selling after updates, and renting, with numbers I review myself.</p></li>'
            '</ol>'
            + SELLER_ACTIONS,
            prose=True,
        ),
        guide_section('Before you commit',
            '<p><strong>Walk the trail and drive the routes.</strong> If trail access matters, walk from the home to the nearest entrance, then drive your commute at your normal hours.</p>'
            '<p><strong>Confirm the school district for the address.</strong> North side addresses can fall in different districts, including Indianapolis Public Schools and the Metropolitan School District of Washington Township. Look up the specific address.</p>'
            '<p>Addresses around Geist can also fall in different districts. Confirm enrollment for the specific property with the school district.</p>'
            '<div class="guide-item"><p class="source">Sources:<span class="source-list"><a href="https://www.myips.org/">Indianapolis Public Schools</a><a href="https://www.msdwt.k12.in.us/">MSD of Washington Township</a></span></p></div>',
            prose=True,
        ),
        guide_section('North Indianapolis questions, answered',
            '<h3>Do you work in Meridian-Kessler, Broad Ripple, and Nora?</h3>'
            '<p>Yes. I help buyers and sellers across the north side of Indianapolis, along with Carmel, Westfield, Fishers, Noblesville, and Zionsville.</p>',
            '<h3>How does your renovation experience help me as a buyer?</h3>'
            "<p>Because I can help you tell cosmetic projects from expensive ones, and plan for the house you'll actually live with.</p>",
            '<h3>Can I sell my older home as is?</h3>'
            "<p>Sometimes that's the right call. We'll compare selling as is, making updates first, and renting, so you can decide with the full picture.</p>",
            '<h3>Which neighborhood is right for me?</h3>'
            "<p>That depends on your routine. Tell me how you want your week to look, and we'll narrow it down together.</p>",
            '<h3>Do you work around Geist?</h3>'
            '<p>Yes. I help buyers and sellers around Geist, on both the Indianapolis and Fishers sides.</p>',
        ),
        art=NORTH_JUMP_LINKS,
    )

    area_page(
        'noblesville',
        'Noblesville, Indiana Real Estate Agent: Downtown Square and Newer Homes | Nick Giulioni',
        'Buying or selling in Noblesville, Indiana? Compare the courthouse square, older streets near downtown, and newer neighborhoods with Nick Giulioni, an agent and investor.',
        'Area guide · Hamilton County, Indiana',
        'Noblesville, Indiana real estate, from the courthouse square outward',
        "Noblesville gives you a real choice: older streets close to the historic square, or newer neighborhoods farther out. I'm Nick, a Carmel-based Indiana real estate broker with T&H Realty Services. As an investor, I've bought and renovated homes of every age, and I'll help you weigh what each option really costs to own and live in.",
        'Comparing Noblesville with nearby areas?',
        guide_section('Downtown or farther out?',
            '<p>Downtown Noblesville centers on the historic Hamilton County Courthouse Square, with shops and restaurants close together. If that walkable core is part of your week, focus on streets near it. If you want more room or a newer house, compare neighborhoods farther out and drive the trip back into town.</p>'
            '<p class="source">Source:<span class="source-list"><a href="https://www.hamiltoncounty.in.gov/1500/">Hamilton County, downtown Noblesville</a></span></p>',
        ),
        guide_section('Test the drives that matter',
            "<p>Noblesville sits north of Fishers, so the drive to work and errands can shape your search. Try your routes at the hours you'd normally travel, including any regular trips south, before you narrow the list.</p>",
        ),
        guide_section('Time along the White River',
            "<p>The White River runs through Noblesville near downtown. If time outside near the river matters to you, visit the parks and paths you'd use and check how a particular home connects to them.</p>",
        ),
        guide_section('Older streets near downtown',
            f"<p>Homes near the center of town are often older. Ask about the roof, wiring, plumbing, and foundation, and plan an inspection that looks past the finishes. I've touched {e(S['properties_touched'])} properties through my own portfolio and flipping, and I'll help you weigh which projects you'd take on and which should change your offer.</p>",
        ),
        guide_section('Newer neighborhoods and new builds',
            "<p>For a newer home or a new build, compare the lot, what's included, and the work that remains. Get the full cost in writing, so a lower starting price doesn't hide a bigger total.</p>",
        ),
        guide_section('Selling a home in Noblesville?',
            '<p>Whether your house is a century old near the square or a few years old in a newer neighborhood, the prep plan is different.</p>'
            '<ol>'
            '<li><p>Walk the house and list what buyers will notice first.</p></li>'
            '<li><p>For an older home, focus on systems and visible upkeep. For a newer home, focus on presentation and small fixes.</p></li>'
            "<li><p>If you're weighing whether to keep it as a rental, let's compare sell versus rent before you decide.</p></li>"
            '</ol>'
            + SELLER_ACTIONS,
            prose=True,
        ),
        guide_section('Before you commit',
            '<p><strong>Confirm the school district.</strong> Check the boundary and enrollment details for the address with Noblesville Schools, and with the neighboring district if the address is near a boundary.</p>'
            '<p class="source">Source:<span class="source-list"><a href="https://www.noblesvilleschools.org/">Noblesville Schools</a></span></p>',
        ),
        guide_section('Noblesville questions, answered',
            '<h3>Do you help buyers and sellers in Noblesville?</h3>'
            '<p>Yes. Noblesville is one of the areas I serve, along with Carmel, Westfield, Fishers, North Indianapolis, and Zionsville.</p>',
            '<h3>Should I buy an older home near downtown or a newer one farther out?</h3>'
            "<p>It depends on how you want to live and how much work you want to take on. We'll compare condition, layout, and the drive.</p>",
            '<h3>Can you help me decide whether to sell or rent my Noblesville home?</h3>'
            "<p>Yes. Send the address, and I'll personally review a sell-versus-rent comparison before it comes back to you. It's not an appraisal.</p>",
        ),
    )

    area_page(
        'zionsville',
        'Zionsville, Indiana Real Estate Agent: The Village and Beyond | Nick Giulioni',
        'Buying or selling in Zionsville, Indiana? Explore the Village and brick Main Street, nearby trails, and homes of every age with Nick Giulioni, an agent and investor.',
        'Area guide · Boone County, Indiana',
        'Zionsville, Indiana real estate, starting in the Village',
        "Zionsville's Village, with its brick Main Street, is where most people start. The homes around it range from older houses near town to newer builds farther out. I'm Nick, a Carmel-based Indiana real estate broker with T&H Realty Services, and my investor background means I look closely at condition, layout, and what a home will need over time.",
        'Comparing Zionsville with nearby areas?',
        guide_section('The Village and Main Street',
            '<p>The Town of Zionsville highlights walking downtown, Lincoln Park, and events on Brick Main Street. If walking into the Village matters to you, check the actual route from each home, including crossings and the trip back.</p>'
            '<p class="source">Source:<span class="source-list"><a href="https://www.zionsville-in.gov/">Town of Zionsville</a></span></p>',
        ),
        guide_section('Make the drive part of the search',
            '<p>Zionsville sits west of Carmel, northwest of Indianapolis. Drive from a possible address to work and your regular errands at the times you usually go, and keep those trips in the comparison.</p>',
        ),
        guide_section('Parks, trails, and time outside',
            "<p>The town lists its parks and trails on its own site. Pick the park or trail you'd actually use, like Lincoln Park, and see how a particular home connects to it.</p>"
            '<p class="source">Source:<span class="source-list"><a href="https://www.zionsville-in.gov/">Town of Zionsville</a></span></p>',
        ),
        guide_section('Established homes',
            f"<p>For an older home, ask about the roof, mechanical systems, and any additions, and plan an inspection that looks behind the finishes. I've touched {e(S['properties_touched'])} properties through my own portfolio and flipping, and I'll help you separate cosmetic updates from work that needs a contractor's estimate.</p>",
        ),
        guide_section('Lots, layouts, and new construction',
            "<p>Lot sizes and layouts vary around Zionsville. Compare the spaces you'd use every day. For a new build, get the base plan, options, and remaining work in writing before you compare totals.</p>",
        ),
        guide_section('Selling a home in Zionsville?',
            "<p>Before you list, let's look at your home the way a careful buyer will.</p>"
            '<ol>'
            '<li><p>Walk through together and note what stands out, good and bad.</p></li>'
            "<li><p>Decide which fixes are worth doing and which aren't worth the time.</p></li>"
            '<li><p>If keeping it as a rental is an option, compare sell versus rent with numbers I review myself.</p></li>'
            '</ol>'
            + SELLER_ACTIONS,
            prose=True,
        ),
        guide_section('Before you commit',
            '<p><strong>Confirm the school district.</strong> Verify the boundary and enrollment details for the address with Zionsville Community Schools before you decide.</p>'
            '<p class="source">Source:<span class="source-list"><a href="https://www.zcs.k12.in.us/">Zionsville Community Schools</a></span></p>',
        ),
        guide_section('Zionsville questions, answered',
            '<h3>Do you work with buyers and sellers in Zionsville?</h3>'
            '<p>Yes. Zionsville is one of the areas I serve, along with Carmel, Westfield, Fishers, North Indianapolis, and Noblesville.</p>',
            '<h3>Can you help me compare an older home with a new build?</h3>'
            "<p>Yes. We'll look at condition, layout, lot, and the full cost of each, including work after closing.</p>",
            '<h3>Do you help Zionsville sellers?</h3>'
            "<p>Yes. I'll help you decide what to fix before listing, how to think about pricing, and whether selling or renting fits your plans.</p>",
        ),
    )

    page('/about/', 'About Nick Giulioni | Indiana real estate broker, T&H Realty Services',
         'Meet Nick Giulioni, a Carmel-based Indiana broker with investing and renovation experience serving buyers and sellers.',
         'An agent with an investor’s eye',
         section('Sales', 'I grew up in Los Angeles and studied business at USC Marshall. I spent about ten years in e-commerce sales, including leadership roles at Razer, Corsair, and Meta Reality Labs. That taught me to listen first, know the numbers, and follow through.')
         +section('Investing', 'In 2017 I started buying Indianapolis rentals, at first from out of state. My experience includes '+STAT+' through my own portfolio and flips. I moved to the Indy area in 2020, lived in Fishers, and now live in Carmel.')
         +section('Renovation', 'Years running renovation and new-build work taught me how a project really goes, from what a repair costs in time and money to what buyers notice and what can wait. Those are things listing photos rarely show.')
         +section('Working with me now', "I'm newly licensed as a broker and I bring experience buying, renovating, renting, and selling homes myself. "
                  +POD+' <a href="/podcast/">Podcast and earlier media</a>.')
         +about_photos()
         +gallery(S['work_gallery'], 'Properties I’ve worked on')
         +section('My brokerage', 'I am affiliated with T&amp;H Realty Services.')
         +section('Careful numbers','I build and use Central Indiana market data through <a href="https://ballpark.build">Ballpark</a> to support careful numbers and better questions about a property. Estimates are a starting point for a conversation, not an appraisal.')
         +cta(), card='about', kicker='About · Carmel, Indiana',
         deck="I'm Nick Giulioni, an Indiana real estate broker with T&amp;H Realty Services. I help buyers and sellers in Carmel, Westfield, Fishers, North Indianapolis, Noblesville, and Zionsville, especially when a house needs work or an owner is deciding whether to sell or keep it.",
         art=arts_district_portrait(), variant='portrait')
    CONTACT_CARD=('<aside class="contact-aside" aria-label="Contact Nick directly"><div class="contact-id">'+picture('(max-width: 900px) 56px, 88px','portrait contact-portrait')+'<div><p class="contact-aside__name">Nick Giulioni</p><p class="contact-aside__role">Indiana real estate broker, <span class="nowrap">T&amp;H Realty Services</span></p></div></div><div class="contact-line"><a class="contact-call" href="'+S['phone_tel']+'">Call '+S['phone_display']+'</a><a class="contact-email" href="mailto:'+S['email']+'"><span class="contact-email__label">Email</span><span class="contact-email__addr">'+S['email']+'</span></a></div><p class="contact-aside__note">I respond personally, <span class="nowrap">usually the same day.</span></p></aside>')
    page('/contact/', 'Request a consult | Nick Giulioni', 'Request a buyer, seller or sell-versus-rent consult with Nick Giulioni in Central Indiana.', 'Request a consult', '<section class="contact-layout"><div class="contact-form-card">'+form('contact')+'</div></section>', kicker='Buyer, seller or sell-versus-rent', deck='Tell me what you are considering. We can work out the next step together.', actions=booking_link('intro'), art=CONTACT_CARD, variant='contact')
    page('/contact/thanks/', 'Thank you | Nick Giulioni', 'Your consult request has been received.', 'Thanks. I will reply personally, usually the same day.', '<section class="plain"><p><a href="/">Back home</a></p><p>'+AREA_TEL+'</p></section>',noindex=True,variant='band')
    page('/contact/error/', 'Request not sent | Nick Giulioni', 'Contact Nick directly if your consult request could not be sent.', 'That did not go through', '<section class="plain"><p>Please email <a href="mailto:'+S['email']+'">'+S['email']+'</a> or call <a href="'+S['phone_tel']+'">'+S['phone_display']+'</a>.</p><p><a href="/">Back home</a></p></section>',noindex=True,variant='band')
    page('/privacy/', 'Privacy | Nick Giulioni', 'How Nick Giulioni uses and protects information submitted through the consult form.', 'Privacy', section('Your request','Effective December 31, 2026. The form collects your name, email, phone, city or address, intent, message, and consent, along with the page source and receipt time. I use this information to reply to your consult request. The email notification is the stored record for now.')+section('Contact and consent','Your consent covers calls, emails, and texts from Nick about your request. Message and data rates may apply. Reply STOP to opt out of texts. Consent is only for responding to this request; it does not enroll you in a campaign. You can also contact me directly by email or at '+TEL+'.')+section('Processing and deletion','Vercel provides hosting for the site and processes submissions. Resend processes the email notification, and the Quo text service processes the text notification. Your data is not sold or shared for marketing. To request deletion, email <a href="mailto:'+S['email']+'">'+S['email']+'</a>.')+section('Website analytics.', "This site uses Google Analytics cookies to understand how visitors use the site, such as which pages they visit and whether they request a consult, call, or text. Google Analytics does not receive the information you enter in my forms. You can opt out with <a href=\"https://tools.google.com/dlpage/gaoptout\">Google's Analytics Opt-out Browser Add-on</a>."),kicker='Privacy policy',variant='band')
    page('/podcast/', 'Podcast and earlier media | Nick Giulioni', 'The Indy Real Estate Investing Podcast and earlier real estate conversations with Nick Giulioni.', 'Podcast', '<section class="media-section"><h2>Earlier media</h2><div class="media-entries">'+media_entries()+'</div></section>'+cta(),card='podcast',kicker='On the mic',deck=POD,actions='<a class="btn btn-secondary" href="https://indyreiwiththrealty.podbean.com/">Listen to the show</a>',variant='band')
    page('/404.html', 'Page not found | Nick Giulioni', 'Find your way back to Nick Giulioni’s Central Indiana real estate site.', 'This page has moved', '<section class="plain"><p>Try <a href="/">home</a>, <a href="/sell/">selling</a>, <a href="/buy/">buying</a>, or <a href="/contact/">request a consult</a>.</p><p>'+AREA_TEL+'</p></section>',noindex=True,variant='band')

if __name__=='__main__':
    build()
