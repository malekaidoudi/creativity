# Guide de Déploiement - CabinetKinés

Ce guide explique comment déployer l'application CabinetKinés en production.

## Architecture de Déploiement

```
┌─────────────────────────────────────────────────────────────────┐
│                         PRODUCTION                               │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   GitHub Repository                                              │
│         │                                                        │
│         ├──────────────────┐                                     │
│         │                  │                                     │
│         ▼                  ▼                                     │
│   ┌──────────┐      ┌──────────────┐                            │
│   │  Render  │      │GitHub Actions│                            │
│   │ (Backend)│      │   (CI/CD)    │                            │
│   └────┬─────┘      └──────┬───────┘                            │
│        │                   │                                     │
│        │                   ▼                                     │
│        │            ┌──────────────┐                            │
│        │            │   Netlify    │                            │
│        │            │  (Frontend)  │                            │
│        │            └──────────────┘                            │
│        │                   │                                     │
│        ▼                   │                                     │
│   ┌──────────┐             │                                     │
│   │PostgreSQL│◄────────────┘                                     │
│   │ (Render) │      API Calls                                    │
│   └──────────┘                                                   │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Étape 1: Préparer le Repository GitHub

### 1.1 Créer le repository
```bash
# Initialiser git si pas déjà fait
git init

# Ajouter le remote
git remote add origin https://github.com/VOTRE_USERNAME/cabinet-kines.git

# Premier commit
git add .
git commit -m "Initial commit - CabinetKinés SaaS"
git push -u origin main
```

### 1.2 Configurer les secrets GitHub
Aller dans **Settings → Secrets and variables → Actions** et ajouter:

| Secret | Description |
|--------|-------------|
| `VITE_API_URL` | URL de l'API Render (ex: `https://cabinet-kines-api.onrender.com/api`) |
| `NETLIFY_AUTH_TOKEN` | Token d'accès Netlify |
| `NETLIFY_SITE_ID` | ID du site Netlify |

---

## Étape 2: Déployer le Backend sur Render

### 2.1 Option A: Déploiement automatique avec Blueprint
1. Aller sur [render.com](https://render.com) et créer un compte
2. Cliquer sur **New → Blueprint**
3. Connecter votre repository GitHub
4. Render détectera automatiquement le fichier `render.yaml`
5. Cliquer sur **Apply** pour déployer

### 2.2 Option B: Déploiement manuel
1. **Créer la base de données PostgreSQL**
   - New → PostgreSQL
   - Name: `cabinet-kines-db`
   - Region: Frankfurt (EU)
   - Plan: Free (ou Starter pour production)

2. **Créer le Web Service**
   - New → Web Service
   - Connecter le repository GitHub
   - Name: `cabinet-kines-api`
   - Root Directory: `.` (racine)
   - Runtime: Node
   - Build Command:
     ```bash
     npm install -g pnpm && pnpm install && pnpm --filter @cabinet-kines/api run prisma:generate && pnpm --filter @cabinet-kines/api run build
     ```
   - Start Command:
     ```bash
     pnpm --filter @cabinet-kines/api run prisma:migrate:deploy && node apps/api/dist/main.js
     ```

3. **Configurer les variables d'environnement**
   
   | Variable | Valeur |
   |----------|--------|
   | `NODE_ENV` | `production` |
   | `PORT` | `3000` |
   | `DATABASE_URL` | (Copier depuis PostgreSQL → Connect → Internal) |
   | `JWT_SECRET` | (Générer une clé sécurisée de 32+ caractères) |
   | `CORS_ORIGIN` | `https://votre-site.netlify.app` |

### 2.3 Vérifier le déploiement
- L'URL sera: `https://cabinet-kines-api.onrender.com`
- Tester: `https://cabinet-kines-api.onrender.com/api/health`

---

## Étape 3: Déployer le Frontend sur Netlify

### 3.1 Créer le site Netlify
1. Aller sur [netlify.com](https://netlify.com)
2. **Add new site → Import an existing project**
3. Connecter GitHub et sélectionner le repository
4. Configurer:
   - **Base directory**: `apps/web`
   - **Build command**: `cd ../.. && npm install -g pnpm && pnpm install && pnpm --filter @cabinet-kines/web run build`
   - **Publish directory**: `apps/web/dist`

### 3.2 Configurer les variables d'environnement
Dans **Site settings → Environment variables**:

| Variable | Valeur |
|----------|--------|
| `VITE_API_URL` | `https://cabinet-kines-api.onrender.com/api` |

### 3.3 Obtenir les tokens pour GitHub Actions
1. **NETLIFY_AUTH_TOKEN**: 
   - User settings → Applications → Personal access tokens → New
   
2. **NETLIFY_SITE_ID**:
   - Site settings → Site information → Site ID

### 3.4 Activer le déploiement automatique
Le workflow GitHub Actions se déclenchera automatiquement à chaque push sur `main`.

---

## Étape 4: Configuration DNS (Optionnel)

### 4.1 Domaine personnalisé
Pour utiliser un domaine comme `app.votrecabinet.tn`:

**Netlify (Frontend)**:
1. Site settings → Domain management → Add custom domain
2. Configurer les DNS chez votre registrar:
   ```
   Type: CNAME
   Name: app
   Value: votre-site.netlify.app
   ```

**Render (Backend)**:
1. Service → Settings → Custom Domains
2. Ajouter `api.votrecabinet.tn`
3. Configurer les DNS:
   ```
   Type: CNAME
   Name: api
   Value: cabinet-kines-api.onrender.com
   ```

---

## Étape 5: Utiliser Docker (Développement Local)

### 5.1 Démarrer tous les services
```bash
# Construire et démarrer
docker-compose up -d --build

# Voir les logs
docker-compose logs -f

# Arrêter
docker-compose down
```

### 5.2 Accéder à l'application
- **Frontend**: http://localhost
- **Backend API**: http://localhost:3000
- **PostgreSQL**: localhost:5433

---

## Checklist de Déploiement

### Avant le déploiement
- [ ] Toutes les variables d'environnement sont configurées
- [ ] Les secrets GitHub sont ajoutés
- [ ] Le code est poussé sur la branche `main`

### Après le déploiement
- [ ] Tester l'endpoint `/api/health` du backend
- [ ] Tester la connexion utilisateur sur le frontend
- [ ] Vérifier les logs pour les erreurs
- [ ] Configurer les alertes de monitoring

---

## Dépannage

### Le backend ne démarre pas
```bash
# Vérifier les logs sur Render
# Dashboard → Service → Logs
```

### Erreur de connexion à la base de données
- Vérifier que `DATABASE_URL` est correct
- S'assurer que la DB est dans la même région que le service

### CORS Error sur le frontend
- Vérifier que `CORS_ORIGIN` contient l'URL exacte du frontend
- Ne pas oublier le `https://`

### Le frontend ne se connecte pas à l'API
- Vérifier `VITE_API_URL` dans les variables d'environnement Netlify
- Reconstruire après modification des variables

---

## Coûts Estimés

| Service | Plan Free | Plan Starter |
|---------|-----------|--------------|
| Render Web Service | ✅ (spin down après 15min) | $7/mois |
| Render PostgreSQL | ✅ (expire après 90 jours) | $7/mois |
| Netlify | ✅ (100GB bandwidth) | $19/mois |
| **Total** | **$0/mois** | **$33/mois** |

> ⚠️ **Note**: Le plan Free de Render met le service en veille après 15 minutes d'inactivité. Le premier appel prendra ~30 secondes pour redémarrer.
