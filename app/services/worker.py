from app import config
from app.db import repository as repo
from app.email import sender, receiver
from app.services.scheduler import tick


def worker(stop, runtime):
    db = runtime.db
    while not stop.is_set():
        with runtime.lock:
            try:
                with db:
                    if config.MODE == "live":
                        receiver.poll(db)
                    tick(db, sender.send)
                runtime.health = "Running" if config.MODE == "live" else "Simulation · no mail sent"
            except Exception as exc:
                runtime.health = f"Cycle blocked · {type(exc).__name__} · check settings and inbox"
                with db:
                    if not repo.has_event(db, runtime.health):
                        repo.log(db, "!", runtime.health)
        stop.wait(15 if config.MODE == "live" else 1)
