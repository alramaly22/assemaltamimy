from decimal import Decimal

from django.test import TestCase

from payments.models import Package


class SeoTests(TestCase):
    def test_index_has_seo_head_and_jsonld_with_db_prices(self):
        Package.objects.filter(code="gold", weeks=12).update(price=Decimal("3000.00"))
        r = self.client.get("/")
        h = r.content.decode()
        self.assertIn('rel="canonical"', h)
        self.assertIn('property="og:title"', h)
        self.assertIn("application/ld+json", h)
        self.assertIn('"price": "3000.00"', h)
        self.assertIn('lang="ar" dir="rtl"', h)

    def test_private_pages_are_noindex(self):
        self.assertIn("noindex", self.client.get("/payment-return.html").content.decode())
        self.assertEqual(self.client.get("/dashboard/").headers.get("X-Robots-Tag"), "noindex, nofollow")
        self.assertEqual(self.client.get("/api/packages/").headers.get("X-Robots-Tag"), "noindex, nofollow")

    def test_robots_and_sitemap(self):
        self.assertIn("Sitemap:", self.client.get("/robots.txt").content.decode())
        x = self.client.get("/sitemap.xml").content.decode()
        self.assertIn("<urlset", x)
        self.assertIn("package.html?pkg=gold", x)
        self.assertNotIn("form.html", x)

    def test_css_js_are_versioned(self):
        self.assertRegex(self.client.get("/").content.decode(), r'css/theme\.css\?v=[0-9a-f]{8}')

    def test_img_tags_with_html_inside_onerror_are_not_broken(self):
        h = self.client.get("/").content.decode()
        self.assertIn('onerror="logoFb(this)"', h)                       # logo: tries other names/extensions, never shows a written name
        self.assertNotIn("createTextNode('ASSEM ALTAMIMY')", h)
        self.assertIn('onerror="this.remove()"', h)                                         # brandmark: never shows a word

    def test_arabic_text_is_rendered_on_the_server_for_crawlers(self):
        h = self.client.get("/").content.decode()
        self.assertIn("إزاي نظام الكوتشنج بيشتغل؟", h)
        self.assertIn("نظام تغذية يناسب يومك وميزانيتك", h)
        self.assertRegex(h, r'<h1 data-i18n="hero.h1" data-i18n-html>هوصلك')

    def test_llms_txt_and_ai_crawlers_in_robots(self):
        r = self.client.get("/llms.txt")
        self.assertEqual(r.status_code, 200)
        self.assertIn("text/plain", r["Content-Type"])
        self.assertIn("package.html?pkg=gold&weeks=12", r.content.decode())
        robots = self.client.get("/robots.txt").content.decode()
        for bot in ("GPTBot", "ClaudeBot", "PerplexityBot", "Google-Extended"):
            self.assertIn(f"User-agent: {bot}", robots)
        self.assertEqual(robots.count("Disallow: /form.html"), robots.count("User-agent:"))

    def test_how_it_works_page_sitemap_and_llms(self):
        r = self.client.get("/how-it-works.html")
        self.assertEqual(r.status_code, 200)
        h = r.content.decode()
        self.assertIn("إزاي نظام الكوتشنج بيشتغل؟", h)
        self.assertIn("قصتك بتفرق", h)
        self.assertIn("HowTo", h)
        self.assertIn('rel="canonical" href="http://testserver/how-it-works.html"', h)
        self.assertNotIn("noindex", h)
        self.assertIn("/how-it-works.html", self.client.get("/sitemap.xml").content.decode())
        self.assertIn("/how-it-works.html", self.client.get("/llms.txt").content.decode())

    def test_home_sections_are_in_the_requested_order(self):
        h = self.client.get("/").content.decode()
        ids = ["home", "blogs", "about", "system", "videos", "packages", "how", "feedback"]
        pos = [h.index(f'id="{i}"') for i in ids]
        self.assertEqual(pos, sorted(pos))
        self.assertNotIn('class="whatsapp"', h)
        self.assertNotIn("services section", h)
