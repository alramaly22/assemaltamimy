from django.urls import path, re_path
from django.views.generic import RedirectView

from . import seo, views

urlpatterns = [
    path("", views.page, {"name": "index"}),
    path("index.html", views.page, {"name": "index"}),
    path("about.html", views.page, {"name": "about"}),
    path("how-it-works.html", views.page, {"name": "how"}),
    path("package.html", views.page, {"name": "package"}),
    path("form2.html", views.page, {"name": "form2"}),
    path("calc.html", views.page, {"name": "calc"}),
    path("pricing.html", views.page, {"name": "pricing"}),
    path("PRICING.html", RedirectView.as_view(url="/pricing.html", permanent=True)),
    path("form.html", views.form_page),
    # people often type the address without ".html" (e.g. /form) -> send them to the real page, keeping ?pkg=...&weeks=...
    *[re_path(rf"^{n}/?$", RedirectView.as_view(url=f"/{n}.html", permanent=True, query_string=True))
      for n in ("form", "about", "package", "how-it-works", "payment-return")],
    path("robots.txt", seo.robots_txt),
    path("sitemap.xml", seo.sitemap_xml),
    path("payment-return.html", views.page, {"name": "payment_return"}),

    path("api/packages/", views.packages_api),
    path("api/payments/checkout/", views.checkout),
    path("api/payments/orders/<uuid:order_id>/status/", views.order_status),
    path("api/payments/orders/<uuid:order_id>/form/", views.form_submit),
    path("api/form/", views.form_submit_public),
    path("llms.txt", seo.llms_txt),
    # Fawaterk: a URL containing "_json" makes Fawaterk send the webhook as JSON.
    path("api/payments/fawaterk_webhook_json/", views.fawaterk_webhook),
    path("api/payments/fawaterk-webhook/", views.fawaterk_webhook),
]
