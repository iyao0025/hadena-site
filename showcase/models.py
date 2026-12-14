from django.conf import settings
from django.db import models
from django.templatetags.static import static
from django.utils import timezone


class ContactMessage(models.Model):
    """Stockage persistant des demandes de devis et messages de contact (Boîte de réception & Devis)."""

    SERVICE_CHOICES = [
        ("gouvernance", "Management & Gouvernance IT"),
        ("reseaux", "Systèmes & Réseaux"),
        ("securite", "Sécurité informatique"),
        ("audit", "Audit informatique"),
        ("maintenance", "Service Desk & Maintenance"),
        ("data_bi", "Data Analytics & BI"),
        ("web_mobile", "Applications Web & Mobile"),
        ("agence_digitale", "Agence Web & Digitale"),
        ("sur_mesure", "Solutions sur mesure"),
        ("produits", "Matériels & Logiciels"),
        ("formation", "Formation professionnelle"),
        ("autre", "Autre demande"),
    ]

    QUOTE_STATUS_CHOICES = [
        ("new", "Nouvelle"),
        ("in_review", "En étude"),
        ("quoted", "Devis envoyé"),
        ("accepted", "Acceptée"),
        ("rejected", "Refusée"),
    ]

    full_name = models.CharField(max_length=150, verbose_name="Nom complet")
    company = models.CharField(max_length=150, blank=True, verbose_name="Entreprise")
    email = models.EmailField(verbose_name="E-mail")
    phone = models.CharField(max_length=30, verbose_name="Téléphone")
    service = models.CharField(max_length=50, choices=SERVICE_CHOICES, verbose_name="Service concerné")
    message = models.TextField(verbose_name="Description du besoin")
    consent_gdpr = models.BooleanField(
        default=False,
        verbose_name="Consentement RGPD accordé",
        help_text="Consentement explicite au traitement des données personnelles",
    )
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        verbose_name="Adresse IP",
        help_text="Pour protection anti-abus et conformité de sécurité",
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de réception")
    is_processed = models.BooleanField(default=False, verbose_name="Traité")
    status = models.CharField(
        max_length=20,
        choices=QUOTE_STATUS_CHOICES,
        default="new",
        db_index=True,
        verbose_name="Statut du devis / dossier",
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_quotes",
        verbose_name="Attribué à",
    )
    notes = models.TextField(blank=True, verbose_name="Notes internes")

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Message de contact"
        verbose_name_plural = "Messages de contact & devis"

    def __str__(self):
        return f"{self.full_name} ({self.get_service_display()}) - {self.created_at.strftime('%d/%m/%Y %H:%M')}"

    @property
    def status_badge_class(self) -> str:
        mapping = {
            "new": "bg-sky-50 text-sky-700 border-sky-200",
            "in_review": "bg-amber-50 text-amber-800 border-amber-200",
            "quoted": "bg-indigo-50 text-indigo-700 border-indigo-200",
            "accepted": "bg-emerald-50 text-emerald-700 border-emerald-200",
            "rejected": "bg-rose-50 text-rose-700 border-rose-200",
        }
        return mapping.get(self.status, "bg-slate-100 text-slate-700 border-slate-200")


class SiteConfiguration(models.Model):
    """Configuration globale, SEO, identité et contenus éditables du site principal."""

    company_name = models.CharField(max_length=150, default="Hadena Limited", verbose_name="Nom de l'entreprise")
    company_tagline = models.CharField(
        max_length=200,
        default="Un monde au potentiel illimité",
        verbose_name="Slogan officiel",
    )
    logo = models.ImageField(
        upload_to="branding/",
        null=True,
        blank=True,
        verbose_name="Logo principal personnalisé",
        help_text="Laissez vide pour conserver le logo vectoriel SVG par défaut.",
    )
    manager_name = models.CharField(max_length=120, default="Aurore AGNERO", verbose_name="Nom de la Gérante")
    manager_role = models.CharField(max_length=120, default="Gérante", verbose_name="Fonction")
    contact_email = models.EmailField(default="info@hadena-limited.com", verbose_name="E-mail de contact")
    contact_phone_primary = models.CharField(
        max_length=40,
        default="+225 07 09 779 787",
        verbose_name="Téléphone principal",
    )
    contact_phone_secondary = models.CharField(
        max_length=40,
        default="+225 05 85 03 16 16",
        verbose_name="Téléphone secondaire",
    )
    whatsapp_number = models.CharField(
        max_length=30,
        default="2250709779787",
        verbose_name="Numéro WhatsApp (sans +)",
    )
    contact_address = models.CharField(
        max_length=255,
        default="Cocody Washington, Abidjan – Côte d'Ivoire",
        verbose_name="Adresse physique",
    )
    business_hours = models.CharField(
        max_length=120,
        default="Lun - Ven : 08h30 - 17h30",
        verbose_name="Horaires d'ouverture",
    )
    facebook_url = models.URLField(
        default="https://www.facebook.com/hadena.limited",
        verbose_name="Page Facebook",
    )
    linkedin_url = models.URLField(
        default="https://www.linkedin.com/company/hadena-limited",
        verbose_name="Page LinkedIn",
    )
    default_meta_title = models.CharField(
        max_length=180,
        default="Hadena Limited | Services informatiques & Solutions IT à Abidjan",
        verbose_name="Titre SEO par défaut",
    )
    default_meta_description = models.TextField(
        default="Conseil, infrastructures, sécurité, data et développement : Hadena Limited, votre partenaire IT en Côte d’Ivoire.",
        verbose_name="Meta Description SEO par défaut",
    )
    home_hero_subtitle = models.TextField(
        default=(
            "Hadena Limited conçoit, déploie et maintient les infrastructures, applications et solutions "
            "de données qui font avancer les entreprises ivoiriennes. Rêvez grand : nous nous occupons de la technologie."
        ),
        verbose_name="Texte d'accroche Hero (Accueil)",
    )
    about_section_title = models.CharField(
        max_length=255,
        default="Une équipe d'experts passionnés au service de votre performance",
        verbose_name="Titre section Qui sommes-nous (Accueil)",
    )
    about_section_paragraph1 = models.TextField(
        default=(
            "Basée à Abidjan, Hadena Limited est une entreprise spécialisée en informatique. Nous concevons, "
            "mettons en œuvre et maintenons des systèmes d'information et des équipements informatiques adaptés "
            "aux besoins réels de nos clients."
        ),
        verbose_name="Paragraphe 1 Qui sommes-nous",
    )
    about_section_paragraph2 = models.TextField(
        default=(
            "Notre conviction : la technologie doit être un levier de croissance, pas une contrainte. "
            "C'est pourquoi chaque projet commence par l'écoute et se termine par des résultats mesurables."
        ),
        verbose_name="Paragraphe 2 Qui sommes-nous",
    )
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Dernière modification")

    class Meta:
        verbose_name = "Configuration du site"
        verbose_name_plural = "Configuration du site"

    def __str__(self):
        return f"Configuration — {self.company_name}"

    @classmethod
    def get_solo(cls):
        obj = cls.objects.first()
        if obj is None:
            obj = cls.objects.create()
        return obj


class ServiceItem(models.Model):
    """Service IT administrable depuis le Dashboard (Ajouter, modifier, publier ou masquer)."""

    FAMILY_CHOICES = [
        ("conseil_audit", "Conseil & Audit"),
        ("infrastructure_securite", "Infrastructures & Sécurité"),
        ("data_dev", "Data & Développement"),
        ("solutions_sur_mesure", "Solutions d'Entreprise"),
    ]

    ICON_CHOICES = [
        ("compass", "Boussole (Gouvernance)"),
        ("server", "Serveur (Systèmes & Réseaux)"),
        ("shield-check", "Bouclier (Sécurité)"),
        ("file-search", "Audit / Recherche"),
        ("headset", "Support / Service Desk"),
        ("barchart-3", "Graphique (Data & BI)"),
        ("code-2", "Code (Apps Web & Mobile)"),
        ("globe", "Globe (Agence Digitale)"),
        ("cpu", "Processeur (Sur mesure)"),
    ]

    slug_id = models.SlugField(max_length=60, unique=True, verbose_name="Identifiant ancre / formulaire")
    slug = models.SlugField(max_length=120, unique=True, verbose_name="Slug URL")
    title = models.CharField(max_length=160, verbose_name="Titre du service")
    short_desc = models.TextField(verbose_name="Présentation courte")
    full_desc = models.TextField(verbose_name="Présentation complète")
    icon = models.CharField(max_length=40, choices=ICON_CHOICES, default="cpu", verbose_name="Icône")
    family = models.CharField(max_length=40, choices=FAMILY_CHOICES, default="conseil_audit", verbose_name="Famille / Pôle")
    family_label = models.CharField(max_length=80, default="Conseil & Audit", verbose_name="Libellé du pôle")
    action_label = models.CharField(max_length=120, default="En savoir plus", verbose_name="Libellé du bouton")
    image_filename = models.CharField(max_length=120, blank=True, default="gouvernance.webp", verbose_name="Image statique par défaut")
    image_file = models.ImageField(upload_to="services/", null=True, blank=True, verbose_name="Image personnalisée")
    is_highlight = models.BooleanField(default=False, verbose_name="Carte mise en avant (sombre)")
    tech_badges_text = models.CharField(
        max_length=300,
        blank=True,
        verbose_name="Badges technologiques (séparés par des virgules)",
    )
    deliverables_text = models.TextField(
        blank=True,
        verbose_name="Livrables & engagements (1 par ligne)",
    )
    order = models.PositiveIntegerField(default=0, verbose_name="Ordre d'affichage")
    is_published = models.BooleanField(default=True, verbose_name="Publié sur le site")

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Service IT"
        verbose_name_plural = "Services IT"

    def __str__(self):
        return self.title

    @property
    def image_url(self) -> str:
        if self.image_file:
            return self.image_file.url
        fname = self.image_filename or "gouvernance.webp"
        return static(f"img/services/{fname}")

    @property
    def tech_badges(self):
        return [b.strip() for b in (self.tech_badges_text or "").split(",") if b.strip()]

    @property
    def deliverables(self):
        return [d.strip() for d in (self.deliverables_text or "").splitlines() if d.strip()]


class ClientReference(models.Model):
    """Référence client / partenaire affichée sur le site public."""

    name = models.CharField(max_length=150, verbose_name="Nom du client / partenaire")
    sector = models.CharField(max_length=120, blank=True, verbose_name="Secteur d'activité")
    description = models.TextField(blank=True, verbose_name="Description de l'accompagnement")
    logo_filename = models.CharField(max_length=150, blank=True, verbose_name="Nom fichier logo statique")
    logo_image = models.ImageField(upload_to="references/", null=True, blank=True, verbose_name="Logo client uploadé")
    website_url = models.URLField(blank=True, verbose_name="Site web client (optionnel)")
    order = models.PositiveIntegerField(default=0, verbose_name="Ordre d'affichage")
    is_active = models.BooleanField(default=True, verbose_name="Publié sur le site")

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "Référence client"
        verbose_name_plural = "Références clients"

    def __str__(self):
        return self.name

    @property
    def logo_url(self) -> str:
        if self.logo_image:
            return self.logo_image.url
        if self.logo_filename:
            return static(f"img/clients/{self.logo_filename}")
        return ""


class MediaAsset(models.Model):
    """Médiathèque centralisée pour images, logos et documents du Dashboard."""

    CATEGORY_CHOICES = [
        ("image", "Image / Visuel"),
        ("document", "Document / PDF"),
        ("logo", "Logo / Identité"),
        ("other", "Autre fichier"),
    ]

    title = models.CharField(max_length=160, verbose_name="Titre du média")
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default="image", verbose_name="Catégorie")
    file = models.FileField(upload_to="media_library/", verbose_name="Fichier")
    description = models.CharField(max_length=255, blank=True, verbose_name="Description / Texte alternatif")
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Ajouté par",
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date d'ajout")

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Média"
        verbose_name_plural = "Médiathèque"

    def __str__(self):
        return self.title

    @property
    def is_image(self) -> bool:
        name = (self.file.name or "").lower()
        return name.endswith((".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"))

    @property
    def file_size_kb(self) -> int:
        try:
            return max(1, round(self.file.size / 1024))
        except Exception:
            return 0


class SitePageContent(models.Model):
    """Gestion des textes, titres et métadonnées SEO des pages du site vitrine."""

    page_key = models.SlugField(max_length=50, unique=True, verbose_name="Clé technique")
    title = models.CharField(max_length=150, verbose_name="Nom de la page")
    permalink = models.CharField(max_length=120, verbose_name="URL publique")
    hero_badge = models.CharField(max_length=120, blank=True, verbose_name="Badge d'en-tête")
    hero_title = models.CharField(max_length=200, blank=True, verbose_name="Titre principal (H1)")
    hero_subtitle = models.TextField(blank=True, verbose_name="Sous-titre / Introduction")
    meta_title = models.CharField(max_length=180, blank=True, verbose_name="Titre SEO (Balise title)")
    meta_description = models.TextField(blank=True, verbose_name="Meta Description SEO")
    is_published = models.BooleanField(default=True, verbose_name="Publiée")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Dernière modification")

    class Meta:
        ordering = ["id"]
        verbose_name = "Page du site"
        verbose_name_plural = "Pages du site"

    def __str__(self):
        return f"{self.title} ({self.permalink})"


class DailySiteStat(models.Model):
    """Statistiques journalières réelles (Visiteurs & Demandes de devis)."""

    date = models.DateField(unique=True, default=timezone.localdate, db_index=True)
    visitors_count = models.PositiveIntegerField(default=0)
    quotes_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-date"]
        verbose_name = "Statistique journalière"
        verbose_name_plural = "Statistiques journalières"

    def __str__(self):
        return f"{self.date} : {self.visitors_count} visiteurs, {self.quotes_count} devis"


class ActivityLog(models.Model):
    """Journal d'activités récentes du Dashboard Hadena."""

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    actor_name = models.CharField(max_length=120, default="Système")
    module = models.CharField(max_length=60)
    action = models.CharField(max_length=200)
    target_label = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Journal d'activité"
        verbose_name_plural = "Journal d'activités"

    def __str__(self):
        return f"[{self.module}] {self.action} — {self.actor_name}"

    @classmethod
    def log(cls, request, module: str, action: str, target_label: str = ""):
        user = request.user if request and getattr(request, "user", None) and request.user.is_authenticated else None
        actor_name = (user.get_full_name() or user.username) if user else "Visiteur / Site Web"
        cls.objects.create(
            actor=user,
            actor_name=actor_name[:120],
            module=module[:60],
            action=action[:200],
            target_label=target_label[:200],
        )


class DashboardNotificationRead(models.Model):
    """Mémorise les notifications lues par chaque administrateur du Dashboard."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="read_dashboard_notifications",
    )
    notif_key = models.CharField(max_length=80, db_index=True)
    read_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "notif_key")
        verbose_name = "Notification lue"
        verbose_name_plural = "Notifications lues"

    def __str__(self):
        return f"{self.user_id}:{self.notif_key}"


class TrainingModule(models.Model):
    """Module de formation professionnelle administrable via le Dashboard CMS."""

    PROFILE_CHOICES = [
        ("collaborateurs", "Collaborateurs & Utilisateurs"),
        ("techniciens", "Techniciens & Admins"),
        ("managers", "Managers & Décideurs"),
    ]

    BADGE_COLOR_CHOICES = [
        ("emerald", "Émeraude"),
        ("rose", "Rose"),
        ("amber", "Ambre"),
        ("sky", "Bleu ciel"),
        ("indigo", "Indigo"),
        ("purple", "Violet"),
    ]

    slug_id = models.SlugField(max_length=80, unique=True, verbose_name="Identifiant technique")
    title = models.CharField(max_length=180, verbose_name="Titre du module")
    short_desc = models.TextField(verbose_name="Présentation courte")
    icon = models.CharField(max_length=40, default="sparkles", verbose_name="Icône")
    badge_color = models.CharField(
        max_length=20,
        choices=BADGE_COLOR_CHOICES,
        default="sky",
        verbose_name="Couleur badge",
    )
    profile = models.CharField(max_length=30, choices=PROFILE_CHOICES, default="collaborateurs", verbose_name="Profil cible")
    profile_label = models.CharField(max_length=80, default="Collaborateurs", verbose_name="Libellé profil")
    duration = models.CharField(max_length=80, default="2 à 3 jours (14h à 21h)", verbose_name="Durée détaillée")
    duration_badge = models.CharField(max_length=40, default="2 à 3 jours", verbose_name="Badge durée")
    level = models.CharField(max_length=60, default="Tous niveaux", verbose_name="Niveau")
    level_bars = models.PositiveSmallIntegerField(default=1, verbose_name="Barres niveau (1 à 3)")
    target_audience = models.CharField(max_length=220, blank=True, verbose_name="Public cible")
    format = models.CharField(max_length=120, default="Intra ou Inter-entreprises", verbose_name="Format")
    price_hint = models.CharField(max_length=120, default="Sur devis / Tarif groupe", verbose_name="Indication tarifaire")
    objectives_text = models.TextField(
        blank=True,
        verbose_name="Objectifs pédagogiques (1 par ligne)",
    )
    prerequisites = models.CharField(max_length=220, default="Aucun prérequis spécifique.", verbose_name="Prérequis")
    course_outline_text = models.TextField(
        blank=True,
        verbose_name="Programme détaillé (1 module par ligne)",
    )
    cert_deliverable = models.CharField(
        max_length=200,
        default="Attestation nominative Hadena Limited",
        verbose_name="Livrable / Certification",
    )
    order = models.PositiveIntegerField(default=0, verbose_name="Ordre d'affichage")
    is_active = models.BooleanField(default=True, verbose_name="Publiée")

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Module de formation"
        verbose_name_plural = "Modules de formation"

    def __str__(self):
        return self.title

    @property
    def id_key(self):
        return self.slug_id

    @property
    def objectives(self):
        return [line.strip() for line in (self.objectives_text or "").splitlines() if line.strip()]

    @property
    def course_outline(self):
        return [line.strip() for line in (self.course_outline_text or "").splitlines() if line.strip()]


class TrainingSession(models.Model):
    """Session inter-entreprises planifiée administrable via le Dashboard CMS."""

    STATUS_CHOICES = [
        ("Inscriptions ouvertes", "Inscriptions ouvertes"),
        ("Dernières places", "Dernières places"),
        ("Complet", "Complet"),
    ]

    course = models.CharField(max_length=200, verbose_name="Intitulé de la formation")
    date = models.CharField(max_length=100, verbose_name="Dates / Période")
    duration = models.CharField(max_length=60, verbose_name="Durée")
    location = models.CharField(max_length=120, default="Abidjan (Cocody)", verbose_name="Lieu")
    seats = models.CharField(max_length=60, default="5 places disponibles", verbose_name="Places disponibles")
    status = models.CharField(
        max_length=40,
        choices=STATUS_CHOICES,
        default="Inscriptions ouvertes",
        verbose_name="Statut",
    )
    order = models.PositiveIntegerField(default=0, verbose_name="Ordre d'affichage")
    is_active = models.BooleanField(default=True, verbose_name="Visible sur le site")

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Session de formation"
        verbose_name_plural = "Sessions de formation"

    def __str__(self):
        return f"{self.course} — {self.date}"
