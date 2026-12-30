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
        location = school[3]
        yearfrom = school[4]
        yearto = school[5]
        cursor.execute(f"SELECT season FROM team_season WHERE school_id == {schoolid}")
        seasons = cursor.fetchall()
        seasons = len(seasons)
        cursor.execute(f"""SELECT SUM(CASE WHEN (g.home_id == {schoolid} AND g.home_score > g.away_score) OR (g.away_id == {schoolid} AND g.away_score > g.home_score) THEN 1 ELSE 0 END), 
                            SUM(CASE WHEN (g.home_id == {schoolid} AND g.home_score < g.away_score) OR (g.away_id == {schoolid} AND g.away_score < g.home_score) THEN 1 ELSE 0 END), 
                            SUM(CASE WHEN (g.home_id == {schoolid} AND g.home_score == g.away_score) OR (g.away_id == {schoolid} AND g.away_score == g.home_score) THEN 1 ELSE 0 END) 
                            FROM game g
                            WHERE g.season IN (SELECT season FROM team_season WHERE school_id == {schoolid})""")
        schoolgames = cursor.fetchall()
        cursor.execute(f"SELECT path FROM logo WHERE school_id == {schoolid} AND yearto == {yearto}")
        logo = cursor.fetchone()
        if logo == None:
            logo = "../../white.png"
        else:
            logo = logo[0]
        f = open(f"C:/Users/evant/projects/FCS/FCSFootball/Webpages/Schools/{name}/{name}.html", "w")
        message = f"""
<html>
    <head>
        <title>
            {name}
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
        <br>
        <div style="display: flex; align-items: center; gap: 15px">
            <img src="{logo}">
            <div>
                <h1>
                    {name} {mascot} School History
                </h1>
                <p>
                    <b> Seasons: </b> {seasons} ({yearfrom} to {yearto}) <br>
                    <b> Record (W-L-T): </b> {schoolgames[0][0]}-{schoolgames[0][1]}-{schoolgames[0][2]} <br>
                    <b> Location: </b> {location} <br>
                </p>
            </div>
        </div>
        <table>
            <thead>
                <th> Year </th>
                <th> W </th>
                <th> L </th>
                <th> T </th>
                <th> Pct </th>
                <th> Result </th>
            </thead>
        """
        if schoolgames[0][0] != None:
            cursor.execute(f"SELECT season FROM team_season WHERE school_id == {schoolid}")
            years = cursor.fetchall()
            yearlist = []
            for year in years:
                yearlist.append(year[0])
            for i in range(len(yearlist) - 1, -1, -1):
                cursor.execute(f"""SELECT SUM(CASE WHEN (g.home_id == {schoolid} AND g.home_score > g.away_score) OR (g.away_id == {schoolid} AND g.away_score > g.home_score) THEN 1 ELSE 0 END) AS wins, 
                                    SUM(CASE WHEN (g.home_id == {schoolid} AND g.home_score < g.away_score) OR (g.away_id == {schoolid} AND g.away_score < g.home_score) THEN 1 ELSE 0 END) AS losses, 
                                    SUM(CASE WHEN (g.home_id == {schoolid} AND g.home_score == g.away_score) OR (g.away_id == {schoolid} AND g.away_score == g.home_score) THEN 1 ELSE 0 END) AS ties 
                                    FROM game g
                                    WHERE g.season == {yearlist[i]}""")
                yearresult = cursor.fetchall()
                if yearresult[0][0] != None and yearresult[0][1] != None and yearresult[0][2] != None and yearresult[0][0] + yearresult[0][1] + yearresult[0][2] != 0:
                    pct = (yearresult[0][0] + yearresult[0][2] * 0.5) / (yearresult[0][0] + yearresult[0][1] + yearresult[0][2])
                    pct = "{:.3f}".format(pct)
                else:
                    pct = "{:.3f}".format(0.000)
                link = f"{name}{yearlist[i]}.html"
                cursor.execute(f"SELECT * FROM game WHERE (home_id == {schoolid} OR away_id == {schoolid}) AND season == {yearlist[i]} ORDER BY date DESC")
                result = cursor.fetchone()
                if result != None and result[10] != "regular" and result[10] != "Conference Championship":
                    if (result[3] == schoolid and result[5] > result[6]) or (result[4] == schoolid and result[5] < result[6]):
                        seasonresult = f"Won {result[10]}"
                    else:
                        seasonresult = f"Lost {result[10]}"
                else:
                    seasonresult = "" 
                message = message + f"""
            <tr class="row">
                <th> <a href="{link}"> {yearlist[i]} </a> </th>
                <th> {yearresult[0][0]} </th>
                <th> {yearresult[0][1]} </th>
                <th> {yearresult[0][2]} </th>
                <th> {pct} </th>
                <th> {seasonresult} </th>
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