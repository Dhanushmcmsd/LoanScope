import os, unittest, tempfile, json
from unittest.mock import patch
from io import BytesIO
import ledger, rag

class Core(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        env = patch.dict(os.environ, DB_FILE=temp.name+"/test.db", OLLAMA_MODEL="")
        env.start()
        self.addCleanup(env.stop)
        ledger.setup()

    def test_scope(self):
        self.assertEqual(ledger.report("maya")["total"],24)
        self.assertEqual(ledger.report("dev")["total"],48)
        for number in (1047,2048,9999):
            with self.assertRaises(PermissionError):
                ledger.report("maya",record=number)
        self.assertEqual(ledger.report("tara",record=2048)["rows"][0]["company"],"Willow")
        self.assertTrue(all(e["actor"]=="maya" for e in ledger.history("maya")))
        self.assertIn("Denied",[e["outcome"] for e in ledger.history("maya")])

    def test_cursor_scope(self):
        cursor=ledger.report("maya")["cursor"]
        for actor,status,token in [("tara","",cursor),("dev","",cursor),("maya","Review",cursor),("maya","",cursor+"0")]:
            with self.assertRaises(ValueError):
                ledger.report(actor,status,token)

    def test_paging(self):
        cursor, ids="",[]
        for _ in range(10):
            result=ledger.report("dev","Review",cursor)
            ids.extend(r["id"] for r in result["rows"])
            cursor=result["cursor"]
            if not cursor:
                break
        self.assertEqual(ids,list(range(1046,1000,-3)))

    def test_baseline(self):
        result=rag.evaluate()
        self.assertEqual([result[k] for k in ("hits","answers","refusals","unsupported")],[7,7,3,0])

    def test_model_claim_guard(self):
        fake={"response":json.dumps({"claims":[{"id":"P1","text":"Unverified"}]})}
        with patch.dict(os.environ,OLLAMA_MODEL="mock"), patch("urllib.request.urlopen",return_value=BytesIO(json.dumps(fake).encode())):
            result=rag.answer("Who checks review loans?")
            self.assertEqual(result["unsupported"],1)
            self.assertEqual(result["claims"],[])
