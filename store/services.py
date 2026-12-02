import logging
import re
import uuid

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags

from store.models import CustomerProfile, Order

logger = logging.getLogger(__name__)
User = get_user_model()


def get_client_ip(request):
    """Récupère l'adresse IP du client pour traçabilité sécurité / ARTCI."""
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def build_unique_username(email: str) -> str:
    """Génère un nom d'utilisateur unique et sûr à partir de l'adresse e-mail."""
    base = re.sub(r"[^a-zA-Z0-9._-]", "", email.split("@")[0].lower())[:20] or "client"
    candidate = base
    while User.objects.filter(username=candidate).exists():
        candidate = f"{base}_{uuid.uuid4().hex[:6]}"
    return candidate


def link_orders_for_user(user) -> int:
    """Rattache automatiquement les commandes passées en invité avec le même e-mail."""
    if not user or not user.email:
        return 0
    return Order.objects.filter(email__iexact=user.email, user__isnull=True).update(user=user)


def create_customer_account(full_name: str, email: str, password: str, phone: str = "", company_name: str = "", shipping_address: str = ""):
    """Crée un compte client B2B et son profil associé, puis rattache ses commandes antérieures."""
    clean_email = email.strip().lower()
    parts = full_name.strip().split(" ", 1)
    first_name = parts[0][:150]
    last_name = parts[1][:150] if len(parts) > 1 else ""

    user = User.objects.create_user(
        username=build_unique_username(clean_email),
        email=clean_email,
        password=password,
        first_name=first_name,
        last_name=last_name,
    )
    CustomerProfile.objects.create(
        user=user,
        company_name=company_name.strip(),
        phone=phone.strip(),
        default_shipping_address=shipping_address.strip(),
    )
    linked_count = link_orders_for_user(user)
    return user, linked_count


def send_order_emails(request, order: Order):
    """Envoie l'accusé de réception HTML/texte au client et l'alerte à l'équipe Hadena."""
    proforma_url = request.build_absolute_uri(
        f"/store/commande/{order.order_number}/proforma/"
    )
    context = {
        "order": order,
        "items": order.items.all(),
        "proforma_url": proforma_url,
    }

    doc_label = "Facture Proforma" if order.order_type == "proforma" else "Confirmation de commande"

    # 1. E-mail client
    try:
        html_client = render_to_string("store/emails/order_customer.html", context)
        text_client = strip_tags(html_client)
        msg_client = EmailMultiAlternatives(
            subject=f"[Hadena Store] {doc_label} {order.order_number}",
            body=text_client,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[order.email],
        )
        msg_client.attach_alternative(html_client, "text/html")
        msg_client.send(fail_silently=True)
    except Exception as exc:
        logger.warning("Échec d'envoi de l'email client pour %s: %s", order.order_number, exc)

    # 2. Alerte équipe commerciale Hadena
    try:
        html_team = render_to_string("store/emails/order_internal.html", context)
        text_team = strip_tags(html_team)
        msg_team = EmailMultiAlternatives(
            subject=f"[NOUVEAU STORE] {order.get_order_type_display()} {order.order_number} - {order.company_name or order.full_name}",
            body=text_team,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[settings.CONTACT_RECIPIENT],
            reply_to=[order.email],
        )
        msg_team.attach_alternative(html_team, "text/html")
        msg_team.send(fail_silently=True)
    except Exception as exc:
        logger.warning("Échec d'envoi de l'alerte interne pour %s: %s", order.order_number, exc)
