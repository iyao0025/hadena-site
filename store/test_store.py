from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import Client, TestCase
from django.urls import reverse

from store.models import Category, CustomerProfile, Order, Product

User = get_user_model()


class StoreModuleTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.cat_servers = Category.objects.create(
            name="Serveurs & Énergie",
            slug="serveurs-energie",
            icon_name="server",
            order=1,
            is_active=True,
        )
        self.cat_network = Category.objects.create(
            name="Réseaux & Sécurité",
            slug="reseaux-securite",
            icon_name="wifi",
            order=2,
            is_active=True,
        )
        self.prod_server = Product.objects.create(
            category=self.cat_servers,
            name="Serveur Dell PowerEdge R350",
            slug="serveur-dell-r350",
            sku="HAD-SRV-R350",
            brand="Dell",
            short_desc="Serveur rack 1U haute disponibilité.",
            technical_specs="CPU : Xeon\nRAM : 32 Go",
            price=Decimal("2000000"),
            promo_price=Decimal("1850000"),
            stock_status="in_stock",
            is_featured=True,
            is_active=True,
        )
        self.prod_fw = Product.objects.create(
            category=self.cat_network,
            name="Firewall FortiGate 60F",
            slug="fortigate-60f",
            sku="HAD-SEC-60F",
            brand="Fortinet",
            short_desc="Pare-feu nouvelle génération.",
            technical_specs="Débit : 10 Gbps",
            price=Decimal("800000"),
            stock_status="on_order",
            is_active=True,
        )
        self.prod_out = Product.objects.create(
            category=self.cat_network,
            name="Switch Épuisé",
            slug="switch-epuise",
            sku="HAD-OUT-01",
            brand="Cisco",
            short_desc="Indisponible temporairement.",
            technical_specs="Ports : 24",
            price=Decimal("500000"),
            stock_status="out_of_stock",
            is_active=True,
        )

    def test_products_page_is_store_and_filters(self):
        # /store/ redirige vers /produits/ (Matériels & Logiciels)
        res_redir = self.client.get(reverse("store:catalog"))
        self.assertEqual(res_redir.status_code, 302)
        self.assertEqual(res_redir.url, reverse("showcase:products"))

        res = self.client.get(reverse("showcase:products"))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Serveur Dell PowerEdge R350")
        self.assertContains(res, "1 850 000 FCFA")

        res_cat = self.client.get(reverse("showcase:products"), {"categorie": "reseaux-securite"})
        self.assertNotContains(res_cat, "Serveur Dell PowerEdge R350")
        self.assertContains(res_cat, "Firewall FortiGate 60F")

        res_search = self.client.get(reverse("showcase:products"), {"q": "HAD-SRV-R350"})
        self.assertContains(res_search, "Serveur Dell PowerEdge R350")
        self.assertNotContains(res_search, "Firewall FortiGate 60F")

        # Filtre AJAX sans rechargement de page + présence données modal Détails
        res_ajax = self.client.get(
            reverse("showcase:products"),
            {"categorie": "reseaux-securite"},
            headers={"x-requested-with": "XMLHttpRequest"},
        )
        self.assertEqual(res_ajax.status_code, 200)
        self.assertContains(res_ajax, "Firewall FortiGate 60F")
        self.assertContains(res_ajax, "openProductDetailModal")

    def test_products_pagination_and_view_all(self):
        # Créer 13 produits supplémentaires (total = 16 produits actifs)
        for i in range(1, 14):
            Product.objects.create(
                category=self.cat_servers,
                name=f"Serveur Test Pagination {i:02d}",
                slug=f"serveur-test-pagination-{i:02d}",
                sku=f"HAD-PAG-{i:02d}",
                brand="Dell",
                short_desc="Matériel de test pagination.",
                technical_specs="CPU : Xeon",
                price=Decimal("500000"),
                stock_status="in_stock",
                is_active=True,
            )

        # Page 1 affiche 12 produits et les contrôles de pagination + bouton Voir tous
        res_p1 = self.client.get(reverse("showcase:products"))
        self.assertEqual(res_p1.status_code, 200)
        self.assertEqual(len(res_p1.context["products"]), 12)
        self.assertTrue(res_p1.context["is_paginated"])
        self.assertContains(res_p1, "Voir tous les produits (16)")

        # Page 2 affiche les 4 restants
        res_p2 = self.client.get(reverse("showcase:products"), {"page": 2})
        self.assertEqual(res_p2.status_code, 200)
        self.assertEqual(len(res_p2.context["products"]), 4)

        # ?voir=tout affiche les 16 produits
        res_all = self.client.get(reverse("showcase:products"), {"voir": "tout"})
        self.assertEqual(res_all.status_code, 200)
        self.assertEqual(len(res_all.context["products"]), 16)
        self.assertContains(res_all, "Affichage complet")

    def test_product_detail_page(self):
        res = self.client.get(reverse("store:product_detail", kwargs={"slug": self.prod_server.slug}))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Serveur Dell PowerEdge R350")
        self.assertContains(res, "Xeon")
        self.assertContains(res, "32 Go")

    def test_ajax_cart_operations(self):
        add_url = reverse("store:cart_add", kwargs={"product_id": self.prod_server.id})
        res = self.client.post(add_url, {"quantity": 2}, headers={"x-requested-with": "XMLHttpRequest"})
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["count"], 2)
        self.assertEqual(data["total"], 3700000)
        self.assertEqual(data["total_formatted"], "3 700 000 FCFA")

        out_url = reverse("store:cart_add", kwargs={"product_id": self.prod_out.id})
        res_out = self.client.post(out_url, {"quantity": 1}, headers={"x-requested-with": "XMLHttpRequest"})
        self.assertEqual(res_out.status_code, 400)

        upd_url = reverse("store:cart_update", kwargs={"product_id": self.prod_server.id})
        res_upd = self.client.post(upd_url, {"quantity": 1}, headers={"x-requested-with": "XMLHttpRequest"})
        self.assertEqual(res_upd.json()["count"], 1)

        rem_url = reverse("store:cart_remove", kwargs={"product_id": self.prod_server.id})
        res_rem = self.client.post(rem_url, {}, headers={"x-requested-with": "XMLHttpRequest"})
        self.assertEqual(res_rem.json()["count"], 0)

    def test_guest_direct_checkout_and_post_purchase_account_creation(self):
        # 0. Commande invité antérieure déjà présente en base avec le même e-mail
        old_order = Order.objects.create(
            order_number="CMD-2026-0001",
            order_type="direct_order",
            is_guest=True,
            full_name="Amina Koné",
            company_name="IvoirTech SA",
            email="amina.kone@ivoirtech.ci",
            phone="+225 07 11 22 33 44",
            shipping_address="Plateau, Abidjan",
            payment_method="delivery",
            total_amount=Decimal("800000"),
        )

        # 1. Ajout panier & checkout direct invité
        self.client.post(reverse("store:cart_add", kwargs={"product_id": self.prod_server.id}), {"quantity": 1})
        res_checkout = self.client.post(
            reverse("store:checkout"),
            data={
                "full_name": "Amina Koné",
                "company_name": "IvoirTech SA",
                "email": "amina.kone@ivoirtech.ci",
                "phone": "+225 07 11 22 33 44",
                "shipping_address": "Plateau, Immeuble Verdier, Abidjan",
                "payment_method": "mobile_money",
                "customer_notes": "Livraison souhaitée le matin",
                "consent_artci": True,
            },
            follow=True,
        )
        self.assertEqual(res_checkout.status_code, 200)
        new_order = Order.objects.exclude(id=old_order.id).get(email="amina.kone@ivoirtech.ci")
        self.assertTrue(new_order.order_number.startswith("CMD-"))
        self.assertEqual(new_order.order_type, "direct_order")
        self.assertEqual(new_order.total_amount, Decimal("1850000"))
        self.assertTrue(new_order.is_guest)
        self.assertEqual(new_order.items.count(), 1)
        self.assertEqual(len(mail.outbox), 2)

        # Vérifie l'affichage du bloc de création de compte post-achat
        self.assertContains(
            res_checkout,
            "Définissez un mot de passe pour créer votre espace client et retrouver vos commandes",
        )

        # Vérifie accès Bon de commande imprimable pour invité de la session
        res_print = self.client.get(reverse("store:order_proforma", kwargs={"order_number": new_order.order_number}))
        self.assertEqual(res_print.status_code, 200)
        self.assertContains(res_print, new_order.order_number)
        self.assertContains(res_print, "1 850 000 FCFA")

        # 2. Création du compte post-achat
        create_acc_url = reverse("store:post_purchase_account", kwargs={"order_number": new_order.order_number})
        res_acc = self.client.post(
            create_acc_url,
            data={
                "password": "HadenaSecurePassword2026!",
                "password_confirm": "HadenaSecurePassword2026!",
            },
            follow=True,
        )
        self.assertEqual(res_acc.status_code, 200)

        # L'utilisateur est connecté et ses 2 commandes (ancienne + nouvelle) sont rattachées
        user = User.objects.get(email="amina.kone@ivoirtech.ci")
        old_order.refresh_from_db()
        new_order.refresh_from_db()
        self.assertEqual(old_order.user, user)
        self.assertEqual(new_order.user, user)
        self.assertTrue(CustomerProfile.objects.filter(user=user, company_name="IvoirTech SA").exists())

        # Historique visible dans l'espace client
        self.assertContains(res_acc, new_order.order_number)
        self.assertContains(res_acc, old_order.order_number)

    def test_customer_dashboard_requires_login_and_isolates_orders(self):
        res_anon = self.client.get(reverse("store:customer_dashboard"))
        self.assertEqual(res_anon.status_code, 302)
        self.assertIn("/store/connexion/", res_anon.url)

        u1 = User.objects.create_user(username="client1", email="c1@hadena.net", password="PasswordTresRobuste123!")
        u2 = User.objects.create_user(username="client2", email="c2@hadena.net", password="PasswordTresRobuste123!")
        o1 = Order.objects.create(
            user=u1,
            order_number="CMD-2026-0101",
            order_type="direct_order",
            is_guest=False,
            full_name="Client Un",
            email="c1@hadena.net",
            phone="+225 01020304",
            shipping_address="Cocody",
            payment_method="delivery",
            total_amount=Decimal("100000"),
        )
        o2 = Order.objects.create(
            user=u2,
            order_number="CMD-2026-0102",
            order_type="direct_order",
            is_guest=False,
            full_name="Client Deux",
            email="c2@hadena.net",
            phone="+225 05060708",
            shipping_address="Marcory",
            payment_method="mobile_money",
            total_amount=Decimal("200000"),
        )

        self.client.post(
            reverse("store:login"),
            {"email": "c1@hadena.net", "password": "PasswordTresRobuste123!"},
        )
        res_dash = self.client.get(reverse("store:customer_dashboard"))
        self.assertContains(res_dash, o1.order_number)
        self.assertNotContains(res_dash, o2.order_number)

        res_other = self.client.get(reverse("store:order_detail", kwargs={"order_number": o2.order_number}))
        self.assertEqual(res_other.status_code, 404)
        res_other_pro = self.client.get(reverse("store:order_proforma", kwargs={"order_number": o2.order_number}))
        self.assertEqual(res_other_pro.status_code, 404)
