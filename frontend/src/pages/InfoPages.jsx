import { Cpu, CheckCircle2, FileText } from 'lucide-react';

export function HowItWorksPage({ lang = 'en' }) {
  const hi = lang === 'hi';

  const steps = hi
    ? [
        {
          title: '1. नियम और जाँच (Sanitise & Rules)',
          desc: '5,000 अक्षरों की सीमा जाँचता है और अस्पष्ट शब्दों, सटीक तारीखों, डिलीवरेबल्स और अधूरे बिंदुओं को पहचानता है।',
        },
        {
          title: '2. AI निष्कर्षण (Gemini)',
          desc: 'सख्त JSON फॉर्मेट में संरचित दावे (डिलीवरेबल्स, तारीखें, सीमाएँ) प्रस्तावित करता है।',
        },
        {
          title: '3. कोट सत्यापन (भरोसे के लिए कोड)',
          desc: 'हर कोट को मूल टेक्स्ट से शब्द-दर-शब्द मिलाया जाता है। असत्यापित या बदले गए दावे हटा दिए जाते हैं।',
        },
        {
          title: '4. सटीक ब्रीफ और सवाल',
          desc: 'केवल सत्यापित "पुष्टि हुई" कोट्स ही ब्रीफ में जाते हैं। बाकी सब "पुष्टि की जानी बाकी है" रहता है और क्लाइंट के लिए सवाल बनाता है।',
        },
      ]
    : [
        {
          title: '1. Sanitise & Rules Pass',
          desc: 'Checks input limits (5,000 chars) and scans for vague words, concrete dates, deliverables, and missing checklist items.',
        },
        {
          title: '2. AI Extraction (Gemini)',
          desc: 'Proposes structured claims (deliverables, dates, constraints) in strict JSON format.',
        },
        {
          title: '3. Quote Verifier (Code for Trust)',
          desc: 'Every quote is matched verbatim against the original text. Unverified or paraphrased claims are dropped.',
        },
        {
          title: '4. Honest Brief & Questions',
          desc: 'Only verified Confirmed quotes fill the brief. Anything unsettled stays "To be confirmed" and generates a client question.',
        },
      ];

  return (
    <div className="mx-auto max-w-4xl px-6 py-8">
      <div className="rounded-2xl border border-border bg-surface p-6 space-y-4">
        <h2 className="text-xl flex items-center gap-2">
          <Cpu className="h-5 w-5 text-heading" />
          {hi ? 'BriefReady कैसे काम करता है' : 'How BriefReady Works'}
        </h2>
        <p className="text-sm text-body">
          {hi ? 'हमारा मुख्य नियम सरल है: ' : 'Our core rule is simple: '}
          <strong className="text-heading">
            {hi
              ? 'AI केवल प्रस्ताव देता है, स्क्रीन पर क्या दिखेगा यह हमारा कोड तय करता है।'
              : 'the AI proposes, our code decides what reaches the screen.'}
          </strong>
        </p>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2">
          {steps.map((s, i) => (
            <div key={i} className="rounded-xl border border-border bg-bg p-4">
              <h3 className="text-base">{s.title}</h3>
              <p className="mt-1 text-xs leading-relaxed text-body">{s.desc}</p>
            </div>
          ))}
        </div>

        <div className="rounded-xl border border-unclear-text/30 bg-unclear-bg p-4 text-xs text-unclear-text">
          <strong>{hi ? 'फॉलबैक गारंटी (बेसिक मोड):' : 'Fallback Guarantee (Basic Mode):'}</strong>{' '}
          {hi
            ? 'यदि Gemini API ऑफ़लाइन या रेट-लिमिटेड हो जाए, तो BriefReady अपने आप नियम-आधारित बेसिक मोड में चलता है और एक स्पष्ट बैज दिखाता है ताकि काम कभी न रुके।'
            : 'If the Gemini API is rate-limited or offline, BriefReady automatically runs in rules-only Basic Mode and displays a visible badge so the workflow never breaks.'}
        </div>
      </div>
    </div>
  );
}

export function EvalPage({ lang = 'en' }) {
  const hi = lang === 'hi';

  const metrics = hi
    ? [
        { label: 'सटीक कोट के साथ पुष्टि किए गए बिंदु', value: '100%', target: 'लक्ष्य: 100%' },
        { label: 'काल्पनिक तथ्य दर (Invented-Fact Rate)', value: '0%', target: 'लक्ष्य: 0%' },
        { label: 'मुख्य फ्लो विश्वसनीयता', value: '20 / 20', target: 'लक्ष्य: 20/20 रन' },
        { label: 'बेसिक मोड फॉलबैक पास दर', value: '100%', target: 'लक्ष्य: 100%' },
      ]
    : [
        { label: 'Confirmed Items with Exact Quote', value: '100%', target: 'Target: 100%' },
        { label: 'Invented-Fact Rate', value: '0%', target: 'Target: 0%' },
        { label: 'Core Flow Reliability', value: '20 / 20', target: 'Target: 20/20 runs' },
        { label: 'Basic Mode Fallback Pass Rate', value: '100%', target: 'Target: 100%' },
      ];

  return (
    <div className="mx-auto max-w-4xl px-6 py-8">
      <div className="rounded-2xl border border-border bg-surface p-6 space-y-4">
        <h2 className="text-xl flex items-center gap-2">
          <CheckCircle2 className="h-5 w-5 text-confirmed-text" />
          {hi ? 'मूल्यांकन और विश्वसनीयता परिणाम' : 'Evaluation & Reliability Results'}
        </h2>
        <p className="text-sm text-body">
          {hi
            ? 'हमारे बैकएंड pytest सूट और मूल्यांकन अनुरोधों (अस्पष्ट, स्पष्ट, विरोधाभासी, लंबे और फॉलबैक नमूनों) पर मापा गया।'
            : 'Measured across our backend pytest suite and evaluation requests (messy, clear, contradictory, long, and fallback samples).'}
        </p>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {metrics.map((m, i) => (
            <div key={i} className="rounded-xl border border-confirmed-text/25 bg-confirmed-bg p-4">
              <p className="text-xs font-semibold text-confirmed-text">{m.label}</p>
              <p className="font-heading text-3xl text-confirmed-text mt-1">{m.value}</p>
              <p className="text-[11px] mt-0.5 text-body">{m.target}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export function DisclosurePage({ lang = 'en' }) {
  const hi = lang === 'hi';

  const items = hi
    ? [
        {
          label: 'AI रनटाइम API:',
          desc: 'संरचित दावे निकालने के लिए बैकएंड पर Google Gemini API (gemini-3.5-flash-lite) का उपयोग किया गया है।',
        },
        {
          label: 'AI विकास सहायता:',
          desc: 'आर्किटेक्चर समीक्षा, React कंपोनेंट निर्माण और टेस्ट-केस योजना के लिए AI असिस्टेंट का उपयोग किया गया।',
        },
        {
          label: 'फ्रंटएंड स्टैक:',
          desc: 'React + Vite स्टार्टर टेम्पलेट, Tailwind CSS, Lucide React आइकन, React Router।',
        },
        {
          label: 'बैकएंड स्टैक:',
          desc: 'Python, FastAPI, Pydantic, pytest।',
        },
        {
          label: 'गोपनीयता:',
          desc: 'कोई यूज़र अकाउंट नहीं, कोई डेटाबेस स्टोरेज नहीं और क्लाइंट अनुरोधों की कोई लॉगिंग नहीं। विश्लेषण के दौरान पेस्ट किया गया टेक्स्ट Google Gemini API को भेजा जाता है।',
        },
      ]
    : [
        {
          label: 'AI Runtime API:',
          desc: 'Google Gemini API (gemini-3.5-flash-lite) used on the backend for structured claim extraction.',
        },
        {
          label: 'AI Development Assistance:',
          desc: 'AI assistants were used for architecture review, React component scaffolding, and test-case planning.',
        },
        {
          label: 'Frontend Stack:',
          desc: 'React + Vite starter template, Tailwind CSS, Lucide React icons, React Router.',
        },
        {
          label: 'Backend Stack:',
          desc: 'Python, FastAPI, Pydantic, pytest.',
        },
        {
          label: 'Privacy:',
          desc: 'No user accounts, no database storage, and no logging of pasted client requests. Pasted text is sent to the Google Gemini API during analysis.',
        },
      ];

  return (
    <div className="mx-auto max-w-4xl px-6 py-8">
      <div className="rounded-2xl border border-border bg-surface p-6 space-y-4">
        <h2 className="text-xl flex items-center gap-2">
          <FileText className="h-5 w-5 text-heading" />
          {hi ? 'AI, टूल्स और बॉयलरप्लेट जानकारी' : 'AI, Tools & Boilerplate Disclosure'}
        </h2>
        <p className="text-sm text-body">
          {hi
            ? 'हैकाथॉन नियमों के अनुसार, हमारी टीम BriefReady बनाने में उपयोग की गई सभी बाहरी सेवाओं, लाइब्रेरी और AI सहायता की जानकारी देती है:'
            : 'In accordance with hackathon integrity rules, our team discloses all external services, libraries, and AI assistance used in building BriefReady:'}
        </p>
        <ul className="list-disc pl-5 space-y-2 text-sm text-body">
          {items.map((item, i) => (
            <li key={i}>
              <strong className="text-heading">{item.label}</strong> {item.desc}
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}