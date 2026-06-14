# CabinetKinés 🏥

[![Deploy Frontend](https://github.com/malekaidoudi/cabinet-kines/actions/workflows/deploy-frontend.yml/badge.svg)](https://github.com/malekaidoudi/cabinet-kines/actions/workflows/deploy-frontend.yml)

Application SaaS multi-tenant pour la gestion des cabinets de kinésithérapie en Tunisie. Gestion des patients (DPI), planification des rendez-vous, facturation conforme CNAM.

## ✨ Fonctionnalités

- **Gestion des Patients** - Dossiers médicaux électroniques (DPI), anamnèse, évaluations
- **Agenda Interactif** - Vue semaine, drag-and-drop, rendez-vous récurrents
- **Facturation** - Paiements (Espèces, Chèque, CNAM), tableau de bord financier
- **Notes d'Évolution** - Suivi des séances avec échelle de douleur
- **Multi-utilisateurs** - Praticiens et secrétaires avec contrôle d'accès (RBAC)
- **Thème Sombre/Clair** - Interface moderne avec support thème système
- **100% Français** - Localisation complète avec format Dinar Tunisien (DT)

## 🏗️ Architecture

```
cabinet-kines/
├── apps/
│   ├── api/                    # Backend NestJS + Prisma
│   │   ├── src/
│   │   │   ├── auth/           # Authentification JWT
│   │   │   ├── patients/       # Module patients
│   │   │   ├── appointments/   # Module rendez-vous
│   │   │   ├── payments/       # Module paiements
│   │   │   ├── evolutions/     # Module notes d'évolution
│   │   │   └── cabinets/       # Module paramètres cabinet
│   │   └── prisma/             # Schéma et migrations
│   │
│   └── web/                    # Frontend React + Vite + TypeScript
│       └── src/
│           ├── components/     # Composants UI réutilisables
│           ├── pages/          # Pages de l'application
│           ├── providers/      # Contextes React (Auth, Theme, Toast)
│           ├── services/       # Appels API
│           └── lib/            # Utilitaires (formatters, error-handler)
│
├── docker-compose.yml          # Orchestration locale
├── render.yaml                 # Blueprint Render (Backend)
└── DEPLOYMENT.md               # Guide de déploiement
```

## 🚀 Démarrage Rapide

### Prérequis

- **Node.js** `v20.x`+
- **pnpm** `v8.x`+
- **PostgreSQL** `v15`+ (ou Docker)

### Installation

```bash
# Cloner le repository
git clone https://github.com/malekaidoudi/cabinet-kines.git
cd cabinet-kines

# Installer les dépendances
pnpm install

# Configurer l'environnement
cp apps/api/.env.example apps/api/.env
cp apps/web/.env.example apps/web/.env

# Configurer la base de données (apps/api/.env)
# DATABASE_URL="postgresql://postgres:postgres@localhost:5433/cabinet_kines"

# Migrer et seeder la base de données
pnpm --filter @cabinet-kines/api run prisma:migrate
pnpm --filter @cabinet-kines/api run prisma:seed

# Lancer en développement
pnpm dev
```

### Avec Docker

```bash
# Démarrer tous les services
docker-compose up -d --build

# Frontend: http://localhost
# Backend:  http://localhost:3000
# Database: localhost:5433
```

## 📜 Scripts Disponibles

```bash
# Développement
pnpm dev              # Lancer frontend + backend
pnpm dev:web          # Frontend uniquement
pnpm dev:api          # Backend uniquement

# Build
pnpm build            # Build tous les projets

# Tests
pnpm test             # Tests unitaires
pnpm --filter @cabinet-kines/api run test:e2e  # Tests E2E API

# Database
pnpm --filter @cabinet-kines/api run prisma:migrate  # Migrations
pnpm --filter @cabinet-kines/api run prisma:seed     # Données de test
pnpm --filter @cabinet-kines/api run prisma:studio   # Interface visuelle DB
```

## 🔐 Utilisateurs de Test

Après le seeding, utilisez ces identifiants:

| Rôle | Email | Mot de passe |
|------|-------|--------------|
| Praticien | `anis.benyoussef@jasmine-kine.tn` | `password123` |
| Secrétaire | `cyrine.chaabouni@jasmine-kine.tn` | `password123` |

## 🌐 Déploiement

| Service | Plateforme | URL |
|---------|------------|-----|
| Backend API | Render | `https://cabinet-kines-api.onrender.com` |
| Frontend | Vercel | `https://cabinet-kines.vercel.app` |
| Database | Render PostgreSQL | (interne) |

Voir **[DEPLOYMENT.md](./DEPLOYMENT.md)** pour le guide complet.

## 🛠️ Stack Technique

### Backend
- **NestJS** - Framework Node.js
- **Prisma** - ORM TypeScript
- **PostgreSQL** - Base de données
- **JWT** - Authentification
- **class-validator** - Validation des DTOs

### Frontend
- **React 18** - Bibliothèque UI
- **Vite** - Build tool
- **TypeScript** - Typage statique
- **TailwindCSS** - Styles utilitaires
- **Lucide React** - Icônes
- **Axios** - Client HTTP

## 📁 Variables d'Environnement

### Backend (`apps/api/.env`)
```env
DATABASE_URL="postgresql://user:pass@localhost:5433/cabinet_kines"
JWT_SECRET="your-secret-key"
PORT=3000
CORS_ORIGIN="http://localhost:5173"
```

### Frontend (`apps/web/.env`)
```env
VITE_API_URL="http://localhost:3000/api"
```

## 📄 Licence

Ce projet est sous licence MIT.
