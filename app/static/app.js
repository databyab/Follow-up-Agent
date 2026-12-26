const el=id=>document.getElementById(id), esc=v=>String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const money=n=>'₹'+n.toLocaleString('en-IN'), time=t=>new Date(t*1000).toLocaleString('en-IN',{timeZone:'Asia/Kolkata'})
let s,view='all',selected,busy=false
const needs=r=>!['Ready','Chasing','Promised','Closed','Paid'].includes(r.state)
const events=list=>list.map(e=>'<article><small>'+time(e.at)+' IST · '+esc(e.id)+'</small><p>'+esc(e.detail)+'</p></article>').join('')||'<article>No activity yet.</article>'
function tab(t){view=t;render()}
function render(){
 if(!s)return
 el('status').innerHTML=esc(s.mode.toUpperCase()+' / '+s.engine+' · '+s.health)+'<small>'+esc(s.recipient)+' '+time(s.now)+' IST</small>'
 el('demo').hidden=s.mode!=='demo'
 for(let t of ['all','attention','history'])el(t).className=t===view?'active':''
 el('attention').textContent='Needs attention ('+s.rows.filter(needs).length+')'
 const q=el('query').value.toLowerCase(), rows=s.rows.filter(r=>(r.id+' '+r.customer).toLowerCase().includes(q))
 el('summary').textContent=rows.length+' invoices · '+rows.filter(r=>r.state==='Chasing').length+' chasing · '+s.day+'s per playbook day'
 if(view==='history')el('body').innerHTML=events(s.events.filter(e=>!q||rows.some(r=>r.id===e.id)))
 if(view==='attention')el('body').innerHTML=rows.filter(needs).map(r=>'<article><button onclick="openRow(this.textContent)">'+r.id+'</button> '+esc(r.customer)+' · '+money(r.amount)+' · <em class="warn">'+r.state+'</em><p>'+esc(r.reason)+'</p><p>'+esc(r.reply||'No message')+'</p></article>').join('')||'<article>No invoices need attention.</article>'
 if(view==='all')el('body').innerHTML='<section><table><thead><tr><th>Invoice</th><th>Customer</th><th>Amount</th><th>Status</th><th>Next check · IST</th></tr></thead><tbody>'+rows.map(r=>'<tr onclick="openRow(this.cells[0].textContent)"><td><button>'+r.id+'</button></td><td>'+esc(r.customer)+'</td><td>'+money(r.amount)+'</td><td><em class="'+(needs(r)?'warn':'')+'">'+r.state+'</em></td><td>'+(r.next?time(r.next):r.state==='Promised'?esc(r.promised):'—')+'</td></tr>').join('')+'</tbody></table></section>'
 if(el('panel').open)details()
}
function openRow(id){
 selected=id;el('reply').value=''
 el('samples').innerHTML='<option value="">Choose a supplied example</option>'+s.samples.map((v,i)=>'<option value="'+esc(v)+'">'+(i+1)+'. '+esc(v)+'</option>').join('')
 details();el('panel').showModal()
}
function details(){
 let r=s.rows.find(r=>r.id===selected)
 el('title').textContent=r.id+' · '+r.customer
 el('detail').innerHTML='<h2>'+money(r.amount)+' · '+r.state+'</h2><small>Due '+r.due+' · Cycle '+r.cycle+' · '+r.step+' reminders</small><p>'+esc(r.reason)+'</p><p>'+esc(r.reply)+'</p>'+(s.actions[r.state]||[]).map(a=>'<button onclick="run(this.textContent)">'+a+'</button> ').join('')
 el('inject').hidden=s.mode!=='demo'||['Ready','Paid','Closed'].includes(r.state)
 el('timeline').innerHTML=events(s.events.filter(e=>e.id===selected))
}
async function run(action){
 if(busy)return
 const r=s.rows.find(r=>r.id===selected)
 let text=action==='Reply'?el('reply').value:action==='Close'?prompt('Closure note'):''
 if(text===null)return
 if(action==='Confirm full payment'&&!confirm('Verified the full amount in the ledger?'))return
 if(s.mode==='live'&&['Start','Resume','Resolved','Not received'].includes(action)&&!confirm('Begin real reminders to '+s.recipient+'?'))return
 busy=true
 try{
 const resp=await fetch('/action',{method:'POST',headers:{'Content-Type':'application/json','X-Local-UI':'1'},body:JSON.stringify({action,id:r?.id||'',version:r?.version||0,text})})
 if(!resp.ok)alert((await resp.json()).detail)
 else el('reply').value=''
 }finally{busy=false;await refresh()}
}
async function refresh(){
 if(busy)return
 try{s=await(await fetch('/state')).json();render()}catch{el('status').textContent='Disconnected · retrying'}
}
refresh();setInterval(refresh,4000)
