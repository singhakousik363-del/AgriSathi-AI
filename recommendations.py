"""Safety-first crop care content. It intentionally contains no chemical dose advice."""
from __future__ import annotations

GENERAL_RECOMMENDATIONS = {
    "en": [
        ("Observe and isolate", "Photograph new symptoms, check both leaf surfaces, and separate severely affected plants where practical."),
        ("Water thoughtfully", "Water near the soil in the morning. Avoid prolonged leaf wetness and prevent both waterlogging and drought stress."),
        ("Support soil health", "Use mature compost where suitable, keep drainage open, and follow a local soil-test plan before adding nutrients."),
        ("Ask locally when symptoms spread", "For a confirmed disease or treatment choice, consult an agricultural extension officer or a qualified local expert."),
    ],
    "bn": [
        ("পর্যবেক্ষণ ও আলাদা রাখুন", "নতুন লক্ষণের ছবি তুলুন, পাতার দুই দিক দেখুন এবং সম্ভব হলে খুব আক্রান্ত গাছ আলাদা রাখুন।"),
        ("সঠিকভাবে পানি দিন", "সকালে মাটির কাছে পানি দিন। পাতায় দীর্ঘ সময় পানি জমতে দেবেন না এবং জলাবদ্ধতা বা অতিরিক্ত শুষ্কতা এড়ান।"),
        ("মাটির যত্ন নিন", "উপযুক্ত হলে পচা কম্পোস্ট ব্যবহার করুন, নিষ্কাশন পথ খোলা রাখুন এবং সার দেওয়ার আগে স্থানীয় মাটি পরীক্ষার পরামর্শ নিন।"),
        ("লক্ষণ ছড়ালে স্থানীয় পরামর্শ নিন", "নিশ্চিত রোগ নির্ণয় বা চিকিৎসার জন্য কৃষি সম্প্রসারণ কর্মকর্তা বা যোগ্য স্থানীয় বিশেষজ্ঞের সঙ্গে কথা বলুন।"),
    ],
}


def care_advice() -> dict:
    return {
        "en": [{"title": title, "text": text} for title, text in GENERAL_RECOMMENDATIONS["en"]],
        "bn": [{"title": title, "text": text} for title, text in GENERAL_RECOMMENDATIONS["bn"]],
    }
