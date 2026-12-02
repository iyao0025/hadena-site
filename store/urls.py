from django.urls import path

from . import views

app_name = "store"

urlpatterns = [
    path("", views.StoreCatalogView.as_view(), name="catalog"),
    path("produit/<slug:slug>/", views.ProductDetailView.as_view(), name="product_detail"),
    path("panier/etat/", views.CartStateView.as_view(), name="cart_state"),
    path("panier/ajouter/<int:product_id>/", views.CartAddView.as_view(), name="cart_add"),
    path("panier/modifier/<int:product_id>/", views.CartUpdateView.as_view(), name="cart_update"),
    path("panier/supprimer/<int:product_id>/", views.CartRemoveView.as_view(), name="cart_remove"),
    path("commander/", views.CheckoutView.as_view(), name="checkout"),
    path("confirmation/<str:order_number>/", views.OrderConfirmationView.as_view(), name="order_confirmation"),
    path(
        "confirmation/<str:order_number>/creer-compte/",
        views.PostPurchaseCreateAccountView.as_view(),
        name="post_purchase_account",
    ),
    path("commande/<str:order_number>/proforma/", views.OrderProformaView.as_view(), name="order_proforma"),
    path("connexion/", views.CustomerLoginView.as_view(), name="login"),
    path("inscription/", views.CustomerRegisterView.as_view(), name="register"),
    path("deconnexion/", views.CustomerLogoutView.as_view(), name="logout"),
    path("compte/", views.CustomerDashboardView.as_view(), name="customer_dashboard"),
    path("compte/commande/<str:order_number>/", views.CustomerOrderDetailView.as_view(), name="order_detail"),
]
