# evergreen-valley

Modpack pour **Stardew Valley 1.6** (SMAPI), hébergé sur l'organisation [nexolud](https://github.com/nexolud).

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
├── mods/          # Mods du pack (extraits)
├── download/      # Archives téléchargées (ignoré par git)
├── mods.json      # Liste des IDs de mods Nexus à télécharger
├── scripts/       # Scripts utilitaires
├── config/        # Configurations (à venir)
├── taskfiles/     # Submodule koromerzhin/taskfiles (tâches Task)
├── Taskfile.yml   # Tâches du projet
├── README.md
└── LICENSE
```

## Mods inclus

- TimeSpeed (Nexus ID: 169)
- NPC Map Locations (Nexus ID: 239)
- CJB Cheats Menu (Nexus ID: 4)

## Téléchargement des mods

Les mods sont récupérés depuis Nexus Mods à partir de `mods.json`
(liste d'IDs de mods). Nécessite une clé API Nexus
(voir [docs/nexus-api-key.md](docs/nexus-api-key.md)) :

```bash
export NEXUS_API_KEY=xxxx
task mods:download          # télécharge + extrait
task mods:download:force    # force le re-téléchargement
```

## Contribution

Modèle **git-flow** : branche `main` (production) + `develop` (intégration).

- Nouvelle fonctionnalité : `git checkout -b feature/<nom> develop`
- Correction : `git checkout -b hotfix/<nom> main`
- Release : `git checkout -b release/<version> develop`

## Licence

[MIT](./LICENSE)