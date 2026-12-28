"""Create an offline HTML report from user-selected Windows inventory JSON."""
from win10_report import FIELDS, read_report, validate
import argparse
from html import escape
from pathlib import Path
import sys

ICON_URI = 'data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSI2NCIgaGVpZ2h0PSI2NCIgdmlld0JveD0iMCAwIDY0IDY0Ij48cmVjdCB4PSIyIiB5PSIyIiB3aWR0aD0iNjAiIGhlaWdodD0iNjAiIHJ4PSIxNCIgZmlsbD0iIzExMWMzMCIvPjxyZWN0IHg9IjMiIHk9IjMiIHdpZHRoPSI1OCIgaGVpZ2h0PSI1OCIgcng9IjEzIiBmaWxsPSJub25lIiBzdHJva2U9IiM2NmQ5YzIiIHN0cm9rZS13aWR0aD0iMiIvPjxyZWN0IHg9IjEyIiB5PSIxMyIgd2lkdGg9IjQwIiBoZWlnaHQ9IjMyIiByeD0iNSIgZmlsbD0iI2VhZjRmYiIvPjxwYXRoIGQ9Ik0xNyAzM2w4LTggNyA2IDExLTExIiBzdHJva2U9IiMxMzdlN2MiIHN0cm9rZS13aWR0aD0iNCIgZmlsbD0ibm9uZSIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIi8+PHBhdGggZD0iTTMyIDQ2djdtLTEyIDBoMjQiIHN0cm9rZT0iIzY2ZDljMiIgc3Ryb2tlLXdpZHRoPSI0IiBzdHJva2UtbGluZWNhcD0icm91bmQiLz48L3N2Zz4='

STYLE = """*{box-sizing:border-box}body{font:16px/1.6 system-ui,sans-serif;background:#0d1523;color:#e8eef8;margin:0}main{max-width:1000px;margin:auto;padding:30px 16px}h1{font-size:clamp(1.7rem,5vw,2.7rem);margin-bottom:0}p{color:#bdcada}section{border:1px solid #536a83;padding:18px;border-radius:12px;margin:18px 0;background:#17263a}.cards{display:flex;flex-wrap:wrap;gap:14px}.card{flex:1;min-width:150px;padding:12px;border:1px solid #536a83;border-radius:9px}.card b{display:block;font-size:1.55rem;color:#79e3cd}table{width:100%;border-collapse:collapse;overflow-wrap:anywhere}th,td{text-align:left;padding:9px;border-bottom:1px solid #42556a}th{color:#a7e8e1}.changed{background:#263c49}caption{text-align:left;color:#bdcada;margin:8px}a{color:#88f5e1}@media(max-width:500px){table{font-size:13px}th,td{padding:5px}}"""
def safe(value):
    return escape("not available" if value is None else str(value), quote=True)

def page(title, note, body):
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; img-src data:">'
            '<link rel="icon" type="image/svg+xml" href="'+ICON_URI+'">'
            '<title>'+safe(title)+'</title><style>'+STYLE+'</style></head><body><main><h1>'+safe(title)+'</h1><p>'+safe(note)+'</p>'+body+'</main></body></html>')

def cards(items):
    return '<div class="cards">'+''.join('<div class="card"><span>'+safe(label)+'</span><b>'+safe(value)+'</b></div>' for label,value in items)+'</div>'

def table(headers, rows, highlight=None):
    highlight=highlight or set()
    return ('<section><table><thead><tr>'+''.join('<th scope="col">'+safe(h)+'</th>' for h in headers)
        +'</tr></thead><tbody>'+''.join('<tr'+(' class="changed"' if i in highlight else '')+'>'+''.join('<td>'+safe(value)+'</td>' for value in row)+'</tr>' for i,row in enumerate(rows))+'</tbody></table></section>')

def emit(html, output):
    if output is None:
        print(html)
    else:
        with output.open("x", encoding="utf-8") as file:
            file.write(html+"\n")
        print("Saved local report.")

LABELS=("Operating system","Release","Build","Edition","Architecture","Logical CPUs")

def render(before, after=None):
    validate(before)
    if after is not None:
        validate(after)
        rows=[(label,before[key],after[key],"Changed" if before[key]!=after[key] else "Same") for key,label in zip(FIELDS,LABELS)]
        changed={i for i,key in enumerate(FIELDS) if before[key]!=after[key]}
        body=cards([("Fields",len(FIELDS)),("Changed",len(changed)),("Unchanged",len(FIELDS)-len(changed))])+table(("Field","Before","After","Status"),rows,changed)
    else:
        body=cards([("System",before["os"]),("Release",before["release"]),("Logic CPUs",before["logical_cpus"])])+table(("Field","Saved value"),list(zip(LABELS,(before[key] for key in FIELDS))))
    return page("Win10Tweaker | Profile dashboard","Saved inventory only. Changes are observations, not recommendations. Nothing is applied to Windows.",body)

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile",type=Path)
    parser.add_argument("--compare",type=Path,metavar="AFTER")
    parser.add_argument("--output",type=Path,help="New HTML file; never overwritten")
    args=parser.parse_args(argv)
    try:
        emit(render(read_report(args.profile),read_report(args.compare) if args.compare else None),args.output)
        return 0
    except (OSError,ValueError) as error:
        print("Error: "+str(error),file=sys.stderr)
        return 1
if __name__=="__main__":
    raise SystemExit(main())
