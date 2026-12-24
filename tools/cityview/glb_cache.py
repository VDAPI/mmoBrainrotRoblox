"""City view, step 1 (docs/MAPA-KODU.md "Przegląd miasta"): the GLB files of the city's Blender models, as they went
into Import 3D, copied to a cache outside the repository, and tools/cityview/sources.json (model -> its source).

The order for a model of tools/kit/town_model_costs.json: its import file (`do_importu/<name>.glb`, the working tree
or the git history), else the newest import file in the project's shared folder (do_wgrania/miasto-R<nn>/), else the art
file the costs were measured in (a file of several models: render.py takes the empty of the model's name).

    python3 tools/cityview/glb_cache.py [--cache /home/user/cache/kit] [--uploads /mnt/project-files/zespol/miasto/do_wgrania]
"""
import argparse
import json
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.dirname(os.path.abspath(__file__))
# what the costs file does not measure: the field watch on the Merchant Road (Data/WorldModels)
EXTRA = {'world_field_tower_01': 'art/zespol/swiat/do_importu/world_field_tower_01.glb'}


def git(*args):
    return subprocess.run(['git', '-C', ROOT, *args], capture_output=True, check=True).stdout


def read(path):
    full = os.path.join(ROOT, path)
    commit = git('log', '--all', '-1', '--format=%H', '--diff-filter=AM', '--', path).decode().strip()
    return (git('show', '%s:%s' % (commit, path)), commit[:10]) if commit else (None, None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cache', default='/home/user/cache/kit')
    ap.add_argument('--uploads', default='/mnt/project-files/zespol/miasto/do_wgrania')
    a = ap.parse_args()
    os.makedirs(a.cache, exist_ok=True)
    costs = json.load(open(os.path.join(ROOT, 'tools/kit/town_model_costs.json')))
    uploads = {}
    if os.path.isdir(a.uploads + '/'):
        for folder in sorted(os.listdir(a.uploads + '/')):
            if folder.startswith('miasto-R') and os.path.isdir(os.path.join(a.uploads, folder)):
                for f in os.listdir(os.path.join(a.uploads, folder) + '/'):
                    if f.endswith('.glb'):
                        uploads[f[:-4]] = os.path.join(a.uploads, folder, f)
    exports = {}
    for f in git('log', '--all', '--format=', '--name-only', '--diff-filter=AM', '--', 'art/zespol/miasto/do_importu/*.glb').decode().split('\n'):
        if f:
            exports[os.path.basename(f)[:-4]] = f
    newest = {}  # import file -> its last commit: a corrected model keeps its name
    commit = ''
    for line in git('log', '--all', '--format=@%H', '--name-only', '--diff-filter=AM', '--', 'art/zespol/miasto/do_importu/*.glb').decode().split('\n'):
        if line.startswith('@'):
            commit = line[1:11]
        elif line:
            newest.setdefault(line, commit)
    old = {}
    out_file = os.path.join(HERE, 'sources.json')
    if os.path.exists(out_file):
        old = json.load(open(out_file))
    out, lost = {}, []
    for name in sorted(set(costs) | set(exports) | set(uploads) | set(EXTRA)):
        target = os.path.join(a.cache, name + '.glb')
        src = costs.get(name, {}).get('src') or EXTRA.get(name)
        if name in exports:
            pick = exports[name]
        elif name in uploads:
            pick = uploads[name]
        else:
            pick = src
        if old.get(name, {}).get('file') == pick and os.path.exists(target) and newest.get(pick, old[name]['at']) == old[name]['at']:
            out[name] = old[name]
            continue
        if pick.startswith('/'):
            data, at = open(pick, 'rb').read(), 'uploads'
        else:
            data, at = read(pick)
        if not data:
            lost.append(name)
            continue
        with open(target, 'wb') as f:
            f.write(data)
        out[name] = {'file': pick, 'at': at}
    with open(out_file, 'w', newline='\n') as f:
        f.write('{\n' + ',\n'.join('\t"%s": %s' % (k, json.dumps(v)) for k, v in sorted(out.items())) + '\n}\n')
    print(len(out), 'models in', a.cache, '; lost:', lost)


if __name__ == '__main__':
    main()
