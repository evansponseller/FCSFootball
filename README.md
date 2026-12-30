# FCS Football

A reference website for FCS (Football Championship Subdivision) college football, modeled on [Sports Reference](https://www.sports-reference.com/). It covers team results from 1978, the first season of Division I-AA, through 2026.

The data lives in a SQLite database, and Python scripts turn it into static HTML pages.

## What's on the site

- **Schools:** all 128 current and 56 former FCS schools, with their years, overall and postseason records, ranked seasons, and conference championships
- **School pages:** a year-by-year history with each season's record and postseason result
- **Season pages:** the full schedule with scores, plus the team's coach, conference, overall and conference records, and points for and against
- **Years:** the national champion for each season

## The data

| Table | Rows | Contents |
|---|---|---|
| `game` | 33,898 | Date, teams, score, overtimes, site, game type, and whether it was a conference game |
| `team_season` | 5,341 | Each team's name, mascot, conference, coach, final rank, and whether it won its conference that season |
| `school` | 652 | FCS schools and their non-FCS opponents |
| `logo` | 493 | Logo image paths and the years each logo was used |

Some columns use codes:

| Column | Values |
|---|---|
| `game.neutral_site` | `0` home game, `1` neutral site, `2` location unknown |
| `game.game_type` | `regular`, `Conference Championship`, `Celebration Bowl`, or a playoff round such as `Quarterfinals` |
| `game.conference_game` | `1` conference game, `0` not. Postseason and conference championship games are `0` |
| `team_season.final_rank` | `0` if unranked |
| `team_season.conf_champ` | `1` won or shared the conference title, `0` did not |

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

The import does not fill in `conference_game` or anything in `team_season`, and it labels every playoff game `postseason` and conference championship games `regular`. Update those yourself after importing.

## Known gaps

- Some schedules are incomplete, mainly in 1982 and 1996.
- 374 games from 1997 to 2008 have an unknown location.
- 27 team seasons have no coach listed.
- Where sources disagreed on a score, a few conflicts are still unconfirmed.
- Some conference records differ from the official ones. For example, Pioneer League records for 2001–05 count every game between members, while the league counted only division games.

## Planned

- A page for each year
- The background page, covering the history of the FCS
- Player data
