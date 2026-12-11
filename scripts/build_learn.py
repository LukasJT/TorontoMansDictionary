#!/usr/bin/env python3
"""
Generates the "Learn Toronto Slang" section (learn/*.html): long-form guides
to actually speaking Toronto / GTA slang — beginner guides, word-by-word usage
guides, themed word lists, comparisons, real-life situations, and the
language/culture background.

Article prose lives in scripts/learn_content/*.py (one ARTICLES list per
file) in a light markup so it stays readable as plain text:

    ## Heading            -> <h2> (also feeds the table of contents)
    ### Subheading        -> <h3>
    - item / 1. item      -> bullet / numbered list
    > **A:** line         -> dialogue box (one <p> per line)
    ! text                -> highlighted callout
    | a | b |             -> table (first row is the header)
    [[slug]] / [[slug|text]]  -> link to words/<slug>.html (dictionary term)
    {{slug}} / {{slug|text}}  -> link to another learn/<slug>.html article
    [text](url)           -> plain link
    **bold**, *italic*

Run after editing content:
    python3 scripts/build_learn.py
then python3 scripts/build.py (which folds learn/ into sitemap.xml and adds
"guides that use this word" links to each word page).
"""
import html
import importlib.util
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEARN_DIR = ROOT / "learn"
CONTENT_DIR = Path(__file__).resolve().parent / "learn_content"
TERMS_PATH = ROOT / "data" / "terms.json"
INDEX_JSON = ROOT / "data" / "learn_index.json"
SITE_URL = "https://torontomansdictionary.com"
PUBLISHED = "2026-12-09"

CATEGORIES = [
    ("start", "Start Here: Speaking Toronto", "Beginner guides to Toronto mans talk — what it is, how it sounds, and how to start using it without sounding like a tourist."),
    ("words", "Word-by-Word Usage Guides", "Deep dives on single words: how they're really used, where they sit in a sentence, and the mistakes people make with them."),
    ("lists", "Slang Lists by Theme", "Toronto slang grouped by what you're trying to say — money, friends, hype, insults, greetings and more."),
    ("compare", "Comparisons & Differences", "Toronto slang next to London, New York, Jamaica and the rest of Canada — plus the word pairs people mix up."),
    ("situations", "Slang in Real Life", "How the vocabulary actually plays out on the TTC, in group chats, at school, at games, at work and on dates."),
    ("culture", "Language, Culture & History", "Multicultural Toronto English, the communities that built it, and the debates around it."),
    ("places", "Places, Transit & Geography Talk", "How Torontonians talk about the city itself — area codes, highways, neighbourhoods and the TTC."),
    ("canadian", "Canadian & Old-School Toronto Talk", "The everyday Canadian English and older Toronto expressions that sit underneath the newer slang."),
]
CAT_NAMES = {k: n for k, n, _ in CATEGORIES}

# Reused Wikimedia Commons photos (all already credited elsewhere on the site).
IMAGES = {
    "skyline": ("Toronto_skyline_(2012).jpg", "The Toronto skyline", "Toronto skyline — Wikimedia Commons, CC BY 2.0"),
    "cn": ("Toronto-CN-tower-and-Canadian-flag-skyline.jpg", "The CN Tower above the Toronto skyline", "CN Tower and Toronto skyline — Wikimedia Commons, CC BY-SA 4.0"),
    "kensington": ("Kensington_Market_Toronto_August_2017_03.jpg", "A colourful street in Kensington Market, Toronto", "Kensington Market — Arild Vågen, CC BY-SA 4.0"),
    "caribana": ("Caribana_Toronto_2011_(2).jpg", "Toronto Caribbean Carnival (Caribana) parade", "Caribana Toronto — Ruth Choi, CC BY-SA 2.0"),
    "streetcar": ("CLRV_TTC_Streetcar_No_4004_(8063115473).jpg", "A TTC streetcar in Toronto", "TTC streetcar — Peter Broster, CC BY 2.0"),
    "islands": ("Toronto_skyline_toronto_islands_b.JPG", "The Toronto skyline from the Toronto Islands", "Toronto skyline from the Toronto Islands — Wikimedia Commons, Creative Commons licensed"),
    "library": ("Toronto_Public_Library_Runnymede_Branch_(4994916241).jpg", "Toronto Public Library, Runnymede branch", "Toronto Public Library, Runnymede Branch — Wikimedia Commons, CC BY 2.0"),
    "cityhall": ("Toronto_Nathan_Phillips_Square_and_Toronto_City_Hall_(29944923803).jpg", "Nathan Phillips Square and Toronto City Hall", "Nathan Phillips Square — City of Toronto via Wikimedia Commons, CC BY 2.0"),
    "pearson": ("Toronto_Pearson_Airport-Terminal_1.JPG", "Toronto Pearson Airport, Terminal 1", "Toronto Pearson Airport, Terminal 1 — Wikimedia Commons, Creative Commons licensed"),
    "chinatown": ("Chinatown_toronto_spadina_avenue.JPG", "Chinatown on Spadina Avenue, Toronto", "Chinatown, Spadina Avenue — Wikimedia Commons, CC BY-SA"),
    "union": ("Union_Station_grand_hall.jpg", "The Great Hall at Toronto's Union Station", "Union Station Great Hall — Wikimedia Commons, CC BY 2.0"),
    "scarborough": ("Scarborough_Bluffs,_May_4_2026_(07).jpg", "The Scarborough Bluffs", "Scarborough Bluffs — Wikimedia Commons, CC BY-SA 4.0"),
    "mississauga": ("Absolute_Towers_Mississauga._South-west_view.jpg", "Absolute World towers in Mississauga", "Absolute World towers, Mississauga — Wikimedia Commons, CC BY-SA 4.0"),
    "brampton": ("Brampton_City_Hall_West_Tower_(37520691101).jpg", "Brampton City Hall", "Brampton City Hall — Wikimedia Commons, CC BY 2.0"),
    "gardiner": ("Gardiner_Expressway,_Toronto,_Ontario_(29968916176).jpg", "The Gardiner Expressway in Toronto", "Gardiner Expressway — Wikimedia Commons, CC BY-SA 2.0"),
    "raptors": ("Toronto_Raptors_2019_parade_photo_by_Djuradj_Vujcic.jpg", "Crowds at the Toronto Raptors 2019 championship parade", "Toronto Raptors championship parade, 2019 — Djuradj Vujcic, CC BY 2.0"),
    "subway": ("Pillar_at_Museum_Station,_TTC,_Toronto_-e.jpg", "A decorated pillar at Museum Station on the TTC", "Pillar at Museum Station, TTC — Wikimedia Commons, Creative Commons licensed"),
    "arena": ("AirCanadaCentre.jpg", "Scotiabank Arena in Toronto", "Scotiabank Arena (formerly Air Canada Centre) — Wikimedia Commons, CC BY 2.0"),
    "beaches": ("The_Beaches_aerial_view_2023.jpg", "The Beaches neighbourhood in Toronto from above", "The Beaches, Toronto — Canmenwalker, CC BY 4.0"),
    "patty": ("Jamaican_patties_and_redstripe.jpg", "Jamaican patties", "Jamaican patties — Wikimedia Commons, CC BY-SA 2.0"),
    "timmies": ("Tim_Hortons_on_Yonge_between_Dundas_and_Shuter,_Toronto_-a.jpg", "A Tim Hortons on Yonge Street, Toronto", "Tim Hortons, Yonge Street, Toronto — Wikimedia Commons, Creative Commons licensed"),
    "hiphop": ("Maestro_Fresh_Wes_live_in_2023.jpg", "Toronto rapper Maestro Fresh Wes performing in 2023", "Maestro Fresh Wes, 2023 — Wikimedia Commons, Creative Commons licensed"),
    "school": ("Etobicoke_School_of_the_Arts.jpg", "Etobicoke School of the Arts, a Toronto high school", "Etobicoke School of the Arts — Wikimedia Commons, CC BY-SA 3.0"),
    "danforth": ("Greektown,_Toronto_(6221866833).jpg", "Greektown on the Danforth, Toronto", "Greektown, Toronto — Wikimedia Commons, Creative Commons licensed"),
    "market": ("St_Lawrence_Market,_Toronto,_West_partial_view_20170417_1.jpg", "St. Lawrence Market in Toronto", "St. Lawrence Market — Wikimedia Commons, Creative Commons licensed"),
    "cne": ("Canadian_National_Exhibition_(CNE)_fireworks_(17419476860).jpg", "Fireworks over the Canadian National Exhibition", "CNE fireworks — Wikimedia Commons, CC BY-SA 2.0"),
    "harbour": ("Harbourfront,_Toronto,_Ontario_from_CN_Tower_(21652107550).jpg", "Toronto Harbourfront seen from the CN Tower", "Toronto Harbourfront — Wikimedia Commons, Creative Commons licensed"),
    "winter": ("Toronto_Nathan_Phillips_Square_Christmas_tree_(16103747613).jpg", "Nathan Phillips Square in winter with its Christmas tree", "Nathan Phillips Square Christmas tree — Wikimedia Commons, Creative Commons licensed"),
    "coffee": ("The_Only_Cafe,_Danforth_Avenue,_Toronto,_Canada,_May_2014.jpg", "The Only Cafe on Danforth Avenue", "The Only Cafe, Danforth Avenue — Wikimedia Commons, Creative Commons licensed"),
    "spit": ("Toronto_skyline_from_the_Leslie_Street_Spit.jpg", "The Toronto skyline from the Leslie Street Spit", "Leslie Street Spit, Toronto — Wikimedia Commons, Creative Commons licensed"),
    "film": ("2013_Toronto_Film_Festival_August_29_(9737565818).jpg", "Crowds at the Toronto International Film Festival", "Toronto International Film Festival, 2013 — Wikimedia Commons, Creative Commons licensed"),
    "pcc": ("A_PCC_streetcar_in_Toronto,_in_1980_-a.jpg", "A red TTC PCC streetcar in 1980", "TTC PCC streetcar, 1980 — Wikimedia Commons, Creative Commons licensed"),
}


def esc(s):
    return html.escape(s, quote=True)


def commons(filename):
    return f"https://commons.wikimedia.org/wiki/Special:FilePath/{filename}"


def anchor(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60]


# ---------------------------------------------------------------------------
# Content loading
# ---------------------------------------------------------------------------

def load_articles():
    articles = []
    expansions = {}
    for path in sorted(CONTENT_DIR.glob("*.py")):
        if path.name.startswith("_"):
            continue
        spec = importlib.util.spec_from_file_location(f"learn_{path.stem}", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for a in getattr(mod, "ARTICLES", []):
            a["_file"] = path.name
            articles.append(a)
        for slug, extra in getattr(mod, "EXPAND", {}).items():
            expansions.setdefault(slug, []).append(extra)
    by_slug = {a["slug"]: a for a in articles}
    for slug, extras in expansions.items():
        if slug not in by_slug:
            sys.exit(f"EXPAND for unknown article {slug}")
        by_slug[slug]["body"] = by_slug[slug]["body"].rstrip() + chr(10) + chr(10).join(extras)
    slugs = [a["slug"] for a in articles]
    dupes = {s for s in slugs if slugs.count(s) > 1}
    if dupes:
        sys.exit(f"Duplicate learn slugs: {sorted(dupes)}")
    for a in articles:
        for field in ("slug", "title", "h1", "cat", "desc", "dek", "body"):
            if not a.get(field):
                sys.exit(f"{a.get('slug')} ({a['_file']}) is missing {field}")
        if a["cat"] not in CAT_NAMES:
            sys.exit(f"{a['slug']}: unknown cat {a['cat']}")
        if a.get("img", "skyline") not in IMAGES:
            sys.exit(f"{a['slug']}: unknown img {a.get('img')}")
    return articles


# ---------------------------------------------------------------------------
# Markup -> HTML
# ---------------------------------------------------------------------------

class Renderer:
    def __init__(self, terms, articles):
        self.terms = {t["slug"]: t for t in terms}
        self.articles = {a["slug"]: a for a in articles}
        self.warnings = []

    def inline(self, text, ctx):
        text = esc(text).replace("&#x27;", "'").replace("&quot;", '"')

        def word(m):
            slug, label = m.group(1), m.group(2)
            t = self.terms.get(slug)
            if not t:
                self.warnings.append(f"{ctx['slug']}: unknown term [[{slug}]]")
                return label or slug
            ctx["words"].append(slug)
            return f'<a href="../words/{slug}.html">{label or esc(t["term"])}</a>'

        def learn(m):
            slug, label = m.group(1), m.group(2)
            a = self.articles.get(slug)
            if not a:
                self.warnings.append(f"{ctx['slug']}: unknown article {{{{{slug}}}}}")
                return label or slug
            ctx["links"].append(slug)
            return f'<a href="{slug}.html">{label or esc(a["h1"])}</a>'

        text = re.sub(r"\[\[([a-z0-9-]+)(?:\|([^\]]+))?\]\]", word, text)
        text = re.sub(r"\{\{([a-z0-9-]+)(?:\|([^}]+))?\}\}", learn, text)
        text = re.sub(
            r"\[([^\]]+)\]\(([^)\s]+)\)",
            lambda m: f'<a href="{m.group(2)}"' + (' target="_blank" rel="noopener"' if m.group(2).startswith("http") else "") + f">{m.group(1)}</a>",
            text,
        )
        text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
        text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", text)
        return text

    def body(self, src, ctx):
        out = []
        toc = []
        h2_count = 0
        blocks = [b.strip("\n") for b in re.split(r"\n\s*\n", src.strip())]
        for block in blocks:
            lines = [l.strip() for l in block.split("\n") if l.strip()]
            if not lines:
                continue
            first = lines[0]
            if first.startswith("## "):
                h = first[3:].strip()
                aid = anchor(h)
                toc.append((aid, h))
                h2_count += 1
                if h2_count in (3, 6, 9):
                    out.append('<script>tmdAd("rect")</script>')
                out.append(f'<h2 id="{aid}">{self.inline(h, ctx)}</h2>')
                rest = lines[1:]
                if rest:
                    out.append(self.body("\n".join(rest), ctx)[0])
            elif first.startswith("### "):
                out.append(f"<h3>{self.inline(first[4:], ctx)}</h3>")
                if lines[1:]:
                    out.append(self.body("\n".join(lines[1:]), ctx)[0])
            elif all(l.startswith("- ") for l in lines):
                items = "".join(f"<li>{self.inline(l[2:], ctx)}</li>" for l in lines)
                out.append(f"<ul>{items}</ul>")
            elif all(re.match(r"\d+\. ", l) for l in lines):
                items = "".join(f"<li>{self.inline(re.sub(r'^[0-9]+[.] ', '', l), ctx)}</li>" for l in lines)
                out.append(f"<ol>{items}</ol>")
            elif all(l.startswith(">") for l in lines):
                ps = "".join(f"<p>{self.inline(l[1:].strip(), ctx)}</p>" for l in lines)
                out.append(f'<div class="learn-dialogue">{ps}</div>')
            elif all(l.startswith("!") for l in lines):
                ps = "".join(f"<p>{self.inline(l[1:].strip(), ctx)}</p>" for l in lines)
                out.append(f'<div class="learn-callout">{ps}</div>')
            elif all(l.startswith("|") for l in lines):
                rows = [[c.strip() for c in l.strip("|").split("|")] for l in lines if not re.match(r"^\|[\s\-|]+\|$", l)]
                head = "".join(f"<th>{self.inline(c, ctx)}</th>" for c in rows[0])
                body = "".join("<tr>" + "".join(f"<td>{self.inline(c, ctx)}</td>" for c in r) + "</tr>" for r in rows[1:])
                out.append(f'<div class="table-scroll"><table class="learn-table"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')
            else:
                out.append(f"<p>{self.inline(' '.join(lines), ctx)}</p>")
        return "\n".join(out), toc


def plain(html_text):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", html_text))).strip()


# ---------------------------------------------------------------------------
# Shared chrome
# ---------------------------------------------------------------------------

FAVICON = '<link rel="icon" type="image/png" href="../images/favicon.png">'


def header(active_learn=True):
    return f'''<header class="site-header">
  <div class="wrap header-inner">
    <a class="logo" href="../index.html">
      <span class="logo-mark">TO</span>
      <span class="logo-text">Toronto Mans Dictionary</span>
    </a>
    <nav class="header-nav">
      <a href="../index.html#browse">Browse</a>
      <a href="index.html"{' class="active"' if active_learn else ''}>Learn</a>
      <a href="../translator.html">Translator</a>
      <a href="../wordle.html">Torontle</a>
      <a href="../quiz.html">Quiz</a>
      <a href="../history.html">Slang History</a>
      <a href="../guide/index.html">Guide</a>
      <button type="button" class="btn-ghost" data-open-submit-modal>Submit a term</button>
    </nav>
  </div>
</header>'''


FOOTER = '''<footer class="site-footer">
  <div class="wrap">
    <nav class="footer-nav" aria-label="Footer">
      <a href="../index.html">Dictionary</a>
      <a href="index.html">Learn Toronto Slang</a>
      <a href="../wordle.html">Torontle</a>
      <a href="../quiz.html">Quiz</a>
      <a href="../trivia-quiz.html">Trivia</a>
      <a href="../history.html">Slang History</a>
      <a href="../faq.html">FAQ</a>
      <a href="../all-words.html">All Words</a>
      <a href="../translator.html">Translator</a>
      <a href="../flashcards.html">Flashcards</a>
      <a href="../neighbourhoods.html">Slang By Neighbourhood</a>
      <a href="../guide/index.html">Toronto Guide</a>
    </nav>
    <div class="footer-inner">
      <p>Toronto Mans Dictionary — an independent, fan-made reference. Not affiliated with Urban Dictionary, the City of Toronto, or the TTC.</p>
      <p><a href="../SOURCES.md" target="_blank" rel="noopener">Sources &amp; photo credits</a></p>
    </div>
  </div>
</footer>

<script src="../js/ads.js"></script>
<script src="../js/submit-modal.js"></script>'''


def head_common(title, desc, keywords, url, img_url, og_type="article"):
    return f'''<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="keywords" content="{esc(keywords)}">
<link rel="canonical" href="{url}">
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">
<meta name="theme-color" content="#101114">
<link rel="preconnect" href="https://www.highperformanceformat.com">
<link rel="preconnect" href="https://commons.wikimedia.org">
<meta property="og:type" content="{og_type}">
<meta property="og:locale" content="en_CA">
<meta property="og:site_name" content="Toronto Mans Dictionary">
<meta property="og:title" content="{esc(title.split(' | ')[0])}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{img_url}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title.split(' | ')[0])}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{img_url}">
{FAVICON}
<link rel="stylesheet" href="../css/style.css">
<link rel="stylesheet" href="../css/article.css">
<link rel="stylesheet" href="../css/guide.css">
<script src="../js/adslot.js"></script>'''


# ---------------------------------------------------------------------------
# Article page
# ---------------------------------------------------------------------------

def related_for(a, articles, rendered_ctx):
    linked = [s for s in rendered_ctx[a["slug"]]["links"] if s != a["slug"]]
    words = set(rendered_ctx[a["slug"]]["words"])
    scored = []
    for b in articles:
        if b["slug"] == a["slug"] or b["slug"] in linked:
            continue
        score = len(words & set(rendered_ctx[b["slug"]]["words"])) + (3 if b["cat"] == a["cat"] else 0)
        scored.append((score, random.Random(a["slug"] + b["slug"]).random(), b))
    scored.sort(key=lambda x: (-x[0], x[1]))
    picks = [b for _, _, b in scored[: max(0, 6 - min(len(linked), 2))]]
    by = {x["slug"]: x for x in articles}
    return [by[s] for s in linked[:2]] + picks


def build_article(a, html_body, toc, ctx, articles, all_ctx, terms_by_slug):
    slug = a["slug"]
    url = f"{SITE_URL}/learn/{slug}.html"
    img_file, img_alt, img_credit = IMAGES[a.get("img", "skyline")]
    img_url = commons(img_file)
    title = f"{a['title']} | Toronto Mans Dictionary"
    keywords = a.get("kw") or f"{a['h1'].lower()}, toronto slang, toronto mans, 6ix slang"

    faqs = a.get("faq", [])
    faq_html = ""
    faq_ld = ""
    if faqs:
        items = "\n".join(
            f'<details><summary>{esc(q)}</summary><p>{RENDER.inline(ans, ctx)}</p></details>' for q, ans in faqs
        )
        faq_html = f'''<section class="learn-faq">
        <h2 id="faq">Frequently asked questions</h2>
        {items}
      </section>'''
        faq_ld = '\n<script type="application/ld+json">\n' + json.dumps({
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": plain(RENDER.inline(ans, {"slug": slug, "words": [], "links": []}))}}
                for q, ans in faqs
            ],
        }, ensure_ascii=False, indent=1) + "\n</script>"

    word_slugs = []
    for w in list(dict.fromkeys(ctx["words"] + a.get("words", []))):
        if w in terms_by_slug and w not in word_slugs:
            word_slugs.append(w)
    words_html = ""
    glossary_html = ""
    if word_slugs:
        chips = " ".join(f'<a class="chip-static" href="../words/{w}.html">{esc(terms_by_slug[w]["term"])}</a>' for w in word_slugs[:24])
        words_html = f'''<h2>Dictionary words in this guide</h2>
      <div class="chip-row">{chips}</div>'''
        entries = []
        for w in word_slugs[:12]:
            t = terms_by_slug[w]
            cats = ", ".join(t.get("categories", []))
            entries.append(f'''<div class="learn-gloss-item">
          <h3><a href="../words/{w}.html">{esc(t["term"])}</a></h3>
          <p>{esc(t["definition"])}</p>
          <p class="learn-gloss-ex"><strong>Example:</strong> {esc(t.get("example", ""))}</p>
          <p class="learn-gloss-meta"><strong>Origin:</strong> {esc(t.get("origin", ""))}{(" &middot; <strong>Category:</strong> " + esc(cats)) if cats else ""}</p>
        </div>''')
        glossary_html = f'''<section class="learn-glossary">
        <h2 id="glossary">Glossary: the words in this guide</h2>
        <p>Every slang word linked above, defined in full. Tap any word for its dictionary entry, pronunciation notes and related terms.</p>
        {"".join(entries)}
      </section>'''
    text = plain(html_body + glossary_html + faq_html)
    word_count = len(text.split())
    read_min = max(2, round(word_count / 220))
    a["_wc"] = word_count

    toc_html = ""
    if len(toc) >= 3:
        lis = "".join(f'<li><a href="#{aid}">{esc(h)}</a></li>' for aid, h in toc)
        if word_slugs:
            lis += '<li><a href="#glossary">Glossary</a></li>'
        if faqs:
            lis += '<li><a href="#faq">FAQ</a></li>'
        toc_html = f'<nav class="learn-toc" aria-label="In this guide"><p>In this guide</p><ol>{lis}</ol></nav>'

    related = related_for(a, articles, all_ctx)
    related_html = "\n".join(
        f'<a href="{b["slug"]}.html">{esc(b["h1"])}<span>{esc(CAT_NAMES[b["cat"]])}</span></a>' for b in related
    )

    article_ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": a["title"][:110],
        "description": a["desc"],
        "image": [img_url],
        "inLanguage": "en-CA",
        "articleSection": CAT_NAMES[a["cat"]],
        "wordCount": word_count,
        "keywords": keywords,
        "author": {"@type": "Organization", "name": "Toronto Mans Dictionary", "url": f"{SITE_URL}/"},
        "publisher": {"@type": "Organization", "name": "Toronto Mans Dictionary", "url": f"{SITE_URL}/", "logo": {"@type": "ImageObject", "url": f"{SITE_URL}/images/favicon.png"}},
        "mainEntityOfPage": {"@type": "WebPage", "@id": url},
        "datePublished": a.get("date", PUBLISHED),
        "dateModified": a.get("date", PUBLISHED),
        "about": [{"@type": "DefinedTerm", "name": terms_by_slug[w]["term"], "url": f"{SITE_URL}/words/{w}.html"} for w in word_slugs[:8]],
    }
    crumbs_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Dictionary", "item": f"{SITE_URL}/index.html"},
            {"@type": "ListItem", "position": 2, "name": "Learn Toronto Slang", "item": f"{SITE_URL}/learn/index.html"},
            {"@type": "ListItem", "position": 3, "name": a["h1"], "item": url},
        ],
    }

    return f'''<!DOCTYPE html>
<html lang="en-CA">
<head>
{head_common(title, a["desc"], keywords, url, img_url)}
<meta property="article:published_time" content="{a.get("date", PUBLISHED)}">
<meta property="article:section" content="{esc(CAT_NAMES[a["cat"]])}">
<script type="application/ld+json">
{json.dumps(article_ld, ensure_ascii=False, indent=1)}
</script>
<script type="application/ld+json">
{json.dumps(crumbs_ld, ensure_ascii=False, indent=1)}
</script>{faq_ld}
</head>
<body>

{header()}

<main class="article-page">
  <script>tmdAd("rail")</script>
  <div class="wrap article-wrap">

    <nav class="breadcrumb" aria-label="Breadcrumb">
      <a href="../index.html">Dictionary</a> <span aria-hidden="true">/</span> <a href="index.html">Learn</a> <span aria-hidden="true">/</span> <a href="index.html#{a["cat"]}">{esc(CAT_NAMES[a["cat"]])}</a>
    </nav>

    <article>
      <header class="article-header">
        <p class="hero-kicker">{esc(a.get("kicker") or CAT_NAMES[a["cat"]])}</p>
        <h1>{esc(a["h1"])}</h1>
        <p class="article-dek">{esc(a["dek"])}</p>
        <p class="learn-meta">{read_min} min read · Updated <time datetime="{a.get("date", PUBLISHED)}">December 2026</time> · By the Toronto Mans Dictionary team</p>
      </header>

      <figure class="guide-photo">
        <img src="{commons(img_file)}" alt="{esc(img_alt)}" loading="eager" fetchpriority="high">
        <figcaption>{esc(img_credit)}</figcaption>
      </figure>

      <script>tmdAd("banner")</script>

      {toc_html}

      {html_body}

      <script>tmdAd("native")</script>

      {glossary_html}
      {faq_html}

      {words_html}

      <script>tmdAd("rect")</script>

      <section class="learn-promo">
        <h2>Keep learning</h2>
        <div class="learn-related">
{related_html}
        </div>
      </section>

      <div class="article-cta">
        <a class="btn-ghost" href="index.html">All Learn Toronto Slang guides →</a>
        <a class="btn-ghost" href="../index.html#browse">Browse the dictionary →</a>
        <a class="btn-ghost" href="../quiz.html">Test yourself: slang quiz →</a>
      </div>
    </article>
  </div>
</main>

<div class="wrap"><script>tmdAd("banner")</script></div>

{FOOTER}
</body>
</html>
'''


# ---------------------------------------------------------------------------
# Hub page
# ---------------------------------------------------------------------------

def build_hub(articles):
    url = f"{SITE_URL}/learn/index.html"
    img_url = commons(IMAGES["skyline"][0])
    by_cat = {}
    for a in articles:
        by_cat.setdefault(a["cat"], []).append(a)

    jump = " ".join(f'<a class="chip-static" href="#{k}">{esc(n)}</a>' for k, n, _ in CATEGORIES if k in by_cat)
    sections = []
    for i, (k, n, blurb) in enumerate(CATEGORIES):
        if k not in by_cat:
            continue
        cards = "\n".join(
            f'''        <a class="guide-card" href="{a["slug"]}.html">
          <img class="guide-card-img" src="{commons(IMAGES[a.get("img", "skyline")][0])}" alt="{esc(IMAGES[a.get("img", "skyline")][1])}" loading="lazy" decoding="async">
          <div class="guide-card-body">
            <h3>{esc(a["h1"])}</h3>
            <p>{esc(a["dek"][:120].rsplit(" ", 1)[0])}…</p>
          </div>
        </a>'''
            for a in by_cat[k]
        )
        ad = '\n    <script>tmdAd("rect")</script>' if i in (1, 3, 5) else ""
        sections.append(f'''    <section id="{k}" class="guide-category">
      <h2>{esc(n)} <small>({len(by_cat[k])})</small></h2>
      <p>{esc(blurb)}</p>
      <div class="guide-grid">
{cards}
      </div>
    </section>{ad}''')

    item_ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "Learn Toronto Slang",
        "description": "Guides to speaking Toronto slang and Multicultural Toronto English.",
        "url": url,
        "inLanguage": "en-CA",
        "isPartOf": {"@type": "WebSite", "name": "Toronto Mans Dictionary", "url": f"{SITE_URL}/"},
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": len(articles),
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "url": f"{SITE_URL}/learn/{a['slug']}.html", "name": a["h1"]}
                for i, a in enumerate(articles)
            ],
        },
    }
    crumbs_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Dictionary", "item": f"{SITE_URL}/index.html"},
            {"@type": "ListItem", "position": 2, "name": "Learn Toronto Slang", "item": url},
        ],
    }
    title = "Learn Toronto Slang: How to Speak Toronto Mans (Guides & Word Lists) | Toronto Mans Dictionary"
    desc = f"{len(articles)} guides to speaking Toronto slang: beginner guides, how to use words like mans, ahlie, wagwan and bare, slang lists by theme, Toronto vs London slang, and the history of Multicultural Toronto English."
    slugs_json = json.dumps([a["slug"] for a in articles])

    return f'''<!DOCTYPE html>
<html lang="en-CA">
<head>
{head_common(title, desc, "learn toronto slang, how to speak toronto slang, toronto mans, toronto slang guide, 6ix slang, multicultural toronto english", url, img_url, og_type="website")}
<script type="application/ld+json">
{json.dumps(item_ld, ensure_ascii=False, indent=1)}
</script>
<script type="application/ld+json">
{json.dumps(crumbs_ld, ensure_ascii=False, indent=1)}
</script>
</head>
<body>

{header()}

<main class="article-page">
  <script>tmdAd("rail")</script>
  <div class="wrap article-wrap">
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <a href="../index.html">Dictionary</a> <span aria-hidden="true">/</span> <span>Learn</span>
    </nav>

    <header class="article-header">
      <p class="hero-kicker">{len(articles)} guides</p>
      <h1>Learn Toronto Slang</h1>
      <p class="article-dek">The dictionary tells you what a word means. These guides teach you how Toronto actually talks — where words sit in a sentence, which ones go together, how they sound, who says them, and the history behind them.</p>
      <p><a class="btn-ghost" href="a-guide-to-speaking-toronto-mans.html">Start here: A Guide to Speaking Toronto Mans →</a>
      <button type="button" id="surprise-me-btn" class="btn-ghost">🎲 Random guide →</button></p>
    </header>

    <script>tmdAd("banner")</script>

    <nav class="guide-jump" aria-label="Jump to category">
      {jump}
    </nav>

{chr(10).join(sections)}

    <script>tmdAd("native")</script>

    <div class="article-cta">
      <a class="btn-ghost" href="../index.html#browse">Browse the dictionary →</a>
      <a class="btn-ghost" href="../history.html">Read the history of Toronto slang →</a>
    </div>
  </div>
</main>

<script>
  (function () {{
    var slugs = {slugs_json};
    var btn = document.getElementById("surprise-me-btn");
    if (btn) btn.addEventListener("click", function () {{
      window.location.href = slugs[Math.floor(Math.random() * slugs.length)] + ".html";
    }});
  }})();
</script>

{FOOTER}
</body>
</html>
'''


RENDER = None


def main():
    global RENDER
    terms = json.loads(TERMS_PATH.read_text(encoding="utf-8"))
    terms_by_slug = {t["slug"]: t for t in terms}
    articles = load_articles()
    order = {k: i for i, (k, _, _) in enumerate(CATEGORIES)}
    articles.sort(key=lambda a: (order[a["cat"]], a.get("order", 50)))
    RENDER = Renderer(terms, articles)

    rendered = {}
    all_ctx = {}
    for a in articles:
        ctx = {"slug": a["slug"], "words": [], "links": []}
        body_html, toc = RENDER.body(a["body"], ctx)
        rendered[a["slug"]] = (body_html, toc)
        all_ctx[a["slug"]] = ctx

    LEARN_DIR.mkdir(exist_ok=True)
    keep = set()
    total_words = 0
    for a in articles:
        body_html, toc = rendered[a["slug"]]
        out = build_article(a, body_html, toc, all_ctx[a["slug"]], articles, all_ctx, terms_by_slug)
        total_words += a["_wc"]
        (LEARN_DIR / f"{a['slug']}.html").write_text(out, encoding="utf-8")
        keep.add(f"{a['slug']}.html")
    (LEARN_DIR / "index.html").write_text(build_hub(articles), encoding="utf-8")
    keep.add("index.html")
    for stale in LEARN_DIR.glob("*.html"):
        if stale.name not in keep:
            stale.unlink()
            print(f"Removed stale learn/{stale.name}")

    index = [
        {"slug": a["slug"], "h1": a["h1"], "cat": a["cat"],
         "words": sorted(set(all_ctx[a["slug"]]["words"] + [w for w in a.get("words", []) if w in terms_by_slug]))}
        for a in articles
    ]
    INDEX_JSON.write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")

    short = [a["slug"] for a in articles if a.get("_wc", 0) < 300]
    for w in sorted(set(RENDER.warnings)):
        print("WARN", w)
    if short:
        print(f"WARN {len(short)} articles under 300 words: {', '.join(short)}")
    print(f"Wrote {len(articles)} learn articles + hub ({total_words:,} words of body text)")


if __name__ == "__main__":
    main()
