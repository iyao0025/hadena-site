from decimal import Decimal

from django import template

register = template.Library()


@register.filter(name="fcfa")
def fcfa_filter(value):
    """Formate un montant numérique en FCFA avec séparateur de milliers (ex: 450 000 FCFA)."""
    if value is None or value == "":
        return "0 FCFA"
    try:
        val = int(Decimal(value))
        return f"{val:,}".replace(",", " ") + " FCFA"
    except (TypeError, ValueError):
        return f"{value} FCFA"
