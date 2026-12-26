import re, json, os, urllib.request
from collections import Counter

# Fictional operating manual. No borrower data goes to a model.
DOCS = {
 "P1": "A second analyst checks loans flagged for review.",
 "P2": "Overdue loans trigger a reminder after seven days.",
 "P3": "Branch analysts can view only their assigned branch.",
 "P4": "Company managers can view all branches within their company.",
 "P5": "Address changes require proof of residence.",
 "P6": "Early closure requires a signed request.",
 "P7": "Income verification requires three payslips."
}
CASES = [
 ("Who checks review loans?", "P1"), ("When is an overdue reminder sent?", "P2"),
 ("What can branch analysts view?", "P3"), ("Which branches can company managers view?", "P4"),
 ("What proof for address changes?", "P5"), ("What is required for early closure?", "P6"),
 ("How many payslips for income verification?", "P7"),
 ("What is the late fee?", None), ("How much is the early closure fee?", None),
 ("What interest rate applies to overdue loans?", None)
]

def words(text):
    return set(re.findall("[a-z]+", text.lower())) - set("a an is for of after the what when who can how many much which to are in required require requires sent".split())

def answer(question):
    query = words(question)
    tokens = {k: words(v) for k,v in DOCS.items()}
    freq = Counter(w for bag in tokens.values() for w in bag)
    candidates = sorted(tokens, key=lambda k: -sum(1/freq[w] for w in tokens[k]&query))[:4]
    ranked = sorted((k for k in candidates if tokens[k]&query),
                    key=lambda k: -len(query&tokens[k])/len(query|tokens[k]))[:2]
    context = {k:DOCS[k] for k in ranked}
    model = os.getenv("OLLAMA_MODEL")
    claims = []
    if model and context:
        prompt = ('Use only the supplied passages. Return JSON {"claims":[{"id":"P1","text":"exact complete sentence copied from passage"}]}. '
                  'If the question cannot be answered return {"claims":[]}. Data: '+json.dumps([question,context]))
        data = json.dumps(dict(model=model,prompt=prompt,format="json",stream=False,options={"temperature":0})).encode()
        with urllib.request.urlopen(os.getenv("OLLAMA_URL","http://localhost:11434")+"/api/generate",data,timeout=90) as res:
            claims = json.loads(json.load(res)["response"])["claims"]
        if not isinstance(claims,list) or not all(isinstance(c,dict) for c in claims):
            raise ValueError("Invalid model response")
    elif context and len(query&tokens[ranked[0]]) >= max(2,len(query)*.7):
        claims = [dict(id=ranked[0],text=context[ranked[0]])]
    valid = [c for c in claims if isinstance(c.get("id"),str) and c["id"] in context and context[c["id"]]==c.get("text")]
    return dict(passages=context, claims=valid, unsupported=len(claims)-len(valid), mode=model or "Extractive")

def evaluate():
    rows = []
    for question, gold in CASES:
        result = answer(question)
        ids = [c["id"] for c in result["claims"]]
        rows.append(dict(question=question, expected=gold, returned=ids,
                         hit=gold in result["passages"] if gold else None,
                         correct=ids==[gold] if gold else not ids and not result["unsupported"],
                         unsupported=result["unsupported"]))
    return dict(hits=sum(r["hit"] is True for r in rows),
                answers=sum(r["correct"] for r in rows if r["expected"]),
                refusals=sum(r["correct"] for r in rows if not r["expected"]),
                unsupported=sum(r["unsupported"] for r in rows), cases=rows)

if __name__=="__main__":
    print(json.dumps(evaluate(),indent=2))
