# Rapport d'Audit de Conformité : Scénario de Collaboration CTO ↔ Développeur

Ce rapport évalue la conformité du scénario de collaboration **CTO ↔ Développeur** avec le codebase actuel de l'**AI Orchestrator Desktop** et propose des remèdes techniques pour combler les écarts identifiés.

---

## Synthèse de la Conformité par Phase

| Phase | Description du Scénario | État dans le Code | Écart / Problème détecté | Solution / Remède |
|:---|:---|:---|:---|:---|
| **Phase 0** | **Initialisation & Gouvernance** : Création de `phases.md`, `status.md`, `project-metadata.yaml`, `timeline-events.jsonl`, `rules/`, `skills/` | **Partiellement Conforme** | `create_project` dans `api.py` ne crée que la structure de répertoires de base et `status.md`. Il n'initialise ni les règles, ni les compétences (`rules/`, `skills/`), ni la métadonnée du projet. | Automatiser la copie des règles globales (`rules.md`) et compétences (`skills.md`) depuis le framework dans des répertoires locaux lors de la création du projet. Initialiser `project-metadata.yaml`. |
| **Phase 1-2** | **Planification & Choix de tâche** : Choix de la tâche, génération d'un **Dossier de Mission** complet (règles, skills, critères, tests). | **Non Conforme** | Le système ne génère pas de "Dossier de Mission" structuré. Il propose uniquement le prompt linéaire générique de `prompt-catalog.md` sans contexte dynamique ou règles associées. | Créer un répertoire `ai-governance/missions/` et implémenter un générateur qui compile les règles de `rules/`, les compétences de `skills/` et la définition de tâche de `phases.md` dans un fichier markdown unifié `mission-{task_id}.md`. |
| **Phase 3** | **Exécution par le Développeur** : Exécution autonome du Développeur IA, écriture de tests, production d'un rapport de dev et préparation de Git. | **Non Conforme** | L'application Desktop est passive. Elle ne peut pas invoquer le Développeur IA de manière autonome. L'intégration Git est absente du code d'exécution. | Ajouter un moteur d'exécution d'agents dans `api.py` capable de lancer le Développeur IA en tâche de fond avec le dossier de mission en paramètre. |
| **Phase 4** | **Revue et Validation CTO** : Audit complet par le CTO (validation ou rejet). Si validé, push Git et mise à jour du workflow. | **Non Conforme** | Il n'y a pas d'interface utilisateur ou d'API pour approuver/rejeter une tâche (l'utilisateur doit modifier manuellement `status.md` pour changer la validation). Aucune intégration Git (pas de commits, branches ou PRs). | Ajouter des méthodes `approve_task()` et `reject_task()` dans `api.py` et des boutons correspondants dans l'UI. Intégrer un gestionnaire Git (`GitManager`) pour automatiser les branches, commits et pull requests à la validation. |

---

## Analyse Technique Détaillée & Remèdes

### 1. Phase 0 : Initialisation & Gouvernance du Projet
* **Comportement Actuel :**
  La méthode `create_project` dans [api.py](file:///Volumes/Data/Works/creativity/ai-framework/orchestrator-desktop/interface/api.py#L607-L691) crée uniquement les répertoires `requirements/` et `ai-governance/`, copie le fichier `PRD.md` et écrit un fichier `status.md` rudimentaire.
* **Problème :**
  Les règles (`rules/`), les compétences (`skills/`), les métadonnées (`project-metadata.yaml`) et le journal d'événements (`timeline-events.jsonl`) ne sont pas initialisés. L'environnement du développeur n'existe pas physiquement dans le dossier du projet à cette étape.
* **Remède :**
  Modifier `create_project` pour :
  1. Créer les sous-dossiers `ai-governance/rules/` et `ai-governance/skills/`.
  2. Copier les fichiers globaux [rules.md](file:///Volumes/Data/Works/creativity/ai-framework/claude/rules.md) et [skills.md](file:///Volumes/Data/Works/creativity/ai-framework/claude/skills.md) comme bases de départ dans ces répertoires.
  3. Utiliser `ProjectMetadataManager.create()` pour générer le fichier `project-metadata.yaml` contenant les configurations d'agents.
  4. Créer un fichier `timeline-events.jsonl` initial contenant l'événement de création du projet.

### 2. Phase 1-2 : Choix de Tâche et Dossier de Mission
* **Comportement Actuel :**
  Le système lit le prompt brut dans le catalogue de prompts du framework. Il n'associe pas les règles ou les compétences spécifiques requises pour la tâche.
* **Problème :**
  Le développeur IA ne reçoit qu'un prompt standard, l'obligeant à chercher lui-même les règles dans le répertoire global, ce qui augmente le risque d'hallucination ou de non-respect de l'architecture.
* **Remède :**
  Implémenter un service de compilation de mission :
  ```python
  def generate_mission_dossier(self, project_name: str, task_id: str) -> str:
      # 1. Lire la tâche dans phases.md (objectifs, critères d'acceptation)
      # 2. Récupérer les règles applicables dans rules/ (ex: architecture, standards de code)
      # 3. Récupérer les compétences requises dans skills/
      # 4. Écrire le fichier Markdown 'ai-governance/missions/mission-{task_id}.md'
      # 5. Mettre à jour status.md avec le chemin du dossier de mission
  ```

### 3. Phase 3 & 4 : Exécution, Validation et Intégration Git
* **Comportement Actuel :**
  La validation du workflow se fait en vérifiant si la chaîne `Validation - State` dans `status.md` est égale à `REVIEW_APPROVED` ou `VALIDATED`. Il n'y a aucun bouton "Approuver" ou "Rejeter" dans l'UI ; la transition doit être forcée par modification manuelle du fichier ou par un script externe. L'intégration Git est totalement inexistante.
* **Problème :**
  Le workflow n'est pas fluide. L'utilisateur doit manipuler les fichiers texte pour faire avancer le système, et la synchronisation avec GitHub se fait entièrement à la main, ce qui viole le principe d'un système d'exploitation de workflow automatisé.
* **Remède :**
  1. **Ajouter les boutons d'approbation dans l'UI :**
     Relier deux nouveaux slots dans `main_window.py` à des boutons "Approve" / "Reject" dans le panneau de contrôle de workflow.
  2. **Implémenter Git/GitHub Connector dans le Core :**
     Créer une classe `GitManager` sous `orchestrator/core/` utilisant `subprocess` ou `GitPython` pour :
     * Créer une branche à l'initialisation de la tâche : `git checkout -b feature/task-{id}`.
     * Commit et push les fichiers de code validés (en excluant `ai-governance/` et `requirements/` via le `.gitignore` généré à la Phase 0).
     * Créer automatiquement une Pull Request sur GitHub lors de la validation.

---

## Recommandation de Priorité

Pour aligner le code avec ce scénario, les chantiers doivent être implémentés dans l'ordre suivant :
1. **Étape 1 : Scaffolding d'Initialisation (Phase 0)** — Compléter `create_project` pour automatiser la gouvernance.
2. **Étape 2 : Actions d'Approbation/Rejet** — Ajouter les méthodes et boutons d'approbation pour éviter l'édition manuelle de `status.md`.
3. **Étape 3 : Compilation des Missions** — Automatiser la génération des dossiers de mission.
4. **Étape 4 : Connecteur Git/GitHub** — Automatiser le versionnement et les PRs.
