"""
Application Flask — Formulaire Feedback Client Airtel Business RDC
Déployable sur Render / Railway / Fly.io (gratuit)
🔒 VERSION SÉCURISÉE — Protégée contre les attaques courantes
"""
import os
import io
import logging
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, jsonify, request, send_file
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from bleach import clean
from email_validator import validate_email, EmailNotValidError
import feedback_handler as fh

# ════════════════════════════════════════════════════════════════════════════
# CONFIGURATION SÉCURITÉ
# ════════════════════════════════════════════════════════════════════════════

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024  # Max 2MB par requête
app.config['JSON_SORT_KEYS'] = False

# ── Rate Limiter ───────────────────────────────────────────────────────────
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"],
    storage_uri="memory://"
)

# ── CORS Limité au domaine ────────────────────────────────────────────────
ALLOWED_ORIGINS = [
    "https://airtel-feedback-1.onrender.com",
    "http://localhost:5000",  # Para développement local
    "http://localhost:3000",
]

CORS(app, 
     origins=ALLOWED_ORIGINS,
     methods=["GET", "POST", "OPTIONS"],
     allow_headers=["Content-Type"],
     max_age=3600,
     supports_credentials=True
)

# ── Clé secrète admin (TOUJOURS via variables d'environnement) ──────────────
ADMIN_KEY = os.environ.get("ADMIN_KEY")
if not ADMIN_KEY:
    logger.warning("⚠️  ADMIN_KEY non définie! Utiliser une clé forte en production!")
    ADMIN_KEY = "airtel2025admin"  # Fallback développement uniquement


# ════════════════════════════════════════════════════════════════════════════
# FONCTIONS DE SÉCURITÉ
# ════════════════════════════════════════════════════════════════════════════

def require_admin_key(f):
    """Décorateur pour protéger les routes admin"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        key = request.args.get("key", "")
        ip = get_remote_address()
        
        if not key or key != ADMIN_KEY:
            logger.warning(f"🔴 Tentative accès admin échouée depuis {ip}")
            return render_template("unauthorized.html"), 403
        
        logger.info(f"✅ Accès admin autorisé depuis {ip}")
        return f(*args, **kwargs)
    return decorated_function

def sanitize_input(text, max_length=500):
    """Nettoie les inputs contre XSS et injections"""
    if not text:
        return ""
    # Limiter la taille
    text = str(text)[:max_length]
    # Supprimer les balises HTML dangereuses
    return clean(text, tags=[], strip=True)

def validate_email_address(email):
    """Valide une adresse email"""
    try:
        validate_email(email, check_deliverability=False)
        return True
    except EmailNotValidError:
        return False

def validate_feedback_data(data):
    """Validation stricte des données du formulaire"""
    errors = []
    
    # Champs requis
    required_fields = ["client_nom", "client_email", "entreprise_nom"]
    for field in required_fields:
        if not data.get(field, "").strip():
            errors.append(f"Champ requis manquant: {field}")
    
    # Validation email
    email = data.get("client_email", "").strip()
    if email and not validate_email_address(email):
        errors.append("Email invalide")
    
    # Validation NPS (doit être entre 0 et 10)
    if "nps_score" in data:
        try:
            nps = int(data.get("nps_score", 0))
            if not (0 <= nps <= 10):
                errors.append("NPS doit être entre 0 et 10")
        except ValueError:
            errors.append("NPS invalide")
    
    # Validation notes (doit être entre 0 et 5)
    note_fields = ["note_qualite", "note_prix", "note_support", "note_fiabilite"]
    for field in note_fields:
        if field in data:
            try:
                note = int(data.get(field, 0))
                if not (0 <= note <= 5):
                    errors.append(f"{field} doit être entre 0 et 5")
            except ValueError:
                errors.append(f"{field} invalide")
    
    return errors

def sanitize_feedback_data(data):
    """Nettoie les données du feedback"""
    sanitized = {}
    text_fields = [
        "client_nom", "client_fonction", "entreprise_nom", "secteur",
        "client_email", "client_tel", "taille_entreprise", "produit_categorie",
        "produit_nom", "operateur_actuel", "statut_client", "besoins",
        "points_positifs", "points_ameliorer", "interets", "budget", "delai",
        "commentaire_libre"
    ]
    
    for field in text_fields:
        if field in data:
            sanitized[field] = sanitize_input(data[field], 
                                            max_length=2000 if field == "commentaire_libre" else 500)
    
    # Copier les champs numériques sans modification
    for field in ["nps_score", "note_qualite", "note_prix", "note_support", "note_fiabilite"]:
        if field in data:
            sanitized[field] = data[field]
    
    return sanitized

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
@limiter.limit("10 per minute")
@require_admin_key
def dashboard_page():
    """Dashboard admin des feedbacks (Sécurisé)"""
    return render_template("dashboard.html")


# ════════════════════════════════════════════════════════════════════════════
# API FEEDBACK
# ════════════════════════════════════════════════════════════════════════════

@app.route("/api/feedback", methods=["POST", "OPTIONS"])
@limiter.limit("5 per minute")
def api_submit_feedback():
    """Enregistre un feedback client (Sécurisé)"""
    try:
        # Vérifier le Content-Type
        if not request.is_json:
            logger.warning(f"🔴 Content-Type invalide depuis {get_remote_address()}")
            return jsonify({"error": "Content-Type doit être application/json"}), 400
        
        data = request.get_json(force=False, silent=False)
        if not data or not isinstance(data, dict):
            logger.warning(f"🔴 Données JSON invalides depuis {get_remote_address()}")
            return jsonify({"error": "Données manquantes ou invalides"}), 400
        
        # Validation stricte
        validation_errors = validate_feedback_data(data)
        if validation_errors:
            logger.warning(f"🔴 Validation échouée: {validation_errors}")
            return jsonify({"error": "Validation échouée", "details": validation_errors}), 422
        
        # Sanitization des données
        sanitized_data = sanitize_feedback_data(data)
        
        # Enregistrer le feedback
        result = fh.save_feedback(sanitized_data)
        if result.get("success"):
            logger.info(f"✅ Feedback enregistré: {sanitized_data.get('entreprise_nom', 'N/A')}")
            return jsonify({
                "message": "Feedback enregistré avec succès. Merci!",
                "feedback_id": result.get("feedback_id"),
                "total": result.get("total"),
            }), 201
        
        logger.error(f"❌ Erreur savebackend: {result.get('error')}")
        return jsonify({"error": "Erreur lors de l'enregistrement"}), 500

    except ValueError as e:
        logger.error(f"❌ JSON invalide: {e}")
        return jsonify({"error": "Format JSON invalide"}), 400
    except Exception as e:
        logger.error(f"❌ Erreur POST /api/feedback: {e}")
        return jsonify({"error": "Erreur serveur. Veuillez réessayer."}), 500


@app.route("/api/feedback/list")
@limiter.limit("20 per minute")
@require_admin_key
def api_feedback_list():
    """Liste des feedbacks (admin sécurisé)"""
    feedbacks = fh.get_all_feedbacks()
    logger.info(f"✅ Liste feedbacks accédée: {len(feedbacks)} enregistrements")
    return jsonify({"feedbacks": feedbacks, "total": len(feedbacks)})


@app.route("/api/feedback/stats")
@limiter.limit("20 per minute")
@require_admin_key
def api_feedback_stats():
    """Statistiques agrégées (admin sécurisé)"""
    stats = fh.get_stats()
    logger.info("✅ Stats accédées par admin")
    return jsonify(stats)


@app.route("/api/feedback/download")
@limiter.limit("5 per minute")
@require_admin_key
def api_feedback_download():
    """Télécharge le classeur Excel des feedbacks (sécurisé)"""
    try:
        excel_bytes = fh.export_excel_bytes()
        logger.info("✅ Téléchargement Excel par admin")
        return send_file(
            io.BytesIO(excel_bytes),
            as_attachment=True,
            download_name="Feedbacks_Clients_Airtel.xlsx",
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    except Exception as e:
        logger.error(f"❌ Erreur téléchargement Excel: {e}")
        return jsonify({"error": "Erreur lors du téléchargement"}), 500


@app.route("/health")
def health():
    return jsonify({"status": "ok", "app": "Airtel Feedback", "feedbacks": len(fh._feedbacks_memory)})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
