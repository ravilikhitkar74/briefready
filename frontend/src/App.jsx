import { useState, useEffect, useRef } from 'react';
import { Routes, Route, Link, useLocation } from 'react-router-dom';
import {
  ShieldCheck,
  Info,
  ArrowRight,
  Trash2,
  Clock,
  Languages,
  Upload,
  FileText,
  X,
  RefreshCw,
} from 'lucide-react';
import { SAMPLE_REQUESTS } from './services/mockData';
import {
  ALLOWED_FILE_EXTENSIONS,
  MAX_FILE_BYTES,
  checkHealth,
  analyzeRequest,
  analyzeFile,
  resolveRequest,
} from './services/api';
import { TRANSLATIONS } from './utils/translations';
import ResultsPanel from './components/ResultsPanel';
import { HowItWorksPage, DisclosurePage, EvalPage } from './pages/InfoPages';

const MAX_CHARS = 5000;
const WAKE_NOTICE_DELAY_MS = 3500;

function formatFileSize(bytes) {
  if (typeof bytes !== 'number' || bytes < 1024) return `${bytes || 0} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function validateSelectedFile(file, lang) {
  const name = file?.name || '';
  const dotIdx = name.lastIndexOf('.');
  const ext = dotIdx >= 0 ? name.slice(dotIdx).toLowerCase() : '';

  if (!ALLOWED_FILE_EXTENSIONS.includes(ext)) {
    return lang === 'hi'
      ? `असमर्थित फ़ाइल प्रकार '${ext || 'unknown'}'। कृपया .pdf, .docx, .txt, या .md फ़ाइल अपलोड करें।`
      : `Unsupported file type '${ext || 'unknown'}'. Upload a .pdf, .docx, .txt, or .md file.`;
  }
  if (file.size === 0) {
    return lang === 'hi'
      ? 'चयनित फ़ाइल खाली है।'
      : 'The selected file is empty.';
  }
  if (file.size > MAX_FILE_BYTES) {
    return lang === 'hi'
      ? 'फ़ाइल 5 MB सीमा से बड़ी है। कृपया छोटी फ़ाइल अपलोड करें।'
      : 'File exceeds the 5 MB upload limit. Please upload a smaller file.';
  }
  return null;
}

export default function App() {
  const location = useLocation();
  const fileInputRef = useRef(null);

  const [lang, setLang] = useState('en');
  const [now, setNow] = useState(new Date());

  const [text, setText] = useState('');
  const [selectedFile, setSelectedFile] = useState(null);
  const [isDragging, setIsDragging] = useState(false);
  const [analyzedText, setAnalyzedText] = useState('');
  const [analysisId, setAnalysisId] = useState(0);

  const [loading, setLoading] = useState(false);
  const [resolving, setResolving] = useState(false);
  const [isWaking, setIsWaking] = useState(false);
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
    let active = true;
    checkHealth().then((res) => {
      if (active) setServerStatus(res.status === 'ok' ? 'ready' : 'offline');
    });
    return () => {
      active = false;
    };
  }, []);

  const liveTime = now.toLocaleTimeString(lang === 'hi' ? 'hi-IN' : 'en-IN', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  });

  const resetFileInput = () => {
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const applySelectedFile = (file) => {
    if (!file) return;
    const validationError = validateSelectedFile(file, lang);
    if (validationError) {
      setError(validationError);
      setSelectedFile(null);
      resetFileInput();
      return;
    }
    setError('');
    setResolveError('');
    setSelectedFile(file);
  };

  const handleRemoveFile = (e) => {
    if (e) e.stopPropagation();
    setSelectedFile(null);
    setError('');
    resetFileInput();
  };

  const handleFileInputChange = (e) => {
    const file = e.target.files?.[0];
    if (file) {
      applySelectedFile(file);
    }
    resetFileInput();
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (!isDragging) setIsDragging(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (!e.currentTarget.contains(e.relatedTarget)) {
      setIsDragging(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
    const file = e.dataTransfer?.files?.[0];
    if (file) {
      applySelectedFile(file);
    }
  };

  const handleClearAll = () => {
    setText('');
    setSelectedFile(null);
    resetFileInput();
    setAnalyzedText('');
    setResult(null);
    setEditableSections([]);
    setAnalysisId((id) => id + 1);
    setError('');
    setResolveError('');
  };

  const handleAnalyze = async () => {
    if (!selectedFile && !text.trim()) return;
    setLoading(true);
    setError('');
    setResolveError('');
    setIsWaking(false);
    setStageStep(1);

    const t1 = setTimeout(() => setStageStep(2), 300);
    const t2 = setTimeout(() => setStageStep(3), 650);
    const wakeTimer = setTimeout(() => setIsWaking(true), WAKE_NOTICE_DELAY_MS);

    try {
      const data = selectedFile
        ? await analyzeFile(selectedFile)
        : await analyzeRequest(text);
      setResult(data);
      setAnalyzedText(data.source_text || (selectedFile ? '' : text));
      setEditableSections(data.brief?.sections || []);
      setAnalysisId((id) => id + 1);
      setServerStatus('ready');
    } catch (err) {
      if (err.status === 0) setServerStatus('offline');
      setError(err.message || 'Could not reach backend.');
    } finally {
      clearTimeout(t1);
      clearTimeout(t2);
      clearTimeout(wakeTimer);
      setLoading(false);
      setIsWaking(false);
      setStageStep(0);
    }
  };

  const handleResolve = async (replyText) => {
    const baseText = result?.source_text || analyzedText || text;
    if (!baseText.trim() || !replyText.trim()) return false;

    setResolving(true);
    setResolveError('');
    setIsWaking(false);
    const wakeTimer = setTimeout(() => setIsWaking(true), WAKE_NOTICE_DELAY_MS);

    try {
      const data = await resolveRequest(baseText, replyText);
      const combined = `${baseText.trim()}\n\nClient Reply:\n${replyText.trim()}`;
      setResult(data);
      setAnalyzedText(data.source_text || combined);
      setEditableSections(data.brief?.sections || []);
      setServerStatus('ready');
      return true;
    } catch (err) {
      if (err.status === 0) setServerStatus('offline');
      setResolveError(err.message || 'Could not re-analyze with client reply.');
      return false;
    } finally {
      clearTimeout(wakeTimer);
      setResolving(false);
      setIsWaking(false);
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

  const statusClasses =
    serverStatus === 'ready'
      ? 'border-confirmed-text/30 bg-confirmed-bg text-confirmed-text'
      : serverStatus === 'checking'
      ? 'border-unclear-text/30 bg-unclear-bg text-unclear-text'
      : 'border-missing-text/30 bg-missing-bg text-missing-text';

  const statusDotClasses =
    serverStatus === 'ready'
      ? 'bg-confirmed-text'
      : serverStatus === 'checking'
      ? 'bg-unclear-text animate-pulse'
      : 'bg-missing-text';

  const statusLabel =
    serverStatus === 'ready'
      ? t.backendReady
      : serverStatus === 'checking'
      ? lang === 'hi'
        ? 'जाँच हो रही है...'
        : 'Checking...'
      : t.backendOffline;

  const wakingMessage =
    lang === 'hi'
      ? 'सर्वर चालू हो रहा है… पहले अनुरोध में 30–60 सेकंड लग सकते हैं।'
      : 'Waking server… the first request on a free tier can take ~30–60 seconds.';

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
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold ${statusClasses}`}
            >
              <span className={`h-2 w-2 rounded-full ${statusDotClasses}`} />
              {statusLabel}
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
                    {selectedFile
                      ? `${formatFileSize(selectedFile.size)} / 5 MB`
                      : `${text.length} / ${MAX_CHARS} ${t.chars}`}
                  </span>
                </div>

                <div className="flex flex-wrap gap-2">
                  {SAMPLE_REQUESTS.map((s) => (
                    <button
                      key={s.id}
                      type="button"
                      onClick={() => {
                        setSelectedFile(null);
                        resetFileInput();
                        setText(s.text);
                        setAnalyzedText('');
                        setResult(null);
                        setEditableSections([]);
                        setAnalysisId((id) => id + 1);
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
                  className={`w-full rounded-xl border border-border bg-bg/60 p-4 text-sm text-heading placeholder:text-body/60 focus:border-accent focus:bg-surface focus:outline-none transition ${
                    selectedFile ? 'opacity-55' : ''
                  }`}
                />

                {/* Drag-and-drop File Upload Zone */}
                <div
                  role="button"
                  tabIndex={0}
                  onClick={() => fileInputRef.current?.click()}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault();
                      fileInputRef.current?.click();
                    }
                  }}
                  onDragOver={handleDragOver}
                  onDragLeave={handleDragLeave}
                  onDrop={handleDrop}
                  className={`rounded-xl border-2 border-dashed px-4 py-3.5 transition cursor-pointer ${
                    isDragging
                      ? 'border-accent bg-callout/70'
                      : selectedFile
                      ? 'border-confirmed-text/40 bg-confirmed-bg/40'
                      : 'border-border bg-bg/50 hover:border-heading/40 hover:bg-bg'
                  }`}
                >
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept={ALLOWED_FILE_EXTENSIONS.join(',')}
                    onChange={handleFileInputChange}
                    className="hidden"
                  />

                  {selectedFile ? (
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <div className="flex items-center gap-2.5 min-w-0">
                        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-confirmed-text/30 bg-confirmed-bg text-confirmed-text">
                          <FileText className="h-4 w-4" />
                        </div>
                        <div className="min-w-0">
                          <p className="truncate text-sm font-semibold text-heading">
                            {selectedFile.name}
                          </p>
                          <p className="text-[11px] text-body">
                            {formatFileSize(selectedFile.size)} ·{' '}
                            {lang === 'hi'
                              ? 'चयनित फ़ाइल का विश्लेषण होगा। पेस्ट किए गए टेक्स्ट के लिए फ़ाइल हटाएँ।'
                              : 'Queued file will be analyzed. Remove it to analyze pasted text instead.'}
                          </p>
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={handleRemoveFile}
                        className="inline-flex items-center gap-1 rounded-lg border border-border bg-surface px-2.5 py-1 text-xs font-semibold text-heading hover:text-missing-text cursor-pointer"
                        aria-label={lang === 'hi' ? 'फ़ाइल हटाएँ' : 'Remove file'}
                      >
                        <X className="h-3.5 w-3.5" />
                        {lang === 'hi' ? 'हटाएँ' : 'Remove'}
                      </button>
                    </div>
                  ) : (
                    <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                      <div className="flex items-center gap-2.5 text-heading">
                        <Upload className="h-4 w-4 shrink-0 text-body" />
                        <span className="font-semibold">
                          {lang === 'hi'
                            ? 'दस्तावेज़ या चैट फ़ाइल अपलोड करें (ड्रैग और ड्रॉप करें)'
                            : 'Or drag & drop a brief or WhatsApp chat export'}
                        </span>
                      </div>
                      <span className="rounded-md border border-border bg-surface px-2 py-0.5 text-[11px] font-medium text-body">
                        {lang === 'hi'
                          ? '.pdf, .docx, .txt, .md · अधिकतम 5 MB'
                          : '.pdf, .docx, .txt, .md · max 5 MB'}
                      </span>
                    </div>
                  )}
                </div>

                <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
                  <button
                    type="button"
                    onClick={handleAnalyze}
                    disabled={loading || (!selectedFile && !text.trim())}
                    className="inline-flex items-center gap-2 rounded-xl bg-accent px-6 py-2.5 text-sm font-bold text-heading hover:brightness-95 disabled:opacity-45 transition cursor-pointer"
                  >
                    {loading
                      ? t.analysingBtn
                      : selectedFile
                      ? lang === 'hi'
                        ? 'फ़ाइल का विश्लेषण करें'
                        : 'Analyse File'
                      : t.analyseBtn}
                    {!loading && <ArrowRight className="h-4 w-4" />}
                  </button>

                  {(text || selectedFile || result) && (
                    <button
                      type="button"
                      onClick={handleClearAll}
                      className="inline-flex items-center gap-1.5 rounded-xl border border-border px-3 py-2 text-xs font-semibold text-body hover:text-missing-text cursor-pointer"
                    >
                      <Trash2 className="h-3.5 w-3.5" /> {t.clearBtn}
                    </button>
                  )}
                </div>

                {loading && (
                  <div className="space-y-2 pt-2">
                    <div className="grid grid-cols-3 gap-2">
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
                    {isWaking && (
                      <div className="flex items-center gap-2 rounded-xl border border-unclear-text/30 bg-unclear-bg px-3.5 py-2 text-xs text-unclear-text">
                        <RefreshCw className="h-3.5 w-3.5 shrink-0 animate-spin" />
                        <span>{wakingMessage}</span>
                      </div>
                    )}
                  </div>
                )}

                {error && (
                  <p className="rounded-xl border border-missing-text/30 bg-missing-bg p-3 text-xs font-medium text-missing-text">
                    {error}
                  </p>
                )}
              </section>

              {resolving && isWaking && (
                <div className="no-print flex items-center gap-2 rounded-xl border border-unclear-text/30 bg-unclear-bg px-4 py-2.5 text-xs text-unclear-text">
                  <RefreshCw className="h-3.5 w-3.5 shrink-0 animate-spin" />
                  <span>{wakingMessage}</span>
                </div>
              )}

              {result && (
                <ResultsPanel
                  key={analysisId}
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