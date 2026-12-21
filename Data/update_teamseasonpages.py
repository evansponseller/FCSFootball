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
            cursor.execute(f"SELECT * FROM game WHERE (home_id == {schoolid} OR away_id == {schoolid}) AND season == {i}")
            games = cursor.fetchall()
            cursor.execute(f"SELECT path FROM logo WHERE school_id={schoolid} AND {i} <= yearto AND {i} >= yearfrom")
            logo = cursor.fetchone()
            if logo == None:
                        logo = "../../white.png"
            else:
                logo = logo[0]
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
        <div style="display: flex; align-items: center; gap: 15px">
            <img src={logo}>
            <div>
                <h1>
                    {i} {name} {mascot} Schedule and Results
                </h1>
                <p>
                    <b> Record: </b> <br>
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
                gametype = game[10].capitalize()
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
                else:
                    result = 'Loss'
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