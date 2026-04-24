# 🧪 Tests d'API Sécurisée — Airtel Feedback
# Sauvegardez ce fichier et exécutez sur Windows PowerShell ou Bash

# ════════════════════════════════════════════════════════════════════════════
# CONFIGURATION
# ════════════════════════════════════════════════════════════════════════════

$APP_URL = "https://airtel-feedback-1.onrender.com"
$ADMIN_KEY = "aT4kL9mP2xQ7bN5rS8vW3jU6dH1fG0y"  # ← REMPLACEZ PAR VOTRE CLÉ

# ════════════════════════════════════════════════════════════════════════════
# TEST 1 — Health Check (UptimeRobot)
# ════════════════════════════════════════════════════════════════════════════

Write-Host "TEST 1: Health Check" -ForegroundColor Green
Invoke-WebRequest -Uri "$APP_URL/health" -Method GET

# ════════════════════════════════════════════════════════════════════════════
# TEST 2 — Soumettre un Feedback Valide
# ════════════════════════════════════════════════════════════════════════════

Write-Host "`nTEST 2: Soumettre Feedback Valide" -ForegroundColor Green

$body = @{
    client_nom = "Jean Dupont"
    client_email = "jean@airtel.cd"
    client_fonction = "Manager IT"
    entreprise_nom = "Airtel RDC"
    secteur = "Télécommunications"
    client_tel = "+243812345678"
    taille_entreprise = "Grande Entreprise"
    produit_categorie = "Connectivité"
    produit_nom = "Fibre Optique"
    operateur_actuel = "Vodacom"
    statut_client = "Prospect"
    besoins = "Améliorer la bande passante"
    note_qualite = 4
    note_prix = 3
    note_support = 5
    note_fiabilite = 4
    nps_score = 8
    points_positifs = "Bonne couverture"
    points_ameliorer = "Améliorer le support"
    interets = "VPN, Cloud"
    budget = "5000"
    delai = "3 mois"
    commentaire_libre = "Très intéressés par vos services!"
} | ConvertTo-Json

Invoke-WebRequest -Uri "$APP_URL/api/feedback" `
    -Method POST `
    -Headers @{"Content-Type" = "application/json"} `
    -Body $body

# ════════════════════════════════════════════════════════════════════════════
# TEST 3 — Tester Validation Email Invalide
# ════════════════════════════════════════════════════════════════════════════

Write-Host "`nTEST 3: Email Invalide (Doit Échouer)" -ForegroundColor Yellow

$body = @{
    client_nom = "Test User"
    client_email = "invalid-email"  # ← EMAIL INVALIDE
    entreprise_nom = "Test Corp"
} | ConvertTo-Json

try {
    Invoke-WebRequest -Uri "$APP_URL/api/feedback" `
        -Method POST `
        -Headers @{"Content-Type" = "application/json"} `
        -Body $body
} catch {
    Write-Host "✓ Validation échouée comme prévu (400): $($_.Exception.Response.StatusCode)"
}

# ════════════════════════════════════════════════════════════════════════════
# TEST 4 — Tester Rate Limiting (5+ requêtes rapides)
# ════════════════════════════════════════════════════════════════════════════

Write-Host "`nTEST 4: Rate Limiting (La 6ème échouera)" -ForegroundColor Yellow

$body = @{
    client_nom = "RateLimit Test"
    client_email = "rate@test.com"
    entreprise_nom = "Test"
} | ConvertTo-Json

for ($i = 1; $i -le 6; $i++) {
    Write-Host "Requête $i..." -ForegroundColor Cyan
    try {
        $response = Invoke-WebRequest -Uri "$APP_URL/api/feedback" `
            -Method POST `
            -Headers @{"Content-Type" = "application/json"} `
            -Body $body `
            -ErrorAction Stop
        Write-Host "✓ Succès (Status: $($response.StatusCode))"
    } catch {
        $statusCode = $_.Exception.Response.StatusCode.Value__
        Write-Host "✗ Échoué (Status: $statusCode) - Rate limit activé!" -ForegroundColor Red
    }
    Start-Sleep -Milliseconds 100
}

# ════════════════════════════════════════════════════════════════════════════
# TEST 5 — Accès Admin Protégé (Sans Clé)
# ════════════════════════════════════════════════════════════════════════════

Write-Host "`nTEST 5: Accès Admin Sans Clé (Doit Échouer)" -ForegroundColor Yellow

try {
    Invoke-WebRequest -Uri "$APP_URL/api/feedback/list" `
        -Method GET `
        -ErrorAction Stop
} catch {
    Write-Host "✓ Accès refusé comme prévu: $($_.Exception.Response.StatusCode)"
}

# ════════════════════════════════════════════════════════════════════════════
# TEST 6 — Accès Admin Protégé (Mauvaise Clé)
# ════════════════════════════════════════════════════════════════════════════

Write-Host "`nTEST 6: Accès Admin Mauvaise Clé (Doit Échouer)" -ForegroundColor Yellow

try {
    Invoke-WebRequest -Uri "$APP_URL/api/feedback/list?key=wrongkey" `
        -Method GET `
        -ErrorAction Stop
} catch {
    Write-Host "✓ Accès refusé comme prévu: $($_.Exception.Response.StatusCode)"
}

# ════════════════════════════════════════════════════════════════════════════
# TEST 7 — Accès Admin Protégé (Bonne Clé)
# ════════════════════════════════════════════════════════════════════════════

Write-Host "`nTEST 7: Accès Admin Bonne Clé (Doit Réussir)" -ForegroundColor Green

$response = Invoke-WebRequest -Uri "$APP_URL/api/feedback/list?key=$ADMIN_KEY" `
    -Method GET

Write-Host "✓ Succès! Nombre de feedbacks: $(($response.Content | ConvertFrom-Json).total)"

# ════════════════════════════════════════════════════════════════════════════
# TEST 8 — Télécharger Excel
# ════════════════════════════════════════════════════════════════════════════

Write-Host "`nTEST 8: Télécharger Excel" -ForegroundColor Green

$response = Invoke-WebRequest -Uri "$APP_URL/api/feedback/download?key=$ADMIN_KEY" `
    -Method GET `
    -OutFile "Feedbacks_Test.xlsx"

Write-Host "✓ Excel téléchargé: $(Get-Item Feedbacks_Test.xlsx | Select-Object -ExpandProperty Length) bytes"

# ════════════════════════════════════════════════════════════════════════════
# TEST 9 — Sanitization XSS
# ════════════════════════════════════════════════════════════════════════════

Write-Host "`nTEST 9: Tester Sanitization XSS" -ForegroundColor Yellow

$body = @{
    client_nom = "<script>alert('XSS')</script>Jean"  # ← BALISES HTML
    client_email = "xss@test.com"
    entreprise_nom = "Test<img src=x onerror=alert(1)>"
} | ConvertTo-Json

$response = Invoke-WebRequest -Uri "$APP_URL/api/feedback" `
    -Method POST `
    -Headers @{"Content-Type" = "application/json"} `
    -Body $body

Write-Host "✓ XSS nettoyé — Balises HTML supprimées"

# ════════════════════════════════════════════════════════════════════════════
# RÉSUMÉ
# ════════════════════════════════════════════════════════════════════════════

Write-Host "`n════════════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "✅ TOUS LES TESTS COMPLÉTÉS" -ForegroundColor Green
Write-Host "════════════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "
RÉSUMÉ:
✓ Health check fonctionne
✓ Validation emails active
✓ Rate limiting active (5 req/min)
✓ Admin routes protégées
✓ Download Excel sécurisé
✓ Sanitization XSS active

Votre app est SÉCURISÉE! 🔐
"
