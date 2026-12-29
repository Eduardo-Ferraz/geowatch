"""Take one crime out of the Ministry's yearly file (a 330 MB sheet inside the xlsx), without loading it whole.

python extract.py bancovde-2024.xlsx "Roubo de veículo" out.csv        Prints every crime name in the file, with its number of rows.
"""
import csv, html, re, sys, zipfile
from collections import Counter
from datetime import date, timedelta

source, crime, target = sys.argv[1:4]
cell = re.compile(r'<c r="([A-Z]+)\d+"[^>]*?(?:/>|>(?:<is><t[^>]*>(.*?)</t></is>|<v>(.*?)</v>)?</c>)', re.S)
names, kept, tail, header = Counter(), 0, "", None
with zipfile.ZipFile(source) as z, z.open("xl/worksheets/sheet1.xml") as sheet, open(target, "w", newline="", encoding="utf-8") as f:
    out = csv.writer(f)
    while chunk := sheet.read(1 << 23):
        tail += chunk.decode("latin-1")                    # a chunk can end in the middle of a letter, so each row is decoded again
        rows = tail.split("</row>")
        tail = rows.pop()
        for row in rows:
            at = row.find('<c r="C')
            name = row[at:at + 160]
            name = html.unescape(name[name.find("<t>") + 3:name.find("</t>")]).encode("latin-1").decode("utf-8")
            names[name] += 1
            if header is None or name == crime:
                values = {c: html.unescape((a or b or "")).encode("latin-1").decode("utf-8") for c, a, b in cell.findall(row)}
                if header is None:
                    header = values
                    out.writerow(header.values())
                    continue
                values["D"] = (date(1899, 12, 30) + timedelta(int(float(values["D"])))).isoformat()
                out.writerow([values.get(c, "") for c in header])
                kept += 1
print(f"{source}: {sum(names.values()) - 1:,} rows, {kept:,} of {crime}")
for name, n in names.most_common():
    print(f"  {n:,} {name}")
