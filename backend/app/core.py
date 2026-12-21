"""Language detection, entity extraction, deterministic eligibility, AI provider, document explanation."""
import os, re, json
import httpx

DEVANAGARI = re.compile(r"[\u0900-\u097F]")
HINGLISH = {"mera","meri","mujhe","hai","hain","kya","kaise","yojana","sarkari","pension","umar","saal","chahiye","milegi","milega","kisan","aavedan","paise","ghar","ilaaj","beti","mahila","vriddha","budhapa"}

def detect_language(text: str) -> str:
    if DEVANAGARI.search(text or ""): return "hi"
    words = set(re.findall(r"[a-z]+", (text or "").lower()))
    if len(words & HINGLISH) >= 2: return "hinglish"
    return "en"

def extract_profile(text: str, profile: dict | None = None) -> dict:
    p = dict(profile or {})
    t = (text or "").lower()
    if "age" not in p:
        m = re.search(r"(?:age|umar|उम्र|आयु)\D{0,12}(\d{1,3})|(\d{1,3})\s*(?:years?|saal|साल|वर्ष)", t)
        if m: p["age"] = int(m.group(1) or m.group(2))
    if "income" not in p:
        m = re.search(r"(?:income|aay|आय|salary|tankhwah)\D{0,15}([\d,]{4,})", t)
        if m: p["income"] = int(m.group(1).replace(",", ""))
    if "state" not in p and any(k in t for k in ["uttar pradesh","up mein","up me","यूपी","उत्तर प्रदेश","lucknow","kanpur","varanasi","agra","meerut","gorakhpur","prayagraj","noida","ghaziabad"]):
        p["state"] = "Uttar Pradesh"
    if "occupation" not in p:
        if any(k in t for k in ["farmer","kisan","किसान","खेती","kheti"]): p["occupation"] = "farmer"
        elif any(k in t for k in ["labour","mazdoor","मजदूर","worker","shramik","श्रमिक"]): p["occupation"] = "worker"
        elif any(k in t for k in ["student","छात्र","padhai"]): p["occupation"] = "student"
    if "gender" not in p:
        if any(k in t for k in ["woman","female","mahila","महिला","beti","बेटी","ladki","लड़की","widow","vidhwa","विधवा"]): p["gender"] = "female"
        elif any(k in t for k in [" man ","male","purush","पुरुष","ladka"]): p["gender"] = "male"
    return p

CATEGORY_KEYWORDS = {
 "pension": ["pension","पेंशन","vriddha","वृद्ध","old age","budhapa","बुढ़ापा","retirement"],
 "agriculture": ["kisan","किसान","farmer","fasal","फसल","kheti","खेती","pm-kisan","pm kisan"],
 "health": ["health","ilaaj","इलाज","hospital","अस्पताल","ayushman","आयुष्मान","bimari","बीमारी","treatment"],
 "housing": ["house","ghar","घर","awas","आवास","makaan","मकान","housing"],
 "energy": ["lpg","gas","गैस","ujjwala","उज्ज्वला","cylinder","सिलेंडर"],
 "savings": ["sukanya","सुकन्या","beti","बेटी","savings","bachat","बचत"],
}

def relevant_categories(text: str):
    t = (text or "").lower()
    return [c for c, kws in CATEGORY_KEYWORDS.items() if any(k in t for k in kws)]

def evaluate(scheme: dict, profile: dict) -> dict:
    """Deterministic eligibility. Never guarantees approval."""
    rules = scheme.get("eligibility") or {}
    reasons, missing = [], []
    states = scheme.get("states") or ["ALL"]
    if states != ["ALL"]:
        if not profile.get("state"): missing.append("state")
        elif profile["state"] not in states:
            return {"label": "not_eligible", "reasons": [f"Only for {', '.join(states)}"], "missing": []}
    if "age_min" in rules:
        if profile.get("age") is None: missing.append("age")
        elif profile["age"] < rules["age_min"]:
            return {"label": "not_eligible", "reasons": [f"Minimum age in verified rules is {rules['age_min']}; your age is {profile['age']}"], "missing": []}
        else: reasons.append(f"Age {profile['age']} meets minimum {rules['age_min']}")
    if "age_max" in rules:
        if profile.get("age") is None: missing.append("age")
        elif profile["age"] > rules["age_max"]:
            return {"label": "not_eligible", "reasons": [f"Maximum age in verified rules is {rules['age_max']}"], "missing": []}
    if "income_max" in rules:
        if profile.get("income") is None: missing.append("income")
        elif profile["income"] > rules["income_max"]:
            return {"label": "not_eligible", "reasons": ["Income above the limit in verified rules"], "missing": []}
    if "occupation" in rules:
        if not profile.get("occupation"): missing.append("occupation")
        elif profile["occupation"] not in rules["occupation"]:
            return {"label": "not_eligible", "reasons": [f"For occupation: {', '.join(rules['occupation'])}"], "missing": []}
        else: reasons.append(f"Occupation matches ({profile['occupation']})")
    if "gender" in rules:
        if not profile.get("gender"): missing.append("gender")
        elif profile["gender"] not in rules["gender"]:
            return {"label": "not_eligible", "reasons": [f"For: {', '.join(rules['gender'])}"], "missing": []}
    if missing:
        return {"label": "more_info_required", "reasons": reasons, "missing": sorted(set(missing))}
    return {"label": "potentially_eligible", "reasons": reasons or ["No disqualifying condition in verified rules; final eligibility is decided by the government department."], "missing": []}

QUESTIONS = {
 "age": {"hi": "आपकी उम्र कितनी है?", "en": "What is your age?", "hinglish": "Aapki umar kitni hai?"},
 "state": {"hi": "आप किस राज्य में रहते हैं?", "en": "Which state do you live in?", "hinglish": "Aap kis state mein rehte hain?"},
 "income": {"hi": "आपकी सालाना आय लगभग कितनी है?", "en": "What is your approximate annual income?", "hinglish": "Aapki saalana income lagbhag kitni hai?"},
 "occupation": {"hi": "आप क्या काम करते हैं? (किसान/मजदूर/अन्य)", "en": "What is your occupation? (farmer/worker/other)", "hinglish": "Aap kya kaam karte hain? (kisan/mazdoor/anya)"},
 "gender": {"hi": "यह योजना किसके लिए है — महिला या पुरुष?", "en": "Who is this for — a woman or a man?", "hinglish": "Yeh yojana kiske liye hai — mahila ya purush?"},
}

class AIProvider:
    """OpenAI-compatible hosted endpoint or Ollama. Optional; deterministic fallback without it."""
    def __init__(self):
        self.base = os.getenv("AI_BASE_URL", "").rstrip("/")
        self.key = os.getenv("AI_API_KEY", "")
        self.model = os.getenv("AI_MODEL", "")
        self.ollama = os.getenv("OLLAMA_BASE_URL", "").rstrip("/")
        self.timeout = float(os.getenv("AI_TIMEOUT_SECONDS", "20"))
    @property
    def configured(self): return bool((self.base and self.model) or self.ollama)
    def complete(self, system: str, user: str):
        """Return text or None. Grounded: caller passes only retrieved records."""
        try:
            if self.base and self.model:
                r = httpx.post(f"{self.base}/chat/completions", timeout=self.timeout,
                    headers={"Authorization": f"Bearer {self.key}"} if self.key else {},
                    json={"model": self.model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}], "temperature": 0.2})
                r.raise_for_status(); return r.json()["choices"][0]["message"]["content"]
            if self.ollama:
                r = httpx.post(f"{self.ollama}/api/chat", timeout=self.timeout,
                    json={"model": os.getenv("OLLAMA_MODEL", "llama3.1"), "stream": False,
                          "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]})
                r.raise_for_status(); return r.json()["message"]["content"]
        except Exception:
            return None
        return None

def explain_document_text(text: str, lang: str = "hi") -> dict:
    t = text or ""
    dates = re.findall(r"\b\d{1,2}[-/]\d{1,2}[-/]\d{2,4}\b|\b\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{4}\b", t, re.I)
    amounts = re.findall(r"(?:₹|rs\.?|inr)\s*[\d,]+", t, re.I)
    lower = t.lower()
    kind = "notice"
    if any(k in lower for k in ["reject", "अस्वीकार", "rejected"]): kind = "rejection_letter"
    elif any(k in lower for k in ["due", "payment", "भुगतान", "बकाया"]): kind = "payment_notice"
    elif any(k in lower for k in ["approved", "स्वीकृत", "sanction"]): kind = "approval_letter"
    actions = []
    if kind == "rejection_letter": actions.append("Check the rejection reason and whether re-application/appeal is allowed on the official portal.")
    if dates: actions.append(f"Note the date(s) mentioned: {', '.join(dates[:5])} — confirm any deadline on the official source.")
    if amounts: actions.append(f"Amount(s) mentioned: {', '.join(amounts[:5])} — verify before paying anyone; government services do not ask for payment to personal accounts.")
    actions.append("Verify this document with the issuing department / official website before acting.")
    summary = t.strip()[:600]
    return {"kind": kind, "summary_excerpt": summary, "dates_mentioned": dates[:10],
            "amounts_mentioned": amounts[:10], "suggested_actions": actions,
            "disclaimer": "This is a plain-language aid only, not legal advice. Confirm with the issuing authority."}
