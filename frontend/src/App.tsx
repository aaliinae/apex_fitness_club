import {useEffect,useMemo,useState} from 'react';
import {Activity,ArrowUpRight,CalendarDays,Check,ChevronDown,Clock3,Dumbbell,LayoutDashboard,LogOut,Mail,Menu,Plus,Search,ShieldCheck,Users,X,AlertCircle,CalendarCheck,UserRound,Settings,TrendingUp} from 'lucide-react';
const API=import.meta.env.VITE_API_URL||'http://localhost:8000/api';
const APP_PAGES=['overview','booking','appointments','clients','schedule'];
const pageFromHash=()=>{const h=window.location.hash.slice(1);return APP_PAGES.includes(h)?h:'overview'};
type User={id:number;email:string;first_name:string;last_name:string;role:string;phone:string};
type Trainer={id:number;name:string;specialty:string;bio:string};
type Slot={id:number;trainer:number;trainer_name:string;start_at:string;end_at:string};
type Booking={id:number;booking_reference:string;client_name:string;trainer_name:string;start_at:string;end_at:string;booking_status:string};
type Client={id:number;full_name:string;email:string;phone:string;registration_date:string;status:string;notes:string};
async function api(path:string,token:string|null,options:RequestInit={}){const headers:any={'Content-Type':'application/json',...(options.headers||{})};if(token)headers.Authorization=`Bearer ${token}`;const res=await fetch(API+path,{...options,headers});const data=await res.json().catch(()=>({}));if(!res.ok)throw new Error(data.detail||Object.values(data).flat().join(' ')||'Something went wrong');return data;}
const fmt=(d:string)=>new Date(d).toLocaleString('en-US',{weekday:'short',month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'});
export default function App(){
 const [token,setToken]=useState(localStorage.getItem('apex_token'));const [user,setUser]=useState<User|null>(null);const [page,setPage]=useState(pageFromHash);const [trainers,setTrainers]=useState<Trainer[]>([]);const [slots,setSlots]=useState<Slot[]>([]);const [bookings,setBookings]=useState<Booking[]>([]);const [clients,setClients]=useState<Client[]>([]);const [kpis,setKpis]=useState<any>({});const [busy,setBusy]=useState(false);const [message,setMessage]=useState('');const [error,setError]=useState('');const [search,setSearch]=useState('');const [selectedTrainer,setSelectedTrainer]=useState('');const [login,setLogin]=useState({email:'',password:''});const [reg,setReg]=useState({first_name:'',last_name:'',email:'',phone:'',password:''});const [slotForm,setSlotForm]=useState({trainer:'',start_at:'',end_at:''});const [showSlot,setShowSlot]=useState(false);
 const staff=user?.role==='manager'||user?.role==='receptionist';
 const trainerUser=user?.role==='trainer';
 const flash=(m:string,e=false)=>{setMessage(e?'':m);setError(e?m:'');setTimeout(()=>{setMessage('');setError('')},8000)};
 async function refresh(t=token){if(!t)return;try{const [me,tr,sl,bk]=await Promise.all([api('/me/',t),api('/trainers/',t),api('/slots/',t),api('/bookings/',t)]);setUser(me);setTrainers(tr);setSlots(sl);setBookings(bk);if(me.role==='manager'||me.role==='receptionist'){const [cl,k]=await Promise.all([api('/clients/',t),api('/kpis/',t)]);setClients(cl);setKpis(k)}}catch(e:any){if(String(e.message).includes('credentials')||String(e.message).includes('token'))logout();else flash(e.message,true)}}
 useEffect(()=>{if(token)refresh(token)},[token]);
 useEffect(()=>{if(user&&APP_PAGES.includes(page))window.history.replaceState(null,'','#'+page)},[page,user]);
 async function signIn(e:any){e.preventDefault();setBusy(true);try{const d=await api('/auth/token/',null,{method:'POST',body:JSON.stringify({username:login.email,password:login.password})});localStorage.setItem('apex_token',d.access);setPage(pageFromHash());setToken(d.access);flash('Welcome to Apex Fitness Club.')}catch(e:any){flash(e.message,true)}finally{setBusy(false)}}
 function logout(){localStorage.removeItem('apex_token');window.history.replaceState(null,'',window.location.pathname);setToken(null);setUser(null);setPage('login')}
 async function register(e:any){e.preventDefault();setBusy(true);try{await api('/register/',null,{method:'POST',body:JSON.stringify(reg)});flash('Registration complete. Please sign in with your new account.');setPage('login')}catch(e:any){flash(e.message,true)}finally{setBusy(false)}}


async function book(slot: Slot) {
  setBusy(true);
  try {
    await api('/bookings/', token!, {
      method: 'POST',
      body: JSON.stringify({ slot: slot.id })
    });

    setPage('appointments');
    flash('Booking confirmed! Your personal training session has been successfully booked. You can view your appointment in My Appointments.');
    await refresh();
  } catch (e: any) {
    flash(e.message, true);
    await refresh();
  } finally {
    setBusy(false);
  }
}
async function cancelBooking(booking: Booking) {
  if (!window.confirm('Are you sure you want to cancel this appointment?')) {
    return;
  }

  setBusy(true);

  try {
    await api(`/bookings/${booking.id}/`, token!, {
      method: 'PATCH',
      body: JSON.stringify({ booking_status: 'cancelled' })
    });

    flash('Appointment cancelled successfully.');
    await refresh();
  } catch (e: any) {
    flash(e.message, true);
  } finally {
    setBusy(false);
  }
}


 async function createSlot(e:any){e.preventDefault();setBusy(true);try{await api('/slots/create/',token!,{method:'POST',body:JSON.stringify({...slotForm,trainer:Number(slotForm.trainer),start_at:new Date(slotForm.start_at).toISOString(),end_at:new Date(slotForm.end_at).toISOString()})});flash('Availability slot added.');setShowSlot(false);await refresh()}catch(e:any){flash(e.message,true)}finally{setBusy(false)}}
 async function loadClients(q=search){try{const d=await api('/clients/?search='+encodeURIComponent(q),token!);setClients(d)}catch(e:any){flash(e.message,true)}}
 async function updateClient(c:Client){const status=prompt('Client status: active or inactive',c.status);if(!status)return;try{await api(`/clients/${c.id}/`,token!,{method:'PATCH',body:JSON.stringify({status})});flash('Client record updated.');await loadClients()}catch(e:any){flash(e.message,true)}}
 const visibleSlots=useMemo(()=>slots.filter(s=>!selectedTrainer||String(s.trainer)===selectedTrainer),[slots,selectedTrainer]);
 if(token&&!user){return <div className="auth-shell" style={{display:'grid',placeItems:'center',gridTemplateColumns:'1fr'}}><div style={{textAlign:'center',display:'grid',gap:12,justifyItems:'center'}}><div className="brand dark" style={{marginBottom:0}}><span className="brand-mark">A</span><span>APEX<span className="brand-muted"> FITNESS CLUB</span></span></div><span className="muted">{error||'Loading your workspace…'}</span>{error&&<button className="primary" onClick={logout}>Back to sign in</button>}</div></div>}
 if(!token||!user){return <div className="auth-shell"><div className="auth-photo"><div className="brand light"><span className="brand-mark">A</span><span>APEX<span className="brand-muted"> FITNESS CLUB</span></span></div><div className="auth-copy"><span className="eyebrow">MOVE WITH PURPOSE</span><h1>Stronger<br/>starts here.</h1><p>Your training journey, organized around you.</p></div><div className="photo-foot">PERSONAL TRAINING · PERFORMANCE · COMMUNITY</div></div><div className="auth-panel"><div className="auth-card"><div className="brand dark"><span className="brand-mark">A</span><span>APEX<span className="brand-muted"> FITNESS CLUB</span></span></div>{page==='register'?<><span className="eyebrow">GET STARTED</span><h2>Create your account</h2><p className="muted">Register once and book your first session.</p><form onSubmit={register} className="form-grid"><label>First name<input required value={reg.first_name} onChange={e=>setReg({...reg,first_name:e.target.value})}/></label><label>Last name<input required value={reg.last_name} onChange={e=>setReg({...reg,last_name:e.target.value})}/></label><label className="wide">Email address<input type="email" required value={reg.email} onChange={e=>setReg({...reg,email:e.target.value})}/></label><label className="wide">Phone number<input required value={reg.phone} onChange={e=>setReg({...reg,phone:e.target.value})} placeholder="+7 700 000 00 00"/></label><label className="wide">Password<input type="password" minLength={8} required value={reg.password} onChange={e=>setReg({...reg,password:e.target.value})}/></label><button className="primary wide" disabled={busy}>{busy?'Creating account…':'Create account'} <ArrowUpRight size={17}/></button></form><p className="switch">Already registered? <button onClick={()=>setPage('login')}>Sign in</button></p></>:<><span className="eyebrow">MEMBER ACCESS</span><h2>Welcome back.</h2><p className="muted">Sign in to manage your fitness journey.</p><form onSubmit={signIn} className="stack"><label>Email address<input type="email" required value={login.email} onChange={e=>setLogin({...login,email:e.target.value})} placeholder="you@example.com"/></label><label>Password<input type="password" required value={login.password} onChange={e=>setLogin({...login,password:e.target.value})}/></label><button className="primary" disabled={busy}>{busy?'Signing in…':'Sign in'} <ArrowUpRight size={17}/></button></form><p className="switch">New to Apex? <button onClick={()=>setPage('register')}>Create an account</button></p><div className="demo-box"><strong>Demo access</strong><span>manager@apex.test · reception@apex.test · trainer@apex.test · client@apex.test</span><span>Password: the demo password configured during seeding</span></div></>}</div><div className="auth-bottom">© 2027 Apex Fitness Club <span>Privacy · Terms</span></div></div>{message&&<div className="toast success"><Check size={17}/>{message}</div>}{error&&<div className="toast error"><AlertCircle size={17}/>{error}</div>}</div>}
 return <div className="app-shell"><aside className="sidebar"><div className="brand light"><span className="brand-mark">A</span><span>APEX<span className="brand-muted"> FITNESS CLUB</span></span></div><div className="club-label">WORKSPACE</div><nav>{[{id:'overview',label:'Overview',icon:LayoutDashboard},{id:'booking',label:'Book a session',icon:CalendarDays},{id:'appointments',label:'Appointments',icon:CalendarCheck},...(staff?[{id:'clients',label:'Client records',icon:Users}]:[]),...((staff||trainerUser)?[{id:'schedule',label:'Availability',icon:Clock3}]:[])].map(item=><button key={item.id} className={page===item.id?'nav active':'nav'} onClick={()=>setPage(item.id)}><item.icon size={18}/>{item.label}</button>)}</nav><div className="sidebar-bottom"><div className="help-card"><div className="help-icon"><ShieldCheck size={18}/></div><strong>Your progress matters.</strong><p>Every session is a step forward. Keep showing up.</p></div><button className="profile" onClick={logout}><div className="avatar">{user.first_name?.[0]}{user.last_name?.[0]}</div><div><strong>{user.first_name} {user.last_name}</strong><span>{user.role}</span></div><LogOut size={16}/></button></div></aside>
 <main className="main"><header className="topbar"><div><div className="crumb">APEX / <b>{page.replace('-',' ').toUpperCase()}</b></div><h1>{page==='overview'?'Good to see you, '+user.first_name+'.':page==='booking'?'Find your next session':page==='appointments'?'Your appointments':page==='clients'?'Member directory':'Trainer availability'}</h1></div><div className="top-actions"><span className="today">{new Date().toLocaleDateString('en-US',{weekday:'long',month:'long',day:'numeric'})}</span><div className="avatar">{user.first_name?.[0]}{user.last_name?.[0]}</div></div></header>
 {message&&<div className="banner success"><Check size={17}/>{message}<button onClick={()=>setMessage('')}><X size={15}/></button></div>}{error&&<div className="banner error"><AlertCircle size={17}/>{error}<button onClick={()=>setError('')}><X size={15}/></button></div>}
 {page==='overview'&&<><section className="hero-card"><div><span className="eyebrow">YOUR FITNESS, YOUR PACE</span><h2>Make time for<br/><em>your strength.</em></h2><p>Find a trainer, choose a time, and make your next move count.</p><button className="hero-button" onClick={()=>setPage('booking')}>Book a session <ArrowUpRight size={17}/></button></div><div className="hero-stats"><div><span>01</span><b>Choose</b><small>Your trainer</small></div><div><span>02</span><b>Schedule</b><small>Your session</small></div><div><span>03</span><b>Show up</b><small>Stronger every day</small></div></div></section>{staff&&<section className="stats-grid"><Stat icon={Users} label="Registered members" value={kpis.clients??clients.length} sub="Centralized client records"/><Stat icon={Dumbbell} label="Active trainers" value={kpis.trainers??trainers.length} sub="Available professionals"/><Stat icon={CalendarCheck} label="Appointments" value={kpis.appointments??bookings.length} sub="Active and completed"/><Stat icon={Activity} label="No-show rate" value={kpis.no_show_rate==null?'—':kpis.no_show_rate+'%'} sub="Pilot tracking indicator"/></section>}<div className="section-head"><div><span className="eyebrow">QUICK ACCESS</span><h2>{staff?'Club operations':'Your training plan'}</h2></div></div><div className="quick-grid"><button className="quick-card" onClick={()=>setPage('booking')}><div className="quick-icon"><CalendarDays/></div><b>Book a trainer</b><span>Browse free time slots</span><ArrowUpRight/></button><button className="quick-card" onClick={()=>setPage('appointments')}><div className="quick-icon"><CalendarCheck/></div><b>My appointments</b><span>Review your bookings</span><ArrowUpRight/></button>{staff&&<button className="quick-card" onClick={()=>setPage('clients')}><div className="quick-icon"><Users/></div><b>Client records</b><span>Search and maintain members</span><ArrowUpRight/></button>}</div><section className="section"><div className="section-head"><div><span className="eyebrow">UP NEXT</span><h2>Upcoming sessions</h2></div><button className="text-button" onClick={()=>setPage('appointments')}>View all <ArrowUpRight size={15}/></button></div><BookingTable bookings={bookings.filter(b=>b.booking_status==='confirmed'&&new Date(b.start_at)>new Date()).slice(0,4)} onCancel={user.role==='client'?cancelBooking:undefined}/></section></>}
 {page==='booking'&&!trainerUser&&<><div className="intro-row"><div><span className="eyebrow">TRAINER DIRECTORY</span><h2>Choose your coach</h2><p className="muted">Explore available trainers and choose a time that works for you.</p></div></div><div className="trainer-grid">{trainers.map((t,i)=><div className="trainer-card" key={t.id}><div className={'trainer-photo p'+i}><div className="trainer-initial">{t.name.split(' ').map(x=>x[0]).join('')}</div><span className="trainer-tag">PERSONAL TRAINER</span></div><div className="trainer-info"><h3>{t.name}</h3><p>{t.specialty}</p><span className="muted small">{t.bio||'Focused coaching, tailored to your goals.'}</span><button className="outline" onClick={()=>{setSelectedTrainer(String(t.id));document.getElementById('slots')?.scrollIntoView({behavior:'smooth'})}}>View availability <ArrowUpRight size={16}/></button></div></div>)}</div><section className="section" id="slots"><div className="section-head"><div><span className="eyebrow">LIVE AVAILABILITY</span><h2>Available time slots</h2></div><select value={selectedTrainer} onChange={e=>setSelectedTrainer(e.target.value)}><option value="">All trainers</option>{trainers.map(t=><option value={t.id} key={t.id}>{t.name}</option>)}</select></div>{visibleSlots.length?<div className="slot-grid">{visibleSlots.map(s=><div className="slot-card" key={s.id}><div><b>{s.trainer_name}</b><span>{fmt(s.start_at)}</span><small>60-minute session</small></div><button className="primary compact" disabled={busy||user.role!=='client'} onClick={()=>book(s)}>Confirm <ArrowUpRight size={15}/></button></div>)}</div>:<Empty title="No available slots" text="Try another trainer or check back later."/>}</section></>}
 {page==='appointments'&&<section className="section"><div className="section-head"><div><span className="eyebrow">BOOKING HISTORY</span><h2>All appointments</h2></div><button className="primary compact" onClick={()=>setPage('booking')}>New booking <Plus size={15}/></button></div><BookingTable
                                                                                                                                                                                                                                                                                           bookings={bookings}
                                                                                                                                                                                                                                                                                           onCancel={user.role === 'client' ? cancelBooking : undefined}
                                                                                                                                                                                                                                                                                         /></section>}
 {page==='clients'&&staff&&<section className="section"><div className="section-head"><div><span className="eyebrow">MEMBER MANAGEMENT</span><h2>Centralized client records</h2></div><div className="search-box"><Search size={16}/><input placeholder="Search name, email or phone" value={search} onChange={e=>{setSearch(e.target.value);loadClients(e.target.value)}}/></div></div><div className="table-wrap"><table><thead><tr><th>Member</th><th>Contact</th><th>Registered</th><th>Status</th><th></th></tr></thead><tbody>{clients.map(c=><tr key={c.id}><td><b>{c.full_name}</b><small>Member #{c.id}</small></td><td>{c.email}<small>{c.phone}</small></td><td>{new Date(c.registration_date).toLocaleDateString()}</td><td><span className={'status '+c.status}>{c.status}</span></td><td><button className="icon-button" onClick={()=>updateClient(c)}><Settings size={16}/></button></td></tr>)}</tbody></table>{!clients.length&&<Empty title="No members found" text="Try a different search."/>}</div></section>}
 {page==='schedule'&&staff&&<section className="section"><div className="section-head"><div><span className="eyebrow">STAFF SCHEDULING</span><h2>Trainer availability</h2></div><button className="primary compact" onClick={()=>setShowSlot(!showSlot)}><Plus size={16}/> Add time slot</button></div>{showSlot&&<form className="slot-form" onSubmit={createSlot}><label>Trainer<select required value={slotForm.trainer} onChange={e=>setSlotForm({...slotForm,trainer:e.target.value})}><option value="">Select trainer</option>{trainers.map(t=><option value={t.id} key={t.id}>{t.name}</option>)}</select></label><label>Start<input required type="datetime-local" value={slotForm.start_at} onChange={e=>setSlotForm({...slotForm,start_at:e.target.value})}/></label><label>End<input required type="datetime-local" value={slotForm.end_at} onChange={e=>setSlotForm({...slotForm,end_at:e.target.value})}/></label><button className="primary" disabled={busy}>Save availability</button></form>}<div className="table-wrap"><table><thead><tr><th>Trainer</th><th>Date & time</th><th>Duration</th><th>Status</th></tr></thead><tbody>{slots.map(s=><tr key={s.id}><td>{s.trainer_name}</td><td>{fmt(s.start_at)}</td><td>{Math.round((new Date(s.end_at).getTime()-new Date(s.start_at).getTime())/60000)} min</td><td><span className="status active">Available</span></td></tr>)}</tbody></table></div></section>}
 <footer className="footer">© 2027 Apex Fitness Club <span>Built for better training experiences.</span></footer></main></div>
}
function Stat({icon:Icon,label,value,sub}:any){return <div className="stat-card"><div className="stat-top"><span>{label}</span><Icon size={18}/></div><strong>{value}</strong><small>{sub}</small></div>}
function BookingTable({
  bookings,
  onCancel
}: {
  bookings: Booking[];
  onCancel?: (booking: Booking) => void;
}) {
  if (!bookings.length) {
    return <Empty title="No appointments yet" text="Your confirmed sessions will appear here."/>;
  }

  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Reference</th>
            <th>Trainer</th>
            <th>Date & time</th>
            <th>Status</th>
            <th>Action</th>
          </tr>
        </thead>
        <tbody>
          {bookings.map(b => (
            <tr key={b.id}>
              <td><b>{b.booking_reference}</b></td>
              <td>{b.trainer_name}</td>
              <td>{fmt(b.start_at)}</td>
              <td>
                <span className={'status ' + b.booking_status}>
                  {b.booking_status}
                </span>
              </td>
              <td>
                {onCancel && b.booking_status === 'confirmed' && (
                  <button
                    className="outline"
                    onClick={() => onCancel(b)}
                  >
                    Cancel
                  </button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
function Empty({title,text}:{title:string;text:string}){return <div className="empty"><CalendarDays size={25}/><b>{title}</b><span>{text}</span></div>}
