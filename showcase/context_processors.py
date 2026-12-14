from datetime import datetime

from django.db.utils import OperationalError, ProgrammingError
from django.templatetags.static import static


def site_settings(request):
    """Context processor fournissant les coordonnées et paramètres globaux depuis le CMS."""
    defaults = {
        "COMPANY_NAME": "Hadena Limited",
        "COMPANY_TAGLINE": "Un monde au potentiel illimité",
        "MANAGER_NAME": "Aurore AGNERO",
        "MANAGER_ROLE": "Gérante",
        "CONTACT_EMAIL": "info@hadena-limited.com",
        "CONTACT_PHONE_PRIMARY": "+225 07 09 779 787",
        "CONTACT_PHONE_SECONDARY": "+225 05 85 03 16 16",
        "WHATSAPP_NUMBER": "2250709779787",
        "CONTACT_ADDRESS": "Cocody Washington, Abidjan – Côte d'Ivoire",
        "BUSINESS_HOURS": "Lun - Ven : 08h30 - 17h30",
        "FACEBOOK_URL": "https://www.facebook.com/hadena.limited",
        "LINKEDIN_URL": "https://www.linkedin.com/company/hadena-limited",
        "SITE_LOGO_URL": static("img/logo-hadena.svg"),
        "DEFAULT_META_TITLE": "Hadena Limited | Services informatiques & Solutions IT à Abidjan",
        "DEFAULT_META_DESCRIPTION": "Conseil, infrastructures, sécurité, data et développement : Hadena Limited, votre partenaire IT en Côte d’Ivoire.",
        "HOME_HERO_SUBTITLE": (
            "Hadena Limited conçoit, déploie et maintient les infrastructures, applications et solutions "
            "de données qui font avancer les entreprises ivoiriennes. Rêvez grand : nous nous occupons de la technologie."
        ),
        "ABOUT_SECTION_TITLE": "Une équipe d'experts passionnés au service de votre performance",
        "ABOUT_SECTION_P1": (
            "Basée à Abidjan, Hadena Limited est une entreprise spécialisée en informatique. Nous concevons, "
            "mettons en œuvre et maintenons des systèmes d'information et des équipements informatiques adaptés "
            "aux besoins réels de nos clients."
        ),
        "ABOUT_SECTION_P2": (
            "Notre conviction : la technologie doit être un levier de croissance, pas une contrainte. "
            "C'est pourquoi chaque projet commence par l'écoute et se termine par des résultats mesurables."
        ),
        "CURRENT_YEAR": datetime.now().year,
        "COOKIE_CONSENT": getattr(request, "cookie_consent", None),
    }

    try:
        from showcase.models import SiteConfiguration

        cfg = SiteConfiguration.objects.first()
        if cfg:
            defaults.update(
                {
                    "COMPANY_NAME": cfg.company_name or defaults["COMPANY_NAME"],
                    "COMPANY_TAGLINE": cfg.company_tagline or defaults["COMPANY_TAGLINE"],
                    "MANAGER_NAME": cfg.manager_name or defaults["MANAGER_NAME"],
                    "MANAGER_ROLE": cfg.manager_role or defaults["MANAGER_ROLE"],
                    "CONTACT_EMAIL": cfg.contact_email or defaults["CONTACT_EMAIL"],
                    "CONTACT_PHONE_PRIMARY": cfg.contact_phone_primary or defaults["CONTACT_PHONE_PRIMARY"],
                    "CONTACT_PHONE_SECONDARY": cfg.contact_phone_secondary or defaults["CONTACT_PHONE_SECONDARY"],
                    "WHATSAPP_NUMBER": cfg.whatsapp_number or defaults["WHATSAPP_NUMBER"],
                    "CONTACT_ADDRESS": cfg.contact_address or defaults["CONTACT_ADDRESS"],
                    "BUSINESS_HOURS": cfg.business_hours or defaults["BUSINESS_HOURS"],
                    "FACEBOOK_URL": cfg.facebook_url or defaults["FACEBOOK_URL"],
                    "LINKEDIN_URL": cfg.linkedin_url or defaults["LINKEDIN_URL"],
                    "SITE_LOGO_URL": cfg.logo.url if cfg.logo else defaults["SITE_LOGO_URL"],
                    "DEFAULT_META_TITLE": cfg.default_meta_title or defaults["DEFAULT_META_TITLE"],
                    "DEFAULT_META_DESCRIPTION": cfg.default_meta_description or defaults["DEFAULT_META_DESCRIPTION"],
                    "HOME_HERO_SUBTITLE": cfg.home_hero_subtitle or defaults["HOME_HERO_SUBTITLE"],
                    "ABOUT_SECTION_TITLE": cfg.about_section_title or defaults["ABOUT_SECTION_TITLE"],
                    "ABOUT_SECTION_P1": cfg.about_section_paragraph1 or defaults["ABOUT_SECTION_P1"],
                    "ABOUT_SECTION_P2": cfg.about_section_paragraph2 or defaults["ABOUT_SECTION_P2"],
                }
            )
    except (OperationalError, ProgrammingError):
        pass

    return defaults
