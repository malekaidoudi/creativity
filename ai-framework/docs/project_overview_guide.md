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


<truncated 12905 bytes>
eloppeur reçoit donc une mission claire et non simplement un prompt de développement.
 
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

**Prompts Developer (PROMPT-001, PROMPT-003, PROMPT-005, et les corrections)**
- Toujours : `.ai-governance/standards.md` (règles transversales projet)
- Toujours : profil actif extrait de `.ai-governance/team.md` (selon `assignments.md`)
- Toujours : dossier de mission courant