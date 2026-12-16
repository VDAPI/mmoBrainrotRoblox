#!/usr/bin/env python3
"""Wgrywa paczke dzwiekow (Downloads\\do_wgrania) na Roblox przez Open Cloud i wpisuje ID do gry.

Uzycie (Windows, w folderze repo):
    py tools\\audio\\wgraj_dzwieki.py --user-id 123456789
Klucz API: zmienna ROBLOX_API_KEY albo skrypt zapyta (wpisywanie jest ukryte).

Co robi:
  1. bierze pliki .ogg/.mp3/.wav/.flac z folderu (domyslnie %USERPROFILE%\\Downloads\\do_wgrania),
  2. pomija te, ktore juz maja ID w src/shared/Data/AudioIds.luau (mozna przerwac i uruchomic znowu),
  3. wgrywa po kolei (najpierw bron, trafienia, quest, muzyka; potem potwory i bossowie),
  4. po kazdym pliku zapisuje AudioIds.luau (Rojo od razu wysyla to do Studio) i ids.txt w folderze paczki,
  5. z --git robi commit i push samego AudioIds.luau.
Limit Roblox: 100 wgran audio na 30 dni z weryfikacja ID (10 bez). Przy limicie skrypt staje i mowi, ile zostalo.
Biblioteka standardowa Pythona 3.9+, bez instalowania czegokolwiek.
"""
import argparse
import getpass
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid

API = "https://apis.roblox.com/assets/v1"
TYPES = {".ogg": "audio/ogg", ".mp3": "audio/mpeg", ".wav": "audio/wav", ".flac": "audio/flac"}
# kolejnosc wgrywania: co najwazniejsze najpierw (limit miesieczny)
ORDER = ["vs_w_", "vs_hit_", "vs_block", "vs_miss", "vs_ui_", "vs_fish_", "vs_gather_", "vs_mount_", "vs_boss_signal_",
         "vs_music_", "vs_mob_", "vs_boss_"]
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
IDS_FILE = os.path.join(REPO, "src", "shared", "Data", "AudioIds.luau")
ENTRY = re.compile(r'^\s*([A-Za-z0-9_]+)\s*=\s*"rbxassetid://(\d+)"', re.M)


def say(text):
    try:
        print(text, flush=True)
    except UnicodeEncodeError:
        print(text.encode("ascii", "replace").decode("ascii"), flush=True)


def read_ids():
    if not os.path.exists(IDS_FILE):
        return {}
    with open(IDS_FILE, encoding="utf-8") as f:
        return {name: num for name, num in ENTRY.findall(f.read())}


def write_ids(ids):
    with open(IDS_FILE, encoding="utf-8") as f:
        text = f.read()
    start = text.index("local AudioIds: { [string]: string } = {")
    end = text.index("\n}\n", start)
    lines = ["local AudioIds: { [string]: string } = {", "\t-- (generated: tools/audio/wgraj_dzwieki.py)"]
    for name in sorted(ids):
        lines.append(f'\t{name} = "rbxassetid://{ids[name]}",')
    new = text[:start] + "\n".join(lines) + text[end:]
    with open(IDS_FILE, "w", encoding="utf-8", newline="\n") as f:
        f.write(new)


def rank(name):
    for i, prefix in enumerate(ORDER):
        if name.startswith(prefix):
            return (i, name)
    return (len(ORDER), name)


def request(method, url, key, body=None, headers=None):
    req = urllib.request.Request(url, data=body, method=method)
    req.add_header("x-api-key", key)
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, {"message": raw[:500]}


def upload(path, name, key, creator):
    boundary = uuid.uuid4().hex
    meta = {
        "assetType": "Audio",
        "displayName": name,
        "description": "Vaelthorn sound (CC0), " + name,
        "creationContext": {"creator": creator},
    }
    ext = os.path.splitext(path)[1].lower()
    with open(path, "rb") as f:
        data = f.read()
    parts = [
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"request\"\r\n\r\n".encode(),
        json.dumps(meta).encode(),
        f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"fileContent\"; "
        f"filename=\"{os.path.basename(path)}\"\r\nContent-Type: {TYPES[ext]}\r\n\r\n".encode(),
        data,
        f"\r\n--{boundary}--\r\n".encode(),
    ]
    status, body = request(
        "POST", API + "/assets", key, b"".join(parts), {"Content-Type": f"multipart/form-data; boundary={boundary}"}
    )
    if status >= 300:
        return None, f"HTTP {status}: {body.get('message') or body}"
    op = body.get("path") or ""
    if body.get("done") and body.get("response"):
        return body["response"].get("assetId"), None
    for _ in range(60):
        time.sleep(2)
        status, body = request("GET", API + "/" + op, key)
        if status >= 300:
            return None, f"HTTP {status} (operacja): {body.get('message') or body}"
        if body.get("done"):
            if body.get("error"):
                return None, f"odrzucone: {body['error']}"
            response = body.get("response") or {}
            mod = (response.get("moderationResult") or {}).get("moderationState")
            if mod and mod not in ("Approved", "Reviewing", "MODERATION_STATE_APPROVED", "MODERATION_STATE_REVIEWING"):
                say(f"   uwaga: moderacja {mod}")
            return response.get("assetId"), None
    return None, "brak odpowiedzi po 2 minutach (sprawdz w Creator Hub i uruchom skrypt znowu)"


def main():
    sys.stdout.reconfigure(errors="replace") if hasattr(sys.stdout, "reconfigure") else None
    ap = argparse.ArgumentParser(description="Wgrywa dzwieki Vaelthorn na Roblox (Open Cloud) i wpisuje ID do gry.")
    ap.add_argument("--folder", default=os.path.join(os.path.expanduser("~"), "Downloads", "do_wgrania"))
    who = ap.add_mutually_exclusive_group(required=True)
    who.add_argument("--user-id", help="Twoje ID uzytkownika Roblox (z adresu profilu)")
    who.add_argument("--group-id", help="ID grupy, jesli gra nalezy do grupy")
    ap.add_argument("--only", help="tylko pliki zaczynajace sie od tego (np. vs_music_)")
    ap.add_argument("--git", action="store_true", help="commit + push AudioIds.luau na koniec")
    ap.add_argument("--dry", action="store_true", help="tylko pokaz, co by wgral")
    args = ap.parse_args()

    if not os.path.isdir(args.folder):
        sys.exit(f"Nie ma folderu {args.folder}")
    ids = read_ids()
    files = []
    for fn in os.listdir(args.folder):
        name, ext = os.path.splitext(fn)
        if ext.lower() in TYPES and name.startswith("vs_") and name not in ids:
            if not args.only or name.startswith(args.only):
                files.append((name, os.path.join(args.folder, fn)))
    files.sort(key=lambda x: rank(x[0]))
    say(f"Do wgrania: {len(files)} plikow (juz wgrane: {len(ids)}).")
    if args.dry or not files:
        for name, _ in files:
            say("  " + name)
        return
    key = os.environ.get("ROBLOX_API_KEY") or getpass.getpass("Klucz API Open Cloud (ukryty): ").strip()
    creator = {"userId": str(args.user_id)} if args.user_id else {"groupId": str(args.group_id)}
    done = 0
    for i, (name, path) in enumerate(files, 1):
        say(f"[{i}/{len(files)}] {name} ...")
        asset, err = upload(path, name, key, creator)
        if err:
            say("   BLAD: " + err)
            low = err.lower()
            if "429" in err or "quota" in low or "limit" in low:
                say("Limit wgran osiagniety. Uruchom skrypt ponownie za kilka dni / po odnowieniu limitu.")
                break
            if "401" in err or "403" in err:
                say("Klucz API nie ma uprawnien (Assets: Read + Write) albo zle ID uzytkownika/grupy.")
                break
            continue
        ids[name] = str(asset)
        write_ids(ids)
        done += 1
        say(f"   OK rbxassetid://{asset}")
    with open(os.path.join(args.folder, "ids.txt"), "w", encoding="utf-8") as f:
        for name in sorted(ids):
            f.write(f"{name} rbxassetid://{ids[name]}\n")
    say(f"Gotowe: {done} nowych, razem {len(ids)}. ID sa w {IDS_FILE} i w ids.txt.")
    if args.git and done:
        msg = f"Sound uploads: {done} more ids in Data/AudioIds"
        subprocess.run(["git", "-C", REPO, "add", IDS_FILE], check=True)
        subprocess.run(["git", "-C", REPO, "commit", "-m", msg], check=True)
        subprocess.run(["git", "-C", REPO, "pull", "--rebase"], check=True)
        subprocess.run(["git", "-C", REPO, "push"], check=True)
        say("Wypchniete na GitHub.")


if __name__ == "__main__":
    main()
