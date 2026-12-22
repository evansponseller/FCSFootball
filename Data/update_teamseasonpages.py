import sqlite3

conn = sqlite3.connect("C:/Users/evant/projects/FCS/FCSFootball/Data/FCS.db")
cursor = conn.cursor()
cursor.execute("SELECT * FROM school")
schools = cursor.fetchall()
for school in schools:
    schoolid = school[0]
    if school[2] != None:
        name = school[1]
        mascot = school[2]
        yearfrom = school[4]
        yearto = school[5]
        for i in range(yearto, yearfrom-1, -1):
            cursor.execute(f"SELECT * FROM game WHERE (home_id == {schoolid} OR away_id == {schoolid}) AND season == {i} ORDER BY date")
            games = cursor.fetchall()
            cursor.execute(f"SELECT path FROM logo WHERE school_id={schoolid} AND {i} <= yearto AND {i} >= yearfrom")
            logo = cursor.fetchone()
            if logo == None:
                logo = "../../white.png"
            else:
                logo = logo[0]
            cursor.execute(f"""SELECT SUM(CASE WHEN (g.home_id == {schoolid} AND g.home_score > g.away_score) OR (g.away_id == {schoolid} AND g.away_score > g.home_score) THEN 1 ELSE 0 END), 
                                SUM(CASE WHEN (g.home_id == {schoolid} AND g.home_score < g.away_score) OR (g.away_id == {schoolid} AND g.away_score < g.home_score) THEN 1 ELSE 0 END), 
                                SUM(CASE WHEN (g.home_id == {schoolid} AND g.home_score == g.away_score) OR (g.away_id == {schoolid} AND g.away_score == g.home_score) THEN 1 ELSE 0 END) 
                                FROM game g
                                WHERE g.season == {i}""")
            records = cursor.fetchone()
            if records[2] == 0:
                record = f"{records[0]}-{records[1]}"
            else:
                record = f"{records[0]}-{records[1]}-{records[2]}"
            cursor.execute(f"""SELECT SUM (CASE WHEN home_id == {schoolid} THEN home_score ELSE 0 END),
                                SUM (CASE WHEN away_id == {schoolid} THEN away_score ELSE 0 END),
                                SUM (CASE WHEN home_id == {schoolid} THEN away_score ELSE 0 END),
                                SUM (CASE WHEN away_id == {schoolid} THEN home_score ELSE 0 END) 
                                FROM game 
                                WHERE season=={i}""")
            allpts = cursor.fetchone()
            if records[0] != None and records[1] != None and records[2] != None and records[0]+records[1]+records[2] != 0:
                pointsfor = allpts[0] + allpts[1]
                pointsagainst = allpts[2] + allpts[3]
                ptsperg = pointsfor/(records[0]+records[1]+records[2])
                ptsperg = "{:.1f}".format(ptsperg)
                ptsagainstperg = pointsagainst/(records[0]+records[1]+records[2])
                ptsagainstperg = "{:.1f}".format(ptsagainstperg)
            else:
                pointsfor = 0
                pointsagainst = 0
                ptsperg = "{:.1f}".format(0.0)
                ptsagainstperg = "{:.1f}".format(0.0)
            f = open(f"C:/Users/evant/projects/FCS/FCSFootball/Webpages/Schools/{name}/{name}{i}.html", "w")
            message = f"""
<html>
    <head>
        <title>
            {i} {name}
        </title>
        <link rel="stylesheet" href="../../style.css">
    </head>
    <body>
        <a href="../../background.html">
            <button>
                Background
            </button>
        </a>
        <a href="../../schools.html">
            <button>
                Schools
            </button>
        </a>
        <a href="../../years.html">
            <button>
                Years
            </button>
        </a>
        <div style="display: flex; align-items: flex-start; gap: 15px; margin-top: 20px">
            <img src={logo}>
            <div>
                <h1 class="seasonheader">
                    {i} {name} {mascot} Schedule and Results
                </h1>
                <p>
                    <b> Record: </b> {record} <br>
                    <b> Conference: </b> <br>
                    <b> Conference Record: </b> <br>
                    <b> Coach: </b> <br>
                    <b> Points For: </b> {pointsfor} <br>
                    <b> Points/G: </b> {ptsperg} <br>
                    <b> Points Against: </b> {pointsagainst} <br>
                    <b> Opp Pts/G: </b> {ptsagainstperg} <br>
                </p>
            </div>
        </div>
        <table>
            <thead>
                <th> Date </th>
                <th> School </th>
                <th> Location </th>
                <th> Opponent </th>
                <th> Pts </th>
                <th> Opp </th>
                <th> Result </th>
                <th> Game Type </th>
            </thead>
"""
            for game in games:
                date = game[2]
                gametype = game[10].title()
                if schoolid == game[4]:
                    location = '@'
                    opponent = schools[game[3]-1][1]
                    pts = game[6]
                    opppts = game[5]
                else:
                    location = 'vs'
                    opponent = schools[game[4]-1][1]
                    pts = game[5]
                    opppts = game[6]
                if pts > opppts:
                    result = 'Win'
                elif pts < opppts:
                    result = 'Loss'
                else:
                    result = 'Tie'
                if game[9] == 1:
                    location = 'N'
                elif game[9] == 2:
                    location = '?'
                message = message + f"""
            <tr>
                <th> {date} </th>
                <th> {name} </th>
                <th> {location} </th>
                <th> <a href="../{opponent}/{opponent}{i}.html"> {opponent} </a> </th>
                <th> {pts} </th>
                <th> {opppts} </th>
                <th> {result} </th>
                <th> {gametype} </th>
            </tr>
"""
            message = message + """
        </table>
    </body>
</html>
                        """
            f.write(message)
            f.close()
cursor.close()
conn.close()