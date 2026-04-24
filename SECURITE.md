# 🔒 GUIDE DE SÉCURITÉ — Airtel Feedback

## ════════════════════════════════════════════════════════════════════════════
## MODIFICATIONS APPLIQUÉES
## ════════════════════════════════════════════════════════════════════════════

### ✅ 1. CORS Limité aux Domaines Autorisés
- **Avant**: Ouvert à tous les domaines (`CORS(app)`)
- **Après**: Accepte uniquement `airtel-feedback-1.onrender.com`
- **Protection**: Empêche les requêtes cross-origin malveillantes

### ✅ 2. Rate Limiting Avancé
- **POST /api/feedback**: Max **5 requêtes/minute** par IP
- **GET routes**: Max **20 requêtes/minute**
- **Health check**: Max **60 requêtes/minute**
- **Protection**: Contre les attaques par force brute et DDoS

### ✅ 3. Validation Stricte des Données
Tous les champs sont validés:
- ✓ Emails: Validation RFC complète
- ✓ NPS: Doit être 0-10
- ✓ Notes: Doit être 0-5
- ✓ Champs requis: Obligatoires
- **Protection**: Injections SQL, XSS, données malformées

### ✅ 4. Sanitization Contre XSS
- Toutes les données texte sont nettoyées
- Les balises HTML sont supprimées
- Max 500 caractères (2000 pour commentaires)
- **Protection**: Injections JavaScript/HTML

### ✅ 5. Logs de Sécurité Complets
Chaque action est enregistrée:
```
✅ Feedback enregistré
✅ Accès admin autorisé
🔴 Tentative accès admin échouée
🔴 Validation échouée
❌ Erreur serveur
```
**Protection**: Audit trail pour détecter les attaques

### ✅ 6. Headers de Sécurité HTTP
Ajoutés: `X-Frame-Options`, `X-XSS-Protection`, `Content-Security-Policy`, `HSTS`
- **Protection**: Clickjacking, XSS réfléchi, man-in-the-middle

### ✅ 7. Limitation de Taille des Requêtes
- Max **2MB** par requête
- **Protection**: Attaques par déni de service (DoS)

### ✅ 8. Authentification Sécurisée Admin
- Clé admin **en variables d'environnement** uniquement
- Hors du code GitHub
- Requête "GET" sécurisée via décorateur
- Timeout sur les accès

---

## ════════════════════════════════════════════════════════════════════════════
## CONFIGURATION POUR RENDER
## ════════════════════════════════════════════════════════════════════════════

### Étape 1 — Générer une Clé Admin Forte

Allez sur: https://www.random.org/strings/?num=1&len=32&digits=on&upperalpha=on&loweralpha=on&unique=on&format=html&rnd=new

Exemple de clé forte:
```
aT4kL9mP2xQ7bN5rS8vW3jU6dH1fG0y
```

### Étape 2 — Ajouter dans Render

1. Allez sur https://render.com → Dashboard
2. Cliquez sur votre app `airtel-feedback-1`
3. Onglet **"Environment"**
4. Ajoutez ces variables:

| Clé | Valeur |
|-----|--------|
| `ADMIN_KEY` | `aT4kL9mP2xQ7bN5rS8vW3jU6dH1fG0y` |
| `FLASK_ENV` | `production` |

5. Cliquez **"Save"** → Redéploiement automatique

### Étape 3 — Tester

```bash
# Accès dashboard
https://airtel-feedback-1.onrender.com/dashboard?key=aT4kL9mP2xQ7bN5rS8vW3jU6dH1fG0y

# Télécharger Excel
https://airtel-feedback-1.onrender.com/api/feedback/download?key=aT4kL9mP2xQ7bN5rS8vW3jU6dH1fG0y

# Stats JSON
https://airtel-feedback-1.onrender.com/api/feedback/stats?key=aT4kL9mP2xQ7bN5rS8vW3jU6dH1fG0y
```

---

## ════════════════════════════════════════════════════════════════════════════
## AUTRES RECOMMANDATIONS DE SÉCURITÉ
## ════════════════════════════════════════════════════════════════════════════

### 🔐 1. Google Sheets pour Persistence (Recommandé)
Les données en mémoire sont perdues si l'app redémarre. Utilisez Google Sheets:

1. https://console.cloud.google.com → Créer un projet
2. Activez "Google Sheets API"
3. Service Account → Téléchargez le JSON
4. Créez un Google Sheet et partagez-le
5. Dans Render → Variables:
   - `GOOGLE_SHEET_ID` = [ID du sheet]
   - `GOOGLE_CREDENTIALS_JSON` = [Contenu JSON]

### 🔐 2. UptimeRobot pour Garder l'App Active
Configurez: https://uptimerobot.com

Pour ne pas que l'app s'endorme après 15 minutes:
- URL: `https://airtel-feedback-1.onrender.com/health`
- Interval: 5 minutes
- ✅ Votre app restera active 24/7

### 🔐 3. Rotation des Clés Admin
Changez `ADMIN_KEY` tous les 3 mois:
1. Générez une nouvelle clé (voir Étape 1 ci-dessus)
2. Mettez à jour dans Render → Environment
3. Attendez le redéploiement
4. Testez avec la nouvelle clé

### 🔐 4. Monitoring des Logs
Dans Render → Logs:
- Cherchez les patterns suspects: `🔴`, `❌`
- Vérifiez les accès admin: `✅ Accès admin autorisé`
- Alertes sur les tentatives échouées

### 🔐 5. Backup des Données
Si vous utilisez Google Sheets:
- Téléchargez le sheet mensuellement
- Stockez en sécurité (DriveDropBox/OneDrive)
- Plus de perte de données même si Render crash!

---

## ════════════════════════════════════════════════════════════════════════════
## TESTS DE SÉCURITÉ
## ════════════════════════════════════════════════════════════════════════════

### Tester Rate Limiting
```bash
# Envoyez 10 requêtes rapides — la 6ème échouera
for i in {1..10}; do curl -X POST https://airtel-feedback-1.onrender.com/api/feedback \
  -H "Content-Type: application/json" \
  -d '{"client_nom":"Test","client_email":"test@test.com","entreprise_nom":"Test"}'; done
```

### Tester Validation
```bash
# Email invalide — échouera
curl -X POST https://airtel-feedback-1.onrender.com/api/feedback \
  -H "Content-Type: application/json" \
  -d '{"client_nom":"Test","client_email":"invalid","entreprise_nom":"Test"}'
```

### Tester Sanitization
```bash
# Balises HTML supprimées
curl -X POST https://airtel-feedback-1.onrender.com/api/feedback \
  -H "Content-Type: application/json" \
  -d '{"client_nom":"<script>alert(1)</script>Test","client_email":"test@test.com","entreprise_nom":"Test"}'
```

### Tester Route Admin Protégée
```bash
# Sans clé — Échouera (403)
curl https://airtel-feedback-1.onrender.com/api/feedback/list

# Avec clé incorrecte — Échouera (403)
curl "https://airtel-feedback-1.onrender.com/api/feedback/list?key=wrongkey"

# Avec bonne clé — Succès (200)
curl "https://airtel-feedback-1.onrender.com/api/feedback/list?key=aT4kL9mP2xQ7bN5rS8vW3jU6dH1fG0y"
```

---

## ════════════════════════════════════════════════════════════════════════════
## RÉSUMÉ DES DÉPENDANCES AJOUTÉES
## ════════════════════════════════════════════════════════════════════════════

```
flask-limiter==3.5.0          # Rate limiting
bleach==6.1.0                 # Sanitization XSS
email-validator==2.1.0        # Validation emails robuste
python-dotenv==1.0.0          # Gestion variables .env
```

---

## 🚀 CHECKUP FINAL POUR DEPLOYMENT

- [ ] Nouvelle clé admin générée et configurée dans Render
- [ ] `FLASK_ENV=production` dans Render
- [ ] UptimeRobot configuré pour `/health`
- [ ] Logs Render vérifiés (zéro `🔴`)
- [ ] Test d'accès dashboard avec nouvelle clé
- [ ] Test rate limiting (5+ requêtes rapides)
- [ ] Test sanitization (caractères spéciaux)

---

Votre app est maintenant **fortement sécurisée** ! 🔐✅
