from decimal import Decimal

from store.models import Product

CART_SESSION_KEY = "hadena_store_cart"


def format_fcfa(amount) -> str:
    """Formate un montant entier en FCFA avec séparateur d'espace (ex: 1 250 000 FCFA)."""
    try:
        val = int(Decimal(amount))
    except (TypeError, ValueError):
        return "0 FCFA"
    return f"{val:,}".replace(",", " ") + " FCFA"


class Cart:
    """Gestionnaire de panier persistant en session Django."""

    def __init__(self, request):
        self.session = request.session
        cart = self.session.get(CART_SESSION_KEY)
        if cart is None or not isinstance(cart, dict):
            cart = {}
            self.session[CART_SESSION_KEY] = cart
        self.cart = cart

    def add(self, product: Product, quantity: int = 1, override_quantity: bool = False):
        product_id = str(product.id)
        qty = max(1, int(quantity))
        if product_id not in self.cart:
            self.cart[product_id] = {"quantity": 0}
        if override_quantity:
            self.cart[product_id]["quantity"] = qty
        else:
            self.cart[product_id]["quantity"] += qty
        if self.cart[product_id]["quantity"] > 999:
            self.cart[product_id]["quantity"] = 999
        self.save()

    def set_quantity(self, product_id: int, quantity: int):
        pid = str(product_id)
        qty = int(quantity)
        if qty <= 0:
            self.cart.pop(pid, None)
        else:
            self.cart[pid] = {"quantity": min(qty, 999)}
        self.save()

    def remove(self, product_id: int):
        pid = str(product_id)
        if pid in self.cart:
            del self.cart[pid]
            self.save()

    def clear(self):
        if CART_SESSION_KEY in self.session:
            del self.session[CART_SESSION_KEY]
        self.cart = {}
        self.save()

    def save(self):
        self.session[CART_SESSION_KEY] = self.cart
        self.session.modified = True

    def __iter__(self):
        product_ids = [int(pid) for pid in self.cart.keys() if str(pid).isdigit()]
        products = Product.objects.filter(id__in=product_ids, is_active=True).select_related("category")
        product_map = {str(p.id): p for p in products}

        for pid, item_data in list(self.cart.items()):
            product = product_map.get(pid)
            if not product:
                continue
            qty = int(item_data.get("quantity", 1))
            unit_price = product.effective_price
            total_price = unit_price * qty
            yield {
                "product": product,
                "quantity": qty,
                "unit_price": unit_price,
                "total_price": total_price,
                "unit_price_formatted": format_fcfa(unit_price),
                "total_price_formatted": format_fcfa(total_price),
            }

    def __len__(self) -> int:
        return sum(int(item.get("quantity", 0)) for item in self.cart.values())

    def get_total_price(self) -> Decimal:
        total = Decimal("0")
        for item in self:
            total += item["total_price"]
        return total

    def to_json_payload(self) -> dict:
        items = []
        total_amount = Decimal("0")
        total_count = 0
        for entry in self:
            p = entry["product"]
            qty = entry["quantity"]
            total_amount += entry["total_price"]
            total_count += qty
            items.append(
                {
                    "id": p.id,
                    "name": p.name,
                    "slug": p.slug,
                    "sku": p.sku,
                    "brand": p.brand,
                    "category": p.category.name,
                    "url": p.get_absolute_url(),
                    "image_url": p.image.url if p.image else "",
                    "quantity": qty,
                    "unit_price": int(entry["unit_price"]),
                    "unit_price_formatted": entry["unit_price_formatted"],
                    "total_price": int(entry["total_price"]),
                    "total_price_formatted": entry["total_price_formatted"],
                }
            )
        return {
            "count": total_count,
            "total": int(total_amount),
            "total_formatted": format_fcfa(total_amount),
            "items": items,
        }
