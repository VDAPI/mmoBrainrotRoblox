"""Wydaje przygotowane modele świata po ocenie właściciela (docs/zespol/swiat/PRZYGOTOWANE.md).

    python3 tools/swiat/wydaj_przygotowane.py <nazwa> [<nazwa> ...]     np. krucze-pole wiszacy-most
    python3 tools/swiat/wydaj_przygotowane.py --wszystkie

Dla każdej nazwy (folder w art/zespol/swiat): przenosi plik GLB z <nazwa>/import/ do do_importu/, dopisuje jej opis
CO-WGRAC.txt na końcu do_importu/CO-WGRAC.txt, zdejmuje `prepared = true` z jej wpisu w Data/WorldModels i zmienia stan
w tabeli PRZYGOTOWANE.md. Najpierw sprawdza wszystkie nazwy, przy błędzie nie zmienia niczego. Nie robi commita.
"""
import datetime
import glob
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
ART = os.path.join(ROOT, 'art', 'zespol', 'swiat')
OUT = os.path.join(ART, 'do_importu')
DATA = os.path.join(ROOT, 'src', 'shared', 'Data', 'WorldModels', 'init.luau')
DOC = os.path.join(ROOT, 'docs', 'zespol', 'swiat', 'PRZYGOTOWANE.md')
LINE = '-' * 100


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def write(path, text):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def block(data, name):
    """The model's own part of Data/WorldModels, between its marks."""
    m = re.search(r'^-- prepared: %s\n.*?^-- \(end %s\)\n' % (re.escape(name), re.escape(name)), data, re.S | re.M)
    return m and m.group(0)


def note(text, model):
    """The import note as it goes to do_importu: a new heading, without the lines about waiting for the rating."""
    title = re.search(r'%s\.glb\s+(.+?)(?: v\d+)?(?: \(|,|:)' % model, text).group(1)
    body = text.strip('\n').split('\n')[1:]
    body = '\n'.join(body).split('\nPo przyjęciu modelu:')[0].strip('\n')
    body = body.replace(', dopiero po ocenie modelu (plik przenieść wtedy do do_importu/):', ':')
    return 'CO WGRAĆ (%s, po ocenie właściciela: %s)\n\n%s\n' % (datetime.date.today().isoformat(), title, body)


def main():
    names = sys.argv[1:]
    if names == ['--wszystkie']:
        names = sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(ART, '*', 'import'))
                       if glob.glob(os.path.join(p, '*.glb')))
    if not names:
        sys.exit(__doc__)
    data, plan, errors = read(DATA), [], []
    for name in dict.fromkeys(names):
        folder = os.path.join(ART, name, 'import')
        files, text = glob.glob(os.path.join(folder, '*.glb')), os.path.join(folder, 'CO-WGRAC.txt')
        own = block(data, name)
        if len(files) != 1 or not os.path.exists(text) or not own or 'prepared = true' not in own:
            errors.append('%s: brak jednego GLB i opisu w import/ albo wpisu `prepared` w Data/WorldModels' % name)
        elif os.path.exists(os.path.join(OUT, os.path.basename(files[0]))):
            errors.append('%s: %s już jest w do_importu' % (name, os.path.basename(files[0])))
        else:
            plan.append((name, files[0], text, own))
    if errors:
        sys.exit('\n'.join(errors))
    target = os.path.join(OUT, 'CO-WGRAC.txt')
    notes, doc = read(target).rstrip('\n') + '\n', read(DOC)
    for name, path, text, own in plan:
        model = os.path.splitext(os.path.basename(path))[0]
        notes += '\n%s\n%s' % (LINE, note(read(text), model))
        data = data.replace(own, own.replace('\tprepared = true,\n', ''))
        doc = re.sub(r'^(\| `%s` .*\| )czeka( \|)$' % re.escape(name), r'\1wydany\2', doc, flags=re.M)
        os.replace(path, os.path.join(OUT, os.path.basename(path)))
        os.remove(text)
        os.rmdir(os.path.dirname(text))
        print('wydany: %s (%s)' % (name, model))
    write(target, notes)
    write(DATA, data)
    write(DOC, doc)
    print('Dalej: lune run tests/run.luau worldmodels, potem commit.')


if __name__ == '__main__':
    main()
