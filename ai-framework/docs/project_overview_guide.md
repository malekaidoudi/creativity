AI Orchestrator Desktop — Project Overview & Workflow Validation Guide

1. Project Vision

AI Orchestrator Desktop is a local desktop application designed to manage and coordinate complex AI-assisted software development workflows. The goal of the platform is not to replace developers, but to provide a structured environment where multiple AI agents collaborate under a controlled engineering process.

The application acts as a workflow operating system for AI-driven projects, ensuring that every decision, implementation step, validation, and change request follows a clear, traceable, and recoverable lifecycle.

The system is built around the principles of:

* Strict architectural separation.
* Traceability of all workflow changes.
* Crash-safe local persistence.
* Controlled interruption management.
* Scalability for long-running projects.
* Continuous governance compatibility and migration.

⸻

2. Core Architecture

The application follows a strict three-layer architecture:

UI Layer

Responsible only for presentation and user interaction.

Responsibilities:

* Display workflow status.
* Render the timeline.
* Display requirements, prompts, and AI responses.
* Provide search, filtering, and navigation tools.
* Display governance health via a bell icon in the sidebar (opens the Governance Health dialog with score, drift, and migration actions).

Rules:

* Must never access files directly.
* Must never import or depend on system/core modules.
* Must only communicate through the Interface API contracts.

⸻

Interface Layer

Acts as the only bridge between the UI and the internal system.

Responsibilities:

* Validate user inputs.
* Expose versioned immutable DTOs.
* Translate internal objects into UI-safe representations.
* Provide stable API contracts independent of internal changes.

Rules:

* No business logic related to rendering.
* No UI component dependencies.

⸻

Core System Layer

Responsible for all workflow intelligence and persistence.

Responsibilities:

* Workflow state management.
* Timeline reconstruction.
* Event history.
* Locking and concurrency protection.
* Snapshot creation and restoration.
* Recovery after unexpected crashes.
* Configuration management.
* Governance compatibility scoring and migration.

**Unified State Model**

`timeline-events.jsonl` (managed by `TimelineEventStore`) is the single source of truth for project state. `status.md` is a regenerable cache that mirrors the latest `CHECKPOINT_SAVED` event. The cache is auto-healed from the journal when it is missing or empty. Core writes always append to the journal first, then update the cache.

⸻

3. Exécution par le Développeur IA
Le Développeur IA :
* Analyse la mission reçue.
* Consulte les rules applicables.
* Charge les skills nécessaires.
* Implémente la solution en respectant le Design System.
* Écrit les tests.
* Produit un rapport de développement détaillé.
* Prépare les modifications Git.

⸻

4. Revue et validation CTO
Le CTO effectue un audit complet :
* Respect de l’architecture.
* Respect des rules.
* Bonne utilisation des skills.
* Qualité du code.
* Tests et couverture.
* Sécurité et performances.
* Cohérence du Design System.
* Documentation.
Si la tâche est refusée, le CTO produit un rapport de corrections et le Développeur reprend la tâche.
Si la tâche est validée, le CTO autorise la mise à jour du dépôt GitHub, met à jour le workflow et choisit la tâche suivante.

⸻

5. Cycle de vie continu
Chaque tâche suit le cycle :
CTO prépare la mission
          ↓
Développeur implémente
          ↓
Développeur livre un rapport
          ↓
CTO audite et valide/refuse
          ↓
GitHub est mis à jour
          ↓
Workflow est mis à jour
          ↓
Nouvelle mission

### Maintenance de la gouvernance

En parallèle du cycle de vie des tâches, l'orchestrateur calcule en continu le **Governance Compatibility Score (GCS)** de chaque projet. Si le score est faible ou que des fichiers de gouvernance sont manquants/driftés, l'utilisateur peut lancer une migration via le dialogue **Governance Health** :

1. **"Mettre à niveau"** génère le **PROMPT-007** contextualisé et le copie dans le presse-papiers.
2. Le prompt est envoyé à un LLM qui produit les fichiers manquants.
3. Les fichiers sont collés dans `.ai-governance/`.
4. **"Valider & Commit"** vérifie la qualité des fichiers (pas de placeholder, > 500 caractères, sections suffisantes) et loggue l'événement `GOVERNANCE_MIGRATED` dans `timeline-events.jsonl`.


### Git-Native branching & Interruption Recovery (v3.6)

1. **Git-Native Task Branches** : Lors de la transition vers `PROMPT-003`, l'orchestrateur crée et active automatiquement la branche de tâche `feature/task-xx-yy` issue de `main`. Chaque modification de fichier est committée individuellement et poussée sur le dépôt distant.
2. **Pre-Apply Validation Gate** : Avant d'autoriser le merge de la branche de tâche par le CTO :
   - Le Governance Compatibility Score (GCS) doit être supérieur ou égal à 90.
   - Les tests automatisés du projet (ex: Node/Python) doivent réussir (timeout de 60s).
   - Les fichiers modifiés sont scannés pour garantir l'absence de placeholders (`TODO`, `placeholder`, etc.).
3. **Interruption Detection & Recovery** : Au démarrage du projet, l'orchestrateur détecte les branches de tâches non-fusionnées (suite à un crash, interruption ou timeout LLM). L'utilisateur peut via un dialogue de récupération :
   - **Continuer** : Reprendre la tâche courante (réactive le checkout et met `status.md` à `PROMPT-003` PENDING).
   - **Revoir** : Basculer sur la branche pour inspecter manuellement les fichiers.
   - **Abandonner** : Supprimer la branche locale et réinitialiser l'état à `PROMPT-002` APPROVED.
4. **Politique d'Exclusion au Déploiement** : Le dossier `.ai-governance/` est versionné avec le code source dans Git/GitHub pour garantir l'historique et le recovery. Il est cependant exclu des artefacts de production (par exemple via le fichier `.dockerignore` généré automatiquement à la racine).
5. **Corrélation Dynamique des Rôles** : Le score GCS et l'arbre de validation s'adaptent dynamiquement en lisant `team.md`. Les fichiers de règles et compétences des rôles inactifs sont ignorés et nettoyés, tandis que les rôles actifs ont leurs fichiers rules/skills correspondants configurés à partir des templates système.


---

### PROMPT-000 — Project Initialization (PRD Intake)

- **Acteur :** Product Owner → Architect Agent (CTO)
- **Rôle :** Analyse le PRD et bootstrap l'ensemble de la gouvernance projet.
- **Fichiers générés :**
  - `.ai-governance/status.md`
  - `.ai-governance/phases.md`
  - `.ai-governance/architecture.md`
  - `.ai-governance/decisions.md`
  - `.ai-governance/project-context.md`
  - `.ai-governance/standards.md`
  - `.ai-governance/skills.md`
  - `.ai-governance/team.md`
  - `.ai-governance/assignments.md`
  - `.ai-governance/rules/rules.{role}.md` (backend, frontend, mobile, etc., générés dynamiquement par l'Orchestrateur)
  - `.ai-governance/skills/skills.{role}.md` (backend, frontend, mobile, etc., générés dynamiquement par l'Orchestrateur)
- **Note sur la génération de rôle** : L'Orchestrateur lit `team.md` après validation de `PROMPT-000` et crée/met à jour automatiquement les fichiers de rôles actifs tout en nettoyant ceux des rôles inactifs.
- **Contexte injecté :** `ai-framework/claude/rules.md` + `ai-framework/claude/skills.md`
- **Suite :** Émet l'instruction pour lancer `TASK-01-01` via PROMPT-001.

---

### PROMPT-000_CORRECTION — Project Initialization Correction

- **Acteur :** Product Owner → Architect Agent (CTO)
- **Rôle :** Génère les fichiers de gouvernance manquants ou incomplets suite à un échec de PROMPT-000.
- **Fichiers générés :** Ceux identifiés comme absents dans `.ai-governance/`.
- **Contexte injecté :** `ai-framework/claude/rules.md` + `ai-framework/claude/skills.md`

---

### PROMPT-006 — Existing Project Onboarding & Adoption

- **Acteur :** Product Owner → Architect Agent (CTO)
- **Rôle :** Adopte un projet existant (local ou GitHub). Découverte du stack, réconciliation d'architecture, extraction fonctionnelle, génération de la gouvernance en mode `ADOPTED`. Gère les dépendances mobile/web.
- **Fichiers générés :**
  - `.ai-governance/status.md` (Phase = ADOPTION)
  - `.ai-governance/phases.md` (PHASE 0 = Stabilization & Debt Reduction)
  - `.ai-governance/reports/adoption-audit.md`
  - Tous les fichiers de gouvernance classiques (architecture, decisions, standards, skills, team, assignments)
- **Contexte injecté :** `ai-framework/claude/rules.md` + `ai-framework/claude/skills.md`
- **Suite :** Émet l'instruction pour lancer `PHASE-0` via PROMPT-001.

---

### PROMPT-007 — Governance Migration

- **Acteur :** Product Owner → Developer Agent (ou LLM externe) via l'orchestrateur
- **Rôle :** Génère les fichiers de gouvernance manquants ou dépassés et valide la migration.
- **Déclencheur :** Score GCS faible ou fichiers manquants détectés par `GovernanceCompatibilityManager`.
- **Livrables :**
  - Fichiers manquants dans `.ai-governance/` (ex: `team.md`, `assignments.md`, `rules/rules.{role}.md`, `skills/skills.{role}.md`).
  - Événement `GOVERNANCE_MIGRATED` dans `timeline-events.jsonl`.
  - Mise à jour de `governance_schema_version` dans `project-metadata.yaml`.
- **Flux UI :**
  1. Cliquer sur l'icône cloche **Governance** dans la sidebar.
  2. Cliquer **"Mettre à niveau"** pour générer le prompt et le copier.
  3. Coller le prompt à un LLM, puis coller les fichiers générés dans `.ai-governance/`.
  4. Cliquer **"Valider & Commit"** pour valider et enregistrer la migration.

---

### PROMPT-001 — Task Implementation Plan

- **Acteur :** Architect Agent → Developer Agent
- **Rôle :** Élabore le plan d'implémentation détaillé d'une tâche.
- **Livrable :** `.ai-governance/reports/plans/{task}-implementation-plan.md`
- **Contenu du plan :** objectif, approche technique, étapes, fichiers, dépendances, risques, critères de validation.
- **Contexte injecté :**
  - `.ai-governance/standards.md` (transversal)
  - Profil actif depuis `.ai-governance/team.md` (selon `assignments.md`)
  - Dossier de mission courant

---

### PROMPT-002 — Implementation Plan Review

- **Acteur :** Developer Agent → Architect Agent (CTO)
- **Rôle :** Valide le plan d'implémentation.
- **Critères :** conformité architecture, faisabilité, exhaustivité, risques.
- **Décision :** APPROVED → PROMPT-003 | REJECTED → PROMPT-001_CORRECTION
- **Livrable :** `.ai-governance/reports/reviews/{task}-plan-review.md`
- **Contexte injecté :** `ai-framework/claude/rules.md` + `ai-framework/claude/skills.md`

---

### PROMPT-001_CORRECTION — Task Implementation Plan Correction

- **Acteur :** Architect Agent → Developer Agent
- **Rôle :** Corrige le plan d'implémentation suite au rejet de PROMPT-002.
- **Livrable :** `.ai-governance/reports/plans/{task}-implementation-plan.md` (écrasé)
- **Contexte injecté :**
  - `.ai-governance/standards.md`
  - Profil actif depuis `.ai-governance/team.md`
  - Feedback de rejet de PROMPT-002

---

### PROMPT-003 — Task Development

- **Acteur :** Architect Agent → Developer Agent
- **Rôle :** Exécute le code conformément au plan approuvé.
- **Livrables :**
  - Code fonctionnel dans le workspace projet
  - `.ai-governance/reports/developements/{task}-development-report.md`
- **Règles :** pas de modification de scope, pas de redesign d'architecture, respect strict des standards et du profil.
- **Contexte injecté :**
  - `.ai-governance/standards.md`
  - Profil actif depuis `.ai-governance/team.md`
  - Plan approuvé (PROMPT-001)

---

### PROMPT-004 — Development Review

- **Acteur :** Developer Agent → Architect Agent (CTO)
- **Rôle :** Audite le code livré.
- **Critères :** architecture, qualité de code, UI/UX, sécurité, performance.
- **Décision :** APPROVED → PROMPT-005 | REJECTED → PROMPT-003_CORRECTION
- **Livrable :** `.ai-governance/reports/reviews/{task}-development-review.md`
- **Contexte injecté :** `ai-framework/claude/rules.md` + `ai-framework/claude/skills.md`

---

### PROMPT-003_CORRECTION — Task Development Correction

- **Acteur :** Architect Agent → Developer Agent
- **Rôle :** Corrige l'implémentation suite au rejet de PROMPT-004.
- **Livrable :** `.ai-governance/reports/developements/{task}-development-report.md` (écrasé)
- **Contexte injecté :**
  - `.ai-governance/standards.md`
  - Profil actif depuis `.ai-governance/team.md`
  - Feedback de rejet de PROMPT-004

---

### PROMPT-005 — Validation or Correction Loop

- **Acteur :** Architect Agent → Developer Agent
- **Rôle :** Boucle finale de validation.
- **Si APPROVED :** mise à jour de `status.md` et `decisions.md` par le CTO.
- **Si REJECTED :** instructions de correction précises + relance de PROMPT-003.
- **Contexte injecté :**
  - `.ai-governance/standards.md`
  - Profil actif depuis `.ai-governance/team.md`

---

### PROMPT-100 — Change Request Analysis

- **Acteur :** Product Owner → Architect Agent (CTO)
- **Rôle :** Analyse une demande de changement sans modifier quoi que ce soit.
- **Analyse :** domaines impactés (architecture, DB, UI/UX, backend, business rules), impact technique, coût, risque.
- **Livrable :** Change Request Impact Report
- **Options proposées :** A (safe) et B (optimisée si applicable)
- **Contexte injecté :** `ai-framework/claude/rules.md` + `ai-framework/claude/skills.md` + `.ai-governance/project-context.md`

---

### PROMPT-101 — Change Request Execution

- **Acteur :** Product Owner → Architect Agent (CTO)
- **Rôle :** Exécute le changement après approbation.
- **Fichiers mis à jour :** `architecture.md`, `phases.md`, `status.md`, `decisions.md`, `changelog.md`
- **Garantie :** rétrocompatibilité préservée.
- **Contexte injecté :** `ai-framework/claude/rules.md` + `ai-framework/claude/skills.md`

---

### Légende des flux

- **→** indique la direction de l'appel (qui envoie le prompt à qui).
- **Product Owner** = l'utilisateur humain.
- **Architect Agent (CTO)** = l'agent d'analyse, d'architecture et de validation.
- **Developer Agent** = l'agent d'implémentation.

### Dépendances de contexte injectées par l'orchestrateur

**Prompts CTO (PROMPT-000, PROMPT-006, PROMPT-002, PROMPT-004, PROMPT-100, PROMPT-101)**
- Toujours : `ai-framework/claude/rules.md` + `ai-framework/claude/skills.md`

**Prompts Developer (PROMPT-001, PROMPT-003, PROMPT-005, PROMPT-007, et les corrections)**
- Toujours : `.ai-governance/standards.md` (règles transversales projet)
- Toujours : `.ai-governance/rules.md` (règles globales)
- Toujours : `.ai-governance/rules/rules.{role}.md` selon le profil actif (backend, frontend, mobile, etc.)
- Toujours : `.ai-governance/skills.md` + `.ai-governance/skills/skills.{role}.md` selon le profil actif
- Toujours : profil actif extrait de `.ai-governance/team.md` (selon `assignments.md`)
- Toujours : dossier de mission courant