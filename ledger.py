import os, sqlite3, hashlib, hmac, json, secrets
from contextlib import contextmanager

URL = os.getenv("DATABASE_URL")
KEY = os.getenv("SESSION_SECRET", secrets.token_hex(32)).encode()
USERS = {"maya": ("Cedar", "Indiranagar"), "dev": ("Cedar", None),
         "tara": ("Willow", None)}

@contextmanager
def database():
    if URL:
        import psycopg
        from psycopg.rows import dict_row
        db = psycopg.connect(URL, row_factory=dict_row)
    else:
        db = sqlite3.connect(os.getenv("DB_FILE", "demo.db"))
        db.row_factory = sqlite3.Row
    try:
        with db:
            yield lambda sql, args=(): db.execute(sql.replace("?", "%s") if URL else sql, args)
    finally:
        db.close()

def setup():
    with database() as q:
        q("CREATE TABLE IF NOT EXISTS loans(id INTEGER PRIMARY KEY, company TEXT, branch TEXT, borrower TEXT, amount INTEGER, status TEXT)")
        q("CREATE INDEX IF NOT EXISTS scope_idx ON loans(company, branch, id)")
        q("CREATE TABLE IF NOT EXISTS audit(actor TEXT, action TEXT, outcome TEXT, stamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
        for company, base in [("Cedar",1000), ("Willow",2000)]:
            for i in range(1,49):
                name = ["Aster","Iris","Nova","Pine","Lumen","Orbit"][i%6]
                q("INSERT INTO loans VALUES(?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING",
                  (base+i, company, ["Indiranagar","Whitefield"][i%2],
                   name+" "+["Studio","Works","Labs","Supply","Foods","Craft","Design","Retail"][(i-1)//6],
                   80000+i*12900, ["Current","Review","Overdue"][i%3]))

def log(user, action, outcome="Allowed"):
    with database() as q:
        q("INSERT INTO audit(actor,action,outcome) VALUES(?,?,?)",(user,action,outcome))

def history(user):
    with database() as q:
        return [dict(r) for r in q("SELECT * FROM audit WHERE actor=? ORDER BY stamp DESC LIMIT 30",(user,))]

def signature(*values):
    return hmac.new(KEY,json.dumps(values).encode(),"sha256").hexdigest()

def report(user, status="", cursor="", record=None):
    company, branch = USERS[user]
    where, args = "company=?", [company]
    if branch:
        where += " AND branch=?"
        args.append(branch)
    if status:
        if status not in ("Current","Review","Overdue"):
            raise ValueError
        where += " AND status=?"
        args.append(status)
    if record is not None:
        where += " AND id=?"
        args.append(record)
    with database() as q:
        stats = dict(q("SELECT count(*) AS total, coalesce(sum(amount),0) AS balance FROM loans WHERE "+where,args).fetchone())
        if cursor:
            last, mac = cursor.split(".",1)
            if not hmac.compare_digest(signature(user,company,branch,status,last),mac):
                raise ValueError
            where += " AND id<?"
            args.append(int(last))
        rows = [dict(r) for r in q("SELECT * FROM loans WHERE "+where+" ORDER BY id DESC LIMIT 7",args)]
    if record is not None and not rows:
        log(user,"Open loan","Denied")
        raise PermissionError
    log(user,"Open loan" if record is not None else "Report "+(status or "All"))
    token = ""
    if len(rows)>6:
        last = str(rows[5]["id"])
        token = last+"."+signature(user,company,branch,status,last)
    return dict(rows=rows[:6], cursor=token, **stats)
