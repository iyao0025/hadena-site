from decimal import Decimal

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Category(models.Model):
    """Catégorie d'équipements ou solutions du Store Hadena."""

    name = models.CharField(max_length=100, verbose_name="Nom de la catégorie")
    slug = models.SlugField(max_length=120, unique=True, verbose_name="Identifiant URL")
    description = models.TextField(blank=True, verbose_name="Description métier")
    icon_name = models.CharField(
        max_length=50,
        default="cpu",
        verbose_name="Icône",
        help_text="Identifiant d'icône (server, laptop, wifi, printer, shield, battery, cpu)",
    )
    order = models.PositiveIntegerField(default=0, verbose_name="Ordre d'affichage")
    is_active = models.BooleanField(default=True, verbose_name="Publiée")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "Catégorie Store"
        verbose_name_plural = "Catégories Store"

    def __str__(self):
        return self.name


class Product(models.Model):
    """Produit ou équipement IT disponible à la commande ou en proforma."""

    STOCK_CHOICES = [
        ("in_stock", "En stock (Livraison 24-48h)"),
        ("on_order", "Sur commande (Délai 5-10j)"),
        ("out_of_stock", "Rupture temporaire"),
    ]

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products",
        verbose_name="Catégorie",
    )
    name = models.CharField(max_length=200, verbose_name="Désignation du matériel")
    slug = models.SlugField(max_length=220, unique=True, verbose_name="Identifiant URL")
    sku = models.CharField(max_length=50, unique=True, verbose_name="Référence SKU")
    brand = models.CharField(max_length=100, verbose_name="Marque / Constructeur")
    short_desc = models.CharField(max_length=300, verbose_name="Synthèse catalogue")
    technical_specs = models.TextField(
        verbose_name="Fiche technique détaillée",
        help_text="Une caractéristique par ligne au format 'Clé : Valeur' ou texte structuré.",
    )
    price = models.DecimalField(max_digits=12, decimal_places=0, verbose_name="Prix unitaire (FCFA)")
    promo_price = models.DecimalField(
        max_digits=12,
        decimal_places=0,
        null=True,
        blank=True,
        verbose_name="Prix promotionnel (FCFA)",
    )
    image = models.ImageField(
        upload_to="products/",
        null=True,
        blank=True,
        verbose_name="Photo du matériel",
    )
    stock_status = models.CharField(
        max_length=20,
        choices=STOCK_CHOICES,
        default="in_stock",
        verbose_name="Disponibilité",
    )
    delivery_delay = models.CharField(
        max_length=100,
        default="24h à 48h à Abidjan",
        verbose_name="Délai de livraison",
    )
    warranty = models.CharField(
        max_length=120,
        default="Garantie constructeur 1 à 3 ans",
        verbose_name="Garantie",
    )
    is_featured = models.BooleanField(default=False, verbose_name="Mis en avant")
    is_active = models.BooleanField(default=True, verbose_name="Visible sur le Store")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date d'ajout")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Dernière mise à jour")

    class Meta:
        ordering = ["-is_featured", "-created_at"]
        verbose_name = "Produit Store"
        verbose_name_plural = "Produits Store"

    def __str__(self):
        return f"{self.name} ({self.sku})"

    def get_absolute_url(self):
        return reverse("store:product_detail", kwargs={"slug": self.slug})

    @property
    def effective_price(self) -> Decimal:
        if self.promo_price and self.promo_price > 0 and self.promo_price < self.price:
            return self.promo_price
        return self.price

    @property
    def has_promo(self) -> bool:
        return bool(self.promo_price and self.promo_price > 0 and self.promo_price < self.price)

    @property
    def discount_percent(self) -> int:
        if not self.has_promo or self.price <= 0:
            return 0
        return int(round(((self.price - self.promo_price) / self.price) * 100))

    @property
    def specs_list(self):
        """Parse les spécifications en liste de tuples (label, valeur) pour affichage propre."""
        items = []
        for raw_line in (self.technical_specs or "").splitlines():
            line = raw_line.strip()
            if not line:
                continue
            if ":" in line:
                key, val = line.split(":", 1)
                items.append((key.strip(), val.strip()))
            else:
                items.append(("Caractéristique", line))
        return items


class CustomerProfile(models.Model):
    """Profil B2B étendu associé à un compte utilisateur client."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="customer_profile",
        verbose_name="Compte utilisateur",
    )
    company_name = models.CharField(max_length=150, blank=True, verbose_name="Entreprise / Institution")
    phone = models.CharField(max_length=30, verbose_name="Téléphone")
    rccm = models.CharField(max_length=60, blank=True, verbose_name="N° RCCM / Compte Contribuable")
    default_shipping_address = models.TextField(blank=True, verbose_name="Adresse de livraison par défaut")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Dernière mise à jour")

    class Meta:
        verbose_name = "Profil Client"
        verbose_name_plural = "Profils Clients"

    def __str__(self):
        label = self.company_name or self.user.get_full_name() or self.user.email
        return f"Client {label}"


class Order(models.Model):
    """Commande ferme ou Demande de Facture Proforma (Invité ou Client connecté)."""

    ORDER_TYPE_CHOICES = [
        ("proforma", "Demande de Facture Proforma"),
        ("direct_order", "Commande Ferme"),
    ]

    PAYMENT_METHOD_CHOICES = [
        ("delivery", "Paiement à la livraison (Espèces / Chèque certifié)"),
        ("bank_transfer", "Virement bancaire / Dépôt guichet"),
        ("mobile_money", "Paiement Mobile Money (Wave, MTN, Orange, Moov)"),
    ]

    STATUS_CHOICES = [
        ("pending", "Reçue / En attente"),
        ("confirmed", "Confirmée"),
        ("processing", "En préparation"),
        ("shipped", "En cours de livraison"),
        ("delivered", "Livrée"),
        ("cancelled", "Annulée"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
        verbose_name="Compte Client",
    )
    order_number = models.CharField(max_length=32, unique=True, db_index=True, verbose_name="N° de dossier")
    order_type = models.CharField(
        max_length=20,
        choices=ORDER_TYPE_CHOICES,
        default="direct_order",
        verbose_name="Type de dossier",
    )
    is_guest = models.BooleanField(default=True, verbose_name="Passée en invité")
    full_name = models.CharField(max_length=150, verbose_name="Nom complet du contact")
    company_name = models.CharField(max_length=150, blank=True, verbose_name="Entreprise / Institution")
    email = models.EmailField(db_index=True, verbose_name="Adresse e-mail")
    phone = models.CharField(max_length=30, verbose_name="Téléphone")
    shipping_address = models.TextField(verbose_name="Adresse et commune de livraison")
    payment_method = models.CharField(
        max_length=30,
        choices=PAYMENT_METHOD_CHOICES,
        default="delivery",
        verbose_name="Mode de règlement",
    )
    status = models.CharField(
        max_length=25,
        choices=STATUS_CHOICES,
        default="pending",
        db_index=True,
        verbose_name="Statut",
    )
    total_amount = models.DecimalField(max_digits=12, decimal_places=0, verbose_name="Montant total (FCFA)")
    customer_notes = models.TextField(blank=True, verbose_name="Instructions client")
    internal_notes = models.TextField(blank=True, verbose_name="Suivi commercial Hadena")
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name="Adresse IP")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name="Date de validation")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Dernière mise à jour")

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Commande Store"
        verbose_name_plural = "Commandes & Proformas Store"

    def __str__(self):
        return f"{self.order_number} - {self.full_name} ({self.total_amount} FCFA)"

    @classmethod
    def generate_order_number(cls, order_type: str) -> str:
        prefix = "PRO" if order_type == "proforma" else "CMD"
        year = timezone.now().year
        base_prefix = f"{prefix}-{year}-"
        last_order = (
            cls.objects.filter(order_number__startswith=base_prefix)
            .order_by("-order_number")
            .first()
        )
        next_seq = 1
        if last_order:
            try:
                next_seq = int(last_order.order_number.split("-")[-1]) + 1
            except (ValueError, IndexError):
                next_seq = cls.objects.filter(order_number__startswith=base_prefix).count() + 1
        return f"{base_prefix}{next_seq:04d}"

    @property
    def status_badge_class(self) -> str:
        mapping = {
            "pending": "bg-amber-100 text-amber-800 border-amber-200",
            "confirmed": "bg-sky-100 text-sky-800 border-sky-200",
            "processing": "bg-indigo-100 text-indigo-800 border-indigo-200",
            "shipped": "bg-purple-100 text-purple-800 border-purple-200",
            "delivered": "bg-emerald-100 text-emerald-800 border-emerald-200",
            "cancelled": "bg-rose-100 text-rose-800 border-rose-200",
        }
        return mapping.get(self.status, "bg-slate-100 text-slate-800 border-slate-200")


class OrderItem(models.Model):
    """Ligne d'article figée lors de la validation de la commande."""

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="Commande",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
        verbose_name="Produit catalogue",
    )
    product_name = models.CharField(max_length=200, verbose_name="Nom figé")
    sku = models.CharField(max_length=50, verbose_name="Référence SKU figée")
    unit_price = models.DecimalField(max_digits=12, decimal_places=0, verbose_name="Prix unitaire (FCFA)")
    quantity = models.PositiveIntegerField(default=1, verbose_name="Quantité")
    subtotal = models.DecimalField(max_digits=12, decimal_places=0, verbose_name="Sous-total (FCFA)")

    class Meta:
        verbose_name = "Ligne de commande"
        verbose_name_plural = "Lignes de commande"

    def __str__(self):
        return f"{self.quantity}x {self.product_name} ({self.order.order_number})"
