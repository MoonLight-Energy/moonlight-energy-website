#!/usr/bin/env python3
"""Build the ready-made page copies, sharing cards, company details and sitemap
for moonlightenergy.co.uk.

Run from the site folder after any change to index.html, blog/posts.json or
newsletters/newsletters.json:   python3 tools/build_pages.py

index.html is the master page. This script writes:
  about.html, blog.html, contact.html, blog/<slug>.html  (one per article and newsletter)
  sitemap.xml
and refreshes the search and sharing tags at the top of index.html.
A newsletter's sharing picture is img/share/<slug>.jpg; if it is missing, the
Moonlight Energy picture is used instead.
"""
import datetime, html, json, os, re

SITE = 'https://www.moonlightenergy.co.uk'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
esc = lambda s: html.escape(str(s), quote=True)
MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
          'September', 'October', 'November', 'December']

src = open('index.html', encoding='utf-8').read()
# Strip anything a previous run added, to get back to the master page.
src = re.sub(r'<!--seo-->.*?<!--/seo-->', '<!--seo--><!--/seo-->', src, flags=re.S)
src = src.replace(' class="show" data-ssr', '')
if '<!--seo-->' not in src:
    src = re.sub(r'<link rel="canonical" id="canon" href="[^"]*">', '<!--seo--><!--/seo-->', src, count=1)
assert '<!--seo--><!--/seo-->' in src, 'head marker missing'
HOME_DESC = re.search(r'<meta name="description" content="([^"]*)">', src).group(1)

ORG = {
    '@type': 'Organization', '@id': SITE + '/#org', 'name': 'Moonlight Energy Ltd',
    'alternateName': 'Moonlight Energy', 'url': SITE + '/', 'logo': SITE + '/img/moonlight-logo.png',
    'email': 'info@moonlightenergy.co.uk', 'telephone': '+44 7577 083 300', 'foundingDate': '2018',
    'address': {'@type': 'PostalAddress', 'streetAddress': '5705 Hampton Tower, 75 Marsh Wall',
                'addressLocality': 'London', 'postalCode': 'E14 9TT', 'addressCountry': 'GB'},
    'brand': {'@type': 'Brand', 'name': 'Swap It', 'url': 'https://www.myswapit.com/'},
    'description': HOME_DESC,
}
WEBSITE = {'@type': 'WebSite', '@id': SITE + '/#site', 'url': SITE + '/', 'name': 'Moonlight Energy',
           'publisher': {'@id': SITE + '/#org'}}


def head(path, title, desc, image, kind='website', article=None):
    url = SITE + path
    graph = [ORG, WEBSITE]
    if article:
        graph.append(article)
    ld = json.dumps({'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False).replace('</', '<\\/')
    return ('<!--seo-->\n'
            f'<link rel="canonical" id="canon" href="{esc(url)}">\n'
            '<meta property="og:site_name" content="Moonlight Energy">\n'
            f'<meta property="og:type" content="{kind}">\n'
            f'<meta property="og:title" content="{esc(title)}">\n'
            f'<meta property="og:description" content="{esc(desc)}">\n'
            f'<meta property="og:url" content="{esc(url)}">\n'
            f'<meta property="og:image" content="{SITE}/img/share/{image}">\n'
            '<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n'
            f'<meta property="og:image:alt" content="{esc(title)}">\n'
            '<meta property="og:locale" content="en_GB">\n'
            '<meta name="twitter:card" content="summary_large_image">\n'
            f'<meta name="twitter:title" content="{esc(title)}">\n'
            f'<meta name="twitter:description" content="{esc(desc)}">\n'
            f'<meta name="twitter:image" content="{SITE}/img/share/{image}">\n'
            f'<script type="application/ld+json">{ld}</script>\n'
            '<script defer src="/_vercel/insights/script.js"></script>\n'
            '<!--/seo-->')


def page(view, path, title, desc, image='moonlight.jpg', kind='website', article=None, body=None):
    s = src.replace('<!--seo--><!--/seo-->', head(path, title, desc, image, kind, article), 1)
    s = re.sub(r'<title>[^<]*</title>', f'<title>{esc(title)}</title>', s, count=1)
    s = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{esc(desc)}">', s, count=1)
    s = s.replace(f'<main data-view="{view}">', f'<main data-view="{view}" class="show" data-ssr>', 1)
    if body is not None:
        s = s.replace('<section class="pagehead" id="bloghead">', '<section class="pagehead" id="bloghead" hidden>', 1)
        s = s.replace('<section class="sec" id="bloglist">', '<section class="sec" id="bloglist" hidden>', 1)
        s = s.replace('<section class="sec" id="blogpost" hidden>', '<section class="sec" id="blogpost" style="padding-top:160px">', 1)
        s = s.replace('<article class="article" id="article"></article>', f'<article class="article" id="article">{body}</article>', 1)
    return s


def render(items, back, back_text):
    out, in_list = [], False
    for it in items:
        t, txt = it[0], it[1]
        if t == 'li':
            if not in_list:
                out.append('<ul>'); in_list = True
            out.append(f'<li>{esc(txt)}</li>'); continue
        if in_list:
            out.append('</ul>'); in_list = False
        if t == 'img':
            out.append(f'<figure class="afig"><img src="{esc(txt)}" alt="{esc(it[2] if len(it) > 2 else "")}" loading="lazy"></figure>')
        elif t == 'h':
            out.append(f'<h2>{esc(txt)}</h2>')
        else:
            out.append(f'<p>{esc(txt)}</p>')
    if in_list:
        out.append('</ul>')
    out.append(f'<a class="back" href="{back}">{back_text}</a>')
    return ''.join(out)


def article_ld(path, title, desc, date, image):
    return {'@type': 'Article', 'headline': title, 'description': desc, 'datePublished': date,
            'image': f'{SITE}/img/share/{image}', 'mainEntityOfPage': SITE + path,
            'author': {'@id': SITE + '/#org'}, 'publisher': {'@id': SITE + '/#org'}}


posts = json.load(open('blog/posts.json', encoding='utf-8'))['posts']
briefs = sorted(json.load(open('newsletters/newsletters.json', encoding='utf-8'))['newsletters'],
                key=lambda n: (-n['year'], -n['month']))

out = {}
out['index.html'] = page('home', '/', 'Moonlight Energy | Battery swapping infrastructure for commercial electric vehicles', HOME_DESC)
out['about.html'] = page('about', '/about', 'About Us | Moonlight Energy',
    'Moonlight Energy was founded in the UK in 2018. Meet the team and board building battery swapping infrastructure for commercial electric vehicles across Africa and Europe.')
out['blog.html'] = page('blog', '/blog', 'Blog and newsletters | Moonlight Energy',
    'The Moonlight Brief and The Moonlight Brief Africa newsletters, company news and articles on battery swapping and electric mobility from Moonlight Energy.')
out['contact.html'] = page('contact', '/contact', 'Contact Us | Moonlight Energy',
    'Contact Moonlight Energy about investment, partnerships, Host sites, fleets and public sector projects.')

for n in briefs:
    path = '/blog/' + n['slug']
    ed = 'The Moonlight Brief Africa' if n.get('edition') == 'africa' else 'The Moonlight Brief'
    when = f"{MONTHS[n['month'] - 1]} {n['year']}"
    img = n['slug'] + '.jpg' if os.path.exists(f"img/share/{n['slug']}.jpg") else 'moonlight.jpg'
    title = f"{n['title']} | {ed}, {when}"
    body = (f'<a class="back" href="/blog/brief" style="margin:0 0 24px">← Back to The Moonlight Brief</a>'
            f'<div class="meta">{esc(ed)} · {esc(when)}</div><h1>{esc(n["title"])}</h1>'
            + render(n.get('body', []), '/blog/brief', '← Back to The Moonlight Brief'))
    out[f"blog/{n['slug']}.html"] = page('blog', path, title, n['summary'], img, 'article',
        article_ld(path, n['title'], n['summary'], f"{n['year']}-{n['month']:02d}", img), body)

for p in posts:
    path = '/blog/' + p['slug']
    body = (f'<a class="back" href="/blog" style="margin:0 0 24px">← All posts</a><h1>{esc(p["title"])}</h1>'
            f'<div class="meta">{esc(p.get("category", "Article"))}</div>'
            + render(p.get('body', []), '/blog', '← Back to all posts'))
    out[f"blog/{p['slug']}.html"] = page('blog', path, p['title'] + ' | Moonlight Energy', p['summary'], 'moonlight.jpg', 'article',
        article_ld(path, p['title'], p['summary'], p.get('date') or '2024-11-30', 'moonlight.jpg'), body)

for f, s in out.items():
    open(f, 'w', encoding='utf-8').write(s)

today = datetime.date.today().isoformat()
urls = [('/', '1.0'), ('/about', '0.8'), ('/blog', '0.8'), ('/contact', '0.6')]
urls += [('/blog/' + n['slug'], '0.7') for n in briefs] + [('/blog/' + p['slug'], '0.5') for p in posts]
open('sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + ''.join(f'  <url><loc>{SITE}{u}</loc><lastmod>{today}</lastmod><priority>{pr}</priority></url>\n' for u, pr in urls)
    + '</urlset>\n')
print(f'{len(out)} pages and {len(urls)} sitemap entries written')
