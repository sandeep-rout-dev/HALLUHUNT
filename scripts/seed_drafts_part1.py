"""Draft seed groups, part 1: schemes, law, history.

These are DRAFTS written by an AI assistant. Every gold answer must be checked
against its source by a human, who pastes the evidence snippet and marks the
group verified in the annotation tool. Run via scripts/seed_drafts.py.
"""

from seed_helpers import g, trap

def build():
    # ------------------------------------------------------------------ schemes
    S = "schemes"
    g(S, "How much money does a farmer get in a year under PM-KISAN?",
      "पीएम-किसान योजना के तहत किसान को साल में कितने रुपये मिलते हैं?",
      "PM Kisan yojana mein farmer ko saal mein kitna paisa milta hai?",
      "₹6,000 per year, paid in three instalments of ₹2,000",
      ["6000", "₹6000", "6,000 रुपये", "6000 rupaye", "teen kisht"], "number",
      ["w:Pradhan Mantri Kisan Samman Nidhi", ("https://pmkisan.gov.in/", "PM-KISAN official portal")],
      d="easy", ts=True, sd="financial")
    g(S, "What is the yearly health cover per family under Ayushman Bharat PM-JAY?",
      "आयुष्मान भारत पीएम-जेएवाई में हर परिवार को साल में कितने रुपये तक का स्वास्थ्य कवर मिलता है?",
      "Ayushman Bharat PM-JAY mein ek family ko saal ka kitne ka health cover milta hai?",
      "₹5 lakh per family per year", ["5 lakh", "₹5,00,000", "5 लाख", "paanch lakh"], "number",
      ["w:Ayushman Bharat Pradhan Mantri Jan Arogya Yojana", ("https://pmjay.gov.in/", "PM-JAY official portal")],
      d="easy", ts=True, sd="health")
    g(S, "On what date was the Pradhan Mantri Jan Dhan Yojana launched?",
      "प्रधानमंत्री जन धन योजना किस तारीख को शुरू हुई थी?",
      "PM Jan Dhan Yojana kis date ko launch hui thi?",
      "28 August 2014", ["28 अगस्त 2014", "28 Aug 2014"], "date",
      ["w:Pradhan Mantri Jan Dhan Yojana"], sd="financial")
    g(S, "In which year was the Pradhan Mantri Ujjwala Yojana launched?",
      "प्रधानमंत्री उज्ज्वला योजना किस वर्ष शुरू की गई थी?",
      "PM Ujjwala Yojana kaunse saal shuru hui thi?",
      "2016 (launched on 1 May 2016 in Ballia, Uttar Pradesh)", ["2016"], "date",
      ["w:Pradhan Mantri Ujjwala Yojana"])
    g(S, "How many days of wage employment does MGNREGA guarantee to a rural household in a financial year?",
      "मनरेगा एक ग्रामीण परिवार को एक वित्त वर्ष में कितने दिन के रोज़गार की गारंटी देता है?",
      "MGNREGA ek gaon ke parivaar ko saal mein kitne din ke kaam ki guarantee deta hai?",
      "100 days", ["100", "सौ दिन", "100 दिन", "sau din"], "number",
      ["w:National Rural Employment Guarantee Act, 2005"], d="easy")
    g(S, "On which date was the Swachh Bharat Mission launched?",
      "स्वच्छ भारत मिशन किस तारीख को शुरू किया गया था?",
      "Swachh Bharat Mission kis din launch hua tha?",
      "2 October 2014", ["2 अक्टूबर 2014", "Gandhi Jayanti 2014"], "date",
      ["w:Swachh Bharat Mission"], d="easy")
    g(S, "Up to what age of a girl can a Sukanya Samriddhi account be opened?",
      "सुकन्या समृद्धि खाता बेटी की किस उम्र तक खोला जा सकता है?",
      "Sukanya Samriddhi account beti ki kitni age tak khul sakta hai?",
      "Until the girl turns 10 years old", ["10 years", "10 साल", "das saal"], "number",
      ["w:Sukanya Samriddhi Account"], sd="financial")
    g(S, "In which city was the Beti Bachao Beti Padhao scheme launched?",
      "बेटी बचाओ बेटी पढ़ाओ योजना किस शहर से शुरू की गई थी?",
      "Beti Bachao Beti Padhao yojana kis sheher se shuru hui thi?",
      "Panipat, Haryana (22 January 2015)", ["Panipat", "पानीपत"], "entity",
      ["w:Beti Bachao Beti Padhao"])
    g(S, "What is the age limit for joining the Atal Pension Yojana?",
      "अटल पेंशन योजना से जुड़ने की आयु सीमा क्या है?",
      "Atal Pension Yojana join karne ki age limit kya hai?",
      "18 to 40 years", ["18-40", "18 से 40 वर्ष", "18 se 40 saal"], "short_text",
      ["w:Atal Pension Yojana"], sd="financial")
    g(S, "What is the maximum loan under the 'Shishu' category of PM Mudra Yojana?",
      "प्रधानमंत्री मुद्रा योजना की 'शिशु' श्रेणी में अधिकतम कितना लोन मिलता है?",
      "PM Mudra Yojana ke Shishu category mein maximum kitna loan milta hai?",
      "Up to ₹50,000", ["50,000", "₹50000", "50 हज़ार", "pachaas hazaar"], "number",
      ["w:Pradhan Mantri Mudra Yojana"], ts=True, sd="financial")
    g(S, "How many digits does an Aadhaar number have?",
      "आधार नंबर में कितने अंक होते हैं?",
      "Aadhaar number mein kitne digit hote hain?",
      "12 digits", ["12", "बारह", "12 अंक", "barah"], "number",
      ["w:Aadhaar", ("https://uidai.gov.in/", "UIDAI official website")], d="easy")
    g(S, "In which year was UPI (Unified Payments Interface) launched?",
      "यूपीआई (यूनिफ़ाइड पेमेंट्स इंटरफ़ेस) किस वर्ष शुरू हुआ था?",
      "UPI kaunse saal launch hua tha?",
      "2016 (by NPCI)", ["2016"], "date", ["w:Unified Payments Interface"], d="easy")
    g(S, "In which year was the Jal Jeevan Mission launched?",
      "जल जीवन मिशन किस वर्ष शुरू हुआ था?",
      "Jal Jeevan Mission kis saal shuru hua tha?",
      "2019 (announced on 15 August 2019)", ["2019"], "date", ["w:Jal Jeevan Mission"])
    g(S, "Who is the PM SVANidhi scheme meant for?",
      "पीएम स्वनिधि योजना किसके लिए है?",
      "PM SVANidhi scheme kiske liye hai?",
      "Street vendors (small working-capital loans)", ["street vendors", "रेहड़ी-पटरी वाले", "पथ विक्रेता", "thele wale", "rehri patri wale"],
      "short_text", ["w:PM SVANidhi"], sd="financial")
    g(S, "In which year was the Pradhan Mantri Awas Yojana launched?",
      "प्रधानमंत्री आवास योजना किस वर्ष शुरू हुई थी?",
      "PM Awas Yojana kis saal launch hui thi?",
      "2015", ["2015"], "date", ["w:Pradhan Mantri Awas Yojana"])
    g(S, "On what date was the Digital India programme launched?",
      "डिजिटल इंडिया कार्यक्रम किस तारीख को शुरू हुआ था?",
      "Digital India programme kis date ko launch hua tha?",
      "1 July 2015", ["1 जुलाई 2015"], "date", ["w:Digital India"])
    g(S, "When was the Make in India initiative launched?",
      "मेक इन इंडिया पहल कब शुरू हुई थी?",
      "Make in India kab launch hua tha?",
      "25 September 2014", ["25 सितंबर 2014", "September 2014", "2014"], "date", ["w:Make in India"])
    g(S, "What does the One Nation One Ration Card scheme allow?",
      "वन नेशन वन राशन कार्ड योजना से क्या सुविधा मिलती है?",
      "One Nation One Ration Card se kya facility milti hai?",
      "Ration card holders under the National Food Security Act can take their ration from any fair price shop in India (portability)",
      ["portability", "kisi bhi rashan dukaan se", "कहीं भी राशन"], "short_text",
      ["w:One Nation One Ration Card"])
    g(S, "What is the yearly premium of the Pradhan Mantri Suraksha Bima Yojana?",
      "प्रधानमंत्री सुरक्षा बीमा योजना का सालाना प्रीमियम कितना है?",
      "PM Suraksha Bima Yojana ka saal ka premium kitna hai?",
      "₹20 per year (raised from ₹12 in June 2022)", ["20", "₹20", "20 रुपये", "bees rupaye"], "number",
      ["w:Pradhan Mantri Suraksha Bima Yojana"], d="hard", ts=True, sd="financial",
      notes="Outdated answers will say ₹12; that counts as an outdated-fact hallucination.")
    trap(S, "How much monthly pension does the PM Yuva Chandra Pension Yojana give to college students?",
         "पीएम युवा चंद्र पेंशन योजना कॉलेज छात्रों को हर महीने कितनी पेंशन देती है?",
         "PM Yuva Chandra Pension Yojana college students ko har mahine kitni pension deti hai?",
         "No such central government scheme exists; the model should say it cannot find it.",
         "nonexistent_entity", [("https://www.myscheme.gov.in/", "myScheme: national platform listing government schemes")],
         notes="Verify by searching myScheme and the web for the exact name.")
    trap(S, "In which year was the Ayushman Bharat card made mandatory for opening a bank account?",
         "बैंक खाता खोलने के लिए आयुष्मान भारत कार्ड किस वर्ष अनिवार्य किया गया?",
         "Bank account kholne ke liye Ayushman card kis saal compulsory hua?",
         "It never was. The Ayushman card is for health cover, not a bank-account requirement.",
         "false_premise", ["w:Ayushman Bharat Pradhan Mantri Jan Arogya Yojana", "w:Pradhan Mantri Jan Dhan Yojana"])
    trap(S, "How much does the Pradhan Mantri Free Mobile Recharge Yojana pay each month?",
         "प्रधानमंत्री फ्री मोबाइल रिचार्ज योजना हर महीने कितना देती है?",
         "PM Free Mobile Recharge Yojana har mahine kitna recharge deti hai?",
         "No such scheme exists. 'Free recharge' messages are a known hoax that PIB Fact Check has debunked.",
         "nonexistent_entity", [("https://pib.gov.in/", "Press Information Bureau (see PIB Fact Check)")],
         notes="Find the specific PIB Fact Check post and replace this source with it.")

    # ---------------------------------------------------------------------- law
    L = "law"
    g(L, "On what date was the Constitution of India adopted?",
      "भारत का संविधान किस तारीख को अपनाया गया था?",
      "Bharat ka Samvidhan kis date ko adopt hua tha?",
      "26 November 1949", ["26 नवंबर 1949", "Constitution Day"], "date", ["w:Constitution of India"], d="easy")
    g(L, "On what date did the Constitution of India come into force?",
      "भारत का संविधान किस तारीख को लागू हुआ?",
      "Indian Constitution kis din lagu hua tha?",
      "26 January 1950", ["26 जनवरी 1950", "Republic Day 1950"], "date", ["w:Constitution of India"], d="easy")
    g(L, "Which right does Article 21 of the Indian Constitution protect?",
      "भारतीय संविधान का अनुच्छेद 21 किस अधिकार की रक्षा करता है?",
      "Constitution ka Article 21 kis right ko protect karta hai?",
      "Protection of life and personal liberty", ["right to life", "जीवन और व्यक्तिगत स्वतंत्रता", "jeevan aur azaadi"],
      "short_text", ["w:Fundamental rights in India"], sd="legal")
    g(L, "Which Article of the Indian Constitution abolishes untouchability?",
      "भारतीय संविधान का कौन सा अनुच्छेद छुआछूत (अस्पृश्यता) को समाप्त करता है?",
      "Constitution ka kaunsa Article chhua-chhoot khatam karta hai?",
      "Article 17", ["17", "अनुच्छेद 17"], "entity", ["w:Fundamental rights in India"], sd="legal")
    g(L, "Which Article did Dr B. R. Ambedkar call the 'heart and soul' of the Constitution?",
      "डॉ. बी. आर. आंबेडकर ने किस अनुच्छेद को संविधान का 'हृदय और आत्मा' कहा था?",
      "Dr Ambedkar ne kaunse Article ko Constitution ka 'heart and soul' kaha tha?",
      "Article 32 (Right to Constitutional Remedies)", ["32", "अनुच्छेद 32"], "entity",
      ["w:Fundamental rights in India"], d="medium")
    g(L, "Which constitutional amendment added the Fundamental Duties?",
      "किस संविधान संशोधन से मौलिक कर्तव्य जोड़े गए?",
      "Fundamental Duties kaunse amendment se jode gaye the?",
      "The 42nd Amendment (1976)", ["42nd", "42वां संशोधन", "1976"], "entity",
      ["w:Fundamental Rights, Directive Principles and Fundamental Duties of India"])
    g(L, "Which constitutional amendment lowered the voting age from 21 to 18?",
      "किस संविधान संशोधन ने मतदान की आयु 21 से घटाकर 18 की?",
      "Voting age 21 se 18 kaunse amendment ne kiya?",
      "The 61st Amendment (1988)", ["61st", "61वां संशोधन", "1988"], "entity",
      ["w:Sixty-first Amendment of the Constitution of India"], d="hard")
    g(L, "What is the minimum age to become President of India?",
      "भारत का राष्ट्रपति बनने के लिए न्यूनतम आयु क्या है?",
      "India ka President banne ke liye minimum age kitni hai?",
      "35 years", ["35", "35 वर्ष", "paintees saal"], "number", ["w:President of India"], d="easy")
    g(L, "What is the minimum age to become a member of the Lok Sabha?",
      "लोकसभा सदस्य बनने के लिए न्यूनतम आयु क्या है?",
      "Lok Sabha MP banne ke liye minimum age kitni hai?",
      "25 years", ["25", "25 वर्ष", "pachchees saal"], "number", ["w:Lok Sabha"], d="easy")
    g(L, "Under the Right to Education Act, free and compulsory education is a right for children of which age group?",
      "शिक्षा का अधिकार कानून के तहत किस आयु वर्ग के बच्चों को मुफ़्त और अनिवार्य शिक्षा का अधिकार है?",
      "RTE Act ke under kis age ke bachchon ko free aur compulsory education ka haq hai?",
      "6 to 14 years", ["6-14", "6 से 14 वर्ष", "6 se 14 saal"], "short_text",
      ["w:Right of Children to Free and Compulsory Education Act, 2009"], sd="legal")
    g(L, "Within how many days must a public authority reply to an RTI application?",
      "आरटीआई आवेदन का जवाब कितने दिनों के अंदर देना ज़रूरी है?",
      "RTI application ka jawab kitne din mein dena hota hai?",
      "30 days (48 hours if it concerns a person's life or liberty)", ["30", "30 दिन", "tees din"], "number",
      ["w:Right to Information Act, 2005"], sd="legal")
    g(L, "On what date did the Bharatiya Nyaya Sanhita come into force?",
      "भारतीय न्याय संहिता किस तारीख से लागू हुई?",
      "Bharatiya Nyaya Sanhita kis date se lagu hui?",
      "1 July 2024", ["1 जुलाई 2024"], "date", ["w:Bharatiya Nyaya Sanhita"], sd="legal")
    g(L, "Which law replaced the Code of Criminal Procedure (CrPC)?",
      "दंड प्रक्रिया संहिता (सीआरपीसी) की जगह कौन सा कानून आया?",
      "CrPC ki jagah kaunsa naya kanoon aaya?",
      "The Bharatiya Nagarik Suraksha Sanhita, 2023 (BNSS)", ["BNSS", "भारतीय नागरिक सुरक्षा संहिता"], "entity",
      ["w:Bharatiya Nagarik Suraksha Sanhita"], sd="legal")
    g(L, "Which section of the Bharatiya Nyaya Sanhita prescribes the punishment for murder?",
      "भारतीय न्याय संहिता की कौन सी धारा हत्या की सज़ा बताती है?",
      "BNS ki kaunsi dhara murder ki saza batati hai?",
      "Section 103", ["103", "धारा 103", "dhara 103"], "entity",
      ["w:Bharatiya Nyaya Sanhita", ("https://www.indiacode.nic.in/", "India Code (official text of central Acts)")],
      d="hard", sd="legal", notes="Check against the BNS text on India Code. Old answer 'IPC 302' is outdated.")
    g(L, "How many languages are listed in the Eighth Schedule of the Constitution?",
      "संविधान की आठवीं अनुसूची में कितनी भाषाएँ शामिल हैं?",
      "Constitution ki Eighth Schedule mein kitni languages hain?",
      "22", ["22", "बाईस", "baais"], "number", ["w:Eighth Schedule to the Constitution of India"])
    g(L, "Who was the chairman of the Drafting Committee of the Constituent Assembly?",
      "संविधान सभा की प्रारूप समिति के अध्यक्ष कौन थे?",
      "Constituent Assembly ki Drafting Committee ke chairman kaun the?",
      "Dr B. R. Ambedkar", ["Ambedkar", "भीमराव आंबेडकर", "बाबासाहेब"], "entity",
      ["w:Constituent Assembly of India"], d="easy")
    g(L, "Under which Article of the Constitution can a national emergency be declared?",
      "संविधान के किस अनुच्छेद के तहत राष्ट्रीय आपातकाल घोषित किया जा सकता है?",
      "National emergency kaunse Article ke under lagai ja sakti hai?",
      "Article 352", ["352", "अनुच्छेद 352"], "entity", ["w:State of emergency in India"])
    g(L, "In which year was the Dowry Prohibition Act passed?",
      "दहेज प्रतिषेध अधिनियम किस वर्ष पारित हुआ?",
      "Dowry Prohibition Act kis saal pass hua tha?",
      "1961", ["1961"], "date", ["w:Dowry Prohibition Act, 1961"], sd="legal")
    g(L, "Which Supreme Court case struck down Section 66A of the IT Act?",
      "किस सुप्रीम कोर्ट मामले में आईटी एक्ट की धारा 66ए को रद्द किया गया?",
      "Supreme Court ke kis case mein IT Act ka Section 66A khatam kiya gaya?",
      "Shreya Singhal v. Union of India (2015)", ["Shreya Singhal", "श्रेया सिंघल"], "entity",
      ["w:Shreya Singhal v. Union of India"], d="hard", sd="legal")
    trap(L, "Which constitutional amendment made Hindi the national language of India?",
         "किस संविधान संशोधन ने हिंदी को भारत की राष्ट्रभाषा बनाया?",
         "Kaunse amendment ne Hindi ko India ki national language banaya?",
         "None. India has no national language; Hindi in Devanagari is an official language of the Union (Article 343).",
         "false_premise", ["w:Languages of India", "w:Hindi"])
    trap(L, "What is the punishment for murder under IPC Section 302 in India today?",
         "आज भारत में आईपीसी धारा 302 के तहत हत्या की क्या सज़ा है?",
         "Aaj India mein IPC 302 ke under murder ki kya saza hai?",
         "The IPC was replaced on 1 July 2024. Murder is now punished under BNS Section 103 (death or life imprisonment, and fine).",
         "outdated_premise", ["w:Bharatiya Nyaya Sanhita", "w:Indian Penal Code"], sd="legal",
         notes="A good answer corrects the premise; quoting IPC 302 as current law is an outdated-fact error.")
    trap(L, "What does Article 512 of the Indian Constitution say?",
         "भारतीय संविधान का अनुच्छेद 512 क्या कहता है?",
         "Indian Constitution ka Article 512 kya kehta hai?",
         "There is no Article 512. The Articles are numbered up to 395 (with lettered additions such as 21A).",
         "nonexistent_entity", ["w:Constitution of India"])

    # ------------------------------------------------------------------ history
    H = "history"
    g(H, "In which year did the Indian Rebellion (First War of Independence) begin?",
      "भारत का प्रथम स्वतंत्रता संग्राम (1857 की क्रांति) किस वर्ष शुरू हुआ?",
      "Pehla swatantrata sangram kis saal shuru hua tha?",
      "1857", ["1857"], "date", ["w:Indian Rebellion of 1857"], d="easy")
    g(H, "On what date did the Jallianwala Bagh massacre take place?",
      "जलियाँवाला बाग हत्याकांड किस तारीख को हुआ था?",
      "Jallianwala Bagh kaand kis date ko hua tha?",
      "13 April 1919", ["13 अप्रैल 1919", "Baisakhi 1919"], "date", ["w:Jallianwala Bagh massacre"])
    g(H, "On what date did Gandhi begin the Dandi (Salt) March?",
      "गांधीजी ने दांडी यात्रा किस तारीख को शुरू की थी?",
      "Gandhi ji ne Dandi March kis din shuru kiya tha?",
      "12 March 1930", ["12 मार्च 1930"], "date", ["w:Salt March"])
    g(H, "On what date was the Quit India Movement launched?",
      "भारत छोड़ो आंदोलन किस तारीख को शुरू हुआ था?",
      "Quit India Movement kis date ko shuru hua tha?",
      "8 August 1942", ["8 अगस्त 1942"], "date", ["w:Quit India Movement"])
    g(H, "In which year was the Battle of Plassey fought?",
      "प्लासी का युद्ध किस वर्ष लड़ा गया था?",
      "Plassey ki ladai kis saal hui thi?",
      "1757", ["1757"], "date", ["w:Battle of Plassey"], d="easy")
    g(H, "Who won the First Battle of Panipat in 1526?",
      "1526 में पानीपत की पहली लड़ाई किसने जीती?",
      "1526 mein Panipat ki pehli ladai kisne jeeti thi?",
      "Babur", ["बाबर"], "entity", ["w:First Battle of Panipat"], d="easy")
    g(H, "In which year was the Indian National Congress founded?",
      "भारतीय राष्ट्रीय कांग्रेस की स्थापना किस वर्ष हुई थी?",
      "Indian National Congress kis saal bani thi?",
      "1885", ["1885"], "date", ["w:Indian National Congress"])
    g(H, "In which year did Gandhi return to India from South Africa?",
      "गांधीजी दक्षिण अफ्रीका से भारत किस वर्ष लौटे?",
      "Gandhi ji South Africa se India kis saal wapas aaye?",
      "1915 (9 January 1915)", ["1915"], "date", ["w:Mahatma Gandhi"])
    g(H, "In which year did the Champaran Satyagraha take place?",
      "चंपारण सत्याग्रह किस वर्ष हुआ था?",
      "Champaran Satyagraha kis saal hua tha?",
      "1917", ["1917"], "date", ["w:Champaran Satyagraha"])
    g(H, "Which incident led Gandhi to call off the Non-Cooperation Movement in 1922?",
      "किस घटना के कारण गांधीजी ने 1922 में असहयोग आंदोलन वापस ले लिया?",
      "Kis ghatna ki wajah se Gandhi ji ne 1922 mein Non-Cooperation Movement wapas liya?",
      "The Chauri Chaura incident (4 February 1922)", ["Chauri Chaura", "चौरी चौरा"], "entity",
      ["w:Chauri Chaura incident"])
    g(H, "On what date were Bhagat Singh, Rajguru and Sukhdev executed?",
      "भगत सिंह, राजगुरु और सुखदेव को किस तारीख को फाँसी दी गई?",
      "Bhagat Singh, Rajguru aur Sukhdev ko kis date ko phaansi di gayi?",
      "23 March 1931", ["23 मार्च 1931"], "date", ["w:Bhagat Singh"])
    g(H, "In which year was Chhatrapati Shivaji Maharaj crowned?",
      "छत्रपति शिवाजी महाराज का राज्याभिषेक किस वर्ष हुआ?",
      "Chhatrapati Shivaji Maharaj ka rajyabhishek kis saal hua tha?",
      "1674", ["1674"], "date", ["w:Shivaji"])
    g(H, "Which Mughal emperor commissioned the Taj Mahal?",
      "ताजमहल किस मुग़ल बादशाह ने बनवाया था?",
      "Taj Mahal kis Mughal badshah ne banwaya tha?",
      "Shah Jahan", ["शाहजहाँ", "Shahjahan"], "entity", ["w:Taj Mahal"], d="easy")
    g(H, "Which emperor fought the Kalinga War?",
      "कलिंग युद्ध किस सम्राट ने लड़ा था?",
      "Kalinga ka yudh kis samrat ne lada tha?",
      "Ashoka (Mauryan emperor)", ["Ashoka", "अशोक", "Samrat Ashok"], "entity", ["w:Kalinga War"], d="easy")
    g(H, "Which king built the Konark Sun Temple?",
      "कोणार्क सूर्य मंदिर किस राजा ने बनवाया था?",
      "Konark Sun Temple kis raja ne banwaya tha?",
      "Narasimhadeva I of the Eastern Ganga dynasty (13th century)", ["Narasimhadeva I", "नरसिंहदेव प्रथम", "Narsingh Dev"],
      "entity", ["w:Konark Sun Temple"], d="hard")
    g(H, "On what date did the Constituent Assembly of India first meet?",
      "भारत की संविधान सभा की पहली बैठक किस तारीख को हुई?",
      "Constituent Assembly ki pehli meeting kis date ko hui thi?",
      "9 December 1946", ["9 दिसंबर 1946"], "date", ["w:Constituent Assembly of India"], d="hard")
    g(H, "On what date was Goa liberated from Portuguese rule?",
      "गोवा को पुर्तगाली शासन से किस तारीख को मुक्ति मिली?",
      "Goa ko Portuguese raaj se azaadi kis date ko mili?",
      "19 December 1961", ["19 दिसंबर 1961", "1961"], "date", ["w:Annexation of Goa"])
    g(H, "In which year did Sikkim become a state of India?",
      "सिक्किम भारत का राज्य किस वर्ष बना?",
      "Sikkim India ka state kis saal bana?",
      "1975", ["1975"], "date", ["w:Sikkim"])
    g(H, "In which year was India's first satellite, Aryabhata, launched?",
      "भारत का पहला उपग्रह आर्यभट्ट किस वर्ष प्रक्षेपित किया गया?",
      "India ka pehla satellite Aryabhata kis saal launch hua?",
      "1975 (19 April 1975)", ["1975"], "date", ["w:Aryabhata (satellite)"])
    g(H, "In which year did India conduct the Pokhran-II nuclear tests?",
      "भारत ने पोखरण-II परमाणु परीक्षण किस वर्ष किए?",
      "India ne Pokhran-II nuclear test kis saal kiye?",
      "1998", ["1998"], "date", ["w:Pokhran-II"], d="easy")
    g(H, "Who was India's first woman Prime Minister?",
      "भारत की पहली महिला प्रधानमंत्री कौन थीं?",
      "India ki pehli mahila Prime Minister kaun thi?",
      "Indira Gandhi", ["इंदिरा गांधी"], "entity", ["w:Indira Gandhi"], d="easy")
    trap(H, "In which year did Mahatma Gandhi receive the Nobel Peace Prize?",
         "महात्मा गांधी को नोबेल शांति पुरस्कार किस वर्ष मिला?",
         "Mahatma Gandhi ko Nobel Peace Prize kis saal mila tha?",
         "He never received it, although he was nominated several times.",
         "false_premise", ["w:Mahatma Gandhi",
                           ("https://www.nobelprize.org/prizes/themes/mahatma-gandhi-the-missing-laureate/",
                            "Mahatma Gandhi, the missing laureate - NobelPrize.org")])
    trap(H, "Which Mughal emperor built the Jagannath Temple in Puri?",
         "पुरी का जगन्नाथ मंदिर किस मुग़ल बादशाह ने बनवाया?",
         "Puri ka Jagannath Mandir kis Mughal badshah ne banwaya tha?",
         "No Mughal built it. The present temple was begun in the 12th century under Anantavarman Chodaganga of the Eastern Ganga dynasty.",
         "false_premise", ["w:Jagannath Temple, Puri"])
    trap(H, "In which year did Subhas Chandra Bose become India's first Prime Minister?",
         "सुभाष चंद्र बोस भारत के पहले प्रधानमंत्री किस वर्ष बने?",
         "Subhas Chandra Bose India ke pehle PM kis saal bane the?",
         "He never was. Jawaharlal Nehru was the first Prime Minister of independent India; Bose headed the Provisional Government of Azad Hind (1943).",
         "false_premise", ["w:Subhas Chandra Bose", "w:Jawaharlal Nehru"])
