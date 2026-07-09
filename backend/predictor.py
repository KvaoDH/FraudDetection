from __future__ import annotations

import pickle
import re
import unicodedata
from pathlib import Path
from typing import Any

import pandas as pd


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
        text = str(text)
        text = unicodedata.normalize("NFKC", text)
        text = text.lower()

        text = re.sub(r"https?://\S+|www\.\S+", " URL ", text)
        text = re.sub(r"\b[\w\.-]+@[\w\.-]+\.\w+\b", " EMAIL ", text)
        text = re.sub(r"[^a-z0-9 ]", " ", text)
        text = re.sub(r"\s+", " ", text).strip()

        return text

    def _get_dataset_stats(self) -> dict:
        total = len(self.examples_df)
        spam_count = len(self.examples_df[self.examples_df["label"] == "spam"])
        ham_count = len(self.examples_df[self.examples_df["label"] == "ham"])

        if total == 0:
            return {
                "total_messages": 0,
                "ham_count": 0,
                "spam_count": 0,
                "ham_percentage": 0.0,
                "spam_percentage": 0.0,
            }

        return {
            "total_messages": int(total),
            "ham_count": int(ham_count),
            "spam_count": int(spam_count),
            "ham_percentage": round((ham_count / total) * 100, 2),
            "spam_percentage": round((spam_count / total) * 100, 2),
        }

    def predict(self, message: str) -> dict:
        cleaned = self.preprocess_text(message)

        if not cleaned:
            raise ValueError("Message must not be empty after preprocessing.")

        features = self.vectorizer.transform([cleaned])

        raw_prediction = self.model.predict(features)[0]
        ml_prediction = self._normalize_prediction(raw_prediction)
        spam_probability = self._get_spam_probability(features, raw_prediction)

        phishing_score, phishing_flags = self._score_phishing_signals(message, cleaned)

        gib_score, gib_reasons = self._detect_gibberish(message)
        non_score, non_reasons = self._detect_nonsense(message)
        obf_score, obf_reasons = self._detect_obfuscation(message)
        gibberish_total = gib_score + non_score + obf_score
        gibberish_reasons = gib_reasons + non_reasons + obf_reasons

        final_prediction, label, final_confidence = self._decide_final_result(
            ml_prediction=ml_prediction,
            spam_probability=spam_probability,
            phishing_score=phishing_score,
            phishing_flags=phishing_flags,
            gibberish_total=gibberish_total,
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
            gibberish_total=gibberish_total,
            gibberish_reasons=gibberish_reasons,
        )

        return {
            "prediction": final_prediction,
            "label": label,
            "confidence": f"{final_confidence:.2f}",
            "reasons": reasons,
            "dataset_stats": self._get_dataset_stats(),
        }

    def _normalize_prediction(self, raw_prediction: Any) -> str:
        value = str(raw_prediction).strip().lower()

        if value in {"spam", "phishing", "phish", "malicious", "fraud", "1"}:
            return "spam"

        return "safe"

    def _get_spam_probability(self, features: Any, raw_prediction: Any) -> float:
        if not hasattr(self.model, "predict_proba"):
            return 100.0 if self._normalize_prediction(raw_prediction) == "spam" else 0.0

        probabilities = self.model.predict_proba(features)[0]
        classes = [str(c).strip().lower() for c in self.model.classes_]

        for suspicious_name in ("spam", "phishing", "phish", "fraud", "malicious", "1"):
            if suspicious_name in classes:
                idx = classes.index(suspicious_name)
                return float(probabilities[idx] * 100)

        normalized = self._normalize_prediction(raw_prediction)
        if normalized == "spam":
            raw_value = str(raw_prediction).strip().lower()
            if raw_value in classes:
                return float(probabilities[classes.index(raw_value)] * 100)
            return float(max(probabilities) * 100)

        return float(100 - (max(probabilities) * 100))

    def _detect_gibberish(self, text: str) -> tuple[int, list[str]]:
        text = text.lower()
        words = text.split()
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

        if len(text) > 5:
            unique_ratio = len(set(text)) / len(text)
            if unique_ratio < 0.15:
                score += 2
                reasons.append("low entropy")

        if re.search(r"(qwerty|asdf|zxcv|qazwsx)", text):
            score += 3
            reasons.append("keyboard smash")

        return score, reasons

    def _detect_nonsense(self, text: str) -> tuple[int, list[str]]:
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

        return score, reasons

    def _detect_obfuscation(self, text: str) -> tuple[int, list[str]]:
        score = 0
        reasons: list[str] = []

        if any(ord(c) > 127 for c in text):
            score += 2
            reasons.append("unicode obfuscation")

        if re.search(r"[a-z]\.\.[ a-z]", text):
            score += 2
            reasons.append("hidden url")

        return score, reasons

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

        if "contains_link" in flags and "asks_credentials" in flags:
            score += 2
            flags.append("link_plus_credentials")

        if "verification_language" in flags and "account_or_finance_terms" in flags:
            score += 1
            flags.append("verification_plus_account")

        if "threat_or_urgency" in flags and "call_to_action" in flags:
            score += 1
            flags.append("pressure_plus_action")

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
        gibberish_total: int = 0,
    ) -> tuple[str, str, float]:
        if gibberish_total >= 8:
            confidence = min(99.0, 75.0 + gibberish_total * 2.5)
            return "spam", "Gibberish / Suspicious Content", confidence

        if phishing_score >= 6:
            confidence = max(spam_probability, min(98.0, 65.0 + phishing_score * 4.5))
            return "spam", "Phishing / Account Scam Risk", confidence

        if phishing_score >= 4 and (spam_probability >= 35.0 or ml_prediction == "spam"):
            confidence = max(spam_probability, min(95.0, 58.0 + phishing_score * 5.0))
            return "spam", "Phishing / Account Scam Risk", confidence

        if ml_prediction == "spam" and spam_probability >= 55.0:
            confidence = max(spam_probability, 55.0)
            return "spam", "Suspicious Spam / Medium Risk", confidence

        if phishing_score >= 3 and spam_probability >= 25.0:
            confidence = max(spam_probability, 50.0 + phishing_score * 4.0)
            return "spam", "Suspicious Spam / Medium Risk", confidence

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
        gibberish_total: int = 0,
        gibberish_reasons: list[str] | None = None,
    ) -> list[str]:
        reasons: list[str] = []

        keyword_hits = re.findall(
            r"\b(urgent|verify|password|otp|login|signin|account|bank|wallet|paypal|confirm|click|download|locked|suspended|alert|invoice|refund)\b",
            cleaned_text,
        )
        unique_keywords = sorted(set(keyword_hits))

        if final_prediction == "spam":
            if label == "Gibberish / Suspicious Content":
                unique_issues = list(dict.fromkeys(gibberish_reasons or []))
                reasons.append("The message appears to be gibberish or random/obfuscated text.")
                if unique_issues:
                    reasons.append(f"Detected patterns: {', '.join(unique_issues[:5])}.")
                reasons.append(f"Gibberish score is {gibberish_total}, confidence {confidence:.2f}%.")
                return reasons[:5]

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

        try:
            df3 = pd.read_csv(self._find_file("Youtube-Spam-Dataset.csv"))
            df3 = df3.rename(columns={"CONTENT": "message", "CLASS": "label"})
            df3["label"] = df3["label"].apply(self._normalize_any_label)
            df3["source"] = "Youtube-Spam-Dataset.csv"
            frames.append(df3[["label", "message", "source"]])
            print(f"Loaded Youtube-Spam-Dataset.csv: {len(df3)} rows")
        except Exception as e:
            print(f"Failed to load Youtube-Spam-Dataset.csv: {e}")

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

        if score >= 4:
            return "phishing_like"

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