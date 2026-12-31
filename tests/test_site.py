"""Static site contracts, shared copy, accessibility structure and asset hygiene."""
import json
import re
import struct
import unittest
from html import escape, unescape
from html.parser import HTMLParser
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
AREA_SLUGS = ['carmel', 'westfield', 'fishers', 'north-indianapolis', 'noblesville', 'zionsville']
PATHS = ['/', '/sell/', '/buy/', '/areas/'] + ['/areas/'+s+'/' for s in AREA_SLUGS] + ['/about/', '/contact/', '/podcast/', '/privacy/']
EXTRA = ['/contact/thanks/', '/contact/error/', '/404.html']

def file_for(url):
    return ROOT / ('404.html' if url == '/404.html' else url.lstrip('/') + 'index.html')

class Markup(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.tags = []
        self.feed(text)
    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))
    def attrs(self, tag): return [a for t,a in self.tags if t == tag]

class SiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {u: file_for(u).read_text() for u in PATHS + EXTRA}
        cls.site = json.loads((ROOT/'site.json').read_text())
        cls.config = json.loads((ROOT/'vercel.json').read_text())

    def test_pages_and_head(self):
        titles, descriptions = [], []
        for url, text in self.pages.items():
            with self.subTest(url=url):
                m = Markup(text)
                self.assertEqual(len(m.attrs('h1')), 1)
                title = re.search(r'<title>(.*?)</title>',text).group(1)
                titles.append(title)
                metas = {a.get('name',a.get('property')): a.get('content') for a in m.attrs('meta')}
                descriptions.append(metas['description'])
                for tag in ['og:title','og:description','og:url','og:image','twitter:card','twitter:title','twitter:description','twitter:image']: self.assertTrue(metas.get(tag))
                self.assertTrue(metas['og:image'].startswith('https://giulioni.com/assets/'))
                canonicals=[a for a in m.attrs('link') if a.get('rel')=='canonical']
                self.assertEqual(canonicals,[] if url in EXTRA else [{'rel':'canonical','href':'https://giulioni.com'+url}])
                self.assertIn('viewport-fit=cover',metas['viewport'])
                self.assertEqual(len([a for a in m.attrs('link') if a.get('as')=='font']),2)
                if url in EXTRA: self.assertEqual(metas['robots'],'noindex')
        self.assertEqual(len(titles),len(set(titles)))
        self.assertEqual(len(descriptions),len(set(descriptions)))

    def test_rendered_pages_do_not_use_old_properties_count(self):
        paths = sorted(ROOT.rglob('*.html'))
        stale = [str(path.relative_to(ROOT)) for path in paths
                 if '300+' in unescape(path.read_text())]
        self.assertEqual(stale, [], 'Old properties count in rendered HTML')

    def test_rendered_pages_do_not_ship_pending_case_study_copy(self):
        pending = [url for url, text in self.pages.items()
                   if '[CASE STUDY COPY PENDING NICK]' in unescape(text)]
        self.assertEqual(pending, [], 'Replace the pending case study caption in site.json and regenerate the HTML.')

    def test_shared_footer_contact_and_copy(self):
        footers = []
        for url,text in self.pages.items():
            with self.subTest(url=url):
                m=Markup(text)
                header = re.search(r'<header class="site-header">.*?</header>',text,re.S).group()
                footer = re.search(r'<footer class="site-footer">.*?</footer>',text,re.S).group()
                phone_label = ''
                if url.startswith('/areas/') and url != '/areas/':
                    phone_label = f' aria-label="Call or text {self.site["phone_display"]}"'
                phone_link = f'href="{self.site["phone_tel"]}"{phone_label}>{self.site["phone_display"]}</a>'
                self.assertEqual(header.count('<a class="header-phone" '+phone_link), 1)
                self.assertEqual(footer.count('<a '+phone_link), 1)
                footers.append(footer.replace(phone_label, '') if phone_label else footer)
                self.assertLess(text.index('</main>'),text.index('<footer'))
                self.assertIn(f'href="{self.site["phone_tel"]}"', text[text.index('<main'):text.index('</main>')])
                self.assertIn('class="disclosure"',text)
                self.assertIn('760 E. 52nd St',text)
                self.assertIn('317-255-7767',text)
                self.assertIn('T&amp;H Realty Services',text)
                self.assertNotIn('317-255-7767', text[:text.index('<footer')])
                place = re.search(r'class="site-name__place">(.*?)</span></span>', text).group(1)
                self.assertEqual(re.sub('<[^>]*>', '', place),
                                 'Carmel · Westfield · Fishers · North Indianapolis')
                self.assertIn({'src':'/assets/equal-housing.svg','width':'28','height':'28','alt':'Equal Housing Opportunity'},m.attrs('img'))
                self.assertEqual({a['href'] for a in m.attrs('a') if a.get('href','').startswith('tel:')},{self.site['phone_tel']})
                self.assertIn('mailto:'+self.site['email'],text)
                stats = re.findall(r'class="stat-properties">(.*?)</span>',text)
                for value in stats: self.assertEqual(value,self.site['properties_touched']+' properties touched')
                for number in re.findall(r'\b\d+\+ properties touched',text): self.assertEqual(number,self.site['properties_touched']+' properties touched')
                plain = re.sub('<[^>]*>',' ',text)
                plain = plain.replace(self.site['podcast_line'].replace('&','&amp;'),'')
                self.assertNotRegex(plain,r'(?i)\bhosts?\b')
                self.assertNotIn('®',text)
        self.assertEqual(len(set(footers)),1)

    def test_forms(self):
        total=0
        for url,text in self.pages.items():
            for form in re.findall(r'<form\b.*?</form>',text,re.S):
                total+=1
                m=Markup(form)
                self.assertEqual(m.attrs('form')[0]['method'],'post')
                self.assertEqual(m.attrs('form')[0]['action'],'/api/consult')
                fields={a.get('name'):a for tag,a in m.tags if tag in ['input','textarea']}
                for field in ['name','consent']: self.assertIn('required',fields[field])
                for field in ['email','phone']:
                    self.assertNotIn('required',fields[field])
                    self.assertEqual(fields[field]['aria-describedby'], fields['source']['value']+'-contact-help')
                self.assertNotIn('checked',fields['consent'])
                self.assertEqual(fields['company_website']['tabindex'],'-1')
                self.assertEqual(fields['company_website']['autocomplete'],'off')
                self.assertIn('href="/privacy/"',form)
                if url != '/contact/':
                    self.assertIn('required',fields['location'])
                    self.assertEqual(fields['intent']['value'],'Sell or rent review')
        self.assertEqual(total,3)
        for url in ['/','/sell/']:
            slot=re.search(r'<section id="sell-or-rent".*?</section>',self.pages[url],re.S).group()
            self.assertIn('class="sell-or-rent__embed"><form',slot)

    def test_scoped_links(self):
        for url,text in self.pages.items():
            self.assertEqual(text.count('class="mgmt-referral"'),int(url=='/sell/'))
            self.assertEqual(text.count('https://threaltyinc.com/'),int(url=='/sell/'))
            ballpark_links = [a['href'] for a in Markup(text).attrs('a')
                              if a.get('href', '').startswith('https://ballpark.build')]
            if url in ['/', '/sell/']:
                self.assertEqual(ballpark_links, ['https://ballpark.build/giulioni'], url)
                slot = re.search(r'<section id="sell-or-rent".*?</section>', text, re.S).group()
                self.assertIn(
                    '<p class="sell-or-rent__caveat">This is not an instant appraisal.</p>'
                    '<div class="sell-or-rent__note"><a class="btn owner-calculator" '
                    'href="https://ballpark.build/giulioni">Compare selling and renting</a>'
                    '<p>Run your own numbers on Ballpark. No email needed unless you ask me to follow up.</p></div>',
                    slot,
                )
            else:
                self.assertEqual(ballpark_links, ['https://ballpark.build'] if url == '/about/' else [], url)
            bookings = [a for a in Markup(text).attrs('a') if a.get('href', '').startswith('https://cal.com/')]
            expected = {self.site['booking']['intro']['url']}
            if url in ['/', '/sell/']:
                expected.add(self.site['booking']['sell_or_rent']['url'])
            self.assertEqual({a['href'] for a in bookings}, expected, url)
            for link in bookings:
                self.assertEqual(link.get('target'), '_blank')
                self.assertEqual(link.get('rel'), 'noopener')
        appearances = self.site['podcast_appearances']
        podcast = self.pages['/podcast/']
        self.assertEqual(len(Markup(podcast).attrs('article')), 12)
        for item in appearances:
            self.assertIn('href="'+escape(item['url'], quote=True)+'"', podcast)
            self.assertIn(escape(item['title']), podcast)
        self.assertEqual(podcast.count('Indy REI with T&amp;H Realty (guest)'), 3)
        self.assertIn('Finding Deals In Today', podcast)
        self.assertIn('Simple Quarters, Ep 187', podcast)

    def test_removed_paths_and_redirects(self):
        paths=['career','work','media','docs','assets/nick-giulioni-resume.pdf','tools/regen_resume_pdf.sh','assets/og-career.png','assets/og-work.png','assets/og-media.png']
        for path in paths: self.assertFalse((ROOT/path).exists(),path)
        redirects={r['source']:r for r in self.config['redirects']}
        for old,new in [('career','about'),('work','about'),('media','podcast')]:
            for suffix in ['','/']:
                self.assertEqual(redirects['/'+old+suffix]['destination'],'/'+new+'/')
                self.assertTrue(redirects['/'+old+suffix]['permanent'])
        self.assertEqual(redirects['/assets/nick-giulioni-resume.pdf']['destination'],'/about/')
        self.assertEqual(redirects['/(.*)']['has'][0]['value'],'www.giulioni.com')
        self.assertTrue(self.config['trailingSlash'])

    def test_markup_and_references(self):
        for url,text in self.pages.items():
            with self.subTest(url=url):
                m=Markup(text)
                ids=[a['id'] for _,a in m.tags if 'id' in a]
                self.assertEqual(len(ids),len(set(ids)))
                self.assertFalse(m.attrs('iframe'))
                schema = [{'type': 'application/ld+json'}] if url in ('/', '/about/') else []
                consult = [{'src': '/assets/consult-form.js', 'defer': None}] if m.attrs('form') else []
                self.assertEqual(m.attrs('script'), [{'defer': None, 'src': '/assets/analytics.js'}] + schema + consult)
                for tag,a in m.tags:
                    self.assertFalse(any(k.startswith('on') or k=='style' for k in a))
                    for key in ['href','src']:
                        value=a.get(key,'')
                        if value.startswith('/') and not value.startswith('/api/'):
                            path=value.split('#')[0]
                            target=file_for(path) if path.endswith('/') else ROOT/path.lstrip('/')
                            self.assertTrue(target.exists(),value)
                    for label in ['for']:
                        if label in a: self.assertIn(a[label],ids)
                for a in m.attrs('img'):
                    for key in ['width','height','alt']: self.assertTrue(a.get(key))
        for url in ['/','/about/']:
            blocks=re.findall(r'<script type="application/ld\+json">(.*?)</script>',self.pages[url])
            self.assertEqual(len(blocks),1)
            schema=json.loads(blocks[0]); self.assertEqual(schema['@type'],'RealEstateAgent')
            self.assertEqual([a['name'] for a in schema['areaServed']][:3],['Carmel, Indiana','Westfield, Indiana','Fishers, Indiana'])
        self.assertIn('fetchpriority="high"',self.pages['/'])
        self.assertIn('<picture>',self.pages['/'])

    def test_analytics_uses_the_automatic_page_view(self):
        analytics = (ROOT/'assets'/'analytics.js').read_text()
        self.assertNotRegex(analytics, r"""gtag\(\s*['"]event['"]\s*,\s*['"]page_view['"]""")
        self.assertRegex(analytics, r"""gtag\(\s*['"]config['"]\s*,\s*GA4_MEASUREMENT_ID\s*\)""")

    def test_headers_and_deploy_exclusions(self):
        headers={h['key']:h['value'] for h in self.config['headers'][0]['headers']}
        self.assertEqual(headers['Content-Security-Policy'],
                         "default-src 'self'; script-src 'self' https://*.googletagmanager.com; "
                         "img-src 'self' https://*.google-analytics.com https://*.googletagmanager.com; "
                         "connect-src 'self' https://*.google-analytics.com https://*.analytics.google.com https://*.googletagmanager.com; "
                         "style-src 'self'; font-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'; "
                         "frame-src 'none'; object-src 'none'; upgrade-insecure-requests")
        for key in ['X-Content-Type-Options','Referrer-Policy','Permissions-Policy']: self.assertTrue(headers[key])
        self.assertNotIn('git',self.config)
        for path in ['/contact/thanks/','/contact/error/','/api/(.*)']:
            self.assertIn({'source':path,'headers':[{'key':'X-Robots-Tag','value':'noindex'}]},self.config['headers'])
        excluded=(ROOT/'.vercelignore').read_text().splitlines()
        for value in ['/tests','/tools','/docs','/.git','/.vercel','/site.json']: self.assertIn(value,excluded)
        self.assertNotIn('/api',excluded)

    def test_sitemap_robots_css_fonts(self):
        tree=ET.parse(ROOT/'sitemap.xml')
        self.assertEqual({e.text for e in tree.iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')},{'https://giulioni.com'+u for u in PATHS})
        self.assertIn('Disallow: /api/',(ROOT/'robots.txt').read_text())
        css=(ROOT/'styles.css').read_text()
        self.assertIn(':focus-visible',css)
        self.assertIn('min-height:44px',css)
        for font in re.findall(r'url\("(/assets/fonts/[^\"]+)"\)',css): self.assertTrue((ROOT/font.lstrip('/')).exists())

    def test_area_paragraphs_are_distinct(self):
        seen=set()
        for city in AREA_SLUGS:
            text=self.pages['/areas/'+city+'/']
            sections = re.findall(r'<section class="guide-group">.*?</section>', text, re.S)
            paragraphs = re.findall(r'<p>(.*?)</p>', ''.join(sections[:-3]))
            self.assertGreaterEqual(len(paragraphs), 4)
            for paragraph in paragraphs:
                self.assertNotIn(paragraph,seen)
                seen.add(paragraph)

    def test_area_page_copy_and_actions(self):
        for slug in AREA_SLUGS:
            with self.subTest(area=slug):
                url = f'/areas/{slug}/'
                text = self.pages[url]
                m = Markup(text)
                h1 = re.search(r'<h1[^>]*>(.*?)</h1>', text).group(1)
                self.assertIn('real estate', h1)
                self.assertNotRegex(unescape(text), r'(?i)realtor|®|—')
                self.assertIn(self.site['properties_touched'] + ' properties', text)
                self.assertEqual(set(re.findall(r'(?:\(\d{3}\) \d{3}-\d{4}|\b\d{3}-\d{3}-\d{4}\b)', text)),
                                 {'(463) 223-9952', '317-255-7767'})
                phone_links = re.findall(r'<a ([^>]*href="tel:[^>]+)>(.*?)</a>', text)
                self.assertEqual(len(phone_links), 4)
                for attrs, label in phone_links:
                    self.assertIn('href="tel:+14632239952"', attrs)
                    self.assertIn('Call or text (463) 223-9952', attrs + label)

                groups = re.findall(r'<section class="guide-group">.*?</section>', text, re.S)
                seller, school, faq = groups[-3:]
                self.assertRegex(seller, r'<h2>Selling [^<]+\?</h2>')
                self.assertEqual(seller.count('<li>'), 3)
                self.assertIn('href="/contact/">Request a seller consult', seller)
                self.assertIn('href="/sell/#sell-or-rent">Ask about sell or rent', seller)
                self.assertIn('<h2>Before you commit</h2>', school)
                self.assertIn('class="source"', school)
                self.assertIn('questions, answered</h2>', faq)
                faq_counts = (5,) if slug == 'north-indianapolis' else (3, 4)
                self.assertIn(faq.count('<h3>'), faq_counts)
                nearby = re.search(r'<section class="guide-cta">.*?</section>', text, re.S).group()
                self.assertEqual({a['href'] for a in Markup(nearby).attrs('a')},
                                 {'/areas/'} | {f'/areas/{s}/' for s in AREA_SLUGS if s != slug})

                metas = {a.get('name', a.get('property')): a.get('content') for a in m.attrs('meta')}
                title = unescape(re.search(r'<title>(.*?)</title>', text).group(1))
                for platform in ('og', 'twitter'):
                    self.assertEqual(metas[f'{platform}:title'], title)
                    self.assertEqual(metas[f'{platform}:description'], metas['description'])
                    self.assertEqual(metas[f'{platform}:image'], 'https://giulioni.com/assets/og-areas.png')

    def test_sell_or_rent_steps_wrap_their_text(self):
        # Each step is a two-column grid (counter + text); a bare inline element would become its own grid cell.
        for url in ['/','/sell/']:
            steps=re.search(r'<ol class="steps">(.*?)</ol>',self.pages[url],re.S).group(1)
            items=re.findall(r'<li>(.*?)</li>',steps)
            self.assertEqual(len(items),3)
            for item in items: self.assertRegex(item,r'^<span>.*</span>$')

    def test_area_guides_keep_primary_towns_first(self):
        def order(fragment):
            found=re.findall(r'href="/areas/([a-z-]+)/"',fragment)
            seen=[]
            for slug in found:
                if slug not in seen: seen.append(slug)
            return seen
        for url,text in self.pages.items():
            with self.subTest(url=url):
                footer=re.search(r'<nav class="footer-areas".*?</nav>',text,re.S).group()
                self.assertEqual(order(footer),AREA_SLUGS)
                menu=re.search(r'<div class="nav-menu">.*?</div>',text,re.S).group()
                self.assertEqual(order(menu),AREA_SLUGS)
        for url in ('/', '/areas/'):
            featured = re.findall(r'<article class="town">(.*?)</article>', self.pages[url])
            self.assertEqual([order(row) for row in featured], [[slug] for slug in AREA_SLUGS[:4]])
            more = re.search(r'<div class="more-towns">.*?</ul>', self.pages[url], re.S).group()
            self.assertEqual(order(more), AREA_SLUGS[4:])
        self.assertNotIn('Coming later',self.pages['/areas/'])
        for slug in AREA_SLUGS:
            text=self.pages['/areas/'+slug+'/']
            self.assertEqual(order(re.search(r'<nav class="area-switch".*?</nav>',text,re.S).group()),AREA_SLUGS)
            self.assertIn('<title>',text)

    def test_photo_slots_collapse_and_render(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location('render_site',ROOT/'tools/render_site.py')
        rs=importlib.util.module_from_spec(spec); spec.loader.exec_module(rs)
        self.assertEqual(set(self.site['area_photos']),set(AREA_SLUGS))
        if not self.site.get('hero_photo'): self.assertIn('/assets/portrait-nick-',re.search(r'<section class="home-hero">.*?</section>',self.pages['/'],re.S).group())
        if not self.site.get('about_photos'): self.assertNotIn('about-photos',self.pages['/about/'])
        for slug in AREA_SLUGS:
            if not self.site['area_photos'][slug]: self.assertNotIn('town-photo',self.pages['/areas/'+slug+'/'])
        sample={'id':'flip-01-indianapolis-kitchen-after','alt':'Sample alt','caption':'Sample caption','credit':'Sample Credit','license':'CC BY 4.0','license_url':'https://creativecommons.org/licenses/by/4.0/','source_url':'https://example.org/photo'}
        html=rs.photo('work',sample,'100vw','town-photo__figure')
        for needle in ['type="image/avif"','type="image/webp"','.jpg 1200w','alt="Sample alt"','Sample caption','Photo: <a href="https://example.org/photo">Sample Credit</a>','CC BY 4.0</a>','loading="lazy"']:
            self.assertIn(needle,html)
        rs.NICK_DIR=rs.AREA_DIR='work'
        self.assertIn('fetchpriority="high"',rs.photo('work',sample,'100vw','x',priority=True))
        rs.S=dict(rs.S,area_photos={'carmel':sample},about_photos=[sample,sample,sample],hero_photo=dict(sample,alt='Hero alt'))
        self.assertIn('class="town-photo"',rs.area_photo('carmel'))
        self.assertEqual(rs.area_photo('westfield'),'')
        with self.assertRaises(ValueError): rs.S=dict(rs.S,area_photos={'carmel':dict(sample,credit='')}); rs.area_photo('carmel')
        self.assertEqual(rs.about_photos().count('<figure'),3)
        self.assertIn('about-photo--wide',rs.about_photos())
        self.assertIn('alt="Hero alt"',rs.hero_figure())
        rs.S=dict(rs.S,about_photos=[sample,dict(sample,fit='contain'),dict(sample,fit='cover')])
        figures=re.findall(r'<figure class="([^"]+)">.*?</figure>',rs.about_photos())
        self.assertEqual(figures,['about-photo','about-photo about-photo--contain','about-photo about-photo--wide'])
        with self.assertRaises(ValueError): rs.S=dict(rs.S,about_photos=[dict(sample,fit='crop')]); rs.about_photos()
        half=rs.about_sizes(3,0); wide=rs.about_sizes(3,2); solo=rs.about_sizes(1,0)
        self.assertTrue(half.startswith(f'(max-width: {rs.ABOUT_STACK}px) {rs.PAGE_WIDTH}, '))
        self.assertEqual(rs.about_sizes(2,1),half)
        self.assertNotEqual(wide,half); self.assertNotEqual(solo,half)
        with self.assertRaises(FileNotFoundError): rs.photo('work',{'id':'missing-file','alt':'x'},'100vw','x')

    def test_nick_photo_slots_preserve_family_frame(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location('render_site',ROOT/'tools/render_site.py')
        rs=importlib.util.module_from_spec(spec); spec.loader.exec_module(rs)
        expected={
            'hero-arts-district':{800:(533,800),1086:(724,1086)},
            'about-nick-diane-01':{800:(640,800),1200:(960,1200),1600:(1280,1600)},
            'about-family-01':{800:(640,800),1200:(960,1200),1600:(1280,1600)},
        }
        for id,dimensions in expected.items():
            for n,dim in dimensions.items():
                self.assertEqual(rs.jpeg_size(ROOT/f'assets/nick/{id}-{n}.jpg'),dim)
                for ext in ['avif','webp','jpg']:
                    self.assertTrue((ROOT/f'assets/nick/{id}-{n}.{ext}').is_file())
        about=self.pages['/about/']
        section=re.search(r'<section class="about-photos.*?</section>',about).group()
        self.assertEqual(section.count('<figure'),2)
        self.assertEqual([a['alt'] for a in Markup(section).attrs('img')],[p['alt'] for p in self.site['about_photos']])
        family_item=next(p for p in self.site['about_photos'] if p['id']=='about-family-01')
        self.assertEqual(family_item.get('fit'),'contain')
        family=re.search(r'<figure class="about-photo about-photo--contain">.*?</figure>',section).group()
        self.assertEqual(section.count('about-photo--contain'),1)
        self.assertIn('/assets/nick/about-family-01-1600.jpg 1280w',family)
        self.assertIn('width="1280" height="1600"',family)
        self.assertIn('Photo: Ashlyn Peters Photography',family)
        self.assertNotIn('hero-portrait',family)
        self.assertNotIn('style=',family)
        css=(ROOT/'styles.css').read_text()
        rule=re.search(r'\.about-photo--contain img\s*{([^}]+)}',css).group(1)
        self.assertNotIn('about-photo--family',css)
        stack=re.search(r'@media \(max-width: (\d+)px\) {\s*\.about-photos--2, \.about-photos--3 { grid-template-columns: minmax\(0, 1fr\); }',css)
        self.assertEqual(int(stack.group(1)),rs.ABOUT_STACK)
        self.assertIn('aspect-ratio: 4 / 5',rule)
        self.assertIn('object-fit: contain',rule)
        for selectors,decl in re.findall(r'([^{}]+){([^{}]*)}',css):
            if 'object-position' in decl:
                self.assertNotRegex(selectors,r'about-photo|(?:^|,)\s*(?:img|picture|figure)\b')

    def test_work_gallery_slot(self):
        items=self.site['work_gallery']
        self.assertEqual(len(items), 7)
        expected_pairs = {
            '/': 3, '/about/': 7, '/buy/': 1, '/sell/': 1,
            '/areas/north-indianapolis/': 1, '/areas/westfield/': 1,
        }
        for url,text in self.pages.items():
            with self.subTest(url=url):
                pairs = re.findall(r'<figure class="flip-pair">.*?</figure>', text)
                self.assertEqual(len(pairs), expected_pairs.get(url, 0))
                for pair in pairs:
                    self.assertEqual(re.findall(r'class="flip-label">(\w+)</p>', pair), ['Before', 'After'])
                    self.assertRegex(pair, r'<figcaption>(Indianapolis|Westfield) · [A-Za-z ]+</figcaption>')
                    self.assertEqual(len(Markup(pair).attrs('img')), 2)
        for pair_id, item in items.items():
            for state in ('before', 'after'):
                self.assertIn('alt="'+escape(item[state])+'"', self.pages['/about/'])
                for ext in ('avif', 'webp', 'jpg'):
                    self.assertTrue((ROOT/'assets/work'/f'{pair_id}-{state}-440.{ext}').is_file())

    def test_image_metadata_and_cards(self):
        for path in (ROOT/'assets').rglob('*'):
            if not path.is_file(): continue
            data=path.read_bytes()
            if path.suffix=='.png':
                offset=8
                while offset<len(data):
                    size=struct.unpack('>I',data[offset:offset+4])[0]; kind=data[offset+4:offset+8]
                    self.assertNotIn(kind,[b'eXIf',b'tEXt',b'zTXt',b'iTXt'],path.name)
                    offset+=12+size
            elif path.suffix=='.avif':
                self.assertNotIn(b'Exif',data,path.name)
                self.assertNotIn(b'<x:xmpmeta',data,path.name)
                for box in re.findall(rb'colr(....)',data): self.assertNotIn(box,[b'prof',b'rICC'],path.name)
            elif path.suffix=='.webp':
                for chunk in [b'EXIF',b'XMP ',b'ICCP']: self.assertNotIn(chunk,data,path.name)
            elif path.suffix in ['.jpg','.jpeg']:
                for marker in [b'Exif\x00\x00',b'http://ns.adobe.com/',b'ICC_PROFILE']: self.assertNotIn(marker,data,path.name)
        for card in ['home','sell','buy','areas','about','podcast']:
            data=(ROOT/f'assets/og-{card}.png').read_bytes()
            self.assertEqual(struct.unpack('>II',data[16:24]),(1200,630))

if __name__=='__main__': unittest.main()
