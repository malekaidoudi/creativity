# Plan d'Implémentation - Photos de Profil & Workflow de Changement de Mot de Passe

Ce document décrit le plan d'implémentation pour permettre à chaque praticien et secrétaire de personnaliser son espace de travail avec une photo de profil et d'implémenter un workflow de réinitialisation obligatoire de mot de passe à la première connexion.

---

## Objectif

Nous allons implémenter deux améliorations majeures concernant la personnalisation et la sécurité des comptes :
1. **Photos de profil (Avatars)** : Permettre aux praticiens et secrétaires de téléverser un avatar personnalisé. Afficher l'avatar dans le menu supérieur, la liste de l'équipe et les fiches de l'agenda, avec un système visuel de secours affichant les initiales en cas d'absence de photo.
2. **Réinitialisation obligatoire du mot de passe** : Mettre en place un protocole de sécurité forçant tout utilisateur qui se connecte pour la première fois avec un mot de passe provisoire (créé par le praticien) à définir un nouveau mot de passe personnalisé avant de pouvoir accéder à son espace de travail.

---

## Tâches d'Implémentation

Les modifications sont réparties en 6 tâches claires entre le Backend (Prisma/NestJS) et le Frontend (React/Vite).

### Tâche 1 : Base de données (Prisma)
- **Description** : Ajouter les colonnes d'avatar et de statut de mot de passe dans la table utilisateur.
- **Sous-tâches** :
  1. Modifier le modèle `User` dans `apps/api/prisma/schema.prisma` :
     ```prisma
     model User {
       // ... champs existants
       avatarUrl          String?  @map("avatar_url") @db.VarChar(500)
       mustChangePassword Boolean  @default(true) @map("must_change_password")
     }
     ```
  2. Créer la migration Prisma : `npx prisma migrate dev --name add_avatar_and_password_status_to_user`.
  3. Adapter le script de seed de données pour définir `mustChangePassword: false` pour les comptes de démonstration par défaut.

### Tâche 2 : API Backend - Téléversement d'Images (NestJS)
- **Description** : Créer un endpoint sécurisé de téléversement et servir les ressources statiques.
- **Sous-tâches** :
  1. Créer une route `POST /v1/uploads` autorisant uniquement les images (`png`, `jpg`, `jpeg`) de moins de 2 Mo.
  2. Mettre en place le stockage persistant des images (téléversement local ou hébergement Cloud/Firebase).

### Tâche 3 : API Backend - Changement de Mot de Passe (NestJS)
- **Description** : Implémenter la route permettant à tout utilisateur de modifier son mot de passe.
- **Sous-tâches** :
  1. Forcer `mustChangePassword = true` lors de la création d'un utilisateur ou de la modification de son mot de passe par le Praticien.
  2. Créer le DTO de changement de mot de passe (`ChangePasswordDto`) validant le format fort du mot de passe (min 8 caractères).
  3. Créer la route `POST /v1/auth/change-password` ouverte à **tous les rôles**. Cette route permet à l'utilisateur connecté de modifier son mot de passe et passe `mustChangePassword` à `false`.

### Tâche 4 : Composants Frontend UI - Avatar & Fallback (React)
- **Description** : Concevoir le composant d'affichage de l'avatar et du fallback de texte.
- **Sous-tâches** :
  1. Créer le composant `<Avatar src={user.avatarUrl} firstName={user.firstName} lastName={user.lastName} />`.
  2. Si l'avatar est absent ou indisponible, générer et afficher les initiales colorées (ex: "AB" pour Anis Ben Youssef).

### Tâche 5 : Téléversement et Placements de l'Avatar (React)
- **Description** : Ajouter l'outil de téléversement dans les formulaires et intégrer les avatars dans les pages.
- **Sous-tâches** :
  1. Intégrer l'outil de sélection et de téléversement de fichier dans le formulaire d'édition utilisateur (`UserFormModal`).
  2. Placer le composant `<Avatar>` dans le déclencheur de menu de profil (Header) et dans la liste de gestion d'équipe (`/settings/users`).

### Tâche 6 : Écran de Changement de Mot de Passe Obligatoire (React)
- **Description** : Bloquer l'accès à l'application tant que le changement requis de mot de passe n'est pas effectué.
- **Sous-tâches** :
  1. Créer la page d'accueil de réinitialisation obligatoire (`ResetPasswordForce.tsx`) avec un formulaire validant le nouveau mot de passe.
  2. Modifier le routeur de protection (`ProtectedRoute.tsx`) : si le jeton utilisateur indique `mustChangePassword === true`, bloquer le rendu de la page demandée et afficher la page de réinitialisation forcée.

---

## Plan de Vérification

### Tests Automatiques
- Écrire des tests unitaires et d'intégration validant que la route `POST /v1/auth/change-password` modifie correctement le hash en base de données et libère le statut `mustChangePassword`.

### Tests Manuels
1. **Connexion Initiale** : Se connecter avec un compte nouvellement créé par le Praticien. Vérifier qu'un écran de réinitialisation obligatoire s'affiche et qu'il est impossible d'accéder au reste du site.
2. **Validation & Force** : Tenter de valider un mot de passe trop court (moins de 8 caractères) et vérifier le message d'erreur en français.
3. **Déblocage** : Remplir un mot de passe valide, enregistrer et confirmer que le tableau de bord se charge normalement. Vérifier que les connexions futures n'affichent plus l'écran de réinitialisation.
