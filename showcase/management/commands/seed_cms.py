from django.core.management.base import BaseCommand
from django.utils import timezone

from showcase.models import (
    ClientReference,
    DailySiteStat,
    ServiceItem,
    SiteConfiguration,
    SitePageContent,
    TrainingModule,
    TrainingSession,
)
from showcase.views import CLIENT_REFERENCES, SERVICES_CATALOG, TRAINING_MODULES, UPCOMING_SESSIONS

INITIAL_PAGES = [
    {
        "page_key": "home",
        "title": "Accueil",
        "permalink": "/",
        "hero_badge": "Partenaire IT & Transformation Digitale",
        "hero_title": "Des systèmes d'information fiables, sécurisés et prêts pour demain.",
        "hero_subtitle": "Hadena Limited conçoit, déploie et maintient les infrastructures, applications et solutions de données qui font avancer les entreprises ivoiriennes.",
        "meta_title": "HADENA LIMITED – Un monde au potentiel illimité | Solutions IT à Abidjan",
        "meta_description": "Conseil, infrastructures, sécurité, data et développement : Hadena Limited, votre partenaire IT en Côte d’Ivoire.",
    },
    {
        "page_key": "about",
        "title": "Qui sommes-nous",
        "permalink": "/qui-sommes-nous/",
        "hero_badge": "À propos de Hadena Limited",
        "hero_title": "Qui sommes-nous ?",
        "hero_subtitle": "Cabinet d'ingénierie informatique et partenaire technologique des entreprises à Abidjan.",
        "meta_title": "Qui sommes-nous | Hadena Limited",
        "meta_description": "Découvrez Hadena Limited, ses valeurs, ses pôles d'experts IT et le mot de la gérante basée à Abidjan.",
    },
    {
        "page_key": "services",
        "title": "Services IT & Expertises",
        "permalink": "/services/",
        "hero_badge": "Nos expertises & solutions",
        "hero_title": "Des Services IT de Bout en Bout",
        "hero_subtitle": "De l'élaboration de votre schéma directeur informatique à la maintenance continue de vos infrastructures.",
        "meta_title": "Services IT & Expertises | Hadena Limited",
        "meta_description": "Découvrez nos expertises IT : gouvernance, réseaux, cybersécurité, audit, maintenance, BI et applications web/mobile.",
    },
    {
        "page_key": "products",
        "title": "Matériels & Logiciels (Store)",
        "permalink": "/produits/",
        "hero_badge": "Nos Équipements & Solutions informatiques",
        "hero_title": "Matériels & Logiciels Professionnels Certifiés",
        "hero_subtitle": "Commandez directement vos équipements informatiques, serveurs, pare-feux et licences logicielles d'entreprise.",
        "meta_title": "Matériels & Logiciels informatiques — Hadena Store | Hadena Limited",
        "meta_description": "Commandez en ligne vos ordinateurs professionnels, serveurs, équipements réseaux, onduleurs et licences Microsoft 365 à Abidjan.",
    },
    {
        "page_key": "training",
        "title": "Formations",
        "permalink": "/formation/",
        "hero_badge": "Centre de Formation IT",
        "hero_title": "Formations Pratiques & Certifiantes",
        "hero_subtitle": "Montez en compétences avec nos formations pratiques en bureautique, sécurité, data et administration système à Abidjan.",
        "meta_title": "Formations informatiques professionnelles | Hadena Limited",
        "meta_description": "Montez en compétences avec nos formations pratiques en bureautique, sécurité, data et administration système à Abidjan.",
    },
    {
        "page_key": "contact",
        "title": "Contact",
        "permalink": "/contact/",
        "hero_badge": "Parlons de votre projet",
        "hero_title": "Contactez nos Experts IT",
        "hero_subtitle": "Une question technique, un besoin de conseil ou d'accompagnement ? Réponse garantie sous 48h ouvrées.",
        "meta_title": "Contact & Devis IT | Hadena Limited",
        "meta_description": "Contactez l'équipe d'experts Hadena Limited à Cocody Washington, Abidjan.",
    },
    {
        "page_key": "mentions_legales",
        "title": "Mentions légales",
        "permalink": "/mentions-legales/",
        "hero_badge": "Informations Réglementaires",
        "hero_title": "Mentions Légales & Informations Réglementaires",
        "hero_subtitle": "Identification juridique de l'éditeur, hébergement certifié et conformité ARTCI.",
        "meta_title": "Mentions Légales & Informations Réglementaires | Hadena Limited",
        "meta_description": "Mentions légales de Hadena Limited SARL à Abidjan : identification juridique, hébergement et conformité ARTCI.",
    },
    {
        "page_key": "privacy",
        "title": "Politique de confidentialité",
        "permalink": "/politique-de-confidentialite/",
        "hero_badge": "Loi 2013-450 & ARTCI",
        "hero_title": "Politique de Confidentialité & Protection des Données",
        "hero_subtitle": "Engagements de transparence et exercice de vos droits auprès de notre DPO.",
        "meta_title": "Politique de Confidentialité & Protection des Données | Hadena Limited",
        "meta_description": "Politique de confidentialité de Hadena Limited conforme à la Loi ivoirienne n° 2013-450, ARTCI et RGPD.",
    },
]


class Command(BaseCommand):
    help = "Initialise SiteConfiguration, Services, Références clients, Formations et Pages du site."

    def handle(self, *args, **options):
        SiteConfiguration.get_solo()
        DailySiteStat.objects.get_or_create(date=timezone.localdate())

        created_services = 0
        for idx, srv in enumerate(SERVICES_CATALOG, start=1):
            _, created = ServiceItem.objects.get_or_create(
                slug=srv["slug"],
                defaults={
                    "slug_id": srv["id"],
                    "title": srv["title"],
                    "short_desc": srv["short_desc"],
                    "full_desc": srv["full_desc"],
                    "icon": srv["icon"],
                    "family": srv["family"],
                    "family_label": srv["family_label"],
                    "action_label": srv["action_label"],
                    "image_filename": srv["image"],
                    "is_highlight": srv["is_highlight"],
                    "tech_badges_text": ", ".join(srv["tech_badges"]),
                    "deliverables_text": "\n".join(srv["deliverables"]),
                    "order": idx,
                    "is_published": True,
                },
            )
            if created:
                created_services += 1

        created_refs = 0
        for idx, ref in enumerate(CLIENT_REFERENCES, start=1):
            _, created = ClientReference.objects.get_or_create(
                name=ref["name"],
                defaults={
                    "logo_filename": ref["logo"],
                    "sector": "Entreprise partenaire",
                    "order": idx,
                    "is_active": True,
                },
            )
            if created:
                created_refs += 1

        created_pages = 0
        for page in INITIAL_PAGES:
            _, created = SitePageContent.objects.get_or_create(
                page_key=page["page_key"],
                defaults=page,
            )
            if created:
                created_pages += 1

        created_modules = 0
        for idx, mod in enumerate(TRAINING_MODULES, start=1):
            _, created = TrainingModule.objects.get_or_create(
                slug_id=mod["id"],
                defaults={
                    "title": mod["title"],
                    "short_desc": mod["short_desc"],
                    "icon": mod["icon"],
                    "badge_color": mod["badge_color"],
                    "profile": mod["profile"],
                    "profile_label": mod["profile_label"],
                    "duration": mod["duration"],
                    "duration_badge": mod["duration_badge"],
                    "level": mod["level"],
                    "level_bars": mod["level_bars"],
                    "target_audience": mod["target_audience"],
                    "format": mod["format"],
                    "price_hint": mod["price_hint"],
                    "objectives_text": "\n".join(mod["objectives"]),
                    "prerequisites": mod["prerequisites"],
                    "course_outline_text": "\n".join(mod["course_outline"]),
                    "cert_deliverable": mod["cert_deliverable"],
                    "order": idx,
                    "is_active": True,
                },
            )
            if created:
                created_modules += 1

        created_sessions = 0
        if not TrainingSession.objects.exists():
            for idx, sess in enumerate(UPCOMING_SESSIONS, start=1):
                TrainingSession.objects.create(
                    course=sess["course"],
                    date=sess["date"],
                    duration=sess["duration"],
                    location=sess["location"],
                    seats=sess["seats"],
                    status=sess["status"],
                    order=idx,
                    is_active=True,
                )
                created_sessions += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"CMS complet initialisé : {created_services} services, {created_refs} références, "
                f"{created_pages} pages, {created_modules} formations, {created_sessions} sessions."
            )
        )
