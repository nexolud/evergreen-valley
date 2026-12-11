# Récupérer et renseigner `NEXUS_API_KEY`

La clé API Nexus sert à télécharger les mods via `scripts/download_mods.py` (`task mods:download`).

## 1. Créer / se connecter à un compte Nexus

- Aller sur <https://www.nexusmods.com> et créer un compte (ou se connecter).

## 2. Générer la clé API

1. Ouvrir <https://www.nexusmods.com/users/myaccount?tab=api>.
2. Cliquer sur **Generate API Key** (ou **Request an API Key**).
3. Copier la clé affichée (format alphanumérique).

## 3. Renseigner la clé dans le projet

Dans `.env` (créé depuis `.env.example`) :

```env
NEXUS_API_KEY=ta_cle_ici
```

Ou en une commande :

```bash
export NEXUS_API_KEY=ta_cle_ici
task mods:download
```

## 4. Limitations à connaître

- **Téléchargement via API réservé aux comptes Premium.** Un compte gratuit obtient HTTP 403 sur les liens de téléchargement. Dans ce cas, `task mods:download` affiche l'URL de la page du fichier à télécharger manuellement ; place l'archive dans `download/` puis lance `task mods:extract`.
- Certains mods désactivent le téléchargement via API (auteur). Même flux manuel.
- Ne jamais committer `.env` (déjà ignoré par git).