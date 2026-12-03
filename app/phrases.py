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
    "complete": (
        "Your revised result checks out. Ready to try the same idea with new numbers?",
        "तुम्हारा नया नतीजा सही बैठता है। नए अंकों से यही तरीका आज़माओगे?",
        "Tumhara naya result match karta hai. Naye numbers ke saath try karoge?",
    ),
    "correct": (
        "Your written steps hold together. Can you explain why your key move works?",
        "तुम्हारी लिखी हुई लाइनें सही हैं। अपना मुख्य कदम समझाओगे?",
        "Tumhari likhi lines sahi hain. Apna main step samjhaoge?",
    ),
    "incomplete": (
        "Pick up from your last sound line. What would you write next?",
        "अपनी आखिरी सही लाइन से आगे बढ़ो। अब क्या लिखोगे?",
        "Apni aakhri sahi line se aage badho. Ab kya likhoge?",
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
    "mastered": (
        "You used the idea on a new problem independently. Which check will you remember next time?",
        "तुमने नए सवाल पर खुद तरीका लगाया। अगली बार कौन सी जाँच याद रखोगे?",
        "Naye sawaal par tumne khud idea lagaya. Agli baar kaunsa check yaad rakhoge?",
    ),
    "break": (
        "You’ve spent time working through this. Shall we pause here and return with fresh eyes?",
        "तुमने इस पर वक्त लगाया है। थोड़ा आराम करके फिर लौटें?",
        "Tumne is par waqt diya hai. Thoda break lekar phir lautein?",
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
