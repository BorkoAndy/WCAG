from bs4 import BeautifulSoup
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from playwright.sync_api import sync_playwright
from axe_playwright_python.sync_playwright import Axe
from pathlib import Path

def perform_audit(url: str):
    axe = Axe()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url, wait_until="networkidle")
        html_content = page.content()
        results = axe.run(page)
        browser.close()
    return results.response, html_content

def auto_fix_html(html_content: str):
    soup = BeautifulSoup(html_content, 'html.parser')
    fixes_applied = []
    
    if not soup.html.get('lang'):
        soup.html['lang'] = 'en'
        fixes_applied.append("Added lang='en' to <html> tag.")
    
    for img in soup.find_all('img', alt=False):
        img['alt'] = "Descriptive alt text (auto-added; replace with meaningful description)"
        fixes_applied.append(f"Added placeholder alt text to image: {img.get('src', 'unknown')}")
    
    return str(soup), fixes_applied

def generate_pdf_report(url: str, axe_results: dict, fixes_applied: list[str], output_path: str):
    doc = SimpleDocTemplate(output_path, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []
    
    story.append(Paragraph("<b>Accessibility Audit Report</b>", styles['Title']))
    story.append(Spacer(1, 12))
    story.append(Paragraph(f"URL: {url}", styles['Normal']))
    story.append(Spacer(1, 12))
    
    violations = axe_results.get('violations', [])
    passes = axe_results.get('passes', [])
    story.append(Paragraph("<b>Summary</b>", styles['Heading2']))
    story.append(Paragraph(f"Violations: {len(violations)}", styles['Normal']))
    story.append(Paragraph(f"Passes: {len(passes)}", styles['Normal']))
    story.append(Spacer(1, 12))
    
    if fixes_applied:
        story.append(Paragraph("<b>Automatic Fixes Applied</b>", styles['Heading2']))
        for fix in fixes_applied:
            story.append(Paragraph(f"• {fix}", styles['Normal']))
        story.append(Spacer(1, 12))
    
    if violations:
        story.append(Paragraph("<b>Violations</b>", styles['Heading2']))
        data = [["ID", "Impact", "Description", "Nodes"]]
        for v in violations:
            data.append([v['id'], v['impact'], v['description'], str(len(v['nodes']))])
        table = Table(data)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))
        story.append(table)
    else:
        story.append(Paragraph("No violations! 🎉", styles['Normal']))
    
    doc.build(story)