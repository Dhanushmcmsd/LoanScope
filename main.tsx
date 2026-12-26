import React, {useState, useEffect} from "react"
import {createRoot} from "react-dom/client"

const accounts = {maya:"Maya · Cedar / Indiranagar", dev:"Dev · Cedar / All branches", tara:"Tara · Willow / All branches"}
type Account = keyof typeof accounts
type Loan = {id:number, borrower:string, amount:number, branch:string, status:string}
type Report = {rows:Loan[], total:number, balance:number, cursor:string}
type Answer = {mode:string, passages:Record<string,string>, claims:{id:string,text:string}[],unsupported:number}
type Score = {hits:number,answers:number,refusals:number,unsupported:number,cases:{question:string,expected:string|null,returned:string[],correct:boolean,hit:boolean|null,unsupported:number}[]}
type Event = {action:string,outcome:string,stamp:string}
const money = (n:number)=>"₹"+n.toLocaleString("en-IN")
const tabs = ["Portfolio","Policy desk","Evaluation","Audit trail"]

async function api<T>(path:string,token="",method="GET",body?:string):Promise<T>{
  const response=await fetch("/api/"+path,{method,body:JSON.stringify(body),
    headers:{"Authorization":"Bearer "+token,"Content-Type":"application/json"}})
  if(!response.ok) throw Error(response.status===401?"Session expired. Sign in again.":
    response.status===403?"Access denied. This record is unavailable to your account.":
    (await response.json()).detail || "Request failed")
  return response.json()
}

function App(){
  const [account,setAccount]=useState<Account>("maya")
  const [token,setToken]=useState("")
  const [error,fail]=useState("")
  const [busy,wait]=useState(false)
  async function signIn(){
    wait(true)
    try{setToken((await api<{token:string}>("demo/"+account,"","POST")).token);fail("")}
    catch{fail("Demo unavailable. Check that the API is running in demo mode.")}
    finally{wait(false)}
  }
  if(!token)return <main className="login"><small>◒ &nbsp; LOANSCOPE</small><h1>Loan operations</h1>
    <p>Explore 96 fictional loans across two companies. Choose a demo account to see its access level.</p>
    <select aria-label="Demo account" value={account} onChange={e=>setAccount(e.target.value as Account)}>
      {Object.entries(accounts).map(([key,label])=><option key={key} value={key}>{label}</option>)}</select>
    <button disabled={busy} onClick={signIn}>Open workspace →</button><p role="alert">{error}</p></main>
  return <Workspace token={token} account={account} exit={()=>{void api("session",token,"DELETE").catch(()=>{});setToken("")}}/>
}

function Workspace({token,account,exit}:{token:string,account:Account,exit:()=>void}){
  const [tab,show]=useState(0)
  const [status,filter]=useState("")
  const [pages,page]=useState([""])
  const [report,setReport]=useState<Report>()
  const [loan,select]=useState<Loan>()
  const [events,log]=useState<Event[]>([])
  const [question,ask]=useState("What is required for early closure?")
  const [answer,reply]=useState<Answer>()
  const [score,grade]=useState<Score>()
  const [busy,wait]=useState(false)
  const [error,fail]=useState("")
  async function run(job:()=>Promise<void>){
    wait(true);fail("");select(undefined)
    try{await job()}catch(e){fail(String(e))}finally{wait(false)}
  }
  useEffect(()=>{
    if(tab===0) void run(async()=>{
      setReport(undefined)
      setReport(await api<Report>("loans?"+new URLSearchParams({status,cursor:pages[pages.length-1]}),token))
    })
    if(tab===3) void run(async()=>log(await api<Event[]>("audit",token)))
  },[status,pages,tab,token])
  const open=(id:number)=>run(async()=>select(await api<Loan>("loans/"+id,token)))
  return <><header><strong>◒ &nbsp; LoanScope</strong><span>{accounts[account]}</span><button onClick={exit}>Sign out</button></header>
    <main><nav>{tabs.map((label,i)=><button key={label} disabled={busy} aria-pressed={tab===i}
      onClick={()=>{show(i);fail("");select(undefined)}}>{label}</button>)}</nav>
    <small>OPERATIONS &nbsp; / &nbsp; DEMO DATA</small><h1>{tabs[tab]}</h1>
    {error&&<p role="alert">{error}</p>}
    {busy&&<p role="status">Working…</p>}
    {tab===0&&report&&<>
      <section><div>Outstanding balance<h2>{money(report.balance)}</h2></div>
      <div>Matching loans<h2>{report.total}</h2></div>
      <select aria-label="Loan status" disabled={busy} value={status} onChange={e=>{filter(e.target.value);page([""])}}>
        <option value="">All statuses</option><option>Current</option><option>Review</option><option>Overdue</option></select></section>
      <article><table><thead><tr><th>Loan</th><th>Borrower</th><th>Branch</th><th>Balance</th><th>Status</th></tr></thead>
      <tbody>{report.rows.map(r=><tr key={r.id}><td><button disabled={busy} onClick={()=>open(r.id)}>#{r.id}</button></td>
        <td>{r.borrower}</td><td>{r.branch}</td><td>{money(r.amount)}</td><td><b className={r.status}>{r.status}</b></td></tr>)}</tbody></table></article>
      <footer><button disabled={busy||pages.length===1} onClick={()=>page(pages.slice(0,-1))}>← Previous</button>
      Page {pages.length} of {Math.ceil(report.total/6)}
      <button disabled={busy||!report.cursor} onClick={()=>page([...pages,report.cursor])}>Next →</button></footer>
      {loan&&<article><small>LOAN #{loan.id} · {loan.branch}</small><h2>{loan.borrower}</h2>{money(loan.amount)} outstanding · {loan.status}</article>}
      <button disabled={busy} onClick={()=>open(account==="tara"?1048:2048)}>Test a restricted loan ↗</button>
    </>}
    {tab===1&&<><p>Ask about the fictional policy manual. Try “What is the late fee?” to test refusal.</p>
      <form onSubmit={e=>{e.preventDefault();void run(async()=>{reply(undefined);reply(await api<Answer>("ask",token,"POST",question))})}}>
      <input aria-label="Policy question" required minLength={3} maxLength={300} value={question} onChange={e=>{ask(e.target.value);reply(undefined)}} disabled={busy}/>
      <button disabled={busy}>Ask →</button></form>
      {answer&&<article><small>{answer.mode} · {answer.unsupported} blocked claims</small>
      {answer.claims.length?answer.claims.map((c,i)=><h2 key={i}>{c.text} [{c.id}]</h2>):<h2>Insufficient policy evidence.</h2>}
      <details><summary>Retrieved passages in rank order</summary>{Object.entries(answer.passages).map(([id,text])=><p key={id}>{id} · {text}</p>)}</details></article>}</>}
    {tab===2&&<><p>Seven policy questions and three questions outside the manual.</p>
      <button disabled={busy} onClick={()=>run(async()=>{grade(undefined);grade(await api<Score>("evaluate",token,"POST"))})}>Run 10 cases →</button>
      {score&&<><section>Retrieval {score.hits}/7 · Answers {score.answers}/7 · Refusals {score.refusals}/3 · Unsupported claims {score.unsupported}</section>
      <article><table><thead><tr><th>Question</th><th>Expected</th><th>Output</th><th>Hit</th><th>Blocked</th><th>Result</th></tr></thead>
      <tbody>{score.cases.map(c=><tr key={c.question}><td>{c.question}</td><td>{c.expected||"Refuse"}</td><td>{c.returned.join(", ")||"Refuse"}</td>
      <td>{c.hit===null?"—":String(c.hit)}</td><td>{c.unsupported}</td><td>{c.correct?"Pass":"Review"}</td></tr>)}</tbody></table></article></>}</>}
    {tab===3&&<article><small>YOUR LAST 30 EVENTS · UTC</small>{events.map((e,i)=><p key={i}>{e.stamp.slice(0,19).replace("T"," ")} · {e.action} · <b className={e.outcome}>{e.outcome}</b></p>)}</article>}
    </main></>
}
createRoot(document.getElementById("root")!).render(<App/>)
