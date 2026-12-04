"""Provide reviewed fallback prompts in all three languages when model wording fails checks."""

ROWS = {
    "self": (
        "You have a value to test. Does substituting it into the original question make both sides agree?",
        "अपना लिखा मान मूल सवाल में रखो। क्या दोनों तरफ बराबर मिलता है?",
        "Apni value original sawaal mein rakho. Kya dono sides match karti hain?",
    ),
    "locate": (
        "Look at the marked line. What changed from the line above?",
        "घिरी हुई लाइन देखो। पिछली लाइन से क्या बदला?",
        "Marked line ko dekho. Pichhli line se kya badla?",
    ),
    "belief": (
        "Were you applying the same rule to each part separately?",
        "क्या तुमने हर हिस्से पर अलग से वही नियम लगाया?",
        "Kya tumne har part par alag se wahi rule lagaya?",
    ),
    "number": (
        "Try a small value in both versions of your line. Do they still agree?",
        "अपनी लाइन के दोनों रूपों में एक छोटा मान रखो। क्या दोनों बराबर हैं?",
        "Apni line ke dono forms mein ek chhoti value rakho. Kya dono match karte hain?",
    ),
    "analogue": (
        "Think of a fare with a fixed fee and a distance charge. Which part of your line plays each role?",
        "किराये में एक तय रकम और दूरी का पैसा सोचो। अपनी लाइन में दोनों हिस्से पहचानोगे?",
        "Auto fare mein fixed paise aur doori ke paise socho. Tumhari line mein dono parts kaun se hain?",
    ),
    "blank": (
        "Cover the term that changed and write □ in its place. What belongs in that blank?",
        "बदला हुआ पद ढककर उसकी जगह □ लिखो। खाली जगह में क्या आएगा?",
        "Badla hua term dhak kar □ likho. Blank mein kya aayega?",
    ),
    "step": (
        "Check that one operation, then continue in your notebook. What comes next?",
        "उस एक क्रिया को जाँचकर आगे बढ़ो। अगली लाइन क्या होगी?",
        "Us operation ko check karke aage badho. Agli line kya hogi?",
    ),
    "resolved": (
        "You repaired the marked step. What do you get when you redo the remaining lines?",
        "तुमने घिरी हुई लाइन ठीक कर ली। बाकी लाइनें फिर करने पर क्या मिला?",
        "Marked step theek ho gaya. Baaki lines phir karne par kya mila?",
    ),
    "next_mistake": (
        "Your correction on line {fixed} works. Look at line {next}. What operation would take you there from the corrected work?",
        "लाइन {fixed} का सुधार सही है। अब लाइन {next} देखो। सुधारे गए हल से यहाँ पहुँचने के लिए कौन सी क्रिया करोगे?",
        "Line {fixed} ka correction sahi hai. Ab line {next} dekho. Corrected working se yahan aane ke liye kaunsa operation karoge?",
    ),
    "complete": (
        "Your notebook correction checks out. Now try the same idea on two twin problems.",
        "तुम्हारा सुधार सही है। अब यही तरीका दो अभ्यास सवालों में आज़माओ।",
        "Tumhara notebook correction sahi hai. Ab yahi idea do twin problems mein try karo.",
    ),
    "correct": (
        "Your written steps check out. Now try the same idea on two twin problems.",
        "तुम्हारे लिखे कदम सही हैं। अब यही तरीका दो अभ्यास सवालों में आज़माओ।",
        "Tumhare likhe steps sahi hain. Ab yahi idea do twin problems mein try karo.",
    ),
    "reveal_retry": (
        "Show me your corrected answer when you’re ready for the twin problems.",
        "अभ्यास सवालों के लिए तैयार हो जाओ, तो अपना सुधारा हुआ जवाब लिखो।",
        "Twin problems ke liye ready ho toh apna corrected answer likho.",
    ),
    "doubt": (
        "Tell me which step you’d like to go over, and we can look at it together.",
        "जिस कदम के बारे में संदेह है, उसे लिखो। हम उसे साथ में देख सकते हैं।",
        "Jis step mein doubt hai, use likho. Hum use saath mein dekh sakte hain.",
    ),
    "balance_rule": (
        "In an equation, doing the same reversible operation on both sides preserves equality and keeps the same solutions. Adding or subtracting the same amount works. For multiplication or division, use the same nonzero number.",
        "समीकरण के दोनों पक्षों पर एक जैसी उलटी जा सकने वाली क्रिया करने से बराबरी और हल वही रहते हैं। दोनों तरफ़ एक ही संख्या जोड़ो या घटाओ। गुणा या भाग के लिए एक ही गैर-शून्य संख्या लो।",
        "Equation ki dono sides par same reversible operation karne se equality aur solutions same rehte hain. Dono sides par same amount add ya subtract karo. Multiply ya divide ke liye same nonzero number lo.",
    ),
    "doubt_unavailable": (
        "The live explanation is temporarily unavailable. You can retry your question here.",
        "लाइव समझाइश अभी उपलब्ध नहीं है। अपना सवाल यहीं फिर भेज सकते हो।",
        "Live explanation abhi unavailable hai. Apna sawaal yahin phir bhej sakte ho.",
    ),
    "incomplete": (
        "Pick up from your last sound line. What would you write next?",
        "अपनी आखिरी सही लाइन से आगे बढ़ो। अब क्या लिखोगे?",
        "Apni aakhri sahi line se aage badho. Ab kya likhoge?",
    ),
    "continue_work": (
        "Use the line you just added. Which operation takes it one step closer to what the question asks for?",
        "अभी जो लाइन जोड़ी है उसे देखो। कौन सी क्रिया तुम्हें सवाल के लक्ष्य तक ले जाएगी?",
        "Abhi jo line jodi hai use dekho. Kaunsa operation tumhe sawaal ke goal ke kareeb le jayega?",
    ),
    "clarify_reply": (
        "Let’s check the move you described on its own. What expression did you have immediately before it?",
        "तुमने जो क्रिया बताई उसे अलग से जाँचें। उसके ठीक पहले क्या लिखा था?",
        "Tumne jo operation bataya use alag se dekhein. Uske bilkul pehle kya likha tha?",
    ),
    "start": (
        "Read the question once. What would you write as your first step?",
        "सवाल एक बार पढ़ो। पहले कदम में क्या लिखोगे?",
        "Sawaal ek baar padho. Pehla step kya likhoge?",
    ),
    "unclear": (
        "I’m unsure how to read this move. What did you mean by the transition between your lines?",
        "यह कदम मुझे साफ़ नहीं हुआ। अपनी लाइन का मतलब समझाओगे?",
        "Yeh step mujhe saaf nahi hua. Apni line ka matlab samjhaoge?",
    ),
    "low": (
        "I can’t fully verify this one. Which assumption should we check together?",
        "मैं इसे पूरी तरह जाँच नहीं पाया। कौन सी बात साथ में जाँचें?",
        "Main isko poora verify nahi kar paaya. Kaunsi baat saath mein check karein?",
    ),
    "partial": (
        "Keep the part you have already changed. What still needs adjusting on that line?",
        "जो हिस्सा बदल चुके हो उसे रखो। उस लाइन में और क्या बदलना है?",
        "Jo part badla hai use rakho. Usi line mein aur kya badalna hai?",
    ),
    "why": (
        "Your result is worth checking. Why does that operation work here?",
        "अपने नतीजे की वजह जाँचें। यह क्रिया यहाँ क्यों सही है?",
        "Apne result ki wajah check karein. Yeh operation yahan kyun sahi hai?",
    ),
    "empathy": (
        "It’s okay to feel stuck. Which single symbol would you like to look at together?",
        "अटकना स्वाभाविक है। कौन सा एक निशान साथ में देखें?",
        "Atakna normal hai. Kaunsa ek symbol saath mein dekhein?",
    ),
    "distress": (
        "You deserve support. Could you speak with a trusted adult or teacher near you?",
        "तुम्हें सहारे का हक है। क्या पास के किसी भरोसेमंद बड़े या शिक्षक से बात कर सकते हो?",
        "Tumhe support milna chahiye. Kya paas mein kisi trusted adult ya teacher se baat kar sakte ho?",
    ),
    "redirect": (
        "Let’s return to your notebook. Which operation were you trying?",
        "अपनी कॉपी पर लौटें। तुम कौन सी क्रिया कर रहे थे?",
        "Apni notebook par lautein. Tum kaunsa operation kar rahe the?",
    ),
    "pause": (
        "Would you like to take a break or start a fresh notebook?",
        "थोड़ा रुकना चाहोगे या नई कॉपी शुरू करें?",
        "Break lena chahoge ya nayi notebook shuru karein?",
    ),
    "try_first": (
        "Try one change on the marked line. What would you change first?",
        "घिरी लाइन में एक बदलाव सोचो। सबसे पहले क्या बदलोगे?",
        "Marked line mein ek change socho. Pehle kya badloge?",
    ),
    "smaller": (
        "A small step will help you check your own work. Which sign or term would you inspect first?",
        "एक छोटा कदम तुम्हें अपनी कॉपी जाँचने में मदद देगा। पहले कौन सा पद देखोगे?",
        "Ek chhota step apni copy check karne mein madad karega. Pehle kaunsa term dekhoge?",
    ),
    "yes_no": (
        "Look at the operation on the marked line. Did you mean to apply it to both sides?",
        "घिरी लाइन की क्रिया देखो। क्या तुमने इसे दोनों तरफ लगाना चाहा था?",
        "Marked line ka operation dekho. Kya tum ise dono sides par lagana chahte the?",
    ),
    "retry": (
        "Test both sides against the original question. Can you send all the values that work?",
        "दोनों तरफ मूल सवाल से मिलाओ। जो भी मान सही हों, सब लिखोगे?",
        "Dono sides original sawaal se milao. Saari valid values likhoge?",
    ),
    "twin_correct": (
        "Your first twin answer is correct. Here comes the second problem.",
        "पहले अभ्यास सवाल का जवाब सही है। अब दूसरा सवाल देखो।",
        "Pehle twin ka answer sahi hai. Ab doosra problem dekho.",
    ),
    "equation_twin": (
        "Solve for {var}. ${equation}$",
        "{var} का मान निकालो। ${equation}$",
        "{var} ki value nikalo. ${equation}$",
    ),
    "mastered": (
        "You solved both twin problems correctly. I think you’ve understood the method. If you have any doubts, feel free to ask.",
        "तुमने दोनों अभ्यास सवाल सही हल किए। लगता है तुम्हें तरीका समझ आ गया है। अगर कोई संदेह है, तो पूछ सकते हो।",
        "Tumne dono twin problems sahi solve kiye. Lagta hai tareeka samajh aa gaya hai. Koi doubt ho toh pooch lo.",
    ),
    "clarify": (
        "Tell me how you intended that line to work. Which term did you change?",
        "इस लाइन के बारे में अपना तरीका बताओ। कौन सा पद बदला था?",
        "Is line ka apna tareeka batao. Kaunsa term badla tha?",
    ),
    "alternative": (
        "Try explaining this line out loud. Which part would you check first?",
        "इस लाइन को बोलकर समझाओ। पहले कौन सा हिस्सा जाँचोगे?",
        "Is line ko bolkar samjhao. Pehle kaunsa part check karoge?",
    ),
}


def phrase(key, lang):
    return ROWS[key][{"en": 0, "hi": 1, "hinglish": 2}.get(lang, 0)]
