"""Import FCS games from CollegeFootballData.com into FCS.db.

    python Data/importgames.py 2019                           preview, saves nothing
    python Data/importgames.py 2019 --write                   save the games
    python Data/importgames.py 2019 --write --add-opponents   also add non-FCS opponents to school
    python Data/importgames.py 2015-2019 --write              several seasons

The API key is read from the .env file in the FCSFootball folder:
    CFBD_API_KEY=your-key
Git ignores .env, so the key stays off GitHub. Never type the key into this file.
"""
import argparse
import difflib
import json
import os
import re
import sqlite3
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "FCS.db"
ENV_PATH = DB_PATH.parent.parent / ".env"
API_URL = "https://api.collegefootballdata.com/games"

# Other names a school may go by -> its name in your school table.
# If the script reports an FCS school it can't match, add a line here.
ALIASES = {
    "App State": "Appalachian State",
    "Central Connecticut": "Central Connecticut State",
    "Citadel": "The Citadel",
    "Dixie State": "Utah Tech",
    "Florida International": "FIU",
    "Grambling": "Grambling State",
    "Houston Baptist": "Houston Christian",
    "LIU": "Long Island",
    "Long Island University": "Long Island",
    "McNeese": "McNeese State",
    "Middle Tennessee": "Middle Tennessee State",
    "Nicholls State": "Nicholls",
    "Penn": "Pennsylvania",
    "Prairie View": "Prairie View A&M",
    "Sam Houston State": "Sam Houston",
    "SE Louisiana": "Southeastern Louisiana",
    "Southwest Texas State": "Texas State",
    "Texas A&M-Commerce": "East Texas A&M",
    "UAlbany": "Albany",
    "UT Arlington": "Texas-Arlington",
    "UT Martin": "Tennessee Martin",
    "UT Rio Grande Valley": "UTRGV",
    "West Texas": "West Texas State",
    "Saint Francis": "Saint Francis (PA)",
}


# Notes that mark an FCS playoff game. The wording varies by year ("IAA PLAYOFFS",
# "NCAA DIVISION I FOOTBALL CHAMPIONSHIP", "FCS Championship - First Round"), and
# conference title games such as "SWAC Championship Game" must not match.
PLAYOFF_NOTE = re.compile(r"playoff|(fcs|divis\w* i(-aa)? football) championship", re.IGNORECASE)


def read_key():
    """Get the API key from .env (or from an environment variable, if one is set)."""
    key = os.environ.get("CFBD_API_KEY", "").strip()
    if not key and ENV_PATH.exists():
        for line in ENV_PATH.read_text(encoding="utf-8-sig").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "CFBD_API_KEY":
                key = value.strip().strip("\"'")
    if not key:
        sys.exit(f"No API key found. Add it to {ENV_PATH} like this:\nCFBD_API_KEY=your-key")
    return key


def simplify(name):
    """Lowercase and drop accents and punctuation, so small differences still match."""
    name = unicodedata.normalize("NFKD", name)
    return re.sub(r"[^a-z0-9&]", "", name.lower())


def parse_years(text):
    match = re.fullmatch(r"(\d{4})(?:-(\d{4}))?", text)
    if not match:
        raise argparse.ArgumentTypeError("use a year like 2019 or a range like 2015-2019")
    first, last = int(match[1]), int(match[2] or match[1])
    if first > last:
        raise argparse.ArgumentTypeError("the first year must come before the last")
    return range(first, last + 1)


def request_json(url, key):
    """Request a URL, waiting and retrying if the API says to slow down."""
    request = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {key}",
        "Accept": "application/json",
        "User-Agent": "python-import-script",
    })
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code == 429 and attempt < 4:
                wait = error.headers.get("Retry-After", "")
                time.sleep(min(int(wait) if wait.isdigit() else 0, 60) + 2 ** attempt)
                continue
            reason = {401: "the API key was rejected",
                      429: "you've reached the API's request limit"}.get(error.code, error.reason)
            sys.exit(f"Request failed ({error.code}): {reason}. Nothing was saved.")
        except (urllib.error.URLError, TimeoutError) as error:
            sys.exit(f"Couldn't reach the API: {error}. Nothing was saved.")


def fetch_games(year, key):
    """Return every game in a season that involves an FCS team."""
    season_types = ["regular", "postseason"]
    if year == 2020:  # most FCS teams played this season in spring 2021
        season_types += ["spring_regular", "spring_postseason"]
    games = {}
    for season_type in season_types:
        query = urllib.parse.urlencode(
            {"year": year, "classification": "fcs", "seasonType": season_type})
        for game in request_json(f"{API_URL}?{query}", key):
            games[game["id"]] = game
    return list(games.values())


def is_forfeit(game):
    """True for a 1-0 or 2-0 "final" that stands for a forfeit, not a played game."""
    low, high = sorted((game["homePoints"], game["awayPoints"]))
    if (low, high) == (0, 1):  # not a possible football score
        return True
    quarters = (game.get("homeLineScores") or []) + (game.get("awayLineScores") or [])
    # A real 2-0 game has its safety in one of the quarters.
    return (low, high) == (0, 2) and bool(quarters) and sum(quarters) != 2


def clean_games(games):
    """Drop unplayed games and duplicates, and ignore scores of unfinished games."""
    kept, seen, cancelled, forfeits, duplicates = [], set(), [], [], []
    for game in games:
        if not game["completed"]:
            game = {**game, "homePoints": None, "awayPoints": None, "homeLineScores": None}
        score = (game["homePoints"], game["awayPoints"])
        label = f"{game_date(game)} {game['homeTeam']} - {game['awayTeam']}"
        # Overtime began in 1996, so a later 0-0 "final" is a game that wasn't played.
        if score == (0, 0) and game["season"] >= 1996:
            cancelled.append(label)
            continue
        if None not in score and is_forfeit(game):
            forfeits.append(f"{label} ({score[0]}-{score[1]})")
            continue
        teams = frozenset([(game["homeId"], score[0]), (game["awayId"], score[1])])
        if (game_date(game), teams) in seen:
            duplicates.append(label)
            continue
        seen.add((game_date(game), teams))
        kept.append(game)
    for title, labels in (("cancelled (listed as 0-0)", cancelled),
                          ("forfeited, not played", forfeits),
                          ("listed twice by the API", duplicates)):
        if labels:
            print(f"\nLeft out, {title}:\n  " + "\n  ".join(labels))
    return kept


def game_date(game):
    start = game.get("startDate")
    # Through 2000 the API has no kickoff times, only the date at midnight.
    if start and game["season"] <= 2000 and start[11:16] == "00:00":
        return start[:10]
    return eastern_date(start)


def eastern_date(start):
    """Turn the API's UTC start time into a US Eastern date (a night game is already
    the next day in UTC)."""
    if not start:
        return None
    moment = datetime.fromisoformat(start.replace("Z", "+00:00"))
    if moment.tzinfo:
        moment = moment.astimezone(timezone.utc).replace(tzinfo=None)

    def sunday(year, month, nth):
        first = date(year, month, 1)
        return first + timedelta(days=(6 - first.weekday()) % 7 + 7 * (nth - 1))

    year = moment.year
    if year >= 2007:
        begins, ends = sunday(year, 3, 2), sunday(year, 11, 1)
    else:  # daylight time ended on the last Sunday in October
        begins, ends = sunday(year, 4, 1), sunday(year, 11, 1) - timedelta(days=7)
    standard = moment - timedelta(hours=5)
    if begins <= standard.date() < ends:
        return (moment - timedelta(hours=4)).date().isoformat()
    return standard.date().isoformat()


def overtimes(game):
    """Number of overtimes, or None if the API's data can't tell us."""
    home = game.get("homeLineScores") or []
    away = game.get("awayLineScores") or []
    if len(home) < 4 or len(home) != len(away):
        return None
    if sum(home[:4]) != sum(away[:4]):  # not tied after regulation, so no overtime
        return 0 if sum(home[4:]) + sum(away[4:]) == 0 else None
    extra = len(home) - 4
    # Before 2022 the API often adds all overtimes together as one fifth period, so
    # one extra period could be any number of them. No team can score more than 8
    # points in a single overtime, so a higher total is also several added together.
    if extra == 1 and (game["season"] < 2022 or max(home[4], away[4]) > 8):
        return None
    return extra


def went_to_overtime(game):
    return len(game.get("homeLineScores") or []) > 4 and overtimes(game) != 0


def label_games(games):
    """Return {game id: 'regular' or 'postseason'}.

    The API calls most playoff games "regular". Usually a note gives them away. In
    some seasons whole rounds have no note, so those are worked out from the date.
    """
    def weekend(game):
        return date.fromisoformat(game_date(game)).isocalendar()[:2]

    types, marked_weekends = {}, set()
    for game in games:
        note = game.get("notes") or ""
        playoff = bool(PLAYOFF_NOTE.search(note))
        title_game = "championship" in note.lower() and not playoff
        postseason = playoff or ("postseason" in game["seasonType"] and not title_game)
        types[game["id"]] = "postseason" if postseason else "regular"
        if postseason and game.get("startDate"):
            marked_weekends.add(weekend(game))

    guessed, unsure = [], []
    for game in games:
        year = game["season"]
        if (types[game["id"]] == "postseason" or game.get("notes") or not game.get("startDate")
                or year < 2003 or year == 2020
                or not game["homeClassification"] == game["awayClassification"] == "fcs"):
            continue
        # The playoffs start on the Saturday after Thanksgiving, and rounds are played
        # on weekends. A midweek game is a rescheduled regular season game.
        november = date(year, 11, 1)
        thanksgiving = november + timedelta(days=(3 - november.weekday()) % 7 + 21)
        if (game_date(game) < (thanksgiving + timedelta(days=2)).isoformat()
                or date.fromisoformat(game_date(game)).weekday() < 4
                or weekend(game) in marked_weekends):
            continue
        label = f"{game_date(game)} {game['homeTeam']} - {game['awayTeam']}"
        if game["conferenceGame"]:  # a playoff rematch, or a late conference game
            unsure.append(label)
        else:
            types[game["id"]] = "postseason"
            guessed.append(label)
    if guessed:
        print("\nNot marked by the API, labeled postseason because of the date:\n  "
              + "\n  ".join(guessed))
    if unsure:
        print("\nLeft as regular, but could be playoff games. Please check:\n  "
              + "\n  ".join(unsure))
    return types


def add_id_columns(conn):
    """Add cfbd_id to school and game, so re-running never creates duplicates."""
    for table in ("school", "game"):
        columns = [row[1] for row in conn.execute(f"PRAGMA table_info({table})")]
        if "cfbd_id" not in columns:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN cfbd_id INTEGER")
        conn.execute(f"CREATE UNIQUE INDEX IF NOT EXISTS {table}_cfbd_id ON {table}(cfbd_id)")


def match_teams(conn, games, add_opponents):
    """Link API teams to school rows. Returns {API team id: school_id}."""
    teams = {}
    for game in games:
        for side in ("home", "away"):
            team_id = game[f"{side}Id"]
            name = game[f"{side}Team"]
            division = game.get(f"{side}Classification")
            # A team can be FCS one year and not the next; remember if it ever was.
            if team_id not in teams or division == "fcs":
                teams[team_id] = (name, division)

    schools = conn.execute("SELECT school_id, name, cfbd_id FROM school").fetchall()
    linked = {cfbd_id: school_id for school_id, _, cfbd_id in schools if cfbd_id is not None}
    unlinked = {simplify(name): (school_id, name)
                for school_id, name, cfbd_id in schools if cfbd_id is None}
    aliases = {simplify(other): simplify(name) for other, name in ALIASES.items()}

    candidates = {}
    for team_id, (name, _) in teams.items():
        if team_id not in linked:
            key = simplify(name)
            key = key if key in unlinked else aliases.get(key, key)
            candidates.setdefault(key, []).append(team_id)

    check, unmatched = [], []
    for key, team_ids in candidates.items():
        if key in unlinked and len(team_ids) == 1:
            school_id, school_name = unlinked[key]
            name, division = teams[team_ids[0]]
            conn.execute("UPDATE school SET cfbd_id = ? WHERE school_id = ?",
                         (team_ids[0], school_id))
            linked[team_ids[0]] = school_id
            if division not in ("fcs", "fbs"):
                check.append(f"{name} ({division or 'division unknown'}) -> {school_name}")
        else:  # unknown, or two different teams share one name
            unmatched += team_ids

    if check:
        print("\nMatched by name, but not listed as FCS or FBS. Check these are the same school:")
        for line in sorted(check):
            print(f"  {line}")

    missing_fcs = sorted((teams[t][0], t) for t in unmatched if teams[t][1] == "fcs")
    others = sorted((teams[t][0], t) for t in unmatched if teams[t][1] != "fcs")
    if missing_fcs:
        print("\nFCS schools with no match. Add each one to ALIASES or to your school table:")
        names = [name for _, name in unlinked.values()]
        for name, team_id in missing_fcs:
            close = difflib.get_close_matches(name, names, n=2, cutoff=0.6)
            print(f"  {name} (id {team_id})" + (f"  maybe: {', '.join(close)}" if close else ""))
    if others and add_opponents:
        for name, team_id in others:
            cursor = conn.execute("INSERT INTO school (name, cfbd_id) VALUES (?, ?)",
                                  (name, team_id))
            linked[team_id] = cursor.lastrowid
        print(f"\nAdded {len(others)} non-FCS opponents to school: "
              + ", ".join(name for name, _ in others))
    elif others:
        print(f"\n{len(others)} non-FCS opponents aren't in your school table "
              "(--add-opponents adds them):\n  " + ", ".join(name for name, _ in others))
    return linked


def save_games(conn, games, linked):
    types = label_games(games)
    added = updated = unchanged = skipped = 0
    for game in games:
        home, away = linked.get(game["homeId"]), linked.get(game["awayId"])
        if home is None or away is None:
            skipped += 1
            continue
        values = {
            "cfbd_id": game["id"],
            "season": game["season"],
            "date": game_date(game),
            "home_id": home,
            "away_id": away,
            "home_score": game.get("homePoints"),
            "away_score": game.get("awayPoints"),
            "neutral_site": int(bool(game.get("neutralSite"))),
            "game_type": types[game["id"]],
            "overtimes": overtimes(game),
        }
        existing = conn.execute("SELECT home_score, away_score FROM game WHERE cfbd_id = ?",
                                (game["id"],)).fetchone()
        if existing is None:
            conn.execute(f"INSERT INTO game ({', '.join(values)}) "
                         f"VALUES ({', '.join(':' + column for column in values)})", values)
            added += 1
        elif None in existing and values["home_score"] is not None:
            # Fill in a game that had no score yet. Games with scores are left
            # alone, so corrections you make by hand are never overwritten.
            conn.execute("UPDATE game SET date = :date, home_score = :home_score, "
                         "away_score = :away_score, overtimes = :overtimes "
                         "WHERE cfbd_id = :cfbd_id", values)
            updated += 1
        else:
            unchanged += 1
    print(f"\nGames: {added} new, {updated} updated, {unchanged} already saved, "
          f"{skipped} skipped (a team has no match)")


def print_unknown_overtimes(conn, games):
    """List overtime games whose number of overtimes still has to be looked up."""
    unknown = [game for game in games if went_to_overtime(game) and conn.execute(
        "SELECT 1 FROM game WHERE cfbd_id = ? AND overtimes IS NULL", (game["id"],)).fetchone()]
    if not unknown:
        return
    print(f"\n{len(unknown)} games went to overtime, but the API doesn't say how many "
          "overtimes. They're left blank:")
    counts = Counter(game["season"] for game in unknown)
    if len(counts) > 1:
        print("  " + ", ".join(f"{year}: {count}" for year, count in sorted(counts.items()))
              + "\n  (run one season by itself to list its games)")
    else:
        for game in unknown:
            print(f"  {game_date(game)} {game['homeTeam']} {game['homePoints']}, "
                  f"{game['awayTeam']} {game['awayPoints']}")


def print_records(conn, years):
    """Show win-loss records to compare with a source you trust."""
    print("\nMost wins, from the games above (compare a few with a known source):")
    for year in years:
        rows = conn.execute("""
            SELECT s.name, SUM(r.pf > r.pa) AS wins, SUM(r.pf < r.pa) AS losses,
                   SUM(r.pf = r.pa) AS ties
            FROM (SELECT home_id AS id, home_score AS pf, away_score AS pa
                    FROM game WHERE season = :year AND home_score IS NOT NULL
                  UNION ALL
                  SELECT away_id, away_score, home_score
                    FROM game WHERE season = :year AND home_score IS NOT NULL) r
            JOIN school s ON s.school_id = r.id
            GROUP BY s.school_id ORDER BY wins DESC, losses, s.name LIMIT 5""", {"year": year})
        records = [f"{name} {wins}-{losses}" + (f"-{ties}" if ties else "")
                   for name, wins, losses, ties in rows]
        print(f"  {year}: {', '.join(records) or 'no scores'}")


def main():
    parser = argparse.ArgumentParser(description="Import FCS games into FCS.db.")
    parser.add_argument("years", type=parse_years, help="a year (2019) or range (2015-2019)")
    parser.add_argument("--write", action="store_true", help="save to the database")
    parser.add_argument("--add-opponents", action="store_true",
                        help="add non-FCS opponents to the school table")
    args = parser.parse_args()

    if not DB_PATH.exists():
        sys.exit(f"Database not found: {DB_PATH}")
    key = read_key()

    games = []
    for year in args.years:
        season = fetch_games(year, key)
        print(f"{year}: {len(season)} games found")
        games += season
    games = clean_games(games)
    if not games:
        sys.exit("No games found, so there is nothing to save.")

    conn = sqlite3.connect(DB_PATH, isolation_level=None)
    try:
        if args.write:
            backup = sqlite3.connect(DB_PATH.with_name("FCS.backup.db"))
            conn.backup(backup)
            backup.close()
        conn.execute("PRAGMA foreign_keys = ON")
        # Everything happens in one transaction: it is all saved, or none of it is.
        conn.execute("BEGIN IMMEDIATE")
        add_id_columns(conn)
        linked = match_teams(conn, games, args.add_opponents)
        save_games(conn, games, linked)
        print_unknown_overtimes(conn, games)
        print_records(conn, args.years)
        if args.write:
            conn.execute("COMMIT")
            print("\nSaved. The previous version is in Data/FCS.backup.db.")
        else:
            conn.execute("ROLLBACK")
            print("\nPreview only, nothing was saved. Add --write to save.")
    except sqlite3.OperationalError as error:
        if "locked" not in str(error):
            raise
        sys.exit("The database is locked. Save and close it in DB Browser, then try again.")
    finally:
        conn.close()  # undoes anything that wasn't committed


if __name__ == "__main__":
    main()
