"""QRShield Buddy: state and plain-language messages built only from engine findings.

The text is rule-based and local. It never changes a score, never calls a URL
safe, and never invents a threat that the engine did not report.
"""
from __future__ import annotations

CATEGORY_LABELS = {
    "green": "Lower risk",
    "amber": "Suspicious",
    "red": "High risk",
    "gray": "Unverified",
}

SUMMARIES = {
    "green": "No significant threat indicators were detected. This is not a guarantee that the destination is safe.",
    "amber": "This destination contains suspicious characteristics. Be careful before proceeding.",
    "red": "This destination has strong indicators of a phishing or malicious destination.",
    "gray": "QRShield could not complete this check. Treat this item as unverified.",
}

STATE_FOR_CATEGORY = {"green": "safe", "amber": "suspicious", "red": "danger", "gray": "error"}

_WHAT = {
    "url": {"en": "link", "hi": "लिंक", "mr": "लिंक"},
    "qr": {"en": "QR code", "hi": "QR कोड", "mr": "QR कोड"},
    "payload": {"en": "QR content", "hi": "QR सामग्री", "mr": "QR सामग्री"},
}

_MESSAGES = {
    "safe": {
        "en": "Hey! I checked this {what}. I could not find any major warning signs. Stay alert and enjoy browsing!",
        "hi": "नमस्ते! मैंने इस {what} को जाँचा। मुझे कोई बड़ा चेतावनी संकेत नहीं मिला। सतर्क रहें और आराम से ब्राउज़ करें!",
        "mr": "नमस्कार! मीने हा {what} तपासला. मला कोणतेही मोठे धोक्याचे लक्षण सापडले नाही. सावध राहा आणि निश्चिंत ब्राउझ करा!",
    },
    "suspicious": {
        "en": "Hmm... something does not look right about this {what}. {findings} Let's be careful.",
        "hi": "हम्म... इस {what} में कुछ ठीक नहीं लग रहा है। {findings} सावधान रहें।",
        "mr": "हम्म... या {what}मध्ये काहीतरी बरोबर वाटत नाही. {findings} काळजी घ्या.",
    },
    "danger": {
        "en": "STOP! This {what} matches known dangerous indicators. {findings} Do not enter your password, OTP or banking information here.",
        "hi": "रुकिए! इस {what} में खतरनाक संकेत मिले हैं। {findings} यहाँ अपना पासवर्ड, OTP या बैंक जानकारी न डालें।",
        "mr": "थांबा! या {what}मध्ये धोकादायक लक्षणे आढळली. {findings} येथे तुमचा पासवर्ड, OTP किंवा बँक माहिती टाकू नका.",
    },
    "error": {
        "en": "I couldn't complete the check on this {what}. That doesn't mean it is safe. Let's avoid opening it until it can be verified.",
        "hi": "मैं इस {what} की जाँच पूरी नहीं कर सका। इसका मतलब यह नहीं कि यह सुरक्षित है। जाँच होने तक इसे खोलने से बचें।",
        "mr": "मी हा {what} पूर्णपणे तपासू शकलो नाही. याचा अर्थ तो सुरक्षित आहे असा नाही. तपास होईपर्यंत तो उघडणे टाळा.",
    },
    "celebrate": {
        "en": "Great job checking before you click! That is the best way to stay safe online.",
        "hi": "क्लिक करने से पहले जाँच करना बहुत अच्छा काम है! यही ऑनलाइन सुरक्षित रहने का सबसे अच्छा तरीका है।",
        "mr": "क्लिक करण्यापूर्वी तपासणे खूप चांगले काम आहे! ऑनलाइन सुरक्षित राहण्याचा हा सर्वोत्तम मार्ग आहे.",
    },
}

_FINDINGS_LEAD = {"en": "Warning signs: ", "hi": "चेतावनी संकेत: ", "mr": "धोक्याची लक्षणे: "}


def message(state: str, lang: str = "en", *, findings: list[str] | None = None, scan_type: str = "url") -> str:
    lang = lang if lang in ("en", "hi", "mr") else "en"
    template = _MESSAGES.get(state, _MESSAGES["error"])[lang]
    what = _WHAT.get(scan_type, _WHAT["url"])[lang]
    text = template.format(what=what, findings="").strip()
    if state in ("suspicious", "danger") and findings:
        joined = "; ".join(findings[:3])
        line = _FINDINGS_LEAD[lang] + joined + "."
        text = template.format(what=what, findings=line).replace("  ", " ").strip()
    return text
