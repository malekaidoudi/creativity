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

> **Chemin**: Repository → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**

#### Secrets requis:

| Secret | Description | Comment l'obtenir |
|--------|-------------|-------------------|
| `VITE_API_URL` | URL de l'API Render | `https://cabinet-kines-api.onrender.com/api` (après déploiement Render) |
| `VERCEL_TOKEN` | Token d'accès Vercel | Vercel → Settings → Tokens → Create |
| `VERCEL_ORG_ID` | ID de votre équipe/compte | Voir fichier `.vercel/project.json` après `vercel link` |
| `VERCEL_PROJECT_ID` | ID du projet | Voir fichier `.vercel/project.json` après `vercel link` |

#### Comment obtenir les IDs Vercel:

```bash
# 1. Installer Vercel CLI
npm install -g vercel

# 2. Se connecter
vercel login

# 3. Lier le projet (depuis apps/web)
cd apps/web
vercel link
cabinet
# 4. Les IDs sont dans .vercel/project.json
cat .vercel/project.json
# {"orgId": "team_xxx", "projectId": "prj_xxx"}
```

#### Créer le VERCEL_TOKEN:
1. Aller sur [vercel.com/account/tokens](https://vercel.com/account/tokens)
2. Cliquer **Create Token**
3. Nom: `github-actions`
4. Scope: Full Account
5. Copier le token et l'ajouter comme secret GitHub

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
- Tester: `https://cabinet-kines-api.onrender.com/v1/health`

---

## Étape 3: Déployer le Frontend sur Vercel

### 3.1 Méthode A: Via le Dashboard Vercel (Recommandée)

1. Aller sur [vercel.com](https://vercel.com) et créer un compte
2. **Add New → Project**
3. Importer le repository GitHub `cabinet-kines`
4. Configurer:
   - **Framework Preset**: Vite
   - **Root Directory**: `apps/web`
   - **Build Command**: `cd ../.. && npm install -g pnpm && pnpm install && pnpm --filter @cabinet-kines/web run build`
   - **Output Directory**: `dist`

### 3.2 Configurer les variables d'environnement

Dans **Project Settings → Environment Variables**:

| Variable | Valeur | Environment |
|----------|--------|-------------|
| `VITE_API_URL` | `https://cabinet-kines-api.onrender.com/api` | Production |

### 3.3 Méthode B: Via CLI (pour obtenir les IDs)

```bash
# Depuis le dossier apps/web
cd apps/web

# Installer et connecter
npm install -g vercel
vercel login

# Lier au projet existant ou créer
vercel link

# Déployer manuellement (test)
vercel --prod
```

### 3.4 Activer le déploiement automatique

Le workflow GitHub Actions se déclenchera automatiquement à chaque push sur `main`.

**URL finale**: `https://cabinet-kines.vercel.app` (ou domaine personnalisé)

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
NOTES: 
- Le backend est sur render compte "crechemimaelghalia@gmail.com"
- Le frontend est sur Vercel compte lier a github "malekaidoudi@gmail.com"
---

## Coûts Estimés

| Service | Plan Free | Plan Starter |
|---------|-----------|--------------|
| Render Web Service | ✅ (spin down après 15min) | $7/mois |
| Render PostgreSQL | ✅ (expire après 90 jours) | $7/mois |
| Netlify | ✅ (100GB bandwidth) | $19/mois |
| **Total** | **$0/mois** | **$33/mois** |

> ⚠️ **Note**: Le plan Free de Render met le service en veille après 15 minutes d'inactivité. Le premier appel prendra ~30 secondes pour redémarrer.
