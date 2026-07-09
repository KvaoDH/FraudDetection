from __future__ import annotations

import pickle
import re
import sys
from pathlib import Path
from typing import Any

import pandas as pd


# ---------------------------------------------------------------------------
# Standalone heuristic detectors (used by SpamPredictor and importable by
# other modules such as backend/predictor.py)
# ---------------------------------------------------------------------------

def detect_gibberish(text: str) -> dict:
    """Return {'is_gibberish': bool, 'score': int, 'reasons': [...]}."""
    text_lower = text.lower()
    words = text_lower.split()
    score = 0
    reasons: list[str] = []

    alpha_words = [re.sub(r"[^a-z]", "", w) for w in words]
    alpha_words = [w for w in alpha_words if w]

    if len(alpha_words) == 1 and len(alpha_words[0]) >= 8:
        score += 4
        reasons.append("single random string")

    for w in alpha_words:
        if len(w) >= 5:
            vowels = sum(1 for c in w if c in "aeiou")
            if vowels / len(w) < 0.15:
                score += 2
                reasons.append("low vowel ratio")

    for w in alpha_words:
        if len(set(w)) <= 3 and len(w) > 8:
            score += 2
            reasons.append("repeated pattern")

    if len(text_lower) > 5:
        unique_ratio = len(set(text_lower)) / len(text_lower)
        if unique_ratio < 0.15:
            score += 2
            reasons.append("low entropy")

    if re.search(r"(qwerty|asdf|zxcv|qazwsx)", text_lower):
        score += 3
        reasons.append("keyboard smash")

    return {"is_gibberish": score >= 4, "score": score, "reasons": reasons}


def detect_nonsense_words(text: str) -> dict:
    """Return {'has_nonsense': bool, 'score': int, 'reasons': [...]}."""
    words = text.lower().split()
    score = 0
    reasons: list[str] = []

    for w in words:
        clean_w = re.sub(r"[^a-z]", "", w)
        if len(clean_w) >= 6:
            vowels = sum(1 for c in clean_w if c in "aeiou")
            if vowels / len(clean_w) < 0.15:
                score += 2
                reasons.append("no vowel")
            if re.search(r"[bcdfghjklmnpqrstvwxyz]{5,}", clean_w):
                score += 3
                reasons.append("consonant chain")
            if re.fullmatch(r"(.)\1{3,}", clean_w):
                score += 3
                reasons.append("char repeat")

    return {"has_nonsense": score >= 3, "score": score, "reasons": reasons}


def detect_obfuscation(text: str) -> dict:
    """Return {'is_obfuscated': bool, 'score': int, 'reasons': [...]}."""
    score = 0
    reasons: list[str] = []

    if any(ord(c) > 127 for c in text):
        score += 2
        reasons.append("unicode obfuscation")

    if re.search(r"[a-z]\.\.[ a-z]", text):
        score += 2
        reasons.append("hidden url")

    return {"is_obfuscated": score >= 2, "score": score, "reasons": reasons}


def detect_punctuation_anomaly(text: str) -> dict:
    """Return {'has_anomaly': bool, 'score': int, 'reasons': [...]}."""
    score = 0
    reasons: list[str] = []

    excl = text.count("!")
    ques = text.count("?")
    if excl + ques > 5:
        score += 2
        reasons.append("excessive punctuation")

    caps_ratio = sum(1 for c in text if c.isupper()) / max(len(text), 1)
    if caps_ratio > 0.6 and len(text) > 10:
        score += 2
        reasons.append("ALL CAPS")

    return {"has_anomaly": score >= 2, "score": score, "reasons": reasons}


class SpamPredictor:
    def __init__(self) -> None:
        self.project_root = Path(__file__).resolve().parents[1]
        self.model = self._load_pickle("spam_model.pkl")
        self.vectorizer = self._load_pickle("vectorizer.pkl")
        self.examples_df = self._load_example_datasets()

    def _find_file(self, filename: str) -> Path:
        candidates = [
            self.project_root / "ml" / "models" / filename,  
            self.project_root / "ml" / filename,             
            self.project_root / filename,
            Path(__file__).resolve().parent / filename,
        ]

        for path in candidates:
            if path.exists():
                return path

        raise FileNotFoundError(f"Could not find required file: {filename}")

    def _load_pickle(self, filename: str) -> Any:
        path = self._find_file(filename)
        with open(path, "rb") as f:
            return pickle.load(f)

    def preprocess_text(self, text: str) -> str:
        text = str(text).lower()

        # Normalize common URLs/emails into readable tokens before cleaning
        text = re.sub(r"https?://", " http ", text)
        text = re.sub(r"www\.", " www ", text)
        text = re.sub(r"\S+@\S+", " emailaddress ", text)

        # Keep only letters, numbers, and spaces
        text = re.sub(r"[^a-z0-9 ]", " ", text)
        text = re.sub(r"\s+", " ", text).strip()

        return text

    def predict(self, message: str) -> dict:
        cleaned = self.preprocess_text(message)

        if not cleaned:
            raise ValueError("Message must not be empty after preprocessing.")

        features = self.vectorizer.transform([cleaned])

        raw_prediction = self.model.predict(features)[0]
        ml_prediction = self._normalize_prediction(raw_prediction)
        spam_probability = self._get_spam_probability(features, raw_prediction)

        phishing_score, phishing_flags = self._score_phishing_signals(message, cleaned)

        final_prediction, label, final_confidence = self._decide_final_result(
            ml_prediction=ml_prediction,
            spam_probability=spam_probability,
            phishing_score=phishing_score,
            phishing_flags=phishing_flags,
        )

        reasons = self._build_reasons(
            original_text=message,
            cleaned_text=cleaned,
            final_prediction=final_prediction,
            label=label,
            confidence=final_confidence,
            spam_probability=spam_probability,
            phishing_score=phishing_score,
            phishing_flags=phishing_flags,
        )

        return {
            "prediction": final_prediction,   # keep binary to avoid breaking frontend
            "label": label,
            "confidence": f"{final_confidence:.2f}",
            "reasons": reasons,
        }

    def _normalize_prediction(self, raw_prediction: Any) -> str:
        value = str(raw_prediction).strip().lower()

        if value in {"spam", "phishing", "phish", "malicious", "fraud", "1"}:
            return "spam"

        return "safe"

    def _get_spam_probability(self, features: Any, raw_prediction: Any) -> float:
        """
        Return probability that the message belongs to the suspicious/spam side.
        """
        if not hasattr(self.model, "predict_proba"):
            return 100.0 if self._normalize_prediction(raw_prediction) == "spam" else 0.0

        probabilities = self.model.predict_proba(features)[0]
        classes = [str(c).strip().lower() for c in self.model.classes_]

        # Prefer explicit suspicious class if available
        for suspicious_name in ("spam", "phishing", "phish", "fraud", "malicious", "1"):
            if suspicious_name in classes:
                idx = classes.index(suspicious_name)
                return float(probabilities[idx] * 100)

        # Fallback: if raw prediction is suspicious, return predicted class probability
        normalized = self._normalize_prediction(raw_prediction)
        if normalized == "spam":
            raw_value = str(raw_prediction).strip().lower()
            if raw_value in classes:
                return float(probabilities[classes.index(raw_value)] * 100)
            return float(max(probabilities) * 100)

        # Otherwise assume the highest probability belongs to safe side
        return float(100 - (max(probabilities) * 100))

    def _score_phishing_signals(self, original_text: str, cleaned_text: str) -> tuple[int, list[str]]:
        score = 0
        flags: list[str] = []

        patterns = [
            (
                "contains_link",
                r"(https?://|www\.|bit\.ly|tinyurl|t\.co|goo\.gl|qr code)",
                2,
                original_text,
                re.IGNORECASE,
            ),
            (
                "asks_credentials",
                r"\b(password|passcode|otp|pin|verification code|security code|login|sign in|credential|username)\b",
                3,
                cleaned_text,
                0,
            ),
            (
                "verification_language",
                r"\b(verify|confirm|validate|authenticate|reconfirm|check your identity|identity verification)\b",
                2,
                cleaned_text,
                0,
            ),
            (
                "account_or_finance_terms",
                r"\b(account|bank|wallet|paypal|payment|card|credit card|debit card|invoice|billing)\b",
                2,
                cleaned_text,
                0,
            ),
            (
                "threat_or_urgency",
                r"\b(urgent|immediately|now|asap|alert|action required|final notice|suspended|locked|disabled|restricted|expired|expire soon)\b",
                2,
                cleaned_text,
                0,
            ),
            (
                "call_to_action",
                r"\b(click|tap|open|download|visit|follow this link|confirm now|update now|log in now|signin now)\b",
                1,
                cleaned_text,
                0,
            ),
            (
                "money_or_reward_bait",
                r"\b(won|winner|prize|gift|reward|bonus|refund|cash|free money)\b",
                1,
                cleaned_text,
                0,
            ),
            (
                "impersonation_brand",
                r"\b(microsoft|apple|google|gmail|outlook|paypal|visa|mastercard|netflix|facebook|instagram|telegram|whatsapp|bank)\b",
                1,
                cleaned_text,
                0,
            ),
        ]

        for flag, pattern, weight, source_text, regex_flags in patterns:
            if re.search(pattern, source_text, regex_flags):
                score += weight
                flags.append(flag)

        # Strong combo bonuses
        if "contains_link" in flags and "asks_credentials" in flags:
            score += 2
            flags.append("link_plus_credentials")

        if "verification_language" in flags and "account_or_finance_terms" in flags:
            score += 1
            flags.append("verification_plus_account")

        if "threat_or_urgency" in flags and "call_to_action" in flags:
            score += 1
            flags.append("pressure_plus_action")

        # --- New heuristic detectors from spam_detection ---
        gibberish_result = detect_gibberish(original_text)
        if gibberish_result["is_gibberish"]:
            score += 2
            flags.append("gibberish_text")

        nonsense_result = detect_nonsense_words(original_text)
        if nonsense_result["has_nonsense"]:
            score += 2
            flags.append("nonsense_words")

        obfuscation_result = detect_obfuscation(original_text)
        if obfuscation_result["is_obfuscated"]:
            score += 2
            flags.append("text_obfuscation")

        punctuation_result = detect_punctuation_anomaly(original_text)
        if punctuation_result["has_anomaly"]:
            score += 1
            flags.append("punctuation_anomaly")

        # De-duplicate while keeping order
        seen = set()
        ordered_flags = []
        for flag in flags:
            if flag not in seen:
                seen.add(flag)
                ordered_flags.append(flag)

        return score, ordered_flags

    def _decide_final_result(
        self,
        ml_prediction: str,
        spam_probability: float,
        phishing_score: int,
        phishing_flags: list[str],
    ) -> tuple[str, str, float]:
        """
        Keep output binary ('spam' / 'safe') so current backend/frontend contract does not break,
        but use label to distinguish phishing/account scam from generic spam.
        """
        # High-confidence phishing/account takeover style
        if phishing_score >= 6:
            confidence = max(spam_probability, min(98.0, 65.0 + phishing_score * 4.5))
            return "spam", "Phishing / Account Scam Risk", confidence

        # Medium phishing-like: enough signals + at least some ML suspicion
        if phishing_score >= 4 and (spam_probability >= 35.0 or ml_prediction == "spam"):
            confidence = max(spam_probability, min(95.0, 58.0 + phishing_score * 5.0))
            return "spam", "Phishing / Account Scam Risk", confidence

        # Generic suspicious spam from ML even if not clearly phishing
        if ml_prediction == "spam" and spam_probability >= 55.0:
            confidence = max(spam_probability, 55.0)
            return "spam", "Suspicious Spam / Medium Risk", confidence

        # Mild phishing indicators with weaker ML support
        if phishing_score >= 3 and spam_probability >= 25.0:
            confidence = max(spam_probability, 50.0 + phishing_score * 4.0)
            return "spam", "Suspicious Spam / Medium Risk", confidence

        # Otherwise safe
        safe_confidence = max(55.0, 100.0 - max(spam_probability, phishing_score * 8.0))
        return "safe", "Normal / Low Risk", safe_confidence

    def _build_reasons(
        self,
        original_text: str,
        cleaned_text: str,
        final_prediction: str,
        label: str,
        confidence: float,
        spam_probability: float,
        phishing_score: int,
        phishing_flags: list[str],
    ) -> list[str]:
        reasons: list[str] = []

        keyword_hits = re.findall(
            r"\b(urgent|verify|password|otp|login|signin|account|bank|wallet|paypal|confirm|click|download|locked|suspended|alert|invoice|refund)\b",
            cleaned_text,
        )
        unique_keywords = sorted(set(keyword_hits))

        if final_prediction == "spam":
            if label == "Phishing / Account Scam Risk":
                if "contains_link" in phishing_flags:
                    reasons.append("The message contains a link or link-like pattern often used in phishing.")
                if "asks_credentials" in phishing_flags:
                    reasons.append("The text asks for login details, password, OTP, PIN, or similar credentials.")
                if "verification_language" in phishing_flags:
                    reasons.append("The message pushes identity or account verification.")
                if "account_or_finance_terms" in phishing_flags:
                    reasons.append("The wording targets an account, wallet, bank, card, or payment context.")
                if "threat_or_urgency" in phishing_flags:
                    reasons.append("The message uses urgency, fear, or account restriction language.")
                if "call_to_action" in phishing_flags:
                    reasons.append("The text pushes the user to click, open, confirm, or act immediately.")

                if "gibberish_text" in phishing_flags:
                    reasons.append("The message contains gibberish or random character sequences.")
                if "nonsense_words" in phishing_flags:
                    reasons.append("The text contains nonsensical or fake words.")
                if "text_obfuscation" in phishing_flags:
                    reasons.append("Obfuscation tricks detected (leet-speak, invisible chars, homoglyphs, etc.).")
                if "punctuation_anomaly" in phishing_flags:
                    reasons.append("Abnormal punctuation patterns detected (excessive marks, ALL CAPS, etc.).")

                if unique_keywords:
                    reasons.append(
                        f"Detected high-risk keywords: {', '.join(unique_keywords[:6])}."
                    )

                reasons.append(
                    f"Combined phishing risk score is {phishing_score}, with overall confidence {confidence:.2f}%."
                )

            else:
                reasons.append(
                    "The model matched the text to suspicious spam-like patterns, even though it is less clearly account-focused."
                )

                if "money_or_reward_bait" in phishing_flags:
                    reasons.append("The wording includes bait such as reward, refund, bonus, or prize language.")

                if "gibberish_text" in phishing_flags:
                    reasons.append("The message contains gibberish or random character sequences.")
                if "nonsense_words" in phishing_flags:
                    reasons.append("The text contains nonsensical or fake words.")
                if "text_obfuscation" in phishing_flags:
                    reasons.append("Obfuscation tricks detected (leet-speak, invisible chars, homoglyphs, etc.).")
                if "punctuation_anomaly" in phishing_flags:
                    reasons.append("Abnormal punctuation patterns detected (excessive marks, ALL CAPS, etc.).")

                if unique_keywords:
                    reasons.append(
                        f"Detected suspicious keywords: {', '.join(unique_keywords[:6])}."
                    )

                reasons.append(
                    f"Model suspicious-score confidence is {confidence:.2f}%."
                )
        else:
            if "contains_link" not in phishing_flags:
                reasons.append("No suspicious link pattern was detected.")
            if "asks_credentials" not in phishing_flags:
                reasons.append("The message does not strongly request credentials, OTP, or login details.")
            if "threat_or_urgency" not in phishing_flags:
                reasons.append("The wording does not strongly rely on fear, urgency, or account suspension tactics.")

            reasons.append(
                f"Machine-learning suspicious probability is {spam_probability:.2f}%, which stays below the risk threshold."
            )
            reasons.append(
                f"Overall confidence for this lower-risk classification is {confidence:.2f}%."
            )

        # Limit size so frontend stays clean
        return reasons[:5]

    def _fix_mojibake(self, text: str) -> str:
        if not isinstance(text, str):
            return text

        replacements = {
            "Â£": "£",
            "â‚¬": "€",
            "â€œ": '"',
            "â€": '"',
            "â€˜": "'",
            "â€™": "'",
            "â€“": "-",
            "â€”": "-",
            "Â": "",
        }

        for bad, good in replacements.items():
            text = text.replace(bad, good)

        return text

    def _normalize_any_label(self, value: Any) -> str:
        value_str = str(value).strip().lower()

        if value_str in {"1", "spam", "phishing", "phish", "malicious", "fraud"}:
            return "spam"

        return "ham"

    def _load_example_datasets(self) -> pd.DataFrame:
        frames: list[pd.DataFrame] = []

        # dataset.csv
        try:
            df1 = pd.read_csv(
                self._find_file("dataset.csv"),
                sep="\t",
                header=None,
                names=["label", "message"],
                encoding="latin-1",
            )
            df1["label"] = df1["label"].astype(str).str.lower()
            df1["source"] = "dataset.csv"
            frames.append(df1[["label", "message", "source"]])
            print(f"Loaded dataset.csv: {len(df1)} rows")
        except Exception as e:
            print(f"Failed to load dataset.csv: {e}")

        # phishing_email.csv
        try:
            df2 = pd.read_csv(self._find_file("phishing_email.csv"))

            if {"Email Text", "Type"}.issubset(df2.columns):
                df2 = df2.rename(columns={"Email Text": "message", "Type": "label"})
                df2["label"] = df2["label"].apply(self._normalize_any_label)
            elif {"text_combined", "label"}.issubset(df2.columns):
                df2 = df2.rename(columns={"text_combined": "message"})
                df2["label"] = df2["label"].apply(self._normalize_any_label)
            else:
                raise ValueError(
                    f"Unsupported phishing_email.csv columns: {list(df2.columns)}"
                )

            df2["source"] = "phishing_email.csv"
            frames.append(df2[["label", "message", "source"]])
            print(f"Loaded phishing_email.csv: {len(df2)} rows")
        except Exception as e:
            print(f"Failed to load phishing_email.csv: {e}")

        # Youtube-Spam-Dataset.csv
        try:
            df3 = pd.read_csv(self._find_file("Youtube-Spam-Dataset.csv"))
            df3 = df3.rename(columns={"CONTENT": "message", "CLASS": "label"})
            df3["label"] = df3["label"].apply(self._normalize_any_label)
            df3["source"] = "Youtube-Spam-Dataset.csv"
            frames.append(df3[["label", "message", "source"]])
            print(f"Loaded Youtube-Spam-Dataset.csv: {len(df3)} rows")
        except Exception as e:
            print(f"Failed to load Youtube-Spam-Dataset.csv: {e}")

        # spam.csv
        try:
            df4 = pd.read_csv(self._find_file("spam.csv"), encoding="latin-1")
            df4 = df4.rename(columns={"v1": "label", "v2": "message"})
            df4 = df4[["label", "message"]]
            df4["label"] = df4["label"].astype(str).str.lower()
            df4["source"] = "spam.csv"
            frames.append(df4[["label", "message", "source"]])
            print(f"Loaded spam.csv: {len(df4)} rows")
        except Exception as e:
            print(f"Failed to load spam.csv: {e}")

        if not frames:
            raise ValueError("No example dataset files could be loaded.")

        combined = pd.concat(frames, ignore_index=True)
        combined = combined.dropna(subset=["label", "message"])
        combined["message"] = combined["message"].astype(str).str.strip()
        combined["message"] = combined["message"].apply(self._fix_mojibake)
        combined = combined[combined["message"] != ""]
        combined["label"] = combined["label"].apply(self._normalize_any_label)
        combined = combined.drop_duplicates(subset=["label", "message"]).reset_index(drop=True)

        # Add helper columns so example selection can prefer phishing-like texts
        combined["cleaned_message"] = combined["message"].apply(self.preprocess_text)

        scores = combined.apply(
            lambda row: self._score_phishing_signals(row["message"], row["cleaned_message"]),
            axis=1,
        )
        combined["phishing_score"] = [item[0] for item in scores]

        combined["example_bucket"] = combined.apply(self._bucket_example_row, axis=1)

        print(f"Total example rows loaded: {len(combined)}")
        return combined

    def _bucket_example_row(self, row: pd.Series) -> str:
        label = str(row["label"]).strip().lower()
        source = str(row["source"]).strip().lower()
        score = int(row["phishing_score"])

        if label == "ham":
            return "safe"

        # Prefer account-focused suspicious texts as "phishing-like"
        if score >= 4:
            return "phishing_like"

        # Messages from phishing_email.csv with at least some security cues also count
        if source == "phishing_email.csv" and score >= 2:
            return "phishing_like"

        return "generic_spam"

    def get_random_example(self, example_type: str) -> dict:
        example_type = example_type.strip().lower()

        if example_type == "safe":
            pool = self.examples_df[self.examples_df["example_bucket"] == "safe"].copy()

        elif example_type == "phishing":
            pool = self.examples_df[self.examples_df["example_bucket"] == "phishing_like"].copy()

        elif example_type == "spam":
            # Keep compatibility with current main.py but bias "spam" examples
            # toward phishing/account-scam style text first.
            phishing_pool = self.examples_df[
                self.examples_df["example_bucket"] == "phishing_like"
            ].copy()

            if not phishing_pool.empty:
                pool = phishing_pool
            else:
                pool = self.examples_df[
                    self.examples_df["example_bucket"].isin(["phishing_like", "generic_spam"])
                ].copy()
        else:
            raise ValueError("example_type must be 'spam', 'phishing', or 'safe'.")

        if pool.empty:
            raise ValueError(f"No examples found for type: {example_type}")

        shorter_pool = pool[pool["message"].str.len().between(20, 350)]
        if not shorter_pool.empty:
            pool = shorter_pool

        row = pool.sample(1).iloc[0]

        return {
            "message": self._fix_mojibake(row["message"]),
            "label": "spam" if row["example_bucket"] in {"phishing_like", "generic_spam"} else "safe",
            "source": row["source"],
        }


# ---------------------------------------------------------------------------
# Training entry-point: python spam_detection.py
# Reads CSV datasets, trains a Naive Bayes model, and saves
# spam_model.pkl + vectorizer.pkl into ml/models/
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.naive_bayes import MultinomialNB
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import classification_report

    ML_DIR = Path(__file__).resolve().parent
    MODELS_DIR = ML_DIR / "models"
    MODELS_DIR.mkdir(exist_ok=True)

    def _preprocess(text: str) -> str:
        text = str(text).lower()
        text = re.sub(r"https?://\S+|www\.\S+", " url ", text)
        text = re.sub(r"\S+@\S+", " emailaddress ", text)
        text = re.sub(r"[^a-z0-9 ]", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text

    def _norm_label(val: Any) -> str:
        v = str(val).strip().lower()
        if v in {"1", "spam", "phishing", "phish", "malicious", "fraud"}:
            return "spam"
        return "ham"

    frames: list[pd.DataFrame] = []

    # --- dataset.csv (tab-separated, no header) ---
    try:
        df = pd.read_csv(ML_DIR / "dataset.csv", sep="\t", header=None,
                         names=["label", "message"], encoding="latin-1")
        df["label"] = df["label"].astype(str).str.lower()
        frames.append(df[["label", "message"]])
        print(f"[+] dataset.csv: {len(df)} rows")
    except Exception as e:
        print(f"[-] dataset.csv: {e}")

    # --- phishing_email.csv ---
    try:
        df = pd.read_csv(ML_DIR / "phishing_email.csv")
        if {"Email Text", "Type"}.issubset(df.columns):
            df = df.rename(columns={"Email Text": "message", "Type": "label"})
        elif {"text_combined", "label"}.issubset(df.columns):
            df = df.rename(columns={"text_combined": "message"})
        else:
            raise ValueError(f"Unexpected columns: {list(df.columns)}")
        df["label"] = df["label"].apply(_norm_label)
        frames.append(df[["label", "message"]])
        print(f"[+] phishing_email.csv: {len(df)} rows")
    except Exception as e:
        print(f"[-] phishing_email.csv: {e}")

    # --- Youtube-Spam-Dataset.csv ---
    try:
        df = pd.read_csv(ML_DIR / "Youtube-Spam-Dataset.csv")
        df = df.rename(columns={"CONTENT": "message", "CLASS": "label"})
        df["label"] = df["label"].apply(_norm_label)
        frames.append(df[["label", "message"]])
        print(f"[+] Youtube-Spam-Dataset.csv: {len(df)} rows")
    except Exception as e:
        print(f"[-] Youtube-Spam-Dataset.csv: {e}")

    # --- spam.csv ---
    try:
        df = pd.read_csv(ML_DIR / "spam.csv", encoding="latin-1")
        df = df.rename(columns={"v1": "label", "v2": "message"})
        df = df[["label", "message"]]
        df["label"] = df["label"].astype(str).str.lower()
        frames.append(df[["label", "message"]])
        print(f"[+] spam.csv: {len(df)} rows")
    except Exception as e:
        print(f"[-] spam.csv: {e}")

    if not frames:
        print("ERROR: No datasets loaded. Aborting.")
        sys.exit(1)

    data = pd.concat(frames, ignore_index=True).dropna(subset=["label", "message"])
    data["message"] = data["message"].astype(str).str.strip()
    data = data[data["message"] != ""]
    data["label"] = data["label"].apply(_norm_label)
    data = data.drop_duplicates(subset=["label", "message"]).reset_index(drop=True)

    print(f"\nTotal training rows: {len(data)}")
    print(data["label"].value_counts())

    data["cleaned"] = data["message"].apply(_preprocess)

    vectorizer = TfidfVectorizer(max_features=10000, stop_words="english")
    X = vectorizer.fit_transform(data["cleaned"])
    y = data["label"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y,
    )

    model = MultinomialNB(alpha=0.1)
    model.fit(X_train, y_train)

    print("\n--- Test set evaluation ---")
    print(classification_report(y_test, model.predict(X_test)))

    model_path = MODELS_DIR / "spam_model.pkl"
    vec_path = MODELS_DIR / "vectorizer.pkl"

    with open(model_path, "wb") as f:
        pickle.dump(model, f)
    with open(vec_path, "wb") as f:
        pickle.dump(vectorizer, f)

    print(f"\nSaved: {model_path}")
    print(f"Saved: {vec_path}")
    print("Done!")
