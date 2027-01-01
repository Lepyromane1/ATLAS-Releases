# ATLAS — versions publiées

Ce dépôt ne sert qu'à distribuer les mises à jour d'**ATLAS** pour Windows 10 et Android. Il ne contient ni code source ni clé privée.

**[Dernière version](../../releases/latest)** · [Toutes les versions](../../releases)

Chaque version a sa propre étiquette : `v0.29.1`, puis `v0.29.2`… Une version publiée ne change plus.

| Fichier | Rôle |
|---|---|
| `ATLAS-<version>-windows.zip` | Paquet installé par ATLAS Updater |
| `ATLAS-<version>-android.apk` | Application pour téléphone Android 64 bits (arm64) |
| `atlas-versions.json` | Liste **signée** (Ed25519) des versions : numéro, date, nouveautés, taille, empreinte, compatibilité |
| `SHA256SUMS.txt` | Empreintes, pour un contrôle à la main |

## Mettre ATLAS à jour

- **Windows :** ouvrez ATLAS Updater, puis **Rechercher**.
- **Android :** dans ATLAS, **Plus > Mises à jour**.

ATLAS refuse tout fichier dont la signature, la taille ou l'empreinte ne correspond pas. Rien n'est téléchargé ni installé sans votre accord.

`ATLAS-<version>-windows.zip` n'est pas un installateur à ouvrir soi-même : ATLAS Updater le met en place, après une sauvegarde et un essai.
