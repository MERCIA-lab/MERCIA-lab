"""Redraw the contributions chart and publish it to the `chart` branch, which README.md shows.

It uses its own branch because commits outside the default branch do not count as
contributions, so the updates never inflate the number they report.
Needs a signed-in `gh`. Run with --print to write the SVG to stdout and publish nothing.
"""
import base64, datetime, json, math, subprocess, sys

FILE = "repos/MERCIA-lab/MERCIA-lab/contents/contributions.svg"
QUERY = """{viewer{contributionsCollection{totalCommitContributions totalPullRequestContributions
contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
FONT = 'font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif"'


def gh(*args, **kw):
    return subprocess.run(["gh", "api", *args], capture_output=True, text=True, timeout=60, **kw)


def draw(c, today):
    cal = c["contributionCalendar"]
    total = cal["totalContributions"]
    assert sum(d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]) == total
    cells = bars = ""
    for w, week in enumerate(cal["weeks"]):
        for wd, day in enumerate(week["contributionDays"]):
            n = day["contributionCount"]
            x, y = 104 + w * 14.6 - wd * 14, 46 + w * 4 + wd * 4.5
            top = lambda y, fill: f'<path d="M{x:.1f} {y:.1f}l7 4.5-7 4.5-7-4.5z" {fill}/>'
            if not n:
                cells += top(y, 'fill="#8b949e" fill-opacity=".22"')
                continue
            h = min(40, 4 + int(math.log2(n + 1) * 6))
            colour = ("#2ea043", "#3fb950", "#56c768", "#7ee787")[min(3, int(math.log2(n + 1) / 2))]
            bars += (f'<path d="M{x+7:.1f} {y+4.5-h:.1f}v{h}l-7 4.5v-{h}z" fill="#238636"/>'
                     f'<path d="M{x-7:.1f} {y+4.5-h:.1f}v{h}l7 4.5v-{h}z" fill="#1a7f37"/>' + top(y - h, f'fill="{colour}"'))
    rows = ((total, "contributions"), (c["totalCommitContributions"], "commits"),
            (c["totalPullRequestContributions"], "pull requests"))
    text = "".join(f'<text x="4" y="{180+i*36}" {FONT} font-size="26" font-weight="700" fill="#2ea043">{v}'
                   f'<tspan dx="10" font-size="17" font-weight="400" fill="#6e7781">{k}</tspan></text>'
                   for i, (v, k) in enumerate(rows))
    text += (f'<text x="4" y="286" {FONT} font-size="14" fill="#6e7781">'
             f'The last year, updated {today.day} {today:%B %Y}</text>')
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="900" height="300" viewBox="0 0 900 300" role="img" '
            f'aria-label="{total} contributions in the last year">{cells}{bars}{text}</svg>\n')


answer = gh("graphql", "-f", "query=" + QUERY, check=True).stdout
svg = draw(json.loads(answer)["data"]["viewer"]["contributionsCollection"], datetime.date.today())
if "--print" in sys.argv:
    sys.exit(print(svg, end=""))
live = json.loads(gh(FILE + "?ref=chart", check=True).stdout)
if base64.b64decode(live["content"]).decode() == svg:
    sys.exit(print("unchanged"))
body = {"message": "Update the contributions chart", "branch": "chart", "sha": live["sha"],
        "content": base64.b64encode(svg.encode()).decode()}
gh("-X", "PUT", FILE, "--input", "-", input=json.dumps(body), check=True)
print("published", datetime.datetime.now().isoformat(timespec="minutes"))
