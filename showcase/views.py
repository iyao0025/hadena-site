import logging

from django.conf import settings
from django.contrib import messages
from django.core.mail import send_mail
from django.http import HttpResponseRedirect, JsonResponse
from django.shortcuts import redirect, render
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt

from .forms import ContactForm

logger = logging.getLogger(__name__)

# Données structurées conformes au document de travail Contenu_Site_Hadena_Limited.docx
SERVICES_CATALOG = [
    {
        "id": "gouvernance",
        "slug": "management-gouvernance-it",
        "title": "Management & Gouvernance IT",
        "short_desc": "Schéma directeur, pilotage de projets, alignement de l'IT sur vos objectifs métier selon les bonnes pratiques ITIL.",
        "icon": "compass",
        "family": "conseil_audit",
        "family_label": "Conseil & Audit",
        "action_label": "Découvrir la gouvernance IT",
        "image": "gouvernance.webp",
        "is_highlight": True,
        "tech_badges": ["ITIL v4", "AMOA", "Schéma directeur", "Audit SI"],
        "full_desc": "La gouvernance des systèmes d'information consiste à s'assurer que vos investissements informatiques créent une réelle valeur pour votre entreprise. Nous vous accompagnons dans l'élaboration de schémas directeurs, le pilotage de vos projets et la mise en conformité réglementaire.",
        "deliverables": [
            "Diagnostic et cartographie du système d'information existant",
            "Élaboration du schéma directeur informatique aligné sur la stratégie d'entreprise",
            "Mise en place de politiques de gouvernance et bonnes pratiques ITIL",
            "Gestion de portefeuille de projets et assistance à maîtrise d'ouvrage (AMOA)",
        ],
    },
    {
        "id": "reseaux",
        "slug": "systemes-reseaux",
        "title": "Systèmes & Réseaux",
        "short_desc": "Conception, déploiement et administration de serveurs, réseaux, environnements cloud et solutions d'hébergement.",
        "icon": "server",
        "family": "infrastructure_securite",
        "family_label": "Infrastructures & Sécurité",
        "action_label": "Explorer les systèmes & réseaux",
        "image": "reseaux.webp",
        "is_highlight": False,
        "tech_badges": ["Cisco", "Windows Server", "Linux", "VMware", "Cloud"],
        "full_desc": "Une infrastructure réseau performante et résiliente est l'épine dorsale de votre entreprise. Hadena Limited conçoit, déploie et supervise vos architectures locales, hybrides ou cloud pour garantir une disponibilité maximale.",
        "deliverables": [
            "Architecture et câblage réseau haute disponibilité (LAN, WAN, Wi-Fi pro)",
            "Virtualisation et administration des serveurs (Windows Server, Linux)",
            "Migration et hébergement cloud (IaaS, PaaS, solutions de messagerie)",
            "Supervision continue et astreinte 24/7 sous contrat cadre",
        ],
    },
    {
        "id": "securite",
        "slug": "securite-informatique",
        "title": "Sécurité informatique",
        "short_desc": "Analyse des risques, durcissement des systèmes, sauvegardes et plans de continuité pour protéger vos données.",
        "icon": "shield-check",
        "family": "infrastructure_securite",
        "family_label": "Infrastructures & Sécurité",
        "action_label": "Explorer la sécurité informatique",
        "image": "securite.webp",
        "is_highlight": False,
        "tech_badges": ["Firewall Fortinet", "EDR Managé", "Sauvegarde 3-2-1", "PRA / PCA"],
        "full_desc": "Face à la recrudescence des cybermenaces, protéger vos actifs numériques est un impératif vital. Nous mettons en œuvre une protection à 360° pour vos postes, réseaux, serveurs et données sensibles.",
        "deliverables": [
            "Sécurisation périmétrique (pare-feu nouvelle génération, VPN, segmentation)",
            "Protection des postes de travail et serveurs (antivirus managé, EDR)",
            "Stratégie de sauvegarde 3-2-1 immuable et plans de reprise d'activité (PRA)",
            "Sensibilisation des collaborateurs aux risques de phishing et ingénierie sociale",
        ],
    },
    {
        "id": "audit",
        "slug": "audit-informatique",
        "title": "Audit informatique",
        "short_desc": "État des lieux objectif de votre parc, de vos processus et de votre sécurité, avec un plan d'actions priorisé.",
        "icon": "file-search",
        "family": "conseil_audit",
        "family_label": "Conseil & Audit",
        "action_label": "Découvrir l'audit informatique",
        "image": "audit.webp",
        "is_highlight": False,
        "tech_badges": ["Tests d'intrusion", "Audit conformité", "Inventaire parc", "Plan remédiation"],
        "full_desc": "L'audit vous apporte une vision claire et indépendante sur la maturité de votre système d'information, ses faiblesses cachées et les opportunités d'optimisation budgétaire.",
        "deliverables": [
            "Inventaire exhaustif matériel, logiciel et licences",
            "Audit de vulnérabilité et tests d'intrusion techniques",
            "Évaluation de la conformité aux normes et réglementations locales",
            "Rapport synthétique pour la direction avec plan de remédiation priorisé",
        ],
    },
    {
        "id": "maintenance",
        "slug": "service-desk-maintenance",
        "title": "Service Desk & Maintenance",
        "short_desc": "Support utilisateurs, maintenance préventive et curative de vos équipements, suivi des incidents.",
        "icon": "headset",
        "family": "infrastructure_securite",
        "family_label": "Infrastructures & Sécurité",
        "action_label": "Découvrir le Service Desk",
        "image": "maintenance.webp",
        "is_highlight": False,
        "tech_badges": ["Support N1/N2/N3", "Téléassistance", "SLA Garanti", "Ticketing"],
        "full_desc": "Offrez à vos équipes un guichet unique d'assistance technique réactif pour résoudre immédiatement les pannes, maintenir le matériel opérationnel et éviter toute perte de productivité.",
        "deliverables": [
            "Support technique multi-canal (téléphone, e-mail, téléassistance)",
            "Maintenance préventive programmée sur site et dépannage curatif d'urgence",
            "Gestion de parc et renouvellement anticipé des matériels",
            "Accords de niveau de service (SLA) avec engagement de temps de résolution",
        ],
    },
    {
        "id": "data_bi",
        "slug": "data-analytics-bi",
        "title": "Data Analytics & BI",
        "short_desc": "Transformer vos données brutes en indicateurs utiles : analyses descriptives, prédictives et prescriptives.",
        "icon": "barchart-3",
        "family": "data_dev",
        "family_label": "Data & Développement",
        "action_label": "Explorer la Data Analytics & BI",
        "image": "data-bi.webp",
        "is_highlight": False,
        "tech_badges": ["Power BI", "SQL Server", "Data Warehouse", "ETL Pipelines"],
        "full_desc": "Vos données regorgent de leviers de croissance inexploités. Nous concevons des tableaux de bord dynamiques et des pipelines d'analyse pour guider vos décisions stratégiques en temps réel.",
        "deliverables": [
            "Collecte, nettoyage et structuration des sources de données disparates",
            "Conception d'entrepôts de données (Data Warehouse) performants",
            "Création de tableaux de bord de pilotage interactifs (Power BI, solutions sur mesure)",
            "Formation de vos cadres à la lecture et au pilotage par la donnée",
        ],
    },
    {
        "id": "web_mobile",
        "slug": "applications-web-mobile",
        "title": "Applications Web & Mobile",
        "short_desc": "Développement d'applications métier sur mesure, plateformes de gestion et API, du cahier des charges à la mise en production.",
        "icon": "code-2",
        "family": "data_dev",
        "family_label": "Data & Développement",
        "action_label": "Découvrir le développement sur mesure",
        "image": "web-mobile.webp",
        "is_highlight": False,
        "tech_badges": ["Django / Python", "React", "Flutter", "PostgreSQL", "API REST"],
        "full_desc": "Quand les logiciels standards ne répondent pas à vos processus uniques, nous concevons des applications web et mobiles robustes, ergonomiques et pérennes adaptées à votre réalité opérationnelle.",
        "deliverables": [
            "Cadrage fonctionnel, prototypage d'interface (UI/UX) et spécifications",
            "Développement backend & frontend sécurisé (Django, React, Flutter)",
            "Interconnexion d'API et intégration aux logiciels d'entreprise existants",
            "Garantie, maintenance évolutive et accompagnement au déploiement",
        ],
    },
    {
        "id": "agence_digitale",
        "slug": "agence-web-digitale",
        "title": "Agence Web & Digitale",
        "short_desc": "Sites vitrines et e-commerce, identité numérique et présence en ligne qui valorisent votre marque.",
        "icon": "globe",
        "family": "data_dev",
        "family_label": "Data & Développement",
        "action_label": "Explorer l'Agence Web & Digitale",
        "image": "agence-digitale.webp",
        "is_highlight": False,
        "tech_badges": ["Sites Corporate", "E-Commerce", "SEO Local", "Identité Visuelle"],
        "full_desc": "Votre vitrine digitale est votre premier commercial. Nous créons des sites web professionnels, rapides, optimisés pour le référencement naturel (SEO) et conçus pour générer des prospects qualifiés.",
        "deliverables": [
            "Création et refonte de sites web d'entreprise institutionnels et vitrines",
            "Plateformes e-commerce sécurisées avec intégration des paiements locaux",
            "Optimisation du référencement naturel (SEO) pour le marché ivoirien et régional",
            "Conception d'identités visuelles numériques (chartes, logos, supports digitaux)",
        ],
    },
    {
        "id": "sur_mesure",
        "slug": "solutions-sur-mesure",
        "title": "Solutions sur mesure",
        "short_desc": "Fourniture et intégration de matériels et logiciels adaptés à vos contraintes techniques et budgétaires.",
        "icon": "cpu",
        "family": "solutions_sur_mesure",
        "family_label": "Solutions d'Entreprise",
        "action_label": "Découvrir les solutions sur mesure",
        "image": "sur-mesure.webp",
        "is_highlight": False,
        "tech_badges": ["Intégration ERP", "CRM", "Matériels pros", "Contrats support"],
        "full_desc": "Chaque organisation fait face à des défis spécifiques. Nous sélectionnons, fournissons et intégrons les technologies exactes dont vous avez besoin, au juste coût et sans superflu.",
        "deliverables": [
            "Conseil indépendant sur le choix des progiciels et matériels",
            "Intégration d'ERP, CRM et outils de facturation/gestion d'activité",
            "Mise en place de solutions sur mesure pour le secteur industriel et tertiaire",
            "Contrat de support sur mesure avec interlocuteur dédié",
        ],
    },
]

SERVICE_FAMILIES = [
    {"id": "all", "label": "Toutes les expertises", "count": 9},
    {"id": "conseil_audit", "label": "Conseil & Audit", "count": 2},
    {"id": "infrastructure_securite", "label": "Infrastructures & Sécurité", "count": 3},
    {"id": "data_dev", "label": "Data & Développement", "count": 3},
    {"id": "solutions_sur_mesure", "label": "Solutions d'Entreprise", "count": 1},
]

VALUES_LIST = [
    {
        "number": "01",
        "title": "Innovation",
        "icon": "lightbulb",
        "description": "Créer et améliorer en permanence pour répondre aux besoins et défis actuels de vos métiers.",
    },
    {
        "number": "02",
        "title": "Qualité",
        "icon": "award",
        "description": "Respecter les standards d'excellence les plus stricts et dépasser systématiquement les attentes de nos clients.",
    },
    {
        "number": "03",
        "title": "Responsabilité",
        "icon": "shield",
        "description": "Assumer pleinement nos engagements envers nos clients, nos équipes, nos partenaires et notre environnement.",
    },
    {
        "number": "04",
        "title": "Collaboration",
        "icon": "handshake",
        "description": "Travailler main dans la main avec vos équipes et partager nos compétences pour bâtir un succès durable.",
    },
]

METHOD_STEPS = [
    {
        "step": "1",
        "title": "Écoute & diagnostic",
        "description": "Nous analysons votre contexte, vos enjeux métier, vos contraintes et l'état de votre existant.",
    },
    {
        "step": "2",
        "title": "Conception",
        "description": "Nous élaborons une solution sur mesure, chiffrée, réaliste et adaptée à votre budget.",
    },
    {
        "step": "3",
        "title": "Déploiement",
        "description": "Nous mettons en œuvre les architectures, testons rigoureusement et formons vos équipes.",
    },
    {
        "step": "4",
        "title": "Support & évolution",
        "description": "Nous assurons la maintenance continue, le suivi opérationnel et faisons évoluer la solution.",
    },
]

CLIENT_REFERENCES = [
    {"name": "Quartz SA", "logo": "quartz.png"},
    {"name": "Altior Partners", "logo": "altior-partners.png"},
    {"name": "Recyplast", "logo": "recyplast.png"},
    {"name": "PITO", "logo": "pito.png"},
    {"name": "Ryg Möbel", "logo": "ryg-mobel.png"},
    {"name": "Agile Construction", "logo": "agile-construction.png"},
    {"name": "JAAS", "logo": "jaas.png"},
]

EXPERTISE_POLES = [
    {
        "id": "direction",
        "title": "Direction & Gouvernance IT",
        "desc": "Cadrage stratégique, audit des systèmes d'information, urbanisation et alignement IT sur vos objectifs d'affaires.",
        "icon": "compass",
        "tag": "Pilotage & Stratégie",
    },
    {
        "id": "infrastructure",
        "title": "Infrastructures, Cloud & Systèmes",
        "desc": "Architecture réseau Cisco, administration de serveurs hybrides, virtualisation VMware/Hyper-V et infogérance.",
        "icon": "server",
        "tag": "Haute Disponibilité",
    },
    {
        "id": "cybersecurite",
        "title": "Cybersécurité & Continuité",
        "desc": "Défense périmétrique, plans de reprise d'activité (PRA/PCA), politique de sauvegarde immuable et conformité.",
        "icon": "shield-check",
        "tag": "Protection Active",
    },
    {
        "id": "data_apps",
        "title": "Data, BI & Applications",
        "desc": "Conception d'applications métier sur mesure (Web & Mobile), tableaux de bord décisionnels Power BI et intégration ERP.",
        "icon": "code-2",
        "tag": "Agilité & Décisionnel",
    },
]

KEY_METRICS = [
    {
        "value": "+10 ans",
        "num_target": "10",
        "prefix": "+",
        "suffix": " ans",
        "label": "Années d'expérience IT",
        "description": "Cabinet fondé et ancré à Abidjan",
        "icon": "clock",
    },
    {
        "value": "+50",
        "num_target": "50",
        "prefix": "+",
        "suffix": "",
        "label": "Projets & Déploiements",
        "description": "Infrastructures et logiciels livrés",
        "icon": "layers",
    },
    {
        "value": "+30",
        "num_target": "30",
        "prefix": "+",
        "suffix": "",
        "label": "Entreprises clientes",
        "description": "PME et organisations accompagnées",
        "icon": "shield-check",
    },
    {
        "value": "99.8%",
        "num_target": "99.8",
        "prefix": "",
        "suffix": "%",
        "label": "Disponibilité garantie",
        "description": "Continuité d'activité et support SLA",
        "icon": "zap",
    },
]


def _get_dynamic_services():
    from showcase.models import ServiceItem

    db_services = list(ServiceItem.objects.filter(is_published=True).order_by("order", "id"))
    return db_services if db_services else SERVICES_CATALOG


def _get_dynamic_references():
    from showcase.models import ClientReference

    db_refs = list(ClientReference.objects.filter(is_active=True).order_by("order", "name"))
    return db_refs if db_refs else CLIENT_REFERENCES


def _get_page_content(page_key: str):
    from showcase.models import SitePageContent

    return SitePageContent.objects.filter(page_key=page_key, is_published=True).first()


def _record_quote_activity(request, contact_msg):
    from django.db.models import F
    from django.utils import timezone

    from showcase.models import ActivityLog, DailySiteStat

    stat, created = DailySiteStat.objects.get_or_create(
        date=timezone.localdate(),
        defaults={"visitors_count": 0, "quotes_count": 1},
    )
    if not created:
        DailySiteStat.objects.filter(pk=stat.pk).update(quotes_count=F("quotes_count") + 1)

    ActivityLog.log(
        request=request,
        module="Demandes & Messages",
        action="Nouvelle demande reçue",
        target_label=f"{contact_msg.full_name} ({contact_msg.get_service_display()})",
    )


class HomeView(View):
    """Page d'accueil principale"""

    def get(self, request):
        initial_data = {}
        if "service" in request.GET:
            initial_data["service"] = request.GET.get("service")
        form = ContactForm(initial=initial_data)
        page_cms = _get_page_content("home")
        context = {
            "services": _get_dynamic_services(),
            "values": VALUES_LIST,
            "steps": METHOD_STEPS,
            "references": _get_dynamic_references(),
            "metrics": KEY_METRICS,
            "page_cms": page_cms,
            "form": form,
            "is_home": True,
        }
        return render(request, "showcase/home.html", context)

    def post(self, request):
        form = ContactForm(request.POST)
        if form.is_valid():
            contact_msg = form.save(commit=False)
            # Capture de l'IP du client de manière sécurisée
            x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
            if x_forwarded_for:
                contact_msg.ip_address = x_forwarded_for.split(",")[0].strip()
            else:
                contact_msg.ip_address = request.META.get("REMOTE_ADDR")
            contact_msg.save()
            _record_quote_activity(request, contact_msg)

            # Envoi d'e-mail optionnel (sans bloquer si le serveur mail échoue)
            try:
                subject = f"[Hadena Site] Nouveau contact de {contact_msg.full_name} ({contact_msg.get_service_display()})"
                body = (
                    f"Nouveau message reçu depuis le site web Hadena Limited :\n\n"
                    f"Nom : {contact_msg.full_name}\n"
                    f"Entreprise : {contact_msg.company or 'N/A'}\n"
                    f"Email : {contact_msg.email}\n"
                    f"Téléphone : {contact_msg.phone}\n"
                    f"Service : {contact_msg.get_service_display()}\n\n"
                    f"Message :\n{contact_msg.message}\n"
                )
                send_mail(
                    subject,
                    body,
                    settings.DEFAULT_FROM_EMAIL,
                    [settings.CONTACT_RECIPIENT],
                    fail_silently=True,
                )
            except Exception as e:
                logger.warning("Échec de l'envoi de l'e-mail de notification: %s", e)

            messages.success(
                request,
                "Merci pour votre message ! Notre équipe technique vous recontactera dans les meilleurs délais (sous 48h ouvrées).",
            )
            return redirect("showcase:home")
        else:
            messages.error(request, "Veuillez corriger les erreurs ci-dessous avant d'envoyer votre demande.")
            context = {
                "services": _get_dynamic_services(),
                "values": VALUES_LIST,
                "steps": METHOD_STEPS,
                "references": _get_dynamic_references(),
                "metrics": KEY_METRICS,
                "form": form,
                "is_home": True,
            }
            return render(request, "showcase/home.html", context)


class AboutView(View):
    """Page Qui sommes-nous & Mot de la gérante."""

    def get(self, request):
        page_cms = _get_page_content("about")
        context = {
            "values": VALUES_LIST,
            "references": _get_dynamic_references(),
            "metrics": KEY_METRICS,
            "expertise_poles": EXPERTISE_POLES,
            "page_cms": page_cms,
            "page_title": (page_cms.meta_title if page_cms and page_cms.meta_title else "Qui sommes-nous | Hadena Limited"),
            "meta_description": (page_cms.meta_description if page_cms and page_cms.meta_description else "Découvrez Hadena Limited, ses valeurs, ses pôles d'experts IT et le mot de la gérante basée à Abidjan."),
        }
        return render(request, "showcase/about.html", context)


class ServicesView(View):
    """Page catalogue complet des services IT avec filtrage par pôle, pagination et devis rapide."""

    SERVICES_PER_PAGE = 6

    def get(self, request):
        from django.core.paginator import Paginator

        all_services = _get_dynamic_services()
        families = [
            {"id": "all", "label": "Toutes les expertises", "count": len(all_services)},
            {
                "id": "conseil_audit",
                "label": "Conseil & Audit",
                "count": sum(1 for s in all_services if (getattr(s, "family", None) or s.get("family")) == "conseil_audit"),
            },
            {
                "id": "infrastructure_securite",
                "label": "Infrastructures & Sécurité",
                "count": sum(1 for s in all_services if (getattr(s, "family", None) or s.get("family")) == "infrastructure_securite"),
            },
            {
                "id": "data_dev",
                "label": "Data & Développement",
                "count": sum(1 for s in all_services if (getattr(s, "family", None) or s.get("family")) == "data_dev"),
            },
            {
                "id": "solutions_sur_mesure",
                "label": "Solutions d'Entreprise",
                "count": sum(1 for s in all_services if (getattr(s, "family", None) or s.get("family")) == "solutions_sur_mesure"),
            },
        ]

        selected_family = request.GET.get("famille", "all").strip() or "all"
        if selected_family != "all":
            filtered_services = [
                s for s in all_services if (getattr(s, "family", None) or s.get("family")) == selected_family
            ]
        else:
            filtered_services = list(all_services)

        show_all = request.GET.get("voir", "").strip() == "tout"
        page_obj = None
        if show_all:
            services_list = filtered_services
        else:
            paginator = Paginator(filtered_services, self.SERVICES_PER_PAGE)
            page_obj = paginator.get_page(request.GET.get("page"))
            services_list = list(page_obj.object_list)

        page_cms = _get_page_content("services")
        context = {
            "all_services_count": len(all_services),
            "filtered_count": len(filtered_services),
            "services": services_list,
            "page_obj": page_obj,
            "show_all": show_all,
            "is_paginated": bool(page_obj and page_obj.has_other_pages()),
            "per_page": self.SERVICES_PER_PAGE,
            "selected_family": selected_family,
            "service_families": families,
            "quick_quote_form": ContactForm(),
            "page_cms": page_cms,
            "page_title": (page_cms.meta_title if page_cms and page_cms.meta_title else "Services IT & Expertises | Hadena Limited"),
            "meta_description": (page_cms.meta_description if page_cms and page_cms.meta_description else "Découvrez nos 9 expertises IT : gouvernance, réseaux, cybersécurité, audit, maintenance, BI et applications web/mobile."),
        }
        if request.headers.get("x-requested-with") == "XMLHttpRequest":
            return render(request, "showcase/_services_list_partial.html", context)
        return render(request, "showcase/services.html", context)


class QuickQuoteAjaxView(View):
    """Traitement AJAX/HTTP du formulaire modal Demander un devis rapide depuis /services/."""

    def post(self, request):
        form = ContactForm(request.POST)
        is_ajax = request.headers.get("x-requested-with") == "XMLHttpRequest"
        if form.is_valid():
            contact_msg = form.save(commit=False)
            x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
            if x_forwarded_for:
                contact_msg.ip_address = x_forwarded_for.split(",")[0].strip()
            else:
                contact_msg.ip_address = request.META.get("REMOTE_ADDR")
            contact_msg.save()
            _record_quote_activity(request, contact_msg)

            try:
                subject = f"[Hadena Devis Rapide] {contact_msg.full_name} ({contact_msg.get_service_display()})"
                body = (
                    f"Demande de devis rapide reçue depuis la page Services :\n\n"
                    f"Nom : {contact_msg.full_name}\n"
                    f"Entreprise : {contact_msg.company or 'N/A'}\n"
                    f"Email : {contact_msg.email}\n"
                    f"Téléphone : {contact_msg.phone}\n"
                    f"Service : {contact_msg.get_service_display()}\n\n"
                    f"Message :\n{contact_msg.message}\n"
                )
                send_mail(
                    subject,
                    body,
                    settings.DEFAULT_FROM_EMAIL,
                    [settings.CONTACT_RECIPIENT],
                    fail_silently=False,
                )
            except Exception as exc:
                logger.warning("Échec e-mail devis rapide: %s", exc)

            msg_ok = "Merci ! Votre demande de devis a bien été transmise. Un expert Hadena vous contactera sous 48h ouvrées."
            if is_ajax:
                return JsonResponse({"ok": True, "message": msg_ok})
            messages.success(request, msg_ok)
            return redirect("showcase:services")

        if is_ajax:
            return JsonResponse({"ok": False, "errors": form.errors}, status=400)
        messages.error(request, "Veuillez vérifier les champs obligatoires de votre demande de devis.")
        return redirect("showcase:services")


class ServiceDetailView(View):
    """Vue détaillée pour une expertise spécifique."""

    def get(self, request, slug):
        services = _get_dynamic_services()
        service = next(
            (s for s in services if (getattr(s, "slug", None) or s.get("slug")) == slug),
            None,
        )
        if not service:
            return redirect("showcase:services")
        service_id = getattr(service, "slug_id", None) or service["id"]
        service_title = getattr(service, "title", None) or service["title"]
        service_short = getattr(service, "short_desc", None) or service["short_desc"]
        form = ContactForm(initial={"service": service_id})
        context = {
            "service": service,
            "all_services": services,
            "form": form,
            "page_title": f"{service_title} | Hadena Limited",
            "meta_description": service_short,
        }
        return render(request, "showcase/service_detail.html", context)


HARDWARE_PRODUCTS = [
    {
        "id": "ordinateurs_stations",
        "title": "Ordinateurs & Stations de travail",
        "desc": "Portables d'entreprise ultra-légers, unités centrales sécurisées et stations graphiques fixes taillées pour la productivité intensive.",
        "icon": "monitor",
        "brands": ["HP ProBook/Elite", "Dell Latitude/OptiPlex", "Lenovo ThinkPad"],
        "badge": "Postes Professionnels",
        "warranty": "Garantie constructeur 1 à 3 ans",
    },
    {
        "id": "serveurs_stockage",
        "title": "Serveurs & Baies de stockage",
        "desc": "Serveurs d'entreprise rack ou tour, baies SAN/NAS haute capacité, disques d'entreprise et onduleurs de protection électrique.",
        "icon": "server",
        "brands": ["Dell PowerEdge", "HPE ProLiant", "Synology NAS", "APC / Eaton"],
        "badge": "Datacenter & Salle Serveurs",
        "warranty": "Configuration RAID & support sur site",
    },
    {
        "id": "reseaux_wifi",
        "title": "Équipements Réseau & Wi-Fi",
        "desc": "Switches manageables Gigabit/10G, routeurs d'entreprise, bornes Wi-Fi 6 haute densité et passerelles firewall nouvelle génération.",
        "icon": "wifi",
        "brands": ["Cisco Catalyst", "Fortinet FortiGate", "Ubiquiti UniFi", "MikroTik"],
        "badge": "Haute Disponibilité",
        "warranty": "Paramétrage VLAN & QoS inclus",
    },
    {
        "id": "peripheriques_imagerie",
        "title": "Périphériques & Imagerie",
        "desc": "Imprimantes réseau multifonctions laser, scanners de numérisation grand volume, écrans ergonomiques et accessoires pros.",
        "icon": "printer",
        "brands": ["HP LaserJet", "Canon", "Epson WorkForce", "Dell Displays"],
        "badge": "Bureautique d'Entreprise",
        "warranty": "Installation réseau prête à l'emploi",
    },
]

SOFTWARE_PRODUCTS = [
    {
        "id": "bureautique_os",
        "title": "Suites Bureautiques & Systèmes OS",
        "desc": "Licences Microsoft 365 Entreprise, Windows 11 Professionnel, messagerie Exchange managée et outils collaboratifs sécurisés.",
        "icon": "app-window",
        "brands": ["Microsoft 365", "Windows 11 Pro", "Exchange Online", "Teams"],
        "badge": "Productivité & Collaboration",
        "warranty": "Licences conformes & activation officielle",
    },
    {
        "id": "securite_sauvegarde",
        "title": "Sécurité, Antivirus & Sauvegarde",
        "desc": "Solutions antivirus managées, EDR contre les ransomwares, sauvegardes immuables locales/cloud et certificats de conformité.",
        "icon": "shield-check",
        "brands": ["Kaspersky Endpoint", "Fortinet EDR", "Veeam Backup", "Acronis Cyber"],
        "badge": "Cybersécurité Active",
        "warranty": "Déploiement centralisé & console d'administration",
    },
    {
        "id": "progiciels_erp_crm",
        "title": "Progiciels de Gestion (ERP & CRM)",
        "desc": "Logiciels de comptabilité, gestion commerciale, paie RH et solutions ERP/CRM intégrées à vos processus métiers en Côte d'Ivoire.",
        "icon": "layers",
        "brands": ["Sage 100", "Odoo ERP", "Solutions CRM sur mesure", "Paie & RH"],
        "badge": "Pilotage Métier",
        "warranty": "Migration de données & formation utilisateurs",
    },
    {
        "id": "cloud_saas",
        "title": "Infrastructures Cloud & Solutions SaaS",
        "desc": "Abonnements cloud d'entreprise, serveurs virtuels VPS/IaaS, sauvegardes externalisées haute résilience et certificats SSL.",
        "icon": "cloud",
        "brands": ["Microsoft Azure", "Amazon Web Services (AWS)", "Google Cloud", "Hébergement dédié"],
        "badge": "Évolutivité Cloud",
        "warranty": "Monitoring 24/7 & optimisation des coûts",
    },
]

EQUIPMENT_FAQS = [
    {
        "question": "Quels sont les délais de livraison pour les matériels informatiques à Abidjan ?",
        "answer": "Pour les équipements en stock (ordinateurs portables, postes de travail, switches standards, périphériques), la livraison intervient sous 24 à 48 heures ouvrées sur toute la région d'Abidjan. Pour les serveurs configurés sur mesure, le délai exact est précisé sur la fiche produit et confirmé dès validation de votre commande.",
    },
    {
        "question": "Comment passer commande et quels modes de paiement acceptez-vous ?",
        "answer": "Ajoutez vos équipements et licences directement au panier, puis validez votre commande en une seule étape (paiement à la livraison en espèces ou chèque certifié, virement bancaire, ou Paiement Mobile Money : Wave, MTN, Orange, Moov). Vous pouvez commander en invité et créer votre espace client juste après pour suivre votre livraison.",
    },
    {
        "question": "L'installation et la configuration sur site sont-elles incluses ?",
        "answer": "Oui, selon vos besoins. Indiquez simplement vos contraintes lors de la validation de commande : nos ingénieurs peuvent livrer vos équipements prêts à l'emploi (mastering des postes, jonction au domaine Active Directory, paramétrage des réseaux) dans vos locaux à Abidjan.",
    },
    {
        "question": "Comment fonctionnent la garantie constructeur et le service après-vente (SAV) ?",
        "answer": "Tous nos équipements bénéficient de la garantie constructeur officielle (1 à 3 ans selon les gammes avec pièces et main-d'œuvre). En cas d'incident, Hadena Limited assure le diagnostic, le relais technique et la prise en charge SAV pour minimiser toute interruption d'activité.",
    },
]


class ProductsView(View):
    """Page Matériels & Logiciels unifiée : Store Hadena avec commande directe et pagination."""

    PRODUCTS_PER_PAGE = 12

    def get(self, request):
        from django.core.paginator import Paginator
        from django.db.models import Count, Q

        from store.models import Category, Product

        categories = (
            Category.objects.filter(is_active=True)
            .annotate(active_products_count=Count("products", filter=Q(products__is_active=True)))
            .order_by("order", "name")
        )

        products_qs = Product.objects.filter(is_active=True, category__is_active=True).select_related("category")

        selected_category = request.GET.get("categorie", "").strip()
        selected_brand = request.GET.get("marque", "").strip()
        selected_stock = request.GET.get("dispo", "").strip()
        search_query = request.GET.get("q", "").strip()
        sort_by = request.GET.get("tri", "featured").strip()
        show_all = request.GET.get("voir", "").strip() == "tout"

        if selected_category:
            products_qs = products_qs.filter(category__slug=selected_category)
        if selected_brand:
            products_qs = products_qs.filter(brand__iexact=selected_brand)
        if selected_stock in {"in_stock", "on_order"}:
            products_qs = products_qs.filter(stock_status=selected_stock)
        if search_query:
            products_qs = products_qs.filter(
                Q(name__icontains=search_query)
                | Q(sku__icontains=search_query)
                | Q(brand__icontains=search_query)
                | Q(short_desc__icontains=search_query)
                | Q(technical_specs__icontains=search_query)
            )

        if sort_by == "price_asc":
            products_qs = products_qs.order_by("price", "name")
        elif sort_by == "price_desc":
            products_qs = products_qs.order_by("-price", "name")
        elif sort_by == "newest":
            products_qs = products_qs.order_by("-created_at")
        else:
            products_qs = products_qs.order_by("-is_featured", "category__order", "name")

        total_results = products_qs.count()
        page_obj = None
        if show_all:
            products_list = products_qs
        else:
            paginator = Paginator(products_qs, self.PRODUCTS_PER_PAGE)
            page_obj = paginator.get_page(request.GET.get("page"))
            products_list = page_obj.object_list

        # Conserver les filtres actifs pour les liens de pagination / Voir tout
        filter_params = request.GET.copy()
        filter_params.pop("page", None)
        filter_params.pop("voir", None)
        base_query = filter_params.urlencode()

        brands = (
            Product.objects.filter(is_active=True)
            .values_list("brand", flat=True)
            .distinct()
            .order_by("brand")
        )

        context = {
            "categories": categories,
            "products": products_list,
            "page_obj": page_obj,
            "show_all": show_all,
            "is_paginated": bool(page_obj and page_obj.has_other_pages()),
            "base_query": base_query,
            "per_page": self.PRODUCTS_PER_PAGE,
            "brands": brands,
            "selected_category": selected_category,
            "selected_brand": selected_brand,
            "selected_stock": selected_stock,
            "search_query": search_query,
            "sort_by": sort_by,
            "total_results": total_results,
            "equipment_faqs": EQUIPMENT_FAQS,
            "references": CLIENT_REFERENCES,
            "page_title": "Matériels & Logiciels informatiques — Hadena Store | Hadena Limited",
            "meta_description": "Commandez en ligne vos ordinateurs professionnels, serveurs, équipements réseaux, onduleurs et licences Microsoft 365 à Abidjan.",
        }
        if request.headers.get("x-requested-with") == "XMLHttpRequest":
            return render(request, "showcase/_products_catalog_partial.html", context)
        return render(request, "showcase/products.html", context)


TRAINING_MODULES = [
    {
        "id": "bureautique_collaboratif",
        "title": "Bureautique & Outils Collaboratifs",
        "short_desc": "Maîtrise avancée d'Excel, Word, PowerPoint et adoption fluide des outils cloud (Microsoft 365, Teams, OneDrive).",
        "icon": "file-spreadsheet",
        "badge_color": "emerald",
        "profile": "collaborateurs",
        "profile_label": "Collaborateurs",
        "duration": "2 à 3 jours (14h à 21h)",
        "duration_badge": "2 à 3 jours",
        "level": "Tous niveaux",
        "level_bars": 1,
        "target_audience": "Assistants, cadres, équipes administratives & opérationnelles",
        "format": "Intra ou Inter-entreprises",
        "price_hint": "À partir de 150 000 FCFA / participant",
        "objectives": [
            "Automatiser les calculs complexes et tableaux de bord avec Excel (fonctions avancées, TCD)",
            "Collaborer efficacement en temps réel sur Microsoft Teams et SharePoint",
            "Gagner un temps précieux dans la rédaction et la mise en forme de documents d'entreprise",
        ],
        "prerequisites": "Utilisation courante d'un ordinateur sous Windows ou macOS.",
        "course_outline": [
            "Module 1 : Formules avancées, RechercheX, Si imbriqués et validation de données",
            "Module 2 : Tableaux croisés dynamiques et mise en forme conditionnelle visuelle",
            "Module 3 : Co-édition en direct sur OneDrive et gestion d'équipes sur Teams",
            "Module 4 : Astuces de productivité et raccourcis professionnels indispensables",
        ],
        "cert_deliverable": "Attestation nominative Hadena Limited + Évaluation pratique des acquis",
    },
    {
        "id": "cybersecurite_sensibilisation",
        "title": "Cybersécurité & Bonnes Pratiques",
        "short_desc": "Sensibilisation aux cybermenaces, réflexes face au phishing, gestion sécurisée des accès et protection des données sensibles.",
        "icon": "shield-check",
        "badge_color": "rose",
        "profile": "collaborateurs",
        "profile_label": "Collaborateurs",
        "duration": "1 jour (7h)",
        "duration_badge": "1 jour",
        "level": "Sensibilisation",
        "level_bars": 1,
        "target_audience": "Ensemble des collaborateurs manipulant des postes et données d'entreprise",
        "format": "Intra-entreprise sur site ou visio",
        "price_hint": "Formule session groupe dès 350 000 FCFA",
        "objectives": [
            "Identifier immédiatement les courriels de phishing, spear-phishing et faux ordres de virement",
            "Adopter les réflexes d'hygiène numérique (mots de passe robustes, MFA, verrouillage de session)",
            "Savoir comment réagir et alerter en cas de comportement suspect ou d'incident de sécurité",
        ],
        "prerequisites": "Aucun prérequis technique.",
        "course_outline": [
            "Module 1 : Panorama des cybermenaces actuelles en Côte d'Ivoire et Afrique de l'Ouest",
            "Module 2 : Anatomie d'une attaque par phishing et ateliers d'analyse de faux e-mails",
            "Module 3 : Sécurité des mots de passe, coffres-forts numériques et double facteur (MFA)",
            "Module 4 : Sécurité en déplacement, Wi-Fi publics, clés USB et procédure d'alerte interne",
        ],
        "cert_deliverable": "Attestation d'habilitation à l'hygiène numérique Hadena Limited",
    },
    {
        "id": "data_power_bi",
        "title": "Analyse de Données & Power BI",
        "short_desc": "Collecte, modélisation de données (Power Query, DAX) et conception de tableaux de bord décisionnels interactifs percutants.",
        "icon": "bar-chart-3",
        "badge_color": "amber",
        "profile": "collaborateurs",
        "profile_label": "Collaborateurs & Décideurs",
        "duration": "3 à 5 jours (21h à 35h)",
        "duration_badge": "3 à 5 jours",
        "level": "Intermédiaire à Avancé",
        "level_bars": 2,
        "target_audience": "Contrôleurs de gestion, analystes financiers, marketeurs, managers de pôle",
        "format": "Intra ou Inter-entreprises",
        "price_hint": "À partir de 275 000 FCFA / participant",
        "objectives": [
            "Importer et transformer des données de sources multiples avec Power Query",
            "Maîtriser les formules DAX fondamentales (CALCULATE, RELATED, ratios temporels)",
            "Créer des rapports interactifs dynamiques prêts pour le comité de direction",
        ],
        "prerequisites": "Bonne pratique préalable d'Excel (formules et Tableaux Croisés Dynamiques).",
        "course_outline": [
            "Module 1 : Découverte de l'écosystème Power BI Desktop et cycle décisionnel",
            "Module 2 : Importation, nettoyage et modélisation en étoile dans Power Query",
            "Module 3 : Les bases et subtilités du langage DAX pour les métriques clés",
            "Module 4 : Data Visualisation : graphiques percutants, filtres croisés et publication sur le service cloud",
        ],
        "cert_deliverable": "Attestation Hadena Data Analytics + Préparation à l'examen Microsoft PL-300",
    },
    {
        "id": "admin_systemes_reseaux",
        "title": "Administration Systèmes & Réseaux",
        "short_desc": "Déploiement et administration de Windows Server, Linux, virtualisation (VMware/Hyper-V) et équipements Cisco/Fortinet.",
        "icon": "server",
        "badge_color": "sky",
        "profile": "techniciens",
        "profile_label": "Techniciens & Admins",
        "duration": "5 jours (35h)",
        "duration_badge": "5 jours",
        "level": "Avancé / Technique",
        "level_bars": 3,
        "target_audience": "Administrateurs réseaux, techniciens de maintenance, ingénieurs système",
        "format": "Intra ou Inter-entreprises en lab dédié",
        "price_hint": "À partir de 450 000 FCFA / participant",
        "objectives": [
            "Installer, configurer et sécuriser un contrôleur de domaine Active Directory et DNS/DHCP",
            "Administrer des machines virtuelles et gérer le stockage haute disponibilité",
            "Configurer des commutateurs VLAN, routage sécurisé et règles pare-feu de périmètre",
        ],
        "prerequisites": "Connaissances solides en informatique générale et notions de réseaux TCP/IP.",
        "course_outline": [
            "Module 1 : Déploiement Windows Server, rôles AD DS, GPO et gestion des habilitations",
            "Module 2 : Fondamentaux Linux d'entreprise (gestion des services, droits, scripts shell)",
            "Module 3 : Virtualisation d'infrastructure, hyperviseurs et stratégies de sauvegarde PRA",
            "Module 4 : Configuration switches manageables, VLANs, Wi-Fi d'entreprise et pare-feu",
        ],
        "cert_deliverable": "Attestation d'expertise technique Hadena + Préparation CCNA / Microsoft AZ-800",
    },
    {
        "id": "itil_gouvernance",
        "title": "Gestion des Services IT (ITIL v4)",
        "short_desc": "Structuration du Service Desk, gestion des incidents, problèmes et changements selon les standards internationaux ITIL v4.",
        "icon": "workflow",
        "badge_color": "indigo",
        "profile": "managers",
        "profile_label": "Managers & DSI",
        "duration": "3 jours (21h)",
        "duration_badge": "3 jours",
        "level": "Intermédiaire / Cadre",
        "level_bars": 2,
        "target_audience": "DSI, Responsables informatiques, chefs de projets, superviseurs Helpdesk",
        "format": "Intra ou Inter-entreprises",
        "price_hint": "À partir de 350 000 FCFA / participant",
        "objectives": [
            "Comprendre et appliquer le Système de Valeur des Services (SVS) ITIL v4",
            "Mettre en place un guichet unique (Service Desk) avec SLA garantis",
            "Améliorer continuellement la satisfaction des directions métiers et des utilisateurs finaux",
        ],
        "prerequisites": "Expérience préalable en environnement informatique ou gestion de projet.",
        "course_outline": [
            "Module 1 : Les 4 dimensions et les 7 principes directeurs d'ITIL v4",
            "Module 2 : Pratiques de gestion de services : Gestion des Incidents, Problèmes et Demandes",
            "Module 3 : Pratiques de gestion générale : Amélioration continue et gestion des changements",
            "Module 4 : Cas pratiques de modélisation de catalogue de services et préparation examen",
        ],
        "cert_deliverable": "Attestation Hadena Gouvernance IT + Préparation officielle certification ITIL v4 Foundation",
    },
    {
        "id": "programme_sur_mesure",
        "title": "Ingénierie de Formation sur Mesure",
        "short_desc": "Conception de programmes personnalisés calqués sur vos logiciels métiers, vos processus internes et vos contraintes d'agenda.",
        "icon": "sparkles",
        "badge_color": "purple",
        "profile": "managers",
        "profile_label": "Directions & DRH",
        "duration": "Flexible selon vos besoins",
        "duration_badge": "Sur mesure",
        "level": "Personnalisé",
        "level_bars": 2,
        "target_audience": "Directions générales, DRH, DSI souhaitant former des équipes complètes",
        "format": "Sur site client ou en séminaire dédié",
        "price_hint": "Proposition budgétaire détaillée sous 48h",
        "objectives": [
            "Adapter 100% des contenus aux cas d'usage réels et données fictives de votre secteur",
            "Former vos collaborateurs directement sur vos outils propriétaires (ERP, CRM, portails)",
            "Planifier des sessions en demi-journées ou week-ends pour préserver la continuité d'activité",
        ],
        "prerequisites": "Définis conjointement lors de l'entretien de cadrage pédagogique.",
        "course_outline": [
            "Étape 1 : Diagnostic des compétences initiales et identification des écarts opérationnels",
            "Étape 2 : Co-conception des supports de cours personnalisés et des ateliers pratiques",
            "Étape 3 : Animation dynamique par un consultant-formateur expert du domaine",
            "Étape 4 : Évaluation post-formation et rapport d'impact remis à la direction",
        ],
        "cert_deliverable": "Attestation nominative d'entreprise personnalisée avec livret de synthèse",
    },
]

TRAINING_PROFILES = [
    {"id": "all", "label": "Tous les profils", "count": 6},
    {"id": "collaborateurs", "label": "Collaborateurs & Utilisateurs", "count": 3},
    {"id": "techniciens", "label": "Techniciens & Admins", "count": 1},
    {"id": "managers", "label": "Managers & Décideurs", "count": 2},
]

TRAINING_FORMATS = [
    {
        "id": "intra",
        "title": "Formation Intra-entreprise",
        "badge": "Dans vos locaux ou sur site",
        "icon": "building-2",
        "desc": "Sessions privatisées exclusivement dédiées à vos équipes, organisées dans vos locaux à Abidjan ou partout en Côte d'Ivoire, avec adaptation des exemples à votre contexte d'affaires.",
        "advantages": [
            "Programme ajusté à vos outils et problématiques métiers",
            "Dates et horaires fixés selon vos impératifs d'agenda",
            "Tarif dégressif avantageux pour les groupes de 4 à 15 collaborateurs",
            "Exercices pratiques directement sur vos équipements d'entreprise",
        ],
    },
    {
        "id": "inter",
        "title": "Formation Inter-entreprises",
        "badge": "Sessions collectives en centre",
        "icon": "users",
        "desc": "Sessions collectives en petits groupes (4 à 8 participants max) regroupant des professionnels issus de différentes entreprises dans des salles équipées modernes et climatisées à Abidjan.",
        "advantages": [
            "Idéal pour former 1 ou 2 collaborateurs sans mobiliser tout un service",
            "Partage d'expériences enrichissant avec des pairs d'autres secteurs",
            "Émulation de groupe et lab informatique individuel haute performance",
            "Calendrier de dates régulières tout au long de l'année",
        ],
    },
    {
        "id": "accompagnement",
        "title": "Accompagnement Post-formation",
        "badge": "Ancrage des compétences",
        "icon": "life-buoy",
        "desc": "Parce qu'une formation ne s'arrête pas au dernier jour de cours, nos formateurs restent disponibles pour assister vos apprenants dans la mise en pratique réelle de leurs acquis.",
        "advantages": [
            "Supports de cours complets (PDF, mémentos, fichiers d'exercices corrigés)",
            "Assistance téléassistance / questions-réponses durant 30 jours après la session",
            "Évaluation des acquis à froid après 3 semaines de mise en pratique",
            "Recommandations d'axes de progression remises au responsable formation/RH",
        ],
    },
]

UPCOMING_SESSIONS = [
    {
        "course": "Analyse de Données & Power BI",
        "date": "15 au 18 Décembre 2026",
        "duration": "4 jours (28h)",
        "location": "Abidjan (Cocody)",
        "seats": "3 places disponibles",
        "status": "Inscriptions ouvertes",
    },
    {
        "course": "Cybersécurité & Bonnes Pratiques",
        "date": "08 Janvier 2027",
        "duration": "1 jour (7h)",
        "location": "Abidjan & Format Hybride",
        "seats": "5 places disponibles",
        "status": "Inscriptions ouvertes",
    },
    {
        "course": "Administration Systèmes & Réseaux",
        "date": "19 au 23 Janvier 2027",
        "duration": "5 jours (35h)",
        "location": "Abidjan (Lab Réseau)",
        "seats": "2 places disponibles",
        "status": "Dernières places",
    },
    {
        "course": "Gestion des Services IT (ITIL v4)",
        "date": "02 au 04 Février 2027",
        "duration": "3 jours (21h)",
        "location": "Abidjan (Cocody)",
        "seats": "4 places disponibles",
        "status": "Inscriptions ouvertes",
    },
]

TRAINING_METHODOLOGY = [
    {
        "step": "01",
        "title": "Diagnostic & Cadrage",
        "desc": "Évaluation du niveau initial des participants et définition précise des compétences opérationnelles ciblées.",
    },
    {
        "step": "02",
        "title": "Cas Réels & Ateliers",
        "desc": "80% de pratique, études de cas concrètes et mises en situation inspirées directement de votre secteur.",
    },
    {
        "step": "03",
        "title": "Évaluation & Attestation",
        "desc": "Validation des acquis en fin de session et remise d'une attestation officielle nominative Hadena Limited.",
    },
    {
        "step": "04",
        "title": "Suivi à 30 jours",
        "desc": "Support continu pendant un mois pour répondre aux questions lors de la mise en application sur le terrain.",
    },
]

TRAINING_METRICS = [
    {"target": 350, "prefix": "+", "suffix": "", "label": "Professionnels formés", "sub": "en entreprise à Abidjan"},
    {"target": 98.4, "prefix": "", "suffix": "%", "label": "Taux de satisfaction", "sub": "évaluations à chaud"},
    {"target": 80, "prefix": "", "suffix": "%", "label": "Pratique & Ateliers", "sub": "orientés cas d'usage réels"},
    {"target": 100, "prefix": "", "suffix": "%", "label": "Attestation nominative", "sub": "délivrée à chaque participant"},
]

TRAINING_FAQS = [
    {
        "question": "Les formations délivrent-elles un certificat ou une attestation ?",
        "answer": "Oui. Chaque participant ayant suivi la session avec assiduité et validé les ateliers pratiques reçoit une attestation officielle nominative délivrée par Hadena Limited, détaillant les compétences acquises et le volume horaire. Pour les parcours certifiants (ITIL v4, Power BI, Cisco), nous dispensons les modules de préparation officielle aux examens éditeurs reconnus à l'échelle internationale.",
    },
    {
        "question": "Où se déroulent les formations (sur site ou en centre) ?",
        "answer": "Nous proposons les deux formules selon vos contraintes : en formule Intra-entreprise directement dans vos locaux d'entreprise (à Abidjan ou dans toute la Côte d'Ivoire) avec notre matériel pédagogique mobile, ou en formule Inter-entreprises dans nos salles de séminaires climatisées et équipées à Cocody.",
    },
    {
        "question": "Les formations peuvent-elles être prises en charge par le FDFP ?",
        "answer": "Absolument. Hadena Limited fournit l'ensemble des pièces administratives et contractuelles requises pour la prise en charge FDFP : conventions de formation, plan de cours détaillé, factures proforma certifiées, feuilles d'émargement quotidiennes et bilans pédagogiques.",
    },
    {
        "question": "Quel est le nombre de participants recommandé par session ?",
        "answer": "Afin de garantir un suivi individualisé de haute qualité et une réelle progression de chacun, nos groupes inter-entreprises sont strictement plafonnés à 8 personnes. En formule intra-entreprise, l'effectif idéal se situe entre 4 et 12 collaborateurs par session.",
    },
    {
        "question": "Le matériel informatique et les logiciels sont-ils fournis ?",
        "answer": "Pour les sessions inter-entreprises, chaque participant dispose d'un ordinateur individuel configuré avec l'ensemble des logiciels et licences nécessaires. Pour les sessions intra-entreprise dans vos locaux, nos formateurs apportent les supports, clés d'exercices et peuvent configurer en amont les postes de vos apprenants.",
    },
]


class TrainingView(View):
    """Page Formations professionnelles (dynamique via CMS avec repli sur catalogue initial)."""

    def get(self, request):
        from showcase.models import TrainingModule, TrainingSession

        db_modules = list(TrainingModule.objects.filter(is_active=True).order_by("order", "id"))
        db_sessions = list(TrainingSession.objects.filter(is_active=True).order_by("order", "id"))

        modules = db_modules if db_modules else TRAINING_MODULES
        sessions = db_sessions if db_sessions else UPCOMING_SESSIONS

        if db_modules:
            profiles = [
                {"id": "all", "label": "Tous les profils", "count": len(db_modules)},
                {
                    "id": "collaborateurs",
                    "label": "Collaborateurs & Utilisateurs",
                    "count": sum(1 for m in db_modules if m.profile == "collaborateurs"),
                },
                {
                    "id": "techniciens",
                    "label": "Techniciens & Admins",
                    "count": sum(1 for m in db_modules if m.profile == "techniciens"),
                },
                {
                    "id": "managers",
                    "label": "Managers & Décideurs",
                    "count": sum(1 for m in db_modules if m.profile == "managers"),
                },
            ]
        else:
            profiles = TRAINING_PROFILES

        form = ContactForm(initial={"service": "formation"})
        context = {
            "training_modules": modules,
            "training_profiles": profiles,
            "training_formats": TRAINING_FORMATS,
            "upcoming_sessions": sessions,
            "training_methodology": TRAINING_METHODOLOGY,
            "training_metrics": TRAINING_METRICS,
            "training_faqs": TRAINING_FAQS,
            "references": CLIENT_REFERENCES,
            "form": form,
            "page_title": "Formations informatiques professionnelles | Hadena Limited",
            "meta_description": "Montez en compétences avec nos formations pratiques en bureautique, sécurité, data et administration système à Abidjan.",
        }
        return render(request, "showcase/training.html", context)


class ContactView(View):
    """Page dédiée Contact & Demande de devis."""

    def get(self, request):
        initial_data = {}
        if "service" in request.GET:
            initial_data["service"] = request.GET.get("service")
        form = ContactForm(initial=initial_data)
        return render(request, "showcase/contact.html", {"form": form})

    def post(self, request):
        form = ContactForm(request.POST)
        if form.is_valid():
            contact_msg = form.save(commit=False)
            x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
            if x_forwarded_for:
                contact_msg.ip_address = x_forwarded_for.split(",")[0].strip()
            else:
                contact_msg.ip_address = request.META.get("REMOTE_ADDR")
            contact_msg.save()
            _record_quote_activity(request, contact_msg)

            # Envoi d'e-mail de notification
            try:
                subject = f"[Hadena Site] Nouveau contact de {contact_msg.full_name} ({contact_msg.get_service_display()})"
                body = (
                    f"Nouveau message reçu depuis le site web Hadena Limited :\n\n"
                    f"Nom : {contact_msg.full_name}\n"
                    f"Entreprise : {contact_msg.company or 'N/A'}\n"
                    f"Email : {contact_msg.email}\n"
                    f"Téléphone : {contact_msg.phone}\n"
                    f"Service : {contact_msg.get_service_display()}\n\n"
                    f"Message :\n{contact_msg.message}\n"
                )
                send_mail(
                    subject,
                    body,
                    settings.DEFAULT_FROM_EMAIL,
                    [settings.CONTACT_RECIPIENT],
                    fail_silently=True,
                )
            except Exception as e:
                logger.warning("Échec de l'envoi de l'e-mail de notification: %s", e)

            messages.success(
                request,
                "Votre demande a bien été envoyée ! Un conseiller d'Hadena Limited vous répondra sous 48h ouvrées.",
            )
            return redirect("showcase:contact")
        else:
            messages.error(request, "Veuillez vérifier les champs du formulaire.")
            return render(request, "showcase/contact.html", {"form": form})


@method_decorator(csrf_exempt, name="dispatch")
class SetCookieConsentView(View):
    """Enregistre le choix du visiteur sur les cookies (RGPD). Supporte GET, POST et AJAX."""

    def _handle_consent(self, request, consent_choice):
        choice = "rejected" if consent_choice == "rejected" else "accepted"
        is_ajax = (
            request.headers.get("x-requested-with") == "XMLHttpRequest"
            or "application/json" in request.headers.get("accept", "")
        )

        if is_ajax:
            response = JsonResponse({"status": "ok", "consent": choice})
        else:
            redirect_url = request.META.get("HTTP_REFERER") or "/"
            response = HttpResponseRedirect(redirect_url)

        # Cookie persistant 1 an, SameSite Lax, HttpOnly False pour interopérabilité JS
        response.set_cookie(
            "hadena_cookie_consent",
            choice,
            max_age=365 * 24 * 3600,
            samesite="Lax",
            secure=False,
        )
        return response

    def get(self, request):
        consent_choice = request.GET.get("consent", "accepted")
        return self._handle_consent(request, consent_choice)

    def post(self, request):
        consent_choice = request.POST.get("consent") or request.GET.get("consent", "accepted")
        return self._handle_consent(request, consent_choice)


class MentionsLegalesView(View):
    """Mentions légales et informations réglementaires conformes aux lois ivoiriennes et à l'ARTCI."""

    def get(self, request):
        context = {
            "page_title": "Mentions Légales & Informations Réglementaires | Hadena Limited",
            "meta_description": "Mentions légales de Hadena Limited SARL à Abidjan : identification juridique, hébergement haute sécurité, conformité ARTCI Loi 2013-450, propriété intellectuelle et cookies.",
            "last_updated": "25 novembre 2026",
            "version": "2.1",
            "sections": [
                {"id": "editeur", "title": "Éditeur du site", "icon": "building"},
                {"id": "hebergement", "title": "Hébergement & Infrastructure", "icon": "server"},
                {"id": "donnees-personnelles", "title": "Données Personnelles & ARTCI", "icon": "shield"},
                {"id": "cookies", "title": "Cookies & Traceurs", "icon": "cookie"},
                {"id": "propriete-intellectuelle", "title": "Propriété Intellectuelle", "icon": "copyright"},
                {"id": "responsabilite", "title": "Limitation de Responsabilité", "icon": "scale"},
                {"id": "liens-externes", "title": "Liens Hypertextes & Tiers", "icon": "link"},
                {"id": "droit-applicable", "title": "Droit Applicable & Juridiction", "icon": "gavel"},
                {"id": "credits", "title": "Crédits & Licences", "icon": "code"},
            ],
        }
        return render(request, "legal/mentions_legales.html", context)


class PrivacyPolicyView(View):
    """Politique de confidentialité et protection des données conforme à la loi ivoirienne n° 2013-450, à l'ARTCI et au RGPD."""

    def get(self, request):
        context = {
            "page_title": "Politique de Confidentialité & Protection des Données | Hadena Limited",
            "meta_description": "Politique de confidentialité de Hadena Limited : protection des données selon la Loi ivoirienne n° 2013-450, conformité ARTCI et RGPD. Transparence, droits et sécurité garantis.",
            "last_updated": "25 novembre 2026",
            "version": "2.2",
            "sections": [
                {"id": "essentiel", "title": "L'essentiel en 30 secondes", "icon": "zap"},
                {"id": "engagement", "title": "1. Engagement & Cadre Légal (ARTCI & RGPD)", "icon": "shield-check"},
                {"id": "responsable", "title": "2. Responsable du Traitement & DPO", "icon": "building-2"},
                {"id": "donnees", "title": "3. Données Collectées", "icon": "database"},
                {"id": "bases-legales", "title": "4. Finalités & Bases Légales", "icon": "target"},
                {"id": "destinataires", "title": "5. Destinataires & Transferts", "icon": "send"},
                {"id": "conservation", "title": "6. Durées de Conservation", "icon": "hourglass"},
                {"id": "droits", "title": "7. Vos Droits & Voies de Recours (ARTCI)", "icon": "award"},
                {"id": "cookies", "title": "8. Cookies & Traceurs Techniques", "icon": "cookie"},
                {"id": "contact-dpo", "title": "9. Contact & Exercice des Droits", "icon": "mail"},
            ],
        }
        return render(request, "legal/privacy.html", context)
