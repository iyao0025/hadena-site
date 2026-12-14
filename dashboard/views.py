import csv
import io
import json
import logging
from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout
from django.core.mail import send_mail
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View

from dashboard.forms import (
    AdminUserCreateForm,
    AdminUserEditForm,
    CategoryForm,
    ClientReferenceForm,
    DashboardLoginForm,
    MediaAssetForm,
    MessageUpdateForm,
    OrderStatusUpdateForm,
    ProductForm,
    QuoteManageForm,
    ServiceItemForm,
    SiteConfigurationForm,
    SitePageContentForm,
    TrainingModuleForm,
    TrainingSessionForm,
)
from dashboard.mixins import (
    StaffRequiredMixin,
    build_notifications_payload,
    mark_notification_read_for_user,
)
from showcase.models import (
    ActivityLog,
    ClientReference,
    ContactMessage,
    DailySiteStat,
    DashboardNotificationRead,
    MediaAsset,
    ServiceItem,
    SiteConfiguration,
    SitePageContent,
    TrainingModule,
    TrainingSession,
)
from store.models import Category, Order, Product

logger = logging.getLogger(__name__)
User = get_user_model()

MONTH_SHORT_FR = ["", "Jan", "Fév", "Mar", "Avr", "Mai", "Jun", "Jul", "Aoû", "Sep", "Oct", "Nov", "Déc"]


def _serialize_notifications(payload: dict) -> dict:
    return {
        "count": payload["count"],
        "unread_messages_count": payload["unread_messages_count"],
        "new_quotes_count": payload["new_quotes_count"],
        "pending_orders_count": payload["pending_orders_count"],
        "items": [
            {
                "key": it["key"],
                "type": it["type"],
                "title": it["title"],
                "time_display": it["time_display"],
                "url": it["url"],
            }
            for it in payload["items"]
        ],
    }


def _build_filtered_orders_qs(request):
    """Filtre partagé entre la liste des commandes et les exports CSV/Excel/PDF."""
    qs = Order.objects.prefetch_related("items").order_by("-created_at")
    status_filter = request.GET.get("statut", "").strip()
    q = request.GET.get("q", "").strip()
    if status_filter:
        qs = qs.filter(status=status_filter)
    if q:
        qs = qs.filter(
            Q(order_number__icontains=q)
            | Q(full_name__icontains=q)
            | Q(company_name__icontains=q)
            | Q(email__icontains=q)
            | Q(phone__icontains=q)
        )
    return qs, status_filter, q


def _build_chart_series():
    """Construit les séries Visiteurs & Demandes de devis pour 7j, 30j et Mensuel."""
    today = timezone.localdate()
    stats_map = {
        s.date: (s.visitors_count, s.quotes_count)
        for s in DailySiteStat.objects.filter(date__gte=today - timedelta(days=180))
    }

    series_7d = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        vis, qts = stats_map.get(day, (0, 0))
        if qts == 0:
            qts = ContactMessage.objects.filter(created_at__date=day).count()
        series_7d.append({"label": day.strftime("%d/%m"), "visitors": vis, "quotes": qts})

    series_30d = []
    for block in range(5, -1, -1):
        end_d = today - timedelta(days=block * 5)
        start_d = end_d - timedelta(days=4)
        vis_sum = 0
        qts_sum = 0
        for d_off in range(5):
            cur = start_d + timedelta(days=d_off)
            v, q = stats_map.get(cur, (0, 0))
            vis_sum += v
            qts_sum += q
        series_30d.append(
            {
                "label": f"{start_d.strftime('%d')}-{end_d.strftime('%d/%m')}",
                "visitors": vis_sum,
                "quotes": qts_sum,
            }
        )

    series_monthly = []
    for m_off in range(5, -1, -1):
        month_idx = today.month - m_off
        year = today.year
        while month_idx <= 0:
            month_idx += 12
            year -= 1
        vis_m = (
            DailySiteStat.objects.filter(date__year=year, date__month=month_idx).aggregate(total=Sum("visitors_count"))[
                "total"
            ]
            or 0
        )
        qts_m = ContactMessage.objects.filter(created_at__year=year, created_at__month=month_idx).count()
        series_monthly.append({"label": f"{MONTH_SHORT_FR[month_idx]} {str(year)[2:]}", "visitors": vis_m, "quotes": qts_m})

    return {"7j": series_7d, "30j": series_30d, "mensuel": series_monthly}


class DashboardLoginView(View):
    """Page de connexion dédiée aux collaborateurs Hadena (sans Django Admin)."""

    def get(self, request):
        if request.user.is_authenticated and request.user.is_staff:
            return redirect("dashboard:overview")
        return render(
            request,
            "dashboard/login.html",
            {
                "form": DashboardLoginForm(),
                "next_url": request.GET.get("next", ""),
                "page_title": "Connexion Administration | Hadena Limited",
            },
        )

    def post(self, request):
        form = DashboardLoginForm(request.POST)
        next_url = request.POST.get("next", "")
        if form.is_valid():
            user = form.cleaned_data["user"]
            login(request, user)
            ActivityLog.log(request, "Sécurité", "Connexion au back-office", user.get_full_name() or user.username)
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect("dashboard:overview")

        return render(
            request,
            "dashboard/login.html",
            {
                "form": form,
                "next_url": next_url,
                "page_title": "Connexion Administration | Hadena Limited",
            },
        )


class DashboardLogoutView(View):
    """Déconnexion sécurisée du Back-Office."""

    def post(self, request):
        logout(request)
        messages.info(request, "Vous êtes déconnecté du Dashboard Hadena.")
        return redirect("dashboard:login")

    def get(self, request):
        logout(request)
        messages.info(request, "Vous êtes déconnecté du Dashboard Hadena.")
        return redirect("dashboard:login")


# ==============================================================================
# API NOTIFICATIONS TEMPS RÉEL
# ==============================================================================


class DashboardNotificationsApiView(StaffRequiredMixin, View):
    """Retourne l'état courant des notifications non lues en JSON (sans rechargement)."""

    def get(self, request):
        payload = build_notifications_payload(request.user)
        return JsonResponse(_serialize_notifications(payload))


class DashboardNotificationMarkReadView(StaffRequiredMixin, View):
    """Marque une ou toutes les notifications comme lues instantanément."""

    def post(self, request):
        mark_all = request.POST.get("all") == "1"
        notif_key = (request.POST.get("notif_key") or "").strip()

        if mark_all:
            current = build_notifications_payload(request.user)
            to_create = [
                DashboardNotificationRead(user=request.user, notif_key=k[:80])
                for k in current["all_keys"]
            ]
            if to_create:
                DashboardNotificationRead.objects.bulk_create(to_create, ignore_conflicts=True)
        elif notif_key:
            mark_notification_read_for_user(request.user, notif_key)

        updated = build_notifications_payload(request.user)
        return JsonResponse({"ok": True, **_serialize_notifications(updated)})


# ==============================================================================
# MODULE 1 : TABLEAU DE BORD (VUE GÉNÉRALE)
# ==============================================================================


class DashboardOverviewView(StaffRequiredMixin, View):
    """Tableau de bord : KPIs, graphique Visiteurs & Devis, dernières demandes et activités récentes."""

    def get(self, request):
        total_visitors = DailySiteStat.objects.aggregate(total=Sum("visitors_count"))["total"] or 0
        quotes_qs = ContactMessage.objects.exclude(service="formation")
        total_quotes = quotes_qs.count()
        total_messages = ContactMessage.objects.count()
        published_services = ServiceItem.objects.filter(is_published=True).count()
        total_services = ServiceItem.objects.count()

        total_revenue = (
            Order.objects.exclude(status="cancelled").aggregate(total=Sum("total_amount"))["total"] or 0
        )
        total_orders = Order.objects.count()
        active_products = Product.objects.filter(is_active=True).count()
        active_trainings = TrainingModule.objects.filter(is_active=True).count()

        donut_base = max(total_quotes, 1)
        status_counts = {
            "new": quotes_qs.filter(status="new").count(),
            "in_review": quotes_qs.filter(status="in_review").count(),
            "quoted": quotes_qs.filter(status="quoted").count(),
            "accepted": quotes_qs.filter(status="accepted").count(),
            "rejected": quotes_qs.filter(status="rejected").count(),
        }
        processed_rate = (
            round(
                (status_counts["quoted"] + status_counts["accepted"] + status_counts["in_review"]) * 100 / donut_base
            )
            if total_quotes > 0
            else 0
        )

        recent_quotes = quotes_qs.select_related("assigned_to").order_by("-created_at")[:5]
        recent_activities = ActivityLog.objects.select_related("actor").order_by("-created_at")[:7]
        recent_orders = Order.objects.prefetch_related("items").order_by("-created_at")[:5]

        chart_series = _build_chart_series()

        context = self.get_dashboard_context(
            {
                "nav_active": "overview",
                "total_visitors": total_visitors,
                "total_quotes": total_quotes,
                "total_messages": total_messages,
                "published_services": published_services,
                "total_services": total_services,
                "total_revenue": total_revenue,
                "total_orders": total_orders,
                "active_products": active_products,
                "active_trainings": active_trainings,
                "status_counts": status_counts,
                "processed_rate": processed_rate,
                "recent_quotes": recent_quotes,
                "recent_activities": recent_activities,
                "recent_orders": recent_orders,
                "chart_series_json": json.dumps(chart_series),
                "page_title": "Vue générale | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/overview.html", context)


# ==============================================================================
# MODULE 2 : DEMANDES DE DEVIS
# ==============================================================================


class DashboardQuotesListView(StaffRequiredMixin, View):
    """Gestion commerciale des demandes de devis : statuts, attribution et pagination."""

    def get(self, request):
        qs = ContactMessage.objects.exclude(service="formation").select_related("assigned_to").order_by("-created_at")
        status_filter = request.GET.get("statut", "").strip()
        service_filter = request.GET.get("service", "").strip()
        q = request.GET.get("q", "").strip()

        if status_filter:
            qs = qs.filter(status=status_filter)
        if service_filter:
            qs = qs.filter(service=service_filter)
        if q:
            qs = qs.filter(
                Q(full_name__icontains=q)
                | Q(company__icontains=q)
                | Q(email__icontains=q)
                | Q(phone__icontains=q)
                | Q(message__icontains=q)
            )

        paginator = Paginator(qs, 15)
        page_obj = paginator.get_page(request.GET.get("page"))

        all_quotes = ContactMessage.objects.exclude(service="formation")
        kpi_quotes = {
            "total": all_quotes.count(),
            "new": all_quotes.filter(status="new").count(),
            "quoted": all_quotes.filter(status="quoted").count(),
            "accepted": all_quotes.filter(status="accepted").count(),
        }

        context = self.get_dashboard_context(
            {
                "nav_active": "quotes",
                "page_obj": page_obj,
                "status_choices": ContactMessage.QUOTE_STATUS_CHOICES,
                "service_choices": [c for c in ContactMessage.SERVICE_CHOICES if c[0] != "formation"],
                "status_filter": status_filter,
                "service_filter": service_filter,
                "search_query": q,
                "kpi_quotes": kpi_quotes,
                "page_title": "Demandes de devis | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/quotes_list.html", context)


class DashboardQuoteDetailView(StaffRequiredMixin, View):
    """Détail, attribution et changement de statut d'une demande de devis."""

    def get(self, request, pk):
        quote = get_object_or_404(ContactMessage.objects.select_related("assigned_to"), id=pk)
        mark_notification_read_for_user(request.user, f"msg_{quote.id}")
        form = QuoteManageForm(instance=quote)
        context = self.get_dashboard_context(
            {
                "nav_active": "quotes",
                "quote": quote,
                "form": form,
                "page_title": f"Devis — {quote.full_name} | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/quote_detail.html", context)

    def post(self, request, pk):
        quote = get_object_or_404(ContactMessage.objects.select_related("assigned_to"), id=pk)
        form = QuoteManageForm(request.POST, instance=quote)
        if form.is_valid():
            saved = form.save()
            mark_notification_read_for_user(request.user, f"msg_{saved.id}")
            ActivityLog.log(
                request,
                "Demandes de devis",
                f"Statut mis à jour ({saved.get_status_display()})",
                f"{saved.full_name} — {saved.get_service_display()}",
            )
            messages.success(request, f"Demande de devis de {saved.full_name} mise à jour.")
            return redirect("dashboard:quote_detail", pk=saved.id)

        context = self.get_dashboard_context(
            {
                "nav_active": "quotes",
                "quote": quote,
                "form": form,
                "page_title": f"Devis — {quote.full_name} | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/quote_detail.html", context)


# ==============================================================================
# MODULE 3 : MESSAGES CLIENTS (BOÎTE DE RÉCEPTION)
# ==============================================================================


class DashboardMessagesListView(StaffRequiredMixin, View):
    """Boîte de réception intégrée des messages et formulaires de contact."""

    def get(self, request):
        qs = ContactMessage.objects.order_by("-created_at")
        etat = request.GET.get("etat", "").strip()
        service_filter = request.GET.get("service", "").strip()
        q = request.GET.get("q", "").strip()

        if etat == "nouveaux":
            qs = qs.filter(is_processed=False)
        elif etat == "traites":
            qs = qs.filter(is_processed=True)

        if service_filter:
            qs = qs.filter(service=service_filter)
        if q:
            qs = qs.filter(
                Q(full_name__icontains=q)
                | Q(company__icontains=q)
                | Q(email__icontains=q)
                | Q(phone__icontains=q)
                | Q(message__icontains=q)
            )

        paginator = Paginator(qs, 15)
        page_obj = paginator.get_page(request.GET.get("page"))

        context = self.get_dashboard_context(
            {
                "nav_active": "messages",
                "page_obj": page_obj,
                "etat": etat,
                "service_filter": service_filter,
                "service_choices": ContactMessage.SERVICE_CHOICES,
                "search_query": q,
                "total_messages_count": ContactMessage.objects.count(),
                "processed_messages_count": ContactMessage.objects.filter(is_processed=True).count(),
                "page_title": "Messages clients | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/messages_list.html", context)


class DashboardMessageDetailView(StaffRequiredMixin, View):
    """Consultation complète et traitement d'un message client sans ouvrir de webmail."""

    def get(self, request, pk):
        msg = get_object_or_404(ContactMessage, id=pk)
        mark_notification_read_for_user(request.user, f"msg_{msg.id}")
        form = MessageUpdateForm(instance=msg)
        context = self.get_dashboard_context(
            {
                "nav_active": "messages",
                "msg": msg,
                "form": form,
                "page_title": f"Message de {msg.full_name} | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/message_detail.html", context)

    def post(self, request, pk):
        msg = get_object_or_404(ContactMessage, id=pk)
        mark_notification_read_for_user(request.user, f"msg_{msg.id}")
        action = request.POST.get("quick_action", "")
        if action == "mark_processed":
            msg.is_processed = True
            msg.save(update_fields=["is_processed"])
            ActivityLog.log(request, "Messages", "Message marqué comme traité", msg.full_name)
            messages.success(request, "Message marqué comme traité.")
            return redirect("dashboard:message_detail", pk=msg.id)
        if action == "reopen":
            msg.is_processed = False
            msg.save(update_fields=["is_processed"])
            ActivityLog.log(request, "Messages", "Message réouvert", msg.full_name)
            messages.info(request, "Message replacé en non traité.")
            return redirect("dashboard:message_detail", pk=msg.id)

        form = MessageUpdateForm(request.POST, instance=msg)
        if form.is_valid():
            saved = form.save()
            ActivityLog.log(request, "Messages", "Suivi enregistré", saved.full_name)
            messages.success(request, "Suivi du message enregistré.")
            return redirect("dashboard:message_detail", pk=msg.id)

        context = self.get_dashboard_context(
            {
                "nav_active": "messages",
                "msg": msg,
                "form": form,
                "page_title": f"Message de {msg.full_name} | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/message_detail.html", context)


# ==============================================================================
# MODULE 4 : COMMANDES STORE & EXPORTS (CSV, EXCEL, PDF)
# ==============================================================================


class DashboardOrdersListView(StaffRequiredMixin, View):
    """Liste filtrable et paginée des commandes Store."""

    def get(self, request):
        qs, status_filter, q = _build_filtered_orders_qs(request)
        paginator = Paginator(qs, 15)
        page_obj = paginator.get_page(request.GET.get("page"))

        export_params = request.GET.copy()
        export_params.pop("page", None)
        export_qs = export_params.urlencode()

        context = self.get_dashboard_context(
            {
                "nav_active": "orders",
                "page_obj": page_obj,
                "status_choices": Order.STATUS_CHOICES,
                "status_filter": status_filter,
                "search_query": q,
                "export_qs": export_qs,
                "total_count": qs.count(),
                "page_title": "Commandes Store | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/orders_list.html", context)


class DashboardOrdersExportView(StaffRequiredMixin, View):
    """Exportation de la liste des commandes filtrées en CSV, Excel (.xlsx) ou PDF."""

    def get(self, request, fmt):
        qs, _, _ = _build_filtered_orders_qs(request)
        fmt = (fmt or "").lower()
        stamp = timezone.localdate().strftime("%Y%m%d")

        headers = [
            "Référence",
            "Date",
            "Client",
            "Entreprise",
            "E-mail",
            "Téléphone",
            "Type",
            "Paiement",
            "Statut",
            "Total (FCFA)",
        ]
        rows = [
            [
                o.order_number,
                o.created_at.strftime("%d/%m/%Y %H:%M"),
                o.full_name,
                o.company_name or "Particulier",
                o.email,
                o.phone,
                o.get_order_type_display(),
                o.get_payment_method_display(),
                o.get_status_display(),
                int(o.total_amount),
            ]
            for o in qs
        ]

        if fmt == "csv":
            response = HttpResponse(content_type="text/csv; charset=utf-8-sig")
            response["Content-Disposition"] = f'attachment; filename="commandes_hadena_{stamp}.csv"'
            writer = csv.writer(response, delimiter=";")
            writer.writerow(headers)
            for row in rows:
                writer.writerow(row)
            return response

        if fmt == "xlsx":
            import openpyxl
            from openpyxl.styles import Alignment, Font, PatternFill

            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Commandes Store"
            ws.append(headers)

            header_fill = PatternFill(start_color="0B1A3B", end_color="0B1A3B", fill_type="solid")
            header_font = Font(color="FFFFFF", bold=True)
            for cell in ws[1]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center")

            for row in rows:
                ws.append(row)

            for col_idx, column_cells in enumerate(ws.columns, start=1):
                max_len = max((len(str(c.value or "")) for c in column_cells), default=12)
                ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = min(max_len + 4, 38)

            buf = io.BytesIO()
            wb.save(buf)
            buf.seek(0)
            response = HttpResponse(
                buf.getvalue(),
                content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            response["Content-Disposition"] = f'attachment; filename="commandes_hadena_{stamp}.xlsx"'
            return response

        if fmt == "pdf":
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import A4, landscape
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

            buf = io.BytesIO()
            doc = SimpleDocTemplate(
                buf,
                pagesize=landscape(A4),
                leftMargin=24,
                rightMargin=24,
                topMargin=24,
                bottomMargin=24,
            )
            styles = getSampleStyleSheet()
            story = [
                Paragraph("<b>Hadena Limited — Export des Commandes Store</b>", styles["Title"]),
                Paragraph(
                    f"Généré le {timezone.localtime().strftime('%d/%m/%Y à %H:%M')} • {len(rows)} commande(s)",
                    styles["Normal"],
                ),
                Spacer(1, 12),
            ]

            table_data = [
                ["Référence", "Date", "Client / Entreprise", "Contact", "Paiement", "Statut", "Montant (FCFA)"]
            ]
            total_sum = 0
            for o in qs:
                total_sum += int(o.total_amount)
                table_data.append(
                    [
                        o.order_number,
                        o.created_at.strftime("%d/%m/%Y"),
                        Paragraph(f"<b>{o.full_name}</b><br/>{o.company_name or 'Particulier'}", styles["Normal"]),
                        Paragraph(f"{o.email}<br/>{o.phone}", styles["Normal"]),
                        o.get_payment_method_display(),
                        o.get_status_display(),
                        f"{int(o.total_amount):,}".replace(",", " "),
                    ]
                )
            table_data.append(["", "", "", "", "", "TOTAL :", f"{total_sum:,}".replace(",", " ") + " FCFA"])

            tbl = Table(table_data, colWidths=[95, 65, 165, 165, 110, 85, 95])
            tbl.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B1A3B")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#F8FAFC")]),
                        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#E2E8F0")),
                        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                        ("ALIGN", (-1, 1), (-1, -1), "RIGHT"),
                        ("TOPPADDING", (0, 0), (-1, -1), 6),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ]
                )
            )
            story.append(tbl)
            doc.build(story)
            buf.seek(0)
            response = HttpResponse(buf.getvalue(), content_type="application/pdf")
            response["Content-Disposition"] = f'attachment; filename="commandes_hadena_{stamp}.pdf"'
            return response

        messages.error(request, "Format d'export non supporté.")
        return redirect("dashboard:orders_list")


class DashboardOrderDetailView(StaffRequiredMixin, View):
    """Détail d'une commande et mise à jour du statut avec notification e-mail fiable."""

    def get(self, request, order_number):
        order = get_object_or_404(Order.objects.prefetch_related("items"), order_number=order_number)
        mark_notification_read_for_user(request.user, f"order_{order.id}")
        form = OrderStatusUpdateForm(instance=order)
        context = self.get_dashboard_context(
            {
                "nav_active": "orders",
                "order": order,
                "form": form,
                "page_title": f"Commande {order.order_number} | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/order_detail.html", context)

    def post(self, request, order_number):
        order = get_object_or_404(Order.objects.prefetch_related("items"), order_number=order_number)
        mark_notification_read_for_user(request.user, f"order_{order.id}")
        previous_status = order.status
        form = OrderStatusUpdateForm(request.POST, instance=order)
        if form.is_valid():
            updated_order = form.save()
            ActivityLog.log(
                request,
                "Commandes Store",
                f"Statut -> {updated_order.get_status_display()}",
                updated_order.order_number,
            )
            notify = form.cleaned_data.get("notify_customer")
            email_error = None
            if notify and updated_order.status != previous_status:
                try:
                    sent = send_mail(
                        subject=f"[Hadena Store] Mise à jour de votre commande {updated_order.order_number}",
                        message=(
                            f"Bonjour {updated_order.full_name},\n\n"
                            f"Le statut de votre commande {updated_order.order_number} est désormais : "
                            f"{updated_order.get_status_display()}.\n\n"
                            f"Suivez votre commande à tout moment depuis votre Espace Client Hadena.\n"
                            f"Cordialement,\nL'équipe Hadena Limited."
                        ),
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[updated_order.email],
                        fail_silently=False,
                    )
                    if not sent:
                        email_error = "Le serveur mail n'a confirmé aucun envoi."
                except Exception as exc:
                    logger.exception("Erreur SMTP lors de la notification commande %s", updated_order.order_number)
                    email_error = str(exc)

            if email_error:
                messages.warning(
                    request,
                    f"Commande {updated_order.order_number} mise à jour ({updated_order.get_status_display()}), mais l'envoi d'e-mail au client a échoué : {email_error}",
                )
            else:
                messages.success(
                    request,
                    f"Commande {updated_order.order_number} mise à jour ({updated_order.get_status_display()}).",
                )
            return redirect("dashboard:order_detail", order_number=updated_order.order_number)

        context = self.get_dashboard_context(
            {
                "nav_active": "orders",
                "order": order,
                "form": form,
                "page_title": f"Commande {order.order_number} | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/order_detail.html", context)


# ==============================================================================
# MODULE 5 : SERVICES IT (AVEC PAGINATION)
# ==============================================================================


class DashboardServicesListView(StaffRequiredMixin, View):
    """Gestion paginée des services IT publiés sur la page d'accueil et /services/."""

    def get(self, request):
        qs = ServiceItem.objects.order_by("order", "id")
        family_filter = request.GET.get("famille", "").strip()
        q = request.GET.get("q", "").strip()

        if family_filter:
            qs = qs.filter(family=family_filter)
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(short_desc__icontains=q) | Q(family_label__icontains=q))

        paginator = Paginator(qs, 10)
        page_obj = paginator.get_page(request.GET.get("page"))

        context = self.get_dashboard_context(
            {
                "nav_active": "services",
                "page_obj": page_obj,
                "services": page_obj.object_list,
                "family_choices": ServiceItem.FAMILY_CHOICES,
                "family_filter": family_filter,
                "search_query": q,
                "published_count": ServiceItem.objects.filter(is_published=True).count(),
                "total_count": ServiceItem.objects.count(),
                "page_title": "Services IT | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/services_list.html", context)


class DashboardServiceFormView(StaffRequiredMixin, View):
    """Ajout ou modification d'un service IT."""

    def get(self, request, pk=None):
        service = get_object_or_404(ServiceItem, id=pk) if pk else None
        form = ServiceItemForm(instance=service)
        context = self.get_dashboard_context(
            {
                "nav_active": "services",
                "service": service,
                "form": form,
                "page_title": f"{'Modifier' if service else 'Nouveau'} Service IT | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/service_form.html", context)

    def post(self, request, pk=None):
        service = get_object_or_404(ServiceItem, id=pk) if pk else None
        form = ServiceItemForm(request.POST, request.FILES, instance=service)
        if form.is_valid():
            saved = form.save()
            ActivityLog.log(
                request,
                "Services",
                "Service modifié" if service else "Service créé",
                saved.title,
            )
            messages.success(request, f"Service « {saved.title} » enregistré avec succès.")
            return redirect("dashboard:services_list")

        context = self.get_dashboard_context(
            {
                "nav_active": "services",
                "service": service,
                "form": form,
                "page_title": f"{'Modifier' if service else 'Nouveau'} Service IT | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/service_form.html", context)


class DashboardServiceToggleView(StaffRequiredMixin, View):
    """Publier ou masquer un service en 1 clic."""

    def post(self, request, pk):
        service = get_object_or_404(ServiceItem, id=pk)
        service.is_published = not service.is_published
        service.save(update_fields=["is_published"])
        lbl = "publié" if service.is_published else "masqué"
        ActivityLog.log(request, "Services", f"Service {lbl}", service.title)
        messages.success(request, f"Le service « {service.title} » est maintenant {lbl}.")
        return redirect("dashboard:services_list")


# ==============================================================================
# MODULE 6 : MATÉRIELS & LOGICIELS (CATALOGUE STORE + PAGINATION)
# ==============================================================================


class DashboardProductsListView(StaffRequiredMixin, View):
    """Gestion complète et paginée du catalogue matériels & logiciels du Store."""

    def get(self, request):
        qs = Product.objects.select_related("category").order_by("category__order", "name")
        cat_filter = request.GET.get("categorie", "").strip()
        q = request.GET.get("q", "").strip()

        if cat_filter:
            qs = qs.filter(category__slug=cat_filter)
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(sku__icontains=q) | Q(brand__icontains=q))

        paginator = Paginator(qs, 15)
        page_obj = paginator.get_page(request.GET.get("page"))

        context = self.get_dashboard_context(
            {
                "nav_active": "catalog",
                "page_obj": page_obj,
                "categories": Category.objects.order_by("order", "name"),
                "cat_filter": cat_filter,
                "search_query": q,
                "total_products": qs.count(),
                "page_title": "Matériels & Logiciels | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/products_list.html", context)


class DashboardProductFormView(StaffRequiredMixin, View):
    """Création ou édition d'un produit du Store."""

    def get(self, request, pk=None):
        product = get_object_or_404(Product, id=pk) if pk else None
        form = ProductForm(instance=product)
        context = self.get_dashboard_context(
            {
                "nav_active": "catalog",
                "product": product,
                "form": form,
                "page_title": f"{'Modifier' if product else 'Ajouter'} un Produit | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/product_form.html", context)

    def post(self, request, pk=None):
        product = get_object_or_404(Product, id=pk) if pk else None
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            saved = form.save()
            ActivityLog.log(
                request,
                "Matériels & logiciels",
                "Produit modifié" if product else "Produit ajouté",
                saved.name,
            )
            messages.success(request, f"Produit « {saved.name} » enregistré avec succès.")
            return redirect("dashboard:products_list")

        context = self.get_dashboard_context(
            {
                "nav_active": "catalog",
                "product": product,
                "form": form,
                "page_title": f"{'Modifier' if product else 'Ajouter'} un Produit | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/product_form.html", context)


class DashboardProductToggleView(StaffRequiredMixin, View):
    """Active ou masque un produit en 1 clic."""

    def post(self, request, pk):
        product = get_object_or_404(Product, id=pk)
        product.is_active = not product.is_active
        product.save(update_fields=["is_active"])
        state_lbl = "activé" if product.is_active else "masqué"
        ActivityLog.log(request, "Matériels & logiciels", f"Produit {state_lbl}", product.name)
        messages.success(request, f"Le produit « {product.name} » a été {state_lbl}.")
        return redirect("dashboard:products_list")


class DashboardCategoriesView(StaffRequiredMixin, View):
    """Gestion paginée des catégories du catalogue Store."""

    def get(self, request):
        qs = Category.objects.annotate(products_count=Count("products")).order_by("order", "name")
        paginator = Paginator(qs, 10)
        page_obj = paginator.get_page(request.GET.get("page"))
        context = self.get_dashboard_context(
            {
                "nav_active": "catalog",
                "page_obj": page_obj,
                "categories": page_obj.object_list,
                "form": CategoryForm(),
                "page_title": "Catégories du Catalogue | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/categories.html", context)

    def post(self, request):
        toggle_id = request.POST.get("toggle_id")
        if toggle_id:
            cat = get_object_or_404(Category, id=toggle_id)
            cat.is_active = not cat.is_active
            cat.save(update_fields=["is_active"])
            ActivityLog.log(request, "Matériels & logiciels", "Visibilité catégorie modifiée", cat.name)
            messages.success(request, f"Catégorie « {cat.name} » mise à jour.")
            return redirect("dashboard:categories")

        form = CategoryForm(request.POST)
        if form.is_valid():
            cat = form.save()
            ActivityLog.log(request, "Matériels & logiciels", "Catégorie créée", cat.name)
            messages.success(request, f"Catégorie « {cat.name} » créée.")
            return redirect("dashboard:categories")

        qs = Category.objects.annotate(products_count=Count("products")).order_by("order", "name")
        paginator = Paginator(qs, 10)
        page_obj = paginator.get_page(request.GET.get("page"))
        context = self.get_dashboard_context(
            {
                "nav_active": "catalog",
                "page_obj": page_obj,
                "categories": page_obj.object_list,
                "form": form,
                "page_title": "Catégories du Catalogue | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/categories.html", context)


# ==============================================================================
# MODULE 7 : FORMATIONS & SESSIONS + INSCRIPTIONS (PAGINÉES)
# ==============================================================================


class DashboardTrainingListView(StaffRequiredMixin, View):
    """Gestion paginée des modules, sessions planifiées et inscriptions reçues."""

    def get(self, request):
        modules_qs = TrainingModule.objects.order_by("order", "id")
        sessions_qs = TrainingSession.objects.order_by("order", "id")
        registrations_qs = ContactMessage.objects.filter(service="formation").order_by("-created_at")

        modules_page = Paginator(modules_qs, 10).get_page(request.GET.get("m_page"))
        sessions_page = Paginator(sessions_qs, 10).get_page(request.GET.get("s_page"))
        reg_page = Paginator(registrations_qs, 10).get_page(request.GET.get("r_page"))

        context = self.get_dashboard_context(
            {
                "nav_active": "training",
                "modules_page": modules_page,
                "modules": modules_page.object_list,
                "modules_total": modules_qs.count(),
                "sessions_page": sessions_page,
                "sessions": sessions_page.object_list,
                "reg_page": reg_page,
                "registrations": reg_page.object_list,
                "registrations_total": registrations_qs.count(),
                "session_form": TrainingSessionForm(),
                "page_title": "Formations & Sessions | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/training_list.html", context)


class DashboardTrainingModuleFormView(StaffRequiredMixin, View):
    """Création ou modification d'un module de formation."""

    def get(self, request, pk=None):
        module = get_object_or_404(TrainingModule, id=pk) if pk else None
        form = TrainingModuleForm(instance=module)
        context = self.get_dashboard_context(
            {
                "nav_active": "training",
                "module": module,
                "form": form,
                "page_title": f"{'Modifier' if module else 'Nouveau'} Module Formation | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/training_module_form.html", context)

    def post(self, request, pk=None):
        module = get_object_or_404(TrainingModule, id=pk) if pk else None
        form = TrainingModuleForm(request.POST, instance=module)
        if form.is_valid():
            saved = form.save()
            ActivityLog.log(
                request,
                "Formations",
                "Module modifié" if module else "Module ajouté",
                saved.title,
            )
            messages.success(request, f"Module de formation « {saved.title} » enregistré.")
            return redirect("dashboard:training_list")

        context = self.get_dashboard_context(
            {
                "nav_active": "training",
                "module": module,
                "form": form,
                "page_title": f"{'Modifier' if module else 'Nouveau'} Module Formation | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/training_module_form.html", context)


class DashboardTrainingModuleToggleView(StaffRequiredMixin, View):
    """Active/désactive un module de formation."""

    def post(self, request, pk):
        module = get_object_or_404(TrainingModule, id=pk)
        module.is_active = not module.is_active
        module.save(update_fields=["is_active"])
        ActivityLog.log(request, "Formations", "Visibilité module modifiée", module.title)
        messages.success(request, f"Module « {module.title} » mis à jour.")
        return redirect("dashboard:training_list")


class DashboardTrainingSessionManageView(StaffRequiredMixin, View):
    """Création, activation ou suppression d'une session de formation."""

    def post(self, request):
        delete_id = request.POST.get("delete_id")
        if delete_id:
            sess = get_object_or_404(TrainingSession, id=delete_id)
            title = sess.course
            sess.delete()
            ActivityLog.log(request, "Formations", "Session supprimée", title)
            messages.success(request, "Session supprimée du calendrier.")
            return redirect("dashboard:training_list")

        toggle_id = request.POST.get("toggle_id")
        if toggle_id:
            sess = get_object_or_404(TrainingSession, id=toggle_id)
            sess.is_active = not sess.is_active
            sess.save(update_fields=["is_active"])
            ActivityLog.log(request, "Formations", "Visibilité session modifiée", sess.course)
            messages.success(request, "Visibilité de la session mise à jour.")
            return redirect("dashboard:training_list")

        form = TrainingSessionForm(request.POST)
        if form.is_valid():
            sess = form.save()
            ActivityLog.log(request, "Formations", "Session planifiée", sess.course)
            messages.success(request, f"Session « {sess.course} » ajoutée au calendrier.")
            return redirect("dashboard:training_list")

        modules_qs = TrainingModule.objects.order_by("order", "id")
        sessions_qs = TrainingSession.objects.order_by("order", "id")
        registrations_qs = ContactMessage.objects.filter(service="formation").order_by("-created_at")
        context = self.get_dashboard_context(
            {
                "nav_active": "training",
                "modules_page": Paginator(modules_qs, 10).get_page(1),
                "modules": modules_qs[:10],
                "modules_total": modules_qs.count(),
                "sessions_page": Paginator(sessions_qs, 10).get_page(1),
                "sessions": sessions_qs[:10],
                "reg_page": Paginator(registrations_qs, 10).get_page(1),
                "registrations": registrations_qs[:10],
                "registrations_total": registrations_qs.count(),
                "session_form": form,
                "page_title": "Formations & Sessions | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/training_list.html", context)


# ==============================================================================
# MODULE 8 : RÉFÉRENCES CLIENTS (AVEC PAGINATION)
# ==============================================================================


class DashboardReferencesListView(StaffRequiredMixin, View):
    """Liste paginée des clients et partenaires de référence."""

    def get(self, request):
        refs = ClientReference.objects.order_by("order", "id")
        q = request.GET.get("q", "").strip()
        if q:
            refs = refs.filter(Q(name__icontains=q) | Q(sector__icontains=q) | Q(description__icontains=q))
        paginator = Paginator(refs, 9)
        page_obj = paginator.get_page(request.GET.get("page"))

        context = self.get_dashboard_context(
            {
                "nav_active": "references",
                "page_obj": page_obj,
                "references": page_obj.object_list,
                "search_query": q,
                "active_count": ClientReference.objects.filter(is_active=True).count(),
                "page_title": "Références clients | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/references_list.html", context)


class DashboardReferenceFormView(StaffRequiredMixin, View):
    """Création ou modification d'une référence client."""

    def get(self, request, pk=None):
        ref = get_object_or_404(ClientReference, id=pk) if pk else None
        form = ClientReferenceForm(instance=ref)
        context = self.get_dashboard_context(
            {
                "nav_active": "references",
                "reference": ref,
                "form": form,
                "page_title": f"{'Modifier' if ref else 'Ajouter'} une Référence Client | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/reference_form.html", context)

    def post(self, request, pk=None):
        ref = get_object_or_404(ClientReference, id=pk) if pk else None
        form = ClientReferenceForm(request.POST, request.FILES, instance=ref)
        if form.is_valid():
            saved = form.save()
            ActivityLog.log(
                request,
                "Références clients",
                "Référence modifiée" if ref else "Référence ajoutée",
                saved.name,
            )
            messages.success(request, f"Référence client « {saved.name} » enregistrée.")
            return redirect("dashboard:references_list")

        context = self.get_dashboard_context(
            {
                "nav_active": "references",
                "reference": ref,
                "form": form,
                "page_title": f"{'Modifier' if ref else 'Ajouter'} une Référence Client | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/reference_form.html", context)


class DashboardReferenceToggleView(StaffRequiredMixin, View):
    """Active ou masque une référence client."""

    def post(self, request, pk):
        ref = get_object_or_404(ClientReference, id=pk)
        ref.is_active = not ref.is_active
        ref.save(update_fields=["is_active"])
        ActivityLog.log(
            request,
            "Références clients",
            "Référence publiée" if ref.is_active else "Référence masquée",
            ref.name,
        )
        messages.success(request, f"Visibilité de « {ref.name} » mise à jour.")
        return redirect("dashboard:references_list")


class DashboardReferenceDeleteView(StaffRequiredMixin, View):
    """Suppression d'une référence client."""

    def post(self, request, pk):
        ref = get_object_or_404(ClientReference, id=pk)
        name = ref.name
        ref.delete()
        ActivityLog.log(request, "Références clients", "Référence supprimée", name)
        messages.success(request, f"Référence « {name} » supprimée.")
        return redirect("dashboard:references_list")


# ==============================================================================
# MODULE 9 : MÉDIATHÈQUE (IMAGES, DOCUMENTS, FICHIERS)
# ==============================================================================


class DashboardMediaListView(StaffRequiredMixin, View):
    """Médiathèque centralisée paginée : upload, aperçu, copie d'URL et filtrage."""

    def get(self, request):
        qs = MediaAsset.objects.select_related("uploaded_by").order_by("-created_at")
        cat = request.GET.get("categorie", "").strip()
        q = request.GET.get("q", "").strip()
        if cat:
            qs = qs.filter(category=cat)
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q))

        paginator = Paginator(qs, 12)
        page_obj = paginator.get_page(request.GET.get("page"))

        context = self.get_dashboard_context(
            {
                "nav_active": "media",
                "page_obj": page_obj,
                "form": MediaAssetForm(),
                "category_choices": MediaAsset.CATEGORY_CHOICES,
                "cat_filter": cat,
                "search_query": q,
                "total_media": MediaAsset.objects.count(),
                "page_title": "Médias & Fichiers | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/media_list.html", context)

    def post(self, request):
        form = MediaAssetForm(request.POST, request.FILES)
        if form.is_valid():
            asset = form.save(commit=False)
            asset.uploaded_by = request.user
            asset.save()
            ActivityLog.log(request, "Médias", "Fichier téléversé", asset.title)
            messages.success(request, f"Média « {asset.title} » ajouté à la bibliothèque.")
            return redirect("dashboard:media_list")

        qs = MediaAsset.objects.select_related("uploaded_by").order_by("-created_at")
        paginator = Paginator(qs, 12)
        context = self.get_dashboard_context(
            {
                "nav_active": "media",
                "page_obj": paginator.get_page(1),
                "form": form,
                "category_choices": MediaAsset.CATEGORY_CHOICES,
                "cat_filter": "",
                "search_query": "",
                "total_media": MediaAsset.objects.count(),
                "page_title": "Médias & Fichiers | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/media_list.html", context)


class DashboardMediaDeleteView(StaffRequiredMixin, View):
    """Suppression d'un média de la bibliothèque."""

    def post(self, request, pk):
        asset = get_object_or_404(MediaAsset, id=pk)
        title = asset.title
        if asset.file:
            asset.file.delete(save=False)
        asset.delete()
        ActivityLog.log(request, "Médias", "Fichier supprimé", title)
        messages.success(request, f"Média « {title} » supprimé.")
        return redirect("dashboard:media_list")


# ==============================================================================
# MODULE 10 : PAGES DU SITE (AVEC PAGINATION)
# ==============================================================================


class DashboardPagesListView(StaffRequiredMixin, View):
    """Gestion paginée des textes, bandeaux hero et SEO des pages du site."""

    def get(self, request):
        pages_qs = SitePageContent.objects.order_by("id")
        q = request.GET.get("q", "").strip()
        if q:
            pages_qs = pages_qs.filter(Q(title__icontains=q) | Q(permalink__icontains=q) | Q(hero_title__icontains=q))
        paginator = Paginator(pages_qs, 10)
        page_obj = paginator.get_page(request.GET.get("page"))

        context = self.get_dashboard_context(
            {
                "nav_active": "pages",
                "page_obj": page_obj,
                "pages_list": page_obj.object_list,
                "search_query": q,
                "published_pages": SitePageContent.objects.filter(is_published=True).count(),
                "total_pages": SitePageContent.objects.count(),
                "page_title": "Pages du site | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/pages_list.html", context)


class DashboardPageEditView(StaffRequiredMixin, View):
    """Édition du contenu et SEO d'une page du site."""

    def get(self, request, pk):
        page_obj = get_object_or_404(SitePageContent, id=pk)
        form = SitePageContentForm(instance=page_obj)
        context = self.get_dashboard_context(
            {
                "nav_active": "pages",
                "site_page": page_obj,
                "form": form,
                "page_title": f"Éditer {page_obj.title} | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/page_form.html", context)

    def post(self, request, pk):
        page_obj = get_object_or_404(SitePageContent, id=pk)
        form = SitePageContentForm(request.POST, instance=page_obj)
        if form.is_valid():
            saved = form.save()
            ActivityLog.log(request, "Pages du site", "Contenu mis à jour", saved.title)
            messages.success(request, f"Page « {saved.title} » mise à jour.")
            return redirect("dashboard:pages_list")

        context = self.get_dashboard_context(
            {
                "nav_active": "pages",
                "site_page": page_obj,
                "form": form,
                "page_title": f"Éditer {page_obj.title} | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/page_form.html", context)


# ==============================================================================
# MODULE 11 : UTILISATEURS (ADMINISTRATEURS & CLIENTS STORE, PAGINÉS)
# ==============================================================================


class DashboardUsersListView(StaffRequiredMixin, View):
    """Gestion unifiée de tous les comptes : Administrateurs & Clients Store."""

    def get(self, request):
        role_filter = request.GET.get("role", "").strip()
        q = request.GET.get("q", "").strip()

        qs = (
            User.objects.select_related("customer_profile")
            .annotate(orders_count=Count("orders"))
            .order_by("-is_superuser", "-is_staff", "-date_joined")
        )
        if role_filter == "staff":
            qs = qs.filter(Q(is_staff=True) | Q(is_superuser=True))
        elif role_filter == "clients":
            qs = qs.filter(is_staff=False, is_superuser=False)

        if q:
            qs = qs.filter(
                Q(username__icontains=q)
                | Q(first_name__icontains=q)
                | Q(last_name__icontains=q)
                | Q(email__icontains=q)
                | Q(customer_profile__company_name__icontains=q)
            )

        paginator = Paginator(qs, 12)
        page_obj = paginator.get_page(request.GET.get("page"))

        context = self.get_dashboard_context(
            {
                "nav_active": "users",
                "page_obj": page_obj,
                "users_list": page_obj.object_list,
                "role_filter": role_filter,
                "search_query": q,
                "total_users_count": User.objects.count(),
                "staff_count": User.objects.filter(Q(is_staff=True) | Q(is_superuser=True)).count(),
                "clients_count": User.objects.filter(is_staff=False, is_superuser=False).count(),
                "page_title": "Utilisateurs & Clients | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/users_list.html", context)


class DashboardUserCreateView(StaffRequiredMixin, View):
    """Création d'un nouvel administrateur ou collaborateur."""

    def get(self, request):
        context = self.get_dashboard_context(
            {
                "nav_active": "users",
                "form": AdminUserCreateForm(),
                "edited_user": None,
                "page_title": "Ajouter un Administrateur | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/user_form.html", context)

    def post(self, request):
        form = AdminUserCreateForm(request.POST)
        if form.is_valid():
            new_user = form.save()
            ActivityLog.log(request, "Utilisateurs", "Administrateur créé", new_user.username)
            messages.success(request, f"Utilisateur « {new_user.username} » créé avec succès.")
            return redirect("dashboard:users_list")

        context = self.get_dashboard_context(
            {
                "nav_active": "users",
                "form": form,
                "edited_user": None,
                "page_title": "Ajouter un Administrateur | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/user_form.html", context)


class DashboardUserEditView(StaffRequiredMixin, View):
    """Modification des informations et permissions d'un utilisateur."""

    def get(self, request, pk):
        edited_user = get_object_or_404(User, id=pk)
        form = AdminUserEditForm(instance=edited_user)
        context = self.get_dashboard_context(
            {
                "nav_active": "users",
                "form": form,
                "edited_user": edited_user,
                "page_title": f"Modifier {edited_user.username} | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/user_form.html", context)

    def post(self, request, pk):
        edited_user = get_object_or_404(User, id=pk)
        form = AdminUserEditForm(request.POST, instance=edited_user)
        if form.is_valid():
            saved = form.save()
            ActivityLog.log(request, "Utilisateurs", "Permissions mises à jour", saved.username)
            messages.success(request, f"Compte « {saved.username} » mis à jour.")
            return redirect("dashboard:users_list")

        context = self.get_dashboard_context(
            {
                "nav_active": "users",
                "form": form,
                "edited_user": edited_user,
                "page_title": f"Modifier {edited_user.username} | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/user_form.html", context)


class DashboardUserToggleView(StaffRequiredMixin, View):
    """Active ou désactive un compte utilisateur (protection contre auto-désactivation)."""

    def post(self, request, pk):
        target = get_object_or_404(User, id=pk)
        if target.id == request.user.id:
            messages.error(request, "Vous ne pouvez pas désactiver votre propre compte connecté.")
            return redirect("dashboard:users_list")
        target.is_active = not target.is_active
        target.save(update_fields=["is_active"])
        lbl = "activé" if target.is_active else "désactivé"
        ActivityLog.log(request, "Utilisateurs", f"Compte {lbl}", target.username)
        messages.success(request, f"Compte « {target.username} » {lbl}.")
        return redirect("dashboard:users_list")


# ==============================================================================
# MODULE 12 : PARAMÈTRES GLOBAUX (CMS, LOGO, COORDONNÉES, SEO)
# ==============================================================================


class DashboardCmsSettingsView(StaffRequiredMixin, View):
    """Paramétrage global du site principal (logo, coordonnées, réseaux, SEO)."""

    def get(self, request):
        cfg = SiteConfiguration.get_solo()
        form = SiteConfigurationForm(instance=cfg)
        context = self.get_dashboard_context(
            {
                "nav_active": "cms",
                "cfg": cfg,
                "form": form,
                "page_title": "Paramètres généraux & SEO | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/cms_settings.html", context)

    def post(self, request):
        cfg = SiteConfiguration.get_solo()
        form = SiteConfigurationForm(request.POST, request.FILES, instance=cfg)
        if form.is_valid():
            saved = form.save(commit=False)
            if form.cleaned_data.get("reset_logo") and saved.logo:
                saved.logo.delete(save=False)
                saved.logo = None
            saved.save()
            ActivityLog.log(request, "Paramètres", "Configuration du site mise à jour", saved.company_name)
            messages.success(request, "Les paramètres du site principal ont été mis à jour en temps réel.")
            return redirect("dashboard:cms_settings")

        context = self.get_dashboard_context(
            {
                "nav_active": "cms",
                "cfg": cfg,
                "form": form,
                "page_title": "Paramètres généraux & SEO | Dashboard Hadena",
            }
        )
        return render(request, "dashboard/cms_settings.html", context)
