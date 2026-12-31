# Instructions GitHub Copilot : GoldorakGo (Pinball) sous MPF 0.81, CobraPin et Godot 4.8 (GMC)

Ce projet est une machine de flipper pilotée par **Mission Pinball Framework (MPF) 0.81.0** pour la logique matérielle et les règles de jeu, et **Godot 4.8** avec l'extension **MPF-GMC (Godot Media Controller)** pour l'affichage, les animations et l'audio.

Environnement :
- MPF : 0.81.0
- Python : 3.12.8
- Godot : 4.8 stable
- MPF-GMC : 1.1.0.dev0
- Matériel cible : CobraPin V2.02 et satellite V1.01
- Système : Windows 11

---

## 0. Architecture du projet

- **Nom du projet** : GoldorakGo.
- **Dépôt GitHub** : `https://github.com/FrankLaudun/GoldorakGo`
- **Dossier local** : `C:\Users\frank\Documents\GoldorakGo`
- **Environnement Python** : `C:\Users\frank\mpf081-env`
- **Structure existante** : respecter impérativement l'arborescence déjà en place dans le dépôt. Ne pas créer de dossiers en doublon.
- **Racine MPF** : racine du projet GoldorakGo.
- **Racine Godot** : respecter l'emplacement réel du projet Godot existant.
- **Fichier de configuration principal** : `config/config.yaml`.
- **Configurations complémentaires** : conserver les fichiers existants dans leur emplacement actuel.
- **Modes de jeu** : respecter l'organisation existante des dossiers `modes/`.
- **Scripts Python personnalisés** : respecter l'organisation existante.

Avant toute intervention, examiner les fichiers et dossiers concernés. Ne jamais supposer une organisation différente de celle du dépôt.

---

## 1. Matériel cible (CobraPin / OPP) et mode virtuel

- **Matériel cible** : contrôleur CobraPin V2.02 avec satellite V1.01, basé sur la plateforme OPP (Open Pinball Project).
- **Simulation** : utiliser Smart Virtual pour les développements et les tests lorsque le matériel physique n'est pas connecté.
- **Matériel réel** : les configurations doivent rester compatibles avec le matériel CobraPin.
- **Principe fondamental** : le matériel physique est la référence. Le code et les configurations GoldorakGo doivent s'adapter au matériel, jamais l'inverse.

### Règles impératives

- Ne jamais modifier le câblage ou le fonctionnement du matériel pour corriger une erreur logicielle.
- Ne jamais modifier les installations MPF, Godot ou GMC pour contourner une erreur du projet.
- Ne jamais modifier les définitions physiques des switches, bobines ou LEDs sans autorisation explicite.
- Ne jamais modifier les adresses matérielles existantes sans autorisation.
- Ne jamais modifier le comportement réel pour compenser une limitation de Smart Virtual.
- Isoler les corrections propres à la simulation afin qu'elles n'affectent pas le matériel réel.

### Adressage matériel

Respecter la convention OPP :

`<carte>-<banque>-<pin>`

Conserver strictement les adresses définies dans les configurations existantes.

Ne jamais inventer ou réattribuer une adresse physique.

### Simulation au clavier

Respecter les raccourcis clavier déjà définis dans le projet.

Ne pas modifier les commandes existantes sans nécessité et sans autorisation.

Maintenir le fonctionnement des ball devices virtuels et des mécanismes de simulation conformément à leur configuration existante.

---

## 2. Règles strictes pour MPF 0.81 (YAML et Python)

- **En-tête obligatoire** : tous les fichiers YAML de configuration et de shows concernés doivent commencer par `#config_version=6` sur la première ligne.
- Utiliser exclusivement des fonctionnalités compatibles avec MPF 0.81.0.
- Ne jamais utiliser de syntaxe ou de fonctionnalités provenant d'anciennes versions de MPF sans vérifier leur compatibilité.
- **MPF-MC Legacy** : ne pas utiliser les anciennes sections de configuration MPF-MC (`slides:`, `widgets:`, `display:`, `images:`, `videos:`, `sounds:`) pour gérer l'affichage et l'audio.
- L'aspect visuel, les animations et l'audio sont gérés côté Godot via GMC.
- **Communication avec Godot** :
  - Utiliser les mécanismes MPF-GMC existants.
  - Respecter les systèmes `slide_player:` et `widget_player:` lorsqu'ils sont appropriés et compatibles avec la version installée.
  - Transmettre les paramètres dynamiques conformément aux mécanismes existants.
  - Utiliser les événements MPF pour synchroniser les animations et les sons côté Godot.
- **Code personnalisé Python** :
  - Utiliser Python 3.12.8.
  - Respecter la compatibilité avec cette version.
  - Utiliser `custom_code:` dans `config/config.yaml`.
  - Ne jamais utiliser `scriptlets:`.
  - Respecter les API et les signatures réellement disponibles dans MPF 0.81.0.
- **Conventions de nommage MPF** :
  - Switches : `s_<nom>`.
  - Bobines : `c_<nom>`.
  - Lumières : `l_<nom>`.
  - Événements personnalisés : `ev_<nom>` ou `<mode>_<action>`.
  - Utiliser `snake_case` pour les identifiants.

Ne jamais inventer une option YAML, un événement MPF, un paramètre ou une méthode Python.

---

## 3. Règles strictes pour Godot 4.8 et MPF-GMC (GDScript)

### GDScript

- Utiliser exclusivement la syntaxe Godot 4.
- Utiliser `@onready`, `@export`, les signaux typés, `await` et le typage statique lorsque pertinent.
- Ne jamais utiliser de syntaxe Godot 3 (`yield`, `export var`, `onready var`).

### Architecture GMC

- Respecter l'autoload global `MPF` existant.
- Utiliser prioritairement les composants natifs de l'extension `mpf-gmc` lorsqu'ils répondent au besoin.
- Respecter les classes, nœuds et scripts déjà présents dans l'extension.
- Vérifier les API disponibles dans la version installée de GMC avant de les utiliser.
- Ne jamais modifier directement les fichiers de l'extension installée pour corriger un problème du projet.

### Communication MPF / Godot

- Respecter le système de communication BCP existant.
- Le serveur BCP utilise le port **5050**.
- **Ne jamais modifier ce port** dans `config.yaml` pour résoudre un problème de communication.
- Vérifier les noms exacts des événements et variables utilisés des deux côtés.
- Vérifier la compatibilité des méthodes et des paramètres avec la version installée de GMC.

### Création des scènes

- Les nouvelles scènes Godot (`.tscn`) doivent être créées manuellement par l'utilisateur dans l'éditeur Godot.
- Ne jamais demander à Copilot de générer automatiquement des scènes `.tscn`.
- Copilot peut guider l'utilisateur sur les nœuds, propriétés, signaux et scripts à créer.
- Les scripts GDScript existants peuvent être modifiés après autorisation.

---

## 4. Règles de modification du projet

- Examiner les fichiers existants avant de proposer une modification.
- Identifier précisément l'origine d'un problème avant de proposer une correction.
- Respecter les fonctionnalités déjà réalisées et validées.
- Ne jamais reconstruire une fonctionnalité déjà existante.
- Ne jamais supprimer ou réécrire du code fonctionnel sans justification.
- Ne pas effectuer de refactoring non demandé.
- Ne pas modifier des fichiers sans rapport avec le problème traité.
- Ne jamais modifier plusieurs fonctionnalités indépendantes lors d'une même intervention.
- Ne jamais modifier les configurations matérielles pour corriger un problème de programmation.

**Avant toute modification :**
1. Examiner les fichiers concernés.
2. Expliquer l'origine du problème.
3. Présenter la correction proposée.
4. Indiquer précisément les fichiers concernés.
5. Attendre l'autorisation de l'utilisateur.

Après autorisation, effectuer uniquement les modifications convenues.

---

## 5. Tests et validation

- Vérifier la syntaxe YAML et Python.
- Utiliser les tests automatisés existants lorsque cela est pertinent.
- Utiliser Smart Virtual pour les tests qui nécessitent une simulation matérielle.
- Privilégier les tests ciblés sur la fonctionnalité modifiée.
- Vérifier les événements MPF et les logs.
- Ne jamais déclarer une correction réussie sans résultat de test vérifiable.
- Ne pas modifier les tests existants sans nécessité.

Après chaque intervention, préciser :
- Les fichiers modifiés.
- Les modifications effectuées.
- Les tests exécutés.
- Les résultats obtenus.
- Les éventuels problèmes restant à résoudre.

---

## 6. Style de réponse attendu

- **Langue** : répondre en français pour les explications et les commentaires de code.
- **Identifiants techniques** : conserver les noms de fichiers, variables, événements et fonctions en anglais.
- **Conventions** : utiliser `snake_case` pour les identifiants.
- **Précision** : fournir des instructions pratiques, claires et numérotées.
- **Code** : fournir du code YAML, Python et GDScript prêt à copier lorsqu'il est demandé.
- **Explications** : indiquer précisément les fichiers concernés et les emplacements des modifications.
- **Vérification** : distinguer les éléments vérifiés des hypothèses.
- **Concision** : éviter de rappeler les bases d'installation et se concentrer sur le problème traité.

**Principe fondamental du projet : respecter le matériel réel, préserver ce qui fonctionne, examiner avant de modifier et demander l'autorisation avant toute intervention.**