from decimal import Decimal

from django.core.management.base import BaseCommand

from store.models import Category, Product

INITIAL_CATEGORIES = [
    {
        "name": "Postes & Laptops Pro",
        "slug": "postes-laptops-pro",
        "description": "Ordinateurs portables professionnels, stations de travail fixes et écrans ergonomiques prêts à déployer.",
        "icon_name": "laptop",
        "order": 1,
    },
    {
        "name": "Serveurs & Énergie",
        "slug": "serveurs-energie",
        "description": "Serveurs rack/tour, baies de stockage NAS haute disponibilité et onduleurs de protection électrique.",
        "icon_name": "server",
        "order": 2,
    },
    {
        "name": "Réseaux & Sécurité",
        "slug": "reseaux-securite",
        "description": "Switches manageables, pare-feux nouvelle génération, routeurs d'entreprise et bornes Wi-Fi 6.",
        "icon_name": "wifi",
        "order": 3,
    },
    {
        "name": "Périphériques & Imagerie",
        "slug": "peripheriques-imagerie",
        "description": "Imprimantes laser réseau multifonctions, scanners grand volume et solutions d'impression d'entreprise.",
        "icon_name": "printer",
        "order": 4,
    },
    {
        "name": "Licences & Cloud",
        "slug": "licences-cloud",
        "description": "Suites bureautiques Microsoft 365, systèmes Windows Pro, antivirus EDR et solutions de sauvegarde.",
        "icon_name": "shield",
        "order": 5,
    },
]

INITIAL_PRODUCTS = [
    {
        "category_slug": "postes-laptops-pro",
        "name": "HP EliteBook 840 G10 — Core i7 / 16 Go / 512 Go SSD",
        "slug": "hp-elitebook-840-g10-i7",
        "sku": "HAD-PC-HP840G10",
        "brand": "HP",
        "short_desc": "Ultrabook professionnel 14\" robuste et sécurisé pour cadres, consultants et directions métiers.",
        "technical_specs": (
            "Processeur : Intel Core i7-1355U (13e génération, jusqu'à 5.0 GHz)\n"
            "Mémoire vive : 16 Go DDR5-5200 MHz\n"
            "Stockage : 512 Go SSD NVMe PCIe Gen4\n"
            "Écran : 14 pouces FHD IPS antireflet (1920x1080)\n"
            "Système : Windows 11 Professionnel 64 bits préinstallé\n"
            "Sécurité : Lecteur d'empreintes, TPM 2.0, obturateur webcam\n"
            "Connectique : 2x Thunderbolt 4, 2x USB-A, HDMI 2.1, Wi-Fi 6E"
        ),
        "price": Decimal("895000"),
        "promo_price": Decimal("845000"),
        "stock_status": "in_stock",
        "delivery_delay": "24h ouvrées à Abidjan",
        "warranty": "Garantie constructeur HP 3 ans",
        "is_featured": True,
    },
    {
        "category_slug": "postes-laptops-pro",
        "name": "Dell Latitude 5540 — Core i5 / 16 Go / 512 Go SSD",
        "slug": "dell-latitude-5540-i5",
        "sku": "HAD-PC-LAT5540",
        "brand": "Dell",
        "short_desc": "PC portable bureautique 15.6\" endurant avec pavé numérique, idéal pour les équipes financières et opérationnelles.",
        "technical_specs": (
            "Processeur : Intel Core i5-1335U (10 cœurs)\n"
            "Mémoire vive : 16 Go DDR4 (extensible jusqu'à 64 Go)\n"
            "Stockage : 512 Go SSD M.2 PCIe NVMe\n"
            "Écran : 15,6 pouces Full HD IPS antireflet\n"
            "Système : Windows 11 Professionnel\n"
            "Réseau : Port RJ45 Gigabit natif, Wi-Fi 6E, Bluetooth 5.3\n"
            "Autonomie : Batterie ExpressCharge longue durée"
        ),
        "price": Decimal("685000"),
        "promo_price": None,
        "stock_status": "in_stock",
        "delivery_delay": "24h à 48h à Abidjan",
        "warranty": "Garantie Dell ProSupport 1 an",
        "is_featured": True,
    },
    {
        "category_slug": "postes-laptops-pro",
        "name": "Lenovo ThinkCentre M70q Tiny + Écran 24\" FHD",
        "slug": "lenovo-thinkcentre-m70q-pack-24",
        "sku": "HAD-DT-M70Q24",
        "brand": "Lenovo",
        "short_desc": "Pack poste fixe compact haute fiabilité avec moniteur 24 pouces Full HD, clavier et souris sans fil.",
        "technical_specs": (
            "Format : Ultra-compact 1L (fixable VESA derrière écran)\n"
            "Processeur : Intel Core i5-13400T\n"
            "Mémoire vive : 16 Go DDR4\n"
            "Stockage : 512 Go SSD NVMe\n"
            "Moniteur inclus : Lenovo ThinkVision 23.8\" Full HD IPS\n"
            "Système : Windows 11 Pro + Suite sécurité ThinkShield"
        ),
        "price": Decimal("560000"),
        "promo_price": Decimal("525000"),
        "stock_status": "in_stock",
        "delivery_delay": "24h à 48h à Abidjan",
        "warranty": "Garantie Lenovo 3 ans sur site",
        "is_featured": False,
    },
    {
        "category_slug": "serveurs-energie",
        "name": "Serveur Rack Dell PowerEdge R350 — Xeon E-2336 / 32 Go / 2x 1.2 To SAS",
        "slug": "dell-poweredge-r350-xeon",
        "sku": "HAD-SRV-PER350",
        "brand": "Dell",
        "short_desc": "Serveur rack 1U performant pour PME, contrôleur de domaine Active Directory, ERP et virtualisation.",
        "technical_specs": (
            "Châssis : Rack 1U (Rails inclus)\n"
            "Processeur : Intel Xeon E-2336 (6 cœurs, 2.9 GHz)\n"
            "Mémoire : 32 Go ECC UDIMM 3200MT/s\n"
            "Disques : 2x 1.2 To SAS 10K RPM Hot-Plug (RAID 1 configuré)\n"
            "Contrôleur : PERC H755 Adapter\n"
            "Alimentation : Double alimentation redondante 600W Hot-Plug\n"
            "Administration : iDRAC9 Enterprise inclus"
        ),
        "price": Decimal("2450000"),
        "promo_price": None,
        "stock_status": "on_order",
        "delivery_delay": "5 à 7 jours ouvrés",
        "warranty": "Garantie Dell Basic 3 ans",
        "is_featured": True,
    },
    {
        "category_slug": "serveurs-energie",
        "name": "Serveur NAS Synology RackStation RS822+ (4 baies + 16 To)",
        "slug": "synology-rackstation-rs822-16to",
        "sku": "HAD-NAS-RS822",
        "brand": "Synology",
        "short_desc": "Baie de stockage réseau centralisée avec 4 disques IronWolf Pro 4 To pour sauvegarde immuable et partage de fichiers.",
        "technical_specs": (
            "Format : Rack 1U 4 baies extensible\n"
            "Capacité incluse : 16 To bruts (4x 4 To SATA Enterprise)\n"
            "Processeur : AMD Ryzen V1500B Quad-Core\n"
            "Mémoire : 4 Go DDR4 ECC (extensible 32 Go)\n"
            "Réseau : 4 ports RJ45 1GbE (agrégation de liens)\n"
            "Fonctions : Active Backup for Business, Snapshot Replication, VPN"
        ),
        "price": Decimal("1490000"),
        "promo_price": Decimal("1390000"),
        "stock_status": "in_stock",
        "delivery_delay": "24h à 48h à Abidjan",
        "warranty": "Garantie constructeur 3 ans",
        "is_featured": False,
    },
    {
        "category_slug": "serveurs-energie",
        "name": "Onduleur APC Smart-UPS Online 3000VA / 2700W Rack/Tour",
        "slug": "apc-smart-ups-srt-3000va",
        "sku": "HAD-PWR-APC3000",
        "brand": "APC Schneider",
        "short_desc": "Protection électrique double conversion On-Line pour baies serveurs, switches cœur et équipements critiques.",
        "technical_specs": (
            "Technologie : Double conversion On-Line pure sinusoïdale\n"
            "Puissance : 3000 VA / 2700 Watts\n"
            "Format : Convertible Rack 2U / Tour avec écran LCD\n"
            "Sorties : 8x IEC C13 + 2x IEC C19\n"
            "Supervision : Port USB, Série et emplacement carte réseau NMC"
        ),
        "price": Decimal("1180000"),
        "promo_price": None,
        "stock_status": "in_stock",
        "delivery_delay": "24h ouvrées à Abidjan",
        "warranty": "Garantie APC 2 ans (batteries incluses)",
        "is_featured": False,
    },
    {
        "category_slug": "reseaux-securite",
        "name": "Firewall Fortinet FortiGate 60F — Pack UTM 1 an inclus",
        "slug": "fortinet-fortigate-60f-utm",
        "sku": "HAD-SEC-FG60F",
        "brand": "Fortinet",
        "short_desc": "Passerelle de sécurité nouvelle génération (NGFW), VPN IPsec/SSL, filtrage applicatif et protection anti-ransomware.",
        "technical_specs": (
            "Débit Firewall : Jusqu'à 10 Gbps\n"
            "Débit Protection Menaces (IPS/AV) : 700 Mbps\n"
            "Interfaces : 10x ports RJ45 GE (2x WAN, 1x DMZ, 7x Switch interne)\n"
            "Utilisateurs recommandés : 15 à 50 collaborateurs\n"
            "Licence incluse : FortiGuard UTM Bundle 1 an + Support FortiCare 24x7"
        ),
        "price": Decimal("875000"),
        "promo_price": Decimal("820000"),
        "stock_status": "in_stock",
        "delivery_delay": "24h à 48h (pré-configuration sur devis)",
        "warranty": "Support officiel Fortinet 1 an inclus",
        "is_featured": True,
    },
    {
        "category_slug": "reseaux-securite",
        "name": "Switch Cisco Catalyst 1200-24P-4G — 24 Ports PoE+ Manageable",
        "slug": "cisco-catalyst-1200-24p-poe",
        "sku": "HAD-NET-C120024P",
        "brand": "Cisco",
        "short_desc": "Switch Gigabit 24 ports PoE+ (budget 195W) avec 4 uplinks SFP pour téléphones IP, caméras et bornes Wi-Fi.",
        "technical_specs": (
            "Ports : 24x RJ45 10/100/1000 PoE+ (195W) + 4x 1G SFP\n"
            "Administration : Web GUI intuitif, CLI, SNMP, VLAN 802.1Q\n"
            "Capacité de commutation : 56 Gbps\n"
            "Qualité de service : QoS avancée pour VoIP et visioconférence\n"
            "Montage : Rack 19 pouces (équerres fournies)"
        ),
        "price": Decimal("620000"),
        "promo_price": None,
        "stock_status": "in_stock",
        "delivery_delay": "24h à 48h à Abidjan",
        "warranty": "Garantie matérielle limitée à vie Cisco",
        "is_featured": False,
    },
    {
        "category_slug": "peripheriques-imagerie",
        "name": "Imprimante Multifonction Laser HP Color LaserJet Pro M479fdw",
        "slug": "hp-color-laserjet-pro-m479fdw",
        "sku": "HAD-PRT-HPM479",
        "brand": "HP",
        "short_desc": "Multifonction couleur réseau 4-en-1 rapide avec impression recto-verso automatique, Wi-Fi et chargeur scanner 50 pages.",
        "technical_specs": (
            "Fonctions : Impression, Copie, Numérisation, Fax\n"
            "Vitesse : Jusqu'à 27 pages/min (Noir & Couleur)\n"
            "Recto-verso : Automatique en impression et numérisation (DADF)\n"
            "Connectivité : Ethernet Gigabit, Wi-Fi Dual Band, USB Direct\n"
            "Volume mensuel conseillé : 750 à 4 000 pages/mois"
        ),
        "price": Decimal("540000"),
        "promo_price": None,
        "stock_status": "in_stock",
        "delivery_delay": "24h à 48h à Abidjan",
        "warranty": "Garantie HP 1 an",
        "is_featured": False,
    },
    {
        "category_slug": "licences-cloud",
        "name": "Microsoft 365 Business Standard — Licence Annuelle (1 Utilisateur)",
        "slug": "microsoft-365-business-standard-1an",
        "sku": "HAD-LIC-M365STD",
        "brand": "Microsoft",
        "short_desc": "Suite Office complète installable (Word, Excel, PowerPoint, Outlook), messagerie Exchange 50 Go, Teams et 1 To OneDrive.",
        "technical_specs": (
            "Applications bureau incluses : Word, Excel, PowerPoint, Outlook, Access\n"
            "Messagerie Pro : Exchange Online boîte 50 Go (@votreentreprise.ci)\n"
            "Collaboration : Microsoft Teams, SharePoint Online, 1 To OneDrive\n"
            "Installation : Jusqu'à 5 PC/Mac + 5 tablettes + 5 smartphones par utilisateur\n"
            "Durée : Abonnement officiel 12 mois avec facture conforme Hadena"
        ),
        "price": Decimal("98000"),
        "promo_price": Decimal("92000"),
        "stock_status": "in_stock",
        "delivery_delay": "Activation sous 2 heures ouvrées",
        "warranty": "Support déploiement tenant Microsoft inclus",
        "is_featured": True,
    },
    {
        "category_slug": "licences-cloud",
        "name": "Kaspersky Endpoint Security Cloud — Pack 10 Postes (1 An)",
        "slug": "kaspersky-endpoint-security-cloud-10p",
        "sku": "HAD-LIC-KASP10",
        "brand": "Kaspersky",
        "short_desc": "Protection centralisée anti-ransomware, EDR et contrôle web pour 10 postes Windows/macOS et serveurs de fichiers.",
        "technical_specs": (
            "Nombre d'appareils : 10 postes Windows/Mac + 10 mobiles\n"
            "Console d'administration : Cloud hébergé sécurisé\n"
            "Protections : Anti-ransomware, pare-feu, analyse comportementale, contrôle périphériques USB\n"
            "Durée : Licence officielle 12 mois"
        ),
        "price": Decimal("240000"),
        "promo_price": Decimal("215000"),
        "stock_status": "in_stock",
        "delivery_delay": "Livraison clé sous 2 heures",
        "warranty": "Support déploiement Hadena inclus",
        "is_featured": False,
    },
    {
        "category_slug": "licences-cloud",
        "name": "Microsoft Windows 11 Professionnel — Licence OEM / CSP Officielle",
        "slug": "microsoft-windows-11-professionnel-licence",
        "sku": "HAD-LIC-WIN11PRO",
        "brand": "Microsoft",
        "short_desc": "Système d'exploitation professionnel officiel avec chiffrement BitLocker, jonction domaine Active Directory et Bureau à distance.",
        "technical_specs": (
            "Édition : Windows 11 Professionnel 64 bits (Français)\n"
            "Fonctions pro : BitLocker, Active Directory / Entra ID, Hyper-V, Remote Desktop\n"
            "Activation : Clé officielle vérifiable Microsoft"
        ),
        "price": Decimal("135000"),
        "promo_price": None,
        "stock_status": "in_stock",
        "delivery_delay": "Livraison immédiate",
        "warranty": "Conformité audit logiciel garantie",
        "is_featured": False,
    },
]


class Command(BaseCommand):
    help = "Initialise les catégories et produits de démonstration du Store Hadena."

    def handle(self, *args, **options):
        cat_map = {}
        created_cats = 0
        for cat_data in INITIAL_CATEGORIES:
            cat, created = Category.objects.update_or_create(
                slug=cat_data["slug"],
                defaults={
                    "name": cat_data["name"],
                    "description": cat_data["description"],
                    "icon_name": cat_data["icon_name"],
                    "order": cat_data["order"],
                    "is_active": True,
                },
            )
            cat_map[cat.slug] = cat
            if created:
                created_cats += 1

        created_prods = 0
        for prod_data in INITIAL_PRODUCTS:
            cat = cat_map[prod_data["category_slug"]]
            _, created = Product.objects.update_or_create(
                sku=prod_data["sku"],
                defaults={
                    "category": cat,
                    "name": prod_data["name"],
                    "slug": prod_data["slug"],
                    "brand": prod_data["brand"],
                    "short_desc": prod_data["short_desc"],
                    "technical_specs": prod_data["technical_specs"],
                    "price": prod_data["price"],
                    "promo_price": prod_data["promo_price"],
                    "stock_status": prod_data["stock_status"],
                    "delivery_delay": prod_data["delivery_delay"],
                    "warranty": prod_data["warranty"],
                    "is_featured": prod_data["is_featured"],
                    "is_active": True,
                },
            )
            if created:
                created_prods += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Catalogue Store initialisé : {len(cat_map)} catégories ({created_cats} créées), "
                f"{len(INITIAL_PRODUCTS)} matériels/licences ({created_prods} créés)."
            )
        )
