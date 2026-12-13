import { useState } from 'react';
import {
  CheckCircle2,
  AlertTriangle,
  HelpCircle,
  Copy,
  Check,
  Download,
  Printer,
  ListChecks,
  ShieldCheck,
  AlertOctagon,
  MessageSquarePlus,
  RefreshCw,
} from 'lucide-react';
import { buildHighlightSegments } from '../utils/highlightSegments';
import { TRANSLATIONS, trBackend } from '../utils/translations';

export default function ResultsPanel({
  text,
  result,
  editableSections,
  onEditSection,
  onResolve,
  resolving = false,
  resolveError = '',
  lang = 'en',
}) {
  const [selectedIdx, setSelectedIdx] = useState(null);
  const [activeFilter, setActiveFilter] = useState('all');
  const [checkedTasks, setCheckedTasks] = useState({});
  const [copiedKey, setCopiedKey] = useState('');
  const [replyText, setReplyText] = useState('');

  const t = TRANSLATIONS[lang];

  const handleCopy = async (content, key) => {
    try {
      await navigator.clipboard.writeText(content);
    } catch {
      const el = document.createElement('textarea');
      el.value = content;
      document.body.appendChild(el);
      el.select();
      document.execCommand('copy');
      document.body.removeChild(el);
    }
    setCopiedKey(key);
    setTimeout(() => setCopiedKey(''), 1800);
  };

  const confirmed = result.items.filter((i) => i.label === 'confirmed');
  const unclear = result.items.filter((i) => i.label === 'unclear');
  const missing = result.items.filter((i) => i.label === 'missing');
  const verifiedQuotes = result.items.filter((i) => i.quote !== null).length;
  const contradictions = result.contradictions || [];
  const trustStats = result.trust_stats || {
    proposed: result.items.length,
    verified: result.items.length,
    dropped: 0,
  };
  const resolvedCategories = result.resolved_categories || [];

  const filtered = result.items
    .map((item, idx) => ({ ...item, idx }))
    .filter((i) => activeFilter === 'all' || i.label === activeFilter);

  const checklist = confirmed.filter((i) =>
    ['deliverable', 'scope', 'feature'].includes(i.category.toLowerCase())
  );

  const settled = editableSections.filter((s) => s.status === 'confirmed').length;
  const totalSec = editableSections.length || 7;
  const clarityPct = Math.round((settled / totalSec) * 100);
  const segments = buildHighlightSegments(text, result.items);

  const displaySectionContent = (sec) =>
    sec.content === 'To be confirmed' ? t.tbc : sec.content;

  const formatRuleLabel = (rule) => {
    if (!rule) return lang === 'hi' ? 'नियम आधारित' : 'Rule-based';
    return rule.replace(/_/g, ' ');
  };

  const buildMarkdown = () => {
    const lines = [`# ${t.editableBrief} (BriefReady)`, ''];
    editableSections.forEach((s) =>
      lines.push(`- **${trBackend(s.title, lang)}:** ${displaySectionContent(s)}`)
    );
    if (contradictions.length) {
      lines.push('', '## Contradictions & Scope Risks');
      contradictions.forEach((c) =>
        lines.push(`- **[${c.severity.toUpperCase()}]** "${c.quote_a}" vs "${c.quote_b}" — ${c.explanation}`)
      );
    }
    if (unclear.length) {
      lines.push('', `## ${t.unclearHeading}`);
      unclear.forEach((u) => lines.push(`- "${u.quote}" — ${trBackend(u.reason, lang)}`));
    }
    if (checklist.length) {
      lines.push('', `## ${t.deliverablesHeading}`);
      checklist.forEach((c) => lines.push(`- [ ] ${c.quote || trBackend(c.reason, lang)}`));
    }
    return lines.join('\n');
  };

  const exportMd = () => {
    const url = URL.createObjectURL(new Blob([buildMarkdown()], { type: 'text/markdown' }));
    const a = document.createElement('a');
    a.href = url;
    a.download = 'briefready-draft.md';
    a.click();
    URL.revokeObjectURL(url);
  };

  const clientMsg = () => {
    const qs = (result.questions || [])
      .map((q, i) => `${i + 1}. [${trBackend(q.priority, lang).toUpperCase()}] ${trBackend(q.question, lang)}`)
      .join('\n');
    return lang === 'hi'
      ? `नमस्ते! प्रोजेक्ट का दायरा और समय-सीमा तय करने से पहले, कृपया नीचे दिए गए बिंदुओं को स्पष्ट करें:\n\n${qs}\n\nइनकी पुष्टि होते ही मैं अंतिम प्रोजेक्ट ब्रीफ भेज दूँगा!`
      : `Hi! Before we lock in the scope and timeline, could you clarify:\n\n${qs}\n\nOnce confirmed, I'll send the final brief!`;
  };

  const badges = {
    confirmed: { cls: 'border-confirmed-text/30 bg-confirmed-bg text-confirmed-text', icon: <CheckCircle2 className="h-3.5 w-3.5" />, text: t.confirmed },
    unclear: { cls: 'border-unclear-text/30 bg-unclear-bg text-unclear-text', icon: <AlertTriangle className="h-3.5 w-3.5" />, text: t.unclear },
    missing: { cls: 'border-missing-text/30 bg-missing-bg text-missing-text', icon: <HelpCircle className="h-3.5 w-3.5" />, text: t.missing },
  };

  const filterLabels = { all: t.all, confirmed: t.confirmed, unclear: t.unclear, missing: t.missing };

  const handleResolveSubmit = () => {
    if (!replyText.trim() || !onResolve) return;
    onResolve(replyText);
  };

  return (
    <div className="space-y-6">
      {result.notice && (
        <div className="no-print flex items-center gap-2 rounded-xl border border-unclear-text/30 bg-unclear-bg px-4 py-2.5 text-xs text-unclear-text">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span><strong>{t.modeNotice}</strong> {trBackend(result.notice, lang)}</span>
        </div>
      )}

      {/* Trust Panel */}
      <section className="no-print flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-border bg-surface px-5 py-3.5">
        <div className="flex items-center gap-2 text-xs font-bold text-heading">
          <ShieldCheck className="h-4 w-4 text-confirmed-text" />
          <span>{lang === 'hi' ? 'ट्रस्ट पैनल (उद्धरण सत्यापन)' : 'Trust Panel — Quote Verification'}</span>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs font-semibold">
          <span className="rounded-lg border border-border bg-bg px-2.5 py-1 text-heading">
            {lang === 'hi' ? 'प्रस्तावित:' : 'Proposed:'} {trustStats.proposed}
          </span>
          <span className="rounded-lg border border-confirmed-text/30 bg-confirmed-bg px-2.5 py-1 text-confirmed-text">
            {lang === 'hi' ? 'सत्यापित:' : 'Verified:'} {trustStats.verified}
          </span>
          <span className="rounded-lg border border-missing-text/30 bg-missing-bg px-2.5 py-1 text-missing-text">
            {lang === 'hi' ? 'हटाए गए:' : 'Dropped:'} {trustStats.dropped}
          </span>
        </div>
      </section>

      {/* Contradictions & Scope-Risk Banner */}
      {contradictions.length > 0 && (
        <section className="no-print rounded-2xl border border-missing-text/35 bg-missing-bg p-5 space-y-3">
          <div className="flex items-center gap-2 text-missing-text">
            <AlertOctagon className="h-5 w-5 shrink-0" />
            <h3 className="text-base font-bold">
              {lang === 'hi'
                ? `विरोधाभास और स्कोप जोखिम (${contradictions.length})`
                : `Contradictions & Scope Risks (${contradictions.length})`}
            </h3>
          </div>
          <div className="space-y-2.5">
            {contradictions.map((c, idx) => (
              <div
                key={idx}
                className="rounded-xl border border-missing-text/25 bg-surface p-3.5 text-xs space-y-1.5"
              >
                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded-md border border-missing-text/30 bg-missing-bg px-2 py-0.5 text-[10px] font-bold uppercase text-missing-text">
                    {c.severity}
                  </span>
                  <span className="font-semibold uppercase text-body">
                    {c.type.replace(/_/g, ' ')}
                  </span>
                </div>
                <p className="text-sm font-semibold text-heading">
                  &ldquo;{c.quote_a}&rdquo; <span className="text-missing-text font-normal">vs</span> &ldquo;{c.quote_b}&rdquo;
                </p>
                <p className="text-body">{c.explanation}</p>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Summary Strip */}
      <section className="no-print grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-2xl border border-confirmed-text/25 bg-confirmed-bg p-4">
          <p className="text-xs font-semibold text-confirmed-text">{t.verifiedQuotes}</p>
          <p className="mt-1 font-heading text-3xl text-confirmed-text">{verifiedQuotes}</p>
        </div>
        <div className="rounded-2xl border border-unclear-text/25 bg-unclear-bg p-4">
          <p className="text-xs font-semibold text-unclear-text">{t.unclearTerms}</p>
          <p className="mt-1 font-heading text-3xl text-unclear-text">{unclear.length}</p>
        </div>
        <div className="rounded-2xl border border-missing-text/25 bg-missing-bg p-4">
          <p className="text-xs font-semibold text-missing-text">{t.missingDecisions}</p>
          <p className="mt-1 font-heading text-3xl text-missing-text">{missing.length}</p>
        </div>
        <div className="rounded-2xl border border-border bg-surface p-4">
          <p className="text-xs font-semibold text-heading">{t.claritySnapshot}</p>
          <p className="mt-1 font-heading text-2xl text-heading">{settled} / {totalSec} {t.settledOf}</p>
          <div className="mt-2 h-2 w-full rounded-full bg-callout overflow-hidden">
            <div className="h-full rounded-full bg-accent transition-all duration-500" style={{ width: `${clarityPct}%` }} />
          </div>
        </div>
      </section>

      {/* Side-by-Side Review */}
      <section className="no-print grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-2xl border border-border bg-surface p-5 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-lg">{t.originalWording}</h3>
            <div className="flex gap-1.5 text-[11px] font-semibold">
              <span className="rounded-md border border-confirmed-text/30 bg-confirmed-bg px-2 py-0.5 text-confirmed-text">{t.confirmed}</span>
              <span className="rounded-md border border-unclear-text/30 bg-unclear-bg px-2 py-0.5 text-unclear-text">{t.unclear}</span>
            </div>
          </div>
          <div className="rounded-xl border border-border bg-bg p-4 text-sm leading-8 whitespace-pre-wrap text-heading">
            {segments.map((seg, i) => {
              if (!seg.label) return <span key={i}>{seg.text}</span>;
              const cls = seg.label === 'confirmed'
                ? 'bg-confirmed-bg text-confirmed-text border-b-2 border-confirmed-text rounded-sm px-1 py-0.5 font-medium'
                : 'bg-unclear-bg text-unclear-text border-b-2 border-unclear-text rounded-sm px-1 py-0.5 font-medium';
              return <mark key={i} className={cls}>{seg.text}</mark>;
            })}
          </div>
        </div>

        <div className="rounded-2xl border border-border bg-surface p-5 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-lg">{t.reviewItems}</h3>
            <div className="flex gap-1">
              {['all', 'confirmed', 'unclear', 'missing'].map((tab) => (
                <button
                  key={tab}
                  type="button"
                  onClick={() => setActiveFilter(tab)}
                  className={`rounded-lg px-2.5 py-1 text-[11px] font-semibold cursor-pointer ${
                    activeFilter === tab ? 'bg-callout text-heading border border-border' : 'text-body hover:bg-bg'
                  }`}
                >
                  {filterLabels[tab]}
                </button>
              ))}
            </div>
          </div>

          <div className="max-h-80 overflow-y-auto space-y-2.5 pr-1">
            {filtered.map((item) => {
              const open = selectedIdx === item.idx;
              const b = badges[item.label];
              const catText = trBackend(item.category, lang).replace(/_/g, ' ');
              return (
                <button
                  key={item.idx}
                  type="button"
                  onClick={() => setSelectedIdx(open ? null : item.idx)}
                  className={`w-full text-left rounded-xl border p-3.5 transition cursor-pointer ${
                    open ? 'border-heading bg-bg' : 'border-border bg-surface hover:bg-bg/70'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${b.cls}`}>
                      {b.icon} {b.text}
                    </span>
                    <span className="text-[11px] uppercase font-semibold text-body">{catText}</span>
                  </div>
                  <p className="mt-1.5 text-sm font-semibold text-heading">
                    {item.quote ? `"${item.quote}"` : `${t.missingPrefix} ${catText}`}
                  </p>
                  {open && (
                    <div className="mt-3 rounded-lg border border-border bg-surface p-3 text-xs space-y-1.5 text-body">
                      <p><strong className="text-heading">{t.triggerPhrase}</strong> {item.quote ? `"${item.quote}"` : t.noneAbsent}</p>
                      <p><strong className="text-heading">{t.categoryLabel}</strong> <span className="rounded bg-callout px-1.5 py-0.5 text-heading font-medium">{catText}</span></p>
                      <p>
                        <strong className="text-heading">{lang === 'hi' ? 'क्यों फ्लैग किया गया:' : 'Why flagged (rule):'}</strong>{' '}
                        <span className="rounded border border-border bg-bg px-1.5 py-0.5 font-mono text-[11px] text-heading">
                          {formatRuleLabel(item.rule)}
                        </span>
                      </p>
                      <p><strong className="text-heading">{t.reasonLabel}</strong> {trBackend(item.reason, lang)}</p>
                    </div>
                  )}
                </button>
              );
            })}
          </div>
        </div>
      </section>

      {/* Editable Brief + Questions, Reply-to-Resolve & Checklist */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-2xl border border-border bg-surface p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-lg">{t.editableBrief}</h3>
            <div className="no-print flex gap-1.5">
              <button type="button" onClick={() => handleCopy(buildMarkdown(), 'brief')} className="inline-flex items-center gap-1 rounded-lg border border-border bg-bg px-2.5 py-1.5 text-xs font-semibold text-heading hover:bg-callout cursor-pointer">
                {copiedKey === 'brief' ? <Check className="h-3.5 w-3.5 text-confirmed-text" /> : <Copy className="h-3.5 w-3.5" />}
                {copiedKey === 'brief' ? t.copied : t.copyAll}
              </button>
              <button type="button" onClick={exportMd} className="inline-flex items-center gap-1 rounded-lg border border-border bg-bg px-2.5 py-1.5 text-xs font-semibold text-heading hover:bg-callout cursor-pointer">
                <Download className="h-3.5 w-3.5" /> .md
              </button>
              <button type="button" onClick={() => window.print()} className="inline-flex items-center gap-1 rounded-lg border border-border bg-bg px-2.5 py-1.5 text-xs font-semibold text-heading hover:bg-callout cursor-pointer">
                <Printer className="h-3.5 w-3.5" /> {t.printBtn}
              </button>
            </div>
          </div>

          <div className="space-y-3">
            {editableSections.map((sec, idx) => (
              <div key={sec.title}>
                <div className="flex items-center justify-between mb-1">
                  <label className="text-[11px] font-bold uppercase tracking-wider text-heading">
                    {trBackend(sec.title, lang)}
                  </label>
                  <button type="button" onClick={() => handleCopy(`${trBackend(sec.title, lang)}: ${displaySectionContent(sec)}`, `s-${idx}`)} className="no-print text-body hover:text-heading cursor-pointer">
                    {copiedKey === `s-${idx}` ? <Check className="h-3.5 w-3.5 text-confirmed-text" /> : <Copy className="h-3.5 w-3.5" />}
                  </button>
                </div>
                <input
                  type="text"
                  value={displaySectionContent(sec)}
                  onChange={(e) => onEditSection(idx, e.target.value)}
                  className={`w-full rounded-xl border px-3.5 py-2 text-sm focus:border-accent focus:outline-none ${
                    sec.status === 'to_be_confirmed'
                      ? 'border-unclear-text/30 bg-unclear-bg text-unclear-text italic'
                      : 'border-border bg-bg/50 text-heading'
                  }`}
                />
              </div>
            ))}
          </div>

          {unclear.length > 0 && (
            <div className="rounded-xl border border-unclear-text/25 bg-unclear-bg p-3.5 space-y-2">
              <p className="text-xs font-bold uppercase text-unclear-text">{t.unclearHeading}</p>
              <ul className="space-y-1 text-xs text-heading">
                {unclear.map((u, i) => <li key={i}><strong>&ldquo;{u.quote}&rdquo;</strong> — {trBackend(u.reason, lang)}</li>)}
              </ul>
            </div>
          )}
        </div>

        <div className="no-print space-y-6">
          <div className="rounded-2xl border border-border bg-surface p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-lg">{t.questionsHeading}</h3>
              <button type="button" onClick={() => handleCopy(clientMsg(), 'msg')} className="inline-flex items-center gap-1.5 rounded-lg bg-accent px-3 py-1.5 text-xs font-bold text-heading hover:brightness-95 cursor-pointer">
                {copiedKey === 'msg' ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
                {copiedKey === 'msg' ? t.copied : t.copyReady}
              </button>
            </div>

            {result.questions.length === 0 ? (
              <p className="text-sm font-medium text-confirmed-text">{t.allSettled}</p>
            ) : (
              <ul className="space-y-2">
                {result.questions.map((q, idx) => (
                  <li key={idx} className="flex items-start justify-between gap-3 rounded-xl border border-border bg-bg/60 p-3 text-sm text-heading">
                    <div>
                      <span className={`mr-2 inline-block rounded-md border px-1.5 py-0.5 text-[10px] font-bold uppercase ${
                        q.priority === 'high' ? 'border-missing-text/30 bg-missing-bg text-missing-text'
                        : q.priority === 'medium' ? 'border-unclear-text/30 bg-unclear-bg text-unclear-text'
                        : 'border-border bg-callout text-heading'
                      }`}>
                        {trBackend(q.priority, lang)}
                      </span>
                      <span>{trBackend(q.question, lang)}</span>
                    </div>
                    <button type="button" onClick={() => handleCopy(trBackend(q.question, lang), `q-${idx}`)} className="text-body hover:text-heading shrink-0 cursor-pointer">
                      {copiedKey === `q-${idx}` ? <Check className="h-4 w-4 text-confirmed-text" /> : <Copy className="h-4 w-4" />}
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>

          {/* Reply-to-Resolve Box */}
          <div className="rounded-2xl border border-border bg-surface p-5 space-y-3">
            <h3 className="text-base font-bold text-heading flex items-center gap-2">
              <MessageSquarePlus className="h-4 w-4 text-heading" />
              {lang === 'hi' ? 'क्लाइंट के उत्तर से स्पष्ट करें' : 'Reply-to-Resolve'}
            </h3>
            <p className="text-xs text-body">
              {lang === 'hi'
                ? 'क्लाइंट का जवाब यहाँ पेस्ट करें और ब्रीफ को तुरंत अपडेट करने के लिए फिर से विश्लेषण करें।'
                : 'Paste the client’s reply to your questions and re-analyze to automatically resolve missing gaps.'}
            </p>
            <textarea
              value={replyText}
              onChange={(e) => setReplyText(e.target.value)}
              rows={3}
              placeholder={
                lang === 'hi'
                  ? 'उदाहरण: हमारी टीम लोगो और टेक्स्ट देगी। अंतिम साइन-ऑफ Lighthouse 90+ है।'
                  : 'e.g., Our team will provide the logo and final copy. Sign-off is Lighthouse 90+.'
              }
              className="w-full rounded-xl border border-border bg-bg/60 p-3 text-sm text-heading placeholder:text-body/60 focus:border-accent focus:bg-surface focus:outline-none"
            />
            <button
              type="button"
              onClick={handleResolveSubmit}
              disabled={resolving || !replyText.trim()}
              className="inline-flex items-center gap-2 rounded-xl bg-accent px-4 py-2 text-xs font-bold text-heading hover:brightness-95 disabled:opacity-45 transition cursor-pointer"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${resolving ? 'animate-spin' : ''}`} />
              {resolving
                ? (lang === 'hi' ? 'पुनः विश्लेषण हो रहा है...' : 'Re-analyzing...')
                : (lang === 'hi' ? 'उत्तर के साथ पुनः विश्लेषण करें' : 'Re-analyze with Client Reply')}
            </button>

            {resolveError && (
              <p className="rounded-xl border border-missing-text/30 bg-missing-bg p-2.5 text-xs font-medium text-missing-text">
                {resolveError}
              </p>
            )}

            {resolvedCategories.length > 0 && (
              <div className="rounded-xl border border-confirmed-text/30 bg-confirmed-bg p-3 text-xs text-confirmed-text">
                <strong>{lang === 'hi' ? 'स्पष्ट किए गए विषय:' : 'Resolved gaps:'}</strong>{' '}
                {resolvedCategories.map((c) => c.replace(/_/g, ' ')).join(', ')}
              </div>
            )}
          </div>

          <div className="rounded-2xl border border-border bg-surface p-5 space-y-3">
            <h3 className="text-lg flex items-center gap-2"><ListChecks className="h-4 w-4 text-heading" /> {t.deliverablesHeading}</h3>
            {checklist.length === 0 ? (
              <p className="text-xs text-body">{t.noDeliverables}</p>
            ) : (
              <div className="space-y-2">
                {checklist.map((item, idx) => (
                  <label key={idx} className="flex items-center gap-3 rounded-xl border border-border bg-bg/60 p-3 text-sm text-heading cursor-pointer hover:bg-callout/40">
                    <input type="checkbox" checked={!!checkedTasks[idx]} onChange={() => setCheckedTasks((p) => ({ ...p, [idx]: !p[idx] }))} className="h-4 w-4 accent-heading" />
                    <span className={checkedTasks[idx] ? 'line-through opacity-50' : 'font-medium'}>{item.quote || trBackend(item.reason, lang)}</span>
                    <span className="ml-auto text-[11px] uppercase text-body">{trBackend(item.category, lang)}</span>
                  </label>
                ))}
              </div>
            )}
          </div>
        </div>
      </section>
    </div>
  );
}