"""Builds streak/streak.svg from the GitHub contribution calendar (uses GITHUB_TOKEN, so private contributions count)."""
import datetime as dt
import json
import os
import sys
import urllib.request

USER = os.environ.get("USERNAME", "Barathkumar-17")
TOKEN = os.environ["GITHUB_TOKEN"]
OUT = sys.argv[1] if len(sys.argv) > 1 else "streak/streak.svg"


def gql(query, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as r:
        body = json.load(r)
    if "errors" in body:
        raise SystemExit(body["errors"])
    return body["data"]


def fetch_days():
    created = gql("query($u:String!){user(login:$u){createdAt}}", {"u": USER})["user"]["createdAt"]
    start_year = int(created[:4])
    today = dt.datetime.now(dt.timezone.utc)
    q = """query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){
      contributionsCollection(from:$f,to:$t){contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""
    days = {}
    for year in range(start_year, today.year + 1):
        f = f"{year}-01-01T00:00:00Z"
        t = f"{year}-12-31T23:59:59Z" if year < today.year else today.strftime("%Y-%m-%dT%H:%M:%SZ")
        cal = gql(q, {"u": USER, "f": f, "t": t})["user"]["contributionsCollection"]["contributionCalendar"]
        for w in cal["weeks"]:
            for d in w["contributionDays"]:
                days[d["date"]] = d["contributionCount"]
    return sorted(days.items())


def stats(days):
    days = [(dt.date.fromisoformat(d), c) for d, c in days]
    first = next((d for d, c in days if c > 0), days[-1][0])
    total = sum(c for _, c in days)
    longest = (0, None, None)
    run, run_start = 0, None
    for d, c in days:
        if c > 0:
            run_start = d if run == 0 else run_start
            run += 1
            if run > longest[0]:
                longest = (run, run_start, d)
        else:
            run = 0
    # current streak: today may still be 0 without breaking it
    cur, cur_start, cur_end = 0, None, None
    seq = days[:]
    if seq and seq[-1][1] == 0:
        seq = seq[:-1]
    for d, c in reversed(seq):
        if c == 0:
            break
        cur += 1
        cur_start = d
        cur_end = cur_end or d
    return first, total, longest, (cur, cur_start, cur_end)


def fmt(d, with_year=False):
    if d is None:
        return ""
    s = f"{d:%b} {d.day}"
    return f"{s}, {d.year}" if with_year else s


def span(a, b):
    if a is None:
        return ""
    return fmt(a) if a == b else f"{fmt(a)} - {fmt(b)}"


def render(first, total, longest, current):
    blue, text, bg, border = "#1f6feb", "#9dc3e6", "#0d1117", "#2e343b"
    font = "font-family=\"Segoe UI, Ubuntu, sans-serif\""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="495" height="195" viewBox="0 0 495 195">
  <rect x="0.5" y="0.5" width="494" height="194" rx="4.5" fill="{bg}" stroke="{border}"/>
  <line x1="165" y1="28" x2="165" y2="170" stroke="{blue}" stroke-width="1"/>
  <line x1="330" y1="28" x2="330" y2="170" stroke="{blue}" stroke-width="1"/>
  <g text-anchor="middle" {font}>
    <text x="82.5" y="79" fill="{text}" font-size="28" font-weight="700">{total:,}</text>
    <text x="82.5" y="115" fill="{text}" font-size="14">Total Contributions</text>
    <text x="82.5" y="145" fill="{text}" font-size="12">{fmt(first, True)} - Present</text>

    <circle cx="247.5" cy="71" r="40" fill="none" stroke="{blue}" stroke-width="5"/>
    <path d="M247.5 19 c-6 7 -8 11 -4 16 c2 2 6 2 8 0 c3 -4 1 -9 -4 -16 z" fill="{blue}" stroke="{bg}" stroke-width="4"/>
    <text x="247.5" y="82" fill="{text}" font-size="28" font-weight="700">{current[0]:,}</text>
    <text x="247.5" y="136" fill="{blue}" font-size="14" font-weight="700">Current Streak</text>
    <text x="247.5" y="160" fill="{text}" font-size="12">{span(current[1], current[2])}</text>

    <text x="412.5" y="79" fill="{text}" font-size="28" font-weight="700">{longest[0]:,}</text>
    <text x="412.5" y="115" fill="{text}" font-size="14">Longest Streak</text>
    <text x="412.5" y="145" fill="{text}" font-size="12">{span(longest[1], longest[2])}</text>
  </g>
</svg>
"""


if __name__ == "__main__":
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w") as fh:
        fh.write(render(*stats(fetch_days())))
    print("wrote", OUT)
