"""Seed schemes: real, well-known schemes with official URLs.
IMPORTANT: details are conservative summaries. verification_status is
'needs_reverification' and last_verified is the seed date — every scheme MUST
be re-verified against its official source before public launch. Benefit
amounts are deliberately not stated where they change by notification."""
import json
from .models import Scheme, Source, Session

SEED_DATE = "2026-12-21"
NOTE = " कृपया आवेदन से पहले आधिकारिक वेबसाइट पर नवीनतम पात्रता और लाभ की पुष्टि करें। / Please verify latest eligibility and benefits on the official website before applying."

SCHEMES = [
 dict(slug="pm-kisan", name="PM-KISAN Samman Nidhi", hindi_name="पीएम-किसान सम्मान निधि",
   description="Income support for eligible farmer families through direct benefit transfer."+NOTE,
   department="Ministry of Agriculture & Farmers Welfare", level="central", states=["ALL"], category="agriculture",
   eligibility={"occupation": ["farmer"], "notes": "Landholding farmer families, subject to exclusion criteria on official site."},
   documents=["Aadhaar", "Bank account details", "Land records"],
   benefits="Direct income support in instalments (amount as per latest official notification — verify on pmkisan.gov.in).",
   procedure="Register/check status on pmkisan.gov.in or via CSC / state agriculture office; e-KYC required.",
   application_url="https://pmkisan.gov.in/", source_url="https://pmkisan.gov.in/"),
 dict(slug="ayushman-bharat-pmjay", name="Ayushman Bharat PM-JAY", hindi_name="आयुष्मान भारत प्रधानमंत्री जन आरोग्य योजना",
   description="Health cover for eligible vulnerable families for hospitalisation at empanelled hospitals."+NOTE,
   department="National Health Authority", level="central", states=["ALL"], category="health",
   eligibility={"notes": "Eligibility based on deprivation/occupational criteria lists; check on official site."},
   documents=["Aadhaar", "Ration card / family ID as applicable"],
   benefits="Cashless hospitalisation cover at empanelled hospitals (cover limit as per official site).",
   procedure="Check eligibility and download Ayushman card via pmjay.gov.in / beneficiary portal or CSC.",
   application_url="https://pmjay.gov.in/", source_url="https://pmjay.gov.in/"),
 dict(slug="pm-awas-gramin", name="PM Awas Yojana – Gramin", hindi_name="प्रधानमंत्री आवास योजना – ग्रामीण",
   description="Housing assistance for eligible rural households without a pucca house."+NOTE,
   department="Ministry of Rural Development", level="central", states=["ALL"], category="housing",
   eligibility={"notes": "Based on SECC / Awaas+ lists and housing-deprivation criteria; verify on official site."},
   documents=["Aadhaar", "Bank account details", "Job card (if applicable)"],
   benefits="Financial assistance for house construction (amount as per latest official notification).",
   procedure="Through Gram Panchayat / block office lists; track on pmayg.nic.in.",
   application_url="https://pmayg.nic.in/", source_url="https://pmayg.nic.in/"),
 dict(slug="pm-awas-urban", name="PM Awas Yojana – Urban", hindi_name="प्रधानमंत्री आवास योजना – शहरी",
   description="Housing assistance / interest subsidy for eligible urban households."+NOTE,
   department="Ministry of Housing and Urban Affairs", level="central", states=["ALL"], category="housing",
   eligibility={"notes": "Income-category based (EWS/LIG/MIG as notified); verify current guidelines on official site."},
   documents=["Aadhaar", "Income proof", "Bank account details"],
   benefits="Assistance/subsidy as per component and latest guidelines (verify on official site).",
   procedure="Apply/check via pmaymis.gov.in or urban local body / CSC.",
   application_url="https://pmaymis.gov.in/", source_url="https://pmaymis.gov.in/"),
 dict(slug="up-old-age-pension", name="UP Old Age Pension (Vriddha Pension)", hindi_name="उत्तर प्रदेश वृद्धावस्था पेंशन",
   description="Monthly pension for eligible elderly residents of Uttar Pradesh."+NOTE,
   department="Department of Social Welfare, Government of UP", level="state", states=["Uttar Pradesh"], category="pension",
   eligibility={"age_min": 60, "state": "Uttar Pradesh", "notes": "Age and income criteria as per UP government rules — a 58-year-old would generally be below the usual 60-year threshold; verify current rules on sspy-up.gov.in."},
   documents=["Aadhaar", "Age proof", "Income certificate", "Bank account details", "Photo"],
   benefits="Monthly pension (amount as per latest UP government notification — verify on official site).",
   procedure="Apply online on sspy-up.gov.in or via CSC / district social welfare office.",
   application_url="https://sspy-up.gov.in/", source_url="https://sspy-up.gov.in/"),
 dict(slug="pm-ujjwala", name="PM Ujjwala Yojana", hindi_name="प्रधानमंत्री उज्ज्वला योजना",
   description="LPG connection support for eligible households, in the name of an adult woman."+NOTE,
   department="Ministry of Petroleum & Natural Gas", level="central", states=["ALL"], category="energy",
   eligibility={"gender": ["female"], "notes": "Eligible household categories as notified; verify on pmuy.gov.in."},
   documents=["Aadhaar", "Ration card", "Bank account details", "Address proof"],
   benefits="Support for a new LPG connection (as per latest official notification).",
   procedure="Apply via pmuy.gov.in or nearest LPG distributor.",
   application_url="https://pmuy.gov.in/", source_url="https://pmuy.gov.in/"),
 dict(slug="sukanya-samriddhi", name="Sukanya Samriddhi Yojana", hindi_name="सुकन्या समृद्धि योजना",
   description="Small savings scheme for a girl child's future, opened by parent/guardian."+NOTE,
   department="Ministry of Finance / India Post & banks", level="central", states=["ALL"], category="savings",
   eligibility={"gender": ["female"], "age_max": 10, "notes": "Account for a girl child below the notified age limit; verify on india.gov.in / post office."},
   documents=["Girl child's birth certificate", "Guardian ID and address proof"],
   benefits="Interest-bearing savings account (rate as notified each quarter).",
   procedure="Open at post office or authorised bank branch.",
   application_url="https://www.india.gov.in/", source_url="https://www.india.gov.in/"),
 dict(slug="myscheme-discovery", name="myScheme – Scheme Discovery Portal", hindi_name="माई-स्कीम पोर्टल",
   description="Official Government of India portal to discover schemes by profile and eligibility."+NOTE,
   department="Digital India Corporation / MeitY", level="central", states=["ALL"], category="discovery",
   eligibility={"notes": "Discovery portal for many central/state schemes."},
   documents=[],
   benefits="Find schemes matching your profile with official application links.",
   procedure="Visit myscheme.gov.in and answer profile questions.",
   application_url="https://www.myscheme.gov.in/", source_url="https://www.myscheme.gov.in/"),
]

SOURCES = [
 ("myScheme", "https://www.myscheme.gov.in/"), ("UMANG", "https://web.umang.gov.in/"),
 ("DigiLocker", "https://www.digilocker.gov.in/"), ("India.gov.in", "https://www.india.gov.in/"),
 ("UP Government", "https://up.gov.in/"), ("PM-KISAN", "https://pmkisan.gov.in/"),
 ("PM-JAY", "https://pmjay.gov.in/"), ("UP Pension (SSPY)", "https://sspy-up.gov.in/"),
]

def seed(db=None):
    own = db is None
    db = db or Session()
    try:
        for s in SCHEMES:
            if db.query(Scheme).filter_by(slug=s["slug"]).first(): continue
            db.add(Scheme(slug=s["slug"], name=s["name"], hindi_name=s["hindi_name"],
                description=s["description"], department=s["department"], level=s["level"],
                states_json=json.dumps(s["states"]), category=s["category"],
                eligibility_json=json.dumps(s["eligibility"], ensure_ascii=False),
                documents_json=json.dumps(s["documents"], ensure_ascii=False),
                benefits=s["benefits"], procedure=s["procedure"],
                application_url=s["application_url"], source_url=s["source_url"],
                last_verified=SEED_DATE, verification_status="needs_reverification"))
        for name, url in SOURCES:
            if not db.query(Source).filter_by(url=url).first():
                db.add(Source(name=name, url=url))
        db.commit()
    finally:
        if own: db.close()
