#!/usr/bin/env python3
"""UPSTREAM WATCHER (Find 17 / C4, David, 2026-12-25) — the venue rules
on record in gate.json are a copy; the venues can rewrite the original
any day and a canpost check would still pass against the stale copy.
This watcher holds a snapshot (text + hash) of each venue's rules page
and diffs the live page against it: CHANGED arrives as a proposal with
the diff shown, never auto-applied — David rules, then `accept`
re-seeds the snapshot. A page that cannot be fetched is NOT-RUN,
named — never silently treated as unchanged.
Run: upstream.py seed | check | accept <venue> | list
Snapshots live under upstream/ beside this file.
Kit edition note: the watchlist comes from the gatekeeper registry
(gate.json) beside this file. Without a readable registry there is
nothing honest to watch, so every command reports NOT-RUN and names
the reason — never a crash, never a silent pass.
"""
import difflib, hashlib, json, os, re, sys, datetime
import urllib.request
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
UPSTREAM_DIR = os.path.join(HERE, "upstream")
SNAPSHOT_DIR = os.path.join(UPSTREAM_DIR, "snapshots")
STATE_FILE = os.path.join(UPSTREAM_DIR, "state.json")
GATE_FILE = os.path.join(HERE, "gate.json")
MIN_TEXT = 200
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) upstream-watcher"

RULES_URLS = {
    "reddit": "https://www.reddit.com/rules",
    "youtube": "https://www.youtube.com/howyoutubeworks/"
               "policies/community-guidelines/",
    "facebook": "https://www.facebook.com/communitystandards/",
    "instagram": "https://help.instagram.com/477434105621119",
    "tiktok": "https://www.tiktok.com/community-guidelines",
    "x": "https://help.x.com/en/rules-and-policies/x-rules",
}

class TextExtractor(HTMLParser):
    """Collect visible text; script/style/noscript content is skipped."""

    def __init__(self):
        super().__init__()
        self.skip_depth = 0
        self.chunks = []

    def handle_starttag(self, tag, attributes):
        if tag in ("script", "style", "noscript", "template"):
            self.skip_depth += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "template") \
                and self.skip_depth > 0:
            self.skip_depth -= 1

    def handle_data(self, data):
        cleaned = re.sub(r"\s+", " ", data).strip()
        if self.skip_depth == 0 and cleaned:
            self.chunks.append(cleaned)

def extract_lines(raw):
    if raw.lstrip().startswith("{"):
        return [raw.strip()]
    parser = TextExtractor()
    parser.feed(raw)
    return parser.chunks

def fetch_lines(url):
    """Return (lines, problem): exactly one fetch of the URL."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            raw = response.read().decode("utf-8", "replace")
    except Exception as problem:
        return None, f"{type(problem).__name__}: {problem}"
    lines = extract_lines(raw)
    if sum(len(line) for line in lines) < MIN_TEXT:
        return None, "page fetched but no readable rule text extracted"
    return lines, None

def text_hash(lines):
    joined = "\n".join(lines)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()

def slug(venue):
    return re.sub(r"[^a-z0-9]+", "-", venue.lower()).strip("-")

def snapshot_file(venue):
    return os.path.join(SNAPSHOT_DIR, slug(venue) + ".txt")

def watchlist():
    with open(GATE_FILE, encoding="utf-8") as handle:
        venues = json.load(handle)["venues"]
    watched = []
    for venue in venues:
        if venue in RULES_URLS:
            watched.append((venue, RULES_URLS[venue]))
        elif venue.startswith("r/"):
            watched.append((venue, "https://old.reddit.com/"
                            + venue + "/about/rules/"))
        else:
            watched.append((venue, None))
    return watched

def load_state():
    if not os.path.exists(STATE_FILE):
        return {}
    with open(STATE_FILE, encoding="utf-8") as handle:
        return json.load(handle)

def save_state(state):
    os.makedirs(SNAPSHOT_DIR, exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as handle:
        json.dump(state, handle, indent=1)

def stamp():
    return datetime.datetime.now().isoformat(timespec="seconds")

def seed_venue(state, venue, url):
    """Fetch once and store the snapshot. Return (word, message)."""
    if url is None:
        return "NOT-RUN", f"NOT-RUN {venue}: no rules URL on record"
    lines, problem = fetch_lines(url)
    if problem:
        return "NOT-RUN", f"NOT-RUN {venue}: fetch failed — {problem}"
    os.makedirs(SNAPSHOT_DIR, exist_ok=True)
    with open(snapshot_file(venue), "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))
    state[venue] = {"url": url, "hash": text_hash(lines),
                    "seeded_at": stamp(), "last_status": "seeded"}
    return "SEEDED", f"SEEDED {venue}: {len(lines)} lines of rule text"

def check_venue(state, venue, url):
    """Seed if unseeded; otherwise fetch once and diff. Proposal only."""
    record = state.get(venue)
    if record is None or not os.path.exists(snapshot_file(venue)):
        return seed_venue(state, venue, url)
    if url is None:
        return "NOT-RUN", (f"NOT-RUN {venue}: a snapshot exists but no "
                           "rules URL is on record to check it against")
    lines, problem = fetch_lines(url)
    if problem:
        record["last_status"] = "not-run"
        return "NOT-RUN", f"NOT-RUN {venue}: fetch failed — {problem}"
    if text_hash(lines) == record["hash"]:
        record["last_status"] = "quiet"
        record["last_checked_at"] = stamp()
        return "QUIET", f"QUIET {venue}: rules unchanged since seed"
    with open(snapshot_file(venue), encoding="utf-8") as handle:
        old_lines = handle.read().splitlines()
    diff = list(difflib.unified_diff(old_lines, lines,
                                     lineterm="", n=1))
    record["last_status"] = "changed"
    record["last_checked_at"] = stamp()
    shown = "\n".join(diff[:80])
    return "CHANGED", (f"CHANGED {venue}: live rules differ from the "
                       f"snapshot — proposal only, nothing applied\n{shown}")

def run_over_venues(command):
    state = load_state()
    counts = {"SEEDED": 0, "QUIET": 0, "CHANGED": 0, "NOT-RUN": 0}
    for venue, url in watchlist():
        if command == "seed" and venue in state:
            word, message = "QUIET", f"HELD {venue}: already seeded"
            counts["QUIET"] += 1
        elif command == "seed":
            word, message = seed_venue(state, venue, url)
            counts[word] += 1
        else:
            word, message = check_venue(state, venue, url)
            counts[word] += 1
        print(message)
    save_state(state)
    print(f"upstream {command}: seeded={counts['SEEDED']} "
          f"quiet={counts['QUIET']} changed={counts['CHANGED']} "
          f"not-run={counts['NOT-RUN']}")
    if counts["CHANGED"]:
        return 1
    return 2 if counts["NOT-RUN"] else 0

def accept(venue):
    state = load_state()
    urls = dict(watchlist())
    if venue not in urls:
        print(f"NOT-RUN: {venue} is not a venue on record in gate.json")
        return 2
    word, message = seed_venue(state, venue, urls[venue])
    save_state(state)
    print(message.replace("SEEDED", "ACCEPTED", 1)
          if word == "SEEDED" else message)
    return 0 if word == "SEEDED" else 2

def list_venues():
    state = load_state()
    for venue, url in watchlist():
        record = state.get(venue)
        status = record["last_status"] if record else "unseeded"
        seeded = record["seeded_at"] if record else "-"
        print(f"{venue}: {status} seeded={seeded} url={url or 'none'}")
    return 0

def main():
    arguments = sys.argv[1:]
    try:
        if arguments == ["seed"] or arguments == ["check"]:
            return run_over_venues(arguments[0])
        if len(arguments) == 2 and arguments[0] == "accept":
            return accept(arguments[1])
        if arguments == ["list"]:
            return list_venues()
    except (OSError, KeyError, ValueError) as problem:
        print(f"NOT-RUN: the watchlist lives in gate.json beside "
              f"upstream.py — {type(problem).__name__}: {problem}")
        return 2
    print(__doc__)
    return 2

if __name__ == "__main__":
    sys.exit(main())
