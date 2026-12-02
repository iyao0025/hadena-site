from store.cart import Cart, format_fcfa


def cart_context(request):
    """Expose le panier Store Hadena et ses compteurs à tous les gabarits."""
    cart = Cart(request)
    items = list(cart)
    count = sum(item["quantity"] for item in items)
    total = sum(item["total_price"] for item in items)
    return {
        "store_cart_items": items,
        "store_cart_count": count,
        "store_cart_total": total,
        "store_cart_total_formatted": format_fcfa(total),
    }
