import glob, os, sys, tiktoken
enc = tiktoken.get_encoding("o200k_base")
rows = {}
for f in sorted(glob.glob(sys.argv[1] + "/*.txt")):
    n, name = os.path.basename(f)[:-4].split("_", 1)
    t = open(f, encoding="utf-8").read()
    rows.setdefault(name, {})[int(n)] = (len(t.encode()), len(enc.encode(t)))
print("| sortie | " + " | ".join(f"{n} rés. octets / tokens" for n in (10, 20, 50, 96)) + " |")
print("|---|" + "---|" * 4)
for name, r in rows.items():
    print(f"| {name[2:]} | " + " | ".join(f"{r[n][0]:,} / {r[n][1]:,}" for n in (10, 20, 50, 96)) + " |")
