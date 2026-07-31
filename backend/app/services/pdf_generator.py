import io
import textwrap

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN = 50
LINE_HEIGHT = 16
WRAP_WIDTH = 95

LEVEL_LABELS = {"critical": "CRITIQUE", "warning": "AVERTISSEMENT", "info": "INFO"}


def _new_page(c) -> float:
    c.showPage()
    return PAGE_HEIGHT - MARGIN


def _write_line(c, y: float, text: str, font: str = "Helvetica", size: int = 11) -> float:
    if y < MARGIN:
        y = _new_page(c)
    c.setFont(font, size)
    c.drawString(MARGIN, y, text)
    return y - LINE_HEIGHT


def _write_wrapped(c, y: float, text: str, font: str = "Helvetica", size: int = 10, indent: str = "") -> float:
    for raw_line in (text or "").splitlines() or [""]:
        for line in textwrap.wrap(raw_line, WRAP_WIDTH) or [""]:
            y = _write_line(c, y, f"{indent}{line}", font, size)
    return y


def generate_scan_pdf(scan, website) -> bytes:
    """Renders a Scan (with its optional Report) + Website into a PDF report."""
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    y = PAGE_HEIGHT - MARGIN

    c.setFont("Helvetica-Bold", 18)
    c.drawString(MARGIN, y, "ZAKSOFT AI Secure Platform")
    y -= 24
    c.setFont("Helvetica", 11)
    c.drawString(MARGIN, y, "Rapport de sécurité")
    y -= 30

    y = _write_line(c, y, f"Site analysé : {website.url}", "Helvetica-Bold", 13)
    y = _write_line(c, y, f"Date du scan : {scan.created_at.strftime('%d/%m/%Y %H:%M UTC')}")
    y -= 10

    c.setFont("Helvetica-Bold", 22)
    c.drawString(MARGIN, y, f"Score de sécurité : {scan.score}/100")
    y -= 30

    y = _write_line(c, y, f"SSL/TLS : {'Valide' if scan.ssl_valid else 'Invalide'} ({scan.ssl_protocol or 'N/A'})")
    if scan.ssl_valid:
        y = _write_line(c, y, f"Expiration du certificat : {scan.ssl_expiry_days} jours")
    y -= 10

    y = _write_line(c, y, "Vulnérabilités détectées", "Helvetica-Bold", 13)
    y -= 4
    vulns = scan.vulnerabilities or []
    if not vulns:
        y = _write_line(c, y, "Aucune vulnérabilité détectée.")
    for v in vulns:
        label = LEVEL_LABELS.get(v.get("level"), (v.get("level") or "").upper())
        y = _write_wrapped(c, y, f"[{label}] {v.get('title', '')}", "Helvetica-Bold", 10)
        y = _write_wrapped(c, y, v.get("desc", ""), "Helvetica", 10, indent="    ")
        y -= 4

    report = scan.report
    if report:
        y -= 10
        y = _write_line(c, y, "Résumé IA", "Helvetica-Bold", 13)
        y = _write_wrapped(c, y, report.ai_summary)
        y -= 10
        y = _write_line(c, y, "Dangers identifiés", "Helvetica-Bold", 13)
        y = _write_wrapped(c, y, report.ai_dangers)
        y -= 10
        y = _write_line(c, y, "Plan d'action", "Helvetica-Bold", 13)
        y = _write_wrapped(c, y, report.ai_action_plan)

    c.save()
    buffer.seek(0)
    return buffer.getvalue()


def generate_scans_summary_pdf(scans: list[dict]) -> bytes:
    """One consolidated PDF listing every scan — url, date, score, issue counts."""
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    y = PAGE_HEIGHT - MARGIN

    c.setFont("Helvetica-Bold", 18)
    c.drawString(MARGIN, y, "ZAKSOFT AI Secure Platform")
    y -= 24
    c.setFont("Helvetica", 11)
    c.drawString(MARGIN, y, f"Récapitulatif de {len(scans)} scan(s)")
    y -= 30

    if not scans:
        y = _write_line(c, y, "Aucun scan enregistré.")

    for item in scans:
        y = _write_line(c, y, item["url"], "Helvetica-Bold", 12)
        y = _write_line(
            c, y,
            f"  Date : {item['created_at'].strftime('%d/%m/%Y %H:%M UTC')}   Score : {item['score']}/100",
            "Helvetica", 10,
        )
        y = _write_line(
            c, y,
            f"  Critiques : {item['critical_count']}   Avertissements : {item['warning_count']}",
            "Helvetica", 10,
        )
        if item.get("top_issue"):
            y = _write_wrapped(c, y, f"  Problème principal : {item['top_issue']}", "Helvetica", 10)
        y -= 8

    c.save()
    buffer.seek(0)
    return buffer.getvalue()
