"""YouTube-link(s) opslaan als mp3, en desgewenst meteen omzetten naar tekst.

Gebruik:
  python -m meelezen.youtube_mp3                -> vraagt om een link
  python -m meelezen.youtube_mp3 <link> ...     -> deze links
  python -m meelezen.youtube_mp3 <link> --tekst -> ook uitschrijven

Alleen voor het eigen kanaal van de kerk, of met toestemming van de eigenaar.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlparse

BASIS = Path(__file__).resolve().parent.parent


def is_youtube_link(link: str) -> bool:
    try:
        u = urlparse(link)
        host = (u.hostname or "").lower()
    except ValueError:
        return False
    return u.scheme in ("http", "https") and (
        host == "youtu.be" or host == "youtube.com" or host.endswith(".youtube.com"))


def doelmap() -> Path:
    """Dezelfde map als mp3-omzetten.bat: <opslag>/youtube, anders opnames/youtube."""
    try:
        from .config import laad
        opslag = laad().opslag
        if opslag:
            map_ = opslag / "youtube"
            map_.mkdir(parents=True, exist_ok=True)
            return map_
    except Exception as e:
        print(f"De opslagmap uit config.toml is niet bruikbaar ({e}).")
    map_ = BASIS / "opnames" / "youtube"
    map_.mkdir(parents=True, exist_ok=True)
    return map_


def vind_programmas():
    """Net via winget geinstalleerde programma's (ffmpeg, deno) ook vinden zonder opnieuw aan te melden."""
    lokaal = os.environ.get("LOCALAPPDATA")
    if lokaal:
        links = Path(lokaal) / "Microsoft" / "WinGet" / "Links"
        if links.is_dir():
            os.environ["PATH"] = os.environ.get("PATH", "") + os.pathsep + str(links)


def download(link: str, map_: Path) -> Path | None:
    with tempfile.TemporaryDirectory() as tmp:
        lijst = Path(tmp) / "pad.txt"
        r = subprocess.run([
            sys.executable, "-m", "yt_dlp", "--no-playlist", "--windows-filenames",
            "--match-filters", "!is_live & live_status!=?is_upcoming",
            "-x", "--audio-format", "mp3", "--audio-quality", "0",
            "--print-to-file", "after_move:filepath", str(lijst),
            "-o", str(map_).replace("%", "%%") + os.sep + "%(upload_date>%Y-%m-%d,release_date>%Y-%m-%d|onbekend)s %(title).80B.%(ext)s",
            "--", link])
        paden = lijst.read_text(encoding="utf-8").splitlines() if lijst.exists() else []
    if r.returncode == 0 and paden and Path(paden[-1]).exists():
        return Path(paden[-1])
    if r.returncode == 0:
        print("\nNiets gedownload. Is de uitzending nog bezig of nog niet begonnen? Probeer het na afloop opnieuw.")
    else:
        print("\nDownloaden mislukt. De reden staat hierboven bij ERROR.")
    return None


def main() -> int:
    p = argparse.ArgumentParser(description="YouTube-link opslaan als mp3")
    p.add_argument("links", nargs="*")
    p.add_argument("--tekst", action="store_true", help="ook omzetten naar tekst")
    a = p.parse_args()

    vind_programmas()
    if not shutil.which("ffmpeg"):
        print("ffmpeg ontbreekt: voer installeren.bat opnieuw uit.")
        return 1

    vragen = not a.links
    links = a.links
    if vragen:
        print("YouTube naar MP3")
        print("Alleen voor het eigen kanaal van de kerk, of met toestemming van de eigenaar.\n")
        links = input("Plak een of meer YouTube-links (met een spatie ertussen) en druk op Enter:\n> ").split()
    links = [l.strip("\"'<>") for l in links]

    klaar: list[Path] = []
    fouten = 0
    map_ = doelmap() if links else None
    for link in links:
        if not is_youtube_link(link):
            print(f"\nGeen geldige YouTube-link, overgeslagen: {link}")
            fouten += 1
            continue
        print(f"\n{link}")
        pad = download(link, map_)
        if pad:
            klaar.append(pad)
        else:
            fouten += 1

    if not klaar:
        print("\nEr is geen mp3 opgeslagen.")
        return 1
    print("\nOpgeslagen:")
    for pad in klaar:
        print(f"  {pad}")

    tekst = a.tekst
    if vragen and not tekst:
        tekst = input("\nOok omzetten naar tekst? Dit kan lang duren. (j/n): ").strip().lower() in ("j", "ja")
    if tekst:
        r = subprocess.run([sys.executable, "-m", "meelezen.omzetten", *map(str, klaar)], cwd=BASIS)
        fouten += r.returncode != 0
    if vragen and hasattr(os, "startfile"):
        os.startfile(map_)      # map openen in de Verkenner
    return 1 if fouten else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyboardInterrupt, EOFError):
        print("\nGestopt.")
        sys.exit(1)
