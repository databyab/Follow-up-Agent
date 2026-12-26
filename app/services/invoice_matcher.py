import re
from app.db import repository as repo
from app.services.workflow import receive


def match(db, msg, mid, text, day):
    refs = re.findall(r"<[^<>]+>",str(msg.get("In-Reply-To",""))+" "+str(msg.get("References","")))
    hits = set()
    for ref in refs:
        hit = repo.lookup_thread(db, ref)
        if hit:
            hits.add(tuple(hit))
    subject = set(re.findall(r"\bINV-\d+\b", str(msg.get("Subject","")).upper()))
    # Missing threading headers are insufficient to trust payment information.
    # Stop only known active candidates explicitly named in the subject.
    if not hits:
        for key in subject:
            try:
                candidate = repo.get(db, key)
            except ValueError:
                continue
            if candidate and candidate["state"] in ("Chasing","Promised"):
                repo.change(db,key,"Review","Missing thread headers. Check dedicated inbox.")
        repo.remember(db, mid, "?", "Unmatched thread")
        repo.log(db,"?","Unmatched sender thread. Inspect dedicated inbox · "+str(msg.get("Subject","")))
        return
    key,cycle = sorted(hits)[0]
    conflict = len(hits)>1 or bool(subject-{key}) or repo.get(db,key)["cycle"]!=cycle
    receive(db,key,mid,text,day,conflict)
    for other,_ in hits:
        if other!=key and repo.get(db,other)["state"] not in ("Closed","Paid"):
            repo.change(db,other,"Review","Conflicting email threads")
