'use client';
import { useState } from 'react';
const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
export default function Admin() {
  const [username, setUsername] = useState('admin'); const [password, setPassword] = useState('');
  const [token, setToken] = useState(''); const [schemes, setSchemes] = useState<any[]>([]); const [msg, setMsg] = useState('');
  async function login() {
    const r = await fetch(`${API}/api/admin/login`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ username, password }) });
    if (!r.ok) { setMsg('Login failed'); return; }
    const d = await r.json(); setToken(d.token);
    const s = await (await fetch(`${API}/api/schemes`)).json(); setSchemes(s.schemes); setMsg('Logged in');
  }
  async function verify(slug: string) {
    const r = await fetch(`${API}/api/admin/schemes/${slug}/verify`, { method: 'POST', headers: { Authorization: `Bearer ${token}` } });
    setMsg(r.ok ? `Verified ${slug}` : 'Verify failed');
    const s = await (await fetch(`${API}/api/schemes`)).json(); setSchemes(s.schemes);
  }
  return <main className="max-w-3xl mx-auto p-4">
    <h1 className="text-3xl font-bold">Admin — AI Sarkari Sahayak</h1>
    <p className="mt-2">Scheme review and verification. Full CRUD is available via the authenticated admin API (see README).</p>
    {!token ? <div className="bg-white rounded-2xl p-5 mt-4 shadow">
      <input className="w-full border rounded-xl p-4 text-lg" value={username} onChange={e => setUsername(e.target.value)} placeholder="Username" />
      <input className="w-full border rounded-xl p-4 text-lg mt-3" type="password" value={password} onChange={e => setPassword(e.target.value)} placeholder="Password" />
      <button className="bg-blue-900 text-white px-6 py-4 rounded-xl mt-3 min-h-[56px]" onClick={login}>Login</button>
    </div> : <div className="mt-4">{schemes.map(s => <div key={s.slug} className="bg-white rounded-xl p-4 my-3 shadow flex justify-between gap-3 flex-wrap">
      <span><b>{s.name}</b><br />{s.verification_status} · {s.last_verified}</span>
      <button className="bg-green-700 text-white px-5 py-3 rounded-xl min-h-[52px]" onClick={() => verify(s.slug)}>Approve / Verify</button>
    </div>)}</div>}
    {msg && <p className="mt-3" aria-live="polite">{msg}</p>}
  </main>;
}
