'use client';
import { useEffect, useState } from 'react';
const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
type Scheme = any;
function SchemeCard({ s }: { s: Scheme }) {
  const ev = s.eligibility_result;
  const colour = ev?.label === 'potentially_eligible' ? 'bg-green-100' : ev?.label === 'not_eligible' ? 'bg-red-100' : 'bg-yellow-100';
  return <article className="bg-white rounded-2xl p-5 my-4 shadow">
    <h3 className="text-xl font-bold">{s.hindi_name || s.name} <span className="text-sm font-normal">{s.name}</span></h3>
    {ev && <p className={`inline-block px-3 py-1 rounded-full mt-2 ${colour}`}>{ev.label.replaceAll('_', ' ')}</p>}
    {ev && <p className="mt-2">{ev.reasons.join(' ')}</p>}
    <p className="mt-2">{s.description}</p>
    <p className="mt-2"><b>लाभ / Benefits:</b> {s.benefits}</p>
    <p className="mt-2"><b>दस्तावेज़ / Documents:</b> {(s.documents || []).join(', ') || '—'}</p>
    <p className="mt-2"><b>प्रक्रिया / Procedure:</b> {s.procedure}</p>
    <p className="mt-3 flex gap-4 flex-wrap">
      <a className="text-blue-800 font-semibold underline" href={s.application_url} target="_blank" rel="noopener">आधिकारिक आवेदन लिंक / Official application</a>
      <a className="text-blue-800 font-semibold underline" href={s.source_url} target="_blank" rel="noopener">आधिकारिक स्रोत / Official source</a>
    </p>
    <p className="text-sm mt-2">सत्यापन / Verification: {s.verification_status} · {s.last_verified}</p>
  </article>;
}
export default function Home() {
  const [lang, setLang] = useState<'hi' | 'en'>('hi');
  const [q, setQ] = useState(''); const [answer, setAnswer] = useState<any>(null);
  const [schemes, setSchemes] = useState<Scheme[]>([]); const [cat, setCat] = useState('');
  const [doc, setDoc] = useState(''); const [docOut, setDocOut] = useState<any>(null);
  const [loading, setLoading] = useState(false); const [error, setError] = useState('');
  useEffect(() => { fetch(`${API}/api/schemes${cat ? '?category=' + cat : ''}`).then(r => r.json()).then(d => setSchemes(d.schemes)).catch(() => setError('Backend unavailable / सर्वर उपलब्ध नहीं है')); }, [cat]);
  async function ask() {
    if (!q.trim()) return; setLoading(true); setError('');
    try {
      const r = await fetch(`${API}/api/chat`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ message: q }) });
      setAnswer(await r.json());
    } catch { setError('Backend unavailable / सर्वर उपलब्ध नहीं है'); } finally { setLoading(false); }
  }
  function voice() {
    const SR = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SR) { alert('Voice input not supported in this browser / इस ब्राउज़र में आवाज़ इनपुट उपलब्ध नहीं है'); return; }
    const rec = new SR(); rec.lang = lang === 'hi' ? 'hi-IN' : 'en-IN';
    rec.onresult = (e: any) => { setQ(e.results[0][0].transcript); }; rec.start();
  }
  async function explainDoc() {
    const r = await fetch(`${API}/api/documents/explain`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text: doc }) });
    setDocOut(await r.json());
  }
  return <main className="max-w-3xl mx-auto p-4">
    <header className="bg-blue-900 text-white rounded-2xl p-6">
      <h1 className="text-3xl font-bold">सरकारी योजनाओं की जानकारी, अब आसान भाषा में</h1>
      <p className="mt-2 text-lg">अपनी जरूरत बताइए और सरकारी योजनाओं, पात्रता और आवेदन प्रक्रिया की जानकारी पाइए।</p>
      <button className="mt-4 bg-white text-blue-900 px-5 py-3 rounded-xl min-h-[52px]" onClick={() => setLang(lang === 'hi' ? 'en' : 'hi')}>{lang === 'hi' ? 'English' : 'हिंदी'}</button>
      {' '}<a className="underline" href="/admin">Admin</a>
    </header>
    <p className="bg-orange-50 border border-orange-300 rounded-xl p-4 mt-4">यह एक स्वतंत्र सहायता सेवा है, सरकारी वेबसाइट नहीं। / This is an independent assistance service, not an official government platform. Final eligibility is decided by the concerned department.</p>
    {error && <p className="bg-red-100 rounded-xl p-4 mt-4" role="alert">{error}</p>}
    <section className="bg-white rounded-2xl p-5 mt-4 shadow">
      <label className="text-xl font-bold" htmlFor="q">अपना सवाल पूछें</label>
      <textarea id="q" className="w-full border rounded-xl p-4 text-lg mt-2" rows={3} value={q} onChange={e => setQ(e.target.value)}
        placeholder="मेरी उम्र 58 साल है और मैं यूपी में रहता हूँ। मुझे कौन-कौन सी सरकारी योजनाएँ मिल सकती हैं?" />
      <div className="flex gap-3 mt-3 flex-wrap">
        <button className="bg-orange-500 text-white px-6 py-4 rounded-xl text-lg min-h-[56px]" onClick={ask} disabled={loading}>{loading ? '…' : 'अपना सवाल पूछें'}</button>
        <button className="bg-blue-800 text-white px-6 py-4 rounded-xl text-lg min-h-[56px]" onClick={voice} aria-label="Voice input">🎤 बोलकर पूछें</button>
      </div>
      {answer && <div aria-live="polite" className="mt-4">
        <p>{answer.explanation}</p>
        {answer.follow_up_questions?.length > 0 && <p className="font-bold mt-2">{answer.follow_up_questions.join(' ')}</p>}
        {answer.results.map((s: Scheme) => <SchemeCard key={s.slug} s={s} />)}
      </div>}
    </section>
    <section className="mt-6">
      <h2 className="text-2xl font-bold">योजनाएँ देखें / Browse schemes</h2>
      <select aria-label="Category" className="border rounded-xl p-4 text-lg mt-2 w-full" value={cat} onChange={e => setCat(e.target.value)}>
        <option value="">सभी / All</option><option value="pension">Pension</option><option value="agriculture">Agriculture</option>
        <option value="health">Health</option><option value="housing">Housing</option><option value="energy">Energy</option><option value="savings">Savings</option>
      </select>
      {schemes.map(s => <SchemeCard key={s.slug} s={s} />)}
    </section>
    <section className="bg-white rounded-2xl p-5 mt-6 shadow">
      <h2 className="text-2xl font-bold">दस्तावेज़ समझें / Understand a document</h2>
      <textarea className="w-full border rounded-xl p-4 text-lg mt-2" rows={4} value={doc} onChange={e => setDoc(e.target.value)} placeholder="सरकारी नोटिस का टेक्स्ट यहाँ चिपकाएँ…" />
      <button className="bg-orange-500 text-white px-6 py-4 rounded-xl text-lg mt-3 min-h-[56px]" onClick={explainDoc}>समझाएँ / Explain</button>
      {docOut && <div className="mt-3"><p><b>{docOut.kind}</b></p><ul className="list-disc ml-6">{docOut.suggested_actions.map((a: string) => <li key={a}>{a}</li>)}</ul><p className="mt-2">{docOut.disclaimer}</p></div>}
    </section>
  </main>;
}
