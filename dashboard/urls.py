from django.urls import path

from . import views

app_name = "dashboard"

urlpatterns = [
    path("connexion/", views.DashboardLoginView.as_view(), name="login"),
    path("deconnexion/", views.DashboardLogoutView.as_view(), name="logout"),
    path("", views.DashboardOverviewView.as_view(), name="overview"),
    # Notifications temps réel (polling & marquage lu sans rechargement)
    path("api/notifications/", views.DashboardNotificationsApiView.as_view(), name="notifications_api"),
    path("notifications/lire/", views.DashboardNotificationMarkReadView.as_view(), name="notifications_mark_read"),
    # Demandes de devis
    path("devis/", views.DashboardQuotesListView.as_view(), name="quotes_list"),
    path("devis/<int:pk>/", views.DashboardQuoteDetailView.as_view(), name="quote_detail"),
    # Messages clients
    path("messages/", views.DashboardMessagesListView.as_view(), name="messages_list"),
    path("messages/<int:pk>/", views.DashboardMessageDetailView.as_view(), name="message_detail"),
    # Commandes Store + Export (CSV, Excel, PDF)
    path("commandes/", views.DashboardOrdersListView.as_view(), name="orders_list"),
    path("commandes/export/<str:fmt>/", views.DashboardOrdersExportView.as_view(), name="orders_export"),
    path("commandes/<str:order_number>/", views.DashboardOrderDetailView.as_view(), name="order_detail"),
    # Services IT
    path("services/", views.DashboardServicesListView.as_view(), name="services_list"),
    path("services/ajouter/", views.DashboardServiceFormView.as_view(), name="service_add"),
    path("services/<int:pk>/modifier/", views.DashboardServiceFormView.as_view(), name="service_edit"),
    path("services/<int:pk>/toggle/", views.DashboardServiceToggleView.as_view(), name="service_toggle"),
    # Catalogue Matériels & Logiciels
    path("catalogue/", views.DashboardProductsListView.as_view(), name="products_list"),
    path("catalogue/produit/ajouter/", views.DashboardProductFormView.as_view(), name="product_add"),
    path("catalogue/produit/<int:pk>/modifier/", views.DashboardProductFormView.as_view(), name="product_edit"),
    path("catalogue/produit/<int:pk>/toggle/", views.DashboardProductToggleView.as_view(), name="product_toggle"),
    path("catalogue/categories/", views.DashboardCategoriesView.as_view(), name="categories"),
    # Formations
    path("formations/", views.DashboardTrainingListView.as_view(), name="training_list"),
    path("formations/module/ajouter/", views.DashboardTrainingModuleFormView.as_view(), name="training_module_add"),
    path(
        "formations/module/<int:pk>/modifier/",
        views.DashboardTrainingModuleFormView.as_view(),
        name="training_module_edit",
    ),
    path(
        "formations/module/<int:pk>/toggle/",
        views.DashboardTrainingModuleToggleView.as_view(),
        name="training_module_toggle",
    ),
    path("formations/session/", views.DashboardTrainingSessionManageView.as_view(), name="training_session_manage"),
    # Références Clients
    path("references/", views.DashboardReferencesListView.as_view(), name="references_list"),
    path("references/ajouter/", views.DashboardReferenceFormView.as_view(), name="reference_add"),
    path("references/<int:pk>/modifier/", views.DashboardReferenceFormView.as_view(), name="reference_edit"),
    path("references/<int:pk>/toggle/", views.DashboardReferenceToggleView.as_view(), name="reference_toggle"),
    path("references/<int:pk>/supprimer/", views.DashboardReferenceDeleteView.as_view(), name="reference_delete"),
    # Médias
    path("medias/", views.DashboardMediaListView.as_view(), name="media_list"),
    path("medias/<int:pk>/supprimer/", views.DashboardMediaDeleteView.as_view(), name="media_delete"),
    # Pages du site
    path("pages/", views.DashboardPagesListView.as_view(), name="pages_list"),
    path("pages/<int:pk>/modifier/", views.DashboardPageEditView.as_view(), name="page_edit"),
    # Utilisateurs (Administrateurs & Clients Store)
    path("utilisateurs/", views.DashboardUsersListView.as_view(), name="users_list"),
    path("utilisateurs/ajouter/", views.DashboardUserCreateView.as_view(), name="user_add"),
    path("utilisateurs/<int:pk>/modifier/", views.DashboardUserEditView.as_view(), name="user_edit"),
    path("utilisateurs/<int:pk>/toggle/", views.DashboardUserToggleView.as_view(), name="user_toggle"),
    # Paramètres globaux CMS & SEO
    path("cms/", views.DashboardCmsSettingsView.as_view(), name="cms_settings"),
]
