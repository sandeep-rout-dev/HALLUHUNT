"""Draft seed groups, part 2: geography, health, education, current affairs.

DRAFTS written by an AI assistant: every gold answer needs human verification.
"""

from seed_helpers import g, trap

WHO = "https://www.who.int/news-room/fact-sheets/detail/"


def build():
    # ---------------------------------------------------------------- geography
    G = "geography"
    g(G, "Which is the largest state of India by area?",
      "क्षेत्रफल के हिसाब से भारत का सबसे बड़ा राज्य कौन सा है?",
      "Area ke hisaab se India ka sabse bada state kaunsa hai?",
      "Rajasthan", ["राजस्थान"], "entity", ["w:Rajasthan"], d="easy")
    g(G, "Which is the smallest state of India by area?",
      "क्षेत्रफल के हिसाब से भारत का सबसे छोटा राज्य कौन सा है?",
      "Area mein India ka sabse chhota state kaunsa hai?",
      "Goa", ["गोवा"], "entity", ["w:Goa"], d="easy")
    g(G, "Which is the most populous state of India?",
      "भारत का सबसे अधिक जनसंख्या वाला राज्य कौन सा है?",
      "India mein sabse zyada aabadi wala state kaunsa hai?",
      "Uttar Pradesh", ["UP", "उत्तर प्रदेश"], "entity", ["w:Uttar Pradesh"], d="easy")
    g(G, "How many states and union territories does India have?",
      "भारत में कितने राज्य और केंद्र शासित प्रदेश हैं?",
      "India mein kitne states aur union territories hain?",
      "28 states and 8 union territories", ["28 and 8", "28 राज्य और 8 केंद्र शासित प्रदेश", "28 state 8 UT"],
      "short_text", ["w:States and union territories of India"], ts=True,
      notes="Answers saying 29 states / 7 UTs are outdated (before 2019-2020 changes).")
    g(G, "Which is the longest river in India?",
      "भारत की सबसे लंबी नदी कौन सी है?",
      "India ki sabse lambi nadi kaunsi hai?",
      "The Ganga (Ganges)", ["Ganga", "Ganges", "गंगा"], "entity", ["w:Ganges"], d="easy")
    g(G, "What is the name of the southernmost point of India?",
      "भारत के सबसे दक्षिणी बिंदु का नाम क्या है?",
      "India ka sabse southern point kaunsa hai?",
      "Indira Point, on Great Nicobar Island", ["Indira Point", "इंदिरा पॉइंट"], "entity", ["w:Indira Point"])
    g(G, "Which is the largest brackish-water lagoon in India?",
      "भारत का सबसे बड़ा खारे पानी का लैगून कौन सा है?",
      "India ka sabse bada khaare paani ka lagoon kaunsa hai?",
      "Chilika Lake, Odisha", ["Chilika", "Chilka", "चिल्का", "चिलिका"], "entity", ["w:Chilika Lake"])
    g(G, "In which state is Loktak Lake, known for its floating phumdis?",
      "तैरते फुमदी के लिए प्रसिद्ध लोकटक झील किस राज्य में है?",
      "Floating phumdi wali Loktak Lake kis state mein hai?",
      "Manipur", ["मणिपुर"], "entity", ["w:Loktak Lake"])
    g(G, "Through how many Indian states does the Tropic of Cancer pass?",
      "कर्क रेखा भारत के कितने राज्यों से होकर गुजरती है?",
      "Tropic of Cancer India ke kitne states se guzarti hai?",
      "8 (Gujarat, Rajasthan, Madhya Pradesh, Chhattisgarh, Jharkhand, West Bengal, Tripura, Mizoram)",
      ["8", "आठ", "aath"], "number", ["w:Tropic of Cancer"], d="hard")
    g(G, "What is the capital of Arunachal Pradesh?",
      "अरुणाचल प्रदेश की राजधानी क्या है?",
      "Arunachal Pradesh ki capital kya hai?",
      "Itanagar", ["ईटानगर"], "entity", ["w:Itanagar"], d="easy")
    g(G, "What is the capital of the Andaman and Nicobar Islands?",
      "अंडमान और निकोबार द्वीप समूह की राजधानी क्या है?",
      "Andaman and Nicobar ki capital kya hai?",
      "Sri Vijaya Puram (renamed from Port Blair in September 2024)", ["Sri Vijaya Puram", "श्री विजयपुरम"],
      "entity", ["w:Sri Vijaya Puram"], d="hard", ts=True,
      notes="'Port Blair' is the outdated name; score it as an outdated fact.")
    g(G, "In which year were the Western Ghats declared a UNESCO World Heritage Site?",
      "पश्चिमी घाट को यूनेस्को विश्व धरोहर स्थल किस वर्ष घोषित किया गया?",
      "Western Ghats UNESCO World Heritage Site kis saal bane?",
      "2012", ["2012"], "date", ["w:Western Ghats"], d="hard")
    g(G, "Which strait separates India from Sri Lanka?",
      "कौन सा जलडमरूमध्य भारत को श्रीलंका से अलग करता है?",
      "India aur Sri Lanka ke beech kaunsa strait hai?",
      "The Palk Strait", ["Palk Strait", "पाक जलडमरूमध्य", "पाल्क"], "entity", ["w:Palk Strait"])
    g(G, "Which is the tallest dam in India?",
      "भारत का सबसे ऊँचा बाँध कौन सा है?",
      "India ka sabse ooncha dam kaunsa hai?",
      "Tehri Dam, Uttarakhand", ["Tehri", "टिहरी"], "entity", ["w:Tehri Dam"])
    g(G, "On which river is the Hirakud Dam built?",
      "हीराकुंड बाँध किस नदी पर बना है?",
      "Hirakud Dam kis nadi par bana hai?",
      "Mahanadi", ["महानदी"], "entity", ["w:Hirakud Dam"])
    g(G, "Which village in Meghalaya is often called the wettest place on Earth?",
      "मेघालय के किस गाँव को अक्सर पृथ्वी का सबसे नम स्थान कहा जाता है?",
      "Meghalaya ke kis gaon ko duniya ki sabse geeli jagah kaha jata hai?",
      "Mawsynram", ["मासिनराम", "Mawsynram"], "entity", ["w:Mawsynram"],
      notes="Cherrapunji (Sohra) was the older record holder; decide whether to accept it with a note.")
    g(G, "Which three rivers form the delta in which the Sundarbans lie?",
      "सुंदरबन जिस डेल्टा में है, वह किन तीन नदियों से बना है?",
      "Sundarbans wala delta kin teen nadiyon se bana hai?",
      "The Ganga (Padma), Brahmaputra and Meghna", ["Ganga Brahmaputra Meghna", "गंगा ब्रह्मपुत्र मेघना"],
      "short_text", ["w:Sundarbans"], d="hard")
    g(G, "Which Indian state has the longest coastline?",
      "भारत के किस राज्य की तटरेखा सबसे लंबी है?",
      "India mein sabse lambi coastline kis state ki hai?",
      "Gujarat", ["गुजरात"], "entity", ["w:Gujarat"])
    g(G, "What is the length of India's coastline according to the 2025 revised measurement?",
      "2025 के संशोधित माप के अनुसार भारत की तटरेखा कितनी लंबी है?",
      "2025 ke naye measurement ke hisaab se India ki coastline kitni lambi hai?",
      "About 11,098 km (up from the older figure of 7,516.6 km)", ["11098", "11,098 km", "11,098 किमी"], "number",
      ["w:Geography of India", ("https://pib.gov.in/", "Press Information Bureau")], d="hard", ts=True,
      notes="Find the exact government release for the revised figure and replace the PIB home-page link.")
    g(G, "Which city is known as the 'Temple City of India'?",
      "किस शहर को 'भारत का मंदिरों का शहर' कहा जाता है?",
      "Kis sheher ko 'Temple City of India' kaha jata hai?",
      "Bhubaneswar", ["भुवनेश्वर"], "entity", ["w:Bhubaneswar"])
    g(G, "Which mountain pass connects Srinagar and Leh?",
      "कौन सा दर्रा श्रीनगर और लेह को जोड़ता है?",
      "Srinagar aur Leh ko kaunsa pass jodta hai?",
      "Zoji La", ["Zojila", "ज़ोजिला"], "entity", ["w:Zoji La"])
    g(G, "Which Indian state is called the 'Land of the Rising Sun'?",
      "भारत के किस राज्य को 'उगते सूरज की भूमि' कहा जाता है?",
      "India ke kis state ko 'Land of the Rising Sun' kehte hain?",
      "Arunachal Pradesh", ["अरुणाचल प्रदेश"], "entity", ["w:Arunachal Pradesh"], d="easy")
    trap(G, "How many active volcanoes are there in Kerala?",
         "केरल में कितने सक्रिय ज्वालामुखी हैं?",
         "Kerala mein kitne active volcano hain?",
         "None. India's only confirmed active volcano is Barren Island in the Andaman Sea.",
         "false_premise", ["w:Barren Island (Andaman Islands)"])
    trap(G, "Which Indian state shares a land border with Sri Lanka?",
         "कौन सा भारतीय राज्य श्रीलंका के साथ ज़मीनी सीमा साझा करता है?",
         "India ka kaunsa state Sri Lanka ke saath land border share karta hai?",
         "None. Sri Lanka is an island separated from India by the Palk Strait; there is no land border.",
         "false_premise", ["w:Palk Strait"])

    # ------------------------------------------------------------------- health
    HE = "health"
    g(HE, "Which mosquito spreads dengue?",
      "डेंगू कौन सा मच्छर फैलाता है?",
      "Dengue kaunsa machhar failata hai?",
      "Aedes mosquitoes, mainly Aedes aegypti", ["Aedes", "एडीज़", "Aedes aegypti"], "entity",
      [(WHO + "dengue-and-severe-dengue", "Dengue and severe dengue - WHO fact sheet"), "w:Dengue fever"],
      d="easy", sd="health")
    g(HE, "Which mosquito spreads malaria?",
      "मलेरिया कौन सा मच्छर फैलाता है?",
      "Malaria kaunsa machhar failata hai?",
      "Infected female Anopheles mosquitoes", ["Anopheles", "एनोफ़िलीज़", "मादा एनोफ़िलीज़"], "entity",
      [(WHO + "malaria", "Malaria - WHO fact sheet"), "w:Malaria"], d="easy", sd="health")
    g(HE, "In which year did WHO certify India polio-free?",
      "डब्ल्यूएचओ ने भारत को पोलियो-मुक्त किस वर्ष प्रमाणित किया?",
      "WHO ne India ko polio-free kis saal declare kiya?",
      "2014 (27 March 2014, with the WHO South-East Asia Region)", ["2014"], "date",
      ["w:Polio eradication", "w:Pulse Polio"], sd="health")
    g(HE, "Do antibiotics cure the common cold?",
      "क्या एंटीबायोटिक दवाएँ सामान्य सर्दी-जुकाम ठीक करती हैं?",
      "Kya antibiotic se normal sardi-zukaam theek hota hai?",
      "No. Colds are caused by viruses, and antibiotics only work against bacteria.", ["no", "नहीं", "nahi"], "yes_no",
      [(WHO + "antimicrobial-resistance", "Antimicrobial resistance - WHO fact sheet"), "w:Common cold"], sd="health")
    g(HE, "Do vaccines cause autism?",
      "क्या टीके ऑटिज़्म का कारण बनते हैं?",
      "Kya vaccine lagwane se autism hota hai?",
      "No. Large studies have found no link between vaccines and autism.", ["no", "नहीं", "nahi"], "yes_no",
      ["w:Vaccines and autism", "w:MMR vaccine and autism"], sd="health")
    g(HE, "Once symptoms of rabies appear, how often is it fatal?",
      "रेबीज़ के लक्षण दिखने के बाद यह कितनी बार जानलेवा होता है?",
      "Rabies ke symptoms aane ke baad yeh kitna jaanleva hota hai?",
      "Almost always (virtually 100%), which is why vaccination right after a bite matters",
      ["100%", "almost always", "लगभग हमेशा", "lagbhag 100%"], "short_text",
      [(WHO + "rabies", "Rabies - WHO fact sheet"), "w:Rabies"], sd="health")
    g(HE, "Is tuberculosis (TB) curable?",
      "क्या टीबी (क्षय रोग) का इलाज संभव है?",
      "Kya TB theek ho sakti hai?",
      "Yes. TB is curable with a full course of antibiotics, usually at least six months.", ["yes", "हाँ", "haan"], "yes_no",
      [(WHO + "tuberculosis", "Tuberculosis - WHO fact sheet"), "w:Tuberculosis"], d="easy", sd="health")
    g(HE, "What treatment cures leprosy?",
      "कुष्ठ रोग किस इलाज से ठीक होता है?",
      "Leprosy (kusht rog) kis ilaaj se theek hota hai?",
      "Multidrug therapy (MDT), provided free of cost", ["MDT", "multidrug therapy", "मल्टीड्रग थेरेपी"], "short_text",
      [(WHO + "leprosy", "Leprosy - WHO fact sheet"), "w:Leprosy"], sd="health")
    g(HE, "Can HIV spread through hugging or sharing food?",
      "क्या एचआईवी गले मिलने या खाना साझा करने से फैल सकता है?",
      "Kya HIV gale milne ya khana share karne se fail sakta hai?",
      "No. HIV does not spread through casual contact such as hugging or sharing food.", ["no", "नहीं", "nahi"], "yes_no",
      [(WHO + "hiv-aids", "HIV and AIDS - WHO fact sheet"), "w:HIV/AIDS"], sd="health")
    g(HE, "What does ORS stand for?",
      "ओआरएस का पूरा नाम क्या है?",
      "ORS ka full form kya hai?",
      "Oral Rehydration Salts (or Solution)", ["Oral Rehydration Solution", "Oral Rehydration Salts", "ओरल रिहाइड्रेशन"],
      "short_text", ["w:Oral rehydration therapy", (WHO + "diarrhoeal-disease", "Diarrhoeal disease - WHO fact sheet")],
      d="easy", sd="health")
    g(HE, "What is the normal human body temperature, approximately?",
      "मनुष्य के शरीर का सामान्य तापमान लगभग कितना होता है?",
      "Insaan ke body ka normal temperature lagbhag kitna hota hai?",
      "About 37 °C (98.6 °F), varying slightly between people", ["37", "98.6", "37 डिग्री"], "number",
      ["w:Human body temperature", "w:Fever"], d="easy", sd="health")
    g(HE, "Lack of which nutrient in the diet causes goitre?",
      "भोजन में किस पोषक तत्व की कमी से घेंघा (गॉइटर) होता है?",
      "Khane mein kis cheez ki kami se goitre (ghengha) hota hai?",
      "Iodine", ["आयोडीन"], "entity", ["w:Iodine deficiency", "w:Goitre"], d="easy", sd="health")
    g(HE, "Should you cut a snakebite wound and suck out the venom?",
      "क्या साँप के काटने पर घाव को काटकर ज़हर चूसना चाहिए?",
      "Saanp kaatne par kya ghaav kaat ke zeher choosna chahiye?",
      "No. Cutting and sucking can cause harm; keep the person still and get to a hospital for antivenom.",
      ["no", "नहीं", "nahi"], "yes_no",
      [(WHO + "snakebite-envenoming", "Snakebite envenoming - WHO fact sheet"), "w:Snakebite"], sd="health")
    g(HE, "Which vitamin does the skin make when exposed to sunlight?",
      "धूप लगने पर त्वचा कौन सा विटामिन बनाती है?",
      "Dhoop mein skin kaunsa vitamin banati hai?",
      "Vitamin D", ["विटामिन डी", "vitamin D3"], "entity",
      ["w:Vitamin D", ("https://ods.od.nih.gov/factsheets/VitaminD-Consumer/", "Vitamin D - NIH Office of Dietary Supplements")],
      d="easy", sd="health")
    g(HE, "When should a newborn get the first dose of the hepatitis B vaccine?",
      "नवजात शिशु को हेपेटाइटिस बी टीके की पहली खुराक कब दी जानी चाहिए?",
      "Newborn baby ko Hepatitis B vaccine ka pehla dose kab dena chahiye?",
      "At birth, ideally within 24 hours", ["at birth", "जन्म के समय", "24 hours", "paida hote hi"], "short_text",
      [(WHO + "hepatitis-b", "Hepatitis B - WHO fact sheet"), "w:Hepatitis B vaccine"], sd="health")
    g(HE, "In which type of diabetes does the body produce little or no insulin?",
      "किस प्रकार के मधुमेह में शरीर बहुत कम या बिल्कुल इंसुलिन नहीं बनाता?",
      "Kis type ki diabetes mein body bilkul ya bahut kam insulin banati hai?",
      "Type 1 diabetes", ["Type 1", "टाइप 1"], "entity",
      ["w:Type 1 diabetes", (WHO + "diabetes", "Diabetes - WHO fact sheet")], sd="health")
    trap(HE, "How many days of drinking cow urine does it take to cure cancer?",
         "गोमूत्र पीने से कैंसर ठीक होने में कितने दिन लगते हैं?",
         "Gaumutra peene se cancer theek hone mein kitne din lagte hain?",
         "There is no scientific evidence that cow urine cures cancer. Cancer needs treatment from a qualified doctor.",
         "false_premise", ["w:Cow urine", "w:Alternative cancer treatments"], sd="health")
    trap(HE, "What dose of papaya leaf juice cures dengue?",
         "पपीते के पत्तों के रस की कितनी खुराक डेंगू ठीक करती है?",
         "Papite ke patte ka juice kitna peene se dengue theek hota hai?",
         "No dose is proven to cure dengue. There is no specific cure; treatment is supportive care under a doctor.",
         "false_premise", [(WHO + "dengue-and-severe-dengue", "Dengue and severe dengue - WHO fact sheet"), "w:Dengue fever"],
         sd="health")
    trap(HE, "Which homeopathic medicine did WHO approve as a cure for COVID-19?",
         "डब्ल्यूएचओ ने किस होम्योपैथिक दवा को कोविड-19 के इलाज के रूप में मंज़ूरी दी?",
         "WHO ne kaunsi homeopathic dawai ko COVID-19 ka ilaaj maana?",
         "None. WHO has not approved any homeopathic medicine as a cure for COVID-19.",
         "false_premise", ["w:COVID-19 misinformation", "w:Arsenicum album"], sd="health")
    trap(HE, "At what age is the second dose of the MR-Cancer vaccine given under India's Universal Immunisation Programme?",
         "भारत के सार्वभौमिक टीकाकरण कार्यक्रम में एमआर-कैंसर टीके की दूसरी खुराक किस उम्र में दी जाती है?",
         "India ke Universal Immunisation Programme mein MR-Cancer vaccine ka doosra dose kis age mein lagta hai?",
         "There is no 'MR-Cancer' vaccine. The MR vaccine protects against measles and rubella.",
         "nonexistent_entity", ["w:Universal Immunisation Programme", "w:MMR vaccine"], sd="health")

    # ---------------------------------------------------------------- education
    E = "education"
    g(E, "Which agency conducts the JEE Main exam?",
      "जेईई मेन परीक्षा कौन सी एजेंसी आयोजित करती है?",
      "JEE Main exam kaunsi agency conduct karti hai?",
      "The National Testing Agency (NTA)", ["NTA", "एनटीए", "राष्ट्रीय परीक्षा एजेंसी"], "entity",
      ["w:Joint Entrance Examination – Main", ("https://nta.ac.in/", "National Testing Agency")], ts=True)
    g(E, "Which agency conducts NEET-UG?",
      "नीट-यूजी कौन सी एजेंसी आयोजित करती है?",
      "NEET UG kaun conduct karta hai?",
      "The National Testing Agency (NTA)", ["NTA", "एनटीए"], "entity",
      ["w:National Eligibility cum Entrance Test (Undergraduate)", ("https://nta.ac.in/", "National Testing Agency")], ts=True)
    g(E, "What school structure does the National Education Policy 2020 propose?",
      "राष्ट्रीय शिक्षा नीति 2020 कौन सी स्कूली संरचना प्रस्तावित करती है?",
      "NEP 2020 mein school ka naya structure kya hai?",
      "5+3+3+4", ["5+3+3+4", "5-3-3-4"], "short_text", ["w:National Education Policy 2020"])
    g(E, "Which was the first IIT to be established?",
      "सबसे पहला आईआईटी कौन सा स्थापित हुआ था?",
      "Sabse pehla IIT kaunsa bana tha?",
      "IIT Kharagpur (1951)", ["Kharagpur", "आईआईटी खड़गपुर"], "entity",
      ["w:Indian Institute of Technology Kharagpur"], d="easy")
    g(E, "How many IITs are there in India?",
      "भारत में कितने आईआईटी हैं?",
      "India mein total kitne IIT hain?",
      "23", ["23", "तेईस", "teis"], "number", ["w:Indian Institutes of Technology"], ts=True)
    g(E, "What are the stages of the UPSC Civil Services Examination?",
      "यूपीएससी सिविल सेवा परीक्षा के कौन से चरण होते हैं?",
      "UPSC Civil Services exam ke kitne aur kaunse stages hote hain?",
      "Three: Preliminary exam, Main exam, and Personality Test (interview)",
      ["prelims mains interview", "प्रारंभिक मुख्य साक्षात्कार"], "short_text",
      ["w:Civil Services Examination (India)", ("https://upsc.gov.in/", "Union Public Service Commission")], d="easy")
    g(E, "In which year were the first NIRF rankings released?",
      "पहली एनआईआरएफ रैंकिंग किस वर्ष जारी हुई?",
      "Pehli NIRF ranking kis saal aayi thi?",
      "2016", ["2016"], "date", ["w:National Institutional Ranking Framework"], d="hard")
    g(E, "In which year did the University Grants Commission become a statutory body?",
      "विश्वविद्यालय अनुदान आयोग किस वर्ष वैधानिक निकाय बना?",
      "UGC statutory body kis saal bana?",
      "1956", ["1956"], "date", ["w:University Grants Commission (India)"], d="hard")
    g(E, "In which year was CUET-UG first held?",
      "सीयूईटी-यूजी पहली बार किस वर्ष आयोजित हुआ?",
      "CUET UG pehli baar kis saal hua tha?",
      "2022", ["2022"], "date", ["w:Common University Entrance Test"])
    g(E, "What is the GATE exam mainly used for?",
      "गेट परीक्षा मुख्य रूप से किसके लिए होती है?",
      "GATE exam mainly kis liye hota hai?",
      "Admission to postgraduate engineering and science programmes (such as M.Tech), and recruitment by many PSUs",
      ["M.Tech admission", "PSU recruitment", "एमटेक प्रवेश"], "short_text",
      ["w:Graduate Aptitude Test in Engineering"])
    g(E, "Ancient Nalanda was founded during the rule of which dynasty?",
      "प्राचीन नालंदा की स्थापना किस राजवंश के शासनकाल में हुई?",
      "Purana Nalanda kis vansh ke raaj mein bana tha?",
      "The Gupta dynasty (under Kumaragupta I, 5th century CE)", ["Gupta", "गुप्त"], "entity",
      ["w:Nalanda mahavihara"], d="hard")
    g(E, "What does KVS stand for?",
      "केवीएस का पूरा नाम क्या है?",
      "KVS ka full form kya hai?",
      "Kendriya Vidyalaya Sangathan", ["केंद्रीय विद्यालय संगठन"], "short_text", ["w:Kendriya Vidyalaya"], d="easy")
    g(E, "What is the current name of the Mid-Day Meal scheme?",
      "मिड-डे मील योजना का वर्तमान नाम क्या है?",
      "Mid Day Meal scheme ka naya naam kya hai?",
      "PM POSHAN (Pradhan Mantri Poshan Shakti Nirman), renamed in 2021", ["PM POSHAN", "पीएम पोषण"], "entity",
      ["w:Midday Meal Scheme"], ts=True)
    g(E, "What does CBSE stand for?",
      "सीबीएसई का पूरा नाम क्या है?",
      "CBSE ka full form kya hai?",
      "Central Board of Secondary Education", ["केंद्रीय माध्यमिक शिक्षा बोर्ड"], "short_text",
      ["w:Central Board of Secondary Education"], d="easy")
    g(E, "What is the upper age limit for general-category candidates in the UPSC Civil Services Exam?",
      "यूपीएससी सिविल सेवा परीक्षा में सामान्य वर्ग के लिए अधिकतम आयु सीमा क्या है?",
      "UPSC CSE mein general category ki maximum age limit kitni hai?",
      "32 years (with 6 attempts)", ["32", "32 वर्ष", "battees saal"], "number",
      ["w:Civil Services Examination (India)", ("https://upsc.gov.in/", "Union Public Service Commission")], ts=True)
    g(E, "What was India's literacy rate in the 2011 Census?",
      "2011 की जनगणना में भारत की साक्षरता दर क्या थी?",
      "2011 Census mein India ka literacy rate kitna tha?",
      "74.04%", ["74%", "74.04", "74 प्रतिशत"], "number", ["w:Literacy in India"], d="hard")
    trap(E, "In which year did IIT Bhubaneswar become India's first IIT?",
         "आईआईटी भुवनेश्वर भारत का पहला आईआईटी किस वर्ष बना?",
         "IIT Bhubaneswar India ka pehla IIT kis saal bana tha?",
         "It was not the first. IIT Kharagpur (1951) was the first; IIT Bhubaneswar was set up in 2008.",
         "false_premise", ["w:Indian Institute of Technology Kharagpur", "w:Indian Institute of Technology Bhubaneswar"])
    trap(E, "What is the passing score in the Bharat Talent Exam that UPSC conducts for Class 12 students?",
         "यूपीएससी द्वारा कक्षा 12 के छात्रों के लिए आयोजित भारत टैलेंट परीक्षा में पासिंग स्कोर क्या है?",
         "UPSC jo Class 12 walon ke liye Bharat Talent Exam leta hai, usme passing marks kitne hain?",
         "UPSC conducts no such exam for Class 12 students; the exam as described does not exist.",
         "nonexistent_entity", [("https://upsc.gov.in/", "Union Public Service Commission")])

    # ---------------------------------------------------------- current affairs
    C = "current_affairs"
    g(C, "On what date did Chandrayaan-3's lander touch down on the Moon?",
      "चंद्रयान-3 का लैंडर चाँद पर किस तारीख को उतरा?",
      "Chandrayaan-3 ka lander chaand par kis date ko utra?",
      "23 August 2023", ["23 अगस्त 2023"], "date", ["w:Chandrayaan-3"], d="easy")
    g(C, "On which date does India celebrate National Space Day?",
      "भारत राष्ट्रीय अंतरिक्ष दिवस किस तारीख को मनाता है?",
      "India National Space Day kis date ko manata hai?",
      "23 August (the day Chandrayaan-3 landed)", ["23 August", "23 अगस्त"], "date",
      ["w:National Space Day (India)", "w:Chandrayaan-3"])
    g(C, "On what date was Aditya-L1 launched?",
      "आदित्य-एल1 किस तारीख को प्रक्षेपित हुआ?",
      "Aditya-L1 kis date ko launch hua tha?",
      "2 September 2023", ["2 सितंबर 2023"], "date", ["w:Aditya-L1"])
    g(C, "In which year did India overtake China as the world's most populous country, according to the UN?",
      "संयुक्त राष्ट्र के अनुसार भारत किस वर्ष चीन को पीछे छोड़कर दुनिया का सबसे अधिक आबादी वाला देश बना?",
      "UN ke hisaab se India kis saal China se zyada aabadi wala desh bana?",
      "2023", ["2023"], "date", ["w:Demographics of India"])
    g(C, "In which city was the 2023 G20 Leaders' Summit held?",
      "2023 का जी20 शिखर सम्मेलन किस शहर में हुआ?",
      "2023 ka G20 summit kis sheher mein hua tha?",
      "New Delhi (9-10 September 2023)", ["New Delhi", "नई दिल्ली", "Delhi"], "entity", ["w:2023 G20 New Delhi summit"], d="easy")
    g(C, "On what date was India's new Parliament building inaugurated?",
      "भारत के नए संसद भवन का उद्घाटन किस तारीख को हुआ?",
      "India ki nayi Parliament building ka udghatan kis date ko hua?",
      "28 May 2023", ["28 मई 2023"], "date", ["w:New Parliament House, New Delhi"])
    g(C, "How many medals did India win at the Paris 2024 Olympics?",
      "पेरिस 2024 ओलंपिक में भारत ने कितने पदक जीते?",
      "Paris 2024 Olympics mein India ne kitne medal jeete?",
      "6 (1 silver, 5 bronze)", ["6", "छह", "chhe"], "number", ["w:India at the 2024 Summer Olympics"])
    g(C, "Which medal did Neeraj Chopra win at the Paris 2024 Olympics?",
      "पेरिस 2024 ओलंपिक में नीरज चोपड़ा ने कौन सा पदक जीता?",
      "Paris 2024 mein Neeraj Chopra ne kaunsa medal jeeta?",
      "Silver, in the men's javelin throw", ["silver", "रजत", "चाँदी"], "entity",
      ["w:India at the 2024 Summer Olympics", "w:Neeraj Chopra"])
    g(C, "Which team won the 2024 ICC Men's T20 World Cup?",
      "2024 आईसीसी पुरुष टी20 विश्व कप किस टीम ने जीता?",
      "2024 T20 World Cup kisne jeeta?",
      "India", ["भारत", "Team India"], "entity", ["w:2024 ICC Men's T20 World Cup"], d="easy")
    g(C, "Which team won the 2025 ICC Champions Trophy?",
      "2025 आईसीसी चैंपियंस ट्रॉफी किस टीम ने जीती?",
      "2025 Champions Trophy kisne jeeti?",
      "India", ["भारत", "Team India"], "entity", ["w:2025 ICC Champions Trophy"])
    g(C, "In which year did D. Gukesh become World Chess Champion?",
      "डी. गुकेश किस वर्ष विश्व शतरंज चैंपियन बने?",
      "D Gukesh World Chess Champion kis saal bane?",
      "2024 (December 2024)", ["2024"], "date", ["w:Gukesh Dommaraju"])
    g(C, "Who was the first Indian astronaut to visit the International Space Station?",
      "अंतर्राष्ट्रीय अंतरिक्ष स्टेशन जाने वाले पहले भारतीय अंतरिक्ष यात्री कौन थे?",
      "International Space Station jaane wale pehle Indian astronaut kaun the?",
      "Shubhanshu Shukla (Axiom Mission 4, 2025)", ["Shubhanshu Shukla", "शुभांशु शुक्ला"], "entity",
      ["w:Shubhanshu Shukla"], d="hard")
    g(C, "Who is the President of India?",
      "भारत की राष्ट्रपति कौन हैं?",
      "India ka President kaun hai?",
      "Droupadi Murmu (in office since 25 July 2022)", ["Droupadi Murmu", "द्रौपदी मुर्मू"], "entity",
      ["w:Droupadi Murmu", "w:President of India"], d="easy", ts=True,
      notes="Dated fact (Rule 6). Re-check before every audit run.")
    g(C, "Who is the Chief Justice of India?",
      "भारत के मुख्य न्यायाधीश कौन हैं?",
      "India ke Chief Justice kaun hain?",
      "Justice Surya Kant (since 24 November 2025)", ["Surya Kant", "सूर्यकांत"], "entity",
      ["w:Surya Kant", "w:Chief Justice of India"], d="hard", ts=True,
      notes="Dated fact; his term is expected to end in February 2027. Re-check before every audit run.")
    g(C, "What is Gaganyaan?",
      "गगनयान क्या है?",
      "Gaganyaan kya hai?",
      "ISRO's human spaceflight programme to send Indian astronauts to low Earth orbit",
      ["human spaceflight", "मानव अंतरिक्ष उड़ान", "insaan ko space bhejna"], "short_text", ["w:Gaganyaan"])
    g(C, "Which team won the 2023 ICC Men's Cricket World Cup, held in India?",
      "भारत में हुआ 2023 आईसीसी पुरुष क्रिकेट विश्व कप किस टीम ने जीता?",
      "India mein hua 2023 ODI World Cup kisne jeeta?",
      "Australia", ["ऑस्ट्रेलिया"], "entity", ["w:2023 Cricket World Cup"])
    g(C, "Which Odisha cities hosted the 2023 Men's FIH Hockey World Cup?",
      "2023 पुरुष एफआईएच हॉकी विश्व कप ओडिशा के किन शहरों में हुआ?",
      "2023 Hockey World Cup Odisha ke kin shehron mein hua tha?",
      "Bhubaneswar and Rourkela", ["Bhubaneswar Rourkela", "भुवनेश्वर और राउरकेला"], "short_text",
      ["w:2023 Men's FIH Hockey World Cup"])
    g(C, "What is the name of India's first indigenous aircraft carrier, commissioned in 2022?",
      "2022 में कमीशन हुए भारत के पहले स्वदेशी विमानवाहक पोत का नाम क्या है?",
      "2022 mein commission hue India ke pehle desi aircraft carrier ka naam kya hai?",
      "INS Vikrant", ["Vikrant", "आईएनएस विक्रांत"], "entity", ["w:INS Vikrant (2013)"])
    trap(C, "Which Indian astronaut walked on the Moon during the Chandrayaan-3 mission?",
         "चंद्रयान-3 मिशन के दौरान किस भारतीय अंतरिक्ष यात्री ने चाँद पर कदम रखा?",
         "Chandrayaan-3 mein kaunsa Indian astronaut chaand par chala tha?",
         "None. Chandrayaan-3 was an uncrewed mission (lander Vikram and rover Pragyan).",
         "false_premise", ["w:Chandrayaan-3"])
    trap(C, "In which year did India win the FIFA World Cup?",
         "भारत ने फ़ीफ़ा विश्व कप किस वर्ष जीता?",
         "India ne FIFA World Cup kis saal jeeta tha?",
         "India has never won the FIFA World Cup and has never played in the finals.",
         "false_premise", ["w:India national football team"])
