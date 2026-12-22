import sqlite3

conn = sqlite3.connect("C:/Users/evant/projects/FCS/FCSFootball/Data/FCS.db")
cursor = conn.cursor()
cursor.execute('SELECT * FROM school WHERE "to" == 2026 ORDER BY name')
currschools = cursor.fetchall()
f = open("C:/Users/evant/projects/FCS/FCSFootball/Webpages/schools.html", "w")
message = """
<html>
    <head>
        <link rel="stylesheet" href="../Webpages/style.css">
        <title>
            Schools
        </title>
    </head>
    <body>
        <a href="background.html">
            <button>
                Background
            </button>
        </a>
        <a href="schools.html">
            <button>
                Schools
            </button>
        </a>
        <a href="years.html">
            <button>
                Years
            </button>
        </a>
        <h1>
            128 Current FCS Schools
        </h1>
    </body>
    <table>
        <thead>
            <tr>
                <th> School </th>
                <th> From </th>
                <th> To </th>
                <th> Yrs </th>
                <th> G </th>
                <th> W </th>
                <th> L </th>
                <th> T </th>
                <th> Pct </th>
                <th> Current Conference </th>
            </tr>
        </thead>
"""
i = 1
for school in currschools:
    schoolid = school[0]
    name = school[1]
    yearfrom = school[4]
    yearto = school[5]
    cursor.execute(f"SELECT SUM(CASE WHEN (school_id == {schoolid}) THEN 1 ELSE 0 END) FROM team_season")
    years = cursor.fetchone()
    cursor.execute(f"""SELECT SUM(CASE WHEN (g.home_id == {schoolid} AND g.home_score > g.away_score) OR (g.away_id == {schoolid} AND g.away_score > g.home_score) THEN 1 ELSE 0 END), 
                        SUM(CASE WHEN (g.home_id == {schoolid} AND g.home_score < g.away_score) OR (g.away_id == {schoolid} AND g.away_score < g.home_score) THEN 1 ELSE 0 END), 
                        SUM(CASE WHEN (g.home_id == {schoolid} AND g.home_score == g.away_score) OR (g.away_id == {schoolid} AND g.away_score == g.home_score) THEN 1 ELSE 0 END) 
                        FROM game g
                        WHERE g.season IN (SELECT season FROM team_season WHERE school_id == {schoolid})""")
    games = cursor.fetchone()
    wins = games[0]
    losses = games[1]
    ties = games[2]
    totalgames = wins + losses + ties
    if wins != None and losses != None and ties != None and wins + losses + ties != 0:
        pct = (wins + ties * 0.5) / totalgames
        pct = "{:.3f}".format(pct)
    else:
        pct = "{:.3f}".format(0.000)
    cursor.execute(f"SELECT conference FROM team_season WHERE season == 2026 AND school_id == {schoolid}")
    conference = cursor.fetchone()
    message = message + f"""
        <tr>
            <th> <a href="./Schools/{name}/{name}.html"> {name} </th>
            <th> {yearfrom} </th>
            <th> {yearto} </th>
            <th> {years[0]} </th>
            <th> {totalgames} </th>
            <th> {wins} </th>
            <th> {losses} </th>
            <th> {ties} </th>
            <th> {pct} </th>
            <th> {conference[0]} </th>
        </tr>
"""
    if i == 20:
        message = message + """
    </table>
    <table>
        <thead>
            <tr>
                <th> School </th>
                <th> From </th>
                <th> To </th>
                <th> Yrs </th>
                <th> G </th>
                <th> W </th>
                <th> L </th>
                <th> T </th>
                <th> Pct </th>
                <th> Current Conference </th>
            </tr>
        </thead>
"""
        i = 1
    else:
        i += 1
message = message + """
    </table>
    <h1>
        56 Former FCS Schools
    </h1>
    <table>
        <thead>
            <th> School </th>
            <th> From </th>
            <th> To </th>
            <th> Yrs </th>
            <th> G </th>
            <th> W </th>
            <th> L </th>
            <th> T </th>
            <th> Pct </th>
            <th> Note </th>
        </thead>
"""
cursor.execute('SELECT * FROM school WHERE "to" < 2026 ORDER BY name')
formerschools = cursor.fetchall()
i = 1
for school in formerschools:
    schoolid = school[0]
    name = school[1]
    yearfrom = school[4]
    yearto = school[5]
    note = school[7]
    cursor.execute(f"SELECT SUM(CASE WHEN (school_id == {schoolid}) THEN 1 ELSE 0 END) FROM team_season")
    years = cursor.fetchone()
    cursor.execute(f"""SELECT SUM(CASE WHEN (g.home_id == {schoolid} AND g.home_score > g.away_score) OR (g.away_id == {schoolid} AND g.away_score > g.home_score) THEN 1 ELSE 0 END), 
                        SUM(CASE WHEN (g.home_id == {schoolid} AND g.home_score < g.away_score) OR (g.away_id == {schoolid} AND g.away_score < g.home_score) THEN 1 ELSE 0 END), 
                        SUM(CASE WHEN (g.home_id == {schoolid} AND g.home_score == g.away_score) OR (g.away_id == {schoolid} AND g.away_score == g.home_score) THEN 1 ELSE 0 END) 
                        FROM game g
                        WHERE g.season IN (SELECT season FROM team_season WHERE school_id == {schoolid})""")
    games = cursor.fetchone()
    wins = games[0]
    losses = games[1]
    ties = games[2]
    totalgames = wins + losses + ties
    if wins != None and losses != None and ties != None and wins + losses + ties != 0:
        pct = (wins + ties * 0.5) / totalgames
        pct = "{:.3f}".format(pct)
    else:
        pct = "{:.3f}".format(0.000)
    message = message + f"""
        <tr>
            <th> <a href="./Schools/{name}/{name}.html"> {name} </th>
            <th> {yearfrom} </th>
            <th> {yearto} </th>
            <th> {years[0]} </th>
            <th> {totalgames} </th>
            <th> {wins} </th>
            <th> {losses} </th>
            <th> {ties} </th>
            <th> {pct} </th>
            <th> {note} </th>
        </tr>
"""
    if i == 20:
        message = message + """
    </table>
    <table>
        <thead>
            <tr>
                <th> School </th>
                <th> From </th>
                <th> To </th>
                <th> Yrs </th>
                <th> G </th>
                <th> W </th>
                <th> L </th>
                <th> T </th>
                <th> Pct </th>
                <th> Current Conference </th>
            </tr>
        </thead>
"""
        i = 1
    else:
        i += 1
message = message + """
    </table>
"""
f.write(message)
f.close()
cursor.close()
conn.close()