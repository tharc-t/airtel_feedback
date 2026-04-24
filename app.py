"""
Application Flask — Formulaire Feedback Client Airtel Business RDC
Déployable sur Render / Railway / Fly.io (gratuit)
"""
import os
import io
import logging
from flask import Flask, render_template, jsonify, request, send_file
from flask_cors import CORS
import feedback_handler as fh

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# ── Clé secrète admin (à définir dans les variables d'environnement) ──────────
ADMIN_KEY = os.environ.get("ADMIN_KEY", "airtel2025admin")


# ════════════════════════════════════════════════════════════════════════════
# PAGES
# ════════════════════════════════════════════════════════════════════════════

@app.route("/")
def index():
    """Page d'accueil — redirige vers le formulaire"""
    return render_template("feedback.html")


@app.route("/feedback")
def feedback_page():
    return render_template("feedback.html")


@app.route("/dashboard")
def dashboard_page():
    """Dashboard admin des feedbacks"""
    key = request.args.get("key", "")
    if key != ADMIN_KEY:
        return render_template("unauthorized.html"), 403
    return render_template("dashboard.html")


# ════════════════════════════════════════════════════════════════════════════
# API FEEDBACK
# ════════════════════════════════════════════════════════════════════════════

@app.route("/api/feedback", methods=["POST"])
def api_submit_feedback():
    """Enregistre un feedback client"""
    try:
        data = request.get_json(force=True)
        if not data:
            return jsonify({"error": "Données manquantes"}), 400

        required = ["client_nom", "client_email", "entreprise_nom"]
        for field in required:
            if not data.get(field, "").strip():
                return jsonify({"error": f"Champ requis manquant: {field}"}), 400

        result = fh.save_feedback(data)
        if result.get("success"):
            return jsonify({
                "message": "Feedback enregistré avec succès. Merci!",
                "feedback_id": result.get("feedback_id"),
                "total": result.get("total"),
            })
        return jsonify({"error": result.get("error", "Erreur inconnue")}), 500

    except Exception as e:
        logger.error(f"POST /api/feedback: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/feedback/list")
def api_feedback_list():
    """Liste des feedbacks (admin)"""
    key = request.args.get("key", "")
    if key != ADMIN_KEY:
        return jsonify({"error": "Non autorisé"}), 403
    feedbacks = fh.get_all_feedbacks()
    return jsonify({"feedbacks": feedbacks, "total": len(feedbacks)})


@app.route("/api/feedback/stats")
def api_feedback_stats():
    """Statistiques agrégées (admin)"""
    key = request.args.get("key", "")
    if key != ADMIN_KEY:
        return jsonify({"error": "Non autorisé"}), 403
    return jsonify(fh.get_stats())


@app.route("/api/feedback/download")
def api_feedback_download():
    """Télécharge le classeur Excel des feedbacks"""
    key = request.args.get("key", "")
    if key != ADMIN_KEY:
        return jsonify({"error": "Non autorisé"}), 403
    try:
        excel_bytes = fh.export_excel_bytes()
        return send_file(
            io.BytesIO(excel_bytes),
            as_attachment=True,
            download_name="Feedbacks_Clients_Airtel.xlsx",
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/health")
def health():
    return jsonify({"status": "ok", "app": "Airtel Feedback", "feedbacks": len(fh._feedbacks_memory)})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
