"""Envoi d'une version signee vers un depot GitHub public. Utilise par publier.py.

Chaque version a sa propre publication (Release) et sa propre etiquette : v0.29.1, v0.29.2...
Tout est envoye dans un brouillon, invisible, puis relu. Il devient public d'un seul coup : une
coupure ne montre jamais une version incomplete, et relancer la commande reprend le brouillon.
Une version publiee et son etiquette ne sont jamais modifiees. Le jeton n'est ni garde ni affiche.
"""

import hashlib
import json
import time
import urllib.error
import urllib.request
from urllib.parse import quote

API, UPLOADS, SITE = "https://api.github.com", "https://uploads.github.com", "https://github.com"
SUMS = "SHA256SUMS.txt"


class DepotError(Exception):
    pass


class _KeepSecret(urllib.request.HTTPRedirectHandler):
    """Un renvoi vers un autre serveur n'emporte pas le jeton."""

    def redirect_request(self, *args):
        new = super().redirect_request(*args)
        if new:
            new.remove_header("Authorization")
        return new


class Depot:
    def __init__(self, name: str, token: str, api=API, uploads=UPLOADS, site=SITE):
        self.name, self._token = name, token
        self.api, self.uploads, self.site = api, uploads, site
        self._open = urllib.request.build_opener(_KeepSecret).open

    def _ask(self, method: str, url: str, body=None, kind="application/json", size=None,
             accept="application/vnd.github+json", absent=False):
        request = urllib.request.Request(url, method=method, data=body, headers={
            "Accept": accept, "User-Agent": "publication", "X-GitHub-Api-Version": "2022-11-28"})
        if self._token:                 # sans jeton : lecture publique seulement
            request.add_header("Authorization", f"Bearer {self._token}")
        if body is not None:
            request.add_header("Content-Type", kind)
            request.add_header("Content-Length", str(size if size is not None else len(body)))
        try:
            with self._open(request, timeout=900) as answer:
                data = answer.read()
        except urllib.error.HTTPError as exc:
            if absent and exc.code == 404:
                return None
            reason = {401: "jeton refuse ou expire", 403: "droits insuffisants",
                      404: "introuvable, ou jeton sans acces a ce depot"}.get(exc.code, "")
            raise DepotError(f"GitHub repond {exc.code} {reason} ({method} "
                             f"{url.split('?')[0]})") from exc
        except OSError as exc:
            raise DepotError(f"GitHub ne repond pas : {exc}. Relancez la commande, elle "
                             "reprendra") from exc
        return data if accept == "application/octet-stream" else json.loads(data or b"null")

    def _json(self, method: str, path: str, content=None, absent=False):
        body = None if content is None else json.dumps(content).encode()
        return self._ask(method, f"{self.api}/repos/{self.name}{path}", body, absent=absent)

    def prepare(self, tag: str) -> bool:
        """Vrai si cette version est deja publique. Sinon, l'etiquette doit etre libre."""
        self.tag, self.draft = tag, None
        found = self._json("GET", "")
        if found["full_name"].lower() != self.name.lower():
            raise DepotError("ce depot a ete renomme ou deplace")
        if found["private"]:
            raise DepotError("ce depot est prive : les appareils ne pourraient rien telecharger")
        mine = [r for r in self._all("/releases") if r["tag_name"] == tag]
        if any(not r["draft"] for r in mine):
            return True
        if self._json("GET", f"/git/ref/tags/{tag}", absent=True) is not None:
            raise DepotError(f"l'etiquette {tag} existe deja. Une etiquette n'est jamais "
                             "reutilisee : augmentez le numero de version")
        self.draft = mine[0] if mine else None
        return False

    def _all(self, path: str) -> list:
        found, page = [], 1
        while some := self._json("GET", f"{path}?per_page=100&page={page}"):
            found += some
            page += 1
        return found

    def latest(self, name: str) -> bytes | None:
        """Un fichier de la derniere version publique."""
        release = self._json("GET", "/releases/latest", absent=True)
        asset = next((a for a in (release or {}).get("assets", []) if a["name"] == name), None)
        if release and not asset:
            raise DepotError(f"la derniere publication ({release['tag_name']}) ne contient pas "
                             f"{name} : les appareils ne trouvent plus rien. Corrigez-la d'abord")
        return self._read(asset) if asset else None

    def _read(self, asset: dict) -> bytes:
        return self._ask("GET", f"{self.api}/repos/{self.name}/releases/assets/{asset['id']}",
                         accept="application/octet-stream")

    def start(self, title: str, text: str) -> None:
        content = {"tag_name": self.tag, "target_commitish": "main", "name": title, "body": text,
                   "draft": True}
        self.draft = (self._json("PATCH", f"/releases/{self.draft['id']}", content) if self.draft
                      else self._json("POST", "/releases", content))

    def put(self, name: str, body, size: int, sha256: str) -> bool:
        """Dans le brouillon, puis relu. Faux si ce contenu exact y est deja."""
        assets = self._all(f"/releases/{self.draft['id']}/assets")
        there = next((a for a in assets if a["name"] == name), None)
        if there and there["state"] == "uploaded" and self._same(there, sha256):
            return False
        if there:
            self._json("DELETE", f"/releases/assets/{there['id']}")
        made = self._ask("POST", f"{self.uploads}/repos/{self.name}/releases/{self.draft['id']}"
                         f"/assets?name={quote(name)}", body, "application/octet-stream", size)
        if not self._same(made, sha256):
            raise DepotError(f"{name} differe une fois envoye. Rien n'est public : relancez la "
                             "commande")
        return True

    def _same(self, asset: dict, sha256: str) -> bool:
        return hashlib.sha256(self._read(asset)).hexdigest() == sha256

    def reveal(self, names: set) -> None:
        there = {a["name"] for a in self._all(f"/releases/{self.draft['id']}/assets")}
        if there != names:
            raise DepotError(f"le brouillon contient autre chose que prevu : {there ^ names}")
        self._json("PATCH", f"/releases/{self.draft['id']}",
                   {"draft": False, "prerelease": False, "make_latest": "true"})

    # --- comme un appareil : adresse publique, sans jeton

    def public(self, path: str) -> bytes:
        request = urllib.request.Request(f"{self.site}/{self.name}/releases/{path}",
                                         headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=900) as answer:
            return answer.read()

    def wait_for(self, name: str, sha256: str, latest=False, pause=3.0, tries=40) -> None:
        where = "latest/download" if latest else f"download/{self.tag}"
        for _ in range(tries):
            try:
                if hashlib.sha256(self.public(f"{where}/{quote(name)}")).hexdigest() == sha256:
                    return
            except OSError:
                pass
            time.sleep(pause)
        raise DepotError(f"{name} est publie, mais l'adresse publique ne le montre pas encore. "
                         "Attendez quelques minutes, puis relancez la commande pour verifier")
