"""Generate a trophy SVG for a GitHub profile from the GitHub GraphQL API."""
import datetime as dt
import json
import os
import sys
import urllib.request

LOGIN = os.environ.get("GH_LOGIN", "Vitthal4288264")
TOKEN = os.environ["GITHUB_TOKEN"]
OUT = sys.argv[1] if len(sys.argv) > 1 else "dist/trophies.svg"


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


base = gql(
    """query($l:String!){user(login:$l){createdAt followers{totalCount}
    repositories(ownerAffiliations:OWNER,privacy:PUBLIC,first:100){totalCount nodes{stargazerCount}}
    pullRequests{totalCount} issues{totalCount}}}""",
    {"l": LOGIN},
)["user"]

created = dt.datetime.fromisoformat(base["createdAt"].replace("Z", "+00:00"))
now = dt.datetime.now(dt.timezone.utc)
commits = 0
for year in range(created.year, now.year + 1):
    start = max(created, dt.datetime(year, 1, 1, tzinfo=dt.timezone.utc))
    end = min(now, dt.datetime(year, 12, 31, 23, 59, 59, tzinfo=dt.timezone.utc))
    c = gql(
        """query($l:String!,$f:DateTime!,$t:DateTime!){user(login:$l){
        contributionsCollection(from:$f,to:$t){totalCommitContributions restrictedContributionsCount}}}""",
        {"l": LOGIN, "f": start.isoformat(), "t": end.isoformat()},
    )["user"]["contributionsCollection"]
    commits += c["totalCommitContributions"] + c["restrictedContributionsCount"]

stars = sum(n["stargazerCount"] for n in base["repositories"]["nodes"])
years = (now - created).days // 365

RANKS = ["SSS", "SS", "S", "AAA", "AA", "A", "B", "C"]
TROPHIES = [
    ("Commits", commits, [4000, 2000, 1000, 500, 200, 100, 10, 1]),
    ("Repositories", base["repositories"]["totalCount"], [50, 45, 40, 35, 30, 20, 10, 1]),
    ("Stars", stars, [2000, 700, 200, 100, 50, 30, 10, 1]),
    ("Followers", base["followers"]["totalCount"], [1000, 400, 200, 100, 50, 20, 10, 1]),
    ("Pull Requests", base["pullRequests"]["totalCount"], [1000, 500, 200, 100, 50, 20, 10, 1]),
    ("Issues", base["issues"]["totalCount"], [1000, 500, 200, 100, 50, 20, 10, 1]),
    ("Experience", years, [10, 8, 6, 5, 4, 3, 2, 1]),
]
COLORS = {"S": "#ffd700", "A": "#c0c7d6", "B": "#cd7f32", "C": "#cd7f32", "?": "#565f89"}


def rank_of(value, limits):
    for r, lim in zip(RANKS, limits):
        if value >= lim:
            return r
    return "?"


def fmt(n):
    return f"{n / 1000:.1f}k" if n >= 1000 else str(n)


W, H, GAP = 110, 120, 10
parts = []
for i, (title, value, limits) in enumerate(TROPHIES):
    rank = rank_of(value, limits)
    color = COLORS[rank[0]]
    x = i * (W + GAP)
    unit = " yrs" if title == "Experience" else ""
    parts.append(f"""
  <g transform="translate({x},0)">
    <rect width="{W}" height="{H}" rx="10" fill="#1a1b27" stroke="#24283b"/>
    <g transform="translate({W / 2 - 18},14)" fill="{color}">
      <path d="M6 0h24v10a12 12 0 0 1-24 0z"/>
      <path d="M6 3H1v4a7 7 0 0 0 6 6M30 3h5v4a7 7 0 0 1-6 6" fill="none" stroke="{color}" stroke-width="2.5"/>
      <rect x="15" y="21" width="6" height="7"/>
      <rect x="9" y="28" width="18" height="5" rx="1.5"/>
    </g>
    <text x="{W / 2}" y="34" text-anchor="middle" font-family="Segoe UI,Ubuntu,sans-serif" font-size="11" font-weight="700" fill="#1a1b27">{rank}</text>
    <text x="{W / 2}" y="72" text-anchor="middle" font-family="Segoe UI,Ubuntu,sans-serif" font-size="13" font-weight="700" fill="#70a5fd">{title}</text>
    <text x="{W / 2}" y="94" text-anchor="middle" font-family="Segoe UI,Ubuntu,sans-serif" font-size="15" font-weight="700" fill="#38bdae">{fmt(value)}{unit}</text>
    <text x="{W / 2}" y="110" text-anchor="middle" font-family="Segoe UI,Ubuntu,sans-serif" font-size="10" fill="#a9b1d6">Rank {rank if rank != "?" else "—"}</text>
  </g>""")

total_w = len(TROPHIES) * (W + GAP) - GAP
svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{H}" viewBox="0 0 {total_w} {H}">{"".join(parts)}\n</svg>\n'
os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
with open(OUT, "w") as f:
    f.write(svg)
print(f"wrote {OUT}: commits={commits} stars={stars} years={years}")
