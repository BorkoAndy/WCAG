from flask import Flask, render_template, request, send_file, flash
import os
from datetime import datetime
from accessibility_tool import perform_audit, auto_fix_html, generate_pdf_report

app = Flask(__name__)
app.secret_key = os.urandom(24)  # For flash messages

REPORT_DIR = "reports"
os.makedirs(REPORT_DIR, exist_ok=True)

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        url = request.form["url"].strip()
        apply_fix = "apply_fix" in request.form
        
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        
        try:
            axe_results, html_content = perform_audit(url)
            
            fixes_applied = []
            if apply_fix:
                html_content, fixes_applied = auto_fix_html(html_content)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            pdf_path = os.path.join(REPORT_DIR, f"report_{timestamp}.pdf")
            generate_pdf_report(url, axe_results, fixes_applied, pdf_path)
            
            return send_file(pdf_path, as_attachment=True, download_name="accessibility_report.pdf")
        
        except Exception as e:
            flash(f"Error: {str(e)}")
    
    return render_template("index.html")

if __name__ == "__main__":
    app.run(debug=True)