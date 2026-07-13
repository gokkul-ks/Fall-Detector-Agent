import sqlite3
from database.database import pwd_context

def main():
    conn = sqlite3.connect("database/fall_detection.db")
    conn.row_factory = sqlite3.Row
    users = conn.execute("select * from users").fetchall()
    conn.close()
    
    for u in users:
        print(f"User: {u['username']}")
        print(f"Hash in DB: {u['password_hash']}")
        # Test candidate passwords
        for candidate in ["admin123", "caretaker123", "guest123", "admin", "caretaker", "guest"]:
            res = pwd_context.verify(candidate, u['password_hash'])
            if res:
                print(f"  -> MATCHED: password is '{candidate}'")
                break
        else:
            print("  -> NO MATCH")

if __name__ == '__main__':
    main()
