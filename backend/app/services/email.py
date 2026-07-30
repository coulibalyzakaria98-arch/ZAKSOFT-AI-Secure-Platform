"""Scheduled-scan alert emails — optional, same graceful-degradation
pattern as the AI provider cascade. Without RESEND_API_KEY configured,
alerts are still computed and stored (ScanSchedule.last_run_at, the
caller's own logging) but nothing is actually sent.
"""
from app.core.config import settings


def send_alert_email(to: str, url: str, score: int, threshold: int, vulnerabilities: list[dict]) -> bool:
    """Returns True if an email was actually sent, False if skipped or failed."""
    if not settings.RESEND_API_KEY:
        return False

    try:
        import resend
        resend.api_key = settings.RESEND_API_KEY

        critical_titles = [v["title"] for v in vulnerabilities if v.get("level") == "critical"][:5]
        body_lines = [
            f"Votre site {url} a un score de sécurité de {score}/100.",
            f"Le seuil d'alerte est fixé à {threshold}/100.",
            "",
        ]
        if critical_titles:
            body_lines.append("Problèmes critiques détectés :")
            body_lines += [f"  - {t}" for t in critical_titles]

        resend.Emails.send({
            "from": settings.ALERT_FROM_EMAIL,
            "to": to,
            "subject": f"⚠️ ZAKSOFT — {url} : score {score}/100",
            "text": "\n".join(body_lines),
        })
        return True
    except Exception:
        return False


def send_invite_email(to: str, inviter_name: str, invite_link: str) -> bool:
    """Returns True if an email was actually sent, False if skipped or failed.

    Unlike scan alerts, a missing invite email fully blocks the invited
    person — so the caller always gets invite_link back in the API
    response regardless of this function's result, to share manually.
    """
    if not settings.RESEND_API_KEY:
        return False

    try:
        import resend
        resend.api_key = settings.RESEND_API_KEY

        body = (
            f"{inviter_name or 'Un collègue'} vous invite à rejoindre son espace ZAKSOFT.\n\n"
            f"Cliquez sur ce lien pour rejoindre l'équipe :\n{invite_link}\n"
        )
        resend.Emails.send({
            "from": settings.ALERT_FROM_EMAIL,
            "to": to,
            "subject": "Invitation à rejoindre une équipe ZAKSOFT",
            "text": body,
        })
        return True
    except Exception:
        return False
