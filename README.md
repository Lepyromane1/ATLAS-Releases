# THÉMIS — versions publiées

THÉMIS est le nouveau nom d'ATLAS, à partir de la version 0.29.2. Les noms des fichiers et de ce dépôt n'ont pas changé, pour que les versions déjà installées trouvent leurs mises à jour.

Ce dépôt ne sert qu'à distribuer les mises à jour de **THÉMIS** pour Windows 10 et Android. Il ne contient ni code source ni clé privée.

**[Dernière version](../../releases/latest)** · [Toutes les versions](../../releases)

Chaque version a sa propre étiquette : `v0.29.1`, puis `v0.29.2`… Une version publiée ne change plus.

| Fichier | Rôle |
|---|---|
| `ATLAS-<version>-windows.zip` | Paquet installé par THÉMIS Updater |
| `ATLAS-<version>-android.apk` | Application pour téléphone Android 64 bits (arm64) |
| `atlas-versions.json` | Liste **signée** (Ed25519) des versions : numéro, date, nouveautés, taille, empreinte, compatibilité |
| `SHA256SUMS.txt` | Empreintes, pour un contrôle à la main |

## Mettre THÉMIS à jour

- **Windows :** ouvrez THÉMIS Updater (« ATLAS Updater » avant la 0.29.2), puis **Rechercher**.
- **Android :** dans THÉMIS, **Plus > Mises à jour**.

THÉMIS refuse tout fichier dont la signature, la taille ou l'empreinte ne correspond pas. Rien n'est téléchargé ni installé sans votre accord.

`ATLAS-<version>-windows.zip` n'est pas un installateur à ouvrir soi-même : THÉMIS Updater le met en place, après une sauvegarde et un essai.
