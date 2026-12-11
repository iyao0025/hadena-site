from django import forms
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from showcase.models import (
    ClientReference,
    ContactMessage,
    MediaAsset,
    ServiceItem,
    SiteConfiguration,
    SitePageContent,
    TrainingModule,
    TrainingSession,
)
from store.models import Category, Order, Product

User = get_user_model()

INPUT_CSS = "input input-bordered w-full bg-white text-slate-900 border-slate-200 focus:border-primary focus:outline-hidden text-sm rounded-xl"
TEXTAREA_CSS = "textarea textarea-bordered w-full bg-white text-slate-900 border-slate-200 focus:border-primary focus:outline-hidden text-sm rounded-xl"
SELECT_CSS = "select select-bordered w-full bg-white text-slate-900 border-slate-200 focus:border-primary focus:outline-hidden text-sm rounded-xl"
FILE_CSS = "file-input file-input-bordered w-full bg-white text-slate-900 border-slate-200 text-sm rounded-xl"


class DashboardLoginForm(forms.Form):
    """Authentification dédiée pour le Back-Office Hadena (username ou email)."""

    identifier = forms.CharField(
        label="Identifiant ou E-mail professionnel",
        widget=forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "admin ou nom@hadena-limited.com"}),
    )
    password = forms.CharField(
        label="Mot de passe",
        widget=forms.PasswordInput(attrs={"class": INPUT_CSS, "placeholder": "Mot de passe"}),
    )

    def clean(self):
        cleaned = super().clean()
        ident = (cleaned.get("identifier") or "").strip()
        pwd = cleaned.get("password") or ""
        if ident and pwd:
            user_obj = (
                User.objects.filter(username__iexact=ident).first() or User.objects.filter(email__iexact=ident).first()
            )
            if not user_obj:
                raise ValidationError("Identifiants incorrects.")
            user = authenticate(username=user_obj.username, password=pwd)
            if user is None:
                raise ValidationError("Identifiants incorrects.")
            if not user.is_active or not user.is_staff:
                raise ValidationError("Ce compte ne dispose pas des droits d'accès au Dashboard Hadena.")
            cleaned["user"] = user
        return cleaned


class OrderStatusUpdateForm(forms.ModelForm):
    """Mise à jour du statut d'une commande et suivi interne."""

    notify_customer = forms.BooleanField(
        required=False,
        initial=True,
        label="Notifier le client par e-mail lors du changement de statut",
    )

    class Meta:
        model = Order
        fields = ["status", "internal_notes"]
        widgets = {
            "status": forms.Select(attrs={"class": SELECT_CSS}),
            "internal_notes": forms.Textarea(
                attrs={
                    "class": TEXTAREA_CSS,
                    "rows": 3,
                    "placeholder": "Notes internes de préparation, appel client ou suivi livraison...",
                }
            ),
        }


class ProductForm(forms.ModelForm):
    """Formulaire de création/modification d'un produit Store."""

    class Meta:
        model = Product
        fields = [
            "category",
            "name",
            "slug",
            "sku",
            "brand",
            "short_desc",
            "technical_specs",
            "price",
            "promo_price",
            "image",
            "stock_status",
            "delivery_delay",
            "warranty",
            "is_featured",
            "is_active",
        ]
        widgets = {
            "category": forms.Select(attrs={"class": SELECT_CSS}),
            "name": forms.TextInput(attrs={"class": INPUT_CSS}),
            "slug": forms.TextInput(attrs={"class": INPUT_CSS}),
            "sku": forms.TextInput(attrs={"class": INPUT_CSS}),
            "brand": forms.TextInput(attrs={"class": INPUT_CSS}),
            "short_desc": forms.TextInput(attrs={"class": INPUT_CSS}),
            "technical_specs": forms.Textarea(attrs={"class": TEXTAREA_CSS, "rows": 5}),
            "price": forms.NumberInput(attrs={"class": INPUT_CSS}),
            "promo_price": forms.NumberInput(attrs={"class": INPUT_CSS}),
            "image": forms.ClearableFileInput(attrs={"class": FILE_CSS}),
            "stock_status": forms.Select(attrs={"class": SELECT_CSS}),
            "delivery_delay": forms.TextInput(attrs={"class": INPUT_CSS}),
            "warranty": forms.TextInput(attrs={"class": INPUT_CSS}),
        }


class CategoryForm(forms.ModelForm):
    """Création d'une catégorie Store."""

    class Meta:
        model = Category
        fields = ["name", "slug", "description", "icon_name", "order", "is_active"]
        widgets = {
            "name": forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "Ex : Réseaux & Sécurité"}),
            "slug": forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "reseaux-securite"}),
            "description": forms.Textarea(attrs={"class": TEXTAREA_CSS, "rows": 2}),
            "icon_name": forms.Select(
                choices=[
                    ("laptop", "Ordinateur / Laptop"),
                    ("server", "Serveur / Stockage"),
                    ("wifi", "Réseau / Wi-Fi"),
                    ("printer", "Imprimante / Périphérique"),
                    ("shield", "Sécurité / Logiciel"),
                    ("cpu", "Composant / Matériel"),
                ],
                attrs={"class": SELECT_CSS},
            ),
            "order": forms.NumberInput(attrs={"class": INPUT_CSS}),
        }


class MessageUpdateForm(forms.ModelForm):
    """Traitement et annotation d'un message client reçu via le site."""

    class Meta:
        model = ContactMessage
        fields = ["is_processed", "notes"]
        widgets = {
            "notes": forms.Textarea(
                attrs={
                    "class": TEXTAREA_CSS,
                    "rows": 4,
                    "placeholder": "Compte-rendu d'appel, suite donnée au prospect...",
                }
            ),
        }


class QuoteManageForm(forms.ModelForm):
    """Gestion commerciale d'une demande de devis : statut, attribution et notes."""

    class Meta:
        model = ContactMessage
        fields = ["status", "assigned_to", "is_processed", "notes"]
        widgets = {
            "status": forms.Select(attrs={"class": SELECT_CSS}),
            "assigned_to": forms.Select(attrs={"class": SELECT_CSS}),
            "notes": forms.Textarea(
                attrs={
                    "class": TEXTAREA_CSS,
                    "rows": 4,
                    "placeholder": "Détails du devis envoyé, budget estimé, suivi commercial...",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["assigned_to"].queryset = User.objects.filter(is_staff=True, is_active=True).order_by(
            "first_name", "username"
        )
        self.fields["assigned_to"].empty_label = "— Non attribuée —"


class SiteConfigurationForm(forms.ModelForm):
    """Paramétrage global du site principal, logo, SEO et contenus éditables."""

    reset_logo = forms.BooleanField(
        required=False,
        label="Réinitialiser au logo SVG Hadena par défaut",
    )

    class Meta:
        model = SiteConfiguration
        fields = [
            "company_name",
            "company_tagline",
            "logo",
            "manager_name",
            "manager_role",
            "contact_email",
            "contact_phone_primary",
            "contact_phone_secondary",
            "whatsapp_number",
            "contact_address",
            "business_hours",
            "facebook_url",
            "linkedin_url",
            "default_meta_title",
            "default_meta_description",
            "home_hero_subtitle",
            "about_section_title",
            "about_section_paragraph1",
            "about_section_paragraph2",
        ]
        widgets = {
            "company_name": forms.TextInput(attrs={"class": INPUT_CSS}),
            "company_tagline": forms.TextInput(attrs={"class": INPUT_CSS}),
            "logo": forms.ClearableFileInput(attrs={"class": FILE_CSS}),
            "manager_name": forms.TextInput(attrs={"class": INPUT_CSS}),
            "manager_role": forms.TextInput(attrs={"class": INPUT_CSS}),
            "contact_email": forms.EmailInput(attrs={"class": INPUT_CSS}),
            "contact_phone_primary": forms.TextInput(attrs={"class": INPUT_CSS}),
            "contact_phone_secondary": forms.TextInput(attrs={"class": INPUT_CSS}),
            "whatsapp_number": forms.TextInput(attrs={"class": INPUT_CSS}),
            "contact_address": forms.TextInput(attrs={"class": INPUT_CSS}),
            "business_hours": forms.TextInput(attrs={"class": INPUT_CSS}),
            "facebook_url": forms.URLInput(attrs={"class": INPUT_CSS}),
            "linkedin_url": forms.URLInput(attrs={"class": INPUT_CSS}),
            "default_meta_title": forms.TextInput(attrs={"class": INPUT_CSS}),
            "default_meta_description": forms.Textarea(attrs={"class": TEXTAREA_CSS, "rows": 2}),
            "home_hero_subtitle": forms.Textarea(attrs={"class": TEXTAREA_CSS, "rows": 3}),
            "about_section_title": forms.TextInput(attrs={"class": INPUT_CSS}),
            "about_section_paragraph1": forms.Textarea(attrs={"class": TEXTAREA_CSS, "rows": 3}),
            "about_section_paragraph2": forms.Textarea(attrs={"class": TEXTAREA_CSS, "rows": 3}),
        }


class ServiceItemForm(forms.ModelForm):
    """Formulaire d'ajout ou de modification d'un service IT."""

    class Meta:
        model = ServiceItem
        fields = [
            "slug_id",
            "slug",
            "title",
            "short_desc",
            "full_desc",
            "icon",
            "family",
            "family_label",
            "action_label",
            "image_filename",
            "image_file",
            "is_highlight",
            "tech_badges_text",
            "deliverables_text",
            "order",
            "is_published",
        ]
        widgets = {
            "slug_id": forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "Ex : cloud-devops"}),
            "slug": forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "Ex : cloud-devops"}),
            "title": forms.TextInput(attrs={"class": INPUT_CSS}),
            "short_desc": forms.Textarea(attrs={"class": TEXTAREA_CSS, "rows": 2}),
            "full_desc": forms.Textarea(attrs={"class": TEXTAREA_CSS, "rows": 4}),
            "icon": forms.Select(attrs={"class": SELECT_CSS}),
            "family": forms.Select(attrs={"class": SELECT_CSS}),
            "family_label": forms.TextInput(attrs={"class": INPUT_CSS}),
            "action_label": forms.TextInput(attrs={"class": INPUT_CSS}),
            "image_filename": forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "Ex : management_gouvernance_it.jpg"}),
            "image_file": forms.ClearableFileInput(attrs={"class": FILE_CSS}),
            "tech_badges_text": forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "ISO 27001, Fortinet, VMware..."}),
            "deliverables_text": forms.Textarea(attrs={"class": TEXTAREA_CSS, "rows": 4}),
            "order": forms.NumberInput(attrs={"class": INPUT_CSS}),
        }


class ClientReferenceForm(forms.ModelForm):
    """Ajout ou modification d'une référence client affichée sur le site."""

    class Meta:
        model = ClientReference
        fields = [
            "name",
            "sector",
            "description",
            "logo_filename",
            "logo_image",
            "website_url",
            "order",
            "is_active",
        ]
        widgets = {
            "name": forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "Ex : Société Générale CI"}),
            "sector": forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "Ex : Banque & Finance"}),
            "description": forms.Textarea(attrs={"class": TEXTAREA_CSS, "rows": 3}),
            "logo_filename": forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "Ex : quartz.png (fichier dans static/img/clients/)"}),
            "logo_image": forms.ClearableFileInput(attrs={"class": FILE_CSS}),
            "website_url": forms.URLInput(attrs={"class": INPUT_CSS, "placeholder": "https://..."}),
            "order": forms.NumberInput(attrs={"class": INPUT_CSS}),
        }


class MediaAssetForm(forms.ModelForm):
    """Téléversement d'une image, document ou logo dans la médiathèque."""

    class Meta:
        model = MediaAsset
        fields = ["title", "category", "file", "description"]
        widgets = {
            "title": forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "Titre descriptif du média"}),
            "category": forms.Select(attrs={"class": SELECT_CSS}),
            "file": forms.ClearableFileInput(attrs={"class": FILE_CSS}),
            "description": forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "Notes ou alt text (optionnel)"}),
        }


class SitePageContentForm(forms.ModelForm):
    """Édition des textes, bandeaux hero et balises SEO d'une page du site."""

    class Meta:
        model = SitePageContent
        fields = [
            "title",
            "permalink",
            "hero_badge",
            "hero_title",
            "hero_subtitle",
            "meta_title",
            "meta_description",
            "is_published",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": INPUT_CSS}),
            "permalink": forms.TextInput(attrs={"class": INPUT_CSS}),
            "hero_badge": forms.TextInput(attrs={"class": INPUT_CSS}),
            "hero_title": forms.TextInput(attrs={"class": INPUT_CSS}),
            "hero_subtitle": forms.Textarea(attrs={"class": TEXTAREA_CSS, "rows": 3}),
            "meta_title": forms.TextInput(attrs={"class": INPUT_CSS}),
            "meta_description": forms.Textarea(attrs={"class": TEXTAREA_CSS, "rows": 2}),
        }


class AdminUserCreateForm(forms.ModelForm):
    """Création d'un compte collaborateur ou administrateur du Back-Office."""

    password = forms.CharField(
        label="Mot de passe",
        widget=forms.PasswordInput(attrs={"class": INPUT_CSS, "placeholder": "Minimum 10 caractères"}),
    )
    password_confirm = forms.CharField(
        label="Confirmer le mot de passe",
        widget=forms.PasswordInput(attrs={"class": INPUT_CSS, "placeholder": "Répétez le mot de passe"}),
    )

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "is_staff", "is_superuser", "is_active"]
        widgets = {
            "username": forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "identifiant"}),
            "first_name": forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "Prénom"}),
            "last_name": forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "Nom"}),
            "email": forms.EmailInput(attrs={"class": INPUT_CSS, "placeholder": "prenom.nom@hadena.net"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["is_staff"].initial = True

    def clean(self):
        cleaned = super().clean()
        pwd = cleaned.get("password") or ""
        pwd2 = cleaned.get("password_confirm") or ""
        if pwd and pwd != pwd2:
            self.add_error("password_confirm", "Les deux mots de passe ne correspondent pas.")
        if pwd:
            validate_password(pwd)
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user


class AdminUserEditForm(forms.ModelForm):
    """Modification d'un collaborateur et de ses permissions d'accès."""

    new_password = forms.CharField(
        required=False,
        label="Nouveau mot de passe (optionnel)",
        widget=forms.PasswordInput(attrs={"class": INPUT_CSS, "placeholder": "Laisser vide pour conserver l'actuel"}),
    )

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "is_staff", "is_superuser", "is_active"]
        widgets = {
            "first_name": forms.TextInput(attrs={"class": INPUT_CSS}),
            "last_name": forms.TextInput(attrs={"class": INPUT_CSS}),
            "email": forms.EmailInput(attrs={"class": INPUT_CSS}),
        }

    def clean_new_password(self):
        pwd = self.cleaned_data.get("new_password") or ""
        if pwd:
            validate_password(pwd, user=self.instance)
        return pwd

    def save(self, commit=True):
        user = super().save(commit=False)
        pwd = self.cleaned_data.get("new_password")
        if pwd:
            user.set_password(pwd)
        if commit:
            user.save()
        return user


class TrainingModuleForm(forms.ModelForm):
    """Édition d'un module de formation affiché sur /formation/."""

    class Meta:
        model = TrainingModule
        fields = [
            "slug_id",
            "title",
            "short_desc",
            "profile",
            "profile_label",
            "badge_color",
            "duration",
            "duration_badge",
            "level",
            "level_bars",
            "target_audience",
            "format",
            "price_hint",
            "objectives_text",
            "prerequisites",
            "course_outline_text",
            "cert_deliverable",
            "order",
            "is_active",
        ]
        widgets = {
            "slug_id": forms.TextInput(attrs={"class": INPUT_CSS}),
            "title": forms.TextInput(attrs={"class": INPUT_CSS}),
            "short_desc": forms.Textarea(attrs={"class": TEXTAREA_CSS, "rows": 2}),
            "profile": forms.Select(attrs={"class": SELECT_CSS}),
            "profile_label": forms.TextInput(attrs={"class": INPUT_CSS}),
            "badge_color": forms.Select(attrs={"class": SELECT_CSS}),
            "duration": forms.TextInput(attrs={"class": INPUT_CSS}),
            "duration_badge": forms.TextInput(attrs={"class": INPUT_CSS}),
            "level": forms.TextInput(attrs={"class": INPUT_CSS}),
            "level_bars": forms.NumberInput(attrs={"class": INPUT_CSS, "min": 1, "max": 3}),
            "target_audience": forms.TextInput(attrs={"class": INPUT_CSS}),
            "format": forms.TextInput(attrs={"class": INPUT_CSS}),
            "price_hint": forms.TextInput(attrs={"class": INPUT_CSS}),
            "objectives_text": forms.Textarea(attrs={"class": TEXTAREA_CSS, "rows": 3}),
            "prerequisites": forms.TextInput(attrs={"class": INPUT_CSS}),
            "course_outline_text": forms.Textarea(attrs={"class": TEXTAREA_CSS, "rows": 4}),
            "cert_deliverable": forms.TextInput(attrs={"class": INPUT_CSS}),
            "order": forms.NumberInput(attrs={"class": INPUT_CSS}),
        }


class TrainingSessionForm(forms.ModelForm):
    """Ajout/édition d'une session de formation planifiée."""

    class Meta:
        model = TrainingSession
        fields = ["course", "date", "duration", "location", "seats", "status", "order", "is_active"]
        widgets = {
            "course": forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "Intitulé de la formation"}),
            "date": forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "Ex : 15 au 18 Décembre 2026"}),
            "duration": forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "Ex : 3 jours (21h)"}),
            "location": forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "Abidjan (Cocody)"}),
            "seats": forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "4 places disponibles"}),
            "status": forms.Select(attrs={"class": SELECT_CSS}),
            "order": forms.NumberInput(attrs={"class": INPUT_CSS}),
        }
