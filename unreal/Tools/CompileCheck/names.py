"""Checks every Unreal class, function, property and enum value written in Tools/setup_project.py against the engine's own headers.   python3 names.py ENGINE_FOLDER"""
import re, sys, os, glob
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = HERE+'/../..'; ENG = sys.argv[1]; s = open(ROOT+'/Tools/setup_project.py').read()
words, props, enums = set(), set(), {}
flat = lambda n: re.sub(r'[^a-z0-9]', '', n.lower())
files = [os.path.join(d, f) for top in (ENG+'/Engine/Source', ENG+'/Engine/Plugins', ROOT+'/Source') for d, _, fs in os.walk(top) for f in fs if f.endswith('.h')]
for f in files:
    t = open(f, errors='ignore').read()
    if 'UCLASS' not in t and 'USTRUCT' not in t and 'UENUM' not in t and 'UFUNCTION' not in t and 'UPROPERTY' not in t: continue
    for w in re.findall(r'\b(?:class|struct|enum\s+class|enum|namespace)\s+(?:\w+_API\s+)?(\w+)', t): words.add(flat(w)); words.add(flat(w[1:]))
    for w in re.findall(r'\b(?:Script|Display)Name\s*=\s*"([^"]+)"', t): words.add(flat(w)); props.add(flat(w))
    for w in re.findall(r'\b(\w+)\s*(?:\[[^\]]*\])?\s*(?:=[^;\n]*|\{[^;\n]*\})?(?::\s*\d+)?;', t): props.add(flat(w)); props.add(flat(re.sub(r'^b(?=[A-Z])', '', w)))
    for w in re.findall(r'\b(\w+)\s*\(', t): props.add(flat(w)); props.add(flat(re.sub(r'^K2_', '', w)))
    for w in re.findall(r'^\s*(\w+)\s*(?:=[^,\n]*)?(?:UMETA\s*\(.*\))?\s*,?', t, re.M): enums.setdefault(flat(w), 1)
print(len(files), 'headers read'); bad = []
line = lambda i: s.count('\n', 0, i)+1
for m in re.finditer(r'\bunreal\.([A-Z]\w+)', s):
    if flat(m[1]) not in words: bad.append((line(m.start()), 'class', m[1]))
for m in re.finditer(r'\bunreal\.([A-Z]\w+)\.([A-Z][A-Z0-9_]+)\b', s):
    e = flat(m[2])
    if e not in enums and not any(k.endswith(e) for k in enums): bad.append((line(m.start()), 'value', m[1]+'.'+m[2]))
for m in re.finditer(r'(?:[sg]et_editor_property)\("(\w+)"', s):
    if flat(m[1]) not in props: bad.append((line(m.start()), 'property', m[1]))
for m in re.finditer(r'(?:MEL|EAL|TOOLS|unreal\.[A-Z]\w+)\.([a-z]\w+)\(', s):
    if flat(m[1]) not in props: bad.append((line(m.start()), 'function', m[1]))
for l, k, n in sorted(set(bad)): print('  line %d: no %s called %s' % (l, k, n))
print(len(set(bad)), 'names not found')
