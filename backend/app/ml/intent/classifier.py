import os
import json
import math
import re
from typing import Dict, Any, List, Tuple, Optional


EMERGENCY_KEYWORDS = [
    # Hindi
    "सीने में दर्द", "छाती में दर्द", "दिल का दौरा", "बेहोश", "सांस नहीं आ रही", "दम घुट",
    "बहुत खून बह", "एक्सीडेंट", "गंभीर चोट", "स्ट्रोक", "लकवा", "अचानक गिर", "दौरा पड़",
    # English
    "chest pain", "heart attack", "unconscious", "cannot breathe", "difficulty breathing",
    "heavy bleeding", "profuse bleeding", "accident", "trauma", "stroke", "paralysis",
    "collapsed", "emergency", "ambulance", "choking",
]


class BilingualIntentClassifier:
    def __init__(self):
        self.vocab: Dict[str, int] = {}
        self.classes: List[str] = []
        self.class_priors: Dict[str, float] = {}
        self.word_probs: Dict[str, Dict[str, float]] = {}
        self.examples: List[Dict[str, Any]] = []
        self.is_trained = False

    def tokenize(self, text: str) -> List[str]:
        cleaned = re.sub(r"[^\w\s\u0900-\u097F]", " ", text.lower()).strip()
        tokens = cleaned.split()
        # Add character bi-grams for better Devanagari morphology matching
        char_ngrams = []
        for word in tokens:
            if len(word) >= 3:
                for i in range(len(word) - 2):
                    char_ngrams.append(f"##{word[i:i+3]}")
        return tokens + char_ngrams

    def train(self, examples: List[Dict[str, Any]]):
        self.examples = examples
        doc_count = len(examples)
        class_docs: Dict[str, List[List[str]]] = {}
        vocab_counts: Dict[str, int] = {}

        for ex in examples:
            cls = ex["intent"]
            tokens = self.tokenize(ex["text"])
            class_docs.setdefault(cls, []).append(tokens)
            for tok in set(tokens):
                vocab_counts[tok] = vocab_counts.get(tok, 0) + 1

        self.vocab = {tok: idx for idx, tok in enumerate(vocab_counts.keys())}
        self.classes = list(class_docs.keys())

        # Compute log priors
        self.class_priors = {
            cls: math.log(len(docs) / doc_count) for cls, docs in class_docs.items()
        }

        # Compute word likelihoods with Laplace smoothing
        vocab_size = len(self.vocab)
        self.word_probs = {}

        for cls, docs in class_docs.items():
            total_tokens = sum(len(d) for d in docs)
            token_freqs: Dict[str, int] = {}
            for d in docs:
                for tok in d:
                    token_freqs[tok] = token_freqs.get(tok, 0) + 1

            self.word_probs[cls] = {}
            denominator = total_tokens + vocab_size
            for tok in self.vocab:
                count = token_freqs.get(tok, 0)
                self.word_probs[cls][tok] = math.log((count + 1) / denominator)

        self.is_trained = True

    def predict(self, text: str) -> Tuple[str, Optional[str], Optional[str], float, bool]:
        """
        Returns: (intent, suggested_specialty, suggested_service, confidence, is_emergency)
        """
        lower_text = text.lower()

        # Step 1: Emergency Escalation Rule (Priority 1 clinical safety)
        for kw in EMERGENCY_KEYWORDS:
            if kw in lower_text:
                return "emergency", "cardiology" if "chest" in lower_text or "सीने" in lower_text else "orthopedics", None, 1.0, True

        if not self.is_trained:
            self._load_default_training()

        tokens = self.tokenize(text)
        scores: Dict[str, float] = {}

        for cls in self.classes:
            score = self.class_priors[cls]
            for tok in tokens:
                if tok in self.vocab:
                    score += self.word_probs[cls][tok]
            scores[cls] = score

        # Softmax normalization for probabilities
        max_score = max(scores.values())
        exp_scores = {cls: math.exp(score - max_score) for cls, score in scores.items()}
        sum_exp = sum(exp_scores.values())
        probs = {cls: exp_scores[cls] / sum_exp for cls in self.classes}

        best_intent = max(probs, key=probs.get)
        confidence = probs[best_intent]

        # Step 2: Unclear input threshold check
        if confidence < 0.40:
            return "unclear", None, None, confidence, False

        # Step 3: Match specialty & service code based on semantic tokens
        specialty = None
        service_code = None

        if any(w in lower_text for w in ("knee", "घुटन", "हड्डी", "joint", "ortho", "जोड़")):
            specialty = "orthopedics"
            service_code = "ORTHO-TKR" if any(w in lower_text for w in ("replacement", "बदल", "सर्जरी", "ऑपरेशन", "खर्च")) else "ORTHO-CONSULT"
        elif any(w in lower_text for w in ("cataract", "मोतियाबिंद", "eye", "आँख", "धुंधला", "vision")):
            specialty = "ophthalmology"
            service_code = "EYE-CATARACT-PHACO"
        elif any(w in lower_text for w in ("mri", "एमआरआई", "scan", "स्कैन", "xray", "एक्स-रे")):
            specialty = "radiology"
            service_code = "DIAG-MRI-KNEE"
        elif any(w in lower_text for w in ("blood test", "cbc", "खून", "सीबीसी", "जांच", "रक्त")):
            specialty = "pathology"
            service_code = "DIAG-CBC"
        elif any(w in lower_text for w in ("gallbladder", "पथरी", "stone", "गॉलब्लैडर", "हर्निया", "appendix")):
            specialty = "general_surgery"
            service_code = "SURG-LAP-CHOLE"

        return best_intent, specialty, service_code, round(confidence, 2), False

    def _load_default_training(self):
        current_dir = os.path.dirname(__file__)
        hi_path = os.path.join(current_dir, "examples_hi.json")
        en_path = os.path.join(current_dir, "examples_en.json")
        examples = []
        if os.path.exists(hi_path):
            with open(hi_path, "r", encoding="utf-8") as f:
                examples.extend(json.load(f))
        if os.path.exists(en_path):
            with open(en_path, "r", encoding="utf-8") as f:
                examples.extend(json.load(f))
        if examples:
            self.train(examples)


# Global trained singleton
intent_classifier = BilingualIntentClassifier()
intent_classifier._load_default_training()
