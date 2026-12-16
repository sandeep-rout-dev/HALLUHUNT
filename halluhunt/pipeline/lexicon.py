"""Romanised-Hindi word list for spotting Hinglish, plus common spelling variants.

Only words that are rare in English are listed, so an English sentence rarely
triggers a false Hinglish label. Ambiguous words (me, to, is, do, main, us,
hi, par, the) are deliberately left out.
"""

# Canonical spelling -> other spellings people type.
VARIANTS: dict[str, list[str]] = {
    "hai": ["he", "h", "hain", "hein", "hai'n", "haii"],
    "nahi": ["nahin", "nhi", "nai", "nahee", "nahii"],
    "kya": ["kyaa", "kia", "kyu"],
    "kyun": ["kyon", "kyu", "kyoun"],
    "mein": ["mai", "mein", "mei", "men"],
    "kaun": ["kon", "koun", "kaon"],
    "kaunsa": ["konsa", "kaunsa", "kaun sa", "kounsa"],
    "kitna": ["kitnaa", "ktna"],
    "kitne": ["kitney", "ktne"],
    "kab": ["kb"],
    "kahan": ["kaha", "kahaan", "khan"],
    "kaise": ["kese", "kaisay", "kaisey"],
    "bahut": ["bohot", "bahot", "bhot", "bohat"],
    "aur": ["or", "aor"],
    "liye": ["liya", "lie", "liyae"],
    "tha": ["thaa"],
    "thi": ["thii"],
    "the": [],
    "saal": ["sal", "saal"],
    "accha": ["acha", "achha", "achchha"],
    "yeh": ["ye", "yah", "yeah"],
    "woh": ["wo", "vo", "voh", "vah"],
    "sabse": ["sbse", "sab se"],
    "paisa": ["paise", "pesa", "paisaa"],
}

# Words that mark a sentence as romanised Hindi.
HINDI_ROMAN: frozenset[str] = frozenset("""
hai hain tha thi thay hota hoti hote hua hui hue raha rahi rahe gaya gayi gaye
kya kyun kyon kaun kaunsa kaunse kaunsi kitna kitni kitne kab kahan kaise kis kisne kise kiska kiski kiske
nahi nahin nhi mat bhi sirf lekin magar par aur ya phir fir toh
ka ki ke ko se mein mai ne wala wali wale walon liye tak
yeh ye woh wo vo isse usse inka unka iska uska apna apni apne hum tum aap mera meri mere tera
sabse sab bahut bohot thoda zyada jyada kam bada badi bade chhota chhoti chhote pehla pehli pehle doosra
saal din mahina mahine hafta raat subah aaj kal abhi pehle baad
milta milti milte mila mili diya diye dete deta deti karta karti karte kiya kiye karna karne banaya banwaya bana bani
jeeta jeeti jeete hara shuru khatam lagu lagta lagti kehte kehta kaha bataya batao samjhao
desh rajya sarkar yojana kanoon dhara paisa paise rupaye rupaya log logon bachche bachchon ladki ladka
sheher shahar gaon nadi pahad duniya samay jagah naam kaam ghar
accha theek sahi galat zaroori mushkil aasan naya nayi naye ek
""".split())

# Hindi stopwords in Devanagari, used when picking search keywords.
HINDI_STOP: frozenset[str] = frozenset("""
है हैं था थी थे हो होता होती होते हुआ हुई हुए रहा रही रहे गया गई गए
का की के को से में ने पर और या भी तो ही यह वह ये वो इस उस इन उन
क्या क्यों कौन कब कहाँ कैसे कितना कितनी कितने किस किसने किसे
एक लिए तक साथ बाद पहले कुछ सब बहुत
""".split())

ENGLISH_STOP: frozenset[str] = frozenset("""
a an the is are was were be been being of in on at to for from by with and or but not no
this that these those it its it's he she they them his her their we you your i me my our
what which who whom when where why how many much does do did has have had will would can could
should may might shall as than then so such about into over under also only very more most
""".split())


def _variant_map() -> dict[str, str]:
    m: dict[str, str] = {}
    for canon, alts in VARIANTS.items():
        for a in alts:
            if " " not in a and a not in ENGLISH_STOP:
                m.setdefault(a, canon)
    return m


VARIANT_TO_CANON = _variant_map()
