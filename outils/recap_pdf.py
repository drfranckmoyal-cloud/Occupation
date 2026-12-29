"""Récapitulatif PDF des formations à venir, d'après les données de Planéo.

    python3 outils/recap_pdf.py occupation.json sortie.pdf [AAAA-MM-JJ]

occupation.json se copie du serveur (/home/dfm/Planeo/donnees/). Le PDF est fabriqué par
Chrome sans fenêtre, dans un profil temporaire : le Chrome de Franck n'est pas touché.
"""
import json, os, subprocess, sys, tempfile, time
from datetime import date
from html import escape

source, sortie = sys.argv[1], os.path.abspath(sys.argv[2])
jour = sys.argv[3] if len(sys.argv) > 3 else date.today().isoformat()
MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
SEM = "lun. mar. mer. jeu. ven. sam. dim.".split()
CR = {"journee": "Journée", "matin": "Matin", "apm": "Après-midi", "soir": "Soirée"}
COURT = "janv. févr. mars avr. mai juin juil. août sept. oct. nov. déc.".split()
ORDRE = ["matin", "journee", "apm", "soir"]
d = json.load(open(source, encoding="utf-8"))
orgs = {o["id"]: o for o in d["orgs"]}
D = date.fromisoformat


def un(n): return "1er" if n == 1 else str(n)


def dates(js):
    a, b = D(js[0]), D(js[-1])
    if len(js) == 1: return f"{SEM[a.weekday()]} {un(a.day)}"
    fin = "" if a.month == b.month else f" {COURT[b.month-1]}"
    deb = "" if a.month == b.month else f" {COURT[a.month-1]}"
    if (b - a).days == len(js) - 1:
        return f"{SEM[a.weekday()]} {un(a.day)}{deb} – {SEM[b.weekday()]} {un(b.day)}{fin}"
    return ", ".join(un(D(j).day) + (f" {MOIS[D(j).month-1]}" if fin else "") for j in js)


venir = []
for f in d["formations"]:
    js = sorted(j for j in f["jours"] if j >= jour)
    if js: venir.append((js, ORDRE.index(f["creneau"]), f))
venir.sort(key=lambda x: (x[0][0], x[1], x[2]["titre"]))

legende = "".join(
    f'<span><i style="background:{o["couleur"]}"></i>{escape(o["nom"])} <b>{n}</b></span>'
    for o in d["orgs"] if (n := sum(f["org"] == o["id"] for _, _, f in venir)))
corps, mois = "", None
for js, _, f in venir:
    m = js[0][:7]
    if m != mois:
        if mois: corps += "</tbody></table></section>"
        mois = m; a = D(js[0])
        corps += f"<section><h2>{MOIS[a.month-1].capitalize()} {a.year}</h2><table><tbody>"
    o = orgs[f["org"]]
    note = f'<div class="note">{escape(f["note"])}</div>' if f.get("note") else ""
    duree = f'{len(js)} jours' if len(js) > 1 else CR[f["creneau"]]
    if len(js) > 1 and f["creneau"] != "journee": duree += " · " + CR[f["creneau"]]
    corps += (f'<tr><td class="d" style="border-left-color:{o["couleur"]}">{dates(js)}</td><td class="c">{duree}</td>'
              f'<td class="t">{escape(f["titre"])}{note}</td><td class="o"><i style="background:{o["couleur"]}"></i>{escape(o["nom"])}</td></tr>')
corps += "</tbody></table></section>" if mois else "<p>Aucune formation à venir.</p>"
j = D(jour)
page = f"""<!doctype html><html lang="fr"><meta charset="utf-8"><title>Formations à venir</title><style>
@page{{size:A4;margin:12mm 14mm 14mm;@bottom-right{{content:counter(page) " / " counter(pages);font:9px Helvetica;color:#6b7280}}}}
*{{box-sizing:border-box;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
body{{margin:0;font:11px/1.35 -apple-system,"Helvetica Neue",Arial,sans-serif;color:#1f2328}}
h1{{font-size:25px;margin:0;letter-spacing:-.5px}} .s{{color:#6b7280;margin:3px 0 10px;font-size:12px}}
.l{{display:flex;flex-wrap:wrap;gap:4px 16px;padding:8px 0;border-top:1px solid #d9d7d2;border-bottom:1px solid #d9d7d2;margin-bottom:4px}}
i{{display:inline-block;width:8px;height:8px;border-radius:2px;margin-right:6px}}
section{{break-inside:avoid;margin-top:10px}} h2{{font-size:15px;margin:0 0 4px;color:#1f4e79}}
table{{width:100%;border-collapse:collapse;table-layout:fixed}} td{{padding:3.5px 8px;border-bottom:1px solid #eceae5;vertical-align:top}}
.d{{width:166px;font-weight:600;border-left:4px solid;white-space:nowrap}} .c{{width:74px;color:#4b5563}} .t{{font-weight:600;font-size:11px}}
.o{{width:130px;white-space:nowrap;color:#4b5563}} .note{{font-weight:400;font-size:10.5px;color:#4b5563}}
</style><h1>Formations à venir</h1><div class="s">{len(venir)} formations · planning Planéo au {un(j.day)} {MOIS[j.month-1]} {j.year}</div>
<div class="l">{legende}</div>{corps}</html>"""

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
    h, pdf = os.path.join(t, "r.html"), os.path.join(t, "r.pdf")
    open(h, "w", encoding="utf-8").write(page)
    p = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new", "--disable-gpu",
        "--disable-features=MacAppCodeSignClone", "--no-first-run", f"--user-data-dir={t}/profil", "--no-pdf-header-footer",
        f"--print-to-pdf={pdf}", "file://" + h], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try: p.wait(40)
    except subprocess.TimeoutExpired: p.kill(); p.wait()
    data = open(pdf, "rb").read()
    assert data.startswith(b"%PDF") and b"%%EOF" in data[-64:], "PDF incomplet"
    open(sortie, "wb").write(data)
print(len(venir), "formations →", sortie)
