"""Guards against the problems that broke the site before: missing images, CDN-only scripts, heavy files, dead links."""
import re
from pathlib import Path

from django.conf import settings
from django.test import TestCase

PUBLIC = Path(settings.BASE_DIR) / "public"
PAGES = Path(settings.BASE_DIR) / "pages"
# optional photos: the page hides the slot by itself when the file is not there
OPTIONAL = {"about-story.webp"}
IMG_REF = re.compile(r"""image/([A-Za-z0-9_\-\.\u0600-\u06FF]+\.(?:webp|png|jpe?g|svg|gif))""", re.I)


def refs(text):
    return {m.group(1) for m in IMG_REF.finditer(text)}


class AssetTests(TestCase):
    def test_images_used_by_the_live_pages_exist(self):
        used = set()
        for page in ("index", "about", "how", "package", "form"):
            used |= refs((PAGES / f"{page}.html").read_text(encoding="utf8"))
        for js in ("results.js", "videos.js", "home.js"):
            used |= refs(re.sub(r"/\*.*?\*/|//[^\n]*", "", (PUBLIC / "js" / js).read_text(encoding="utf8"), flags=re.S))
        for css in ("landing.css", "theme.css", "packages.css", "how.css", "checkout.css"):
            used |= refs((PUBLIC / "css" / css).read_text(encoding="utf8"))
        # the logos can be png/jpeg/svg too (logoFb finds them), so accept any extension for them
        missing = sorted(
            n for n in used - OPTIONAL
            if not (PUBLIC / "image" / n).exists()
            and not ("logo" in n.lower() and any(PUBLIC.joinpath("image").glob(n.rsplit(".", 1)[0] + ".*")))
        )
        self.assertEqual(missing, [], f"images used by the site but missing from public/image: {missing}")

    def test_no_image_is_huge(self):
        """A 4000px photo or a 1.6 MB png slows the whole site down (this happened: aboutper 586 KB, sa.PNG 1.6 MB)."""
        from PIL import Image
        heavy = []
        for f in (PUBLIC / "image").iterdir():
            if f.suffix.lower() in (".webp", ".png", ".jpg", ".jpeg") and "log" not in f.stem.lower():
                with Image.open(f) as im:
                    if max(im.size) > 2000 or f.stat().st_size > 400_000:
                        heavy.append((f.name, im.size, f.stat().st_size // 1024))
        self.assertEqual(heavy, [], f"resize these (longest side <= 1800px, < 400 KB): {heavy}")

    def test_form_has_no_third_party_scripts(self):
        """The questionnaire used jQuery from a CDN: when the CDN was blocked the 'next' buttons did nothing."""
        html = (PAGES / "form.html").read_text(encoding="utf8")
        self.assertNotIn("cdnjs.cloudflare.com", html)
        for js in re.findall(r'<script src="(js/[^"]+)"', html):
            self.assertTrue((PUBLIC / js).exists(), js)
        self.assertIn("js/vendor/jquery.min.js", html)

    def test_form_still_goes_to_whatsapp_if_saving_fails(self):
        html = (PAGES / "form.html").read_text(encoding="utf8")
        self.assertIn("goWhatsApp", html)
        self.assertIn(".catch(function ()", html)

    def test_pages_without_html_redirect(self):
        for short, target in (("/form", "/form.html"), ("/about", "/about.html"), ("/how-it-works", "/how-it-works.html")):
            r = self.client.get(short)
            self.assertEqual((r.status_code, r["Location"]), (301, target), short)
        r = self.client.get("/package?pkg=gold&weeks=12")
        self.assertEqual((r.status_code, r["Location"]), (301, "/package.html?pkg=gold&weeks=12"))

    def test_every_sitemap_url_works(self):
        import html as h
        sm = self.client.get("/sitemap.xml").content.decode()
        locs = re.findall(r"<loc>(.*?)</loc>", sm)
        self.assertGreaterEqual(len(locs), 3)
        for loc in locs:
            path = re.sub(r"^https?://[^/]+", "", h.unescape(loc))
            self.assertEqual(self.client.get(path).status_code, 200, path)
