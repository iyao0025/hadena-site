from django.contrib import messages
from django.contrib.auth.mixins import AccessMixin
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone

from showcase.models import ContactMessage, DashboardNotificationRead
from store.models import Order

FRENCH_DAYS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
FRENCH_MONTHS = [
    "",
    "Janvier",
    "Février",
    "Mars",
    "Avril",
    "Mai",
    "Juin",
    "Juillet",
    "Août",
    "Septembre",
    "Octobre",
    "Novembre",
    "Décembre",
]


def format_french_date(dt=None):
    dt = dt or timezone.localdate()
    return f"{FRENCH_DAYS[dt.weekday()]} {dt.day} {FRENCH_MONTHS[dt.month]} {dt.year}"


def build_notifications_payload(user):
    """Construit la liste des notifications non lues pour l'utilisateur connecté."""
    unread_messages_qs = ContactMessage.objects.filter(is_processed=False).order_by("-created_at")
    pending_orders_qs = Order.objects.filter(status="pending").order_by("-created_at")

    read_keys = set()
    if user and user.is_authenticated:
        read_keys = set(
            DashboardNotificationRead.objects.filter(user=user).values_list("notif_key", flat=True)
        )

    items = []
    for msg in unread_messages_qs[:15]:
        nkey = f"msg_{msg.id}"
        if nkey in read_keys:
            continue
        is_quote = msg.service != "formation"
        items.append(
            {
                "key": nkey,
                "type": "devis" if is_quote else "formation",
                "title": f"{msg.full_name} — {msg.get_service_display()}",
                "time": msg.created_at,
                "time_display": msg.created_at.strftime("%d/%m/%Y %H:%M"),
                "url": reverse("dashboard:quote_detail", kwargs={"pk": msg.id})
                if is_quote
                else reverse("dashboard:message_detail", kwargs={"pk": msg.id}),
            }
        )

    for ord_obj in pending_orders_qs[:15]:
        nkey = f"order_{ord_obj.id}"
        if nkey in read_keys:
            continue
        items.append(
            {
                "key": nkey,
                "type": "order",
                "title": f"Commande {ord_obj.order_number} ({ord_obj.full_name})",
                "time": ord_obj.created_at,
                "time_display": ord_obj.created_at.strftime("%d/%m/%Y %H:%M"),
                "url": reverse("dashboard:order_detail", kwargs={"order_number": ord_obj.order_number}),
            }
        )

    items.sort(key=lambda x: x["time"], reverse=True)
    return {
        "count": len(items),
        "items": items[:12],
        "all_keys": [it["key"] for it in items],
        "unread_messages_count": unread_messages_qs.count(),
        "new_quotes_count": ContactMessage.objects.exclude(service="formation").filter(status="new").count(),
        "pending_orders_count": pending_orders_qs.count(),
    }


def mark_notification_read_for_user(user, notif_key: str):
    """Marque une notification spécifique comme lue pour cet administrateur."""
    if user and user.is_authenticated and notif_key:
        DashboardNotificationRead.objects.get_or_create(user=user, notif_key=notif_key[:80])


class StaffRequiredMixin(AccessMixin):
    """Restreint l'accès du Dashboard Métier aux collaborateurs autorisés (is_staff)."""

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(f"/dashboard/connexion/?next={request.get_full_path()}")
        if not request.user.is_staff:
            messages.error(request, "Accès réservé à l'équipe d'administration Hadena Limited.")
            return redirect("store:customer_dashboard")
        return super().dispatch(request, *args, **kwargs)

    def get_dashboard_context(self, extra=None):
        notif_data = build_notifications_payload(getattr(self.request, "user", None))
        ctx = {
            "unread_messages_count": notif_data["unread_messages_count"],
            "new_quotes_count": notif_data["new_quotes_count"],
            "pending_orders_count": notif_data["pending_orders_count"],
            "notifications_count": notif_data["count"],
            "notifications_list": notif_data["items"],
            "today_fr": format_french_date(),
        }
        if extra:
            ctx.update(extra)
        return ctx
