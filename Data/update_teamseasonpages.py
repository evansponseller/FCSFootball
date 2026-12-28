import sqlite3

conn = sqlite3.connect("C:/Users/evant/projects/FCS/FCSFootball/Data/FCS.db")
cursor = conn.cursor()
cursor.execute("SELECT * FROM school")
schools = cursor.fetchall()
for school in schools:
    schoolid = school[0]
    if school[2] != None:
        foldername = school[1]
        yearfrom = school[4]
        yearto = school[5]
        cursor.execute(f"SELECT season FROM team_season WHERE school_id == {schoolid}")
        years = cursor.fetchall()
        yearlist = []
        for year in years:
            yearlist.append(year[0])
        for i in range(len(yearlist) - 1, -1, -1):
            cursor.execute(f"SELECT * FROM game WHERE (home_id == {schoolid} OR away_id == {schoolid}) AND season == {yearlist[i]} ORDER BY date")
            games = cursor.fetchall()
            cursor.execute(f"SELECT path FROM logo WHERE school_id={schoolid} AND {yearlist[i]} <= yearto AND {yearlist[i]} >= yearfrom")
            logo = cursor.fetchone()
            if logo == None:
                logo = "../../white.png"
            else:
                logo = logo[0]
            cursor.execute(f"""SELECT SUM(CASE WHEN (g.home_id == {schoolid} AND g.home_score > g.away_score) OR (g.away_id == {schoolid} AND g.away_score > g.home_score) THEN 1 ELSE 0 END), 
                                SUM(CASE WHEN (g.home_id == {schoolid} AND g.home_score < g.away_score) OR (g.away_id == {schoolid} AND g.away_score < g.home_score) THEN 1 ELSE 0 END), 
                                SUM(CASE WHEN (g.home_id == {schoolid} AND g.home_score == g.away_score) OR (g.away_id == {schoolid} AND g.away_score == g.home_score) THEN 1 ELSE 0 END) 
                                FROM game g
                                WHERE g.season == {yearlist[i]}""")
            records = cursor.fetchone()
            if records[2] == 0:
                record = f"{records[0]}-{records[1]}"
            else:
                record = f"{records[0]}-{records[1]}-{records[2]}"
            cursor.execute(f"""SELECT SUM(CASE WHEN (g.home_id == {schoolid} AND g.home_score > g.away_score) OR (g.away_id == {schoolid} AND g.away_score > g.home_score) THEN 1 ELSE 0 END), 
                                            SUM(CASE WHEN (g.home_id == {schoolid} AND g.home_score < g.away_score) OR (g.away_id == {schoolid} AND g.away_score < g.home_score) THEN 1 ELSE 0 END), 
                                            SUM(CASE WHEN (g.home_id == {schoolid} AND g.home_score == g.away_score) OR (g.away_id == {schoolid} AND g.away_score == g.home_score) THEN 1 ELSE 0 END) 
                                            FROM game g
                                            WHERE g.season == {yearlist[i]} AND g.conference_game == 1""")
            conferencerecords = cursor.fetchone()
            if conferencerecords[2] == 0:
                conferencerecord = f"{conferencerecords[0]}-{conferencerecords[1]}"
            else:
                conferencerecord = f"{conferencerecords[0]}-{conferencerecords[1]}-{conferencerecords[2]}"
            cursor.execute(f"""SELECT SUM (CASE WHEN home_id == {schoolid} THEN home_score ELSE 0 END),
                                SUM (CASE WHEN away_id == {schoolid} THEN away_score ELSE 0 END),
                                SUM (CASE WHEN home_id == {schoolid} THEN away_score ELSE 0 END),
                                SUM (CASE WHEN away_id == {schoolid} THEN home_score ELSE 0 END) 
                                FROM game 
                                WHERE season=={yearlist[i]}""")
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
            cursor.execute(f"SELECT * FROM team_season WHERE school_id == {schoolid} AND season == {yearlist[i]}")
            seasonstats = cursor.fetchone()
            name = seasonstats[3]
            mascot = seasonstats[4]
            conference = seasonstats[5]
            coach = seasonstats[7]
            f = open(f"C:/Users/evant/projects/FCS/FCSFootball/Webpages/Schools/{foldername}/{foldername}{yearlist[i]}.html", "w")
            message = f"""
<html>
    <head>
        <title>
            {yearlist[i]} {name}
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
                    {yearlist[i]} {name} {mascot} Schedule and Results
                </h1>
                <p>
                    <b> Record: </b> {record} <br>
                    <b> Conference: </b> {conference} <br>
                    <b> Conference Record: </b> {conferencerecord} <br>
                    <b> Coach: </b> {coach} <br>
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
                <th> Conference </th>
                <th></th>
                <th> Pts </th>
                <th> Opp </th>
                <th> Game Type </th>
            </thead>
"""
            for game in games:
                date = game[2]
                gametype = game[10].title()
                if schoolid == game[4]:
                    location = '@'
                    oppid = game[3]
                    opponent = schools[oppid-1][1]
                    pts = game[6]
                    opppts = game[5]
                else:
                    location = 'vs'
                    oppid = game[4]
                    opponent = schools[oppid-1][1]
                    pts = game[5]
                    opppts = game[6]
                if pts > opppts:
                    result = 'W'
                elif pts < opppts:
                    result = 'L'
                else:
                    result = 'T'
                if game[9] == 1:
                    location = 'N'
                elif game[9] == 2:
                    location = '?'
                cursor.execute(f"SELECT conference FROM team_season WHERE school_id == {oppid} AND season == {yearlist[i]}")
                validopponent = cursor.fetchone()
                if validopponent != None:
                    link = f"../{opponent}/{opponent}{yearlist[i]}.html"
                    message = message + f"""
            <tr class="row">
                <th> {date} </th>
                <th> {name} </th>
                <th> {location} </th>
                <th> <a href="{link}"> {opponent} </a> </th>
                <th> {validopponent[0]} </th>
                <th> {result} </th>
                <th> {pts} </th>
                <th> {opppts} </th>
                <th> {gametype} </th>
            </tr>
                    """
                else:
                    message = message + f"""
            <tr class="row">
                <th> {date} </th>
                <th> {name} </th>
                <th> {location} </th>
                <th> {opponent} </th>
                <th> Non-FCS </th>
                <th> {result} </th>
                <th> {pts} </th>
                <th> {opppts} </th>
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