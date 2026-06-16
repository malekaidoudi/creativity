# 📱 Product Requirements Document (PRD)
## KinéPro – Application Mobile pour Kinésithérapeutes

**Version:** 1.0  
**Date:** 14 Juin 2024  
**Statut:** Draft  
**Projet Parent:** CabinetKinés (SaaS Web)

---

## 1. Vision & Objectif Stratégique

### 1.1 Énoncé de Vision

> *"Donner aux kinésithérapeutes le pouvoir de gérer leur pratique depuis leur poche – entre deux patients, en déplacement, ou chez eux."*

### 1.2 Problème à Résoudre

Les kinésithérapeutes tunisiens utilisant CabinetKinés ont besoin d'un accès **rapide et contextuel** à leurs données critiques sans ouvrir un navigateur. Les frictions actuelles :

| Pain Point | Impact | Fréquence |
|------------|--------|-----------|
| Vérifier le prochain patient entre deux séances | Perte de temps, stress | 15-20x/jour |
| Marquer un patient comme "Présent" | Retourne au bureau | 15-20x/jour |
| Consulter le solde d'un patient | Gêne dans la conversation | 5-10x/jour |
| Voir les recettes du jour | Attendre le soir au bureau | 1x/jour |
| Répondre à un patient qui appelle | Pas d'infos sous la main | 3-5x/jour |

### 1.3 Proposition de Valeur

**KinéPro** est l'extension mobile de CabinetKinés qui permet au praticien de :
- ✅ **Consulter** son agenda et ses patients en 2 secondes
- ✅ **Agir** rapidement (valider présence, encaisser)
- ✅ **Suivre** sa performance financière en temps réel
- ✅ **Rester informé** via notifications push

---

## 2. Utilisateurs Cibles

### 2.1 Persona Principal : Dr. Sami – Kiné Indépendant

| Attribut | Détail |
|----------|--------|
| **Âge** | 32 ans |
| **Situation** | Cabinet solo, 25-30 patients/jour |
| **Device** | iPhone 13 (personnel) |
| **Usage mobile** | Entre chaque patient (2-5 min de pause) |
| **Frustration** | "Je dois retourner à mon bureau juste pour voir qui est le prochain" |
| **Objectif** | Gérer son cabinet sans être collé à un écran |

### 2.2 Persona Secondaire : Dr. Amira – Kiné en Cabinet de Groupe

| Attribut | Détail |
|----------|--------|
| **Âge** | 45 ans |
| **Situation** | 3 kinés, 1 secrétaire |
| **Device** | Samsung Galaxy A54 |
| **Usage mobile** | Domicile (suivi des recettes), déplacements |
| **Frustration** | "Je ne sais jamais combien on a fait dans la journée avant de rentrer" |
| **Objectif** | Avoir une vue d'ensemble même hors du cabinet |

### 2.3 Hors Scope (V1)

- ❌ Secrétaires (accès limité au web)
- ❌ Patients (future roadmap)

---

## 3. Fonctionnalités Détaillées

### 3.1 Module : Authentification & Sécurité

#### F-AUTH-01 : Connexion Sécurisée
| Aspect | Spécification |
|--------|---------------|
| **Méthode** | Email + Mot de passe (identiques au web) |
| **Session** | Token JWT, refresh automatique |
| **Expiration** | 7 jours d'inactivité |
| **Sécurité** | Biométrie (Face ID / Touch ID / Fingerprint) pour déverrouiller |

#### F-AUTH-02 : Déconnexion & Protection
- Déconnexion manuelle accessible
- Verrouillage automatique après 5 min en background
- Aucune donnée sensible en cache local non chiffré

---

### 3.2 Module : Tableau de Bord (Home)

#### F-HOME-01 : Dashboard Quotidien
L'écran d'accueil affiche **l'essentiel de la journée** en un coup d'œil :

```
┌─────────────────────────────────────┐
│  Bonjour Dr. Sami 👋                │
│  Mardi 14 Juin 2024                 │
├─────────────────────────────────────┤
│  📊 AUJOURD'HUI                     │
│  ┌─────────┬─────────┬────────────┐ │
│  │   18    │   12    │   320 DT   │ │
│  │ Patients│ Validés │  Recettes  │ │
│  └─────────┴─────────┴────────────┘ │
├─────────────────────────────────────┤
│  ⏰ PROCHAIN PATIENT (dans 5 min)   │
│  ┌─────────────────────────────────┐│
│  │ Mohamed Ben Ali                 ││
│  │ 10:30 - Rééducation genou       ││
│  │ Séance 8/10 • Reste: 80 DT      ││
│  │ [Voir fiche] [Marquer présent]  ││
│  └─────────────────────────────────┘│
├─────────────────────────────────────┤
│  🔔 ALERTES (2)                     │
│  • 3 patients avec solde > 100 DT  │
│  • Rappel: Bordereau CNAM à envoyer│
└─────────────────────────────────────┘
```

#### F-HOME-02 : Quick Actions
Boutons d'action rapide accessibles depuis le dashboard :
- **Nouveau patient** (création rapide)
- **Scanner ordonnance** (caméra → OCR futur)
- **Encaissement rapide**

---

### 3.3 Module : Agenda

#### F-AGENDA-01 : Vue Journalière (Default)
| Élément | Comportement |
|---------|--------------|
| **Liste verticale** | Tous les RDV du jour, triés par heure |
| **Code couleur** | Identique au web (statuts) |
| **Swipe gauche** | Actions rapides (Présent, Absent, Annuler) |
| **Tap** | Ouvre détail du RDV |

#### F-AGENDA-02 : Vue Hebdomadaire
- Vue condensée 7 jours
- Indicateur de charge (nombre de RDV par jour)
- Navigation par swipe horizontal

#### F-AGENDA-03 : Filtres & Recherche
- Filtre par statut (En attente, Confirmé, etc.)
- Recherche patient par nom

#### F-AGENDA-04 : Gestion des RDV
| Action | Disponibilité Mobile |
|--------|---------------------|
| Voir détail | ✅ |
| Changer statut | ✅ |
| Reporter (même jour) | ✅ |
| Annuler | ✅ |
| Créer nouveau RDV | ✅ (simplifié) |
| Créer série récurrente | ❌ (web uniquement) |
| Drag & Drop | ❌ (web uniquement) |

---

### 3.4 Module : Patients

#### F-PATIENT-01 : Liste des Patients
- Liste searchable avec avatar initiales
- Indicateurs visuels : solde dû, CNAM, dernière visite
- Tri : Alphabétique, Dernière visite, Solde

#### F-PATIENT-02 : Fiche Patient (Lecture)
```
┌─────────────────────────────────────┐
│ ← Mohamed Ben Ali                   │
│    35 ans • Ingénieur              │
│    📞 +216 98 123 456              │
├─────────────────────────────────────┤
│ 💳 SITUATION FINANCIÈRE            │
│    Total dû: 80 DT                 │
│    [Encaisser]                     │
├─────────────────────────────────────┤
│ 📋 PRISE EN CHARGE                 │
│    ☑️ CNAM - Filière AP            │
│    Plafond: 200 DT • Utilisé: 120  │
├─────────────────────────────────────┤
│ 📅 HISTORIQUE SÉANCES (12)         │
│    • 14/06 - Présent - Payé 40 DT  │
│    • 12/06 - Présent - Payé 40 DT  │
│    • 10/06 - Absent                │
│    [Voir tout]                     │
├─────────────────────────────────────┤
│ 📎 DOCUMENTS (3)                   │
│    • Ordonnance_DrAli.pdf          │
│    • IRM_genou.jpg                 │
│    [Voir tout] [📷 Ajouter]        │
└─────────────────────────────────────┘
```

#### F-PATIENT-03 : Création Patient Rapide
Formulaire minimal pour création sur le vif :
- Nom, Prénom (obligatoires)
- Téléphone
- Type de prise en charge (Normal / CNAM)

*Note : Bilan kiné complet → Web uniquement*

#### F-PATIENT-04 : Notes d'Évolution
- Voir historique des notes
- Ajouter une note rapide (texte libre)
- Dictée vocale (speech-to-text)

---

### 3.5 Module : Paiements & Encaissements

#### F-PAY-01 : Encaissement Rapide
Accessible depuis :
- Dashboard (quick action)
- Fiche patient
- Après validation de présence

```
┌─────────────────────────────────────┐
│ 💰 ENCAISSEMENT                     │
│                                     │
│ Patient: Mohamed Ben Ali            │
│ Solde actuel: 80 DT                │
│                                     │
│ Montant: [    40    ] DT           │
│                                     │
│ Mode de paiement:                   │
│ [💵 Espèces] [🏦 Chèque] [🏥 CNAM] │
│                                     │
│ Note (optionnel):                   │
│ [Séance 8/10 - genou              ]│
│                                     │
│        [Annuler] [✓ Valider]       │
└─────────────────────────────────────┘
```

#### F-PAY-02 : Historique Paiements
- Liste des paiements reçus (filtre par période)
- Export non disponible (web uniquement)

---

### 3.6 Module : Statistiques & Revenus

#### F-STATS-01 : Vue Financière
```
┌─────────────────────────────────────┐
│ 📊 MES REVENUS                      │
│                                     │
│ [Aujourd'hui] [Semaine] [Mois]     │
│                                     │
│      ┌─────────────────────┐       │
│      │     1,240 DT        │       │
│      │  Chiffre d'affaires │       │
│      └─────────────────────┘       │
│                                     │
│ Répartition:                        │
│ ████████████░░░ Espèces    720 DT  │
│ ████░░░░░░░░░░░ Chèques    280 DT  │
│ ████░░░░░░░░░░░ CNAM       240 DT  │
│                                     │
│ Comparaison:                        │
│ vs semaine dernière: +12% ↑        │
└─────────────────────────────────────┘
```

#### F-STATS-02 : Indicateurs Clés
- Nombre de patients vus
- Taux de présence (vs absents)
- Montant moyen par séance
- Soldes patients à récupérer

---

### 3.7 Module : Notifications Push

#### F-NOTIF-01 : Types de Notifications

| Type | Déclencheur | Contenu |
|------|-------------|---------|
| **Rappel RDV** | 15 min avant | "Prochain patient: Mohamed à 10:30" |
| **Patient arrivé** | Secrétaire valide | "Mohamed est arrivé au cabinet" |
| **Paiement reçu** | Encaissement web | "Paiement de 40 DT reçu" |
| **Alerte solde** | Solde > seuil | "3 patients ont un solde > 100 DT" |
| **Rappel CNAM** | Fin de mois | "Pensez à envoyer vos bordereaux CNAM" |

#### F-NOTIF-02 : Paramètres
- Activer/désactiver par type
- Plages horaires (ex: pas de notif après 20h)
- Mode "Ne pas déranger" pendant séance

---

### 3.8 Module : Paramètres

#### F-SETTINGS-01 : Profil & Compte
- Voir infos du compte
- Changer mot de passe
- Configurer biométrie

#### F-SETTINGS-02 : Préférences App
- Thème : Clair / Sombre / Auto
- Langue : Français (défaut), Arabe (future)
- Notifications : Configuration détaillée

#### F-SETTINGS-03 : Données & Sync
- Dernière synchronisation
- Forcer sync manuelle
- Mode hors-ligne : Lecture seule des données cachées

---

## 4. Spécifications Techniques

### 4.1 Stack Technologique

| Composant | Technologie | Justification |
|-----------|-------------|---------------|
| **Framework** | React Native + Expo SDK 51 | Cross-platform, codebase unique |
| **State** | React Context + Zustand | Léger, performant |
| **Navigation** | Expo Router | File-based routing moderne |
| **UI** | NativeWind (Tailwind) | Cohérence avec web |
| **Composants** | Custom + React Native Paper | Material Design, accessible |
| **API** | Axios + React Query | Caching, retry, offline |
| **Auth** | Supabase Auth (JWT) | Cohérent avec backend existant |
| **Notifications** | Expo Notifications + FCM/APNs | Push cross-platform |
| **Storage** | Expo SecureStore | Données sensibles chiffrées |
| **Animations** | Reanimated 3 | Performances natives |
| **Gestures** | Gesture Handler | Swipe, long press |

### 4.2 Architecture

```
┌─────────────────────────────────────────────────────┐
│                    KinéPro App                      │
├─────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐ │
│  │   Screens   │  │  Components │  │   Hooks     │ │
│  │  (Expo      │  │  (Reusable  │  │  (Business  │ │
│  │   Router)   │  │   UI)       │  │   Logic)    │ │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘ │
│         │                │                │        │
│         └────────────────┼────────────────┘        │
│                          │                         │
│  ┌───────────────────────┴───────────────────────┐ │
│  │              State Management                 │ │
│  │         (Zustand + React Query)               │ │
│  └───────────────────────┬───────────────────────┘ │
│                          │                         │
│  ┌───────────────────────┴───────────────────────┐ │
│  │              API Layer (Axios)                │ │
│  │         + Offline Queue + Retry               │ │
│  └───────────────────────┬───────────────────────┘ │
└──────────────────────────┼──────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────┐
│              CabinetKinés Backend (NestJS)           │
│                   (API existante)                    │
└──────────────────────────────────────────────────────┘
```

### 4.3 Endpoints API Requis

L'app mobile consomme l'API existante de CabinetKinés. Nouveaux endpoints potentiels :

| Endpoint | Méthode | Usage Mobile |
|----------|---------|--------------|
| `/mobile/dashboard` | GET | Données agrégées pour home |
| `/mobile/quick-stats` | GET | Stats légères pour widgets |
| `/auth/biometric-token` | POST | Token pour auth biométrique |
| `/notifications/register` | POST | Enregistrer device push token |

### 4.4 Sécurité

| Mesure | Implémentation |
|--------|----------------|
| **Stockage tokens** | Expo SecureStore (Keychain/Keystore) |
| **Biométrie** | expo-local-authentication |
| **Certificate pinning** | En production |
| **Données sensibles** | Jamais en AsyncStorage plain |
| **Session timeout** | 5 min background → re-auth biométrique |
| **Logs** | Aucune donnée patient dans logs |

### 4.5 Mode Hors-ligne

| Fonctionnalité | Comportement Offline |
|----------------|---------------------|
| Dashboard | Cache dernière vue (lecture) |
| Agenda | Cache J-1 à J+7 |
| Patients | Cache 50 derniers consultés |
| Paiements | Queue locale → sync au retour |
| Création | Non disponible |

---

## 5. Design & UX

### 5.1 Principes de Design

1. **Speed First** : Toute action critique < 3 taps
2. **Glanceable** : Infos essentielles visibles sans scroll
3. **Thumb Zone** : Actions fréquentes accessibles au pouce
4. **Consistency** : Cohérence visuelle avec webapp CabinetKinés
5. **Accessibility** : Contraste AAA, tailles touch min 44px

### 5.2 Thème & Couleurs

```
Primary:    #2563EB (Bleu professionnel)
Secondary:  #10B981 (Vert validation)
Warning:    #F59E0B (Orange alertes)
Error:      #EF4444 (Rouge erreurs)
Background: #FFFFFF (Light) / #1F2937 (Dark)
Text:       #1F2937 (Light) / #F9FAFB (Dark)
```

### 5.3 Navigation

```
┌─────────────────────────────────────┐
│                                     │
│           [Screen Content]          │
│                                     │
├─────────────────────────────────────┤
│  🏠      📅      👥      📊      ⚙️  │
│ Home   Agenda  Patients Stats  Plus │
└─────────────────────────────────────┘
```

**Bottom Tab Navigation** avec 5 onglets principaux.

### 5.4 Haptics & Feedback

| Action | Feedback |
|--------|----------|
| Validation réussie | Vibration légère + checkmark animé |
| Erreur | Vibration double + shake |
| Pull to refresh | Vibration subtile |
| Swipe action | Impact léger |

---

## 6. Roadmap & Phases

### Phase 1 : MVP Mobile (8-10 semaines)

| Semaine | Livrables |
|---------|-----------|
| 1-2 | Setup projet, Auth, Navigation |
| 3-4 | Dashboard, Agenda (lecture) |
| 5-6 | Patients (lecture), Actions rapides |
| 7-8 | Paiements, Statistiques basiques |
| 9-10 | Notifications, Tests, Polish |

**Critères de succès MVP :**
- ✅ Login sécurisé avec biométrie
- ✅ Voir agenda du jour
- ✅ Marquer patient présent/absent
- ✅ Consulter fiche patient
- ✅ Encaisser un paiement
- ✅ Voir CA du jour

### Phase 2 : Enrichissement (6-8 semaines)

- Mode hors-ligne complet
- Notifications push avancées
- Widget iOS/Android (agenda du jour)
- Scanner ordonnance (OCR basique)
- Notes vocales (speech-to-text)

### Phase 3 : Innovation (Future)

- Apple Watch / Wear OS : Notifications + prochain patient
- Shortcuts Siri / Google Assistant
- Intégration calendrier système
- Rappels SMS patients (via app)

---

## 7. Métriques de Succès

### 7.1 KPIs Produit

| Métrique | Cible (3 mois post-launch) |
|----------|---------------------------|
| Taux d'adoption (users web → mobile) | > 60% |
| DAU / MAU ratio | > 40% |
| Sessions / jour / user | > 5 |
| Temps moyen par session | 1-3 min |
| Actions / session | > 3 |
| Crash-free sessions | > 99.5% |
| App Store rating | > 4.5 ⭐ |

### 7.2 KPIs Business

| Métrique | Cible |
|----------|-------|
| Réduction churn SaaS | -20% |
| NPS augmentation | +15 points |
| Upsell (Starter → Cabinet) | +10% |

---

## 8. Risques & Mitigations

| Risque | Probabilité | Impact | Mitigation |
|--------|-------------|--------|------------|
| Performances sur vieux devices | Medium | High | Tests sur Galaxy A10, optimisations |
| Connexion instable Tunisie | High | Medium | Mode offline robuste, queue sync |
| Adoption lente | Medium | High | Onboarding in-app, valeur immédiate |
| Sécurité données santé | Low | Critical | Audit sécu, encryption, logs |

---

## 9. Dépendances & Prérequis

### 9.1 Backend (CabinetKinés)

- [ ] Endpoints optimisés pour mobile
- [ ] Support push notifications (FCM)
- [ ] Rate limiting approprié
- [ ] API versioning

### 9.2 Infrastructure

- [ ] Compte Apple Developer (99$/an)
- [ ] Compte Google Play Developer (25$ one-time)
- [ ] Firebase project (pour FCM)
- [ ] Sentry/Crashlytics pour monitoring

### 9.3 Design

- [ ] Maquettes Figma validées
- [ ] Design system mobile
- [ ] Assets (icônes, illustrations)

---

## 10. Annexes

### A. Glossaire Métier

| Terme | Définition |
|-------|------------|
| **CNAM** | Caisse Nationale d'Assurance Maladie (Tunisie) |
| **Filière** | Type de prise en charge CNAM (AP, APC, etc.) |
| **Bordereau** | Document de facturation CNAM à soumettre |
| **Reliquat** | Solde restant dû par le patient |
| **Séance** | Une consultation/traitement kiné |

### B. Références

- PRD CabinetKinés (Web) : `/PRD.md`
- Architecture technique : `/ai-governance/architecture.md`
- API Documentation : À créer

---

## 11. Approbations

| Rôle | Nom | Date | Statut |
|------|-----|------|--------|
| Product Owner | | | ⏳ Pending |
| Tech Lead | | | ⏳ Pending |
| Client | | | ⏳ Pending |

---

*Document généré le 14 Juin 2024*  
*Prochaine révision : Après validation client*
