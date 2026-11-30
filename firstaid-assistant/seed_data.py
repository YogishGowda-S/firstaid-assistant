"""
Knowledge-base content for the First-Aid Quick-Guide Assistant.

IMPORTANT FOR THE PROJECT TEAM
------------------------------
This content is a plain-language summary of widely published first-aid guidance
(NHS, British Red Cross, St John Ambulance, WHO, Better Health Victoria).
Before you demonstrate or deploy the project, cross-check EVERY entry against the
linked source pages and edit this file if anything differs. First-aid advice is
updated over time, and national guidelines differ slightly.

Section meaning (stored in the `instructions.section` column):
  step       - ordered "do this" actions (shown as numbered steps)
  avoid      - things NOT to do
  see_doctor - warning signs that need professional medical attention
  emergency  - warning signs that need an emergency call right now

`variant` is 'general' (adults and children over 1) or 'infant' (babies under 1 year).
"""

SOURCES = {
    "nhs": ("NHS - First aid", "NHS (UK)", "https://www.nhs.uk/conditions/first-aid/"),
    "brc": ("British Red Cross - First aid advice", "British Red Cross", "https://www.redcross.org.uk/first-aid"),
    "sja": ("St John Ambulance - First aid advice", "St John Ambulance", "https://www.sja.org.uk/get-advice/first-aid-advice/"),
    "who_burns": ("WHO - Burns fact sheet", "World Health Organization", "https://www.who.int/news-room/fact-sheets/detail/burns"),
    "bhv": ("Better Health Channel - First aid", "Victoria State Government (AU)", "https://betterhealth.vic.gov.au/conditionsandtreatments/first-aid"),
    "hd": ("Healthdirect - First aid advice", "Healthdirect Australia", "https://healthdirect.gov.au/first-aid-advice"),
    "irc": ("Indian Red Cross Society", "Indian Red Cross Society", "https://indianredcross.org/"),
}

EMERGENCY_NUMBERS = [
    # code, region name, general emergency, ambulance, note
    ("IN", "India", "112", "108", "112 is the national emergency number. 108 is the ambulance service in many states."),
    ("UK", "United Kingdom", "999", "999", "You can also call 112."),
    ("US", "United States / Canada", "911", "911", ""),
    ("EU", "European Union", "112", "112", ""),
    ("AU", "Australia", "000", "000", ""),
]

# (slug, name, icon, severity, summary, immediate_action, keywords, source_keys)
# keywords: "phrase" or "phrase:weight" (default weight 1). Higher weight = stronger signal.
CATEGORIES = [
    ("cuts-wounds", "Cuts and wounds", "🩹", "minor",
     "Small cuts, grazes and scrapes that can be cleaned and covered at home.",
     "Press a clean cloth firmly on the cut to stop the bleeding, then clean and cover it.",
     ["cut:3", "wound:3", "graze:3", "scrape:3", "scratch:2", "gash:3", "laceration:3", "knife cut:3",
      "paper cut:3", "blade:1", "razor:1", "puncture:2", "dressing", "plaster", "bandage"],
     ["nhs", "brc", "sja"]),
    ("burns", "Burns and scalds", "🔥", "moderate",
     "Burns from heat, hot liquid, steam, chemicals or electricity.",
     "Cool the burn under cool running water for at least 20 minutes.",
     ["burn:4", "burnt:4", "burned:4", "scald:4", "scalded:4", "hot water:2", "hot oil:3", "boiling:2",
      "steam:2", "hot pan:3", "hot iron:3", "flame:2", "fire:2", "sunburn:3", "blister:2", "chemical burn:4", "touched hot:3"],
     ["nhs", "who_burns", "brc"]),
    ("nosebleed", "Nosebleeds", "👃", "minor",
     "Bleeding from the nose, which is common and usually stops with simple pressure.",
     "Sit down, lean forward and pinch the soft part of your nose for 10 to 15 minutes.",
     ["nosebleed:5", "nose bleed:5", "nose bleeding:5", "bleeding nose:5", "nose is bleeding:5",
      "blood from nose:4", "blood from my nose:4", "blood from his nose:4", "blood from her nose:4", "bloody nose:5"],
     ["nhs", "brc", "sja"]),
    ("sprains-strains", "Sprains and strains", "🦶", "minor",
     "Twisted joints and pulled muscles, such as an ankle or wrist injury.",
     "Rest the injured part, then follow rest, ice, compression and elevation.",
     ["sprain:5", "sprained:5", "strain:4", "strained:4", "twisted:3", "twist:2", "rolled ankle:4", "ankle:2",
      "wrist:1", "pulled muscle:4", "muscle pain:2", "swollen ankle:3", "swollen:1", "ligament:2", "hurt my ankle:3"],
     ["nhs", "brc", "sja"]),
    ("minor-bleeding", "Minor bleeding", "🩸", "minor",
     "Bleeding that is light to moderate and can be controlled with firm pressure.",
     "Press firmly on the bleeding area with a clean pad and keep pressing.",
     ["bleeding:2", "bleed:2", "blood:2", "bleeding wound:3", "minor bleeding:5", "small bleeding:3",
      "stop bleeding:3", "stop the bleeding:3", "oozing:2", "blood on:1"],
     ["nhs", "brc", "sja"]),
    ("severe-bleeding", "Severe bleeding", "🚨", "emergency",
     "Heavy bleeding that does not stop, or blood that soaks through dressings quickly.",
     "Call emergency services now, then press hard on the wound with a clean cloth.",
     ["severe bleeding:6", "heavy bleeding:6", "bleeding heavily:6", "bleeding badly:6", "spurting:6",
      "gushing:6", "wont stop bleeding:6", "blood pouring:6", "lot of blood:5", "soaked through:3", "arterial:4"],
     ["nhs", "brc", "sja"]),
    ("choking", "Choking", "😮‍💨", "emergency",
     "Something is blocking the airway. A person who cannot cough, speak or breathe needs help at once.",
     "If they cannot cough, speak or breathe: call emergency services and give 5 back blows.",
     ["choking:6", "choke:6", "choked:6", "chokes:6", "swallowed wrong:4", "stuck in throat:5", "stuck in his throat:5",
      "stuck in her throat:5", "stuck in my throat:5", "food stuck:4", "cant breathe food:5", "swallowed something:3",
      "airway blocked:5", "gagging:3", "coin stuck:3"],
     ["nhs", "brc", "sja"]),
    ("fainting", "Fainting", "😵", "moderate",
     "A short loss of consciousness, often from low blood pressure, heat, standing for long, or shock.",
     "Lay the person on their back and raise their legs. Check that they are breathing.",
     ["faint:5", "fainted:5", "fainting:5", "feel faint:4", "feeling faint:4", "dizzy:3", "light headed:4",
      "lightheaded:4", "blackout:3", "black out:3", "passed out briefly:4", "about to pass out:4", "collapse:2", "giddy:2"],
     ["nhs", "brc", "sja"]),
    ("unconscious", "Unconscious or not breathing", "🫀", "emergency",
     "A person who does not respond, or is not breathing normally, needs emergency help and possibly CPR.",
     "Call emergency services now. If they are not breathing normally, start chest compressions.",
     ["unconscious:6", "unresponsive:6", "not responding:6", "wont wake:6", "not waking:6", "passed out:4",
      "not breathing:6", "stopped breathing:6", "isnt breathing:6", "cardiac arrest:6", "no pulse:6", "cpr:6",
      "recovery position:6", "collapsed:4", "heart stopped:6", "drowned:4", "knocked out:4", "wont respond:6"],
     ["nhs", "brc", "sja"]),
    ("fractures", "Fractures (broken bones)", "🦴", "moderate",
     "A suspected broken bone, with pain, swelling, bruising or an odd shape to the limb.",
     "Keep the injured part still, support it as it is, and get medical help.",
     ["fracture:5", "fractured:5", "broken bone:5", "broken arm:5", "broken leg:5", "broken wrist:5", "broken finger:5",
      "broken ankle:5", "broken collarbone:5", "broken:3", "broke:4", "broke my:4", "bone:2", "cracked bone:5", "snapped:2", "deformed:3", "cant move arm:2",
      "cant move leg:2", "fell and:1", "dislocated:3", "dislocation:3"],
     ["nhs", "brc", "sja"]),
    ("bites-stings", "Insect bites and stings", "🐝", "minor",
     "Bee, wasp, mosquito, ant or other insect bites and stings.",
     "Scrape out any sting, wash the area and apply something cold.",
     ["sting:5", "stung:5", "bee:4", "wasp:4", "hornet:4", "insect bite:5", "mosquito:3", "bug bite:5",
      "ant bite:4", "spider bite:4", "bitten by insect:5", "bite:2", "bitten:2", "jellyfish:3", "itchy bite:3"],
     ["nhs", "brc", "bhv"]),
    ("allergic-reactions", "Allergic reactions", "🤧", "moderate",
     "Reactions from food, medicine, stings or other triggers. Severe reactions (anaphylaxis) are emergencies.",
     "Check for breathing trouble or swelling of the face or throat. If present, call emergency services now.",
     ["allergic:5", "allergy:5", "allergies:4", "anaphylaxis:7", "anaphylactic:7", "hives:4", "rash:2", "swollen lips:5",
      "swollen tongue:6", "swollen face:5", "throat swelling:6", "throat closing:6", "peanut:3", "nut allergy:5",
      "epipen:6", "adrenaline:5", "auto injector:6", "food allergy:5", "reaction to:3", "itchy:1", "wheezing:2"],
     ["nhs", "brc", "sja"]),
    ("heat-emergencies", "Heat-related emergencies", "🌡️", "moderate",
     "Heat exhaustion and heatstroke from hot weather or hard activity in the heat.",
     "Move the person to a cool place, lay them down and cool their skin with water or damp cloths.",
     ["heat exhaustion:6", "heatstroke:7", "heat stroke:7", "sunstroke:7", "sun stroke:7", "overheated:5", "overheating:5",
      "too hot:3", "hot weather:3", "heat:2", "hot sun:3", "dehydrated:3", "dehydration:3", "sweating a lot:3", "heat cramps:4"],
     ["nhs", "bhv", "brc"]),
]

# (category_slug, section, variant, text)
# Order inside each (slug, section, variant) group is the display order.
I = []
def add(slug, section, variant, items):
    for t in items:
        I.append((slug, section, variant, t))

# --------------------------------------------------------------------- CUTS
add("cuts-wounds", "step", "general", [
    "Wash your hands with soap and water, or put on clean disposable gloves if you have them.",
    "Press a clean cloth, gauze pad or dressing firmly on the cut for about 10 minutes. If blood soaks through, put another cloth on top. Do not remove the first one.",
    "When the bleeding has stopped, rinse the cut under clean running tap water to wash away dirt. Gently clean the skin around it with soap and water.",
    "Pat the area dry with a clean cloth or gauze.",
    "Cover the cut with a sterile dressing or a plaster.",
    "Keep the dressing clean and dry. Change it if it gets wet or dirty, and watch the cut over the next few days for signs of infection.",
])
add("cuts-wounds", "avoid", "general", [
    "Do not pull out anything stuck in the wound, such as glass or metal. Press around it and get medical help.",
    "Do not put cotton wool or fluffy material directly on the cut. Fibres can stick to it.",
    "Do not put oils, butter, powders or other home remedies on a fresh wound.",
])
add("cuts-wounds", "see_doctor", "general", [
    "Bleeding does not stop after 10 minutes of firm pressure.",
    "The cut is deep, long or gaping, or the edges do not stay together.",
    "There is dirt or an object in the cut that you cannot rinse out.",
    "The cut was caused by a bite, or by a dirty or rusty object.",
    "The cut is on the face, near an eye, or over a joint.",
    "Signs of infection appear: spreading redness, swelling, warmth, pus, or a fever.",
    "You are not sure your tetanus vaccination is up to date.",
])
add("cuts-wounds", "emergency", "general", [
    "Blood is spurting, or bleeding is heavy and will not stop with firm pressure.",
    "The person feels faint, looks very pale, or becomes confused.",
])

# ------------------------------------------------------------------- BURNS
add("burns", "step", "general", [
    "Make sure you and the person are safe and away from the cause of the burn. Switch off electricity at the mains before touching someone with an electrical burn.",
    "Cool the burn with cool or lukewarm running water for at least 20 minutes, or until the pain eases. Do not use ice-cold water.",
    "While cooling, gently remove clothing and jewellery (such as rings and watches) from around the burn, unless it is stuck to the skin. Swelling can make them hard to remove later.",
    "Keep the rest of the person warm with a blanket so they do not get cold, especially with a larger burn.",
    "After cooling, cover the burn loosely with cling film (lay it flat over the burn, do not wrap it tightly around a limb) or a clean, non-fluffy, non-stick dressing.",
    "If they are in pain, over-the-counter pain relief may be used. Follow the instructions on the pack or ask a pharmacist.",
])
add("burns", "avoid", "general", [
    "Do not use ice, iced water or frozen packs on the burn.",
    "Do not put creams, lotions, oils, butter, toothpaste or other home remedies on the burn.",
    "Do not burst blisters.",
    "Do not pull off clothing that is stuck to the burn.",
    "Do not use fluffy dressings, cotton wool or sticky plasters on the burn.",
])
add("burns", "see_doctor", "general", [
    "The burn is bigger than the person's hand, or is deep or blistered.",
    "The burn is on the face, hands, feet, genitals or over a joint.",
    "The burn is on a baby, a young child, an older person or a pregnant woman.",
    "The skin looks white, brown, black or leathery, or the person feels no pain in the burn.",
    "Signs of infection appear later: increasing pain, swelling, pus or a fever.",
])
add("burns", "emergency", "general", [
    "The burn is caused by a chemical or by electricity.",
    "The burn is large or deep, or on the face, mouth or throat.",
    "The person has trouble breathing, breathed in smoke, or is drowsy or confused.",
])

# ---------------------------------------------------------------- NOSEBLEED
add("nosebleed", "step", "general", [
    "Sit down and lean forward with your head tilted slightly forward, not back. This stops blood running down your throat.",
    "Pinch the soft part of your nose, just below the hard bony bridge, firmly with your thumb and finger. Breathe through your mouth.",
    "Keep pinching for 10 to 15 minutes without letting go to check.",
    "Spit out any blood that collects in your mouth rather than swallowing it.",
    "If it is still bleeding after 10 to 15 minutes, pinch again for another 10 to 15 minutes.",
    "Once it has stopped, rest. For about 24 hours do not blow or pick your nose, drink hot drinks, or do hard exercise.",
])
add("nosebleed", "avoid", "general", [
    "Do not tilt your head back or lie flat.",
    "Do not push tissue or cotton wool up the nostril.",
    "Do not blow your nose after it stops bleeding.",
])
add("nosebleed", "see_doctor", "general", [
    "The bleeding has not stopped after about 20 minutes. Go to the nearest emergency department.",
    "The nosebleed followed a head injury or a hard blow to the face.",
    "The person takes blood-thinning medicine, or nosebleeds keep coming back.",
    "The person swallowed a lot of blood and is vomiting.",
])
add("nosebleed", "emergency", "general", [
    "Bleeding is very heavy, or the person has trouble breathing.",
    "The person feels faint, confused or very weak.",
])

# ------------------------------------------------------------ SPRAINS
add("sprains-strains", "step", "general", [
    "Stop the activity and rest the injured part. Avoid putting weight on it if it hurts.",
    "Apply an ice pack or a bag of frozen peas wrapped in a damp towel for up to 20 minutes, every 2 to 3 hours, for the first couple of days. Never put ice directly on the skin.",
    "Wrap the area with an elastic bandage to support it. It should be snug but not tight. Loosen it if fingers or toes tingle, go numb, or turn pale or blue.",
    "Raise the injured part above the level of the heart when you can, for example resting a foot on pillows.",
    "Pain relief from a pharmacy may help. Follow the instructions on the pack.",
])
add("sprains-strains", "avoid", "general", [
    "In the first 2 to 3 days, avoid heat (hot baths, heat packs), alcohol, running or hard exercise, and massage.",
    "Do not keep walking or playing on a painful joint.",
    "Do not wrap the bandage so tightly that it cuts off circulation.",
])
add("sprains-strains", "see_doctor", "general", [
    "You cannot put any weight on the injured leg or cannot use the injured arm or hand.",
    "The pain is severe, or the area looks out of shape or very swollen.",
    "There is numbness, pins and needles, or the skin below the injury looks pale or blue.",
    "It is not getting better after a few days.",
    "You think a bone may be broken. See the fractures guide.",
])
add("sprains-strains", "emergency", "general", [
    "A bone is visible through the skin, or the limb is clearly out of shape. Treat it as a fracture.",
])

# --------------------------------------------------------- MINOR BLEEDING
add("minor-bleeding", "step", "general", [
    "Wash your hands or put on clean gloves if you can.",
    "Help the person sit or lie down. Press a clean pad or cloth firmly on the bleeding area.",
    "If it is an arm or leg and you do not think a bone is broken, raise the injured part above the level of the heart while you keep pressing.",
    "Keep pressing for at least 10 minutes without lifting the cloth to check. If blood soaks through, add more material on top.",
    "When the bleeding slows or stops, cover the area with a clean dressing and bandage it firmly. Check that fingers or toes beyond the bandage stay warm and pink.",
])
add("minor-bleeding", "avoid", "general", [
    "Do not remove a pad that is soaked. Add more on top instead.",
    "Do not remove anything stuck in the wound.",
    "Do not make the bandage so tight that it cuts off blood flow.",
])
add("minor-bleeding", "see_doctor", "general", [
    "Bleeding continues after 10 minutes of firm pressure.",
    "The wound is deep, large, dirty, or was caused by a bite.",
    "The person takes blood-thinning medicine.",
])
add("minor-bleeding", "emergency", "general", [
    "Blood is spurting or soaking through several layers of cloth. See the severe bleeding guide.",
    "The person looks pale, sweaty, faint or confused.",
])

# -------------------------------------------------------- SEVERE BLEEDING
add("severe-bleeding", "step", "general", [
    "Call your emergency number now. If someone is with you, ask them to call and put the phone on speaker while you help.",
    "If you can, protect yourself with disposable gloves or a clean plastic bag over your hand.",
    "Press hard directly on the wound with a clean pad, cloth or clothing. If nothing is available, use your hand. Keep pressing.",
    "If something is stuck in the wound, do not pull it out. Press firmly on either side of it.",
    "If blood soaks through, put more material on top and keep pressing. Do not lift the pad to check.",
    "Lay the person down. If it is an arm or leg and you do not think a bone is broken, raise the injured part. Keep the person warm with a coat or blanket.",
    "Once the bleeding is controlled, bandage firmly over the pad, but not so tight that it cuts off circulation.",
    "Stay with the person. Watch their breathing and whether they respond. If they stop responding, follow the unconscious guide.",
])
add("severe-bleeding", "avoid", "general", [
    "Do not remove an object stuck in the wound.",
    "Do not take off a soaked pad. Add more on top.",
    "Do not give the person food or drink.",
    "Do not leave the person alone.",
    "Tourniquets are for trained people only. Follow the emergency call-taker's instructions.",
])
add("severe-bleeding", "see_doctor", "general", [
    "Even if the bleeding is controlled, the person needs urgent medical assessment.",
])
add("severe-bleeding", "emergency", "general", [
    "Heavy bleeding is always an emergency. Call now and do not wait to see if it slows down.",
])

# ------------------------------------------------------------------ CHOKING
add("choking", "step", "general", [
    "Ask: \"Are you choking?\" If they can cough, speak or breathe, it is mild choking. Encourage them to keep coughing and stay with them.",
    "If they cannot cough, speak or breathe, or are going blue: have someone call your emergency number now. If you are alone, call as soon as you can.",
    "Lean the person forward and support their chest with one hand. With the heel of your other hand, give up to 5 sharp back blows between the shoulder blades. Check after each blow whether the object has come out.",
    "If that does not work, give up to 5 abdominal thrusts. Stand behind them and put your arms around their waist. Make a fist and place it just above the belly button, thumb side in. Grip it with your other hand and pull sharply inwards and upwards.",
    "Keep alternating 5 back blows and 5 abdominal thrusts until the object comes out or help arrives.",
    "If the person becomes unresponsive and is not breathing normally, lay them down and follow the unconscious guide, starting CPR.",
])
add("choking", "avoid", "general", [
    "Do not slap the back of someone who is coughing well. Let them cough.",
    "Do not put your fingers into their mouth to search blindly. Only remove an object you can clearly see and easily reach.",
    "Do not give water or food while they are choking.",
])
add("choking", "see_doctor", "general", [
    "Anyone who received abdominal thrusts, or who keeps coughing, has difficulty swallowing, or feels something still stuck, should be checked by a doctor.",
])
add("choking", "emergency", "general", [
    "The person cannot cough, speak or breathe, or their lips or skin are turning blue.",
    "The object has not come out after back blows and abdominal thrusts.",
    "The person becomes unresponsive.",
])
add("choking", "step", "infant", [
    "Have someone call your emergency number now. If you are alone and the baby cannot cry, cough or breathe, call as soon as you can.",
    "Lay the baby face down along your forearm, with their head supported and lower than their bottom. Rest your arm on your thigh.",
    "Give up to 5 back blows between the shoulder blades with the heel of your hand. Check the mouth after each blow and remove only an object you can see.",
    "If that does not clear it, turn the baby face up along your other arm, keeping the head low. Give up to 5 chest thrusts: place two fingers on the lower half of the breastbone and push sharply down about one third of the depth of the chest.",
    "Keep alternating 5 back blows and 5 chest thrusts until the object comes out or help arrives.",
    "If the baby becomes unresponsive, tell the emergency call-taker. They will guide you through baby CPR.",
])
add("choking", "avoid", "infant", [
    "Do not give abdominal thrusts to a baby under 1 year.",
    "Do not sweep your finger blindly in the baby's mouth.",
    "Do not hold the baby upside down by the feet.",
])

# ---------------------------------------------------------------- FAINTING
add("fainting", "step", "general", [
    "If someone says they feel faint, help them lie down or sit with their head lowered, before they fall.",
    "If they have fainted, lay them on their back and raise their legs about 30 cm (12 inches), for example on a bag or chair.",
    "Make sure they have fresh air. Loosen tight clothing such as a collar or belt.",
    "Check that they are breathing. A person who has simply fainted usually wakes up within a minute or so.",
    "When they wake, keep them lying down for a few minutes. Help them sit up slowly, then stand slowly. Once they are fully alert, give them a drink of water.",
])
add("fainting", "avoid", "general", [
    "Do not let the person sit or stand up quickly.",
    "Do not give food or drink until they are fully awake and alert.",
    "Do not leave them alone until they have fully recovered.",
])
add("fainting", "see_doctor", "general", [
    "It is the person's first faint, or it keeps happening.",
    "The person is pregnant, diabetic, older, or has heart problems.",
    "They hurt themselves in the fall, especially hit their head.",
    "They had chest pain, a pounding or uneven heartbeat, or shortness of breath before or after fainting.",
])
add("fainting", "emergency", "general", [
    "The person does not wake up within about a minute. Treat them as unconscious.",
    "They are not breathing normally.",
    "They have chest pain, a seizure, or are confused after waking.",
])

# ------------------------------------------------------------ UNCONSCIOUS
add("unconscious", "step", "general", [
    "Check that the area is safe for you and the person.",
    "Tap or gently shake their shoulders and shout their name. If there is no response, shout for help.",
    "Call your emergency number now (or ask someone to). Put the phone on speaker. If an automated defibrillator (AED) is available, ask someone to fetch it.",
    "Open the airway: tilt the head back gently and lift the chin. Look, listen and feel for normal breathing for up to 10 seconds. Occasional gasps are not normal breathing.",
    "If they ARE breathing normally: roll them onto their side into the recovery position, with the top leg bent and the head tilted back so the airway stays open. Keep checking their breathing until help arrives.",
    "If they are NOT breathing normally: start CPR. Kneel beside them and place the heel of one hand on the centre of the chest, with the other hand on top. Push hard and fast, 5 to 6 cm deep, at 100 to 120 pushes a minute.",
    "If you are trained and willing, give 2 rescue breaths after every 30 chest pushes. If not, keep doing chest pushes only.",
    "Use an AED as soon as it arrives and follow its spoken instructions. Keep going until help takes over, the person starts breathing normally, or you cannot continue.",
    "For a baby or child, tell the emergency call-taker their age. They will guide you through CPR for that age.",
])
add("unconscious", "avoid", "general", [
    "Do not leave the person alone.",
    "Do not give food or drink.",
    "Do not stop CPR unless help takes over, the person recovers, or you are too exhausted to continue.",
    "If you suspect a neck or spine injury, keep them as still as possible, unless you need to move them to keep their airway open or to protect them from danger.",
])
add("unconscious", "see_doctor", "general", [
    "Anyone who has been unconscious, even briefly, needs to be checked by a medical professional.",
])
add("unconscious", "emergency", "general", [
    "Someone who is unresponsive is always an emergency. Call now.",
])

# --------------------------------------------------------------- FRACTURES
add("fractures", "step", "general", [
    "Keep the person calm and still. Tell them not to move the injured part.",
    "If there is bleeding, cover the wound with a clean dressing and press gently around it, not on any exposed bone.",
    "Support the injured part in the position you found it. Pad around it with folded clothing or towels. If help is far away, you can gently support an arm with a sling, or tie the injured leg to the other leg with soft padding between them.",
    "A cold pack wrapped in a cloth can be placed near (not on) the injury to reduce swelling.",
    "Do not give food or drink, because the person may need an operation.",
    "Watch for signs of shock: pale, cold, clammy skin and fast breathing. Keep the person warm and lying down if possible, and stay with them.",
    "Get medical help. All suspected fractures need to be checked by a professional, usually with an X-ray.",
])
add("fractures", "avoid", "general", [
    "Do not try to straighten a broken bone or push a bone back in.",
    "Do not move a person with a suspected neck, back or head injury unless they are in danger.",
    "Do not test whether the limb can move or bear weight.",
    "Do not apply ice directly to the skin.",
])
add("fractures", "see_doctor", "general", [
    "Any suspected broken bone should be seen at an emergency department or urgent care.",
])
add("fractures", "emergency", "general", [
    "A bone is poking through the skin, or there is heavy bleeding.",
    "The injury involves the head, neck, back, hip or thigh.",
    "The limb is cold, pale, blue or numb below the injury.",
    "The person is unresponsive, has trouble breathing, or shows signs of shock.",
])

# ------------------------------------------------------------ BITES/STINGS
add("bites-stings", "step", "general", [
    "Move away from the insect so you are not stung again.",
    "If a sting is still in the skin, scrape it out sideways with a fingernail or the edge of a card. Do it quickly.",
    "Wash the area with soap and water.",
    "Apply a cold pack or a cloth soaked in cold water to reduce pain and swelling.",
    "Raise the area if it is an arm or leg.",
    "An antihistamine or a cream for itching may help. Follow the pack instructions or ask a pharmacist.",
    "Watch the person closely for signs of a serious allergic reaction. See the allergic reactions guide.",
])
add("bites-stings", "avoid", "general", [
    "Do not squeeze the sting or use tweezers. This can release more venom.",
    "Do not scratch the area or burst blisters.",
    "Do not put home remedies on the skin.",
])
add("bites-stings", "see_doctor", "general", [
    "Redness, warmth, swelling or pain is spreading, or there is pus or a fever.",
    "The swelling is large, or the person has been stung many times.",
    "The bite came from an animal, a tick or an unknown creature.",
    "The person is a baby or young child.",
])
add("bites-stings", "emergency", "general", [
    "The person has trouble breathing, a swollen face, lips, tongue or throat, wheezing, or feels faint.",
    "The sting is inside the mouth or throat.",
    "Hives or a rash spread quickly across the body.",
])

# ------------------------------------------------------- ALLERGIC REACTION
add("allergic-reactions", "step", "general", [
    "Look for severe signs first: trouble breathing or noisy breathing, swelling of the face, lips, tongue or throat, wheezing, feeling faint, or collapse. These can mean anaphylaxis.",
    "If ANY severe sign is present, call your emergency number now and say \"anaphylaxis\" (a severe allergic reaction).",
    "If the person has an adrenaline auto-injector, help them use it straight away, following the device instructions. It is normally given into the outer middle of the thigh, and can go through clothing.",
    "Lay the person flat and raise their legs. If they have trouble breathing, let them sit up instead. If pregnant, lay them on their left side.",
    "If there is no improvement after 5 minutes and a second auto-injector is available, it can be used.",
    "Stay with the person until help arrives. If they stop breathing normally, follow the unconscious guide and begin CPR.",
    "For a mild reaction only (itchy skin, a few hives, mild swelling, with no breathing trouble), move the person away from the trigger. An antihistamine may help; follow the pack instructions or ask a pharmacist. Watch them closely in case it gets worse.",
])
add("allergic-reactions", "avoid", "general", [
    "Do not let a person with a severe reaction stand up or walk around.",
    "Do not wait to see if it passes when severe signs are present.",
    "Do not delay using their adrenaline auto-injector once severe signs appear.",
    "Do not give food, drink or tablets if they have trouble breathing or swallowing.",
    "Do not leave the person alone.",
])
add("allergic-reactions", "see_doctor", "general", [
    "This is the first time they have had an allergic reaction.",
    "A mild reaction is getting worse or is not settling.",
    "Anyone who has used an adrenaline auto-injector needs to go to hospital, even if they feel better.",
])
add("allergic-reactions", "emergency", "general", [
    "Trouble breathing, wheezing or a hoarse voice.",
    "Swelling of the face, lips, tongue or throat.",
    "Feeling faint, pale, floppy, or collapsing.",
    "Hives or a rash spreading quickly together with any of the above.",
])

# ------------------------------------------------------------------- HEAT
add("heat-emergencies", "step", "general", [
    "Move the person to a cool, shaded place, ideally with a fan or air conditioning.",
    "Lay them down and raise their feet slightly. Remove extra clothing and loosen tight clothing.",
    "Cool their skin: spray or sponge with cool water, use damp cloths, or fan them. Cold packs wrapped in cloth can go on the neck, armpits and groin.",
    "If they are fully awake and can swallow, give small sips of cool water.",
    "Stay with them. Heat exhaustion should improve within about 30 minutes. If it does not, or they get worse, treat it as heatstroke and call your emergency number.",
    "For heatstroke (very hot skin, confusion, fits, or loss of consciousness): call your emergency number now and keep cooling the person until help arrives.",
])
add("heat-emergencies", "avoid", "general", [
    "Do not give drinks to a person who is confused, drowsy or unconscious.",
    "Do not leave the person in the sun or a hot room.",
    "Do not give alcohol.",
    "Do not leave them alone.",
])
add("heat-emergencies", "see_doctor", "general", [
    "Symptoms do not improve within 30 minutes of cooling down.",
    "The person is a baby, young child, older person or has a long-term health condition.",
    "They keep vomiting or cannot keep fluids down.",
])
add("heat-emergencies", "emergency", "general", [
    "The person is confused, has a fit, or is unresponsive.",
    "The skin is very hot and they have stopped sweating, or they have a very high temperature (about 40°C or above).",
    "Symptoms do not improve after 30 minutes of cooling.",
])

# Emergency detection rules: (category_slug or None, regex, reason, level)
# Patterns run on text where apostrophes are removed ("can't" -> "cant").
EMERGENCY_RULES = [
    ("unconscious", r"\b(not|isnt|stopped|stop|no longer|barely|hardly)\s+(breathing|breathe|breathes)\b", "Possible breathing emergency", "emergency"),
    ("unconscious", r"\b(unconscious|unresponsive|not responding|wont (wake|respond)|not waking|collapsed|cardiac arrest|heart stopped|no pulse|lifeless|passed out and)\b", "Person may be unresponsive", "emergency"),
    ("choking", r"\b(choking|choked|chokes)\b|\bstuck in (his|her|their|my|the) throat\b|\bcant (breathe|speak|cough)\b.*\b(food|swallow|object|something|coin|toy)\b", "Possible choking", "emergency"),
    ("severe-bleeding", r"\b(severe|heavy|massive|serious|profuse)\s+bleeding\b|\bbleeding\s+(heavily|badly|a lot|profusely)\b|\b(spurting|gushing|pouring)\b|\b(wont|will not|doesnt|does not|not)\s+stop\s+bleeding\b|\bbleeding\s+(wont|will not|does not|doesnt)\s+stop\b|\blot of blood\b|\bblood loss\b|\bsoaked through\b", "Possible severe bleeding", "emergency"),
    ("allergic-reactions", r"\banaphyla\w*|\b(throat|airway)\s+(is\s+)?(closing|swelling|tight)\b|\bswollen\s+(tongue|throat|lips|face)\b|\b(tongue|throat|lips|face)\s+(is\s+|are\s+)?(swelling|swollen)\b|\ballerg\w*.*\b(cant breathe|trouble breathing|difficulty breathing|short of breath|wheez\w*|faint|collapse\w*)\b|\b(cant breathe|trouble breathing|difficulty breathing)\b.*\b(allerg\w*|sting|stung|peanut|nut)\b", "Possible severe allergic reaction (anaphylaxis)", "emergency"),
    ("heat-emergencies", r"\bheat\s?stroke\b|\bsun\s?stroke\b|\b(confused|fitting|seizure|unresponsive)\b.*\b(heat|hot|sun)\b|\b(heat|hot|sun)\b.*\b(confused|fitting|seizure|unresponsive|stopped sweating)\b", "Possible heatstroke", "emergency"),
    ("fractures", r"\bbone\b.*\b(sticking|poking|protruding|through the skin)\b|\bopen fracture\b|\bbroken (neck|back|spine|hip)\b|\b(neck|spine|spinal|back) injury\b", "Possible serious fracture or spinal injury", "emergency"),
    ("burns", r"\b(chemical|electric\w*)\s+burn\b|\bburn\w*\b.*\b(face|mouth|throat|airway)\b|\binhaled smoke\b|\bsmoke inhalation\b|\belectric shock\b|\belectrocuted\b", "Possible serious burn", "emergency"),
    # Generic emergencies: no verified step-by-step guide in this app. Advise calling emergency services only.
    (None, r"\bchest pain\b|\bheart attack\b|(?<!heat )(?<!sun )\bstroke\b|\bface (is )?droop\w*\b|\bslurred speech\b|\bseizure\b|\bconvuls\w*\b|\boverdos\w*\b|\bpoison\w*\b|\bswallowed (bleach|chemical|poison|pills|tablets|battery|a battery|button battery)\b|\bdrown\w*\b|\bgunshot\b|\bstabbed\b|\bsevere head injury\b|\bhead injury\b|\bsnake\s?bite\b|\bsnake bit\b", "This may be a life-threatening situation not covered by the first-aid guides", "emergency"),
    ("__mental__", r"\bsuicid\w*\b|\bkill myself\b|\bwant to die\b|\bend my life\b|\bself[- ]?harm\w*\b|\bhurt myself\b", "Someone may be at risk of self-harm", "emergency"),
]

# Out-of-scope intents (the app refuses these on purpose)
OUT_OF_SCOPE_RULES = [
    ("diagnosis", r"\b(diagnose|diagnosis|what (disease|illness|condition) (do i|does he|does she)|do i have (cancer|diabetes|a tumou?r)|is it (cancer|a tumou?r|serious disease))\b"),
    ("dosage", r"\b(dose|dosage|how (much|many) (mg|ml|tablets?|pills?|paracetamol|ibuprofen|aspirin|medicine|medication))\b|\b(mg|milligrams?)\b"),
]

FAQS = [
    ("When should I call emergency services?",
     "Call straight away if someone is unresponsive, not breathing normally, choking and unable to cough or speak, bleeding heavily, showing signs of a severe allergic reaction, or has a burn caused by chemicals or electricity. If you are unsure whether it is an emergency, call. Never delay calling to use this app.",
     "nhs"),
    ("Is this app a substitute for a doctor or a first-aid course?",
     "No. It gives general first-aid information based on published guidance, to help you act until professional help is available. It cannot examine anyone or diagnose conditions. A hands-on first-aid course from the Red Cross, St John Ambulance or a similar organisation is the best preparation.",
     "brc"),
    ("Should I put ice, butter or toothpaste on a burn?",
     "No. Cool a burn with cool or lukewarm running water for at least 20 minutes. Ice can damage the skin further, and butter, oils and toothpaste can trap heat and cause infection.",
     "nhs"),
    ("Should I tilt my head back during a nosebleed?",
     "No. Sit up and lean forward, then pinch the soft part of the nose for 10 to 15 minutes. Tilting back lets blood run down the throat.",
     "nhs"),
    ("How does the AI in this app work?",
     "The app first matches your description to a verified first-aid guide in its database. The steps you see always come from that database. If an AI provider is configured, it only writes a short plain-language summary of those verified steps. It cannot add or change steps.",
     "nhs"),
    ("Does the app work without an AI key or internet?",
     "Yes. Without an AI provider the app runs in basic mode, matching your question to the verified guides directly. Voice input depends on your browser, and some browsers need internet for it.",
     "nhs"),
    ("Does the app store my questions?",
     "By default it stores only the text of your question, the matched category and the time, to help improve the app. It does not store your name or location. Do not include personal details in your questions. The project owner can turn this off.",
     "nhs"),
    ("Can I use this app for babies and children?",
     "The guides give extra steps for choking in babies under 1 year. For other emergencies involving babies and children, call emergency services and tell them the child's age. They can guide you.",
     "brc"),
]
