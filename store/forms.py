from django import forms
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from store.models import CustomerProfile

User = get_user_model()

INPUT_CSS = "input input-bordered w-full bg-white text-slate-900 border-slate-300 focus:border-primary focus:outline-hidden text-sm rounded-xl"
TEXTAREA_CSS = "textarea textarea-bordered w-full bg-white text-slate-900 border-slate-300 focus:border-primary focus:outline-hidden text-sm rounded-xl"
SELECT_CSS = "select select-bordered w-full bg-white text-slate-900 border-slate-300 focus:border-primary focus:outline-hidden text-sm rounded-xl"


class CheckoutForm(forms.Form):
    """Formulaire One-Page Checkout pour validation directe de commande."""

    DIRECT_PAYMENT_CHOICES = [
        ("delivery", "Paiement à la livraison (Espèces / Chèque certifié)"),
        ("bank_transfer", "Virement bancaire / Dépôt guichet"),
        ("mobile_money", "Paiement Mobile Money (Wave, MTN, Orange, Moov)"),
    ]

    full_name = forms.CharField(
        max_length=150,
        label="Nom & Prénom du contact",
        widget=forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "Ex : Kouassi Jean-Marc *"}),
    )
    company_name = forms.CharField(
        max_length=150,
        required=False,
        label="Entreprise / Institution",
        widget=forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "Ex : Groupe Atlantique CI (Optionnel)"}),
    )
    email = forms.EmailField(
        label="Adresse e-mail professionnelle",
        widget=forms.EmailInput(attrs={"class": INPUT_CSS, "placeholder": "nom@entreprise.ci *"}),
    )
    phone = forms.CharField(
        max_length=30,
        label="Téléphone direct",
        widget=forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "+225 07 00 00 00 00 *"}),
    )
    shipping_address = forms.CharField(
        label="Adresse complète & Commune de livraison",
        widget=forms.Textarea(
            attrs={
                "class": TEXTAREA_CSS,
                "rows": 2,
                "placeholder": "Ex : Plateau, Boulevard Roume, Immeuble Alpha, 3e étage *",
            }
        ),
    )
    payment_method = forms.ChoiceField(
        choices=DIRECT_PAYMENT_CHOICES,
        initial="delivery",
        label="Mode de règlement",
    )
    customer_notes = forms.CharField(
        required=False,
        label="Instructions spécifiques (installation, délai, contraintes)",
        widget=forms.Textarea(
            attrs={
                "class": TEXTAREA_CSS,
                "rows": 2,
                "placeholder": "Ex : Besoin de pré-configuration réseau ou livraison souhaitée avant vendredi...",
            }
        ),
    )
    consent_artci = forms.BooleanField(
        required=True,
        label="J'accepte le traitement de mes données pour la gestion de cette commande conformément à la Politique de confidentialité (Loi 2013-450 / ARTCI).",
    )


class PostPurchaseAccountForm(forms.Form):
    """Création de compte rapide post-achat depuis l'écran de confirmation."""

    password = forms.CharField(
        label="Définissez votre mot de passe",
        widget=forms.PasswordInput(
            attrs={
                "class": INPUT_CSS,
                "placeholder": "Minimum 10 caractères (lettres, chiffres) *",
                "autocomplete": "new-password",
            }
        ),
    )
    password_confirm = forms.CharField(
        label="Confirmez votre mot de passe",
        widget=forms.PasswordInput(
            attrs={
                "class": INPUT_CSS,
                "placeholder": "Répétez le mot de passe *",
                "autocomplete": "new-password",
            }
        ),
    )

    def clean(self):
        cleaned = super().clean()
        pwd = cleaned.get("password")
        pwd2 = cleaned.get("password_confirm")
        if pwd and pwd2 and pwd != pwd2:
            self.add_error("password_confirm", "Les deux mots de passe ne correspondent pas.")
        if pwd:
            try:
                validate_password(pwd)
            except ValidationError as exc:
                self.add_error("password", exc.messages)
        return cleaned


class CustomerRegisterForm(forms.Form):
    """Inscription directe d'un client B2B."""

    full_name = forms.CharField(
        max_length=150,
        label="Nom & Prénom",
        widget=forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "Kouassi Jean-Marc *"}),
    )
    company_name = forms.CharField(
        max_length=150,
        required=False,
        label="Entreprise / Institution",
        widget=forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "Nom de votre société"}),
    )
    email = forms.EmailField(
        label="Adresse e-mail professionnelle",
        widget=forms.EmailInput(attrs={"class": INPUT_CSS, "placeholder": "nom@entreprise.ci *"}),
    )
    phone = forms.CharField(
        max_length=30,
        label="Téléphone",
        widget=forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "+225 07 00 00 00 00 *"}),
    )
    password = forms.CharField(
        label="Mot de passe",
        widget=forms.PasswordInput(
            attrs={
                "class": INPUT_CSS,
                "placeholder": "Minimum 10 caractères *",
                "autocomplete": "new-password",
            }
        ),
    )
    password_confirm = forms.CharField(
        label="Confirmation du mot de passe",
        widget=forms.PasswordInput(
            attrs={
                "class": INPUT_CSS,
                "placeholder": "Confirmez votre mot de passe *",
                "autocomplete": "new-password",
            }
        ),
    )

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("Un compte client existe déjà avec cette adresse e-mail. Veuillez vous connecter.")
        return email

    def clean(self):
        cleaned = super().clean()
        pwd = cleaned.get("password")
        pwd2 = cleaned.get("password_confirm")
        if pwd and pwd2 and pwd != pwd2:
            self.add_error("password_confirm", "Les mots de passe ne correspondent pas.")
        if pwd:
            try:
                validate_password(pwd)
            except ValidationError as exc:
                self.add_error("password", exc.messages)
        return cleaned


class CustomerLoginForm(forms.Form):
    """Connexion à l'Espace Client par e-mail (ou identifiant) et mot de passe."""

    email = forms.EmailField(
        label="Adresse e-mail",
        widget=forms.EmailInput(
            attrs={
                "class": INPUT_CSS,
                "placeholder": "votre.email@entreprise.ci",
                "autocomplete": "email",
            }
        ),
    )
    password = forms.CharField(
        label="Mot de passe",
        widget=forms.PasswordInput(
            attrs={
                "class": INPUT_CSS,
                "placeholder": "Votre mot de passe",
                "autocomplete": "current-password",
            }
        ),
    )

    def clean(self):
        cleaned = super().clean()
        email = (cleaned.get("email") or "").strip().lower()
        password = cleaned.get("password") or ""
        if email and password:
            user_obj = User.objects.filter(email__iexact=email).first()
            if not user_obj:
                raise ValidationError("Identifiants incorrects. Vérifiez votre adresse e-mail et votre mot de passe.")
            user = authenticate(username=user_obj.username, password=password)
            if user is None:
                raise ValidationError("Identifiants incorrects. Vérifiez votre adresse e-mail et votre mot de passe.")
            if not user.is_active:
                raise ValidationError("Ce compte client est actuellement désactivé.")
            cleaned["user"] = user
        return cleaned


class CustomerProfileForm(forms.ModelForm):
    """Mise à jour des informations B2B depuis l'espace client."""

    full_name = forms.CharField(
        max_length=150,
        label="Nom & Prénom du contact",
        widget=forms.TextInput(attrs={"class": INPUT_CSS}),
    )

    class Meta:
        model = CustomerProfile
        fields = ["company_name", "phone", "rccm", "default_shipping_address"]
        widgets = {
            "company_name": forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "Raison sociale"}),
            "phone": forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "+225 ..."}),
            "rccm": forms.TextInput(attrs={"class": INPUT_CSS, "placeholder": "Ex: CI-ABJ-03-..."}),
            "default_shipping_address": forms.Textarea(attrs={"class": TEXTAREA_CSS, "rows": 2}),
        }
