#!/usr/bin/env python3
"""Télécharge les mods Stardew Valley depuis Nexus Mods.

Lit une liste d'IDs de mods (JSON) dans mods.json, interroge l'API Nexus
pour récupérer le dernier fichier de chaque mod, le télécharge dans
download/ puis l'extrait dans mods/.

Variables d'environnement :
  NEXUS_API_KEY   clé API Nexus (obligatoire)
  MODS_MANIFEST   chemin du manifest (défaut: mods.json)
  DOWNLOAD_DIR    dossier de téléchargement (défaut: download)
  MODS_DIR        dossier d'extraction (défaut: mods)
  FORCE           "1" pour re-télécharger même si présent
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

GAME = "stardewvalley"
API_BASE = "https://api.nexusmods.com/v1"


def api_request(path, api_key):
    url = API_BASE + path
    req = urllib.request.Request(
        url,
        headers={
            "apikey": api_key,
            "Accept": "application/json",
            "User-Agent": "evergreen-valley-mod-downloader/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode())


def find_existing_archive(download_dir, mid, name):
    """Cherche une archive déjà téléchargée pour ce mod (nommage variable)."""
    candidates = sorted(list(download_dir.glob("*.zip")) + list(download_dir.glob("*.7z")))
    for c in candidates:
        low = c.name.lower()
        if low.startswith(f"{mid}_") or f"-{mid}-" in low or f" {mid} " in low:
            return c
        if name and name.lower().replace(" ", "") in low.replace(" ", ""):
            return c
    return None


def pick_latest_file(files):
    mains = [f for f in files if str(f.get("category_name", "")).upper() == "MAIN"]
    pool = mains or files
    return max(pool, key=lambda f: (f.get("uploaded_timestamp", 0) or 0, f.get("file_id", 0) or 0))


def download(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": "evergreen-valley-mod-downloader/1.0"})
    with urllib.request.urlopen(req, timeout=300) as resp, open(dest, "wb") as out:
        shutil.copyfileobj(resp, out)


def _extract_to_temp(archive, tmp):
    name = archive.name.lower()
    if name.endswith(".zip"):
        with zipfile.ZipFile(archive) as z:
            z.extractall(tmp)
    elif name.endswith(".7z"):
        subprocess.run(["7z", "x", str(archive), f"-o{tmp}", "-y"], check=True, stdout=subprocess.DEVNULL)
    else:
        raise ValueError(f"format non supporté: {archive.name}")


def extract(archive, dest):
    """Extrait dans dest uniquement les dossiers contenant un manifest.json (mod SMAPI)."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        _extract_to_temp(archive, tmp)
        # Chercher les dossiers contenant manifest.json
        manifests = list(tmp.rglob("manifest.json"))
        if manifests:
            for m in manifests:
                mod_dir = m.parent
                if mod_dir == tmp:
                    # manifest.json à la racine de l'archive : créer un dossier dédié
                    try:
                        mod_name = json.loads(m.read_text()).get("Name") or archive.stem
                    except Exception:
                        mod_name = archive.stem
                    folder_name = "".join(c for c in mod_name if c.isalnum() or c in "-_ ").strip() or archive.stem
                    mod_dir = tmp / folder_name
                    mod_dir.mkdir(exist_ok=True)
                    # déplacer le contenu de tmp dans ce dossier
                    for item in tmp.iterdir():
                        if item == mod_dir:
                            continue
                        shutil.move(str(item), str(mod_dir / item.name))
                target = dest / mod_dir.name
                if target.exists():
                    shutil.rmtree(target)
                shutil.copytree(mod_dir, target)
        else:
            # Pas de manifest.json : extraire tel quel (fallback)
            for item in tmp.iterdir():
                target = dest / item.name
                if item.is_dir():
                    if target.exists():
                        shutil.rmtree(target)
                    shutil.copytree(item, target)
                else:
                    shutil.copy2(item, target)


def extract_all(download_dir, mods_dir):
    archives = sorted(list(download_dir.glob("*.zip")) + list(download_dir.glob("*.7z")))
    if not archives:
        print(f"❌ Aucune archive dans {download_dir}/")
        return
    ok = err = 0
    for archive in archives:
        print(f"📦 {archive.name} ...")
        try:
            extract(archive, mods_dir)
            print(f"   ✅ extrait")
            ok += 1
        except Exception as e:
            print(f"   ❌ {e}")
            err += 1
    print("")
    print(f"📊 {ok} extraite(s), {err} erreur(s)")


def main():
    if "--extract-only" in sys.argv:
        download_dir = Path(os.environ.get("DOWNLOAD_DIR", "download"))
        mods_dir = Path(os.environ.get("MODS_DIR", "mods"))
        download_dir.mkdir(parents=True, exist_ok=True)
        mods_dir.mkdir(parents=True, exist_ok=True)
        extract_all(download_dir, mods_dir)
        return

    api_key = os.environ.get("NEXUS_API_KEY", "").strip()
    delay = float(os.environ.get("DOWNLOAD_DELAY", "1.0"))
    manual = os.environ.get("MANUAL_PAUSE", "").lower() in ("1", "true", "yes") or "--manual" in sys.argv
    if not api_key:
        print("❌ NEXUS_API_KEY manquant (export NEXUS_API_KEY=...)")
        sys.exit(1)

    manifest = Path(os.environ.get("MODS_MANIFEST", "mods.json"))
    download_dir = Path(os.environ.get("DOWNLOAD_DIR", "download"))
    mods_dir = Path(os.environ.get("MODS_DIR", "mods"))
    force = os.environ.get("FORCE", "").lower() in ("1", "true", "yes")

    if not manifest.exists():
        print(f"❌ Manifest introuvable: {manifest}")
        sys.exit(1)

    raw = json.loads(manifest.read_text())
    if not isinstance(raw, list):
        print("❌ Le manifest doit être une liste de mods")
        sys.exit(1)

    # Supporte deux formats : [123, 456] ou [{"id": 123, "name": "..."}]
    mods = []
    for item in raw:
        if isinstance(item, int):
            mods.append({"id": item, "name": None})
        elif isinstance(item, dict) and "id" in item:
            mods.append({"id": int(item["id"]), "name": item.get("name")})
        else:
            print(f"❌ entrée invalide dans le manifest: {item}")
            sys.exit(1)

    download_dir.mkdir(parents=True, exist_ok=True)
    mods_dir.mkdir(parents=True, exist_ok=True)

    downloaded = skipped = errors = 0
    for mod in mods:
        mid = mod["id"]
        label = f"{mod['name']} ({mid})" if mod.get("name") else str(mid)
        print(f"⬇️  Mod {label} ...")
        try:
            data = api_request(f"/games/{GAME}/mods/{mid}/files", api_key)
            files = data.get("files", []) if isinstance(data, dict) else []
            if not files:
                print("  ❌ aucun fichier disponible")
                errors += 1
                continue
            f = pick_latest_file(files)
            fid = f.get("file_id")
            archive_name = f.get("file_name") or f.get("name") or f"mod-{mid}-{fid}.zip"
            archive_name = os.path.basename(str(archive_name))
            dest = download_dir / f"{mid}_{archive_name}"

            # Archive déjà présente (nommage variable, ex. téléchargement manuel) ?
            if not force:
                existing = find_existing_archive(download_dir, mid, mod.get("name"))
                if existing is not None:
                    dest = existing

            if dest.exists() and not force:
                print(f"  ⏭️  déjà présent: {dest.name}")
                skipped += 1
            else:
                manual_url = f"https://www.nexusmods.com/{GAME}/mods/{mid}?tab=files&file_id={fid}"
                try:
                    links = api_request(f"/games/{GAME}/mods/{mid}/files/{fid}/download_link", api_key)
                except urllib.error.HTTPError as e:
                    body = e.read().decode(errors="replace")
                    if e.code == 403 and "premium" in body.lower():
                        print("  ⚠️  téléchargement API réservé aux comptes Premium.")
                        print(f"     Télécharge manuellement puis place l'archive dans {download_dir}/ :")
                        print(f"     {manual_url}")
                        errors += 1
                        continue
                    print(f"  ❌ HTTP {e.code}: {e.reason}")
                    errors += 1
                    continue
                if isinstance(links, dict):
                    links = [links]
                if not links:
                    print("  ❌ aucun lien de téléchargement")
                    errors += 1
                    continue
                uri = links[0].get("uri") or links[0].get("URL") or links[0].get("url")
                if not uri:
                    print("  ❌ lien invalide")
                    errors += 1
                    continue
                try:
                    download(uri, dest)
                except Exception as e:
                    print(f"  ❌ échec du téléchargement: {e}")
                    dest.unlink(missing_ok=True)
                    errors += 1
                    continue
                if not dest.exists() or dest.stat().st_size == 0:
                    print("  ❌ fichier vide")
                    dest.unlink(missing_ok=True)
                    errors += 1
                    continue
                print(f"  ✅ téléchargé: {dest.name}")
                downloaded += 1

            # Extraction de l'archive si présente
            if dest.exists():
                try:
                    extract(dest, mods_dir)
                    print(f"  📦 extrait dans {mods_dir}/")
                except Exception as e:
                    print(f"  ⚠️  extraction échouée: {e}")

            # Fichiers optionnels (catégorie OPTIONAL, id 3) uniquement — pas les old/misc/archived
            optional_files = [ff for ff in files if str(ff.get("category_name", "")).upper() == "OPTIONAL" or ff.get("category_id") == 3]
            if optional_files:
                print(f"  📎 {len(optional_files)} fichier(s) optionnel(s) disponible(s) :")
                if len(optional_files) <= 15:
                    for off in optional_files:
                        print(f"     - {off.get('name')} (id {off.get('file_id')})")
                else:
                    print(f"     (trop nombreux pour tout lister)")
                print(f"     Page des fichiers : https://www.nexusmods.com/{GAME}/mods/{mid}?tab=files")
                want = os.environ.get("DOWNLOAD_OPTIONAL", "").lower() in ("1", "true", "yes")
                if not want and sys.stdin.isatty():
                    try:
                        ans = input("     Télécharger les optionnels ? [o/N] ").strip().lower()
                        want = ans in ("o", "oui", "y", "yes")
                    except EOFError:
                        want = False
                if want:
                    for off in optional_files:
                        ofid = off.get("file_id")
                        oname = off.get("file_name") or off.get("name") or f"optional-{ofid}.zip"
                        oname = os.path.basename(str(oname))
                        odest = download_dir / f"{mid}_optional_{ofid}_{oname}"
                        omanual = f"https://www.nexusmods.com/{GAME}/mods/{mid}?tab=files&file_id={ofid}"
                        if odest.exists() and not force:
                            print(f"     ⏭️  déjà présent: {odest.name}")
                        else:
                            try:
                                olinks = api_request(f"/games/{GAME}/mods/{mid}/files/{ofid}/download_link", api_key)
                                if isinstance(olinks, dict):
                                    olinks = [olinks]
                                ouri = olinks[0].get("uri") if olinks else None
                                if not ouri:
                                    print("     ❌ aucun lien")
                                    errors += 1
                                    continue
                                download(ouri, odest)
                                if odest.exists() and odest.stat().st_size > 0:
                                    print(f"     ✅ téléchargé: {odest.name}")
                                    downloaded += 1
                                else:
                                    print("     ❌ fichier vide")
                                    odest.unlink(missing_ok=True)
                                    errors += 1
                                    continue
                            except urllib.error.HTTPError as e:
                                body = e.read().decode(errors="replace")
                                if e.code == 403 and "premium" in body.lower():
                                    if len(optional_files) <= 15:
                                        print("     ⚠️  Premium requis. Télécharge manuellement :")
                                        print(f"        {omanual}")
                                else:
                                    print(f"     ❌ HTTP {e.code}")
                                errors += 1
                                continue
                        if odest.exists():
                            try:
                                extract(odest, mods_dir)
                                print(f"     📦 extrait")
                            except Exception as e:
                                print(f"     ⚠️  extraction échouée: {e}")
        except urllib.error.HTTPError as e:
            print(f"  ❌ HTTP {e.code}: {e.reason}")
            errors += 1
        except Exception as e:
            print(f"  ❌ erreur: {e}")
            errors += 1
        finally:
            time.sleep(delay)
            if manual:
                try:
                    input("   ⏸️  Appuyez sur Entrée pour continuer...")
                except EOFError:
                    pass

    print("")
    print("📊 Résumé :")
    print(f"  ✅ Téléchargés: {downloaded}")
    print(f"  ⏭️  Ignorés: {skipped}")
    print(f"  ❌ Erreurs: {errors}")


def _self_test():
    files = [
        {"file_id": 1, "category_name": "OLD", "uploaded_timestamp": 100, "file_name": "a.zip"},
        {"file_id": 2, "category_name": "MAIN", "uploaded_timestamp": 50, "file_name": "b.zip"},
        {"file_id": 3, "category_name": "MAIN", "uploaded_timestamp": 200, "file_name": "c.zip"},
    ]
    assert pick_latest_file(files)["file_id"] == 3
    assert pick_latest_file([{"file_id": 5, "category_name": "OLD", "uploaded_timestamp": 1, "file_name": "x.zip"}])["file_id"] == 5
    print("✅ self-test ok")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        _self_test()
    else:
        main()
