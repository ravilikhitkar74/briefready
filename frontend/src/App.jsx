import { useState, useEffect } from 'react';
import { Routes, Route, Link, useLocation } from 'react-router-dom';
import { ShieldCheck, Info, ArrowRight, Trash2, Clock, Languages } from 'lucide-react';
import { SAMPLE_REQUESTS } from './services/mockData';
import { checkHealth, analyzeRequest, resolveRequest } from './services/api';
import { TRANSLATIONS } from './utils/translations';
import ResultsPanel from './components/ResultsPanel';
import { HowItWorksPage, DisclosurePage, EvalPage } from './pages/InfoPages';

const MAX_CHARS = 5000;

export default function App() {
  const location = useLocation();
  const [lang, setLang] = useState('en');
  const [now, setNow] = useState(new Date());

  const [text, setText] = useState('');
  const [analyzedText, setAnalyzedText] = useState('');
  const [loading, setLoading] = useState(false);
  const [resolving, setResolving] = useState(false);
  const [stageStep, setStageStep] = useState(0);
  const [error, setError] = useState('');
  const [resolveError, setResolveError] = useState('');
  const [serverStatus, setServerStatus] = useState('checking');
  const [result, setResult] = useState(null);
  const [editableSections, setEditableSections] = useState([]);

  const t = TRANSLATIONS[lang];

  useEffect(() => {
    const timer = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    checkHealth().then((res) => setServerStatus(res.status === 'ok' ? 'ready' : 'offline'));
  }, []);

  const liveTime = now.toLocaleTimeString(lang === 'hi' ? 'hi-IN' : 'en-IN', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  });

  const handleAnalyze = async () => {
    if (!text.trim()) return;
    setLoading(true);
    setError('');
    setResolveError('');
    setStageStep(1);
    try {
      const t1 = setTimeout(() => setStageStep(2), 300);
      const t2 = setTimeout(() => setStageStep(3), 650);
      const data = await analyzeRequest(text);
      clearTimeout(t1);
      clearTimeout(t2);
      setResult(data);
      setAnalyzedText(text);
      setEditableSections(data.brief?.sections || []);
      setServerStatus('ready');
    } catch (err) {
      setError(err.message || 'Could not reach backend.');
    } finally {
      setLoading(false);
      setStageStep(0);
    }
  };

  const handleResolve = async (replyText) => {
    if (!text.trim() || !replyText.trim()) return;
    setResolving(true);
    setResolveError('');
    try {
      const data = await resolveRequest(text, replyText);
      const combined = `${text.trim()}\n\nClient Reply:\n${replyText.trim()}`;
      setResult(data);
      setAnalyzedText(combined);
      setEditableSections(data.brief?.sections || []);
      setServerStatus('ready');
    } catch (err) {
      setResolveError(err.message || 'Could not re-analyze with client reply.');
    } finally {
      setResolving(false);
    }
  };

  const handleSectionEdit = (index, newContent) => {
    setEditableSections((prev) =>
      prev.map((sec, idx) =>
        idx === index
          ? {
              ...sec,
              content: newContent,
              status:
                newContent.trim() && newContent.trim() !== 'To be confirmed'
                  ? 'confirmed'
                  : 'to_be_confirmed',
            }
          : sec
      )
    );
  };

  const navLinks = [
    { to: '/', label: t.navWorkspace },
    { to: '/how-it-works', label: t.navHow },
    { to: '/eval', label: t.navEval },
    { to: '/disclosure', label: t.navDisclosure },
  ];

  return (
    <div className="min-h-screen bg-bg text-body pb-20">
      <header className="no-print sticky top-0 z-30 border-b border-border bg-surface/95 backdrop-blur-sm">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-6 py-3.5">
          <Link to="/" className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-accent text-heading">
              <ShieldCheck className="h-5 w-5 stroke-[2.2]" />
            </div>
            <div>
              <span className="font-heading text-xl tracking-tight text-heading block leading-none">
                BriefReady
              </span>
              <span className="text-[11px] font-medium text-body">{t.tagline}</span>
            </div>
          </Link>

          <nav className="flex items-center gap-1 rounded-full border border-border bg-bg p-1">
            {navLinks.map((link) => (
              <Link
                key={link.to}
                to={link.to}
                className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
                  location.pathname === link.to
                    ? 'bg-callout text-heading'
                    : 'text-body hover:text-heading'
                }`}
              >
                {link.label}
              </Link>
            ))}
          </nav>

          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-bg px-3 py-1 text-xs font-semibold text-heading tabular-nums">
              <Clock className="h-3.5 w-3.5 text-heading" />
              {liveTime}
            </span>

            <button
              type="button"
              onClick={() => setLang((l) => (l === 'en' ? 'hi' : 'en'))}
              className="inline-flex items-center gap-1.5 rounded-full border border-border bg-callout px-3 py-1 text-xs font-bold text-heading hover:brightness-95 transition cursor-pointer"
              title="Switch Language"
            >
              <Languages className="h-3.5 w-3.5" />
              {lang === 'en' ? 'हिंदी' : 'English'}
            </button>

            {result && (
              <span
                className={`rounded-full border px-3 py-1 text-xs font-semibold ${
                  result.mode === 'ai'
                    ? 'border-confirmed-text/30 bg-confirmed-bg text-confirmed-text'
                    : 'border-unclear-text/30 bg-unclear-bg text-unclear-text'
                }`}
              >
                {result.mode === 'ai' ? t.modeAi : t.modeBasic}
              </span>
            )}

            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold ${
                serverStatus === 'ready'
                  ? 'border-confirmed-text/30 bg-confirmed-bg text-confirmed-text'
                  : 'border-missing-text/30 bg-missing-bg text-missing-text'
              }`}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  serverStatus === 'ready' ? 'bg-confirmed-text' : 'bg-missing-text'
                }`}
              />
              {serverStatus === 'ready' ? t.backendReady : t.backendOffline}
            </span>
          </div>
        </div>
      </header>

      <Routes>
        <Route
          path="/"
          element={
            <main className="mx-auto max-w-6xl px-6 pt-10 space-y-6">
              <div className="no-print text-center max-w-2xl mx-auto space-y-2.5 pb-2">
                <span className="inline-block rounded-full border border-border bg-callout px-3.5 py-1 text-xs font-semibold text-heading">
                  {t.heroBadge}
                </span>
                <h1 className="text-3xl sm:text-4xl leading-tight">{t.heroTitle}</h1>
                <p className="text-sm text-body">{t.heroSub}</p>
              </div>

              <div className="no-print flex items-start gap-2.5 rounded-xl border border-border bg-callout/60 px-4 py-3 text-xs text-heading">
                <Info className="h-4 w-4 shrink-0 mt-0.5 text-heading" />
                <p>
                  <strong>{t.privacyTitle}</strong> {t.privacyBody}
                </p>
              </div>

              <section className="no-print rounded-2xl border border-border bg-surface p-6 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="text-lg">{t.step1}</h2>
                  <span className="text-xs font-medium text-body">
                    {text.length} / {MAX_CHARS} {t.chars}
                  </span>
                </div>

                <div className="flex flex-wrap gap-2">
                  {SAMPLE_REQUESTS.map((s) => (
                    <button
                      key={s.id}
                      type="button"
                      onClick={() => {
                        setText(s.text);
                        setAnalyzedText('');
                        setResult(null);
                        setEditableSections([]);
                        setError('');
                        setResolveError('');
                      }}
                      className="inline-flex items-center gap-2 rounded-xl border border-border bg-bg px-3 py-1.5 text-xs font-medium text-heading hover:bg-callout transition cursor-pointer"
                    >
                      <span>{lang === 'hi' ? s.titleHi : s.title}</span>
                      <span className="rounded-md bg-surface border border-border px-1.5 py-0.5 text-[10px] font-semibold text-body">
                        {lang === 'hi' ? s.badgeHi : s.badge}
                      </span>
                    </button>
                  ))}
                </div>

                <textarea
                  value={text}
                  onChange={(e) => setText(e.target.value.slice(0, MAX_CHARS))}
                  rows={4}
                  placeholder={t.placeholder}
                  className="w-full rounded-xl border border-border bg-bg/60 p-4 text-sm text-heading placeholder:text-body/60 focus:border-accent focus:bg-surface focus:outline-none"
                />

                <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
                  <button
                    type="button"
                    onClick={handleAnalyze}
                    disabled={loading || !text.trim()}
                    className="inline-flex items-center gap-2 rounded-xl bg-accent px-6 py-2.5 text-sm font-bold text-heading hover:brightness-95 disabled:opacity-45 transition cursor-pointer"
                  >
                    {loading ? t.analysingBtn : t.analyseBtn}
                    {!loading && <ArrowRight className="h-4 w-4" />}
                  </button>

                  {text && (
                    <button
                      type="button"
                      onClick={() => {
                        setText('');
                        setAnalyzedText('');
                        setResult(null);
                        setEditableSections([]);
                        setError('');
                        setResolveError('');
                      }}
                      className="inline-flex items-center gap-1.5 rounded-xl border border-border px-3 py-2 text-xs font-semibold text-body hover:text-missing-text cursor-pointer"
                    >
                      <Trash2 className="h-3.5 w-3.5" /> {t.clearBtn}
                    </button>
                  )}
                </div>

                {loading && (
                  <div className="grid grid-cols-3 gap-2 pt-2">
                    {[
                      { step: 1, label: t.s1 },
                      { step: 2, label: t.s2 },
                      { step: 3, label: t.s3 },
                    ].map((s) => (
                      <div
                        key={s.step}
                        className={`rounded-lg border px-3 py-2 text-xs font-semibold ${
                          stageStep >= s.step
                            ? 'border-accent bg-callout text-heading'
                            : 'border-border bg-bg text-body'
                        }`}
                      >
                        {s.label}
                      </div>
                    ))}
                  </div>
                )}

                {error && (
                  <p className="rounded-xl border border-missing-text/30 bg-missing-bg p-3 text-xs font-medium text-missing-text">
                    {error}
                  </p>
                )}
              </section>

              {result && (
                <ResultsPanel
                  text={analyzedText || text}
                  result={result}
                  editableSections={editableSections}
                  onEditSection={handleSectionEdit}
                  onResolve={handleResolve}
                  resolving={resolving}
                  resolveError={resolveError}
                  lang={lang}
                />
              )}
            </main>
          }
        />
        <Route path="/how-it-works" element={<HowItWorksPage lang={lang} />} />
        <Route path="/eval" element={<EvalPage lang={lang} />} />
        <Route path="/disclosure" element={<DisclosurePage lang={lang} />} />
      </Routes>
    </div>
  );
}