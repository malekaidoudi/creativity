Product Requirement Document (PRD) – CabinetKinés
1. Vue d'ensemble du Projet
Objectif du Produit
Développer une application web SaaS moderne (Desktop et Mobile-responsive) dédiée aux kinésithérapeutes en Tunisie. L'application doit centraliser la gestion des rendez-vous, le suivi thérapeutique des patients, la facturation (y compris la prise en charge CNAM) et la gestion financière du cabinet.

Public Cible
Primaire : Kinésithérapeutes indépendants et cabinets de groupe en Tunisie.

Secondaire : Secrétaires médicales / Assistants.

Tertiaire : Patients (pour la prise de rendez-vous ou le suivi, en phase 2).

Indicateurs Clés de Performance (KPI)
Temps moyen gagné par jour sur les tâches administratives.

Taux de rétention des praticiens sur la plateforme (Churn < 2% par mois).

Nombre de fiches patients actives créées.

2. Fonctionnalités Principales (Scope MVP)
Module 1 : Authentification & Gestion du Compte (Multi-Tenant)
Inscription/Connexion : Email/Mot de passe sécurisé.

Rôles & Permissions : Distinguer le rôle "Praticien" (accès total) et "Secrétaire" (accès limité à l'agenda et à l'accueil, sans voir les notes médicales détaillées).

Profil Cabinet : Nom du cabinet, adresse, logo, horaires d'ouverture, et configuration des types de séances (ex: Rééducation fonctionnelle, Drainage lymphatique, Séance 30 min, 60 min) avec leurs tarifs respectifs.

Module 2 : Gestion de l'Agenda (Le Cœur du SaaS)
Vue Calendrier : Vue par jour, semaine, et mois avec système de Drag-and-Drop pour déplacer un rendez-vous.

Statut des Rendez-vous : Code couleur intuitif (Programmé, Confirmé, En attente, Présent, Absent, Annulé).

Rendez-vous récurrents : Pouvoir planifier 10 à 15 séances d'un coup (très fréquent en kinésithérapie après une prescription médicale).

Module 3 : Dossier Patient Numérique (DPI)
Fiche Patient : Infos personnelles (Nom, prénom, âge, téléphone, profession).

Anamnèse & Bilan Kiné : Formulaire standardisé pour l'évaluation initiale (motif de consultation, antécédents, échelle de douleur).

Suivi des Séances (Évolution) : Ajout de notes rapides après chaque séance (Objectifs atteints, exercices effectués).

Stockage de documents : Possibilité de scanner/uploader des ordonnances médicales, des comptes-rendus d'imagerie (IRM, Radio) via mobile ou desktop.

Module 4 : Facturation & Spécificités Tunisiennes
Gestion des Paiements : Suivi des paiements par séance ou par forfait (carnet de 10 séances). Gestion des reliquats (Ex: "Le patient doit encore 40 DT").

Gestion CNAM (Crucial en Tunisie) :

Case à cocher "Prise en charge CNAM".

Saisie du numéro de filière (AP, APC, etc.) et plafond.

Génération des bordereaux de facturation CNAM à imprimer pour l'envoi physique.

Historique & Recettes : Tableau de bord affichant le chiffre d'affaires du jour, de la semaine et du mois, ventilé par mode de paiement (Espèces, Chèque, CNAM).

3. Spécifications Techniques & Architecture
Pour garantir la scalabilité (SaaS), la rapidité de développement et une maintenance légère, l'architecture suivante est recommandée :

Stack Technique Suggérée
Frontend : React (avec un framework comme Next.js ou Vite), stylisé avec Tailwind CSS ou Shadcn/ui pour une interface moderne, épurée et responsive.

Backend : Node.js (Express ou NestJS) pour une API REST rapide et scalable.

Base de données : Base de données relationnelle (ex: PostgreSQL ou MySQL) pour gérer proprement les relations complexes entre les comptes cabinets, les patients, les rendez-vous et les factures.

Hébergement & Infrastructure : Plateformes serverless modernes et économiques pour le démarrage (ex: Vercel/Netlify pour le front, Render/Neon pour le back et la base de données).

Sécurité & Confidentialité (Données de Santé)
Chiffrement des données en transit (HTTPS/SSL) et au repos (base de données chiffrée).

Sauvegardes automatiques quotidiennes de la base de données.

Déconnexion automatique après une période d'inactivité (sécurité au cabinet si le praticien laisse son écran visible).

4. Expérience Utilisateur (UX/UI) & Design
Mobile-First / Responsive : Le kiné doit pouvoir consulter son agenda ou valider la présence d'un patient directement depuis son smartphone entre deux séances.

Mode Sombre / Lumineux : Confort visuel pour les longues journées au cabinet.

Saisie rapide : Réduire le nombre de clics pour valider une séance (ex: un bouton unique "Valider la présence et générer la facture").

5. Roadmap de Déploiement (Phasing)
Phase 1 : MVP (Minimum Viable Product) – Durée estimée : 2-3 mois
Authentification + Profil Cabinet.

Agenda interactif de base.

Fiche patient et notes d'évolution simples.

Facturation basique (Espèces/Chèques).

Objectif : Mettre l'application entre les mains de ton ami pour des tests en conditions réelles.

Phase 2 : Optimisation & Localisation Tunisie – Durée estimée : 1-2 mois
Module CNAM complet (Bordereaux, filières).

Statistiques financières avancées.

Gestion des documents (Upload d'ordonnances).

Phase 3 : Scalabilité SaaS & Croissance (Post-MVP)
Rappels SMS : Intégration d'une passerelle SMS tunisienne (ex: Tunisms, WinSMS) pour envoyer des rappels de rendez-vous automatisés aux patients (réduit drastiquement les rendez-vous manqués).

Espace Patient : Prise de rendez-vous en ligne dédiée (alternative locale à Doctolib).

Gestion des dépenses du cabinet pour un calcul du bénéfice net.

6. Stratégie de Monétisation (SaaS)
Pour le marché tunisien, un modèle d'abonnement mensuel ou annuel récurrent est idéal, décliné en 2 ou 3 offres :

Plan Starter (Solo) : Pour un kiné seul (ex: 40 à 60 DT / mois).

Plan Cabinet (Multi-praticiens) : Pour les grands cabinets avec secrétaires et plusieurs kinés (ex: 90 à 120 DT / mois).

Engagement Annuel : Offrir 2 mois gratuits pour tout paiement annuel afin de sécuriser la trésorerie.