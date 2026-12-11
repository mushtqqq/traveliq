"use client";
import AutomationStudio from "./AutomationStudio";
import { useEffect, useState, FormEvent, type CSSProperties } from "react";
import {
  Plane, LayoutDashboard, Users, CalendarCheck,
  Workflow, Settings, Bell, Plus, Wallet,
  TrendingUp, Search, X, Clock, ArrowUpRight,
  Menu, RefreshCw, Download, Sparkles, Copy
} from "lucide-react";

import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, PieChart, Pie, Cell, Legend } from "recharts";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

const statuses = ["New Lead", "Contacted", "Quoted", "Confirmed", "Cancelled"];
const colors = ["#2563eb", "#7c3aed", "#d97706", "#0d9488", "#dc2626"];
const followTime = (value: string) => value ? Date.parse(/(?:Z|[+-]\d{2}:\d{2})$/i.test(value) ? value : value + "Z") : NaN;
const followLabel = (value: string) => !Number.isFinite(followTime(value)) ? "Not scheduled" : followTime(value) <= Date.now() ? "Due" : "Upcoming";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
type Enquiry = {
  id: number;
  name: string;
  email: string;
  phone: string;
  destination: string;
  travellers: number;
  budget: number;
  travel_date: string;
  status: string;
  follow_up_at: string;
};

const emptyForm = {
  name: "",
  email: "",
  phone: "",
  destination: "",
  travellers: 1,
  budget: 0,
  travel_date: ""
};

const money = (value: number) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0
  }).format(value);

const navigation = [
  { name: "Overview", icon: LayoutDashboard },
  { name: "Enquiries", icon: Users },
  { name: "Bookings", icon: CalendarCheck },
  { name: "Automation", icon: Workflow },
  { name: "AI Itinerary", icon: Sparkles },
  { name: "Travel Packages", icon: CalendarCheck },
  { name: "Settings", icon: Settings }
];


type AgencyProfile = {agency_name:string; tagline:string; email:string; phone:string; website:string; address:string; logo_url:string; brand_color:string; default_markup:number; default_terms:string};
const defaultAgency: AgencyProfile = {agency_name:"TravelIQ",tagline:"Your Travel Partner",email:"",phone:"",website:"",address:"",logo_url:"",brand_color:"#0d9488",default_markup:10,default_terms:"Prices are subject to availability."};
function AgencyStudio({profile,onSaved}:{profile:AgencyProfile;onSaved:(p:AgencyProfile)=>void}) {
  const [draft,setDraft]=useState(profile);
  const [busy,setBusy]=useState(false);
  const [message,setMessage]=useState("");
  async function save(e:FormEvent){e.preventDefault();setBusy(true);setMessage("");try{const r=await authenticatedFetch(`${API}/agency-settings`,{method:"PUT",headers:{"Content-Type":"application/json"},body:JSON.stringify(draft)});if(!r.ok)throw new Error("Unable to save settings. Check the backend and field values.");const data=await r.json();onSaved(data);setDraft(data);setMessage("Agency settings saved.");}catch(e){setMessage(e instanceof Error?e.message:"Save failed.");}finally{setBusy(false);}}
  return <section className="panel studio-form"><h3>Agency settings</h3><p className="muted">Business identity and default quotation preferences</p><form onSubmit={save}><fieldset disabled={busy}><div className="studio-fields">{([ ["agency_name","Agency name",150],["tagline","Tagline",200],["email","Business email",150],["phone","Phone",30],["website","Website",500],["logo_url","Logo URL (HTTPS)",2000]] as const).map(([k,label,max])=><label key={k}>{label}<input required={k==="agency_name"} type={k==="email"?"email":"text"} maxLength={max} value={draft[k]} onChange={e=>setDraft({...draft,[k]:e.target.value})}/></label>)}<label>Brand colour<input type="color" value={draft.brand_color} onChange={e=>setDraft({...draft,brand_color:e.target.value})}/></label><label>Default markup (%)<input required type="number" min={0} max={100} step="0.01" value={draft.default_markup} onChange={e=>setDraft({...draft,default_markup:Number(e.target.value)})}/></label></div><label>Office address<textarea rows={3} maxLength={1000} value={draft.address} onChange={e=>setDraft({...draft,address:e.target.value})}/></label><label>Default quotation terms<textarea rows={5} maxLength={5000} value={draft.default_terms} onChange={e=>setDraft({...draft,default_terms:e.target.value})}/></label><button className="primary-button submit-button" disabled={busy}>{busy?"Saving...":"Save agency settings"}</button></fieldset></form>{message&&<p className="notice" role="status">{message}</p>}</section>;
}

function QuotationStudio({ trip, customerName, itinerary, profile }: { profile:AgencyProfile; trip: {destination:string; days:number; travellers:number; budget:number; travel_style:string; preferences:string}; customerName:string; itinerary:string }) {
  const [agency,setAgency] = useState(profile.agency_name);
  const [name,setName] = useState(customerName);
  const [cost,setCost] = useState("");
  const [markup,setMarkup] = useState(String(profile.default_markup));
  const [draft,setDraft] = useState(itinerary);
  const [terms,setTerms] = useState(profile.default_terms);
  const [approved,setApproved] = useState(false);
  const [busy,setBusy] = useState(false);
  const [message,setMessage] = useState("");
  const base = Number(cost) || 0;
  const profit = Math.round(base * Number(markup) ) / 100;
  const total = Math.round((base + profit)*100)/100;
  const price = (n:number) => n.toLocaleString("en-IN", {style:"currency",currency:"INR",minimumFractionDigits:2,maximumFractionDigits:2});
  async function savePackage() {
    if (busy || !name.trim() || !agency.trim() || !draft.trim() || base < 0 || Number(markup)<0 || Number(markup)>100) {setMessage("Check customer, agency, itinerary and pricing."); return;}
    setBusy(true); setMessage("");
    try {
      const res=await authenticatedFetch(`${API}/packages`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({...trip,agency_name:agency.trim(),customer_name:name.trim(),base_cost:base,markup:Number(markup),itinerary:draft,terms,status:"Draft"})});
      if(!res.ok) throw new Error("Unable to save package.");
      const saved=await res.json(); setMessage(`Saved draft package #${saved.id}. Open Travel Packages to manage it.`);
    } catch(err){setMessage(err instanceof Error?err.message:"Save failed.");} finally{setBusy(false);}
  }
  async function downloadQuote(e:FormEvent) {
    e.preventDefault(); if (!approved || busy) return;
    setBusy(true); setMessage("");
    try {
      const res = await authenticatedFetch(`${API}/generate-quotation`, {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({agency_name:agency.trim(),customer_name:name.trim(),destination:trip.destination,days:trip.days,travellers:trip.travellers,base_cost:base,margin:Number(markup),itinerary:draft,terms})});
      if (!res.ok || !res.headers.get("content-type")?.includes("application/pdf")) throw new Error("PDF generation failed. Check the backend and quotation details.");
      const url=URL.createObjectURL(await res.blob());
      const a=document.createElement("a"); a.href=url; a.download="TravelIQ-Quotation.pdf"; document.body.appendChild(a); a.click(); a.remove(); setTimeout(()=>URL.revokeObjectURL(url),1000);
      setMessage("PDF download started.");
    } catch(err) {setMessage(err instanceof Error ? err.message : "Download failed.");} finally {setBusy(false);}
  }
  return <section className="panel studio-form" style={{gridColumn:"1 / -1"}}>
    <h3>Quotation Studio</h3><p className="muted">{trip.destination} · {trip.days} days · {trip.travellers} travellers</p>
    <form
  onSubmit={downloadQuote}
  onChange={e => {
    if (!(e.target instanceof HTMLInputElement &&
          e.target.type === "checkbox")) {
      setApproved(false);
    }
  }}
>
  <fieldset disabled={busy}>
      <div className="studio-fields">
        <label>Agency name<input required maxLength={150} value={agency} onChange={e=>setAgency(e.target.value)}/></label>
        <label>Customer name<input required maxLength={150} value={name} onChange={e=>setName(e.target.value)}/></label>
        <label>Actual group package cost (INR)<input required type="number" min={0.01} max={100000000} step="0.01" value={cost} onChange={e=>setCost(e.target.value)}/></label>
        <label>Markup (%)<input required type="number" min={0} max={100} step="0.01" value={markup} onChange={e=>setMarkup(e.target.value)}/></label>
      </div>
      <div className="notice">Estimated gross profit: {price(profit)} · Gross margin: {total>0?(profit/total*100).toFixed(2):"0"}%<h2>Final selling price: {price(total)}</h2>{price(total/trip.travellers)} per traveller · Before applicable taxes</div>
      <label>Review and edit customer-facing itinerary<textarea required rows={12} maxLength={60000} value={draft} onChange={e=>setDraft(e.target.value)}/></label>
      <label>Terms and conditions<textarea rows={4} maxLength={5000} value={terms} onChange={e=>setTerms(e.target.value)}/></label>
      <p className="muted">Remove internal cost estimates and conflicting AI prices from the itinerary before sharing. Confirm availability and applicable taxes.</p>
      <label style={{flexDirection:"row",alignItems:"center"}}><input style={{width:"auto"}} type="checkbox" checked={approved} onChange={e=>setApproved(e.target.checked)} onClick={e=>e.stopPropagation()}/> I have reviewed the itinerary, pricing and terms.</label>
      <button className="primary-button submit-button" disabled={busy || !approved || base<=0}><Download size={18}/>{busy?"Generating PDF...":"Download PDF quotation"}</button>
      <button type="button" className="export-button" disabled={busy} onClick={savePackage}>Save as new draft package</button>
    </fieldset></form>{message && <p className="notice" role="status">{message}</p>}
  </section>;
}

function ItineraryStudio({ enquiries, profile }: { enquiries: Enquiry[]; profile:AgencyProfile }) {
  const [customer, setCustomer] = useState("");
  const [trip, setTrip] = useState({destination: "", days: 5, travellers: 2, budget: 45000, travel_style: "Leisure", preferences: ""});
  const [result, setResult] = useState("");
  const [snapshot,setSnapshot] = useState<{trip:typeof trip; customerName:string} | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  function choose(id: string) {
    setCustomer(id);
    const e = enquiries.find(e => String(e.id) === id);
    setTrip(t => ({...t, destination: e?.destination ?? "", travellers: e?.travellers ?? 2, budget: e?.budget ?? 45000}));
  }
  async function generate(e: FormEvent) {
    e.preventDefault(); setBusy(true); setError(""); setNotice(""); setResult("");
    try {
      const res = await authenticatedFetch(`${API}/generate-itinerary`, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(trip)});
      const data = await res.json();
      if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Check the trip details and try again.");
      if (typeof data.itinerary !== "string" || !data.itinerary.trim()) throw new Error("No itinerary returned.");
      setSnapshot({trip:{...trip},customerName:enquiries.find(e=>String(e.id)===customer)?.name ?? ""});
      setResult(data.itinerary);
    } catch (err) { setError(err instanceof Error ? err.message : "Generation failed."); }
    finally { setBusy(false); }
  }
  async function copy() {
    try { await navigator.clipboard.writeText(result); setNotice("Itinerary copied."); }
    catch { setNotice("Clipboard unavailable. Use Download instead."); }
  }
  function download() {
    const url = URL.createObjectURL(new Blob([result], {type: "text/plain;charset=utf-8"}));
    const a = document.createElement("a"); a.href = url; a.download = "traveliq-itinerary.txt"; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return <div className="studio-grid">
    <section className="panel studio-form">
      <h3>Trip requirements</h3><p className="muted">Create a personalised itinerary with Gemini.</p>
      <form onSubmit={generate}>
        <fieldset disabled={busy}>
          <label>Existing customer<select value={customer} onChange={e=>choose(e.target.value)}><option value="">Custom itinerary</option>{enquiries.filter(e=>e.status!=="Cancelled").map(e=><option key={e.id} value={e.id}>{e.name} — {e.destination}</option>)}</select></label>
          <label>Destination<input required maxLength={150} value={trip.destination} onChange={e=>setTrip({...trip,destination:e.target.value})}/></label>
          <div className="studio-fields">
            <label>Duration (days)<input required type="number" min={1} max={30} value={trip.days} onChange={e=>setTrip({...trip,days:Number(e.target.value)})}/></label>
            <label>Travellers<input required type="number" min={1} max={100} value={trip.travellers} onChange={e=>setTrip({...trip,travellers:Number(e.target.value)})}/></label>
            <label>Group budget (INR)<input required type="number" min={1} step="any" value={trip.budget} onChange={e=>setTrip({...trip,budget:Number(e.target.value)})}/></label>
            <label>Travel style<select value={trip.travel_style} onChange={e=>setTrip({...trip,travel_style:e.target.value})}>{["Leisure","Family","Honeymoon","Adventure","Luxury","Budget","Business"].map(s=><option key={s}>{s}</option>)}</select></label>
          </div>
          <label>Additional preferences<textarea rows={4} maxLength={2000} placeholder="Activities, accommodation, dietary needs (avoid personal details)" value={trip.preferences} onChange={e=>setTrip({...trip,preferences:e.target.value})}/></label>
          <button className="primary-button submit-button" disabled={busy}><Sparkles size={18}/>{busy?"Generating itinerary...":result?"Regenerate itinerary":"Generate AI itinerary"}</button>
        </fieldset>
      </form>
      {error && <div className="error" role="alert">{error}</div>}
    </section>
    <section className="panel studio-result">
      <div className="table-heading"><div><h3>Generated itinerary</h3><p className="muted">AI draft · agent review required</p></div>{result && <div className="table-tools"><button className="export-button" onClick={copy}><Copy size={16}/> Copy</button><button className="export-button" onClick={download}><Download size={16}/> Download</button></div>}</div>
      {notice && <p role="status" className="notice">{notice}</p>}
      {busy ? <p className="empty" role="status">Preparing your travel plan. Please wait...</p> : result ? <><div className="itinerary-markdown"><ReactMarkdown remarkPlugins={[remarkGfm]}>{result}</ReactMarkdown></div><div className="notice">Verify prices, availability, travel requirements and safety before sharing with customers.</div></> : <p className="empty">Your day-by-day itinerary will appear here.</p>}
    </section>
    {result && snapshot && !busy && <QuotationStudio trip={snapshot.trip} customerName={snapshot.customerName} itinerary={result} profile={profile}/>}
  </div>;
}


type SavedPackage = {id:number; enquiry_id:number|null; agency_name:string; customer_name:string; destination:string; days:number; travellers:number; budget:number; base_cost:number; markup:number; selling_price:number; estimated_profit:number; travel_style:string; preferences:string; itinerary:string; terms:string; status:string};
function PackagesStudio(){
  const [items,setItems]=useState<SavedPackage[]>([]);
  const [query,setQuery]=useState("");
  const [edit,setEdit]=useState<SavedPackage|null>(null);
  const [busy,setBusy]=useState(false);
  const [message,setMessage]=useState("");
  async function load(){try{const r=await authenticatedFetch(`${API}/packages`);if(!r.ok)throw new Error();setItems(await r.json());}catch{setMessage("Unable to load packages. Check backend.");}}
  useEffect(()=>{void load();},[]);
  async function change(path:string,method:string,body?:unknown){setBusy(true);setMessage("");try{const r=await authenticatedFetch(`${API}${path}`,{method,headers:{"Content-Type":"application/json"},...(body===undefined?{}:{body:JSON.stringify(body)})});if(!r.ok)throw new Error("Request failed. Check package details.");setEdit(null);await load();setMessage("Package updated.");}catch(e){setMessage(e instanceof Error?e.message:"Request failed.");}finally{setBusy(false);}}
  async function pdf(item:SavedPackage){if(!window.confirm("Confirm the saved itinerary, prices and terms have been reviewed before downloading."))return;setBusy(true);try{const r=await authenticatedFetch(`${API}/packages/${item.id}/pdf`);if(!r.ok||!r.headers.get("content-type")?.includes("application/pdf"))throw new Error();const url=URL.createObjectURL(await r.blob());const a=document.createElement("a");a.href=url;a.download=`TravelIQ-Package-${item.id}.pdf`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}catch{setMessage("PDF unavailable. Enter a verified package cost first.");}finally{setBusy(false);}}
  const accepted=items.filter(x=>x.status==="Accepted");
  const filtered=items.filter(x=>`${x.customer_name} ${x.destination} ${x.status}`.toLowerCase().includes(query.toLowerCase()));
  return <><div className="analytics-summary"><span>Saved packages <strong>{items.length}</strong></span><span>Accepted value <strong>{money(accepted.reduce((s,x)=>s+x.selling_price,0))}</strong></span><span>Estimated accepted profit <strong>{money(accepted.reduce((s,x)=>s+x.estimated_profit,0))}</strong></span></div>
  <section className="panel"><div className="table-heading"><h3>Saved travel packages</h3><div className="table-tools"><input className="filter-control" placeholder="Search packages" value={query} onChange={e=>setQuery(e.target.value)}/><button className="export-button" onClick={load}>Refresh</button></div></div>{message&&<p className="notice" role="status">{message}</p>}<div className="table-scroll"><table><thead><tr><th>Customer</th><th>Destination</th><th>Selling price</th><th>Status</th><th>Actions</th></tr></thead><tbody>{filtered.map(x=><tr key={x.id}><td>{x.customer_name}</td><td>{x.destination}</td><td>{money(x.selling_price)}</td><td><select disabled={busy} value={x.status} onChange={e=>change(`/packages/${x.id}/status`,"PATCH",{status:e.target.value})}>{["Draft","Sent","Accepted","Rejected"].map(s=><option key={s}>{s}</option>)}</select></td><td><div className="table-tools"><button className="export-button" disabled={busy} onClick={()=>setEdit({...x})}>Edit</button><button className="export-button" disabled={busy||x.base_cost<=0} onClick={()=>pdf(x)}>PDF</button><button className="export-button" disabled={busy} onClick={()=>{if(window.confirm("Permanently delete this package?"))void change(`/packages/${x.id}`,"DELETE");}}>Delete</button></div></td></tr>)}</tbody></table></div>{!filtered.length&&<p className="empty">No matching packages.</p>}</section>
  {edit&&<section className="panel studio-form"><h3>Edit package #{edit.id}</h3><form onSubmit={e=>{e.preventDefault();void change(`/packages/${edit.id}`,"PUT",edit);}}><fieldset disabled={busy}><div className="studio-fields">{(["agency_name","customer_name","destination"] as const).map(k=><label key={k}>{k.replaceAll("_"," ")}<input required value={edit[k]} onChange={e=>setEdit({...edit,[k]:e.target.value})}/></label>)}{(["days","travellers","budget","base_cost","markup"] as const).map(k=><label key={k}>{k.replaceAll("_"," ")}<input required type="number" min={k==="days"||k==="travellers"?1:0} max={k==="days"?30:k==="travellers"||k==="markup"?100:100000000} step={k==="days"||k==="travellers"?1:0.01} value={edit[k]} onChange={e=>setEdit({...edit,[k]:Number(e.target.value)})}/></label>)}</div><p className="notice">Selling price: {money(edit.base_cost*(1+edit.markup/100))} · Before applicable taxes</p><label>Itinerary<textarea required rows={12} maxLength={60000} value={edit.itinerary} onChange={e=>setEdit({...edit,itinerary:e.target.value})}/></label><label>Terms<textarea rows={4} maxLength={5000} value={edit.terms} onChange={e=>setEdit({...edit,terms:e.target.value})}/></label><button className="primary-button" type="submit">Save changes</button><button className="export-button" type="button" onClick={()=>setEdit(null)}>Cancel</button></fieldset></form></section>}</>;
}

function Workspace({user,onLogout}:{user:AuthUser;onLogout:()=>void}) {
  const [profile,setProfile]=useState<AgencyProfile>({...defaultAgency, agency_name:user.agency_name});
  const [profileReady,setProfileReady]=useState(false);
  const [profileError,setProfileError]=useState("");
  const [origin,setOrigin]=useState("");
  useEffect(()=>setOrigin(window.location.origin),[]);
  const [linkNotice,setLinkNotice]=useState("");
  const brandColor = /^#[0-9a-f]{6}$/i.test(profile.brand_color) ? profile.brand_color : "#0d9488";
  const enquiryLink = origin ? `${origin}/enquiry/${encodeURIComponent(user.agency_slug)}` : "";
  async function copyEnquiryLink(){
    try { await navigator.clipboard.writeText(enquiryLink); setLinkNotice("Link copied."); }
    catch { setLinkNotice("Select the link and copy it manually."); }
  }
  useEffect(()=>{authenticatedFetch(`${API}/agency-settings`).then(r=>{if(!r.ok)throw new Error();return r.json();}).then(p=>{setProfile(p);setProfileReady(true);}).catch(()=>setProfileError("Agency settings could not be loaded. Refresh after checking the backend."));},[]);
  const [enquiries, setEnquiries] = useState<Enquiry[]>([]);
  const [active, setActive] = useState("Overview");
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(emptyForm);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("All");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [sidebar, setSidebar] = useState(false);

  async function loadData() {
    try {
      const response = await authenticatedFetch(`${API}/enquiries`);
      if (!response.ok) throw new Error();
      setEnquiries(await response.json());
      setError("");
    } catch {
      setError("Unable to load enquiries. Check your session and backend.");
    }
  }

  useEffect(() => {
    loadData();
    const timer = setInterval(loadData, 10000);
    return () => clearInterval(timer);
  }, []);

  async function addEnquiry(e: FormEvent) {
    e.preventDefault();
    setSaving(true);

    try {
      const response = await authenticatedFetch(`${API}/enquiries`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(form)
      });

      if (!response.ok) throw new Error();

      setForm(emptyForm);
      setShowForm(false);
      await loadData();
    } catch {
      setError("Unable to save enquiry.");
    } finally {
      setSaving(false);
    }
  }

  async function updateStatus(id: number, status: string) {
    try {
      const response = await authenticatedFetch(`${API}/enquiries/${id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status })
      });

      if (!response.ok) throw new Error();
      await loadData();
    } catch {
      setError("Unable to update status.");
    }
  }

  const confirmed = enquiries.filter(
    e => e.status === "Confirmed"
  );

  const pending = enquiries.filter(
    e => !["Confirmed", "Cancelled"].includes(e.status)
  ).sort((a,b) => (followTime(a.follow_up_at) || Infinity) - (followTime(b.follow_up_at) || Infinity));

  const bookingValue = confirmed.reduce(
    (sum, e) => sum + e.budget, 0
  );

  const conversion = enquiries.length
    ? (confirmed.length / enquiries.length * 100).toFixed(1)
    : "0";

  const metrics = [
    {
      label: "Total enquiries",
      value: enquiries.length,
      icon: Users,
      color: "blue"
    },
    {
      label: "Confirmed bookings",
      value: confirmed.length,
      icon: CalendarCheck,
      color: "green"
    },
    {
      label: "Estimated booking value",
      value: money(bookingValue),
      icon: Wallet,
      color: "purple"
    },
    {
      label: "Conversion rate",
      value: `${conversion}%`,
      icon: TrendingUp,
      color: "orange"
    }
  ];

  const filtered = enquiries.filter(e => {
    const matches = `${e.name} ${e.destination} ${e.email}`
      .toLowerCase().includes(search.toLowerCase());

    return matches && (active === "Bookings" || statusFilter === "All" || e.status === statusFilter) &&
      (active !== "Bookings" || e.status === "Confirmed");
  });

  const statusData = statuses.map((name, i) => ({ name, count: enquiries.filter(e => e.status === name).length, color: colors[i] }));
  const destinations = new Map<string, {name: string; count: number; value: number}>();
  for (const e of enquiries) {
    const name = e.destination.trim() || "Unspecified";
    const key = name.toLowerCase();
    const row = destinations.get(key) || {name, count: 0, value: 0};
    row.count++;
    if (e.status === "Confirmed") row.value += e.budget;
    destinations.set(key, row);
  }
  const demand = [...destinations.values()].sort((a,b) => b.count-a.count).slice(0,6);
  const values = [...destinations.values()].filter(e => e.value > 0).sort((a,b) => b.value-a.value).slice(0,8);
  function exportCSV() {
    const cell = (v: unknown) => {
      let text = String(v ?? "");
      if (/^[\s]*[=+@-]|^[\t\r\n]/.test(text)) text = "'" + text;
      return '"' + text.replaceAll('"', '""') + '"';
    };
    const rows = [["ID","Name","Email","Phone","Destination","Travellers","Budget INR","Travel date","Status"], ...filtered.map(e => [e.id,e.name,e.email,e.phone,e.destination,e.travellers,e.budget,e.travel_date,e.status])];
    const blob = new Blob(["\uFEFF" + rows.map(r => r.map(cell).join(",")).join("\r\n")], {type:"text/csv;charset=utf-8"});
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a"); a.href=url; a.download="traveliq-enquiries.csv"; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  return (
    <div className="app-shell" style={{"--primary":brandColor} as CSSProperties}>

      <aside className={`sidebar ${sidebar ? "open" : ""}`}>
        <div className="brand">
          <div className="brand-icon" style={{background:brandColor}}>{/^https:\/\//i.test(profile.logo_url)?<img src={profile.logo_url} alt="Agency logo" referrerPolicy="no-referrer" style={{width:32,height:32,objectFit:"contain"}} onError={e=>{e.currentTarget.style.display="none";}}/>:<Plane size={24}/>}</div>
          <div>
            <h2 style={{overflowWrap:"anywhere"}}>{profile.agency_name}</h2>
            <span>{profile.tagline}</span>
          </div>
        </div>

        <p className="nav-label">WORKSPACE</p>

        <nav>
          {navigation.map(item => (
            <button
              key={item.name}
              className={`nav-item ${
                active === item.name ? "active" : ""
              }`}
              onClick={() => {
                setActive(item.name);
                setStatusFilter("All");
                setSearch("");
                window.scrollTo(0, 0);
                setSidebar(false);
              }}
            >
              <item.icon size={19} />
              {item.name}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <span className="online-dot" />
          Powered by TravelIQ
        </div>
      </aside>

      <main className="main">

        <header className="topbar">
          <div className="breadcrumb">
            <button
              className="mobile-menu"
              onClick={() => setSidebar(!sidebar)}
              aria-label="Toggle menu"
            >
              <Menu />
            </button>
            <span className="agency-breadcrumb">{profile.agency_name}</span> / <strong>{active}</strong>
          </div>

          <div className="header-right">
            <button
              className="icon-button"
              onClick={loadData}
              aria-label="Refresh data"
            >
              <RefreshCw size={19} />
            </button>

            <button
              className="icon-button"
              onClick={() => setActive("Automation")}
              aria-label="View reminders"
            >
              <Bell size={20} />
            </button>

            <span style={{fontSize:13}}>{user.full_name} · {user.role}</span><div className="avatar">{user.full_name.charAt(0).toUpperCase()}</div><button className="export-button" onClick={onLogout}>Logout</button>
          </div>
        </header>

        <div className="content">

          <div className="page-heading">
            <div>
              <p className="eyebrow">TRAVEL BUSINESS MANAGEMENT</p>
              <h1>{active === "Overview"
                ? `Welcome, ${user.full_name.split(" ")[0]}` : active}</h1>
              <p className="muted">
                Manage {profile.agency_name} from your dedicated workspace.
              </p>
            </div>

            <button
              className="primary-button"
              onClick={() => setShowForm(true)}
            >
              <Plus size={19} /> New enquiry
            </button>
          </div>

          {error && <div className="error">{error}</div>}

          {active === "Overview" && (
            <>
              <section className="agency-welcome">
                <div><p className="agency-kicker">YOUR AGENCY WORKSPACE</p><h2>{profile.agency_name}</h2><p>{profile.tagline}</p></div>
                <div className="agency-link-box"><strong>Customer enquiry link</strong><p>Portal setup pending in the next development step. Do not share yet.</p><div className="agency-link-row"><input aria-label="Planned enquiry link" readOnly value={enquiryLink}/><button type="button" disabled={!enquiryLink} onClick={copyEnquiryLink}><Copy size={16}/> Copy</button></div>{linkNotice && <small role="status">{linkNotice}</small>}</div>
              </section>
              <div className="metrics">
                {metrics.map(m => (
                  <div className="metric-card" key={m.label}>
                    <div className={`metric-icon ${m.color}`}>
                      <m.icon size={22} />
                    </div>
                    <p>{m.label}</p>
                    <h2>{m.value}</h2>
                    <span className="metric-caption">
                      <ArrowUpRight size={14} /> Live database
                    </span>
                  </div>
                ))}
              </div>

              <div className="analytics-summary"><span>Average confirmed booking <strong>{money(confirmed.length ? bookingValue / confirmed.length : 0)}</strong></span><span>Pending leads <strong>{pending.length}</strong></span><span>Due follow-ups <strong>{pending.filter(e => followLabel(e.follow_up_at) === "Due").length}</strong></span></div>
              <div className="analytics-grid">
                <section className="panel chart-panel">
                  <h3>Booking value by destination</h3><p className="muted">Top 8 destinations · confirmed budgets, not collected revenue</p>
                  {values.length ? <div className="chart-area"><ResponsiveContainer width="100%" height="100%"><BarChart data={values} margin={{top:15,right:12,left:8,bottom:20}}><CartesianGrid strokeDasharray="3 3" vertical={false}/><XAxis dataKey="name" tick={{fontSize:11}} angle={-20} textAnchor="end" height={55}/><YAxis tick={{fontSize:11}} tickFormatter={v => `₹${(v/1000).toLocaleString("en-IN")}k`}/><Tooltip formatter={v => money(Number(v))}/><Bar dataKey="value" name="Booking value" fill={brandColor} radius={[6,6,0,0]}/></BarChart></ResponsiveContainer></div> : <p className="empty">No confirmed booking value yet.</p>}
                </section>
                <section className="panel chart-panel"><h3>Lead distribution</h3><p className="muted">All customer enquiries</p>
                  {enquiries.length ? <div className="chart-area"><ResponsiveContainer width="100%" height="100%"><PieChart><Pie data={statusData.filter(e=>e.count>0)} dataKey="count" nameKey="name" innerRadius="48%" outerRadius="75%" paddingAngle={3}>{statusData.filter(e=>e.count>0).map(e=><Cell key={e.name} fill={e.color}/>)}</Pie><Tooltip/><Legend wrapperStyle={{fontSize:12}}/></PieChart></ResponsiveContainer></div> : <p className="empty">No enquiries yet.</p>}
                </section>
                <section className="panel chart-panel demand-panel"><h3>Popular destinations</h3><p className="muted">Top 6 by enquiry count · all statuses</p>
                  {demand.length ? <div className="chart-area"><ResponsiveContainer width="100%" height="100%"><BarChart data={demand} layout="vertical" margin={{left:15,right:20}}><CartesianGrid strokeDasharray="3 3" horizontal={false}/><XAxis type="number" allowDecimals={false}/><YAxis type="category" dataKey="name" width={90} tick={{fontSize:12}}/><Tooltip/><Bar dataKey="count" name="Enquiries" fill="#2563eb" radius={[0,6,6,0]}/></BarChart></ResponsiveContainer></div> : <p className="empty">No destination data yet.</p>}
                </section>
              </div>
              <div className="overview-grid">
                <section className="panel">
                  <h3>Sales pipeline</h3>
                  <p className="muted">Current enquiry distribution</p>

                  {["New Lead", "Contacted", "Quoted",
                    "Confirmed", "Cancelled"].map(status => {
                    const count = enquiries.filter(
                      e => e.status === status
                    ).length;

                    return (
                      <div className="pipeline-row" key={status}>
                        <div className="pipeline-label">
                          <span>{status}</span>
                          <strong>{count}</strong>
                        </div>
                        <div className="progress-track">
                          <div
                            className="progress-fill"
                            style={{
                              width: `${enquiries.length
                                ? count / enquiries.length * 100
                                : 0}%`
                            }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </section>

                <section className="panel">
                  <h3>Follow-up queue</h3>
                  <p className="muted">
                    Enquiries requiring attention
                  </p>

                  {pending.length === 0 && (
                    <p className="empty">No pending enquiries.</p>
                  )}

                  {pending.slice(0, 5).map(e => (
                    <div className="activity" key={e.id}>
                      <div className="activity-icon">
                        <Clock size={17} />
                      </div>
                      <div>
                        <strong>{e.name}</strong>
                        <p>{e.destination} · {e.status} · <span className={followLabel(e.follow_up_at) === "Due" ? "due-label" : "upcoming-label"}>{followLabel(e.follow_up_at)}</span></p>
                      </div>
                    </div>
                  ))}
                </section>
              </div>
            </>
          )}

          {["Overview", "Enquiries", "Bookings"].includes(active) && (
            <section className="panel table-panel">

              <div className="table-heading">
                <div>
                  <h3>{active === "Bookings"
                    ? "Confirmed bookings" : "Customer enquiries"}</h3>
                  <p className="muted">
                    Manage your customer pipeline
                  </p>
                </div>

                <div className="table-tools">
                {active !== "Bookings" && <select className="filter-control" aria-label="Filter status" value={statusFilter} onChange={e=>setStatusFilter(e.target.value)}><option value="All">All statuses</option>{statuses.map(s=><option key={s}>{s}</option>)}</select>}
                <button className="export-button" onClick={exportCSV} disabled={!filtered.length}><Download size={16}/> Export CSV</button>
                <div className="search">
                  <Search size={18} />
                  <input
                    placeholder="Search enquiries..."
                    value={search}
                    onChange={e => setSearch(e.target.value)}
                  />
                </div>
                </div>
              </div>

              <div className="table-scroll">
                <table>
                  <thead>
                    <tr>
                      <th>Customer</th>
                      <th>Destination</th>
                      <th>Travellers</th>
                      <th>Budget</th>
                      <th>Travel date</th>
                      <th>Status</th>
                    </tr>
                  </thead>

                  <tbody>
                    {filtered.map(e => (
                      <tr key={e.id}>
                        <td>
                          <strong>{e.name}</strong>
                          <small>{e.email}</small>
                        </td>
                        <td>{e.destination}</td>
                        <td>{e.travellers}</td>
                        <td>{money(e.budget)}</td>
                        <td>{e.travel_date || "Not specified"}</td>
                        <td>
                          <select
                            className={`status ${
                              e.status.toLowerCase().replaceAll(" ", "-")
                            }`}
                            value={e.status}
                            onChange={event =>
                              updateStatus(e.id, event.target.value)
                            }
                          >
                            {["New Lead", "Contacted", "Quoted",
                              "Confirmed", "Cancelled"].map(s => (
                              <option key={s}>{s}</option>
                            ))}
                          </select>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>

                {!filtered.length && (
                  <p className="empty">No enquiries found.</p>
                )}
              </div>
            </section>
          )}

          {active === "Automation" && (
            <AutomationStudio token={sessionToken} />
          )}

          <div hidden={active !== "AI Itinerary"}><ItineraryStudio enquiries={enquiries} profile={profile}/></div>

          {active === "Travel Packages" && <PackagesStudio/>}

          {active === "Settings" && (profileReady ? <AgencyStudio profile={profile} onSaved={setProfile}/> : <p className="notice">{profileError || "Loading agency settings..."}</p>)}

          <footer>© TravelIQ · Travel Business Automation</footer>
        </div>
      </main>

      {showForm && (
        <div className="modal-overlay">
          <div className="modal">
            <div className="modal-heading">
              <div>
                <h2>New customer enquiry</h2>
                <p className="muted">Add a new travel lead.</p>
              </div>

              <button
                className="icon-button"
                onClick={() => setShowForm(false)}
                aria-label="Close form"
              >
                <X />
              </button>
            </div>

            <form onSubmit={addEnquiry}>
              <div className="form-grid">
                {[
                  { key: "name", label: "Customer name", type: "text" },
                  { key: "email", label: "Email address", type: "email" },
                  { key: "phone", label: "Phone number", type: "tel" },
                  { key: "destination", label: "Destination", type: "text" },
                  { key: "travellers", label: "Travellers", type: "number" },
                  { key: "budget", label: "Budget (INR)", type: "number" },
                  { key: "travel_date", label: "Travel date", type: "date" }
                ].map(field => (
                  <label key={field.key}>
                    {field.label}
                    <input
                      type={field.type}
                      required
                      min={field.key === "travellers" ? 1
                        : field.key === "budget" ? 0 : undefined}
                      value={form[field.key as keyof typeof form]}
                      onChange={e => setForm({
                        ...form,
                        [field.key]: field.type === "number"
                          ? Number(e.target.value)
                          : e.target.value
                      })}
                    />
                  </label>
                ))}
              </div>

              <button
                type="submit"
                className="primary-button submit-button"
                disabled={saving}
              >
                {saving ? "Saving..." : "Create enquiry"}
              </button>
            </form>
          </div>
        </div>
      )}

    </div>
  );
}


type AuthUser = {
  id: number;
  full_name: string;
  email: string;
  role: string;
  agency_id: number;
  agency_name: string;
  agency_slug: string;
};

let sessionToken = "";

async function authenticatedFetch(
  url: string,
  init: RequestInit = {}
) {
  const token = sessionToken;

  const headers = new Headers(init.headers);

  headers.set(
    "Authorization",
    `Bearer ${token}`
  );

  const response = await fetch(url, {
    ...init,
    headers,
    cache: "no-store"
  });

  if (
    response.status === 401 &&
    token === sessionToken
  ) {
    window.dispatchEvent(
      new Event("traveliq-expired")
    );
  }

  return response;
}


export default function Home() {

  const [user, setUser] =
    useState<AuthUser | null>(null);

  const [mode, setMode] =
    useState<"login" | "register">("login");

  const [agencyName, setAgencyName] =
    useState("");

  const [fullName, setFullName] =
    useState("");

  const [email, setEmail] =
    useState("");

  const [password, setPassword] =
    useState("");

  const [confirmPassword, setConfirmPassword] =
    useState("");

  const [showPassword, setShowPassword] =
    useState(false);

  const [busy, setBusy] =
    useState(false);

  const [message, setMessage] =
    useState("");


  function logout() {

    sessionToken = "";

    setUser(null);

    setPassword("");

    setConfirmPassword("");

    setMessage("");
  }


  useEffect(() => {

    const expired = () => {

      logout();

      setMessage(
        "Your session has expired. Please sign in again."
      );
    };

    window.addEventListener(
      "traveliq-expired",
      expired
    );

    return () => window.removeEventListener(
      "traveliq-expired",
      expired
    );

  }, []);


  function changeMode() {

    setMode(
      mode === "login"
        ? "register"
        : "login"
    );

    setMessage("");

    setPassword("");

    setConfirmPassword("");
  }


  async function authenticate(e: FormEvent) {

    e.preventDefault();

    if (busy) return;

    setMessage("");

    if (mode === "register") {

      if (password.length < 12) {

        setMessage(
          "Password must contain at least 12 characters."
        );

        return;
      }

      if (password !== confirmPassword) {

        setMessage(
          "Passwords do not match."
        );

        return;
      }
    }

    setBusy(true);

    try {

      let response: Response;

      if (mode === "register") {

        response = await fetch(
          `${API}/auth/register`,
          {
            method: "POST",

            headers: {
              "Content-Type": "application/json"
            },

            body: JSON.stringify({

              agency_name: agencyName.trim(),

              full_name: fullName.trim(),

              email: email.trim(),

              password

            })
          }
        );

      } else {

        response = await fetch(
          `${API}/auth/login`,
          {
            method: "POST",

            headers: {
              "Content-Type":
                "application/x-www-form-urlencoded"
            },

            body: new URLSearchParams({

              username: email.trim(),

              password,

              grant_type: "password"

            })
          }
        );
      }

      const data = await response.json();

      if (!response.ok) {

        throw new Error(

          typeof data.detail === "string"

            ? data.detail

            : "Please check your details and try again."

        );
      }

      if (
        typeof data.access_token !== "string" ||
        !data.user?.agency_id
      ) {

        throw new Error(
          "Invalid authentication response."
        );
      }

      sessionToken = data.access_token;

      setUser(data.user);

      setPassword("");

      setConfirmPassword("");

    } catch (error) {

      setMessage(

        error instanceof Error

          ? error.message

          : "Unable to connect to TravelIQ."

      );

    } finally {

      setBusy(false);

    }
  }


  if (user) {

    return (

      <Workspace

        key={`${user.agency_id}-${user.id}`}

        user={user}

        onLogout={logout}

      />

    );
  }


  return (

    <main className="auth-shell">

      <div className="auth-layout">

        {/* LEFT SIDE */}

        <section className="auth-intro">

          <div className="auth-brand">

            <div className="auth-brand-icon">

              <Plane size={30}/>

            </div>

            <div>

              <h2>TravelIQ</h2>

              <span>BUSINESS SUITE</span>

            </div>

          </div>

          <div className="auth-hero">

            <p className="auth-eyebrow">

              THE INTELLIGENT TRAVEL WORKSPACE

            </p>

            <h1>

              Your business.<br/>

              Your brand.<br/>

              <span>One platform.</span>

            </h1>

            <p className="auth-description">

              Spend less time managing enquiries

              and more time growing your travel business.

            </p>

          </div>

          <div className="auth-features">

            {[

              {
                icon: Users,
                title: "Customer CRM",
                description: "Manage every travel enquiry."
              },

              {
                icon: Sparkles,
                title: "AI Itineraries",
                description: "Create personalised travel plans."
              },

              {
                icon: Download,
                title: "Professional Quotations",
                description: "Generate branded PDF proposals."
              },

              {
                icon: Workflow,
                title: "Smart Automation",
                description: "Manage scheduled follow-ups."
              }

            ].map(feature => (

              <div

                className="auth-feature"

                key={feature.title}

              >

                <div className="auth-feature-icon">

                  <feature.icon size={22}/>

                </div>

                <div>

                  <strong>{feature.title}</strong>

                  <p>{feature.description}</p>

                </div>

              </div>

            ))}

          </div>

          <p className="auth-footer">

            TravelIQ — Built for modern travel businesses.

          </p>

        </section>


        {/* RIGHT SIDE */}

        <section className="auth-form-area">

          <div className="auth-card">

            <div className="auth-tabs">

              <button

                type="button"

                disabled={busy}

                className={
                  mode === "login" ? "selected" : ""
                }

                onClick={() => {
                  if (mode !== "login") changeMode();
                }}

              >

                Sign in

              </button>

              <button

                type="button"

                disabled={busy}

                className={
                  mode === "register" ? "selected" : ""
                }

                onClick={() => {
                  if (mode !== "register") changeMode();
                }}

              >

                Create account

              </button>

            </div>

            <h2>

              {mode === "login"

                ? "Welcome back"

                : "Create your workspace"}

            </h2>

            <p className="auth-subtitle">

              {mode === "login"

                ? "Sign in to manage your travel business."

                : "Set up your own private agency workspace."}

            </p>

            <form

              className="auth-form"

              onSubmit={authenticate}

            >

              <fieldset disabled={busy}>

                {mode === "register" && (

                  <>

                    <label>

                      Travel agency name

                      <input

                        required

                        minLength={2}

                        maxLength={150}

                        autoComplete="organization"

                        placeholder="e.g. Himalayan Travels"

                        value={agencyName}

                        onChange={e =>
                          setAgencyName(e.target.value)
                        }

                      />

                    </label>

                    <label>

                      Full name

                      <input

                        required

                        maxLength={150}

                        autoComplete="name"

                        placeholder="Your full name"

                        value={fullName}

                        onChange={e =>
                          setFullName(e.target.value)
                        }

                      />

                    </label>

                  </>

                )}

                <label>

                  Business email

                  <input

                    type="email"

                    required

                    autoComplete="username"

                    placeholder="you@agency.com"

                    value={email}

                    onChange={e =>
                      setEmail(e.target.value)
                    }

                  />

                </label>

                <label>

                  Password

                  <input

                    type={
                      showPassword ? "text" : "password"
                    }

                    required

                    minLength={
                      mode === "register" ? 12 : undefined
                    }

                    maxLength={128}

                    autoComplete={
                      mode === "register"
                        ? "new-password"
                        : "current-password"
                    }

                    placeholder={
                      mode === "register"
                        ? "At least 12 characters"
                        : "Enter your password"
                    }

                    value={password}

                    onChange={e =>
                      setPassword(e.target.value)
                    }

                  />

                </label>

                {mode === "register" && (

                  <label>

                    Confirm password

                    <input

                      type={
                        showPassword ? "text" : "password"
                      }

                      required

                      autoComplete="new-password"

                      placeholder="Repeat your password"

                      value={confirmPassword}

                      onChange={e =>
                        setConfirmPassword(e.target.value)
                      }

                    />

                  </label>

                )}

                <label className="auth-checkbox">

                  <input

                    type="checkbox"

                    checked={showPassword}

                    onChange={e =>
                      setShowPassword(e.target.checked)
                    }

                  />

                  Show password

                </label>

                {message && (

                  <p className="auth-error" role="alert">

                    {message}

                  </p>

                )}

                <button

                  className="auth-submit"

                  type="submit"

                  disabled={busy}

                >

                  {busy

                    ? "Please wait..."

                    : mode === "login"

                    ? "Sign in to workspace"

                    : "Create agency account"}

                  {!busy && <ArrowUpRight size={18}/>}

                </button>

              </fieldset>

            </form>

            <p className="auth-switch">

              {mode === "login"

                ? "New to TravelIQ?"

                : "Already have an account?"}

              {" "}

              <button

                type="button"

                disabled={busy}

                onClick={changeMode}

              >

                {mode === "login"

                  ? "Create an account"

                  : "Sign in"}

              </button>

            </p>

            <div className="auth-security">

              Private agency workspace

              <span> | </span>

              Secure authentication

            </div>

          </div>

        </section>

      </div>

    </main>

  );
}
