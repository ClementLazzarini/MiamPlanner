from django import template

from ..cuisine import style_moment

register = template.Library()


@register.filter
def moment(code: str, propriete: str) -> str:
    """Apparence d'un moment du repas : {{ moment.code|moment:"emoji" }} (emoji, puce, choix)."""
    return style_moment(code)[propriete]


@register.filter
def duree(minutes) -> str:
    """Durée lisible : 45 -> « 45 min », 75 -> « 1 h 15 », 120 -> « 2 h »."""
    try:
        minutes = int(minutes or 0)
    except (TypeError, ValueError):
        return ''
    if minutes < 60:
        return f"{minutes} min"
    heures, reste = divmod(minutes, 60)
    return f"{heures} h {reste:02d}" if reste else f"{heures} h"
