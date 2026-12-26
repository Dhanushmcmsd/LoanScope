from contextlib import asynccontextmanager
import time, secrets, os
from fastapi import FastAPI, Depends, HTTPException, Header, Query, Body
from fastapi.staticfiles import StaticFiles
import ledger, rag

@asynccontextmanager
async def lifespan(app):
    ledger.setup()
    yield

app = FastAPI(title="LoanScope", lifespan=lifespan)
sessions = {}

@app.post("/api/demo/{name}")
def login(name: str):
    if name not in ledger.USERS or os.getenv("DEMO_MODE") != "1":
        raise HTTPException(403)
    now = time.time()
    for key, (_, expiry) in list(sessions.items()):
        if expiry <= now:
            sessions.pop(key, None)
    token = secrets.token_urlsafe(32)
    sessions[token] = (name, now + 1800)
    ledger.log(name,"Sign in")
    return {"token":token}

def current(authorization: str = Header("")):
    actor, expiry = sessions.get(authorization.removeprefix("Bearer "), (None,0))
    if expiry <= time.time() or not authorization.startswith("Bearer "):
        raise HTTPException(401)
    return actor

@app.delete("/api/session")
def logout(user=Depends(current), authorization: str = Header("")):
    sessions.pop(authorization[7:], None)
    ledger.log(user,"Sign out")
    return {"ok":True}

@app.get("/api/loans")
def loans(status: str="", cursor: str=Query("",max_length=128), user=Depends(current)):
    try:
        return ledger.report(user,status,cursor)
    except ValueError:
        ledger.log(user,"Invalid report request","Denied")
        raise HTTPException(400,"Invalid filter or cursor")

@app.get("/api/loans/{number}")
def detail(number:int, user=Depends(current)):
    try:
        if not 0 < number < 2147483648:
            raise PermissionError
        return ledger.report(user,record=number)["rows"][0]
    except PermissionError:
        raise HTTPException(403,"Record unavailable for this account")

@app.get("/api/audit")
def audit(user=Depends(current)):
    return ledger.history(user)

@app.post("/api/ask")
def ask(question:str=Body(min_length=3,max_length=300), user=Depends(current)):
    ledger.log(user,"Policy question")
    try:
        return rag.answer(question)
    except (ValueError,KeyError,OSError,TypeError):
        raise HTTPException(502,"Check the local model and try again")

@app.post("/api/evaluate")
def evaluate(user=Depends(current)):
    ledger.log(user,"Policy evaluation")
    try:
        return rag.evaluate()
    except (ValueError,KeyError,OSError,TypeError):
        raise HTTPException(502,"Evaluation failed. Check the local model.")

if os.path.isdir("dist"):
    app.mount("/",StaticFiles(directory="dist",html=True))
