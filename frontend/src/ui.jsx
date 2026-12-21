import React from 'react';
import {LayoutDashboard,Boxes,ChartNoAxesCombined,Users,Wallet,ShoppingCart,FileText,Workflow,ShieldCheck,LogOut,Menu,Bell,Search,Send,Mic,PlusCircle,CheckCircle,AlertTriangle,Sparkles} from 'lucide-react';
import {ResponsiveContainer,AreaChart,Area,CartesianGrid,XAxis,YAxis,Tooltip,BarChart,Bar} from 'recharts';
const API=import.meta.env.VITE_API_URL||'http://localhost:8000';
const nav=[['Overview',LayoutDashboard],['Inventory',Boxes],['Sales & CRM',ShoppingCart],['Finance',Wallet],['HR',Users],['Analytics',ChartNoAxesCombined],['Reports',FileText],['Documents',FileText],['Approvals',Workflow],['Audit & Security',ShieldCheck]];
async function request(path,token,options={}){const r=await fetch(API+path,{...options,headers:{...(options.body instanceof FormData?{}:{'Content-Type':'application/json'}),Authorization:`Bearer ${token}`,...options.headers}});if(!r.ok){let d={};try{d=await r.json()}catch{}throw Error(d.detail||'Request failed')}return r.json()}
function Login({onLogin}){const[email,setEmail]=React.useState('admin@example.com'),[password,setPassword]=React.useState(''),[error,setError]=React.useState(''),[busy,setBusy]=React.useState(false);async function submit(e){e.preventDefault();setBusy(true);setError('');try{const b=new URLSearchParams({username:email,password});const r=await fetch(API+'/api/auth/login',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:b});const d=await r.json();if(!r.ok)throw Error(d.detail||'Login failed');sessionStorage.setItem('erp_token',d.access_token);onLogin(await request('/api/auth/me',d.access_token))}catch(e){setError(e.message)}finally{setBusy(false)}}return <div className="login"><div className="login-art"><div className="brand"><span className="logo">S</span> SMART ERP <b>AI</b></div><div className="hero"><small>INTELLIGENCE, INTEGRATED</small><h1>Run your business<br/><i>with clarity.</i></h1><p>One intelligent workspace for people, operations and performance.</p><div className="glass"><Sparkles/> AI-powered enterprise workspace <span>●</span></div></div><footer>SMART ERP AI · ENTERPRISE PLATFORM</footer></div><div className="login-form"><div className="form-box"><small>WELCOME BACK</small><h2>Sign in to your<br/>workspace</h2><p>Enter your credentials to continue.</p><form onSubmit={submit}><label>Work email</label><input type="email" value={email} onChange={e=>setEmail(e.target.value)} required/><label>Password</label><input type="password" value={password} onChange={e=>setPassword(e.target.value)} required/>{error&&<div className="error">{error}</div>}<button disabled={busy}>{busy?'Signing in…':'Sign in →'}</button></form><div className="secure">◇ Secure authenticated access · Contact your administrator for account access.</div></div></div></div>}
export function App(){const[user,setUser]=React.useState(null),[token,setToken]=React.useState(sessionStorage.getItem('erp_token')),[page,setPage]=React.useState('Overview'),[data,setData]=React.useState(null),[err,setErr]=React.useState(''),[question,setQuestion]=React.useState(''),[chat,setChat]=React.useState([]),[busy,setBusy]=React.useState(false),[mobile,setMobile]=React.useState(false),
[searchQuery,setSearchQuery]=React.useState(''),
[searchResults,setSearchResults]=React.useState([]),
[searchOpen,setSearchOpen]=React.useState(false),
[searchLoading,setSearchLoading]=React.useState(false);
const [reportType,setReportType]=React.useState('sales');
const [reportDays,setReportDays]=React.useState(30);
const [reportResult,setReportResult]=React.useState(null);
const [reportLoading,setReportLoading]=React.useState(false);
const [reportError,setReportError]=React.useState('');
React.useEffect(()=>{if(token)request('/api/auth/me',token).then(setUser).catch(()=>{sessionStorage.removeItem('erp_token');setToken(null)})},[]);
React.useEffect(()=>{
  if(token&&user){
    if(page==='Reports') return;

    const paths={
      'Overview':'/api/dashboard',
      'Inventory':'/api/products',
      'Sales & CRM':'/api/sales',
      'Finance':'/api/finance',
      'HR':'/api/employees',
      'Approvals':'/api/purchases',
      'Documents':'/api/documents',
      'Audit & Security':'/api/audit',
      'Analytics':'/api/analytics/forecast'
    };

    request(paths[page]||'/api/dashboard',token)
      .then(setData)
      .catch(e=>{
        setData(null);
        setErr(e.message);
      });
  }
},[token,user,page]);if(!token||!user)return <Login onLogin={u=>{setUser(u);setToken(sessionStorage.getItem('erp_token'))}}/>;
const logout=()=>{sessionStorage.removeItem('erp_token');setToken(null);setUser(null)};
let searchTimer;
async function generateReport(){
  setReportLoading(true);
  setReportError('');
  setReportResult(null);

  try{
    const result=await request(
      `/api/reports/${reportType}?days=${reportDays}`,
      token
    );

    setReportResult(result);
  }catch(error){
    setReportError(error.message);
  }finally{
    setReportLoading(false);
  }
}

async function handleGlobalSearch(value) {
    setSearchQuery(value);

    if (searchTimer) clearTimeout(searchTimer);

    if (value.trim().length < 2) {
        setSearchResults([]);
        setSearchOpen(false);
        return;
    }

    searchTimer = setTimeout(async () => {
        setSearchLoading(true);
        try {
            const result = await request(
                `/api/search?q=${encodeURIComponent(value.trim())}`,
                token
            );
            setSearchResults(result.results || []);
            setSearchOpen(true);
        } catch (e) {
            setErr("Search failed: " + e.message);
        } finally {
            setSearchLoading(false);
        }
    }, 300);
}

function openSearchResult(result) {
    setPage(result.module);
    setSearchOpen(false);
    setSearchQuery('');
    setSearchResults([]);
}
async function ask(e){e.preventDefault();if(!question.trim())return;const q=question;setQuestion('');setChat(c=>[...c,{who:'you',text:q}]);setBusy(true);try{const r=await request('/api/ai/chat',token,{method:'POST',body:JSON.stringify({question:q})});setChat(c=>[...c,{who:'ai',text:r.answer,mode:r.mode}])}catch(e){setChat(c=>[...c,{who:'ai',text:e.message}])}finally{setBusy(false)}}
async function decide(id,decision){try{await request(`/api/purchases/${id}/decision`,token,{method:'POST',body:new URLSearchParams({decision})});setData(await request('/api/purchases',token))}catch(e){setErr(e.message)}}
const title=page==='Overview'?'Executive overview':page;
return <div className="app"><aside className={mobile?'sidebar open':'sidebar'}><div className="brand"><span className="logo">S</span><span>SMART ERP <b>AI</b><small>ENTERPRISE</small></span></div><div className="nav-label">WORKSPACE</div>{nav.map(([n,I])=><button className={page===n?'active':''} onClick={()=>{setPage(n);setMobile(false)}} key={n}><I size={18}/>{n}</button>)}<div className="side-bottom"><div className="user-mini"><div className="avatar">{user.full_name[0]}</div><span>{user.full_name}<small>{user.role}</small></span></div><button onClick={logout}><LogOut size={17}/> Sign out</button></div></aside><main className="main"><header><button className="hamb" onClick={()=>setMobile(!mobile)}><Menu/></button><div><small>SMART ERP AI / WORKSPACE</small><h2>{title}</h2></div><div className="header-right"><div className="search" style={{position:'relative'}}>
    <Search size={16}/>
    <input
        placeholder="Search entire ERP..."
        value={searchQuery}
        onChange={e=>handleGlobalSearch(e.target.value)}
        onFocus={()=>{if(searchQuery.trim().length>=2)setSearchOpen(true)}}
    />

    {searchLoading && <span>...</span>}

    {searchOpen && (
        <div style={{
            position:'absolute',
            top:'45px',
            right:0,
            width:'350px',
            maxHeight:'400px',
            overflowY:'auto',
            background:'#fff',
            color:'#222',
            border:'1px solid #ddd',
            borderRadius:'10px',
            boxShadow:'0 8px 25px rgba(0,0,0,.15)',
            zIndex:1000
        }}>
            {searchResults.length > 0 ? searchResults.map((r,i)=>(
                <button
                    key={i}
                    onMouseDown={e=>e.preventDefault()}
                    onClick={()=>openSearchResult(r)}
                    style={{
                        display:'block',
                        width:'100%',
                        padding:'12px',
                        textAlign:'left',
                        borderBottom:'1px solid #eee',
                        background:'white',
                        color:'#222',
                        cursor:'pointer'
                    }}
                >
                    <strong>{r.title}</strong>
                    <div style={{fontSize:'12px',color:'#777'}}>
                        {r.module} · {r.description}
                    </div>
                </button>
            )) : (
                <div style={{padding:'15px',color:'#777'}}>
                    No matching records found.
                </div>
            )}
        </div>
    )}
</div><Bell size={19}/><div className="avatar">{user.full_name[0]}</div></div></header><section className="content">{err&&<div className="error">{err}<button onClick={()=>setErr('')}>×</button></div>}
{page==='Overview'&&<><div className="welcome"><div><span>GOOD DAY, {user.full_name.split(' ')[0].toUpperCase()}</span><h1>Your business, in focus.</h1><p>Here is your enterprise snapshot. Ask your AI copilot for deeper insights.</p></div><div className="date-pill">● SYSTEM ONLINE</div></div><div className="metrics">{[['Total sales',data?.revenue,'₹'],['Products',data?.products,''],['Low stock alerts',data?.low_stock,''],['Employees',data?.employees,'']].map(([l,v,s])=><div className="metric" key={l}><small>{l}</small><strong>{v===undefined?'—':s==='₹'?'₹'+Number(v).toLocaleString('en-IN'):v}</strong><span>Sample ERP dataset</span></div>)}</div><div className="grid-two"><div className="panel"><div className="panel-head"><div><small>BUSINESS ACTIVITY</small><h3>Recent sales</h3></div><button onClick={()=>setPage('Sales & CRM')}>View all →</button></div><table><thead><tr><th>PRODUCT</th><th>CUSTOMER</th><th>DATE</th><th>AMOUNT</th></tr></thead><tbody>{(data?.sales||[]).map((s,i)=><tr key={i}><td>{s.product}</td><td>{s.customer}</td><td>{s.date}</td><td>₹{Number(s.amount).toLocaleString('en-IN')}</td></tr>)}</tbody></table></div><div className="panel"><div className="panel-head"><div><small>FINANCIAL SNAPSHOT</small><h3>Income & expenses</h3></div></div><div className="finance-stat"><span>Recorded income</span><b>₹{Number(data?.finance_income||0).toLocaleString('en-IN')}</b></div><div className="finance-stat"><span>Recorded expenses</span><b>₹{Number(data?.expenses||0).toLocaleString('en-IN')}</b></div><div className="finance-stat"><span>Net recorded</span><b>₹{Number(data?.estimated_net||0).toLocaleString('en-IN')}</b></div><p className="note">Based on sample entries, not audited accounts.</p></div></div></>}
{page==='Inventory'&&<DataTable title="Inventory control" rows={data||[]} columns={['sku','name','category','stock','reorder_level','unit_price']} />}
{page==='Sales & CRM'&&<DataTable title="Sales records" rows={data||[]} columns={['product','customer','date','quantity','amount']} />}
{page==='Finance'&&<DataTable title="Finance ledger" rows={data||[]} columns={['description','type','amount','date']} />}
{page==='HR'&&<DataTable title="Employee directory" rows={data||[]} columns={['code','name','department','title']} />}
{page==='Approvals'&&<div className="panel"><div className="panel-head"><div><small>PROCUREMENT WORKFLOW</small><h3>Purchase requests</h3></div></div>{(Array.isArray(data)?data:[]).map(p=><div className="approval" key={p.id}><div><b>{p.product} · {p.quantity} units</b><p>{p.reason} · Requested by {p.requested_by}</p><span className="status">{p.status}</span></div>{p.status==='Pending'&&['Admin','Manager'].includes(user.role)&&<div className="actions"><button onClick={()=>decide(p.id,'Approved')}>Approve</button><button className="reject" onClick={()=>decide(p.id,'Rejected')}>Reject</button></div>}</div>)}</div>}
{page==='Analytics'&&<div style={{display:'grid',gap:18}}>
<div className="panel"><small>PREDICTIVE INTELLIGENCE</small><h3>30-day sales forecast</h3><h1>{data?.forecast_next_30_days==null?'Not enough data':'₹'+Number(data.forecast_next_30_days).toLocaleString('en-IN')}</h1><p>{data?.message||data?.disclaimer}</p><span className="status">{data?.method}</span></div>
<div style={{display:'grid',gridTemplateColumns:'repeat(auto-fit,minmax(300px,1fr))',gap:18}}>
<div className="panel"><small>SALES PERFORMANCE</small><h3>Revenue by product</h3><ResponsiveContainer width="100%" height={280}><BarChart data={Array.isArray(data?.sales_by_product)?data.sales_by_product:[]}><CartesianGrid strokeDasharray="3 3"/><XAxis dataKey="product"/><YAxis/><Tooltip formatter={v=>'₹'+Number(v).toLocaleString('en-IN')}/><Bar dataKey="revenue" fill="#6366f1" radius={[5,5,0,0]}/></BarChart></ResponsiveContainer></div>
<div className="panel"><small>REVENUE ANALYSIS</small><h3>Daily revenue trend</h3><ResponsiveContainer width="100%" height={280}><AreaChart data={Array.isArray(data?.revenue_trend)?data.revenue_trend:[]}><CartesianGrid strokeDasharray="3 3"/><XAxis dataKey="date"/><YAxis/><Tooltip formatter={v=>'₹'+Number(v).toLocaleString('en-IN')}/><Area type="monotone" dataKey="revenue" stroke="#0d9488" fill="#99f6e4" strokeWidth={3}/></AreaChart></ResponsiveContainer></div>
<div className="panel"><small>INVENTORY INTELLIGENCE</small><h3>Stock by product</h3><ResponsiveContainer width="100%" height={280}><BarChart data={Array.isArray(data?.inventory_by_product)?data.inventory_by_product:[]}><CartesianGrid strokeDasharray="3 3"/><XAxis dataKey="product"/><YAxis/><Tooltip/><Bar dataKey="stock" fill="#f59e0b" radius={[5,5,0,0]}/><Bar dataKey="reorder_level" fill="#94a3b8" radius={[5,5,0,0]}/></BarChart></ResponsiveContainer><p className="note">Compare current stock with reorder levels.</p></div>
<div className="panel"><small>WORKFORCE ANALYSIS</small><h3>Employees by department</h3><ResponsiveContainer width="100%" height={280}><BarChart data={Array.isArray(data?.employees_by_department)?data.employees_by_department:[]}><CartesianGrid strokeDasharray="3 3"/><XAxis dataKey="department"/><YAxis allowDecimals={false}/><Tooltip/><Bar dataKey="employees" fill="#8b5cf6" radius={[5,5,0,0]}/></BarChart></ResponsiveContainer></div>
</div>
</div>}
{page==='Reports'&&<div className="reports-page">

  <div className="panel">
    <div className="panel-head">
      <div>
        <small>BUSINESS INTELLIGENCE</small>
        <h3>Automated Business Reports</h3>
        <p>Generate AI-powered reports using your ERP data.</p>
      </div>
      <FileText size={28}/>
    </div>

    <div className="reports-controls">

      <div>
        <label>Report Category</label>
        <select
          value={reportType}
          onChange={e=>{
            setReportType(e.target.value);
            setReportResult(null);
            setReportError('');
          }}
        >
          {(
            user.role==='Admin'||user.role==='Manager'
              ? [
                  ['overall','Overall Business'],
                  ['sales','Sales Report'],
                  ['finance','Finance Report'],
                  ['inventory','Inventory Report'],
                  ['hr','HR Report']
                ]
              : user.role==='Sales'
                ? [['sales','Sales Report']]
                : user.role==='Finance'
                  ? [['finance','Finance Report']]
                  : user.role==='Inventory'
                    ? [['inventory','Inventory Report']]
                    : [['hr','HR Report']]
          ).map(([value,label])=>(
            <option key={value} value={value}>{label}</option>
          ))}
        </select>
      </div>

      <div>
        <label>Reporting Period</label>
        <select
          value={reportDays}
          onChange={e=>setReportDays(Number(e.target.value))}
        >
          <option value={1}>Last 1 Day</option>
          <option value={7}>Last 7 Days</option>
          <option value={30}>Last 30 Days</option>
          <option value={90}>Last 90 Days</option>
          <option value={365}>Last 365 Days</option>
        </select>
      </div>

      <button
        onClick={generateReport}
        disabled={reportLoading}
      >
        {reportLoading?'Generating...':'Generate Report'}
      </button>

    </div>
  </div>

  {reportError&&(
    <div className="error">{reportError}</div>
  )}

  {reportResult&&reportResult.report&&(
    <>
      <div className="panel">
        <div className="panel-head">
          <div>
            <small>REPORT OVERVIEW</small>
            <h3>Generated Report</h3>
          </div>
          <span className="status">Successfully Generated</span>
        </div>

        <div className="report-information">
          <p><b>Generated by:</b> {reportResult.report.report_information?.generated_by}</p>
          <p><b>Generated on:</b> {reportResult.report.report_information?.generated_on}</p>
          <p><b>Period:</b> Last {reportResult.report.report_information?.period_days} days</p>
          <p><b>Start date:</b> {reportResult.report.report_information?.start_date}</p>
          <p><b>End date:</b> {reportResult.report.report_information?.end_date}</p>
        </div>
      </div>

      <div className="panel">
        <small>ARTIFICIAL INTELLIGENCE</small>
        <h3><Sparkles size={18}/> AI Business Insights</h3>
        <div className="report-ai-summary">
          {reportResult.ai_summary||'AI summary is not available.'}
        </div>
      </div>

      {Object.entries(reportResult.report)
        .filter(([key,value])=>
          key!=='report_information' &&
          value &&
          typeof value==='object'
        )
        .map(([section,details])=>(
          <div className="panel" key={section}>
            <small>BUSINESS DATA</small>
            <h3>{section.replace(/_/g,' ').toUpperCase()}</h3>

            {Object.entries(details)
              .filter(([key,value])=>
                !Array.isArray(value) &&
                (typeof value!=='object'||value===null)
              )
              .map(([key,value])=>(
                <div className="report-data-row" key={key}>
                  <span>{key.replace(/_/g,' ')}</span>
                  <b>
                    {typeof value==='number'
                      ? value.toLocaleString('en-IN')
                      : String(value??'-')}
                  </b>
                </div>
              ))}

            {Object.entries(details)
              .filter(([key,value])=>Array.isArray(value))
              .map(([key,rows])=>(
                <div key={key}>
                  <h4>{key.replace(/_/g,' ')}</h4>
                  <div className="table-scroll">
                    {rows.length>0
                      ? <table>
                          <thead>
                            <tr>
                              {Object.keys(rows[0]).map(col=>(
                                <th key={col}>{col.replace(/_/g,' ')}</th>
                              ))}
                            </tr>
                          </thead>
                          <tbody>
                            {rows.map((row,index)=>(
                              <tr key={index}>
                                {Object.values(row).map((value,i)=>(
                                  <td key={i}>
                                    {value===null||value===undefined
                                      ? '-'
                                      : typeof value==='object'
                                        ? JSON.stringify(value)
                                        : String(value)}
                                  </td>
                                ))}
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      : <p>No records available.</p>
                    }
                  </div>
                </div>
              ))}
          </div>
        ))}

      <div className="panel report-actions">
        <button onClick={()=>{
          window.print();
        }}>
          Print / Save as PDF
        </button>

        <button onClick={()=>{
          const rows=[['Section','Field','Value']];

          Object.entries(reportResult.report).forEach(([section,details])=>{
            if(section==='report_information')return;

            if(details&&typeof details==='object'){
              Object.entries(details).forEach(([key,value])=>{
                rows.push([
                  section,
                  key,
                  typeof value==='object'
                    ? JSON.stringify(value)
                    : String(value??'')
                ]);
              });
            }
          });

          const csv=rows.map(row=>
            row.map(value=>
              '"'+String(value).replace(/"/g,'""')+'"'
            ).join(',')
          ).join('\n');

          const blob=new Blob([csv],{
            type:'text/csv;charset=utf-8;'
          });

          const url=URL.createObjectURL(blob);
          const link=document.createElement('a');
          link.href=url;
          link.download=`ERP_${reportType}_Report.csv`;
          link.click();
          URL.revokeObjectURL(url);
        }}>
          Export CSV
        </button>
      </div>
    </>
  )}

  {!reportResult&&!reportLoading&&!reportError&&(
    <div className="panel">
      <h3>Ready to generate your report?</h3>
      <p>Select a report category and reporting period, then click Generate Report.</p>
    </div>
  )}

</div>}
{page==='Documents'&&<div style={{display:'grid',gap:18}}>
<div className="panel">
<small>DOCUMENT INTELLIGENCE</small>
<h3>Write or paste text</h3>
<p>Create and save a document directly without uploading a file.</p>
<form onSubmit={async e=>{e.preventDefault();const title=e.target.title.value;const content=e.target.content.value;try{const r=await request('/api/documents/text',token,{method:'POST',body:JSON.stringify({title,content})});setErr('Text document saved successfully: '+r.filename);setData(await request('/api/documents',token));e.target.reset()}catch(x){setErr(x.message)}}} style={{display:'grid',gap:12}}>
<input name="title" placeholder="Document title" required/>
<textarea name="content" placeholder="Type or paste your document content here..." rows="7" required style={{width:'100%',padding:12,borderRadius:8,resize:'vertical',fontFamily:'inherit'}}/>
<button type="submit">Save text document</button>
</form>
</div>
<div className="panel">
<small>DOCUMENT MANAGEMENT</small>
<h3>Upload documents</h3>
<p>Upload up to 10 documents together. Maximum 25 MB per file.</p>
<p>Supported: PDF, DOCX, XLSX, XLS, PPTX, TXT, CSV, JSON, XML, MD, RTF, ODT, ODS and ODP.</p>
<form className="upload" onSubmit={async e=>{e.preventDefault();const files=e.target.files.files;if(!files.length)return;const fd=new FormData();Array.from(files).forEach(f=>fd.append('files',f));try{const r=await request('/api/documents/bulk',token,{method:'POST',body:fd});const failed=r.results.filter(x=>x.error);setErr(r.uploaded+' document(s) uploaded successfully.'+(failed.length?' '+failed.length+' file(s) failed.':''));setData(await request('/api/documents',token));e.target.reset()}catch(x){setErr(x.message)}}}>
<input type="file" name="files" multiple accept=".pdf,.docx,.xlsx,.xlsm,.xls,.pptx,.txt,.csv,.json,.xml,.md,.rtf,.odt,.ods,.odp" required/>
<button type="submit">Upload selected documents</button>
</form>
</div>
<div className="panel">
<div className="panel-head"><div><small>DOCUMENT LIBRARY</small><h3>Uploaded documents</h3></div><span className="status">{Array.isArray(data)?data.length:0} documents</span></div>
{(Array.isArray(data)?data:[]).map(d=><div className="approval" key={d.id}>
    <b>{d.filename}</b>
    <p>{d.preview||'No extractable text found.'}</p>
    <small>Uploaded by: {d.uploaded_by} · {d.created_at}</small>
    {user.role==='Admin'&&<button
        style={{background:'#dc2626',marginTop:10}}
        onClick={async()=>{
            if(!window.confirm(`Are you sure you want to delete ${d.filename}?`))return;
            try{
                await request(`/api/documents/${d.id}`,token,{method:'DELETE'});
                setData(await request('/api/documents',token));
                setErr('Document deleted successfully.');
            }catch(e){
                setErr('Delete failed: '+e.message);
            }
        }}
    >Delete</button>}
</div>)}
{(!Array.isArray(data)||data.length===0)&&<p>No documents uploaded yet.</p>}
</div>
</div>}
{page==='Audit & Security'&&<DataTable title="Audit trail (Admin only)" rows={data||[]} columns={['actor','action','details','created_at']} />}
</section></main><aside className="copilot"><div className="copilot-head"><div className="ai-icon"><Sparkles size={18}/></div><div><b>AI Business Copilot</b><small>YOUR ERP ASSISTANT</small></div><span className="online">●</span></div><div className="chat-body"><div className="ai-message"><Sparkles size={15}/><p>Hello {user.full_name.split(' ')[0]}! Ask me about business performance, low stock, sales or operational insights.</p></div>{chat.map((m,i)=><div className={m.who==='you'?'user-message':'ai-message'} key={i}>{m.text}</div>)}{busy&&<div className="ai-message">Analysing business context…</div>}</div><form className="chat-input" onSubmit={ask}><input value={question} onChange={e=>setQuestion(e.target.value)} placeholder="Ask your business anything…"/><button disabled={busy}><Send size={16}/></button></form><div className="voice-row"><button onClick={()=>{const SR=window.SpeechRecognition||window.webkitSpeechRecognition;if(!SR){setErr('Voice input is not supported in this browser.');return}const rec=new SR();rec.lang='en-IN';rec.onresult=e=>setQuestion(e.results[0][0].transcript);rec.start()}}><Mic size={14}/> Voice input</button><span>AI responses depend on configured API access</span></div></aside></div>}
function DataTable({title,rows,columns}){
const safeRows = Array.isArray(rows) ? rows : [];
return <div className="panel"><div className="panel-head"><div><small>ENTERPRISE DATA</small><h3>{title}</h3></div><span className="status">{safeRows.length} records</span></div><div className="table-scroll"><table><thead><tr>{columns.map(c=><th key={c}>{c.replaceAll('_',' ')}</th>)}</tr></thead><tbody>{safeRows.map((r,i)=><tr key={i}>{columns.map(c=><td key={c}>{typeof r[c]==='number'&&c==='amount'?'?'+Number(r[c]).toLocaleString('en-IN'):String(r[c]??'?')}</td>)}</tr>)}</tbody></table></div></div>
}



