# evergreen-valley

Modpack pour **Stardew Valley** (SMAPI), hébergé sur l'organisation [nexolud](https://github.com/nexolud).

## Prérequis

- [Stardew Valley](https://www.stardewvalley.net/)
- [SMAPI](https://smapi.io/) (dernière version stable)
- [Task](https://taskfile.dev/) (optionnel, pour les tâches utilitaires)
- Git avec support des submodules

## Installation

```bash
git clone --recurse-submodules https://github.com/nexolud/evergreen-valley.git
```

Puis copier le contenu du dossier `mods/` (à venir) dans le dossier `Mods/` de Stardew Valley.

## Structure

```
evergreen-valley/
├── mods/          # Mods du pack (à venir)
├── config/        # Configurations (à venir)
├── taskfiles/     # Submodule koromerzhin/taskfiles (tâches Task)
├── Taskfile.yml   # Tâches du projet
├── README.md
└── LICENSE
```

## Contribution

Modèle **git-flow** : branche `main` (production) + `develop` (intégration).

- Nouvelle fonctionnalité : `git checkout -b feature/<nom> develop`
- Correction : `git checkout -b hotfix/<nom> main`
- Release : `git checkout -b release/<version> develop`

## Licence

[MIT](./LICENSE)