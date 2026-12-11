from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.db.models import Sum
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View

from store.cart import Cart
from store.forms import (
    CheckoutForm,
    CustomerLoginForm,
    CustomerProfileForm,
    CustomerRegisterForm,
    PostPurchaseAccountForm,
)
from store.models import CustomerProfile, Order, OrderItem, Product
from store.services import (
    create_customer_account,
    get_client_ip,
    link_orders_for_user,
    send_order_emails,
)

User = get_user_model()


def _is_ajax(request) -> bool:
    return request.headers.get("x-requested-with") == "XMLHttpRequest" or "application/json" in request.headers.get("Accept", "")


def _user_can_access_order(request, order: Order) -> bool:
    if request.user.is_authenticated:
        if request.user.is_staff or order.user_id == request.user.id:
            return True
    recent_orders = request.session.get("recent_store_orders", [])
    return order.order_number in recent_orders


class StoreCatalogView(View):
    """Redirige vers la page unifiée Matériels & Logiciels qui incarne le Store Hadena."""

    def get(self, request):
        query_string = request.META.get("QUERY_STRING", "")
        target = reverse("showcase:products")
        if query_string:
            target = f"{target}?{query_string}"
        return redirect(target)


class ProductDetailView(View):
    """Fiche détaillée d'un équipement informatique ou licence du Store."""

    def get(self, request, slug):
        product = get_object_or_404(
            Product.objects.select_related("category"),
            slug=slug,
            is_active=True,
            category__is_active=True,
        )
        related_products = (
            Product.objects.filter(category=product.category, is_active=True)
            .exclude(id=product.id)
            .select_related("category")[:3]
        )

        context = {
            "product": product,
            "related_products": related_products,
            "page_title": f"{product.name} | Matériels & Logiciels — Hadena",
            "meta_description": product.short_desc,
        }
        return render(request, "store/product_detail.html", context)


class CartAddView(View):
    """Ajoute un matériel au panier de session (AJAX JSON ou redirection)."""

    def post(self, request, product_id):
        product = get_object_or_404(Product, id=product_id, is_active=True)
        if product.stock_status == "out_of_stock":
            if _is_ajax(request):
                return JsonResponse(
                    {"status": "error", "message": "Ce matériel est actuellement en rupture temporaire."},
                    status=400,
                )
            messages.error(request, "Ce matériel est actuellement en rupture temporaire.")
            return redirect(product.get_absolute_url())

        try:
            qty = int(request.POST.get("quantity", 1))
        except (TypeError, ValueError):
            qty = 1
        qty = max(1, min(qty, 99))

        cart = Cart(request)
        cart.add(product=product, quantity=qty)

        if _is_ajax(request):
            payload = cart.to_json_payload()
            payload["status"] = "ok"
            payload["message"] = f"« {product.name} » ajouté au panier."
            return JsonResponse(payload)

        messages.success(request, f"« {product.name} » a été ajouté à votre panier.")
        return redirect(request.META.get("HTTP_REFERER") or reverse("showcase:products"))


class CartUpdateView(View):
    """Met à jour la quantité d'un article dans le panier."""

    def post(self, request, product_id):
        cart = Cart(request)
        try:
            qty = int(request.POST.get("quantity", 1))
        except (TypeError, ValueError):
            qty = 1

        cart.set_quantity(product_id=product_id, quantity=qty)

        if _is_ajax(request):
            payload = cart.to_json_payload()
            payload["status"] = "ok"
            return JsonResponse(payload)

        return redirect(request.META.get("HTTP_REFERER") or reverse("store:checkout"))


class CartRemoveView(View):
    """Supprime un article du panier."""

    def post(self, request, product_id):
        cart = Cart(request)
        cart.remove(product_id=product_id)

        if _is_ajax(request):
            payload = cart.to_json_payload()
            payload["status"] = "ok"
            return JsonResponse(payload)

        return redirect(request.META.get("HTTP_REFERER") or reverse("store:checkout"))


class CartStateView(View):
    """Retourne l'état courant du panier au format JSON."""

    def get(self, request):
        cart = Cart(request)
        payload = cart.to_json_payload()
        payload["status"] = "ok"
        return JsonResponse(payload)


class CheckoutView(View):
    """Page unique de validation directe de commande (Invité ou Connecté)."""

    def _get_initial_data(self, request):
        if not request.user.is_authenticated:
            return {}
        profile = getattr(request.user, "customer_profile", None)
        full_name = request.user.get_full_name().strip() or request.user.username
        return {
            "full_name": full_name,
            "email": request.user.email,
            "company_name": profile.company_name if profile else "",
            "phone": profile.phone if profile else "",
            "shipping_address": profile.default_shipping_address if profile else "",
        }

    def get(self, request):
        cart = Cart(request)
        if len(cart) == 0:
            messages.info(request, "Votre panier est vide. Sélectionnez un équipement avant de passer commande.")
            return redirect("showcase:products")

        form = CheckoutForm(initial=self._get_initial_data(request))
        return render(
            request,
            "store/checkout.html",
            {
                "form": form,
                "page_title": "Finaliser ma Commande | Hadena Store",
                "meta_description": "Validez directement votre commande d'équipements informatiques et licences Hadena Limited.",
            },
        )

    def post(self, request):
        cart = Cart(request)
        if len(cart) == 0:
            messages.info(request, "Votre panier est vide.")
            return redirect("showcase:products")

        form = CheckoutForm(request.POST)
        if not form.is_valid():
            return render(
                request,
                "store/checkout.html",
                {
                    "form": form,
                    "page_title": "Finaliser ma Commande | Hadena Store",
                },
            )

        data = form.cleaned_data
        order_type = "direct_order"
        payment_method = data["payment_method"]

        with transaction.atomic():
            order_number = Order.generate_order_number(order_type)
            total_amount = cart.get_total_price()
            attached_user = request.user if request.user.is_authenticated else None

            order = Order.objects.create(
                user=attached_user,
                order_number=order_number,
                order_type=order_type,
                is_guest=(attached_user is None),
                full_name=data["full_name"].strip(),
                company_name=data.get("company_name", "").strip(),
                email=data["email"].strip().lower(),
                phone=data["phone"].strip(),
                shipping_address=data["shipping_address"].strip(),
                payment_method=payment_method,
                status="pending",
                total_amount=total_amount,
                customer_notes=data.get("customer_notes", "").strip(),
                ip_address=get_client_ip(request),
            )

            for item in cart:
                prod = item["product"]
                OrderItem.objects.create(
                    order=order,
                    product=prod,
                    product_name=prod.name,
                    sku=prod.sku,
                    unit_price=item["unit_price"],
                    quantity=item["quantity"],
                    subtotal=item["total_price"],
                )

        recent_orders = list(request.session.get("recent_store_orders", []))
        if order.order_number not in recent_orders:
            recent_orders.append(order.order_number)
            request.session["recent_store_orders"] = recent_orders[-10:]

        cart.clear()
        send_order_emails(request, order)
        try:
            from showcase.models import ActivityLog

            ActivityLog.log(
                request=request,
                module="Commandes Store",
                action="Nouvelle commande passée",
                target_label=f"{order.order_number} — {order.full_name} ({order.total_amount} FCFA)",
            )
        except Exception:
            pass
        return redirect("store:order_confirmation", order_number=order.order_number)


class OrderConfirmationView(View):
    """Écran de confirmation post-commande avec proposition de création d'espace client."""

    def get(self, request, order_number):
        order = get_object_or_404(Order.objects.prefetch_related("items"), order_number=order_number)
        if not _user_can_access_order(request, order):
            raise Http404("Commande introuvable ou accès non autorisé.")

        email_has_account = User.objects.filter(email__iexact=order.email).exists()
        can_create_account = (not request.user.is_authenticated) and (order.user is None) and (not email_has_account)
        existing_account_prompt = (not request.user.is_authenticated) and email_has_account

        return render(
            request,
            "store/confirmation.html",
            {
                "order": order,
                "can_create_account": can_create_account,
                "existing_account_prompt": existing_account_prompt,
                "account_form": PostPurchaseAccountForm() if can_create_account else None,
                "page_title": f"Confirmation {order.order_number} | Hadena Store",
            },
        )


class PostPurchaseCreateAccountView(View):
    """Création instantanée de l'espace client après passation de commande en invité."""

    def post(self, request, order_number):
        order = get_object_or_404(Order.objects.prefetch_related("items"), order_number=order_number)
        if not _user_can_access_order(request, order):
            raise Http404("Accès non autorisé.")

        if request.user.is_authenticated:
            link_orders_for_user(request.user)
            return redirect("store:customer_dashboard")

        if User.objects.filter(email__iexact=order.email).exists():
            messages.info(
                request,
                f"Un compte existe déjà avec l'adresse {order.email}. Connectez-vous pour retrouver vos commandes.",
            )
            return redirect(f"{reverse('store:login')}?email={order.email}")

        form = PostPurchaseAccountForm(request.POST)
        if not form.is_valid():
            return render(
                request,
                "store/confirmation.html",
                {
                    "order": order,
                    "can_create_account": True,
                    "existing_account_prompt": False,
                    "account_form": form,
                    "page_title": f"Confirmation {order.order_number} | Hadena Store",
                },
            )

        user, linked_count = create_customer_account(
            full_name=order.full_name,
            email=order.email,
            password=form.cleaned_data["password"],
            phone=order.phone,
            company_name=order.company_name,
            shipping_address=order.shipping_address,
        )
        login(request, user)
        messages.success(
            request,
            f"Votre Espace Client Hadena a été créé ! {linked_count} commande(s) rattachée(s) à votre historique.",
        )
        return redirect("store:customer_dashboard")


class OrderProformaView(View):
    """Vue officielle imprimable / exportable en PDF du Bon de Commande."""

    def get(self, request, order_number):
        order = get_object_or_404(Order.objects.prefetch_related("items"), order_number=order_number)
        if not _user_can_access_order(request, order):
            if not request.user.is_authenticated:
                return redirect(f"{reverse('store:login')}?next={request.path}")
            raise Http404("Document non accessible.")

        return render(
            request,
            "store/proforma_print.html",
            {
                "order": order,
                "items": order.items.all(),
                "page_title": f"Bon de Commande {order.order_number} | Hadena Limited",
            },
        )


class CustomerLoginView(View):
    """Connexion à l'Espace Client B2B Hadena."""

    def get(self, request):
        if request.user.is_authenticated:
            return redirect("store:customer_dashboard")
        initial = {}
        if request.GET.get("email"):
            initial["email"] = request.GET.get("email")
        return render(
            request,
            "store/login.html",
            {
                "form": CustomerLoginForm(initial=initial),
                "next_url": request.GET.get("next", ""),
                "page_title": "Connexion Espace Client | Hadena Store",
            },
        )

    def post(self, request):
        if request.user.is_authenticated:
            return redirect("store:customer_dashboard")
        form = CustomerLoginForm(request.POST)
        next_url = request.POST.get("next", "")
        if form.is_valid():
            user = form.cleaned_data["user"]
            login(request, user)
            linked = link_orders_for_user(user)
            if linked:
                messages.success(
                    request,
                    f"Bienvenue ! {linked} commande(s) antérieure(s) liée(s) à votre e-mail ont été ajoutées à votre historique.",
                )
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect("store:customer_dashboard")

        return render(
            request,
            "store/login.html",
            {
                "form": form,
                "next_url": next_url,
                "page_title": "Connexion Espace Client | Hadena Store",
            },
        )


class CustomerRegisterView(View):
    """Création directe d'un Espace Client B2B."""

    def get(self, request):
        if request.user.is_authenticated:
            return redirect("store:customer_dashboard")
        return render(
            request,
            "store/register.html",
            {
                "form": CustomerRegisterForm(),
                "page_title": "Créer un Espace Client | Hadena Store",
            },
        )

    def post(self, request):
        if request.user.is_authenticated:
            return redirect("store:customer_dashboard")
        form = CustomerRegisterForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            user, linked = create_customer_account(
                full_name=data["full_name"],
                email=data["email"],
                password=data["password"],
                phone=data["phone"],
                company_name=data.get("company_name", ""),
            )
            login(request, user)
            msg = "Votre Espace Client est prêt !"
            if linked:
                msg += f" {linked} commande(s) existante(s) avec votre e-mail ont été automatiquement rattachées."
            messages.success(request, msg)
            return redirect("store:customer_dashboard")

        return render(
            request,
            "store/register.html",
            {
                "form": form,
                "page_title": "Créer un Espace Client | Hadena Store",
            },
        )


class CustomerLogoutView(View):
    """Déconnexion sécurisée de l'utilisateur."""

    def post(self, request):
        logout(request)
        messages.info(request, "Vous êtes maintenant déconnecté de votre espace client.")
        return redirect("showcase:products")

    def get(self, request):
        logout(request)
        messages.info(request, "Vous êtes maintenant déconnecté de votre espace client.")
        return redirect("showcase:products")


class CustomerDashboardView(LoginRequiredMixin, View):
    """Tableau de bord client : historique des commandes et profil B2B."""

    login_url = "/store/connexion/"

    def _get_or_create_profile(self, user):
        profile, _ = CustomerProfile.objects.get_or_create(
            user=user,
            defaults={"phone": ""},
        )
        return profile

    def get(self, request):
        link_orders_for_user(request.user)
        profile = self._get_or_create_profile(request.user)
        orders = Order.objects.filter(user=request.user).prefetch_related("items").order_by("-created_at")

        stats = {
            "total_orders": orders.count(),
            "active_orders_count": orders.exclude(status__in=["delivered", "cancelled"]).count(),
            "total_spent": orders.exclude(status="cancelled").aggregate(total=Sum("total_amount"))["total"] or 0,
        }

        profile_form = CustomerProfileForm(
            instance=profile,
            initial={"full_name": request.user.get_full_name() or request.user.username},
        )

        return render(
            request,
            "store/account_dashboard.html",
            {
                "orders": orders,
                "stats": stats,
                "profile": profile,
                "profile_form": profile_form,
                "page_title": "Mon Espace Client & Commandes | Hadena Store",
            },
        )

    def post(self, request):
        profile = self._get_or_create_profile(request.user)
        profile_form = CustomerProfileForm(request.POST, instance=profile)
        if profile_form.is_valid():
            full_name = profile_form.cleaned_data["full_name"].strip()
            parts = full_name.split(" ", 1)
            request.user.first_name = parts[0][:150]
            request.user.last_name = parts[1][:150] if len(parts) > 1 else ""
            request.user.save(update_fields=["first_name", "last_name"])
            profile_form.save()
            messages.success(request, "Vos coordonnées professionnelles ont été mises à jour.")
            return redirect("store:customer_dashboard")

        orders = Order.objects.filter(user=request.user).prefetch_related("items").order_by("-created_at")
        stats = {
            "total_orders": orders.count(),
            "active_orders_count": orders.exclude(status__in=["delivered", "cancelled"]).count(),
            "total_spent": orders.exclude(status="cancelled").aggregate(total=Sum("total_amount"))["total"] or 0,
        }
        return render(
            request,
            "store/account_dashboard.html",
            {
                "orders": orders,
                "stats": stats,
                "profile": profile,
                "profile_form": profile_form,
                "page_title": "Mon Espace Client & Commandes | Hadena Store",
            },
        )


class CustomerOrderDetailView(LoginRequiredMixin, View):
    """Détail et suivi d'avancement d'une commande dans l'espace client."""

    login_url = "/store/connexion/"

    def get(self, request, order_number):
        order = get_object_or_404(
            Order.objects.prefetch_related("items"),
            order_number=order_number,
            user=request.user,
        )
        steps = [
            {"key": "pending", "label": "Reçue"},
            {"key": "confirmed", "label": "Confirmée"},
            {"key": "processing", "label": "En préparation"},
            {"key": "shipped", "label": "Expédiée"},
            {"key": "delivered", "label": "Livrée"},
        ]
        order_keys = [s["key"] for s in steps]
        current_index = order_keys.index(order.status) if order.status in order_keys else -1

        return render(
            request,
            "store/order_detail.html",
            {
                "order": order,
                "steps": steps,
                "current_index": current_index,
                "page_title": f"Commande {order.order_number} | Espace Client Hadena",
            },
        )
