from django.contrib import messages
from django.contrib.auth.mixins import AccessMixin
from django.shortcuts import redirect
from django.utils import timezone

from showcase.models import ContactMessage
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
        unread_messages_qs = ContactMessage.objects.filter(is_processed=False).order_by("-created_at")
        new_quotes_qs = ContactMessage.objects.exclude(service="formation").filter(status="new").order_by("-created_at")
        pending_orders_qs = Order.objects.filter(status="pending").order_by("-created_at")

        notifications = []
        for msg in unread_messages_qs[:4]:
            notifications.append(
                {
                    "type": "devis" if msg.service != "formation" else "formation",
                    "title": f"{msg.full_name} — {msg.get_service_display()}",
                    "time": msg.created_at,
                    "url_name": "dashboard:quote_detail" if msg.service != "formation" else "dashboard:message_detail",
                    "pk": msg.id,
                }
            )
        for ord_obj in pending_orders_qs[:3]:
            notifications.append(
                {
                    "type": "order",
                    "title": f"Commande {ord_obj.order_number} ({ord_obj.full_name})",
                    "time": ord_obj.created_at,
                    "url_name": "dashboard:order_detail",
                    "order_number": ord_obj.order_number,
                }
            )
        notifications.sort(key=lambda x: x["time"], reverse=True)

        ctx = {
            "unread_messages_count": unread_messages_qs.count(),
            "new_quotes_count": new_quotes_qs.count(),
            "pending_orders_count": pending_orders_qs.count(),
            "notifications_count": unread_messages_qs.count() + pending_orders_qs.count(),
            "notifications_list": notifications[:6],
            "today_fr": format_french_date(),
        }
        if extra:
            ctx.update(extra)
        return ctx
