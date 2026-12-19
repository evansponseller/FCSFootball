import sqlite3

conn = sqlite3.connect("C:/Users/evant/projects/FCS/FCSFootball/Data/FCS.db")
cursor = conn.cursor()
cursor.execute("SELECT * FROM school")
rows = cursor.fetchall()
for row in rows:
    name = row[1]
    mascot = row[2]
    f = open(f"C:/Users/evant/projects/FCS/FCSFootball/Webpages/Schools/{name}/{name}.html", "w")
    message = f"""
    <html>
        <head>
            <title>
                {name}
            </title>
        </head>
        <body>
            <h1>
                {name} {mascot}
            </h1>
        </body>
    </html>
    """
    f.write(message)
    f.close()
cursor.close()
conn.close()