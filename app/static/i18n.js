// Every word on the staff and volunteer pages in English, Telugu and Hindi, plus sign-in helpers.
// Staff and volunteer pages share the "awaaz-lang" choice. The resident screen keeps its own language
// ("awaaz-resident-lang"), chosen by the resident with the big buttons, so staff settings never change it.
const WORDS = {
  en: {
    nav_resident: "Resident", nav_centre: "Care centre", nav_volunteer: "Volunteer", sign_out: "Sign out", language: "Language", notifications: "Messages", no_messages: "No messages yet.", asked_on: "Asked {when}", posted_on: "Posted {when}",
    n_new_request: "{who} asked: {title}", n_emergency: "⚠ Possible emergency: {who}: “{text}”",
    n_volunteer_joined: "{name} joined “{title}”", n_volunteer_waitlist: "{name} is on the waitlist for “{title}”",
    n_you_joined: "You're in: “{title}” at {centre}, {when}", n_you_waitlist: "You're on the waitlist for “{title}” at {centre}",
    n_checked_in: "Checked in for “{title}”: +{points} points", n_rated: "{who} rated “{title}”: {rating}",
    n_visit_rated: "A resident rated your visit “{title}”: {rating}", n_suggestion: "{who} suggested: {title}",
    n_suggestion_approved: "Your suggestion was approved: {title} (+{points} points)", ngo: "NGO or organisation", choose_ngo: "Choose one", ngo_other: "Other (type it)", ngo_other_label: "Organisation name", ngo_none: "Not applicable (I volunteer on my own)", not_student: "Not a student", via: "via {ngo}", rating_3: "Good", rating_2: "Okay", rating_1: "Not good", resident_rated: "Resident rated it:", happy_visits: "residents' ratings", no_ratings: "no ratings yet", accounts: "Accounts", back: "Back", care_home: "Care home", voice_centre: "Which care home? Please say its name.", voice_stop: "Stop voice", voice_connecting: "Connecting…", clear_view: "Clear view", staff_settings: "Staff settings", setup_another: "Set up for another resident", remove_phone: "Remove this phone", microphone: "Microphone",
    default_mic: "Default microphone", voice: "Voice", female: "Female", male: "Male", test_sound: "Test sound", system_check: "System check",
    change_language: "Change language", type_here: "No microphone? Type the request here", send: "Send", nav_home: "Home",
    mic_none: "Last microphone result: none yet", voice_none: "Voice: not used yet",
    mode_live: "AI voice: Gemini Live", mode_ai: "AI conversation on", mode_basic: "Basic mode (no AI key)",
    home_h1: "Company and help for people who can't use apps, by asking out loud.",
    home_p: "Elderly people, people with disabilities and children in care speak a request in Telugu, Hindi or English. Their care centre approves it, and verified student volunteers come to visit, play, teach or help.",
    home_means: "“Will someone come to play carrom on Sunday?”", home_becomes: "Play carrom", home_becomes_meta: "Sunday, 5 pm, 2 volunteers, Sneha Old Age Home",
    role_resident: "One big microphone. Ask for company or help, hear it read back, confirm by voice.",
    role_centre: "Approve every request, set how many volunteers can come, check them in, see emergencies.",
    role_volunteer: "Join approved events and needs nearby, suggest needs you notice, earn verified hours.",
    try_h: "Try the whole journey",
    try_1: "Open <a href=\"/login.html?role=resident\">Resident</a>. Centre staff set up the phone once (demo PIN 1234), then choose తెలుగు and say <em>“Sunday carrom aadadaniki evaraina vastara?”</em>",
    try_2: "Open <a href=\"/centre.html\">Care centre</a>, sign in, set how many volunteers can come, and approve the request.",
    try_3: "Open <a href=\"/volunteer.html\">Volunteer</a>, sign in as Ravi and join. The resident hears who is coming.",
    try_4: "Back in Care centre, check Ravi in. On the resident screen, tap “Tell us how it felt” and speak. Ravi's points go up.",
    home_note: "Works best in Chrome or Edge. Allow the microphone when asked.",
    // sign-in
    login_h1: "Sign in", login_sub: "Choose who you are.", tab_centre: "Care centre", tab_volunteer: "Volunteer", tab_resident: "Resident's phone",
    phone: "Phone number", pin: "4-digit PIN", sign_in: "Sign in", speak_field: "Speak instead of typing", fill_by_voice: "Fill in by voice", say_number_or_name: "Tap the microphone and say the number or the name.",
    voice_phone: "Please say the centre's phone number.", voice_pin: "Now say the four-digit PIN.", voice_resident: "Whose phone is this? Say the number.",
    voice_field: "Please speak now.", voice_again: "Sorry, I didn't catch that. Please try again.", voice_unsupported: "Voice input needs Chrome or Edge.",
    signed_in_as: "Signed in", open: "Open", resident_phone_of: "Resident's phone: {name}", signing_in: "Signing in…",
    new_volunteer: "New volunteer? Create an account", have_account: "Already have an account? Sign in",
    name: "Your name", college: "College", college_other: "Other (not in the list)", college_other_label: "Your college name", choose_college: "Choose your college", state: "State", city: "City", choose_pin: "Choose a 4-digit PIN", create_account: "Create account",
    register_note: "Your account starts as pending. You can join events once your centre checks your college ID.",
    resident_note: "Residents never type a password. A staff member chooses the care home, enters its PIN once, then chooses whose phone this is.",
    staff_phone: "Centre phone number", centre_pin: "Centre PIN", choose_resident: "Whose phone is this?", set_up_phone: "Set up this phone",
    demo_h: "Demo accounts", demo_pin: "Every demo account uses PIN {pin}.", use: "Use",
    pending_short: "ID pending",
    // centre
    centre_h1: "Care centre", setup_resident_phone: "Set up a resident's phone",
    child_rule: "Children's home rules: every event happens at the centre with staff present, and photos never show children's faces.",
    waiting_h: "Waiting for approval", waiting_hint: "Volunteers only see a request after you approve it.",
    approved_h: "Approved and upcoming", completed_h: "Completed",
    empty_pending: "Nothing waiting. New requests appear here as residents speak them.", empty_approved: "Nothing approved yet.", empty_completed: "Nothing completed yet.",
    verified: "Verified", verification_pending: "Verification pending", manager: "Manager", reg_no: "Registration no.",
    old_age_home: "Old age home", disability_care: "Disability care centre", childrens_home: "Children's home",
    event: "Event", need: "Need", urgency_medium: "Medium urgency", urgency_high: "High urgency",
    from: "From {who}", staff: "staff", suggested_by: "Suggested by volunteer {who}", people_n: "{n} people", spoken_in: "Spoken in {lang}",
    lang_te: "Telugu", lang_hi: "Hindi", lang_en: "English", flexible: "Flexible timing",
    volunteers_allowed: "Volunteers allowed", approve: "Approve", reject: "Reject", approved_toast: "Approved. Volunteers can now see it.",
    joined_n: "{n} / {limit} joined", waitlisted_n: "{n} waitlisted", mark_completed: "Mark completed", hours: "hours",
    check_in: "Check in", checked_in_toast: "{name} checked in: +{points} points", waitlist: "Waitlist", checked_in_h: "Checked in, {h} h",
    resident_said: "Resident said:", emergency: "Possible emergency: {who}", attending: "I'm attending to this", new_emergency: "New emergency alert",
    // volunteer
    volunteer_h1: "Volunteer", near_you: "Near you in {place}", all_places: "All cities", all_cities_in: "All of {state}",
    everything: "Everything", events: "Events", needs: "Needs",
    suggest_h: "Suggest a need you noticed", suggest_hint: "Saw something a centre needs during your visit? It goes live only after the centre approves it.",
    suggest_ph: "The reading room needs large-print books", speak: "Speak", listening: "Listening…", send_for_approval: "Send for approval",
    activity_h: "My activity", joined: "Joined", points_earned: "Points earned", id_verified: "ID verified", id_pending: "ID verification pending",
    impact_points: "impact points", verified_hours: "verified hours", nothing_joined: "Nothing yet. Join something above.",
    points_appear: "Points appear after the centre checks you in.", at: "at {centre}", attended: "Attended", confirmed: "Confirmed",
    empty_feed: "Nothing open here right now. Try another city, or check back once a centre approves something.",
    on_waitlist: "You're on the waitlist", youre_in: "You're in", join: "Join", join_waitlist: "Join waitlist",
    spots_left: "{n} of {limit} spots left", full: "Full", full_waitlist: "Full, join the waitlist", with_staff: "At the centre, with staff present.",
    toast_in: "You're in. {centre} is expecting you.", toast_waitlist: "You're on the waitlist. We'll tell you if a spot opens.",
    toast_suggested: "Sent to the centre for approval. You get 5 points if they approve it.",
    voice_needs: "Voice needs Chrome or Edge.", didnt_catch: "Didn't catch that. Try again or type.", verified_centre: "✔ verified",
    Sunday: "Sunday", Monday: "Monday", Tuesday: "Tuesday", Wednesday: "Wednesday", Thursday: "Thursday", Friday: "Friday", Saturday: "Saturday", Daily: "Daily", Today: "Today", Tomorrow: "Tomorrow",
  },
  te: {
    nav_resident: "నివాసి", nav_centre: "సంరక్షణ కేంద్రం", nav_volunteer: "వాలంటీర్", sign_out: "సైన్ అవుట్", language: "భాష", notifications: "సందేశాలు", no_messages: "ఇంకా సందేశాలు లేవు.", asked_on: "{when} న అడిగారు", posted_on: "{when} న పెట్టారు",
    n_new_request: "{who} అడిగారు: {title}", n_emergency: "⚠ అత్యవసరం కావచ్చు: {who}: “{text}”",
    n_volunteer_joined: "{name} “{title}” లో చేరారు", n_volunteer_waitlist: "{name} “{title}” వెయిట్‌లిస్ట్‌లో ఉన్నారు",
    n_you_joined: "మీరు చేరారు: “{title}”, {centre}, {when}", n_you_waitlist: "మీరు “{title}” ({centre}) వెయిట్‌లిస్ట్‌లో ఉన్నారు",
    n_checked_in: "“{title}” హాజరు: +{points} పాయింట్లు", n_rated: "{who} “{title}” కి రేటింగ్: {rating}",
    n_visit_rated: "మీ సందర్శన “{title}” కి నివాసి రేటింగ్: {rating}", n_suggestion: "{who} సూచించారు: {title}",
    n_suggestion_approved: "మీ సూచన ఆమోదించబడింది: {title} (+{points} పాయింట్లు)", ngo: "NGO లేదా సంస్థ", choose_ngo: "ఒకటి ఎంచుకోండి", ngo_other: "ఇతర (టైప్ చేయండి)", ngo_other_label: "సంస్థ పేరు", ngo_none: "వర్తించదు (నేను సొంతంగా చేస్తాను)", not_student: "విద్యార్థి కాదు", via: "{ngo} ద్వారా", rating_3: "బాగుంది", rating_2: "పరవాలేదు", rating_1: "బాగోలేదు", resident_rated: "నివాసి రేటింగ్:", happy_visits: "నివాసుల రేటింగ్‌లు", no_ratings: "ఇంకా రేటింగ్‌లు లేవు", accounts: "ఖాతాలు", back: "వెనుకకు", care_home: "సంరక్షణ కేంద్రం", voice_centre: "ఏ సంరక్షణ కేంద్రం? దయచేసి పేరు చెప్పండి.", voice_stop: "మాట ఆపండి", voice_connecting: "కలుపుతున్నాను…", clear_view: "స్పష్టమైన రంగులు", staff_settings: "సిబ్బంది సెట్టింగ్‌లు", setup_another: "వేరే నివాసికి సెటప్ చేయండి", remove_phone: "ఈ ఫోన్ తీసివేయండి", microphone: "మైక్రోఫోన్",
    default_mic: "డిఫాల్ట్ మైక్రోఫోన్", voice: "గొంతు", female: "స్త్రీ", male: "పురుషుడు", test_sound: "శబ్దం పరీక్ష", system_check: "సిస్టమ్ చెక్",
    change_language: "భాష మార్చండి", type_here: "మైక్ లేదా? అభ్యర్థన ఇక్కడ టైప్ చేయండి", send: "పంపండి", nav_home: "హోమ్",
    mic_none: "చివరి మైక్ ఫలితం: ఇంకా లేదు", voice_none: "గొంతు: ఇంకా వాడలేదు",
    mode_live: "AI గొంతు: Gemini Live", mode_ai: "AI సంభాషణ ఆన్", mode_basic: "బేసిక్ మోడ్ (AI కీ లేదు)",
    home_h1: "యాప్‌లు వాడలేని వారికి తోడు, సహాయం. గట్టిగా అడిగితే చాలు.",
    home_p: "వృద్ధులు, దివ్యాంగులు, సంరక్షణలో ఉన్న పిల్లలు తెలుగు, హిందీ లేదా ఇంగ్లీష్‌లో అడుగుతారు. వారి సంరక్షణ కేంద్రం ఆమోదిస్తుంది, ధృవీకరించిన విద్యార్థి వాలంటీర్లు వచ్చి కలుస్తారు, ఆడతారు, నేర్పిస్తారు, సహాయం చేస్తారు.",
    home_means: "“ఆదివారం క్యారమ్ ఆడడానికి ఎవరైనా వస్తారా?”", home_becomes: "క్యారమ్ ఆట", home_becomes_meta: "ఆదివారం, సాయంత్రం 5, 2 వాలంటీర్లు, స్నేహ వృద్ధాశ్రమం",
    role_resident: "ఒక్క పెద్ద మైక్. తోడు లేదా సహాయం అడగండి, మళ్ళీ వినండి, మాటతో నిర్ధారించండి.",
    role_centre: "ప్రతి అభ్యర్థనను ఆమోదించండి, ఎంతమంది వాలంటీర్లు రావచ్చో నిర్ణయించండి, హాజరు నమోదు చేయండి, అత్యవసరాలు చూడండి.",
    role_volunteer: "దగ్గర్లో ఆమోదించిన కార్యక్రమాల్లో చేరండి, మీరు గమనించిన అవసరాలు సూచించండి, ధృవీకరించిన గంటలు పొందండి.",
    try_h: "పూర్తి ప్రయాణం ప్రయత్నించండి",
    try_1: "<a href=\"/login.html?role=resident\">నివాసి</a> తెరవండి. సిబ్బంది ఒక్కసారి ఫోన్ సెటప్ చేస్తారు (డెమో PIN 1234), తర్వాత తెలుగు ఎంచుకుని <em>“Sunday carrom aadadaniki evaraina vastara?”</em> అనండి.",
    try_2: "<a href=\"/centre.html\">సంరక్షణ కేంద్రం</a> తెరిచి సైన్ ఇన్ చేయండి, వాలంటీర్ల సంఖ్య పెట్టి ఆమోదించండి.",
    try_3: "<a href=\"/volunteer.html\">వాలంటీర్</a> తెరిచి రవిగా సైన్ ఇన్ చేసి చేరండి. ఎవరు వస్తున్నారో నివాసికి వినిపిస్తుంది.",
    try_4: "మళ్ళీ సంరక్షణ కేంద్రంలో రవి హాజరు నమోదు చేయండి. నివాసి స్క్రీన్‌పై “ఎలా అనిపించిందో చెప్పండి” నొక్కి మాట్లాడండి. రవి పాయింట్లు పెరుగుతాయి.",
    home_note: "Chrome లేదా Edge లో బాగా పనిచేస్తుంది. అడిగినప్పుడు మైక్‌ను అనుమతించండి.",
    login_h1: "సైన్ ఇన్", login_sub: "మీరు ఎవరో ఎంచుకోండి.", tab_centre: "సంరక్షణ కేంద్రం", tab_volunteer: "వాలంటీర్", tab_resident: "నివాసి ఫోన్",
    phone: "ఫోన్ నంబర్", pin: "4 అంకెల PIN", sign_in: "సైన్ ఇన్", speak_field: "టైప్ చేయకుండా మాట్లాడండి", fill_by_voice: "మాటతో నింపండి", say_number_or_name: "మైక్ నొక్కి సంఖ్య లేదా పేరు చెప్పండి.",
    voice_phone: "దయచేసి కేంద్రం ఫోన్ నంబర్ చెప్పండి.", voice_pin: "ఇప్పుడు నాలుగు అంకెల PIN చెప్పండి.", voice_resident: "ఈ ఫోన్ ఎవరిది? సంఖ్య చెప్పండి.",
    voice_field: "దయచేసి ఇప్పుడు మాట్లాడండి.", voice_again: "క్షమించండి, వినిపించలేదు. మళ్ళీ చెప్పండి.", voice_unsupported: "మాటకు Chrome లేదా Edge కావాలి.",
    signed_in_as: "సైన్ ఇన్ అయ్యారు", open: "తెరవండి", resident_phone_of: "నివాసి ఫోన్: {name}", signing_in: "సైన్ ఇన్ అవుతోంది…",
    new_volunteer: "కొత్త వాలంటీరా? ఖాతా సృష్టించండి", have_account: "ఇప్పటికే ఖాతా ఉందా? సైన్ ఇన్ చేయండి",
    name: "మీ పేరు", college: "కళాశాల", college_other: "ఇతర (జాబితాలో లేదు)", college_other_label: "మీ కళాశాల పేరు", choose_college: "మీ కళాశాల ఎంచుకోండి", state: "రాష్ట్రం", city: "నగరం", choose_pin: "4 అంకెల PIN ఎంచుకోండి", create_account: "ఖాతా సృష్టించండి",
    register_note: "మీ ఖాతా మొదట పెండింగ్‌లో ఉంటుంది. కేంద్రం మీ కళాశాల ID చూసిన తర్వాత కార్యక్రమాల్లో చేరవచ్చు.",
    resident_note: "నివాసులు ఎప్పుడూ పాస్‌వర్డ్ టైప్ చేయరు. సిబ్బంది సంరక్షణ కేంద్రాన్ని ఎంచుకుని, ఒక్కసారి PIN వేసి, ఈ ఫోన్ ఎవరిదో ఎంచుకుంటారు.",
    staff_phone: "కేంద్రం ఫోన్ నంబర్", centre_pin: "కేంద్రం PIN", choose_resident: "ఈ ఫోన్ ఎవరిది?", set_up_phone: "ఈ ఫోన్ సెటప్ చేయండి",
    demo_h: "డెమో ఖాతాలు", demo_pin: "అన్ని డెమో ఖాతాలకు PIN {pin}.", use: "వాడండి",
    pending_short: "ID పెండింగ్",
    centre_h1: "సంరక్షణ కేంద్రం", setup_resident_phone: "నివాసి ఫోన్ సెటప్ చేయండి",
    child_rule: "పిల్లల గృహం నియమాలు: ప్రతి కార్యక్రమం సిబ్బంది సమక్షంలో కేంద్రంలోనే జరుగుతుంది, ఫోటోల్లో పిల్లల ముఖాలు కనిపించవు.",
    waiting_h: "ఆమోదం కోసం వేచి ఉన్నవి", waiting_hint: "మీరు ఆమోదించిన తర్వాతే వాలంటీర్లకు కనిపిస్తుంది.",
    approved_h: "ఆమోదించినవి, రాబోయేవి", completed_h: "పూర్తయినవి",
    empty_pending: "ఏమీ వేచి లేవు. నివాసులు అడిగినప్పుడు కొత్త అభ్యర్థనలు ఇక్కడ కనిపిస్తాయి.", empty_approved: "ఇంకా ఏమీ ఆమోదించలేదు.", empty_completed: "ఇంకా ఏమీ పూర్తి కాలేదు.",
    verified: "ధృవీకరించబడింది", verification_pending: "ధృవీకరణ పెండింగ్", manager: "మేనేజర్", reg_no: "నమోదు సంఖ్య",
    old_age_home: "వృద్ధాశ్రమం", disability_care: "దివ్యాంగుల సంరక్షణ కేంద్రం", childrens_home: "పిల్లల గృహం",
    event: "కార్యక్రమం", need: "అవసరం", urgency_medium: "మధ్యస్థ అత్యవసరం", urgency_high: "అధిక అత్యవసరం",
    from: "{who} నుండి", staff: "సిబ్బంది", suggested_by: "వాలంటీర్ {who} సూచించారు", people_n: "{n} మంది", spoken_in: "{lang} లో చెప్పారు",
    lang_te: "తెలుగు", lang_hi: "హిందీ", lang_en: "ఇంగ్లీష్", flexible: "ఏ సమయమైనా",
    volunteers_allowed: "అనుమతించే వాలంటీర్లు", approve: "ఆమోదించండి", reject: "తిరస్కరించండి", approved_toast: "ఆమోదించారు. ఇప్పుడు వాలంటీర్లకు కనిపిస్తుంది.",
    joined_n: "{n} / {limit} చేరారు", waitlisted_n: "{n} వెయిట్‌లిస్ట్", mark_completed: "పూర్తయినట్టు గుర్తించండి", hours: "గంటలు",
    check_in: "హాజరు", checked_in_toast: "{name} హాజరు: +{points} పాయింట్లు", waitlist: "వెయిట్‌లిస్ట్", checked_in_h: "హాజరయ్యారు, {h} గం",
    resident_said: "నివాసి చెప్పింది:", emergency: "అత్యవసరం కావచ్చు: {who}", attending: "నేను చూసుకుంటున్నాను", new_emergency: "కొత్త అత్యవసర హెచ్చరిక",
    volunteer_h1: "వాలంటీర్", near_you: "{place} లో మీ దగ్గర", all_places: "అన్ని నగరాలు", all_cities_in: "{state} మొత్తం",
    everything: "అన్నీ", events: "కార్యక్రమాలు", needs: "అవసరాలు",
    suggest_h: "మీరు గమనించిన అవసరాన్ని సూచించండి", suggest_hint: "సందర్శనలో కేంద్రానికి ఏదైనా అవసరమని చూశారా? కేంద్రం ఆమోదించిన తర్వాతే ఇది కనిపిస్తుంది.",
    suggest_ph: "చదువుకునే గదికి పెద్ద అక్షరాల పుస్తకాలు కావాలి", speak: "మాట్లాడండి", listening: "వింటున్నాను…", send_for_approval: "ఆమోదానికి పంపండి",
    activity_h: "నా కార్యకలాపాలు", joined: "చేరినవి", points_earned: "సంపాదించిన పాయింట్లు", id_verified: "ID ధృవీకరించబడింది", id_pending: "ID ధృవీకరణ పెండింగ్",
    impact_points: "ఇంపాక్ట్ పాయింట్లు", verified_hours: "ధృవీకరించిన గంటలు", nothing_joined: "ఇంకా ఏమీ లేదు. పైన ఏదైనా చేరండి.",
    points_appear: "కేంద్రం మీ హాజరు నమోదు చేశాక పాయింట్లు వస్తాయి.", at: "{centre} లో", attended: "హాజరయ్యారు", confirmed: "నిర్ధారించబడింది",
    empty_feed: "ఇక్కడ ఇప్పుడు ఏమీ లేదు. వేరే నగరం చూడండి, లేదా కేంద్రం ఆమోదించాక మళ్ళీ చూడండి.",
    on_waitlist: "మీరు వెయిట్‌లిస్ట్‌లో ఉన్నారు", youre_in: "మీరు చేరారు", join: "చేరండి", join_waitlist: "వెయిట్‌లిస్ట్‌లో చేరండి",
    spots_left: "{limit} లో {n} స్థానాలు ఖాళీ", full: "నిండిపోయింది", full_waitlist: "నిండిపోయింది, వెయిట్‌లిస్ట్‌లో చేరండి", with_staff: "కేంద్రంలోనే, సిబ్బంది సమక్షంలో.",
    toast_in: "మీరు చేరారు. {centre} మీ కోసం ఎదురుచూస్తోంది.", toast_waitlist: "మీరు వెయిట్‌లిస్ట్‌లో ఉన్నారు. స్థానం ఖాళీ అయితే చెబుతాము.",
    toast_suggested: "ఆమోదం కోసం కేంద్రానికి పంపాము. ఆమోదిస్తే మీకు 5 పాయింట్లు.",
    voice_needs: "మాటకు Chrome లేదా Edge కావాలి.", didnt_catch: "వినిపించలేదు. మళ్ళీ ప్రయత్నించండి లేదా టైప్ చేయండి.", verified_centre: "✔ ధృవీకరించబడింది",
    Sunday: "ఆదివారం", Monday: "సోమవారం", Tuesday: "మంగళవారం", Wednesday: "బుధవారం", Thursday: "గురువారం", Friday: "శుక్రవారం", Saturday: "శనివారం", Daily: "ప్రతిరోజూ", Today: "ఈరోజు", Tomorrow: "రేపు",
  },
  hi: {
    nav_resident: "निवासी", nav_centre: "देखभाल केंद्र", nav_volunteer: "वॉलंटियर", sign_out: "साइन आउट", language: "भाषा", notifications: "संदेश", no_messages: "अभी कोई संदेश नहीं.", asked_on: "{when} को माँगा", posted_on: "{when} को डाला",
    n_new_request: "{who} ने माँगा: {title}", n_emergency: "⚠ संभावित आपात स्थिति: {who}: “{text}”",
    n_volunteer_joined: "{name} “{title}” में जुड़े", n_volunteer_waitlist: "{name} “{title}” की प्रतीक्षा सूची में हैं",
    n_you_joined: "आप जुड़ गए: “{title}”, {centre}, {when}", n_you_waitlist: "आप “{title}” ({centre}) की प्रतीक्षा सूची में हैं",
    n_checked_in: "“{title}” की हाज़िरी: +{points} पॉइंट", n_rated: "{who} ने “{title}” को रेटिंग दी: {rating}",
    n_visit_rated: "निवासी ने आपकी मुलाक़ात “{title}” को रेटिंग दी: {rating}", n_suggestion: "{who} का सुझाव: {title}",
    n_suggestion_approved: "आपका सुझाव मंज़ूर हुआ: {title} (+{points} पॉइंट)", ngo: "NGO या संस्था", choose_ngo: "एक चुनिए", ngo_other: "अन्य (लिखिए)", ngo_other_label: "संस्था का नाम", ngo_none: "लागू नहीं (मैं ख़ुद सेवा करता/करती हूँ)", not_student: "छात्र नहीं", via: "{ngo} के ज़रिए", rating_3: "अच्छा", rating_2: "ठीक-ठाक", rating_1: "अच्छा नहीं", resident_rated: "निवासी की रेटिंग:", happy_visits: "निवासियों की रेटिंग", no_ratings: "अभी कोई रेटिंग नहीं", accounts: "खाते", back: "वापस", care_home: "देखभाल केंद्र", voice_centre: "कौन सा देखभाल केंद्र? कृपया नाम बोलिए.", voice_stop: "आवाज़ बंद करें", voice_connecting: "जुड़ रहा है…", clear_view: "साफ़ रंग", staff_settings: "स्टाफ़ सेटिंग्स", setup_another: "दूसरे निवासी के लिए सेट करें", remove_phone: "यह फ़ोन हटाएँ", microphone: "माइक्रोफ़ोन",
    default_mic: "डिफ़ॉल्ट माइक्रोफ़ोन", voice: "आवाज़", female: "महिला", male: "पुरुष", test_sound: "आवाज़ जाँचें", system_check: "सिस्टम जाँच",
    change_language: "भाषा बदलें", type_here: "माइक नहीं? अनुरोध यहाँ लिखिए", send: "भेजें", nav_home: "होम",
    mic_none: "आख़िरी माइक नतीजा: अभी नहीं", voice_none: "आवाज़: अभी इस्तेमाल नहीं हुई",
    mode_live: "AI आवाज़: Gemini Live", mode_ai: "AI बातचीत चालू", mode_basic: "बेसिक मोड (AI कुंजी नहीं)",
    home_h1: "जो लोग ऐप नहीं चला सकते, उनके लिए साथ और मदद. बस बोलकर माँगिए.",
    home_p: "बुज़ुर्ग, दिव्यांग और देखभाल में रहने वाले बच्चे तेलुगु, हिंदी या अंग्रेज़ी में बोलकर अनुरोध करते हैं. उनका देखभाल केंद्र मंज़ूरी देता है, और सत्यापित छात्र वॉलंटियर मिलने, खेलने, सिखाने या मदद करने आते हैं.",
    home_means: "“क्या रविवार को कोई कैरम खेलने आएगा?”", home_becomes: "कैरम खेलना", home_becomes_meta: "रविवार, शाम 5 बजे, 2 वॉलंटियर, स्नेहा वृद्धाश्रम",
    role_resident: "एक बड़ा माइक. साथ या मदद माँगिए, दोबारा सुनिए, बोलकर पक्का कीजिए.",
    role_centre: "हर अनुरोध को मंज़ूरी दीजिए, तय कीजिए कितने वॉलंटियर आ सकते हैं, हाज़िरी लगाइए, आपात स्थिति देखिए.",
    role_volunteer: "पास के मंज़ूर कार्यक्रमों में जुड़िए, देखी गई ज़रूरतें बताइए, सत्यापित घंटे कमाइए.",
    try_h: "पूरा सफ़र आज़माइए",
    try_1: "<a href=\"/login.html?role=resident\">निवासी</a> खोलिए. स्टाफ़ एक बार फ़ोन सेट करता है (डेमो PIN 1234), फिर తెలుగు चुनकर <em>“Sunday carrom aadadaniki evaraina vastara?”</em> बोलिए.",
    try_2: "<a href=\"/centre.html\">देखभाल केंद्र</a> खोलकर साइन इन कीजिए, वॉलंटियर की संख्या तय करके मंज़ूरी दीजिए.",
    try_3: "<a href=\"/volunteer.html\">वॉलंटियर</a> खोलकर रवि के रूप में साइन इन करके जुड़िए. निवासी को सुनाई देता है कि कौन आ रहा है.",
    try_4: "वापस देखभाल केंद्र में रवि की हाज़िरी लगाइए. निवासी स्क्रीन पर “बताइए कैसा लगा” दबाकर बोलिए. रवि के पॉइंट बढ़ते हैं.",
    home_note: "Chrome या Edge में सबसे अच्छा चलता है. पूछे जाने पर माइक की अनुमति दीजिए.",
    login_h1: "साइन इन", login_sub: "चुनिए आप कौन हैं.", tab_centre: "देखभाल केंद्र", tab_volunteer: "वॉलंटियर", tab_resident: "निवासी का फ़ोन",
    phone: "फ़ोन नंबर", pin: "4 अंकों का PIN", sign_in: "साइन इन", speak_field: "लिखने के बजाय बोलिए", fill_by_voice: "बोलकर भरिए", say_number_or_name: "माइक दबाकर नंबर या नाम बोलिए.",
    voice_phone: "कृपया केंद्र का फ़ोन नंबर बोलिए.", voice_pin: "अब चार अंकों का PIN बोलिए.", voice_resident: "यह फ़ोन किसका है? नंबर बोलिए.",
    voice_field: "कृपया अब बोलिए.", voice_again: "माफ़ कीजिए, सुनाई नहीं दिया. फिर से बोलिए.", voice_unsupported: "बोलने के लिए Chrome या Edge चाहिए.",
    signed_in_as: "साइन इन हैं", open: "खोलें", resident_phone_of: "निवासी का फ़ोन: {name}", signing_in: "साइन इन हो रहा है…",
    new_volunteer: "नए वॉलंटियर? खाता बनाइए", have_account: "पहले से खाता है? साइन इन कीजिए",
    name: "आपका नाम", college: "कॉलेज", college_other: "अन्य (सूची में नहीं)", college_other_label: "आपके कॉलेज का नाम", choose_college: "अपना कॉलेज चुनिए", state: "राज्य", city: "शहर", choose_pin: "4 अंकों का PIN चुनिए", create_account: "खाता बनाइए",
    register_note: "आपका खाता पहले लंबित रहता है. केंद्र आपकी कॉलेज ID जाँचने के बाद आप कार्यक्रमों में जुड़ सकते हैं.",
    resident_note: "निवासी कभी पासवर्ड नहीं लिखते. स्टाफ़ देखभाल केंद्र चुनकर एक बार PIN डालता है, फिर चुनता है कि यह फ़ोन किसका है.",
    staff_phone: "केंद्र का फ़ोन नंबर", centre_pin: "केंद्र का PIN", choose_resident: "यह फ़ोन किसका है?", set_up_phone: "यह फ़ोन सेट कीजिए",
    demo_h: "डेमो खाते", demo_pin: "सभी डेमो खातों का PIN {pin} है.", use: "इस्तेमाल करें",
    pending_short: "ID लंबित",
    centre_h1: "देखभाल केंद्र", setup_resident_phone: "निवासी का फ़ोन सेट करें",
    child_rule: "बाल गृह के नियम: हर कार्यक्रम स्टाफ़ की मौजूदगी में केंद्र पर ही होता है, और तस्वीरों में बच्चों के चेहरे नहीं दिखते.",
    waiting_h: "मंज़ूरी का इंतज़ार", waiting_hint: "आपकी मंज़ूरी के बाद ही वॉलंटियर इसे देख पाते हैं.",
    approved_h: "मंज़ूर और आने वाले", completed_h: "पूरे हुए",
    empty_pending: "कुछ बाकी नहीं. निवासी जब बोलेंगे, नए अनुरोध यहाँ दिखेंगे.", empty_approved: "अभी कुछ मंज़ूर नहीं हुआ.", empty_completed: "अभी कुछ पूरा नहीं हुआ.",
    verified: "सत्यापित", verification_pending: "सत्यापन लंबित", manager: "प्रबंधक", reg_no: "पंजीकरण सं.",
    old_age_home: "वृद्धाश्रम", disability_care: "दिव्यांग देखभाल केंद्र", childrens_home: "बाल गृह",
    event: "कार्यक्रम", need: "ज़रूरत", urgency_medium: "मध्यम ज़रूरी", urgency_high: "बहुत ज़रूरी",
    from: "{who} से", staff: "स्टाफ़", suggested_by: "वॉलंटियर {who} का सुझाव", people_n: "{n} लोग", spoken_in: "{lang} में बोला",
    lang_te: "तेलुगु", lang_hi: "हिंदी", lang_en: "अंग्रेज़ी", flexible: "कभी भी",
    volunteers_allowed: "कितने वॉलंटियर", approve: "मंज़ूर करें", reject: "अस्वीकार करें", approved_toast: "मंज़ूर हुआ. अब वॉलंटियर इसे देख सकते हैं.",
    joined_n: "{n} / {limit} जुड़े", waitlisted_n: "{n} प्रतीक्षा में", mark_completed: "पूरा हुआ चिह्नित करें", hours: "घंटे",
    check_in: "हाज़िरी", checked_in_toast: "{name} की हाज़िरी: +{points} पॉइंट", waitlist: "प्रतीक्षा सूची", checked_in_h: "हाज़िर, {h} घं",
    resident_said: "निवासी ने कहा:", emergency: "संभावित आपात स्थिति: {who}", attending: "मैं देख रहा/रही हूँ", new_emergency: "नई आपात सूचना",
    volunteer_h1: "वॉलंटियर", near_you: "{place} में आपके पास", all_places: "सभी शहर", all_cities_in: "पूरा {state}",
    everything: "सब कुछ", events: "कार्यक्रम", needs: "ज़रूरतें",
    suggest_h: "देखी हुई ज़रूरत बताइए", suggest_hint: "मुलाक़ात में केंद्र की कोई ज़रूरत दिखी? केंद्र की मंज़ूरी के बाद ही यह दिखेगी.",
    suggest_ph: "पढ़ने के कमरे को बड़े अक्षरों वाली किताबें चाहिए", speak: "बोलिए", listening: "सुन रहा हूँ…", send_for_approval: "मंज़ूरी के लिए भेजें",
    activity_h: "मेरी गतिविधि", joined: "जुड़े", points_earned: "कमाए पॉइंट", id_verified: "ID सत्यापित", id_pending: "ID सत्यापन लंबित",
    impact_points: "इम्पैक्ट पॉइंट", verified_hours: "सत्यापित घंटे", nothing_joined: "अभी कुछ नहीं. ऊपर किसी में जुड़िए.",
    points_appear: "केंद्र के हाज़िरी लगाने के बाद पॉइंट मिलते हैं.", at: "{centre} में", attended: "शामिल हुए", confirmed: "पक्का",
    empty_feed: "यहाँ अभी कुछ खुला नहीं है. दूसरा शहर देखिए, या केंद्र की मंज़ूरी के बाद फिर देखिए.",
    on_waitlist: "आप प्रतीक्षा सूची में हैं", youre_in: "आप जुड़ गए", join: "जुड़ें", join_waitlist: "प्रतीक्षा सूची में जुड़ें",
    spots_left: "{limit} में से {n} जगह बाकी", full: "भर गया", full_waitlist: "भर गया, प्रतीक्षा सूची में जुड़ें", with_staff: "केंद्र पर, स्टाफ़ की मौजूदगी में.",
    toast_in: "आप जुड़ गए. {centre} आपका इंतज़ार कर रहा है.", toast_waitlist: "आप प्रतीक्षा सूची में हैं. जगह खाली होने पर बताएँगे.",
    toast_suggested: "मंज़ूरी के लिए केंद्र को भेजा. मंज़ूर होने पर आपको 5 पॉइंट मिलेंगे.",
    voice_needs: "बोलने के लिए Chrome या Edge चाहिए.", didnt_catch: "सुनाई नहीं दिया. फिर बोलिए या लिखिए.", verified_centre: "✔ सत्यापित",
    Sunday: "रविवार", Monday: "सोमवार", Tuesday: "मंगलवार", Wednesday: "बुधवार", Thursday: "गुरुवार", Friday: "शुक्रवार", Saturday: "शनिवार", Daily: "रोज़", Today: "आज", Tomorrow: "कल",
  },
};
const LANG_LABELS = { en: "English", te: "తెలుగు", hi: "हिन्दी" };
let uiLang = WORDS[store("awaaz-lang")] ? store("awaaz-lang") : "en";

function tr(key, vars = {}) {
  const text = (WORDS[uiLang] || WORDS.en)[key] ?? WORDS.en[key] ?? key;
  return text.replace(/\{(\w+)\}/g, (_, k) => vars[k] ?? "");
}

// Day names stored in English ("Sunday") shown in the chosen language; times like "5 pm" stay as they are.
function trWhen(day, time, createdAt) {
  const date = createdAt && day !== "Daily" ? dayDate(day, createdAt, uiLang) : "";
  const d = date || (day ? (WORDS.en[day] ? tr(day) : day) : "");
  return [d, time].filter(Boolean).join(", ") || tr("flexible");
}

// Fill every element marked data-i18n (text), data-i18n-html (trusted markup) or data-i18n-ph (placeholder).
function applyWords(root = document) {
  if (document.body.dataset.role !== "resident") document.documentElement.lang = uiLang; // the resident screen sets its own
  root.querySelectorAll("[data-i18n]").forEach((e) => (e.textContent = tr(e.dataset.i18n)));
  root.querySelectorAll("[data-i18n-html]").forEach((e) => (e.innerHTML = tr(e.dataset.i18nHtml)));
  root.querySelectorAll("[data-i18n-ph]").forEach((e) => (e.placeholder = tr(e.dataset.i18nPh)));
  root.querySelectorAll("[data-i18n-label]").forEach((e) => { e.setAttribute("aria-label", tr(e.dataset.i18nLabel)); e.title = tr(e.dataset.i18nLabel); });
}

function setUiLang(lang) {
  uiLang = WORDS[lang] ? lang : "en";
  store("awaaz-lang", uiLang);
  applyWords();
  document.querySelectorAll(".lang-select").forEach((s) => (s.value = uiLang));
  document.dispatchEvent(new CustomEvent("awaaz-lang", { detail: uiLang }));
}

// A language picker, placed wherever the page has <span class="lang-slot"></span>.
function mountLanguagePicker() {
  document.querySelectorAll(".lang-slot").forEach((slot) => {
    const select = el(`<select class="lang-select" aria-label="Language / భాష / भाषा">
      ${Object.entries(LANG_LABELS).map(([k, v]) => `<option value="${k}">${v}</option>`).join("")}</select>`);
    select.value = uiLang;
    select.onchange = () => setUiLang(select.value);
    slot.replaceWith(select);
  });
}

// States and cities, with their names in each language.
let PLACES = [];
async function loadPlaces() {
  if (!PLACES.length) PLACES = await api("/api/locations");
  return PLACES;
}
const FACES = { 3: "😊", 2: "😐", 1: "😞" };
function ratingText(n) { return n ? `${FACES[n]} ${tr(`rating_${n}`)}` : ""; }

function placeName(id) {
  for (const s of PLACES) {
    if (s.id === id) return s.name[uiLang] || s.name.en;
    const c = s.cities.find((x) => x.id === id);
    if (c) return c.name[uiLang] || c.name.en;
  }
  return id || "";
}

// ---------- Sign-in ----------
// Each role keeps its own token, so one browser can demo the centre, a volunteer and a resident side by side.
const PAGE_ROLE = document.body.dataset.role || "";
function tokenFor(role = PAGE_ROLE) { return role ? store(`awaaz-token-${role}`) : null; }
function saveToken(role, token) { try { token ? localStorage.setItem(`awaaz-token-${role}`, token) : localStorage.removeItem(`awaaz-token-${role}`); } catch (e) { /* private mode */ } }

// Returns who is signed in on this page, or sends them to the sign-in screen.
async function requireSignIn(role = PAGE_ROLE) {
  if (tokenFor(role)) {
    try { return await api("/api/me"); } catch (e) { saveToken(role, null); }
  }
  location.href = `/login.html?role=${role}&next=${encodeURIComponent(location.pathname)}`;
  return new Promise(() => {}); // stop here while the browser leaves
}

async function signOut(role = PAGE_ROLE) {
  try { await api("/api/logout", { method: "POST" }); } catch (e) { /* already gone */ }
  saveToken(role, null);
  location.href = `/login.html?role=${role}`;
}

// Show who is signed in, with a sign-out button, wherever the page has <span class="account-slot"></span>.
function showAccount(me) {
  document.querySelectorAll(".account-slot").forEach((slot) => {
    slot.innerHTML = `<span class="account-name">${esc(me.name)}</span> <button type="button" class="link-button">${esc(tr("sign_out"))}</button>`;
    slot.querySelector("button").onclick = () => signOut();
    const label = slot.querySelector("button");
    document.addEventListener("awaaz-lang", () => (label.textContent = tr("sign_out")));
  });
}

// "Clear view": black background, white text, yellow buttons, larger type and colour-blind-safe status colours.
// Shared by every screen on this device.
function setView(view) {
  document.documentElement.dataset.view = view;
  store("awaaz-view", view);
  document.querySelectorAll(".view-toggle").forEach((b) => b.setAttribute("aria-pressed", String(view === "clear")));
  const theme = document.querySelector('meta[name="theme-color"]');
  if (theme) theme.content = view === "clear" ? "#000000" : "#181f4d";
}
function mountViewToggle() {
  document.querySelectorAll(".view-slot").forEach((slot) => {
    const compact = slot.dataset.compact;
    const button = el(`<button type="button" class="view-toggle${compact ? " lang-chip" : ""}" aria-pressed="false" data-i18n-label="clear_view">
      <svg class="view-icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2.5"/><path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor"/></svg>${compact ? "" : ` <span data-i18n="clear_view"></span>`}</button>`);
    button.onclick = () => setView(document.documentElement.dataset.view === "clear" ? "normal" : "clear");
    slot.replaceWith(button);
  });
  setView(store("awaaz-view") === "clear" ? "clear" : "normal");
}

// ---------- Date bar: today's date and time, and the bell for signed-in staff and volunteers ----------
function noticeText(n) {
  const p = { ...n.params };
  if (p.rating) p.rating = ratingText(p.rating);
  if (n.kind === "you_joined") p.when = trWhen(p.day, p.time, n.created_at);
  const waiting = p.status === "waitlist";
  const kind = waiting && n.kind === "volunteer_joined" ? "volunteer_waitlist" : waiting && n.kind === "you_joined" ? "you_waitlist" : n.kind;
  return tr(`n_${kind}`, p);
}

function mountDateBar() {
  const header = document.querySelector("header.topbar");
  if (!header || document.body.classList.contains("senior")) return;
  const bar = el(`<div class="datebar"><div class="datebar-inner"><span class="clock" aria-live="off"></span><span class="bell-wrap"></span></div></div>`);
  header.after(bar);
  const clock = bar.querySelector(".clock");
  const tick = () => (clock.textContent = clockText(uiLang));
  tick();
  setInterval(tick, 20000);
  document.addEventListener("awaaz-lang", tick);
  if (PAGE_ROLE && PAGE_ROLE !== "resident" && tokenFor()) mountBell(bar.querySelector(".bell-wrap"));
}

function mountBell(slot) {
  const button = el(`<button type="button" class="bell" aria-haspopup="true" aria-expanded="false">
    <svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/></svg>
    <span class="bell-label"></span><span class="bell-count" hidden></span></button>`);
  // The list opens as a strip under the date bar and pushes the page down, so it never covers anything.
  const panel = el(`<div class="bell-panel" hidden><div class="bell-panel-inner"><div class="bell-title"></div><ul class="bell-list"></ul></div></div>`);
  const bar = slot.closest(".datebar");
  slot.append(button);
  bar.append(panel);
  let items = [];
  const render = () => {
    button.querySelector(".bell-label").textContent = tr("notifications");
    panel.querySelector(".bell-title").textContent = tr("notifications");
    const unread = items.filter((n) => !n.read).length;
    const count = button.querySelector(".bell-count");
    count.hidden = !unread;
    count.textContent = unread;
    button.setAttribute("aria-label", `${tr("notifications")}${unread ? ` (${unread})` : ""}`);
    panel.querySelector(".bell-list").innerHTML = items.length ? items.map((n) =>
      `<li class="${n.read ? "" : "unread"}"><span>${esc(noticeText(n))}</span><time>${esc(ago(n.created_at, uiLang))} · ${esc(fmtWhen(n.created_at, uiLang))}</time></li>`).join("")
      : `<li class="empty-note">${esc(tr("no_messages"))}</li>`;
  };
  const load = async () => { try { items = (await api("/api/inbox")).items; render(); } catch (e) { /* signed out */ } };
  button.onclick = async () => {
    const open = panel.hidden;
    panel.hidden = !open;
    button.setAttribute("aria-expanded", String(open));
    if (open && items.some((n) => !n.read)) {
      render();
      try { await api("/api/inbox/read", { method: "POST" }); } catch (e) { /* later */ }
      items = items.map((n) => ({ ...n, read: 1 }));
      setTimeout(render, 1500); // show which were new for a moment, then clear the dots
    }
  };
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !panel.hidden) { panel.hidden = true; button.setAttribute("aria-expanded", "false"); button.focus(); } });
  document.addEventListener("awaaz-lang", render);
  load();
  setInterval(load, 15000);
}

document.addEventListener("DOMContentLoaded", () => { mountLanguagePicker(); mountViewToggle(); mountDateBar(); applyWords(); });
