import os
import json
import urllib.request
from urllib.parse import urlencode
from datetime import datetime, timezone, timedelta

handle = os.environ["CF_HANDLE"]
query = urlencode({"handle": handle, "from": 1, "count": 5000})
url = f"https://codeforces.com/api/user.status?{query}"

req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req, timeout=30) as resp:
    data = json.load(resp)

if data["status"] != "OK":
    raise SystemExit(f"Codeforces API: {data.get('comment', data['status'])}")

# Считаем уникальные решённые задачи за каждый день (по UTC)
solved_per_day = {}
for sub in data["result"]:
    if sub.get("verdict") == "OK":
        dt = datetime.fromtimestamp(sub["creationTimeSeconds"], tz=timezone.utc).date()
        prob = sub["problem"]
        prob_id = (prob.get("contestId"), prob.get("problemsetName"), prob["index"], prob["name"])
        solved_per_day.setdefault(dt, set()).add(prob_id)

today = datetime.now(timezone.utc).date()
# Старт сетки: воскресенье 52 недели назад
days_since_sunday = (today.weekday() + 1) % 7
start_date = today - timedelta(days=days_since_sunday + 52 * 7)

colors = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]
size, gap = 11, 3
rects = []

for week in range(53):
    for day in range(7):
        cur = start_date + timedelta(days=week * 7 + day)
        if cur > today:
            continue
        c = len(solved_per_day.get(cur, ()))
        lvl = 0 if c == 0 else (1 if c == 1 else (2 if c <= 3 else (3 if c <= 5 else 4)))
        x, y = week * (size + gap), day * (size + gap)
        rects.append(
            f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="2" '
            f'fill="{colors[lvl]}" stroke="rgba(255,255,255,0.06)" stroke-width="1">'
            f'<title>{cur}: {c} solved</title></rect>'
        )

width = 53 * (size + gap) - gap
height = 7 * (size + gap) - gap
svg = (
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
    f'viewBox="0 0 {width} {height}">{"".join(rects)}</svg>'
)

with open("cf-heatmap.svg", "w", encoding="utf-8") as f:
    f.write(svg)
