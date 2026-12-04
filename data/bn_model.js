// Belief network parameters (edit these). See note inside.
const BN_MODEL = {
 "note": "ILLUSTRATIVE teaching model. Every probability below was set by hand for this prototype. None is from clinical data or the literature. Not validated, not for patient care.",
 "semantics": "Roots have a prior. Other nodes use a noisy-OR: P(true)=1-(1-leak)*product over TRUE parents of (1-p[parent]).",
 "nodes": [
  {
   "id": "nsaid",
   "label": "NSAID use",
   "group": "risk",
   "prior": 0.08
  },
  {
   "id": "aceiarb",
   "label": "ACE inhibitor or ARB",
   "group": "risk",
   "prior": 0.3
  },
  {
   "id": "ksparing",
   "label": "Potassium-sparing drug or supplement",
   "group": "risk",
   "prior": 0.06
  },
  {
   "id": "thiazide",
   "label": "Thiazide diuretic",
   "group": "risk",
   "prior": 0.12
  },
  {
   "id": "aminogly",
   "label": "Aminoglycoside antibiotic",
   "group": "risk",
   "prior": 0.01
  },
  {
   "id": "dehyd",
   "label": "Dehydration (vomiting, diarrhoea)",
   "group": "risk",
   "prior": 0.03
  },
  {
   "id": "ckd",
   "label": "Chronic kidney disease",
   "group": "risk",
   "prior": 0.1
  },
  {
   "id": "diabetes",
   "label": "Diabetes",
   "group": "risk",
   "prior": 0.15
  },
  {
   "id": "hf",
   "label": "Heart failure",
   "group": "risk",
   "prior": 0.05
  },
  {
   "id": "aki",
   "label": "Acute kidney injury",
   "group": "problem",
   "parents": [
    "nsaid",
    "aceiarb",
    "aminogly",
    "dehyd",
    "ckd"
   ],
   "leak": 0.005,
   "p": {
    "nsaid": 0.3,
    "aceiarb": 0.08,
    "aminogly": 0.35,
    "dehyd": 0.4,
    "ckd": 0.12
   }
  },
  {
   "id": "hyperk",
   "label": "Hyperkalaemia",
   "group": "problem",
   "parents": [
    "aki",
    "aceiarb",
    "ksparing",
    "ckd"
   ],
   "leak": 0.01,
   "p": {
    "aki": 0.45,
    "aceiarb": 0.1,
    "ksparing": 0.3,
    "ckd": 0.12
   }
  },
  {
   "id": "hypona",
   "label": "Hyponatraemia",
   "group": "problem",
   "parents": [
    "thiazide",
    "hf"
   ],
   "leak": 0.01,
   "p": {
    "thiazide": 0.2,
    "hf": 0.15
   }
  },
  {
   "id": "anaemia",
   "label": "Anaemia",
   "group": "problem",
   "parents": [
    "ckd"
   ],
   "leak": 0.05,
   "p": {
    "ckd": 0.25
   }
  },
  {
   "id": "poorctl",
   "label": "Poor glycaemic control",
   "group": "problem",
   "parents": [
    "diabetes"
   ],
   "leak": 0.01,
   "p": {
    "diabetes": 0.45
   }
  },
  {
   "id": "o_creat",
   "label": "Creatinine above range",
   "group": "finding",
   "parents": [
    "aki",
    "ckd"
   ],
   "leak": 0.03,
   "p": {
    "aki": 0.92,
    "ckd": 0.55
   }
  },
  {
   "id": "o_k",
   "label": "Potassium above range",
   "group": "finding",
   "parents": [
    "hyperk"
   ],
   "leak": 0.02,
   "p": {
    "hyperk": 0.9
   }
  },
  {
   "id": "o_na",
   "label": "Sodium below range",
   "group": "finding",
   "parents": [
    "hypona"
   ],
   "leak": 0.02,
   "p": {
    "hypona": 0.92
   }
  },
  {
   "id": "o_hb",
   "label": "Hemoglobin below range",
   "group": "finding",
   "parents": [
    "anaemia"
   ],
   "leak": 0.03,
   "p": {
    "anaemia": 0.9
   }
  },
  {
   "id": "o_a1c",
   "label": "HbA1c above range",
   "group": "finding",
   "parents": [
    "poorctl"
   ],
   "leak": 0.04,
   "p": {
    "poorctl": 0.88
   }
  },
  {
   "id": "o_glu",
   "label": "Glucose above range",
   "group": "finding",
   "parents": [
    "poorctl"
   ],
   "leak": 0.08,
   "p": {
    "poorctl": 0.75
   }
  }
 ]
};
