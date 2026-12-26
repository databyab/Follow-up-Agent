import csv
import sqlite3

from app.config import DAY, MODE, ROOT
from app.db.repository import change


def connect(path=None):
    db = sqlite3.connect(path or ROOT / (MODE+".db"), check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.executescript("""
    create table if not exists invoice(
      id text primary key, customer text, contact text, amount integer, due text,
      state text default 'Ready', cycle integer default 0, started real, step integer default 0,
      next real, reply text default '', reason text default '', promised text,
      pledged integer, version integer default 0, replies integer default 0);
    create table if not exists events(at real,id text,detail text);
    create table if not exists delivery(mid text primary key,id text,cycle integer,step integer,
      subject text,body text,status text, unique(id,cycle,step));
    create table if not exists incoming(mid text primary key,id text,body text);
    create table if not exists scanned(ref text primary key);
    create table if not exists clock(offset real,day integer);
    """)
    if not db.execute("select * from clock").fetchone():
        db.execute("insert into clock values(0,?)", (DAY,))
    if db.execute("select day from clock").fetchone()[0] != DAY:
        raise ValueError("Restore DAY_SECONDS or archive the database before changing speed")
    with open(ROOT / "data/invoices.csv", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            db.execute("""insert or ignore into invoice(id,customer,contact,amount,due)
                        values(:invoice_no,:customer,:contact_name,:amount_inr,:due_date)""", row)
    for row in db.execute("select * from delivery where status='sending'").fetchall():
        change(db, row["id"], "Review", "Interrupted send. Check Sent folder before resuming.")
        db.execute("update delivery set status='uncertain' where mid=?", (row["mid"],))
    db.commit()
    return db
