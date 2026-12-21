import re
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

MEDICAL_NOTE = (
    "Note: This information is for educational and screening support only and is not a "
    "medical diagnosis. Please consult a qualified physician or nephrologist for personal medical advice."
)

# Structured clinical knowledge base covering common patient & visitor questions about CKD
KNOWLEDGE_BASE = [
    {
        "id": "what_is_ckd",
        "keywords": ["what is ckd", "chronic kidney disease", "kidney failure", "what do kidneys do", "renal disease", "meaning of ckd"],
        "samples": [
            "What is chronic kidney disease?",
            "Explain CKD and what kidneys do",
            "What happens when kidneys are damaged?"
        ],
        "answer": (
            "**Chronic Kidney Disease (CKD)** is a long-term condition where the kidneys gradually lose their ability "
            "to filter waste products, toxins, and excess fluids from the blood (typically over 3 months or longer).\n\n"
            "**What healthy kidneys do:**\n"
            "- Filter waste and extra water to make urine\n"
            "- Balance minerals like sodium, potassium, and calcium\n"
            "- Help control blood pressure and support red blood cell production\n\n"
            "Because early CKD often causes no symptoms, routine blood and urine tests are essential for early detection."
        ),
        "suggestions": ["Early symptoms of CKD", "What are the 5 stages?", "How is CKD diagnosed?"]
    },
    {
        "id": "stages",
        "keywords": ["stage", "stages", "stage 1", "stage 2", "stage 3", "stage 4", "stage 5", "egfr", "gfr", "end stage"],
        "samples": [
            "What are the 5 stages of chronic kidney disease?",
            "Explain CKD stages by eGFR",
            "What does stage 3 kidney disease mean?"
        ],
        "answer": (
            "Chronic Kidney Disease is grouped into **5 stages** based on estimated Glomerular Filtration Rate (**eGFR**):\n\n"
            "- **Stage 1 (eGFR 90+):** Mild kidney damage with normal filtering; usually no symptoms.\n"
            "- **Stage 2 (eGFR 60–89):** Mild loss of kidney function; typically symptom-free.\n"
            "- **Stage 3 (eGFR 30–59):** Moderate loss; fatigue, mild swelling, or urination changes may start.\n"
            "- **Stage 4 (eGFR 15–29):** Severe loss; close care with a nephrologist is needed.\n"
            "- **Stage 5 (eGFR below 15):** Kidney failure; dialysis or a kidney transplant is usually required.\n\n"
            "Early management in Stages 1–3 can significantly slow progression."
        ),
        "suggestions": ["Can CKD be reversed or slowed?", "Best diet for kidney health", "When to see a doctor"]
    },
    {
        "id": "symptoms",
        "keywords": ["symptom", "symptoms", "warning sign", "signs", "fatigue", "tired", "swelling", "edema", "foamy", "urine", "itchy", "puffy", "nausea", "appetite"],
        "samples": [
            "What are the early symptoms of kidney disease?",
            "Signs and warning symptoms of CKD",
            "Why do I have foamy urine or swollen feet?"
        ],
        "answer": (
            "Early-stage CKD often has few or no symptoms. As kidney function declines, common warning signs include:\n\n"
            "- **Persistent fatigue & weakness** (often due to anemia from low hemoglobin)\n"
            "- **Swelling (edema)** in ankles, feet, legs, or puffiness around the eyes\n"
            "- **Urination changes:** Foamy or bubbly urine (protein leakage), frequent nighttime urination, or blood in urine\n"
            "- **Dry, itchy skin**, muscle cramps, or poor appetite with a metallic taste\n"
            "- **Shortness of breath** or rising blood pressure\n\n"
            "If you notice these symptoms, please schedule a medical checkup for blood and urine tests."
        ),
        "suggestions": ["Which tests confirm CKD?", "When should I see a doctor?", "Try CKD Predictor"]
    },
    {
        "id": "causes_risks",
        "keywords": ["cause", "causes", "risk", "risks", "why does ckd happen", "hypertension", "diabetes", "painkiller", "nsaid", "ibuprofen", "family history", "smoking", "obesity"],
        "samples": [
            "What causes chronic kidney disease?",
            "Main risk factors for kidney disease",
            "Do diabetes and high blood pressure damage kidneys?"
        ],
        "answer": (
            "The most common causes and risk factors for Chronic Kidney Disease include:\n\n"
            "- **Diabetes Mellitus:** High blood sugar gradually damages tiny filtering blood vessels.\n"
            "- **High Blood Pressure (Hypertension):** Puts continuous strain on renal arteries and nephrons.\n"
            "- **Frequent Painkiller Use (NSAIDs):** Long-term use of ibuprofen, diclofenac, or naproxen can injure kidneys.\n"
            "- **Family History & Genetics:** Having relatives with kidney disease or polycystic kidney disease.\n"
            "- **Other factors:** Age 60+, obesity, heart disease, recurrent kidney infections, and smoking."
        ),
        "suggestions": ["How can I prevent CKD?", "Normal blood pressure target", "How is CKD diagnosed?"]
    },
    {
        "id": "diagnosis_tests",
        "keywords": ["diagnose", "diagnosis", "test", "tests", "blood test", "urine test", "verify", "how to find", "detect", "screening", "albumin", "creatinine", "urea", "specific gravity", "hemoglobin"],
        "samples": [
            "Which blood and urine tests detect CKD?",
            "How do doctors diagnose chronic kidney disease?",
            "What lab tests are needed to check kidney health?"
        ],
        "answer": (
            "Doctors typically verify kidney health using simple blood and urine tests:\n\n"
            "**Blood Tests:**\n"
            "- **Serum Creatinine & eGFR:** Measures waste filtering speed (Normal Creatinine: **0.6–1.2 mg/dL**).\n"
            "- **Blood Urea:** Checks nitrogen waste cleared by kidneys (Normal: **10–50 mg/dL**).\n"
            "- **Hemoglobin:** Checks for kidney-related anemia (Normal: **12.0–17.5 g/dL**).\n\n"
            "**Urine Tests:**\n"
            "- **Urine Albumin (Protein):** Detects protein leakage through damaged filters (Normal: **0**).\n"
            "- **Urine Specific Gravity:** Evaluates urine concentration ability (Normal: **1.015–1.025**).\n\n"
            "If you have your lab report ready, you can enter these values on our **CKD Predictor** page."
        ),
        "suggestions": ["Explain Serum Creatinine", "Explain Specific Gravity", "How to use CKD Predictor"]
    },
    {
        "id": "creatinine",
        "keywords": ["creatinine", "serum creatinine", "sc", "high creatinine"],
        "samples": [
            "What is a normal serum creatinine level?",
            "My serum creatinine is high, what does it mean?",
            "Explain creatinine in kidney disease"
        ],
        "answer": (
            "**Serum Creatinine** is a normal muscle waste product filtered out of the blood by the kidneys.\n\n"
            "- **Typical Reference Range:** **0.6 – 1.2 mg/dL** (may vary slightly by age, sex, and muscle mass).\n"
            "- **When elevated:** Higher values mean the kidneys may be filtering waste more slowly than normal, though temporary dehydration or intense exercise can also raise creatinine slightly.\n\n"
            "A doctor usually evaluates creatinine alongside **eGFR**, **urine albumin**, and repeat testing over time."
        ),
        "suggestions": ["What is eGFR?", "Explain Blood Urea", "How to lower creatinine naturally?"]
    },
    {
        "id": "hemoglobin",
        "keywords": ["hemoglobin", "hemo", "hb", "anemia", "low blood"],
        "samples": [
            "Why does hemoglobin drop in kidney disease?",
            "Normal hemoglobin range for CKD screening",
            "Connection between anemia and kidneys"
        ],
        "answer": (
            "**Hemoglobin** carries oxygen in your red blood cells. Healthy kidneys produce a hormone called **erythropoietin (EPO)** that signals bone marrow to make red blood cells.\n\n"
            "- **Normal Range:** Generally **12.0 – 17.5 g/dL**.\n"
            "- **Why it matters in CKD:** When kidney function decreases, EPO production drops, often leading to **anemia** (low hemoglobin) and fatigue."
        ),
        "suggestions": ["Symptoms of CKD", "Explain Urine Specific Gravity", "Diet tips for kidney health"]
    },
    {
        "id": "specific_gravity",
        "keywords": ["specific gravity", "sg", "urine concentration", "dilute urine", "1.005", "1.010", "1.015", "1.020", "1.025"],
        "samples": [
            "What is urine specific gravity?",
            "What does low specific gravity 1.010 mean?",
            "Normal urine specific gravity range"
        ],
        "answer": (
            "**Urine Specific Gravity** measures how well your kidneys concentrate urine compared to pure water.\n\n"
            "- **Normal Range:** **1.015 – 1.025**.\n"
            "- **Lower readings (1.005 – 1.010):** Persistently dilute urine can mean the kidney tubules are less able to concentrate urine (though drinking a lot of water right before a test can also lower it temporarily)."
        ),
        "suggestions": ["What is Urine Albumin?", "Which tests detect CKD?", "Open CKD Predictor"]
    },
    {
        "id": "albumin_urea",
        "keywords": ["albumin", "protein", "proteinuria", "urine protein", "blood urea", "urea", "bun", "bu"],
        "samples": [
            "What does albumin in urine mean?",
            "Explain blood urea level and proteinuria",
            "Normal urine albumin and blood urea"
        ],
        "answer": (
            "- **Urine Albumin (Protein):** Healthy kidneys keep albumin inside the blood. Detecting albumin (levels 1+ to 5+) in urine is one of the earliest signs of kidney filter stress.\n"
            "- **Blood Urea:** Urea is a waste product from protein breakdown (typical range **10–50 mg/dL**). Rising levels can happen when kidney filtration slows or during dehydration."
        ),
        "suggestions": ["Explain Serum Creatinine", "Prevention & diet tips", "When to consult a doctor"]
    },
    {
        "id": "prevention_diet",
        "keywords": ["prevent", "prevention", "precaution", "precautions", "diet", "food", "eat", "avoid", "water", "hydrate", "hydration", "salt", "sodium", "potassium", "exercise", "lifestyle"],
        "samples": [
            "How can I prevent chronic kidney disease?",
            "What foods should I eat or avoid for healthy kidneys?",
            "How much water should a kidney patient drink?"
        ],
        "answer": (
            "Key precautions and healthy habits to protect your kidneys:\n\n"
            "- **Control Blood Pressure & Blood Sugar:** Keep BP under target (< 130/80 mmHg) and manage diabetes carefully.\n"
            "- **Reduce Salt & Processed Foods:** Aim for lower sodium intake to ease strain on kidney blood vessels.\n"
            "- **Avoid Overusing Painkillers:** Limit frequent NSAIDs (like ibuprofen) unless prescribed by a doctor.\n"
            "- **Stay Appropriately Hydrated:** Drink clean water regularly (note: people with Stage 4–5 CKD or swelling should follow their doctor's specific fluid/potassium/protein limits).\n"
            "- **Stay Active & Quit Smoking:** 30 minutes of daily walking and avoiding tobacco preserve renal blood flow."
        ),
        "suggestions": ["Foods high in potassium to watch", "Can CKD be cured?", "When to see a doctor"]
    },
    {
        "id": "treatment_cure",
        "keywords": ["cure", "cured", "reverse", "reversible", "treat", "treatment", "medicine", "medication", "dialysis", "transplant", "manage", "slow down"],
        "samples": [
            "Can chronic kidney disease be cured or reversed?",
            "What are the treatments for CKD?",
            "When is dialysis needed?"
        ],
        "answer": (
            "While established **chronic** kidney scarring generally cannot be fully reversed, **CKD progression can often be slowed or stabilized**—especially when detected early.\n\n"
            "**Standard medical management includes:**\n"
            "- Treating root causes (blood pressure control, diabetes management)\n"
            "- Physician-prescribed kidney-protective medications when appropriate\n"
            "- Tailored nutrition (sodium, protein, potassium, and phosphorus guidance)\n"
            "- In advanced **Stage 5** kidney failure, **dialysis** or a **kidney transplant** replaces lost filtering function."
        ),
        "suggestions": ["What are the 5 stages?", "Diet & precautions", "When to consult a doctor"]
    },
    {
        "id": "doctor_emergency",
        "keywords": ["doctor", "consult", "nephrologist", "emergency", "urgent", "hospital", "when to see", "chest pain", "breath"],
        "samples": [
            "When should I consult a doctor or nephrologist?",
            "What are emergency signs of kidney problems?",
            "Should I see a specialist for my test results?"
        ],
        "answer": (
            "You should **consult a doctor or nephrologist** promptly if:\n\n"
            "- Your screening result shows **CKD Detected** or elevated creatinine/albumin\n"
            "- You have persistent ankle/foot swelling, eye puffiness, or foamy/bloody urine\n"
            "- You have diabetes or high blood pressure that is hard to control\n\n"
            "**Seek urgent medical care** right away for sudden inability to urinate, chest pain, severe shortness of breath, or confusion."
        ),
        "suggestions": ["Open CKD Predictor", "Which tests confirm CKD?", "Prevention tips"]
    },
    {
        "id": "use_portal",
        "keywords": ["predictor", "how to use", "website", "portal", "login", "signup", "sign up", "register", "pdf", "report", "dashboard", "result"],
        "samples": [
            "How do I use the CKD predictor on this website?",
            "Why do I need to sign in to predict?",
            "How do I download my PDF screening report?"
        ],
        "answer": (
            "Using the **KidneyCare Screening Portal** is simple:\n\n"
            "1. **Create an Account / Sign In:** Go to **Sign Up** or **Login** with your email and password.\n"
            "2. **Open CKD Predictor:** Enter the patient's routine blood, urine, and blood pressure values.\n"
            "3. **View Screening Result:** You will see **CKD Detected** or **CKD Not Detected**, the estimated risk probability, and the key measurements that influenced the result.\n"
            "4. **Download Report & Track History:** Click **Download PDF Summary** on the result card, or review saved screenings anytime on the **Dashboard**."
        ),
        "suggestions": ["Which lab values do I need?", "What is CKD?", "Early symptoms"]
    }
]


class KidneyChatbot:
    def __init__(self):
        self.corpus = []
        self.corpus_topic_idx = []
        for idx, item in enumerate(KNOWLEDGE_BASE):
            for s in item["samples"]:
                self.corpus.append(s.lower())
                self.corpus_topic_idx.append(idx)
            # Also index combined keywords phrase for matching
            self.corpus.append(" ".join(item["keywords"]))
            self.corpus_topic_idx.append(idx)

        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
        self.tfidf_matrix = self.vectorizer.fit_transform(self.corpus)

    def _extract_lab_context(self, text_lower):
        """
        Detects if a user mentioned specific numeric lab readings (creatinine, hemoglobin,
        specific gravity, eGFR, blood urea) and returns helpful reference context.
        """
        notes = []

        m_sc = re.search(r"(?:creatinine|sc)\s*(?:is|of|=|:|around)?\s*(\d+(?:\.\d+)?)", text_lower)
        if m_sc:
            val = float(m_sc.group(1))
            if val > 1.2:
                notes.append(
                    f"You mentioned a **Serum Creatinine of {val} mg/dL**, which is above the typical adult reference range (0.6–1.2 mg/dL). "
                    "A doctor should evaluate this with an eGFR calculation and repeat testing."
                )
            elif val >= 0.6:
                notes.append(
                    f"You mentioned a **Serum Creatinine of {val} mg/dL**, which falls within the typical reference range (0.6–1.2 mg/dL)."
                )

        m_hemo = re.search(r"(?:hemoglobin|hemo|hb)\s*(?:is|of|=|:|around)?\s*(\d+(?:\.\d+)?)", text_lower)
        if m_hemo:
            val = float(m_hemo.group(1))
            if val < 12.0:
                notes.append(
                    f"You mentioned a **Hemoglobin of {val} g/dL**, which is below the typical reference range (12.0–17.5 g/dL) and may indicate anemia."
                )
            elif val <= 17.5:
                notes.append(
                    f"You mentioned a **Hemoglobin of {val} g/dL**, which is within the typical normal range (12.0–17.5 g/dL)."
                )

        m_sg = re.search(r"(?:specific gravity|sg)\s*(?:is|of|=|:|around)?\s*(1\.\d+)", text_lower)
        if m_sg:
            val = float(m_sg.group(1))
            if val < 1.015:
                notes.append(
                    f"A **Urine Specific Gravity of {val:.3f}** is lower/more dilute than the typical range (1.015–1.025)."
                )
            elif val <= 1.025:
                notes.append(
                    f"A **Urine Specific Gravity of {val:.3f}** is within the typical concentrating range (1.015–1.025)."
                )

        m_egfr = re.search(r"(?:egfr|gfr)\s*(?:is|of|=|:|around)?\s*(\d+(?:\.\d+)?)", text_lower)
        if m_egfr:
            val = float(m_egfr.group(1))
            if val >= 90:
                stage_note = "90+ (normal/Stage 1 range depending on urine protein)"
            elif val >= 60:
                stage_note = "60–89 (mildly reduced / Stage 2 range if kidney markers exist)"
            elif val >= 30:
                stage_note = "30–59 (moderate reduction / Stage 3 range)"
            elif val >= 15:
                stage_note = "15–29 (severe reduction / Stage 4 range)"
            else:
                stage_note = "below 15 (Stage 5 kidney failure range — urgent nephrology care needed)"
            notes.append(f"An **eGFR of {val:.0f}** falls in the **{stage_note}**.")

        return notes

    def respond(self, message):
        if not message or not str(message).strip():
            return {
                "reply": "Please type a question about Chronic Kidney Disease, symptoms, lab tests, or precautions.",
                "suggestions": ["What is CKD?", "Early symptoms", "Which tests detect CKD?"]
            }

        raw = str(message).strip()
        text = raw.lower()

        # 1. Handle greetings cleanly
        if re.fullmatch(r"(hi|hello|hey|good morning|good afternoon|good evening|hii+|hola)[!.\s]*", text):
            return {
                "reply": (
                    "Hello! I am the **KidneyCare Assistant**. I can answer questions about Chronic Kidney Disease, "
                    "early symptoms, causes, blood & urine test values, kidney-healthy diet/precautions, and how to use our CKD Predictor.\n\n"
                    "How can I help you today?"
                ),
                "suggestions": ["What is CKD?", "Early symptoms of CKD", "Which tests detect CKD?", "Prevention tips"]
            }

        if re.fullmatch(r"(thanks|thank you|thx|ok|okay|bye|goodbye)[!.\s]*", text):
            return {
                "reply": "You're welcome! Wishing you good kidney health. Feel free to ask any time or try the CKD Predictor if you have lab results.",
                "suggestions": ["Prevention tips", "Open CKD Predictor"]
            }

        # 2. Check for specific lab values mentioned in the question
        lab_notes = self._extract_lab_context(text)

        # 3. Score topics by keyword matches + TF-IDF cosine similarity
        query_vec = self.vectorizer.transform([text])
        sims = cosine_similarity(query_vec, self.tfidf_matrix)[0]

        topic_scores = np.zeros(len(KNOWLEDGE_BASE))
        for doc_idx, sim_score in enumerate(sims):
            t_idx = self.corpus_topic_idx[doc_idx]
            if sim_score > topic_scores[t_idx]:
                topic_scores[t_idx] = sim_score

        for idx, item in enumerate(KNOWLEDGE_BASE):
            kw_hits = 0
            for kw in item["keywords"]:
                if kw in text:
                    kw_hits += 1.0 if len(kw.split()) > 1 else 0.55
            topic_scores[idx] += kw_hits

        # Rank topics
        ranked = sorted(range(len(KNOWLEDGE_BASE)), key=lambda i: topic_scores[i], reverse=True)
        best_idx = ranked[0]
        best_score = topic_scores[best_idx]

        # If neither lab values nor any CKD topic matched reasonably
        if best_score < 0.22 and not lab_notes:
            return {
                "reply": (
                    "I specialize in **Chronic Kidney Disease (CKD)** questions—such as symptoms, risk factors, "
                    "blood/urine test meanings (Creatinine, Hemoglobin, Specific Gravity, Albumin, eGFR), "
                    "diet & prevention tips, and using this screening portal.\n\n"
                    "Could you rephrase your question or choose one of the topics below?"
                ),
                "suggestions": ["What is CKD?", "Early symptoms", "Normal Creatinine & Hemoglobin", "Diet & precautions"]
            }

        parts = []
        if lab_notes:
            parts.append("\n".join(lab_notes))

        if best_score >= 0.22:
            primary = KNOWLEDGE_BASE[best_idx]
            parts.append(primary["answer"])
            suggestions = primary["suggestions"]

            # Include second strongly matching topic for multi-part questions
            if len(ranked) > 1 and topic_scores[ranked[1]] >= 0.85 and ranked[1] != best_idx:
                secondary = KNOWLEDGE_BASE[ranked[1]]
                parts.append(secondary["answer"])
        else:
            suggestions = ["Which tests detect CKD?", "When to see a doctor", "How to use CKD Predictor"]

        parts.append(f"_{MEDICAL_NOTE}_")
        return {
            "reply": "\n\n".join(parts),
            "suggestions": suggestions
        }


kidney_chatbot = KidneyChatbot()
