"""Met en ligne une version deja signee. Execute par GitHub quand l'utilisateur appuie sur
« Run workflow » (scripts/releases/publier.yml) ; depose dans ATLAS-Releases avec depot.py et
cles.json. Ne signe rien et ne connait aucune cle privee : sans signature valable, il refuse.
Bibliotheque standard et openssl seulement.
"""

import base64
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import depot

INDEX, CONTEXT = "atlas-versions.json", b"ATLAS-versions-1\n"
DER = bytes.fromhex("302a300506032b6570032100")     # entete d'une cle publique Ed25519


def number(version: str) -> tuple:
    return tuple(int(x) for x in version.split("."))


def _signed(data: bytes, signature: bytes, public: bytes) -> bool:
    with tempfile.TemporaryDirectory() as place:
        paths = [Path(place) / n for n in ("cle", "signature", "contenu")]
        for path, content in zip(paths, (DER + public, signature, data), strict=True):
            path.write_bytes(content)
        return subprocess.run(["openssl", "pkeyutl", "-verify", "-pubin", "-keyform", "DER",
            "-inkey", paths[0], "-rawin", "-sigfile", paths[1], "-in", paths[2]],
            capture_output=True).returncode == 0


def content(data: bytes, keys: list) -> dict:
    envelope = json.loads(data)
    inside = base64.b64decode(envelope["contenu"], validate=True)
    if not any(_signed(CONTEXT + inside, base64.b64decode(s["valeur"]), base64.b64decode(k))
               for s in envelope["signatures"] for k in keys):
        raise depot.DepotError("la liste n'est pas signee par une cle de THÉMIS")
    return json.loads(inside)


def examine(folder: Path, version: str, keys: list) -> tuple[dict, dict]:
    """Liste signee et empreintes des quatre fichiers. Erreur au moindre ecart."""
    names = {f"ATLAS-{version}-windows.zip", f"ATLAS-{version}-android.apk", INDEX, depot.SUMS}
    there = {p.name for p in folder.iterdir() if p.name != ".git"}
    if there != names:
        raise depot.DepotError(f"fichiers inattendus ou manquants : {sorted(there ^ names)}")
    found = {n: hashlib.sha256((folder / n).read_bytes()).hexdigest() for n in sorted(names)}
    index = content((folder / INDEX).read_bytes(), keys)
    mine = {r["fichier"]: (r["sha256"], r["taille"]) for r in index["versions"]
            if r["version"] == version}
    if mine != {n: (found[n], (folder / n).stat().st_size) for n in names - {INDEX, depot.SUMS}}:
        raise depot.DepotError("les paquets ne correspondent pas a la liste signee")
    if any(number(r["version"]) > number(version) for r in index["versions"]):
        raise depot.DepotError("la liste annonce une version plus recente")
    lines = set((folder / depot.SUMS).read_text().splitlines())
    if lines != {f"{found[n]}  {n}" for n in names - {depot.SUMS}}:
        raise depot.DepotError(f"{depot.SUMS} ne correspond pas aux fichiers")
    return index, found


def notes(version: str, releases: list) -> str:
    """Texte de la page, tire de la liste signee."""
    mine = [r for r in releases if r["version"] == version]
    said = [f"## THÉMIS {version} ({mine[0]['date']})\n"]
    for language in ("fr", "en"):
        said += [f"- {x}" for x in mine[0]["nouveautes"].get(language, [])] + [""]
    said += [f"`{r['fichier']}` : {r['taille'] / 1024**2:.1f} Mo, SHA-256 `{r['sha256']}`  "
             for r in mine]
    return "\n".join(said) + "\n"


def run(version: str, folder: Path, to: depot.Depot, keys: list, pause=3.0) -> None:
    index, files = examine(folder, version, keys)
    if not to.prepare(f"v{version}"):
        if old := to.latest(INDEX):
            before = content(old, keys)
            if before["numero"] >= index["numero"] or any(
                    number(r["version"]) >= number(version) for r in before["versions"]):
                raise depot.DepotError("une version aussi recente est deja publiee")
            kept = {(r["version"], r["plateforme"]) for r in index["versions"]}
            last = max((r["version"] for r in before["versions"]), key=number)
            if not {(last, "windows"), (last, "android")} <= kept:
                raise depot.DepotError(f"la liste oublie la version precedente, {last}")
        to.start(f"THÉMIS {version}", notes(version, index["versions"]))
        for name, sha256 in files.items():
            with open(folder / name, "rb") as f:
                to.put(name, f, (folder / name).stat().st_size, sha256)
            print(name, ": envoye et relu", flush=True)
        to.reveal(set(files))
    for name, sha256 in files.items():
        to.wait_for(name, sha256, pause=pause)
    to.wait_for(INDEX, files[INDEX], latest=True, pause=pause)
    print(f"v{version} est publique et relue en ligne.")


def rehearse(folder: Path, to: depot.Depot, keys: list) -> None:
    """Aucune version en attente : controle celle qui est en ligne, sans rien ecrire."""
    try:
        version = max(
            (r["version"] for r in content(to.public(f"latest/download/{INDEX}"), keys)["versions"]),
            key=number)
        for name in (f"ATLAS-{version}-windows.zip", f"ATLAS-{version}-android.apk", INDEX,
                     depot.SUMS):
            (folder / name).write_bytes(to.public(f"download/v{version}/{name}"))
    except OSError as exc:
        raise depot.DepotError(f"lecture impossible : {exc}") from exc
    examine(folder, version, keys)
    print(f"Aucune version en attente : rien n'a ete publie. v{version}, en ligne, est conforme.")


if __name__ == "__main__":
    try:
        given = json.loads(Path(__file__).with_name("cles.json").read_text(encoding="utf-8"))
        keys, folder = [k["publique"] for k in given["cles"]], Path(sys.argv[2])
        if sys.argv[1]:
            run(sys.argv[1], folder, depot.Depot(sys.argv[3], os.environ["GH_TOKEN"]), keys)
        else:
            rehearse(folder, depot.Depot(sys.argv[3], ""), keys)
    except (depot.DepotError, OSError, KeyError, ValueError) as exc:
        sys.exit(f"ERREUR : {exc}")
