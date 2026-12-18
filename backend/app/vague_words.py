from dataclasses import dataclass


@dataclass(frozen=True)
class VagueWordSpec:
    """Metadata for a single vague word or phrase."""

    category: str
    reason: str
    question: str
    lang: str = "en"
    question_hi: str | None = None


# Original English ambiguous words (kept intact for Round 2 compatibility).
# Keys are lowercase; matching is performed case-insensitively on word boundaries.
VAGUE_WORDS: dict[str, VagueWordSpec] = {
    "modern": VagueWordSpec(
        category="brand_assets",
        reason="Visual style 'modern' is subjective and not defined.",
        question="What does 'modern' look like to you—can you share 2-3 reference websites or brand examples?",
        question_hi="आपके लिए 'modern' डिज़ाइन कैसा दिखता है—क्या आप 2-3 रेफरेंस वेबसाइट या उदाहरण भेज सकते हैं?",
    ),
    "clean": VagueWordSpec(
        category="brand_assets",
        reason="Design aesthetic 'clean' is subjective and lacks concrete visual criteria.",
        question="What specific layout or visual elements define a 'clean' look for your team?",
        question_hi="'Clean' लुक के लिए आपको किस तरह का लेआउट या डिज़ाइन स्टाइल चाहिए?",
    ),
    "quickly": VagueWordSpec(
        category="scope",
        reason="'Quickly' is unmeasured—no target turnaround or workflow speed is specified.",
        question="What specific workflow or publishing turnaround time do you expect when updating content?",
        question_hi="'Quickly' से आपका क्या मतलब है—काम या अपडेट कितने समय में पूरा होना चाहिए?",
    ),
    "smoothly": VagueWordSpec(
        category="definition_of_done",
        reason="'Smoothly' lacks measurable performance, responsiveness, or device targets.",
        question="Which specific mobile devices, browsers, or performance benchmarks define working 'smoothly'?",
        question_hi="'Smoothly' के लिए कौन से मोबाइल डिवाइस, ब्राउज़र या परफॉर्मेंस टारगेट तय हैं?",
    ),
    "user-friendly": VagueWordSpec(
        category="definition_of_done",
        reason="'User-friendly' is subjective without target user flows or accessibility standards.",
        question="Which target users and key tasks must be effortless, and are there specific accessibility standards required?",
        question_hi="किन मुख्य यूज़र्स और कामों के लिए यह आसान होना चाहिए? क्या कोई accessibility स्टैंडर्ड ज़रूरी है?",
    ),
    "simple": VagueWordSpec(
        category="scope",
        reason="'Simple' can mean minimal UI or minimal backend features—scope is ambiguous.",
        question="Which features should be kept minimal or excluded to keep the solution 'simple'?",
        question_hi="'Simple' रखने के लिए कौन से फीचर्स शामिल करने हैं और कौन से छोड़ने हैं?",
    ),
    "nice": VagueWordSpec(
        category="brand_assets",
        reason="'Nice' is subjective and gives no actionable visual direction.",
        question="Can you share examples of designs or interfaces you consider 'nice'?",
        question_hi="क्या आप 1-2 ऐसे डिज़ाइन उदाहरण भेज सकते हैं जो आपको अच्छे लगते हों?",
    ),
    "fast": VagueWordSpec(
        category="definition_of_done",
        reason="'Fast' lacks a measurable page-load or response-time target.",
        question="Do you have a target page-load speed or Core Web Vitals goal for 'fast' performance?",
        question_hi="'Fast' के लिए कोई टारगेट लोडिंग स्पीड या परफॉर्मेंस गोल है?",
    ),
    "professional": VagueWordSpec(
        category="brand_assets",
        reason="'Professional' varies widely across industries and audiences.",
        question="What tone, visual references, or industry benchmarks represent 'professional' for your brand?",
        question_hi="आपके ब्रांड के लिए 'professional' लुक के 2-3 रेफरेंस या उदाहरण कौन से हैं?",
    ),
    "soon": VagueWordSpec(
        category="deadline",
        reason="'Soon' is not a concrete launch date or milestone.",
        question="What exact calendar date are you targeting instead of 'soon'?",
        question_hi="'Soon' के बजाय पक्की लॉन्च या डिलीवरी तारीख क्या है?",
    ),
    "asap": VagueWordSpec(
        category="deadline",
        reason="'ASAP' gives no fixed target date or delivery window.",
        question="What is the exact latest date you need this delivered?",
        question_hi="यह काम ज़्यादा से ज़्यादा किस तारीख तक डिलीवर होना चाहिए?",
    ),
    "intuitive": VagueWordSpec(
        category="definition_of_done",
        reason="'Intuitive' is subjective without defined user journeys or testing criteria.",
        question="What key actions should a first-time user complete without instructions?",
        question_hi="नया यूज़र बिना मदद के कौन से मुख्य काम आसानी से कर पाए?",
    ),
    "engaging": VagueWordSpec(
        category="scope",
        reason="'Engaging' does not specify interactive features, animations, or media.",
        question="What specific interactive elements, animations, or content formats do you want to make it 'engaging'?",
        question_hi="'Engaging' बनाने के लिए कौन से एनिमेशन, मीडिया या इंटरैक्टिव फीचर्स चाहिए?",
    ),
    "premium": VagueWordSpec(
        category="brand_assets",
        reason="'Premium' is subjective without visual, typography, or polish guidelines.",
        question="Which brands or visual details define a 'premium' look and feel for you?",
        question_hi="कौन से ब्रांड या वेबसाइट आपके हिसाब से 'premium' लुक देते हैं?",
    ),
    "scalable": VagueWordSpec(
        category="constraints",
        reason="'Scalable' lacks concrete traffic, data volume, or future expansion numbers.",
        question="What expected traffic, user count, or future modules should the system scale to support?",
        question_hi="भविष्य में कितने यूज़र, ट्रैफिक या नए फीचर्स का सपोर्ट चाहिए?",
    ),
    "robust": VagueWordSpec(
        category="definition_of_done",
        reason="'Robust' does not define uptime, error handling, or edge-case requirements.",
        question="What reliability, uptime, or failure-recovery requirements define a 'robust' system here?",
        question_hi="'Robust' से आपका मतलब क्या अपटाइम, एरर हैंडलिंग या सिक्योरिटी टारगेट है?",
    ),
    "flexible": VagueWordSpec(
        category="scope",
        reason="'Flexible' does not specify which parts must be configurable without code changes.",
        question="Which specific layouts, fields, or settings must your team be able to customize?",
        question_hi="आपकी टीम बिना कोड बदले कौन से हिस्से, फील्ड या सेटिंग्स बदलना चाहती है?",
    ),
    "minimal": VagueWordSpec(
        category="brand_assets",
        reason="'Minimal' is subjective without clear layout and content density examples.",
        question="Can you share 1-2 examples of the 'minimal' visual style you have in mind?",
        question_hi="क्या आप 'minimal' स्टाइल के 1-2 उदाहरण भेज सकते हैं?",
    ),
    "creative": VagueWordSpec(
        category="brand_assets",
        reason="'Creative' is open-ended without boundaries on brand guidelines or experimentation.",
        question="How far can we explore beyond your current brand guidelines to achieve a 'creative' direction?",
        question_hi="'Creative' डिज़ाइन में मौजूदा ब्रांड गाइडलाइंस से कितना हटकर प्रयोग कर सकते हैं?",
    ),
}


# Romanized Hinglish vague words and colloquial scoping phrases.
VAGUE_WORDS_HINGLISH: dict[str, VagueWordSpec] = {
    "jald se jald": VagueWordSpec(
        category="deadline",
        reason="Hinglish phrase 'jald se jald' gives no fixed delivery date.",
        question="What exact calendar date do you need instead of 'jald se jald'?",
        lang="hinglish",
        question_hi="'Jald se jald' ke bajay exact delivery date kya rakhni hai?",
    ),
    "jaldi se": VagueWordSpec(
        category="deadline",
        reason="Hinglish phrase 'jaldi se' gives no fixed deadline or turnaround time.",
        question="What exact date or timeframe do you mean by 'jaldi se'?",
        lang="hinglish",
        question_hi="'Jaldi se' se aapka exact deadline ya target date kya hai?",
    ),
    "jaldi": VagueWordSpec(
        category="deadline",
        reason="Hinglish word 'jaldi' is not a concrete launch date or milestone.",
        question="What specific target date are you aiming for instead of 'jaldi'?",
        lang="hinglish",
        question_hi="'Jaldi' ke bajay kis exact date tak delivery chahiye?",
    ),
    "fatafat": VagueWordSpec(
        category="deadline",
        reason="Colloquial phrase 'fatafat' specifies urgency without a concrete deadline.",
        question="What is the exact latest date and time you need this completed?",
        lang="hinglish",
        question_hi="'Fatafat' ke bajay final deadline date aur time kya hai?",
    ),
    "turant": VagueWordSpec(
        category="deadline",
        reason="Term 'turant' gives no measurable delivery date or response SLA.",
        question="What concrete date or hour window defines 'turant' for this project?",
        lang="hinglish",
        question_hi="'Turant' se aapka exact timeline ya target date kya hai?",
    ),
    "kal tak": VagueWordSpec(
        category="deadline",
        reason="Relative phrase 'kal tak' is ambiguous without a calendar date or time zone.",
        question="Which exact calendar date and time do you mean by 'kal tak'?",
        lang="hinglish",
        question_hi="'Kal tak' ke liye exact calendar date aur time confirm kar sakte hain?",
    ),
    "parso tak": VagueWordSpec(
        category="deadline",
        reason="Relative phrase 'parso tak' is ambiguous without a calendar date.",
        question="Which exact calendar date do you mean by 'parso tak'?",
        lang="hinglish",
        question_hi="'Parso tak' ke liye exact date kya hogi?",
    ),
    "parson tak": VagueWordSpec(
        category="deadline",
        reason="Relative phrase 'parson tak' is ambiguous without a calendar date.",
        question="Which exact calendar date do you mean by 'parson tak'?",
        lang="hinglish",
        question_hi="'Parson tak' ke liye exact date kya hogi?",
    ),
    "aaj hi": VagueWordSpec(
        category="deadline",
        reason="Relative phrase 'aaj hi' needs a confirmed date, cutoff time, and deliverable scope.",
        question="Which exact deliverable do you need today, and by what cutoff time?",
        lang="hinglish",
        question_hi="'Aaj hi' mein kaunsa exact kaam chahiye aur kis time tak?",
    ),
    "achha sa": VagueWordSpec(
        category="brand_assets",
        reason="Hinglish phrase 'achha sa' is subjective and gives no visual reference.",
        question="Can you share 2-3 reference websites or designs you consider 'achha sa'?",
        lang="hinglish",
        question_hi="'Achha sa' look ke liye 2-3 reference sites ya screenshots share kar sakte hain?",
    ),
    "accha sa": VagueWordSpec(
        category="brand_assets",
        reason="Hinglish phrase 'accha sa' is subjective and gives no visual reference.",
        question="Can you share 2-3 reference websites or designs you consider 'accha sa'?",
        lang="hinglish",
        question_hi="'Accha sa' look ke liye 2-3 reference sites ya screenshots share kar sakte hain?",
    ),
    "achha": VagueWordSpec(
        category="brand_assets",
        reason="Hinglish term 'achha' lacks concrete visual or quality criteria.",
        question="What specific visual style or quality examples define 'achha' for your brand?",
        lang="hinglish",
        question_hi="'Achha' design se aapka kya matlab hai—koi reference link bhejenge?",
    ),
    "accha": VagueWordSpec(
        category="brand_assets",
        reason="Hinglish term 'accha' lacks concrete visual or quality criteria.",
        question="What specific visual style or quality examples define 'accha' for your brand?",
        lang="hinglish",
        question_hi="'Accha' design se aapka kya matlab hai—koi reference link bhejenge?",
    ),
    "badhiya": VagueWordSpec(
        category="brand_assets",
        reason="Colloquial word 'badhiya' is subjective without examples or acceptance criteria.",
        question="Can you share examples of layouts or features you would call 'badhiya'?",
        lang="hinglish",
        question_hi="Kis tarah ke design ya output ko aap 'badhiya' maanenge? Koi example hai?",
    ),
    "badiya": VagueWordSpec(
        category="brand_assets",
        reason="Colloquial word 'badiya' is subjective without examples or acceptance criteria.",
        question="Can you share examples of layouts or features you would call 'badiya'?",
        lang="hinglish",
        question_hi="Kis tarah ke design ya output ko aap 'badiya' maanenge? Koi example hai?",
    ),
    "mast": VagueWordSpec(
        category="brand_assets",
        reason="Colloquial word 'mast' gives no actionable design or feature direction.",
        question="Which reference websites, colors, or styles match the 'mast' vibe you want?",
        lang="hinglish",
        question_hi="'Mast' vibe ke liye kaunse color, fonts ya reference links pasand hain?",
    ),
    "modern sa": VagueWordSpec(
        category="brand_assets",
        reason="Hinglish phrase 'modern sa' is subjective and lacks reference examples.",
        question="Can you share 2-3 sites that match the 'modern sa' look you expect?",
        lang="hinglish",
        question_hi="'Modern sa' design ke liye 2-3 example websites share kar sakte hain?",
    ),
    "clean sa": VagueWordSpec(
        category="brand_assets",
        reason="Hinglish phrase 'clean sa' lacks concrete layout or spacing references.",
        question="What layout or visual references define a 'clean sa' design for you?",
        lang="hinglish",
        question_hi="'Clean sa' look ke liye koi reference link ya layout example hai?",
    ),
    "simple sa": VagueWordSpec(
        category="scope",
        reason="Hinglish phrase 'simple sa' is ambiguous between minimal UI and minimal features.",
        question="Which exact pages and features should be included in a 'simple sa' version?",
        lang="hinglish",
        question_hi="'Simple sa' version mein kaunse exact pages aur features chahiye?",
    ),
    "thoda sa": VagueWordSpec(
        category="scope",
        reason="Qualifier 'thoda sa' does not define measurable scope or quantity.",
        question="Can you specify the exact count, pages, or items instead of 'thoda sa'?",
        lang="hinglish",
        question_hi="'Thoda sa' ke bajay exact count, pages ya changes bata sakte hain?",
    ),
    "theek thak": VagueWordSpec(
        category="definition_of_done",
        reason="Phrase 'theek thak' gives no measurable quality standard or sign-off criteria.",
        question="What concrete checklist must be met for you to approve the final work?",
        lang="hinglish",
        question_hi="Final approval ke liye kaunse exact criteria poore hone chahiye?",
    ),
    "theek-thak": VagueWordSpec(
        category="definition_of_done",
        reason="Phrase 'theek-thak' gives no measurable quality standard or sign-off criteria.",
        question="What concrete checklist must be met for you to approve the final work?",
        lang="hinglish",
        question_hi="Final approval ke liye kaunse exact criteria poore hone chahiye?",
    ),
    "budget dekh lenge": VagueWordSpec(
        category="constraints",
        reason="Phrase 'budget dekh lenge' leaves cost constraints open-ended.",
        question="What budget range have you allocated before we lock down scope?",
        lang="hinglish",
        question_hi="Scope final karne se pehle estimated budget range bata sakte hain?",
    ),
    "dekh lenge": VagueWordSpec(
        category="definition_of_done",
        reason="Open-ended phrase 'dekh lenge' defers an important project decision.",
        question="Which decision is deferred here, and who will confirm it before kickoff?",
        lang="hinglish",
        question_hi="Yahan kaunsa decision pending hai, aur kaam shuru hone se pehle kaun confirm karega?",
    ),
    "adjust kar lenge": VagueWordSpec(
        category="constraints",
        reason="Phrase 'adjust kar lenge' leaves scope, budget, or deadline boundaries undefined.",
        question="Which boundary (scope, budget, or timeline) is fixed vs. flexible?",
        lang="hinglish",
        question_hi="Scope, budget aur deadline mein se kaunsi cheez fixed hai aur kaunsi flexible?",
    ),
    "kam budget": VagueWordSpec(
        category="constraints",
        reason="Phrase 'kam budget' gives no numeric budget limit or feature trade-off.",
        question="What is your exact maximum budget so we can prioritize core features?",
        lang="hinglish",
        question_hi="Exact maximum budget kya hai taaki zaroori features prioritize kar sakein?",
    ),
    "sasta": VagueWordSpec(
        category="constraints",
        reason="Term 'sasta' gives no numeric cost cap or scope trade-off.",
        question="What exact budget range are you targeting so we can scope appropriately?",
        lang="hinglish",
        question_hi="Aapka target budget range kya hai taaki us hisaab se scope banaya ja sake?",
    ),
}


# Devanagari (Hindi) vague words and colloquial scoping phrases.
VAGUE_WORDS_HINDI: dict[str, VagueWordSpec] = {
    "जल्द से जल्द": VagueWordSpec(
        category="deadline",
        reason="Hindi phrase 'जल्द से जल्द' gives no fixed delivery date.",
        question="What exact calendar date do you need instead of 'जल्द से जल्द'?",
        lang="hi",
        question_hi="'जल्द से जल्द' के बजाय डिलीवरी की पक्की तारीख क्या है?",
    ),
    "जल्दी": VagueWordSpec(
        category="deadline",
        reason="Hindi word 'जल्दी' is not a concrete launch date or milestone.",
        question="What specific target date do you mean by 'जल्दी'?",
        lang="hi",
        question_hi="'जल्दी' के बजाय किस पक्की तारीख तक यह काम चाहिए?",
    ),
    "फटाफट": VagueWordSpec(
        category="deadline",
        reason="Hindi word 'फटाफट' expresses urgency without a fixed deadline.",
        question="What exact completion date and time do you need?",
        lang="hi",
        question_hi="काम पूरा होने की पक्की तारीख और समय क्या है?",
    ),
    "तुरंत": VagueWordSpec(
        category="deadline",
        reason="Hindi word 'तुरंत' lacks a concrete deadline or SLA.",
        question="What exact date or hour window defines 'तुरंत' for this task?",
        lang="hi",
        question_hi="'तुरंत' से आपका पक्का समय या अंतिम तारीख क्या है?",
    ),
    "कल तक": VagueWordSpec(
        category="deadline",
        reason="Relative phrase 'कल तक' is ambiguous without a calendar date and time.",
        question="Which exact calendar date and cutoff time do you mean by 'कल तक'?",
        lang="hi",
        question_hi="'कल तक' की पक्की तारीख और समय बता सकते हैं?",
    ),
    "परसों तक": VagueWordSpec(
        category="deadline",
        reason="Relative phrase 'परसों तक' needs an exact calendar date.",
        question="Which exact calendar date do you mean by 'परसों तक'?",
        lang="hi",
        question_hi="'परसों तक' की पक्की तारीख क्या होगी?",
    ),
    "अच्छा सा": VagueWordSpec(
        category="brand_assets",
        reason="Hindi phrase 'अच्छा सा' is subjective and gives no visual reference.",
        question="Can you share 2-3 reference sites or designs that match 'अच्छा सा'?",
        lang="hi",
        question_hi="'अच्छा सा' डिज़ाइन के लिए 2-3 रेफरेंस वेबसाइट या उदाहरण भेज सकते हैं?",
    ),
    "बढ़िया": VagueWordSpec(
        category="brand_assets",
        reason="Hindi word 'बढ़िया' is subjective without examples or quality targets.",
        question="What visual references or quality benchmarks define 'बढ़िया' for you?",
        lang="hi",
        question_hi="आपके हिसाब से 'बढ़िया' लुक के 1-2 उदाहरण कौन से हैं?",
    ),
    "मस्त": VagueWordSpec(
        category="brand_assets",
        reason="Colloquial Hindi word 'मस्त' gives no concrete visual direction.",
        question="Which reference websites, colors, or styles match the 'मस्त' look you want?",
        lang="hi",
        question_hi="'मस्त' स्टाइल के लिए कौन से रंग, फॉन्ट या रेफरेंस पसंद हैं?",
    ),
    "आधुनिक": VagueWordSpec(
        category="brand_assets",
        reason="Hindi word 'आधुनिक' (modern) is subjective without design references.",
        question="Can you share 2-3 reference examples of an 'आधुनिक' visual style?",
        lang="hi",
        question_hi="'आधुनिक' डिज़ाइन के 2-3 रेफरेंस या उदाहरण साझा कर सकते हैं?",
    ),
    "मॉडर्न": VagueWordSpec(
        category="brand_assets",
        reason="Loanword 'मॉडर्न' (modern) is subjective and not defined.",
        question="What does 'मॉडर्न' look like to you—can you share 2-3 examples?",
        lang="hi",
        question_hi="आपके लिए 'मॉडर्न' डिज़ाइन कैसा हो—2-3 उदाहरण भेज सकते हैं?",
    ),
    "क्लीन": VagueWordSpec(
        category="brand_assets",
        reason="Loanword 'क्लीन' (clean) lacks concrete layout criteria.",
        question="What layout or visual elements define a 'क्लीन' look for your team?",
        lang="hi",
        question_hi="'क्लीन' लुक के लिए आपको किस तरह का लेआउट चाहिए?",
    ),
    "साफ": VagueWordSpec(
        category="brand_assets",
        reason="Hindi word 'साफ' is subjective without layout or visual examples.",
        question="Can you share examples of what a 'साफ' design means for your team?",
        lang="hi",
        question_hi="'साफ' डिज़ाइन के 1-2 उदाहरण या रेफरेंस भेज सकते हैं?",
    ),
    "प्रोफेशनल": VagueWordSpec(
        category="brand_assets",
        reason="Loanword 'प्रोफेशनल' varies across industries without brand references.",
        question="What tone or industry websites represent 'प्रोफेशनल' for your brand?",
        lang="hi",
        question_hi="आपके ब्रांड के लिए 'प्रोफेशनल' लुक के 2-3 उदाहरण कौन से हैं?",
    ),
    "सिंपल सा": VagueWordSpec(
        category="scope",
        reason="Phrase 'सिंपल सा' is ambiguous between minimal UI and fewer features.",
        question="Which exact pages and features belong in a 'सिंपल सा' version?",
        lang="hi",
        question_hi="'सिंपल सा' वर्ज़न में कौन से पक्के पेज और फीचर्स शामिल होंगे?",
    ),
    "सिंपल": VagueWordSpec(
        category="scope",
        reason="Loanword 'सिंपल' lacks clear scope boundaries.",
        question="Which features should be included or excluded to keep it 'सिंपल'?",
        lang="hi",
        question_hi="'सिंपल' रखने के लिए कौन से फीचर्स रखने हैं और कौन से हटाने हैं?",
    ),
    "थोड़ा सा": VagueWordSpec(
        category="scope",
        reason="Hindi phrase 'थोड़ा सा' gives no exact count or scope size.",
        question="What exact count, pages, or items do you mean by 'थोड़ा सा'?",
        lang="hi",
        question_hi="'थोड़ा सा' के बजाय पक्की संख्या, पेज या बदलाव बता सकते हैं?",
    ),
    "आसान": VagueWordSpec(
        category="definition_of_done",
        reason="Hindi word 'आसान' (easy) lacks target users or usability criteria.",
        question="Which users and key tasks must be effortless for it to feel 'आसान'?",
        lang="hi",
        question_hi="किन मुख्य यूज़र्स और कामों के लिए इसका उपयोग 'आसान' होना चाहिए?",
    ),
    "स्मूथ": VagueWordSpec(
        category="definition_of_done",
        reason="Loanword 'स्मूथ' lacks device or performance benchmarks.",
        question="Which devices, browsers, or speed benchmarks define 'स्मूथ' performance?",
        lang="hi",
        question_hi="'स्मूथ' चलने के लिए कौन से डिवाइस, ब्राउज़र या स्पीड टारगेट तय हैं?",
    ),
    "तेज़": VagueWordSpec(
        category="definition_of_done",
        reason="Hindi word 'तेज़' (fast) lacks a measurable load-time target.",
        question="What target page-load speed defines 'तेज़' for you?",
        lang="hi",
        question_hi="'तेज़' के लिए कोई टारगेट लोडिंग स्पीड या परफॉर्मेंस गोल है?",
    ),
    "तेज": VagueWordSpec(
        category="definition_of_done",
        reason="Hindi word 'तेज' (fast) lacks a measurable load-time target.",
        question="What target page-load speed defines 'तेज' for you?",
        lang="hi",
        question_hi="'तेज' के लिए कोई टारगेट लोडिंग स्पीड या परफॉर्मेंस गोल है?",
    ),
    "प्रीमियम": VagueWordSpec(
        category="brand_assets",
        reason="Loanword 'प्रीमियम' is subjective without visual or brand references.",
        question="Which brands or visual cues define a 'प्रीमियम' look for you?",
        lang="hi",
        question_hi="कौन से ब्रांड या वेबसाइट आपके अनुसार 'प्रीमियम' लुक देते हैं?",
    ),
    "अट्रैक्टिव": VagueWordSpec(
        category="brand_assets",
        reason="Loanword 'अट्रैक्टिव' is subjective without visual references.",
        question="What design examples feel 'अट्रैक्टिव' to your target audience?",
        lang="hi",
        question_hi="आपके दर्शकों के लिए कौन से डिज़ाइन उदाहरण 'अट्रैक्टिव' लगते हैं?",
    ),
    "बजट देख लेंगे": VagueWordSpec(
        category="constraints",
        reason="Hindi phrase 'बजट देख लेंगे' leaves cost limits open-ended.",
        question="What approximate budget range is planned before we finalize scope?",
        lang="hi",
        question_hi="स्कोप तय करने से पहले अनुमानित बजट रेंज बता सकते हैं?",
    ),
    "देख लेंगे": VagueWordSpec(
        category="definition_of_done",
        reason="Hindi phrase 'देख लेंगे' defers a decision needed before kickoff.",
        question="Which item is deferred here, and who will confirm it?",
        lang="hi",
        question_hi="यहाँ कौन सा निर्णय लंबित है और इसे कौन अंतिम रूप देगा?",
    ),
    "कम बजट": VagueWordSpec(
        category="constraints",
        reason="Hindi phrase 'कम बजट' gives no numeric budget cap.",
        question="What is your exact maximum budget so we can prioritize features?",
        lang="hi",
        question_hi="अधिकतम बजट कितना है ताकि मुख्य फीचर्स पहले तय किए जा सकें?",
    ),
    "सस्ता": VagueWordSpec(
        category="constraints",
        reason="Hindi word 'सस्ता' gives no numeric budget range or scope limit.",
        question="What exact budget range are you targeting?",
        lang="hi",
        question_hi="आपका लक्षित बजट रेंज क्या है?",
    ),
}


# Combined lexicon sorted longest-phrase-first so multi-word phrases match before substrings.
ALL_VAGUE_WORDS: dict[str, VagueWordSpec] = dict(
    sorted(
        {**VAGUE_WORDS, **VAGUE_WORDS_HINGLISH, **VAGUE_WORDS_HINDI}.items(),
        key=lambda item: len(item[0]),
        reverse=True,
    )
)