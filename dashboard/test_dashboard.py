from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase
from django.urls import reverse

from showcase.models import (
    ActivityLog,
    ClientReference,
    ContactMessage,
    DailySiteStat,
    MediaAsset,
    ServiceItem,
    SiteConfiguration,
    SitePageContent,
    TrainingModule,
    TrainingSession,
)
from store.models import Category, Order, Product

User = get_user_model()


class DashboardModuleTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.staff_user = User.objects.create_user(
            username="admin_ivan",
            email="i.yao@hadena-limited.com",
            password="StaffPassword2026!",
            is_staff=True,
        )
        self.normal_user = User.objects.create_user(
            username="client_lambda",
            email="client@entreprise.ci",
            password="ClientPassword2026!",
            is_staff=False,
        )
        self.category = Category.objects.create(
            name="Serveurs & Énergie",
            slug="serveurs-energie",
            icon_name="server",
            order=1,
            is_active=True,
        )
        self.order = Order.objects.create(
            order_number="CMD-2026-0777",
            order_type="direct_order",
            is_guest=True,
            full_name="Moussa Traoré",
            company_name="Banque Atlantique",
            email="m.traore@atlantique.ci",
            phone="+225 07 00 11 22",
            shipping_address="Plateau, Abidjan",
            payment_method="delivery",
            status="pending",
            total_amount=Decimal("1250000"),
        )
        self.contact_msg = ContactMessage.objects.create(
            full_name="Koffi Ange",
            company="Ivoire Logistique",
            email="koffi@ivoirelog.ci",
            phone="+225 05 44 33 22",
            service="securite",
            message="Besoin d'un audit complet de notre infrastructure réseau et pare-feu.",
            consent_gdpr=True,
        )

    def _login_staff(self):
        res = self.client.post(
            reverse("dashboard:login"),
            {"identifier": "i.yao@hadena-limited.com", "password": "StaffPassword2026!"},
            follow=True,
        )
        self.assertEqual(res.status_code, 200)

    def test_dashboard_access_control(self):
        # Anonyme -> redirection vers /dashboard/connexion/
        res_anon = self.client.get(reverse("dashboard:overview"))
        self.assertEqual(res_anon.status_code, 302)
        self.assertIn("/dashboard/connexion/", res_anon.url)

        # Client normal (non staff) -> bloqué et redirigé vers son espace client
        self.client.force_login(self.normal_user)
        res_non_staff = self.client.get(reverse("dashboard:overview"))
        self.assertEqual(res_non_staff.status_code, 302)
        self.assertIn("/store/compte/", res_non_staff.url)

        # Staff -> accès autorisé
        self.client.logout()
        self._login_staff()
        res_staff = self.client.get(reverse("dashboard:overview"))
        self.assertEqual(res_staff.status_code, 200)
        self.assertContains(res_staff, self.order.order_number)
        self.assertContains(res_staff, self.contact_msg.full_name)

    def test_order_status_update_and_notification(self):
        self._login_staff()
        url = reverse("dashboard:order_detail", kwargs={"order_number": self.order.order_number})
        res = self.client.post(
            url,
            {
                "status": "shipped",
                "internal_notes": "Livreur parti pour le Plateau à 10h.",
                "notify_customer": True,
            },
            follow=True,
        )
        self.assertEqual(res.status_code, 200)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "shipped")
        self.assertIn("Plateau", self.order.internal_notes)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("m.traore@atlantique.ci", mail.outbox[0].to)

    def test_inbox_messages_consultation_and_processing(self):
        self._login_staff()
        list_res = self.client.get(reverse("dashboard:messages_list"), {"etat": "nouveaux"})
        self.assertContains(list_res, "Koffi Ange")

        detail_url = reverse("dashboard:message_detail", kwargs={"pk": self.contact_msg.id})
        res_detail = self.client.get(detail_url)
        self.assertContains(res_detail, "audit complet de notre infrastructure")

        # Traitement rapide en 1 clic
        res_mark = self.client.post(detail_url, {"quick_action": "mark_processed"}, follow=True)
        self.assertEqual(res_mark.status_code, 200)
        self.contact_msg.refresh_from_db()
        self.assertTrue(self.contact_msg.is_processed)

    def test_catalog_product_creation_from_dashboard(self):
        self._login_staff()
        res = self.client.post(
            reverse("dashboard:product_add"),
            {
                "category": self.category.id,
                "name": "Onduleur Eaton 5P 1550i Rack",
                "slug": "onduleur-eaton-5p-1550i",
                "sku": "HAD-EAT-1550",
                "brand": "Eaton",
                "short_desc": "Onduleur professionnel Line-Interactive.",
                "technical_specs": "Puissance : 1550 VA",
                "price": "650000",
                "stock_status": "in_stock",
                "delivery_delay": "24h à Abidjan",
                "warranty": "Garantie 2 ans",
                "is_featured": True,
                "is_active": True,
            },
            follow=True,
        )
        self.assertEqual(res.status_code, 200)
        self.assertTrue(Product.objects.filter(sku="HAD-EAT-1550").exists())

        # Visible sur la page publique Matériels & Logiciels
        pub_res = self.client.get(reverse("showcase:products"))
        self.assertContains(pub_res, "Onduleur Eaton 5P 1550i Rack")

    def test_cms_site_settings_and_trainings_update_public_site(self):
        self._login_staff()
        # 1. Mise à jour CMS des paramètres du site principal
        res_cms = self.client.post(
            reverse("dashboard:cms_settings"),
            {
                "company_name": "Hadena Limited",
                "company_tagline": "Un monde au potentiel illimité",
                "manager_name": "Aurore AGNERO",
                "manager_role": "Gérante",
                "contact_email": "contact@hadena.net",
                "contact_phone_primary": "+225 07 09 779 787",
                "contact_phone_secondary": "+225 05 85 03 16 16",
                "whatsapp_number": "2250709779787",
                "contact_address": "Cocody Washington, Abidjan – Côte d'Ivoire",
                "business_hours": "Lun - Ven : 8h00 - 18h00",
                "facebook_url": "https://www.facebook.com/hadena.limited",
                "linkedin_url": "https://www.linkedin.com/company/hadena-limited",
                "default_meta_title": "Hadena Limited | Solutions IT Abidjan",
                "default_meta_description": "Description SEO mise à jour via CMS.",
                "home_hero_subtitle": "Texte CMS personnalisé pour les systèmes d'information d'entreprise.",
                "about_section_title": "Titre CMS Qui sommes-nous",
                "about_section_paragraph1": "Paragraphe 1 personnalisé.",
                "about_section_paragraph2": "Paragraphe 2 personnalisé.",
            },
            follow=True,
        )
        self.assertEqual(res_cms.status_code, 200)
        cfg = SiteConfiguration.get_solo()
        self.assertEqual(cfg.contact_email, "contact@hadena.net")

        home_res = self.client.get(reverse("showcase:home"))
        self.assertContains(home_res, "Texte CMS personnalisé pour les systèmes")
        self.assertContains(home_res, "contact@hadena.net")

        # 2. Ajout dynamique d'un module et d'une session de formation
        self.client.post(
            reverse("dashboard:training_module_add"),
            {
                "slug_id": "devops-docker-cloud",
                "title": "DevOps, Docker & Cloud Sécurisé",
                "short_desc": "Conteneurisation et déploiement continu pour équipes IT.",
                "profile": "techniciens",
                "profile_label": "Techniciens & Admins",
                "badge_color": "sky",
                "duration": "3 jours (21h)",
                "duration_badge": "3 jours",
                "level": "Avancé",
                "level_bars": 3,
                "target_audience": "Ingénieurs système & développeurs",
                "format": "Intra ou Inter-entreprises",
                "price_hint": "350 000 FCFA / participant",
                "objectives_text": "Maîtriser Docker et Docker Compose",
                "prerequisites": "Notions Linux",
                "course_outline_text": "Module 1 : Fondamentaux Docker",
                "cert_deliverable": "Attestation DevOps Hadena",
                "order": 1,
                "is_active": True,
            },
            follow=True,
        )
        self.client.post(
            reverse("dashboard:training_session_manage"),
            {
                "course": "DevOps, Docker & Cloud Sécurisé",
                "date": "10 au 12 Mars 2027",
                "duration": "3 jours",
                "location": "Abidjan (Cocody)",
                "seats": "5 places disponibles",
                "status": "Inscriptions ouvertes",
                "order": 1,
                "is_active": True,
            },
            follow=True,
        )

        self.assertTrue(TrainingModule.objects.filter(slug_id="devops-docker-cloud").exists())
        self.assertTrue(TrainingSession.objects.filter(course="DevOps, Docker & Cloud Sécurisé").exists())

        train_res = self.client.get(reverse("showcase:training"))
        self.assertContains(train_res, "DevOps, Docker &amp; Cloud Sécurisé")
        self.assertContains(train_res, "10 au 12 Mars 2027")

    def test_quotes_workflow_and_attribution(self):
        self._login_staff()
        list_res = self.client.get(reverse("dashboard:quotes_list"))
        self.assertEqual(list_res.status_code, 200)
        self.assertContains(list_res, self.contact_msg.full_name)

        detail_url = reverse("dashboard:quote_detail", kwargs={"pk": self.contact_msg.id})
        res = self.client.post(
            detail_url,
            {
                "status": "quoted",
                "assigned_to": self.staff_user.id,
                "is_processed": True,
                "notes": "Devis chiffré envoyé au client par mail.",
            },
            follow=True,
        )
        self.assertEqual(res.status_code, 200)
        self.contact_msg.refresh_from_db()
        self.assertEqual(self.contact_msg.status, "quoted")
        self.assertEqual(self.contact_msg.assigned_to, self.staff_user)
        self.assertTrue(self.contact_msg.is_processed)
        self.assertTrue(ActivityLog.objects.filter(module="Demandes de devis").exists())

    def test_services_crud_and_public_visibility(self):
        self._login_staff()
        add_res = self.client.post(
            reverse("dashboard:service_add"),
            {
                "slug_id": "cloud-souverain",
                "slug": "cloud-souverain",
                "title": "Hébergement & Cloud Souverain",
                "short_desc": "Serveurs privés et sauvegardes hébergées.",
                "full_desc": "Infrastructure virtuelle haute disponibilité pour entreprises.",
                "icon": "server",
                "family": "infrastructure_securite",
                "family_label": "Infrastructures & Sécurité",
                "action_label": "Demander une architecture",
                "image_filename": "systemes_reseaux.jpg",
                "tech_badges_text": "Proxmox, Veeam, Ceph",
                "deliverables_text": "Plan PRA\nMonitoring 24/7",
                "order": 10,
                "is_highlight": False,
                "is_published": True,
            },
            follow=True,
        )
        self.assertEqual(add_res.status_code, 200)
        svc = ServiceItem.objects.get(slug="cloud-souverain")

        pub_res = self.client.get(reverse("showcase:services"))
        self.assertContains(pub_res, "Hébergement &amp; Cloud Souverain")

        # Masquage 1 clic
        self.client.post(reverse("dashboard:service_toggle", kwargs={"pk": svc.id}), follow=True)
        svc.refresh_from_db()
        self.assertFalse(svc.is_published)

    def test_references_media_pages_and_users_modules(self):
        self._login_staff()

        # 1. Références clients
        self.client.post(
            reverse("dashboard:reference_add"),
            {
                "name": "Petro Ivoire SA",
                "sector": "Énergie & Distribution",
                "description": "Déploiement réseau multi-stations.",
                "logo_filename": "",
                "website_url": "https://petroivoire.ci",
                "order": 99,
                "is_active": True,
            },
            follow=True,
        )
        ref = ClientReference.objects.get(name="Petro Ivoire SA")
        ref_res = self.client.get(reverse("dashboard:references_list"))
        self.assertContains(ref_res, "Petro Ivoire SA")
        self.client.post(reverse("dashboard:reference_toggle", kwargs={"pk": ref.id}), follow=True)
        ref.refresh_from_db()
        self.assertFalse(ref.is_active)
        self.client.post(reverse("dashboard:reference_delete", kwargs={"pk": ref.id}), follow=True)
        self.assertFalse(ClientReference.objects.filter(id=ref.id).exists())

        # 2. Médias
        fake_img = SimpleUploadedFile("test_banner.png", b"PNGDATA", content_type="image/png")
        self.client.post(
            reverse("dashboard:media_list"),
            {
                "title": "Bannière Test Dashboard",
                "category": "image",
                "file": fake_img,
                "description": "Image test",
            },
            follow=True,
        )
        asset = MediaAsset.objects.get(title="Bannière Test Dashboard")
        self.client.post(reverse("dashboard:media_delete", kwargs={"pk": asset.id}), follow=True)
        self.assertFalse(MediaAsset.objects.filter(id=asset.id).exists())

        # 3. Pages du site
        page = SitePageContent.objects.create(
            page_key="about",
            title="Qui sommes-nous",
            permalink="/a-propos/",
            hero_badge="À propos",
            hero_title="Hadena Limited",
            hero_subtitle="Partenaire IT de confiance.",
            meta_title="Qui sommes-nous ? | Hadena Limited",
            meta_description="Présentation de Hadena Limited.",
            is_published=True,
        )
        self.client.post(
            reverse("dashboard:page_edit", kwargs={"pk": page.id}),
            {
                "title": "Qui sommes-nous",
                "permalink": "/a-propos/",
                "hero_badge": "À propos",
                "hero_title": "Hadena Limited Abidjan",
                "hero_subtitle": "Sous-titre mis à jour via Pages du site.",
                "meta_title": "Qui sommes-nous ? | Hadena Limited",
                "meta_description": "Meta mise à jour.",
                "is_published": True,
            },
            follow=True,
        )
        page.refresh_from_db()
        self.assertEqual(page.hero_title, "Hadena Limited Abidjan")

        # 4. Utilisateurs & Permissions
        self.client.post(
            reverse("dashboard:user_add"),
            {
                "username": "manager_kone",
                "first_name": "Salimata",
                "last_name": "Koné",
                "email": "s.kone@hadena.net",
                "password": "StrongStaffPass2026!",
                "password_confirm": "StrongStaffPass2026!",
                "is_staff": True,
                "is_superuser": False,
                "is_active": True,
            },
            follow=True,
        )
        new_u = User.objects.get(username="manager_kone")
        self.assertTrue(new_u.is_staff)
        self.client.post(reverse("dashboard:user_toggle", kwargs={"pk": new_u.id}), follow=True)
        new_u.refresh_from_db()
        self.assertFalse(new_u.is_active)

    def test_analytics_middleware_counts_public_visitors(self):
        before = DailySiteStat.objects.count()
        res = self.client.get(reverse("showcase:home"))
        self.assertEqual(res.status_code, 200)
        self.assertGreaterEqual(DailySiteStat.objects.count(), max(before, 1))
        stat = DailySiteStat.objects.first()
        self.assertGreaterEqual(stat.visitors_count, 1)

    def test_notifications_api_mark_read_and_mark_all(self):
        self._login_staff()
        api_url = reverse("dashboard:notifications_api")
        res = self.client.get(api_url)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertGreaterEqual(data["count"], 2)

        # Marquer une notification lue
        first_key = data["items"][0]["key"]
        mark_url = reverse("dashboard:notifications_mark_read")
        res_single = self.client.post(mark_url, {"notif_key": first_key})
        self.assertEqual(res_single.status_code, 200)
        self.assertEqual(res_single.json()["count"], data["count"] - 1)

        # Tout marquer lu
        res_all = self.client.post(mark_url, {"all": "1"})
        self.assertEqual(res_all.status_code, 200)
        self.assertEqual(res_all.json()["count"], 0)

    def test_orders_export_csv_xlsx_pdf(self):
        self._login_staff()
        for fmt, expected_ct in [
            ("csv", "text/csv"),
            ("xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
            ("pdf", "application/pdf"),
        ]:
            res = self.client.get(reverse("dashboard:orders_export", kwargs={"fmt": fmt}))
            self.assertEqual(res.status_code, 200)
            self.assertIn(expected_ct, res["Content-Type"])
            self.assertGreater(len(res.content), 20)

    def test_users_list_includes_store_clients(self):
        self._login_staff()
        res_all = self.client.get(reverse("dashboard:users_list"))
        self.assertEqual(res_all.status_code, 200)
        self.assertContains(res_all, "client_lambda")
        self.assertContains(res_all, "Client Store")

        res_clients = self.client.get(reverse("dashboard:users_list"), {"role": "clients"})
        self.assertEqual(res_clients.status_code, 200)
        self.assertContains(res_clients, "@client_lambda")
        self.assertNotContains(res_clients, "@admin_ivan")
        self.assertNotIn(self.staff_user, list(res_clients.context["users_list"]))
