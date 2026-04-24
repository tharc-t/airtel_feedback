"""
Gestionnaire des Feedbacks Clients — Airtel Business RDC
Sauvegarde dans Google Sheets (persistence cloud) + Excel local (backup)
"""
import os
import json
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# ── Stockage en mémoire (buffer) ────────────────────────────────────────────
_feedbacks_memory = []

# ── Google Sheets (optionnel – si GOOGLE_CREDENTIALS_JSON est défini) ───────
_gsheet_client = None
_gsheet_ws = None

def _init_gsheet():
    global _gsheet_client, _gsheet_ws
    creds_json = os.environ.get("GOOGLE_CREDENTIALS_JSON", "")
    sheet_id   = os.environ.get("GOOGLE_SHEET_ID", "")
    if not creds_json or not sheet_id:
        return False
    try:
        import gspread
        from oauth2client.service_account import ServiceAccountCredentials
        scope = [
            "https://spreadsheets.google.com/feeds",
            "https://www.googleapis.com/auth/drive"
        ]
        creds_dict = json.loads(creds_json)
        creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_dict, scope)
        _gsheet_client = gspread.authorize(creds)
        sh = _gsheet_client.open_by_key(sheet_id)
        # Onglet Feedbacks
        try:
            _gsheet_ws = sh.worksheet("Feedbacks")
        except Exception:
            _gsheet_ws = sh.add_worksheet("Feedbacks", rows=2000, cols=30)
            _write_gsheet_headers(_gsheet_ws)
        logger.info("✅ Google Sheets connecté")
        return True
    except Exception as e:
        logger.warning(f"Google Sheets non disponible: {e}")
        return False

HEADERS = [
    "Date & Heure","Nom Complet","Fonction / Poste","Entreprise","Secteur",
    "Email","Téléphone","Taille Entreprise","Catégorie Produit","Produit Spécifique",
    "Opérateur Actuel","Statut Client","Besoins Décrits","Note Qualité (/5)",
    "Note Prix (/5)","Note Support (/5)","Note Fiabilité (/5)","Note Moyenne (/5)",
    "Points Positifs","Points à Améliorer","NPS Score (/10)","Profil NPS",
    "Services d'Intérêt","Budget Mensuel (USD)","Délai d'Acquisition","Commentaire Libre",
]

def _write_gsheet_headers(ws):
    try:
        ws.append_row(["REGISTRE DES FEEDBACKS CLIENTS — AIRTEL BUSINESS RDC"])
        ws.append_row(HEADERS)
    except Exception as e:
        logger.warning(f"Headers GSheet: {e}")

# Tentative init au démarrage
_gsheet_ok = _init_gsheet()


def _calc_note_moyenne(data):
    notes = [data.get(k, 0) for k in ("note_qualite","note_prix","note_support","note_fiabilite")]
    valides = [n for n in notes if isinstance(n, (int,float)) and n > 0]
    return round(sum(valides)/len(valides), 2) if valides else 0

def _calc_profil_nps(nps):
    if nps is None: return "Non renseigné"
    if nps >= 9:    return "PROMOTEUR"
    if nps >= 7:    return "PASSIF"
    return "DETRACTEUR"


def save_feedback(data: dict) -> dict:
    """Enregistre un feedback dans GSheets + mémoire"""
    try:
        note_moyenne = _calc_note_moyenne(data)
        nps = data.get("nps_score")
        if isinstance(nps, str):
            try: nps = int(nps)
            except: nps = None
        profil_nps = _calc_profil_nps(nps)
        timestamp  = datetime.now().strftime("%d/%m/%Y %H:%M")

        row = [
            timestamp,
            data.get("client_nom",""),
            data.get("client_fonction",""),
            data.get("entreprise_nom",""),
            data.get("secteur",""),
            data.get("client_email",""),
            data.get("client_tel",""),
            data.get("taille_entreprise",""),
            data.get("produit_categorie",""),
            data.get("produit_nom",""),
            data.get("operateur_actuel",""),
            data.get("statut_client",""),
            data.get("besoins",""),
            data.get("note_qualite",""),
            data.get("note_prix",""),
            data.get("note_support",""),
            data.get("note_fiabilite",""),
            note_moyenne,
            data.get("points_positifs",""),
            data.get("points_ameliorer",""),
            nps if nps is not None else "",
            profil_nps,
            data.get("interets",""),
            data.get("budget",""),
            data.get("delai",""),
            data.get("commentaire_libre",""),
        ]

        # Stocker en mémoire
        record = dict(zip(HEADERS, row))
        record["_raw"] = data
        _feedbacks_memory.append(record)
        fb_id = f"FB-{len(_feedbacks_memory):04d}"

        # Google Sheets
        if _gsheet_ok and _gsheet_ws:
            try:
                _gsheet_ws.append_row(row, value_input_option="USER_ENTERED")
            except Exception as e:
                logger.warning(f"GSheet append error: {e}")

        logger.info(f"Feedback {fb_id} enregistré: {data.get('entreprise_nom','N/A')}")
        return {"success": True, "feedback_id": fb_id, "total": len(_feedbacks_memory)}

    except Exception as e:
        logger.error(f"Erreur save_feedback: {e}")
        return {"success": False, "error": str(e)}


def get_all_feedbacks() -> list:
    return [
        {
            "date":          f.get("Date & Heure",""),
            "nom":           f.get("Nom Complet",""),
            "entreprise":    f.get("Entreprise",""),
            "secteur":       f.get("Secteur",""),
            "produit":       f.get("Produit Spécifique",""),
            "nps":           f.get("NPS Score (/10)",""),
            "profil_nps":    f.get("Profil NPS",""),
            "note_moyenne":  f.get("Note Moyenne (/5)",""),
        }
        for f in _feedbacks_memory
    ]


def get_stats() -> dict:
    feedbacks = _feedbacks_memory
    total = len(feedbacks)
    if total == 0:
        return {"total": 0, "avg_nps": None, "nps_business_score": None,
                "avg_rating": None, "promoteurs": 0, "detracteurs": 0}
    nps_scores = [f.get("NPS Score (/10)") for f in feedbacks
                  if isinstance(f.get("NPS Score (/10)"), (int,float))]
    avg_nps = round(sum(nps_scores)/len(nps_scores),1) if nps_scores else None
    notes   = [f.get("Note Moyenne (/5)") for f in feedbacks
               if isinstance(f.get("Note Moyenne (/5)"),(int,float)) and f.get("Note Moyenne (/5)",0)>0]
    avg_note = round(sum(notes)/len(notes),2) if notes else None
    promoteurs  = sum(1 for f in feedbacks if f.get("Profil NPS")=="PROMOTEUR")
    detracteurs = sum(1 for f in feedbacks if f.get("Profil NPS")=="DETRACTEUR")
    nps_score = round(((promoteurs-detracteurs)/total)*100,1)
    return {
        "total": total,
        "avg_nps": avg_nps,
        "nps_business_score": nps_score,
        "avg_rating": avg_note,
        "promoteurs": promoteurs,
        "detracteurs": detracteurs,
    }


def export_excel_bytes() -> bytes:
    """Génère un Excel en mémoire et retourne les bytes"""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    import io

    wb = Workbook()
    ws = wb.active
    ws.title = "Feedbacks Clients"

    # Titre
    ws.merge_cells(f"A1:{get_column_letter(len(HEADERS))}1")
    tc = ws["A1"]
    tc.value = "REGISTRE DES FEEDBACKS CLIENTS — AIRTEL BUSINESS RDC"
    tc.font = Font(name="Calibri", size=13, bold=True, color="FFFFFF")
    tc.fill = PatternFill(start_color="ED1C24", end_color="ED1C24", fill_type="solid")
    tc.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 36

    # Headers
    COLOR_GROUPS = [
        (range(1,9),   "1B2A4A"),   # Identité
        (range(9,14),  "C0392B"),   # Produit
        (range(14,21), "2C7A1E"),   # Notes
        (range(21,23), "8E44AD"),   # NPS
        (range(23,26), "1A618E"),   # Intérêts
        (range(26,27), "6D5E0F"),   # Commentaire
    ]
    color_map = {}
    for rng, col in COLOR_GROUPS:
        for c in rng: color_map[c] = col

    for i, h in enumerate(HEADERS, 1):
        cell = ws.cell(row=2, column=i, value=h)
        cell.font = Font(name="Calibri", size=9, bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color=color_map.get(i,"2C3E50"),
                                end_color=color_map.get(i,"2C3E50"), fill_type="solid")
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(i)].width = 20
        ws.row_dimensions[2].height = 42

    # Data rows
    for ri, f in enumerate(_feedbacks_memory, 3):
        bg = "FFF5F5" if ri % 2 == 0 else "FFFFFF"
        for ci, h in enumerate(HEADERS, 1):
            val = f.get(h, "")
            cell = ws.cell(row=ri, column=ci, value=val)
            cell.font = Font(name="Calibri", size=9)
            cell.alignment = Alignment(vertical="center", wrap_text=True)
            cell.fill = PatternFill(start_color=bg, end_color=bg, fill_type="solid")
            cell.border = Border(
                left=Side(border_style="thin", color="DDDDDD"),
                right=Side(border_style="thin", color="DDDDDD"),
                top=Side(border_style="thin", color="DDDDDD"),
                bottom=Side(border_style="thin", color="DDDDDD"),
            )
        ws.row_dimensions[ri].height = 26

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.read()
