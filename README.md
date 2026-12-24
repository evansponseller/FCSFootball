# FCS Football

A reference website for FCS (Football Championship Subdivision) college football, modeled on [Sports Reference](https://www.sports-reference.com/). It covers team results from 1978, the first season of Division I-AA, through 2026.

The data lives in a SQLite database, and Python scripts turn it into static HTML pages.

## What's on the site

- **Schools:** every current and former FCS school, with its years, all-time record, and winning percentage
- **School pages:** a year-by-year history with each season's record and playoff result
- **Season pages:** a full schedule with scores, plus points per game for and against
- **Years:** the national champion for each season

## The data

| Table | Rows | Contents |
|---|---|---|
| `game` | 33,877 | Date, teams, score, overtimes, site, and playoff round |
| `team_season` | 5,341 | Each team's name, mascot, conference, coach, and final rank that season |
| `school` | 652 | FCS schools and their non-FCS opponents |
| `logo` | 493 | Logo image paths and the years each logo was used |

In the `game` table, `neutral_site` is `0` for a home game, `1` for a neutral site, and `2` when the location is unknown.

### Sources

- [CollegeFootballData.com](https://collegefootballdata.com/) API
- Wikipedia season, conference, and coaching pages
- [stats.ncaa.org](https://stats.ncaa.org/) team schedules
- School athletics archives

## Project structure

```
FCSFootball/
├── Data/
│   ├── FCS.db                      SQLite database
│   ├── importgames.py              imports games from the CollegeFootballData API
│   ├── update_schoolspage.py       builds the schools list
│   ├── update_teampage.py          builds each school's history page
│   └── update_teamseasonpages.py   builds each season page
└── Webpages/
    ├── schools.html
    ├── years.html
    ├── style.css
    └── Schools/                    one folder of pages per school
```

## Running it

You need Python 3. There are no packages to install.

**View the site:** open `Webpages/schools.html` in a browser.

**Rebuild the pages** after changing the database:

```
python Data/update_schoolspage.py
python Data/update_teampage.py
python Data/update_teamseasonpages.py
```

These three scripts use absolute file paths, so change the paths in them to match where you cloned the project.

**Import games** (needs a free [API key](https://collegefootballdata.com/key)). Create a file named `.env` in the project folder:

```
CFBD_API_KEY=your-key
```

Then run:

```
python Data/importgames.py 2025            # preview, saves nothing
python Data/importgames.py 2025 --write    # save to the database
```

Saving first backs up the database to `Data/FCS.backup.db`.

## Known gaps

- Some schedules are incomplete, mainly for smaller programs in 1996.
- 368 games have an unknown location.
- 27 team seasons have no coach listed.
- Where sources disagreed on a score, a few conflicts are still unconfirmed.

## Planned

- Conference, conference record, and coach on the season pages
- A page for each year
- The background page, covering the history of the FCS
- Player data
