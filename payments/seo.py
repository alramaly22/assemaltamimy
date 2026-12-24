"""Page post-processing (speed + SEO) applied when an HTML page is served.

The files in pages/ stay plain static HTML; this module adds, at serve time:
  * canonical / Open Graph / Twitter / theme-color / robots meta, JSON-LD (prices come from the DB),
  * cache-busting ?v=<hash> on local css/js, non-blocking third-party CSS, hero preload, lazy images.
The transformed static part is cached in memory per (page, file mtime).
"""
import hashlib
import html as _html
import json
import re
from pathlib import Path

from django.conf import settings
from django.http import HttpResponse

PUBLIC = Path(settings.BASE_DIR) / "public"
NOINDEX_PAGES = {"form", "form2", "calc", "pricing", "payment_return"}

NAME_AR, NAME_EN = "عاصم التميمي", "Assem Altamimy"
META = {
    "index": {
        "title": "الكابتن عاصم التميمي | مدرب لياقة وأخصائي تغذية أونلاين",
        "desc": "الكابتن عاصم التميمي، مدرب لياقة وأخصائي تغذية معتمد. خطط تمرين وتغذية مخصصة لك مع متابعة حقيقية حتى توصل لهدفك. اختر باقتك واشترك أونلاين.",
        "path": "/",
    },
    "about": {
        "title": "قصتي | الكابتن عاصم التميمي مدرب لياقة وتغذية",
        "desc": "تعرّف على قصة الكابتن عاصم التميمي، مدرب اللياقة وأخصائي التغذية، وإزاي بيساعدك تغيّر جسمك ونمط حياتك بخطة مخصصة ومتابعة مستمرة.",
        "path": "/about.html",
    },
    "how": {
        "title": "إزاي نظام الكوتشنج بيشتغل؟ | الكابتن عاصم التميمي",
        "desc": "إزاي بيشتغل نظام الكابتن عاصم التميمي: بنسمعك الأول، بنهتم بكل تفصيلة، بنصمم نظام تغذية وتمرين ليك إنت، ومتابعة ودعم طول الرحلة على الواتساب.",
        "path": "/how-it-works.html",
    },
    "package": {
        "title": "تفاصيل الباقة | الكابتن عاصم التميمي",
        "desc": "تفاصيل باقات الكابتن عاصم التميمي: تغذية فقط، تمرين فقط، الباقة الذهبية وVIP — ما تشمله كل باقة والسعر وطريقة الاشتراك.",
        "path": "/package.html",
    },
}
_cache = {}
HERO_IMG = "image/homepageper.webp"      # the real hero image of index.html (LCP + social preview)
INSTAGRAM = "https://www.instagram.com/assemaltamimy/"
TIKTOK = "https://www.tiktok.com/@assemaltamimy"

# ---------------------------------------------------------------- Arabic text rendered on the server
# The pages fill their texts with JavaScript (data-i18n="key"). Search engines and AI crawlers often do not run
# JavaScript, so we write the default (Arabic) text into the HTML here. The browser then shows the exact same text.
_AR_ASSIGN = re.compile(r"Object\.assign\(D\.ar,\s*(\{.*?\n\})\);", re.S)
_AR_CACHE = {"key": None, "dict": {}}
_I18N_EL = re.compile(r'<(?P<tag>[a-zA-Z][a-zA-Z0-9]*)(?P<a1>[^<>]*?)\sdata-i18n="(?P<key>[^"]+)"(?P<a2>[^<>]*)>(?P<body>.*?)</(?P=tag)>', re.S)


def _ar_dict():
    files = sorted((PUBLIC / "js").glob("lang-*.js"))
    key = tuple((f.name, f.stat().st_mtime_ns) for f in files)
    if _AR_CACHE["key"] != key:
        d = {}
        for f in files:
            for m in _AR_ASSIGN.finditer(f.read_text(encoding="utf8")):
                try:
                    d.update(json.loads(m.group(1)))
                except ValueError:
                    pass
        _AR_CACHE.update(key=key, dict=d)
    return _AR_CACHE["dict"]


def _fill_ar(s):
    d = _ar_dict()

    def sub(m):
        val = d.get(m.group("key"))
        if val is None:
            return m.group(0)
        raw_html = "data-i18n-html" in (m.group("a1") + m.group("a2"))
        body = val if raw_html else _html.escape(val, quote=False)
        return f'<{m.group("tag")}{m.group("a1")} data-i18n="{m.group("key")}"{m.group("a2")}>{body}</{m.group("tag")}>'
    return _I18N_EL.sub(sub, s)


def site_url(request):
    base = getattr(settings, "SITE_URL", "") or f"{request.scheme}://{request.get_host()}"
    return base.rstrip("/")


def _asset_version(rel):
    f = PUBLIC / rel
    try:
        st = f.stat()
    except OSError:
        return None
    return hashlib.md5(f"{st.st_mtime_ns}-{st.st_size}".encode()).hexdigest()[:8]


_LOCAL_ASSET = re.compile(r'(<(?:link|script)\b[^>]*?\b(?:href|src)=")((?:css|js)/[^"?#]+\.(?:css|js))(")')
_EXT_CSS = re.compile(r'<link\b(?=[^>]*rel="stylesheet")(?=[^>]*href="https?://)[^>]*>')
_IMG = re.compile(r'<img\b(?:"[^"]*"|\'[^\']*\'|[^>"\'])*>')


def _nonblocking(m):
    tag = m.group(0)
    href = re.search(r'href="([^"]+)"', tag).group(1)
    nb = tag.replace("<link", '<link media="print" onload="this.media=\'all\'"', 1)
    return nb + f'<noscript><link rel="stylesheet" href="{href}"></noscript>'


def _lazy(m):
    tag = m.group(0)
    if "loading=" in tag or "fetchpriority" in tag or "logo" in tag.lower():   # logos are above the fold: never lazy
        return tag
    return tag[:-1].rstrip("/").rstrip() + ' loading="lazy" decoding="async">'


def _static_part(name, raw):
    s = raw
    s = _LOCAL_ASSET.sub(lambda m: m.group(1) + m.group(2) + (f"?v={_asset_version(m.group(2))}" if _asset_version(m.group(2)) else "") + m.group(3), s)
    s = _EXT_CSS.sub(_nonblocking, s)
    s = _IMG.sub(_lazy, s)
    s = _fill_ar(s)
    if name in ("index", "how"):
        s = s.replace('<html lang="en">', '<html lang="ar" dir="rtl">', 1)
    if name == "index":
        s = s.replace("</head>", '<link rel="preload" as="image" href="' + HERO_IMG + '" fetchpriority="high">\n</head>', 1)
    if name == "about":
        s = s.replace('class="st-hero" src="image/about-hero-3.webp" alt=""', 'class="st-hero" src="image/about-hero-3.webp" alt="الكابتن عاصم التميمي مدرب لياقة وتغذية"')
        s = s.replace('src="image/women-training.webp" alt=""', 'src="image/women-training.webp" alt="تمرين سيدات مع الكابتن عاصم التميمي"')
    s = re.sub(r'\s*<meta name="description"[^>]*>', "", s)
    s = re.sub(r'\s*<meta property="og:(?:title|type|description)"[^>]*>', "", s)
    if name in META:
        s = re.sub(r"<title[^>]*>.*?</title>", lambda m: re.sub(r">.*<", ">" + META[name]["title"] + "<", m.group(0)), s, count=1, flags=re.S)
    return s


def _jsonld(name, request, base):
    from .models import Package
    pkgs = list(Package.objects.filter(is_active=True, is_visible=True, price__isnull=False).order_by("sort_order", "weeks"))
    graph = []
    if name == "index":
        graph += [
            {"@type": "WebSite", "@id": base + "/#site", "url": base + "/", "name": NAME_AR, "alternateName": NAME_EN, "inLanguage": ["ar", "en"]},
            {"@type": "Person", "@id": base + "/#coach", "name": NAME_AR, "alternateName": NAME_EN,
             "jobTitle": "مدرب لياقة بدنية وأخصائي تغذية", "url": base + "/", "image": base + "/" + HERO_IMG,
             "sameAs": [INSTAGRAM, TIKTOK],
             "knowsAbout": ["Fitness coaching", "Sports nutrition", "Weight loss", "Body recomposition", "Online training plans"],
             "hasCredential": [
                 {"@type": "EducationalOccupationalCredential", "name": "ISSA Certified Fitness Trainer"},
                 {"@type": "EducationalOccupationalCredential", "name": "ISSA Specialist in Fitness Nutrition"},
                 {"@type": "EducationalOccupationalCredential", "name": "Precision Nutrition Level 1 (PN1)"}]},
            {"@type": "ProfessionalService", "name": f"{NAME_AR} — تدريب وتغذية أونلاين", "url": base + "/",
             "provider": {"@id": base + "/#coach"}, "areaServed": "Worldwide", "serviceType": "Online fitness coaching and nutrition plans",
             "availableLanguage": ["ar", "en"], "image": base + "/" + HERO_IMG, "sameAs": [INSTAGRAM, TIKTOK]},
        ]
        for p in pkgs:
            graph.append(_product(p, base))
    elif name == "package":
        code = request.GET.get("pkg", "")
        weeks = request.GET.get("weeks", "")
        sel = [p for p in pkgs if p.code == code and str(p.weeks) == weeks] or [p for p in pkgs if p.code == code]
        for p in sel[:1]:
            graph.append(_product(p, base))
        graph.append({"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": NAME_AR, "item": base + "/"},
            {"@type": "ListItem", "position": 2, "name": "الباقات", "item": base + "/#packages"},
            {"@type": "ListItem", "position": 3, "name": sel[0].name if sel else "تفاصيل الباقة"}]})
    elif name == "how":
        steps = ["بنتعرف على هدفك وظروفك واحتياجاتك", "بنجمع كل التفاصيل اللي تساعدنا نفهم طبيعة يومك",
                 "بنصمم نظام تغذية وتمرين مناسب ليك", "بنتابع تقدمك باستمرار ونساعدك تتخطى أي تحديات"]
        graph.append({"@type": "HowTo", "name": "إزاي نظام الكوتشنج بيشتغل؟", "url": base + "/how-it-works.html",
                      "step": [{"@type": "HowToStep", "position": i, "name": x} for i, x in enumerate(steps, 1)]})
        graph.append({"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": NAME_AR, "item": base + "/"},
            {"@type": "ListItem", "position": 2, "name": "إزاي النظام بيشتغل؟"}]})
    elif name == "about":
        graph.append({"@type": "AboutPage", "url": base + "/about.html", "name": META["about"]["title"], "about": {"@id": base + "/#coach"}})
    if not graph:
        return ""
    data = {"@context": "https://schema.org", "@graph": graph}
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def _product(p, base):
    return {"@type": "Product", "name": p.name, "description": p.description or f"{p.name} — {p.weeks} أسبوع",
            "brand": {"@type": "Person", "name": NAME_AR}, "image": f"{base}/{HERO_IMG}",
            "category": "Online fitness coaching",
            "offers": {"@type": "Offer", "price": str(p.price), "priceCurrency": p.currency, "availability": "https://schema.org/InStock",
                       "url": f"{base}/package.html?pkg={p.code}&weeks={p.weeks}"}}


def _head_extra(name, request, base):
    m = META.get(name)
    parts = ['<meta name="theme-color" content="#04f8fe">']
    if name in NOINDEX_PAGES:
        parts.append('<meta name="robots" content="noindex, nofollow">')
        return "\n".join(parts)
    parts.append('<meta name="robots" content="index, follow, max-image-preview:large">')
    if m:
        path = m["path"]
        if name == "package":
            code, weeks = request.GET.get("pkg", "gold"), request.GET.get("weeks", "12")
            if re.fullmatch(r"[a-z]{3,12}", code) and weeks in ("4", "12"):
                path += f"?pkg={code}&weeks={weeks}"
        url = base + path
        parts += [
            f'<meta name="description" content="{m["desc"]}">',
            f'<link rel="canonical" href="{url}">',
            '<meta property="og:type" content="website">', '<meta property="og:locale" content="ar_EG">',
            f'<meta property="og:site_name" content="{NAME_AR}">', f'<meta property="og:title" content="{m["title"]}">',
            f'<meta property="og:description" content="{m["desc"]}">', f'<meta property="og:url" content="{url}">',
            f'<meta property="og:image" content="{base}/{HERO_IMG}">', f'<meta property="og:image:alt" content="{NAME_AR} — {NAME_EN}">',
f'<meta name="author" content="{NAME_AR}">',
            '<meta name="twitter:card" content="summary_large_image">', f'<meta name="twitter:title" content="{m["title"]}">',
            f'<meta name="twitter:description" content="{m["desc"]}">', f'<meta name="twitter:image" content="{base}/{HERO_IMG}">', f'<meta name="twitter:image:alt" content="{NAME_AR} — {NAME_EN}">',
            '<meta property="og:locale:alternate" content="en_US">',
        ]
        parts.append(_jsonld(name, request, base))
    return "\n".join(x for x in parts if x)


def render(name, raw_loader, request):
    """raw_loader() -> (text, mtime_key). Returns the final HTML string."""
    text, key = raw_loader()
    ck = (name, key)
    if ck not in _cache:
        if len(_cache) > 40:
            _cache.clear()
        _cache[ck] = _static_part(name, text)
    html = _cache[ck]
    extra = _head_extra(name, request, site_url(request))
    return html.replace("</head>", extra + "\n</head>", 1)


class RobotsHeaderMiddleware:
    """X-Robots-Tag: noindex for admin, dashboard, API and private pages."""
    PREFIXES = ("/admin", "/dashboard", "/api/")
    EXACT = ("/form.html", "/form2.html", "/calc.html", "/pricing.html", "/payment-return.html")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        r = self.get_response(request)
        p = request.path
        if p.startswith(self.PREFIXES) or p in self.EXACT:
            r["X-Robots-Tag"] = "noindex, nofollow"
        return r


AI_BOTS = ("GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User", "anthropic-ai", "PerplexityBot",
           "Perplexity-User", "Google-Extended", "Applebot-Extended", "Bingbot", "Googlebot")
PRIVATE = ("/admin/", "/dashboard/", "/api/", "/form.html", "/form2.html", "/calc.html", "/pricing.html", "/payment-return.html")


def robots_txt(request):
    base = site_url(request)
    rules = "Allow: /\n" + "".join(f"Disallow: {p}\n" for p in PRIVATE)
    body = "User-agent: *\n" + rules + "\n" + "".join(f"User-agent: {b}\n{rules}\n" for b in AI_BOTS) + f"Sitemap: {base}/sitemap.xml\n"
    r = HttpResponse(body, content_type="text/plain; charset=utf-8")
    r["Cache-Control"] = "public, max-age=3600"
    return r


def llms_txt(request):
    """/llms.txt - a plain-text summary of the site for AI assistants (llmstxt.org format)."""
    from .models import Package
    base = site_url(request)
    lines = [
        f"# {NAME_AR} ({NAME_EN})", "",
        "> الكابتن عاصم التميمي: مدرب لياقة بدنية وأخصائي تغذية معتمد (ISSA Certified Fitness Trainer, ISSA Specialist in Fitness Nutrition, "
        "Precision Nutrition Level 1). يقدّم خطط تمرين وتغذية مخصصة أونلاين مع متابعة حقيقية على واتساب. "
        f"{NAME_EN} is a certified online fitness coach and nutrition specialist offering personalised training and nutrition plans in Arabic.", "",
        "## الصفحات", "",
        f"- [الرئيسية]({base}/): الباقات، نتائج العملاء قبل وبعد، وإزاي النظام بيشتغل",
        f"- [قصتي]({base}/about.html): قصة الكابتن عاصم وشهاداته وأسلوبه في التدريب والتغذية",
        f"- [إزاي النظام بيشتغل]({base}/how-it-works.html): خطوات نظام الكوتشنج من أول سماعك لحد المتابعة المستمرة", "",
        "## الباقات", "",
    ]
    for p in Package.objects.filter(is_active=True, is_visible=True).order_by("sort_order", "weeks"):
        price = f"{p.price:g} {p.currency}" if p.price else "السعر عند التواصل"
        lines.append(f"- [{p.name} — {p.weeks} أسابيع]({base}/package.html?pkg={p.code}&weeks={p.weeks}): {price}")
    lines += ["", "## تواصل", "", f"- [Instagram]({INSTAGRAM})", f"- [TikTok]({TIKTOK})", ""]
    r = HttpResponse("\n".join(lines), content_type="text/plain; charset=utf-8")
    r["Cache-Control"] = "public, max-age=3600"
    return r


def sitemap_xml(request):
    from .models import Package
    base = site_url(request)
    urls = [("/", "1.0"), ("/about.html", "0.7"), ("/how-it-works.html", "0.7")]
    for p in Package.objects.filter(is_active=True, is_visible=True).order_by("sort_order", "weeks"):
        urls.append((f"/package.html?pkg={p.code}&weeks={p.weeks}", "0.8"))
    items = "".join(f"<url><loc>{(base + u).replace('&', '&amp;')}</loc><priority>{pr}</priority></url>" for u, pr in urls)
    xml = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{items}</urlset>'
    r = HttpResponse(xml, content_type="application/xml; charset=utf-8")
    r["Cache-Control"] = "public, max-age=3600"
    return r
