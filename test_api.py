import unittest, os, tempfile
from unittest.mock import patch
from fastapi.testclient import TestClient
from api import app

class Routes(unittest.TestCase):
    def test_access(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,DEMO_MODE="1", DB_FILE=tmp+"/http.db",OLLAMA_MODEL=""), TestClient(app) as client:
            self.assertEqual(client.get("/api/loans").status_code,401)
            def login(name):
                token=client.post("/api/demo/"+name).json()["token"]
                return {"Authorization":"Bearer "+token}
            a,b=login("maya"),login("tara")
            data=client.get("/api/loans",headers=a).json()
            self.assertEqual(data["total"],24)
            self.assertEqual(client.get("/api/loans/2048",headers=a).status_code,403)
            self.assertEqual(client.get("/api/loans/2048",headers=b).status_code,200)
            self.assertEqual(client.get("/api/loans",params={"cursor":data["cursor"]},headers=b).status_code,400)
            self.assertEqual(client.post("/api/evaluate",headers=a).json()["refusals"],3)
            self.assertEqual(client.post("/api/ask",headers=a,json="What is the late fee?").json()["claims"],[])
            client.delete("/api/session",headers=a)
            self.assertEqual(client.get("/api/audit",headers=a).status_code,401)
