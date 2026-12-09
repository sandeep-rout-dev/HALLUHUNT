"""Romanised Hindi -> Devanagari for common words (hand-written).

Covers function words, question words and frequent verbs, which together make
up most of the Hindi words in a Hinglish sentence. Names and English words
are not listed: they stay in Latin script on purpose.
"""

ROMAN_TO_DEVANAGARI: dict[str, str] = {
    # copula / auxiliaries
    "hai": "है", "hain": "हैं", "tha": "था", "thi": "थी", "the": "थे", "thay": "थे", "ho": "हो",
    "hota": "होता", "hoti": "होती", "hote": "होते", "hua": "हुआ", "hui": "हुई", "hue": "हुए",
    "raha": "रहा", "rahi": "रही", "rahe": "रहे", "gaya": "गया", "gayi": "गई", "gaye": "गए",
    "sakta": "सकता", "sakti": "सकती", "sakte": "सकते", "chahiye": "चाहिए",
    # postpositions / particles
    "ka": "का", "ki": "की", "ke": "के", "ko": "को", "se": "से", "mein": "में", "ne": "ने", "par": "पर",
    "tak": "तक", "liye": "लिए", "wala": "वाला", "wali": "वाली", "wale": "वाले", "saath": "साथ",
    "bhi": "भी", "sirf": "सिर्फ़", "hi": "ही", "toh": "तो", "aur": "और", "ya": "या", "lekin": "लेकिन",
    "magar": "मगर", "phir": "फिर", "fir": "फिर", "nahi": "नहीं", "mat": "मत", "na": "ना", "jabki": "जबकि",
    # question words
    "kya": "क्या", "kyun": "क्यों", "kaun": "कौन", "kaunsa": "कौनसा", "kaunse": "कौनसे", "kaunsi": "कौनसी",
    "kitna": "कितना", "kitni": "कितनी", "kitne": "कितने", "kab": "कब", "kahan": "कहाँ", "kaise": "कैसे",
    "kis": "किस", "kisne": "किसने", "kise": "किसे", "kiska": "किसका", "kiski": "किसकी", "kiske": "किसके",
    # pronouns / determiners
    "yeh": "यह", "ye": "ये", "woh": "वह", "wo": "वो", "vo": "वो", "is": "इस", "us": "उस", "isme": "इसमें",
    "usme": "उसमें", "isse": "इससे", "usse": "उससे", "iska": "इसका", "iski": "इसकी", "iske": "इसके",
    "uska": "उसका", "uski": "उसकी", "uske": "उसके", "inka": "इनका", "unka": "उनका", "isko": "इसको",
    "usko": "उसको", "apna": "अपना", "apni": "अपनी", "apne": "अपने", "hum": "हम", "aap": "आप", "sab": "सब",
    "jo": "जो", "jis": "जिस", "jise": "जिसे", "jiska": "जिसका",
    # quantity / comparison
    "sabse": "सबसे", "bahut": "बहुत", "thoda": "थोड़ा", "zyada": "ज़्यादा", "jyada": "ज़्यादा", "kam": "कम",
    "bada": "बड़ा", "badi": "बड़ी", "bade": "बड़े", "chhota": "छोटा", "chhoti": "छोटी", "chhote": "छोटे",
    "lamba": "लंबा", "lambi": "लंबी", "uncha": "ऊँचा", "ooncha": "ऊँचा", "pehla": "पहला", "pehli": "पहली",
    "pehle": "पहले", "doosra": "दूसरा", "doosri": "दूसरी", "teen": "तीन", "do": "दो", "ek": "एक",
    "char": "चार", "paanch": "पाँच", "das": "दस", "sau": "सौ", "hazaar": "हज़ार", "lakh": "लाख", "crore": "करोड़",
    # time
    "saal": "साल", "din": "दिन", "mahina": "महीना", "mahine": "महीने", "hafta": "हफ़्ता", "aaj": "आज",
    "kal": "कल", "abhi": "अभी", "baad": "बाद", "samay": "समय", "date": "तारीख़",
    # frequent verbs
    "milta": "मिलता", "milti": "मिलती", "milte": "मिलते", "mila": "मिला", "mili": "मिली", "mile": "मिले",
    "diya": "दिया", "diye": "दिए", "deta": "देता", "deti": "देती", "dete": "देते", "dena": "देना",
    "karta": "करता", "karti": "करती", "karte": "करते", "kiya": "किया", "kiye": "किए", "karna": "करना",
    "banaya": "बनाया", "banwaya": "बनवाया", "bana": "बना", "bani": "बनी", "bane": "बने", "banne": "बनने",
    "jeeta": "जीता", "jeeti": "जीती", "jeete": "जीते", "hara": "हारा", "shuru": "शुरू", "khatam": "ख़त्म",
    "lagu": "लागू", "lagta": "लगता", "lagti": "लगती", "lage": "लगे", "kehte": "कहते", "kaha": "कहा",
    "aaya": "आया", "aayi": "आई", "aaye": "आए", "aate": "आते", "gaye": "गए", "chala": "चला", "utra": "उतरा",
    "lada": "लड़ा", "ladi": "लड़ी", "ladai": "लड़ाई", "hoti": "होती", "rehta": "रहता", "jaata": "जाता",
    "jaati": "जाती", "jaate": "जाते", "jata": "जाता", "jati": "जाती", "padhte": "पढ़ते", "likha": "लिखा",
    # nouns common in our domain
    "desh": "देश", "rajya": "राज्य", "sarkar": "सरकार", "yojana": "योजना", "kanoon": "क़ानून",
    "dhara": "धारा", "paisa": "पैसा", "paise": "पैसे", "rupaye": "रुपये", "rupaya": "रुपया", "log": "लोग",
    "logon": "लोगों", "bachche": "बच्चे", "bachchon": "बच्चों", "ladki": "लड़की", "ladka": "लड़का",
    "beti": "बेटी", "sheher": "शहर", "shahar": "शहर", "gaon": "गाँव", "nadi": "नदी", "pahad": "पहाड़",
    "duniya": "दुनिया", "jagah": "जगह", "naam": "नाम", "kaam": "काम", "ghar": "घर", "raja": "राजा",
    "samrat": "सम्राट", "badshah": "बादशाह", "mandir": "मंदिर", "yudh": "युद्ध", "aabadi": "आबादी",
    "kisht": "किस्त", "kisan": "किसान", "kisanon": "किसानों", "ilaaj": "इलाज", "dawai": "दवाई",
    "machhar": "मच्छर", "sardi": "सर्दी", "chaand": "चाँद", "sangram": "संग्राम", "parivaar": "परिवार",
    "azaadi": "आज़ादी", "haq": "हक़", "jaanch": "जाँच", "sahi": "सही", "galat": "ग़लत", "theek": "ठीक",
}
