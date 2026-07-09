import json
import os
import pickle
import re
from typing import Dict, List, Any


def clean_text(text: str) -> str:
    text = str(text).lower()
    text = re.sub(r"https?://\S+|www\.\S+", " URL ", text)
    text = re.sub(r"\b[\w\.-]+@[\w\.-]+\.\w+\b", " EMAIL ", text)
    text = re.sub(r"\b(?:\+?\d[\d\-\s]{6,}\d)\b", " PHONE ", text)
    text = re.sub(r"[$£€¥]", " MONEY ", text)
    text = re.sub(r"[^a-z0-9_ ]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def load_assets(models_dir: str = "models"):
    with open(os.path.join(models_dir, "spam_model.pkl"), "rb") as f:
        model = pickle.load(f)
    with open(os.path.join(models_dir, "vectorizer.pkl"), "rb") as f:
        vectorizer = pickle.load(f)
    with open(os.path.join(models_dir, "detector_config.json"), "r", encoding="utf-8") as f:
        config = json.load(f)
    return model, vectorizer, config


def _contains_any(text: str, keywords: List[str]) -> bool:
    return any(keyword in text for keyword in keywords)


def _collect_matches(text: str, keywords: List[str]) -> List[str]:
    return [keyword for keyword in keywords if keyword in text]


def phishing_rule_score(raw_text: str, clean_message: str, config: Dict[str, Any]) -> Dict[str, Any]:
    weights = config["weights"]

    has_url = bool(re.search(r"https?://|www\.", raw_text.lower()))
    has_shortener = _contains_any(raw_text.lower(), config["shortener_domains"])

    credential_hits = _collect_matches(clean_message, config["credential_keywords"])
    account_hits = _collect_matches(clean_message, config["account_keywords"])
    urgency_hits = _collect_matches(clean_message, config["urgency_keywords"])
    threat_hits = _collect_matches(clean_message, config["threat_keywords"])
    money_hits = _collect_matches(clean_message, config["money_keywords"])
    brand_hits = _collect_matches(clean_message, config["brand_keywords"])
    otp_hits = [hit for hit in credential_hits if hit in {"otp", "one time password", "2fa", "mfa", "pin"}]

    score = 0
    reasons: List[str] = []

    if has_url:
        score += weights["url"]
        reasons.append("contains_link")
    if has_shortener:
        score += weights["shortener"]
        reasons.append("uses_short_link")
    if credential_hits:
        score += weights["credential"]
        reasons.append("asks_for_credentials_or_verification")
    if account_hits:
        score += weights["account"]
        reasons.append("mentions_account_or_finance_service")
    if urgency_hits:
        score += weights["urgency"]
        reasons.append("uses_urgent_language")
    if threat_hits:
        score += weights["threat"]
        reasons.append("contains_threat_or_account_lock_language")
    if money_hits:
        score += weights["money"]
        reasons.append("mentions_money_or_billing")
    if brand_hits:
        score += weights["brand"]
        reasons.append("mentions_high_risk_brand_or_service")
    if otp_hits:
        score += weights["otp"]
        reasons.append("mentions_otp_or_security_code")

    # Strong phishing combinations
    if has_url and (credential_hits or account_hits) and (urgency_hits or threat_hits):
        score += 3
        reasons.append("link_plus_credentials_plus_pressure")

    return {
        "score": score,
        "reasons": reasons,
        "matched_keywords": {
            "credential": credential_hits,
            "account": account_hits,
            "urgency": urgency_hits,
            "threat": threat_hits,
            "money": money_hits,
            "brand": brand_hits,
        },
    }


def analyze_message(text: str, model, vectorizer, config: Dict[str, Any]) -> Dict[str, Any]:
    cleaned = clean_text(text)
    X = vectorizer.transform([cleaned])

    classes = list(model.classes_)
    probabilities = model.predict_proba(X)[0]
    prob_map = {label: float(prob) for label, prob in zip(classes, probabilities)}

    spam_probability = prob_map.get("spam", 0.0)
    safe_probability = prob_map.get("safe", 0.0)

    rule_result = phishing_rule_score(text, cleaned, config)
    rule_score = rule_result["score"]
    thresholds = config["thresholds"]

    if rule_score >= thresholds["phishing_high"]:
        final_label = "phishing_or_account_scam"
        risk_level = "high"
        confidence = max(spam_probability, 0.90)
    elif rule_score >= thresholds["phishing_medium"]:
        final_label = "phishing_or_account_scam"
        risk_level = "medium-high"
        confidence = max(spam_probability, 0.75)
    elif spam_probability >= thresholds["generic_spam"]:
        final_label = "generic_spam"
        risk_level = "medium"
        confidence = spam_probability
    elif safe_probability >= thresholds["safe"]:
        final_label = "safe"
        risk_level = "low"
        confidence = safe_probability
    else:
        final_label = "suspicious"
        risk_level = "medium"
        confidence = max(spam_probability, 1.0 - safe_probability)

    return {
        "label": final_label,
        "risk_level": risk_level,
        "confidence": round(float(confidence), 4),
        "ml_probabilities": {
            "safe": round(safe_probability, 4),
            "spam": round(spam_probability, 4),
        },
        "rule_score": rule_score,
        "rule_reasons": rule_result["reasons"],
        "matched_keywords": rule_result["matched_keywords"],
        "cleaned_text": cleaned,
    }


if __name__ == "__main__":
    model, vectorizer, config = load_assets("models")
    samples = [
        "Your account has been suspended. Verify your password now at http://secure-login-check.com",
        "EVERYONE GO AND SHARE youtu.be/ARkglzjQuP0 ON FB TO VOTE FOR EMINEM",
        "Hey, are we still meeting at 7pm?",
    ]
    for sample in samples:
        print("\nTEXT:", sample)
        print(analyze_message(sample, model, vectorizer, config))
