"""Mensajes de rechazo para PERSONAS: frase propia por categoría, sin código interno ni enlace.

El texto de ``agent_reason`` está escrito para un agente (inglés, ``trusteed:R0xx``, «escala a un comprador humano»).
Una persona recibe una frase traducible por categoría. Al empleado que confirma desde el panel se le dice además qué regla fue.
"""
import re
from typing import Optional

# Categoría por número de regla (misma clasificación que el servidor: CATEGORY_BY_RULE).
_CATEGORY_BY_RULE = {
    "R014": "destination", "R019": "destination", "R025": "destination",
    "R022": "payment_method",
    "R020": "timing",
}
_KNOWN = ("destination", "payment_method", "timing")
_EVAL_ID = re.compile(r"evaluationId=(\S+)")
_NOTHING_CHARGED = re.compile(r"and nothing was charged")


def category_for(rule_code: Optional[str], server_category: Optional[str] = None) -> str:
    number = (rule_code or "")[:4]
    if number in _CATEGORY_BY_RULE:
        return _CATEGORY_BY_RULE[number]
    return server_category if server_category in _KNOWN else "other"


def phrase_for(env, category: str) -> str:
    """Frase en el idioma del USUARIO (``env._``): la función suelta ``_`` de Odoo no recibe el idioma aquí."""
    _ = env._
    if category == "destination":
        return _("The store does not deliver this order to that destination.")
    if category == "payment_method":
        return _("The store does not accept this payment method for this order.")
    if category == "timing":
        return _("The store is not accepting this order right now.")
    return _("This order doesn't meet the store's conditions. Contact the store if you think this is a mistake.")


def person_message(env, rule_code: Optional[str], server_category: Optional[str], original: str, *, employee: bool) -> str:
    """Frase para la persona; para el empleado, la regla y la frase, con el id de evaluación para soporte."""
    phrase = phrase_for(env, category_for(rule_code, server_category))
    if not employee:
        return phrase
    found = _EVAL_ID.search(original or "")
    text = env._("Rule “%s” blocks this order.", rule_code or "") + " " + phrase
    return f"{text} evaluationId={found.group(1)}" if found else text


def without_false_charge_claim(message: str, payment_taken: bool) -> str:
    """Con un pago hecho, ningún texto puede decir que no se cobró nada."""
    if not payment_taken:
        return message
    return _NOTHING_CHARGED.sub("and the payment already made for it needs review by the merchant", message)
