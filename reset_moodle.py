import sqlite3

con = sqlite3.connect("data/memoria.db")
con.execute("DELETE FROM estado WHERE clave = 'moodle'")
con.commit()
con.close()
print("Listo: el vigilante volverá a revisar Moodle en su próxima corrida.")