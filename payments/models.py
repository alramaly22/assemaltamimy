import uuid
from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models


class Package(models.Model):
    """A sellable plan (code + duration). Price/currency are edited from Django Admin."""

    CODE_CHOICES = [
        ("gold", "Gold"),
        ("vip", "VIP"),
        ("nutrition", "Nutrition only"),
        ("training", "Training only"),
    ]
    CURRENCY_CHOICES = [("EGP", "EGP"), ("SAR", "SAR")]

    code = models.CharField(
        max_length=20, choices=CODE_CHOICES,
        help_text="Which plan this is on the website (the site has a design for each code).",
    )
    name = models.CharField("Package name", max_length=120)
    weeks = models.PositiveSmallIntegerField("Duration (weeks)")
    price = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(Decimal("0.01"))],
        help_text="Leave empty = price not set yet (online payment is disabled for this package).",
    )
    old_price = models.DecimalField(
        "Price before discount", max_digits=10, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(Decimal("0.01"))],
        help_text="Optional. Shown crossed-out with a 'save X' badge. Display only: customers are always charged 'Price'.",
    )
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default="EGP")
    payment_link = models.URLField(
        "Fawaterk payment link", max_length=500, blank=True,
        help_text="The Fawaterk payment link for this package (https). The 'Subscribe' button on the package page opens it. "
                  "Empty = the button is disabled.",
    )
    description = models.TextField(blank=True)
    is_active = models.BooleanField("Active (can be purchased)", default=True)
    is_visible = models.BooleanField("Visible on website", default=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "code", "weeks"]
        constraints = [models.UniqueConstraint(fields=["code", "weeks"], name="uniq_package_code_weeks")]

    def __str__(self):
        return f"{self.name} – {self.weeks}w"

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.payment_link and not self.payment_link.lower().startswith("https://"):
            raise ValidationError({"payment_link": "The payment link must start with https://"})
        if self.old_price is not None and (self.price is None or self.old_price <= self.price):
            raise ValidationError({"old_price": "Price before discount must be higher than the price."})

    @property
    def discount(self):
        if self.price and self.old_price and self.old_price > self.price:
            return self.old_price - self.price
        return None

    @property
    def purchasable(self):
        return bool(self.is_active and self.price and self.price > 0)

    @property
    def link(self):
        """Payment link to show on the website (None = not available)."""
        return self.payment_link if (self.is_active and self.payment_link.lower().startswith("https://")) else None


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PAID = "PAID", "Paid"
        FAILED = "FAILED", "Failed"
        CANCELLED = "CANCELLED", "Cancelled"

    # Unguessable id used in URLs (never the integer pk).
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    package = models.ForeignKey(Package, on_delete=models.PROTECT, related_name="orders")

    # Snapshot taken on the SERVER when the order is created. The browser never sends these.
    package_name = models.CharField(max_length=120)
    weeks = models.PositiveSmallIntegerField()
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3)

    customer_name = models.CharField(max_length=150)
    customer_email = models.EmailField()
    customer_phone = models.CharField(max_length=30)

    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING, db_index=True)

    gateway_invoice_id = models.CharField(max_length=100, blank=True, db_index=True)
    gateway_invoice_key = models.CharField(max_length=200, blank=True)
    payment_url = models.URLField(max_length=1000, blank=True)
    gateway_error = models.CharField(max_length=300, blank=True)
    last_checked_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Order {self.public_id} [{self.status}]"

    @property
    def is_paid(self):
        return self.status == self.Status.PAID


class FormSubmission(models.Model):
    """Answers of the questionnaire. People reach the form after paying on Fawaterk's own page,
    so a submission is normally standalone (no order); `order` is only set by the legacy order-based flow."""

    order = models.OneToOneField(Order, null=True, blank=True, on_delete=models.CASCADE, related_name="submission")
    name = models.CharField(max_length=150, blank=True)
    email = models.EmailField(blank=True)
    package_label = models.CharField(max_length=160, blank=True)   # "Package chosen in form"
    data = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Form {self.pk} – {self.name or 'no name'}"


class WebhookEvent(models.Model):
    """Every webhook we receive. `event_key` is unique => the same event is never processed twice."""

    event_key = models.CharField(max_length=200, unique=True)
    event_type = models.CharField(max_length=20)
    order = models.ForeignKey(Order, null=True, blank=True, on_delete=models.SET_NULL, related_name="webhook_events")
    signature_valid = models.BooleanField(default=False)
    processed = models.BooleanField(default=False)
    note = models.CharField(max_length=300, blank=True)
    payload = models.JSONField(default=dict)  # signature fields are stripped before saving
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-received_at"]

    def __str__(self):
        return f"{self.event_type} {self.event_key}"
