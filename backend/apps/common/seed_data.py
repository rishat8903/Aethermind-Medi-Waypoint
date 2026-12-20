"""Static tables for the `seed_bangladesh` command: administrative areas, names, specialties and facility sections.

Everything here is synthetic demo data. Area codes are internal (`BD-<slug>`), not BBS codes."""

DIVISIONS = {
    "Barishal": ("বরিশাল", [("Barguna", "বরগুনা"), ("Barishal", "বরিশাল"), ("Bhola", "ভোলা"), ("Jhalokati", "ঝালকাঠি"), ("Patuakhali", "পটুয়াখালী"), ("Pirojpur", "পিরোজপুর")]),
    "Chattogram": ("চট্টগ্রাম", [("Bandarban", "বান্দরবান"), ("Brahmanbaria", "ব্রাহ্মণবাড়িয়া"), ("Chandpur", "চাঁদপুর"), ("Chattogram", "চট্টগ্রাম"), ("Cumilla", "কুমিল্লা"), ("Cox's Bazar", "কক্সবাজার"), ("Feni", "ফেনী"), ("Khagrachhari", "খাগড়াছড়ি"), ("Lakshmipur", "লক্ষ্মীপুর"), ("Noakhali", "নোয়াখালী"), ("Rangamati", "রাঙামাটি")]),
    "Dhaka": ("ঢাকা", [("Dhaka", "ঢাকা"), ("Faridpur", "ফরিদপুর"), ("Gazipur", "গাজীপুর"), ("Gopalganj", "গোপালগঞ্জ"), ("Kishoreganj", "কিশোরগঞ্জ"), ("Madaripur", "মাদারীপুর"), ("Manikganj", "মানিকগঞ্জ"), ("Munshiganj", "মুন্সিগঞ্জ"), ("Narayanganj", "নারায়ণগঞ্জ"), ("Narsingdi", "নরসিংদী"), ("Rajbari", "রাজবাড়ী"), ("Shariatpur", "শরীয়তপুর"), ("Tangail", "টাঙ্গাইল")]),
    "Khulna": ("খুলনা", [("Bagerhat", "বাগেরহাট"), ("Chuadanga", "চুয়াডাঙ্গা"), ("Jashore", "যশোর"), ("Jhenaidah", "ঝিনাইদহ"), ("Khulna", "খুলনা"), ("Kushtia", "কুষ্টিয়া"), ("Magura", "মাগুরা"), ("Meherpur", "মেহেরপুর"), ("Narail", "নড়াইল"), ("Satkhira", "সাতক্ষীরা")]),
    "Mymensingh": ("ময়মনসিংহ", [("Jamalpur", "জামালপুর"), ("Mymensingh", "ময়মনসিংহ"), ("Netrokona", "নেত্রকোনা"), ("Sherpur", "শেরপুর")]),
    "Rajshahi": ("রাজশাহী", [("Bogura", "বগুড়া"), ("Joypurhat", "জয়পুরহাট"), ("Naogaon", "নওগাঁ"), ("Natore", "নাটোর"), ("Chapainawabganj", "চাঁপাইনবাবগঞ্জ"), ("Pabna", "পাবনা"), ("Rajshahi", "রাজশাহী"), ("Sirajganj", "সিরাজগঞ্জ")]),
    "Rangpur": ("রংপুর", [("Dinajpur", "দিনাজপুর"), ("Gaibandha", "গাইবান্ধা"), ("Kurigram", "কুড়িগ্রাম"), ("Lalmonirhat", "লালমনিরহাট"), ("Nilphamari", "নীলফামারী"), ("Panchagarh", "পঞ্চগড়"), ("Rangpur", "রংপুর"), ("Thakurgaon", "ঠাকুরগাঁও")]),
    "Sylhet": ("সিলেট", [("Habiganj", "হবিগঞ্জ"), ("Moulvibazar", "মৌলভীবাজার"), ("Sunamganj", "সুনামগঞ্জ"), ("Sylhet", "সিলেট")]),
}

# Divisional medical college hospitals: (division, district, English name, Bangla name)
MEDICAL_COLLEGES = [
    ("Barishal", "Barishal", "Sher-e-Bangla Medical College Hospital", "শের-ই-বাংলা মেডিকেল কলেজ হাসপাতাল"),
    ("Chattogram", "Chattogram", "Chattogram Medical College Hospital", "চট্টগ্রাম মেডিকেল কলেজ হাসপাতাল"),
    ("Dhaka", "Dhaka", "Dhaka Medical College Hospital", "ঢাকা মেডিকেল কলেজ হাসপাতাল"),
    ("Khulna", "Khulna", "Khulna Medical College Hospital", "খুলনা মেডিকেল কলেজ হাসপাতাল"),
    ("Mymensingh", "Mymensingh", "Mymensingh Medical College Hospital", "ময়মনসিংহ মেডিকেল কলেজ হাসপাতাল"),
    ("Rajshahi", "Rajshahi", "Rajshahi Medical College Hospital", "রাজশাহী মেডিকেল কলেজ হাসপাতাল"),
    ("Rangpur", "Rangpur", "Rangpur Medical College Hospital", "রংপুর মেডিকেল কলেজ হাসপাতাল"),
    ("Sylhet", "Sylhet", "Sylhet MAG Osmani Medical College Hospital", "সিলেট এম.এ.জি. ওসমানী মেডিকেল কলেজ হাসপাতাল"),
]

# (code, English, Bangla, weight among the doctors who are not emergency physicians)
SPECIALTIES = [
    ("general_medicine", "General Medicine", "সাধারণ মেডিসিন", 22),
    ("pediatrics", "Pediatrics", "শিশুরোগ", 10),
    ("gynecology", "Gynecology & Obstetrics", "স্ত্রীরোগ ও প্রসূতিবিদ্যা", 10),
    ("cardiology", "Cardiology", "হৃদরোগ", 6),
    ("orthopedics", "Orthopedics", "অর্থোপেডিকস", 6),
    ("dermatology", "Dermatology", "চর্মরোগ", 5),
    ("surgery", "General Surgery", "সাধারণ সার্জারি", 8),
    ("ent", "ENT (Ear, Nose & Throat)", "নাক-কান-গলা", 4),
    ("ophthalmology", "Ophthalmology", "চক্ষুরোগ", 4),
    ("neurology", "Neurology", "স্নায়ুরোগ", 3),
    ("psychiatry", "Psychiatry", "মানসিক রোগ", 3),
    ("urology", "Urology", "মূত্ররোগ", 2),
    ("gastroenterology", "Gastroenterology", "পরিপাকতন্ত্রের রোগ", 3),
    ("pulmonology", "Pulmonology", "বক্ষব্যাধি", 3),
    ("endocrinology", "Endocrinology & Diabetes", "হরমোন ও ডায়াবেটিস", 3),
    ("nephrology", "Nephrology", "কিডনি রোগ", 2),
    ("oncology", "Oncology", "ক্যান্সার রোগ", 1),
    ("dentistry", "Dentistry", "দন্তরোগ", 3),
    ("anesthesiology", "Anesthesiology", "অ্যানেস্থেসিওলজি", 2),
    ("radiology", "Radiology", "রেডিওলজি", 2),
]
EMERGENCY_SPECIALTY = ("emergency_medicine", "Emergency Medicine", "জরুরি চিকিৎসা")

MALE_NAMES = [("Abdul", "আবদুল"), ("Abu", "আবু"), ("Aminul", "আমিনুল"), ("Anisur", "আনিসুর"), ("Arif", "আরিফ"), ("Asif", "আসিফ"), ("Atiqur", "আতিকুর"), ("Babul", "বাবুল"), ("Delwar", "দেলোয়ার"), ("Enamul", "এনামুল"), ("Faruk", "ফারুক"), ("Habibur", "হাবিবুর"), ("Harun", "হারুন"), ("Imran", "ইমরান"), ("Jahid", "জাহিদ"), ("Kamal", "কামাল"), ("Karim", "করিম"), ("Mahbub", "মাহবুব"), ("Mahmudul", "মাহমুদুল"), ("Mizanur", "মিজানুর"), ("Mostafa", "মোস্তফা"), ("Nasir", "নাসির"), ("Nazrul", "নজরুল"), ("Rafiq", "রফিক"), ("Rakib", "রাকিব"), ("Rashed", "রাশেদ"), ("Rezaul", "রেজাউল"), ("Sabbir", "সাব্বির"), ("Shahidul", "শহিদুল"), ("Shamim", "শামীম"), ("Sohel", "সোহেল"), ("Tanvir", "তানভীর"), ("Tariq", "তারেক"), ("Touhid", "তৌহিদ"), ("Yusuf", "ইউসুফ"), ("Zahirul", "জহিরুল"), ("Zakir", "জাকির"), ("Rubel", "রুবেল"), ("Masud", "মাসুদ"), ("Shafiqul", "শফিকুল")]
FEMALE_NAMES = [("Afroza", "আফরোজা"), ("Ayesha", "আয়েশা"), ("Farzana", "ফারজানা"), ("Fatema", "ফাতেমা"), ("Halima", "হালিমা"), ("Jahanara", "জাহানারা"), ("Jesmin", "জেসমিন"), ("Kamrun", "কামরুন"), ("Khadija", "খাদিজা"), ("Laila", "লায়লা"), ("Lipi", "লিপি"), ("Mahmuda", "মাহমুদা"), ("Maksuda", "মাকসুদা"), ("Marium", "মারিয়াম"), ("Rina", "রিনা"), ("Nasrin", "নাসরিন"), ("Nazma", "নাজমা"), ("Nilufar", "নীলুফার"), ("Parveen", "পারভীন"), ("Rahima", "রহিমা"), ("Rokeya", "রোকেয়া"), ("Rubina", "রুবিনা"), ("Sabina", "সাবিনা"), ("Salma", "সালমা"), ("Shahana", "শাহানা"), ("Shirin", "শিরিন"), ("Sultana", "সুলতানা"), ("Taslima", "তাসলিমা"), ("Tahmina", "তাহমিনা"), ("Tania", "তানিয়া"), ("Umme", "উম্মে"), ("Yasmin", "ইয়াসমিন"), ("Zakia", "জাকিয়া"), ("Shapla", "শাপলা"), ("Moushumi", "মৌসুমী"), ("Popy", "পপি"), ("Rehana", "রেহানা"), ("Sharmin", "শারমিন"), ("Monira", "মনিরা"), ("Shamima", "শামীমা")]
FAMILY_NAMES = [("Ahmed", "আহমেদ"), ("Akter", "আক্তার"), ("Alam", "আলম"), ("Ali", "আলী"), ("Begum", "বেগম"), ("Biswas", "বিশ্বাস"), ("Bhuiyan", "ভূঁইয়া"), ("Chowdhury", "চৌধুরী"), ("Das", "দাস"), ("Dey", "দে"), ("Hasan", "হাসান"), ("Hossain", "হোসেন"), ("Howlader", "হাওলাদার"), ("Islam", "ইসলাম"), ("Karim", "করিম"), ("Khan", "খান"), ("Khatun", "খাতুন"), ("Majumder", "মজুমদার"), ("Mia", "মিয়া"), ("Mollah", "মোল্লা"), ("Mondal", "মণ্ডল"), ("Nath", "নাথ"), ("Paul", "পাল"), ("Rahman", "রহমান"), ("Roy", "রায়"), ("Sarker", "সরকার"), ("Sheikh", "শেখ"), ("Siddique", "সিদ্দিকী"), ("Sikder", "শিকদার"), ("Talukder", "তালুকদার"), ("Uddin", "উদ্দিন"), ("Zaman", "জামান")]

ENCOUNTER_REASONS = ["Fever for three days", "Cough and cold", "Headache", "Abdominal pain", "Back pain", "Skin rash", "Joint pain", "Routine check-up", "High blood pressure follow-up", "Diabetes follow-up", "Loose motion", "Pregnancy check-up", "Child vaccination visit", "Ear pain", "Eye irritation"]
ED_COMPLAINTS = ["Road traffic injury", "Chest pain", "Difficulty breathing", "High fever with convulsion", "Severe abdominal pain", "Fall with limb injury", "Burn injury", "Snake bite", "Labour pains", "Vomiting and dehydration", "Head injury", "Poisoning", "Sudden weakness on one side"]

# Hospital sections: (name, name_bn)
DEPARTMENTS = [("Emergency Department", "জরুরি বিভাগ"), ("Outpatient Department", "বহির্বিভাগ"), ("Inpatient Ward", "অন্তর্বিভাগ"), ("Intensive Care Unit", "নিবিড় পরিচর্যা কেন্দ্র"), ("Radiology & Imaging", "রেডিওলজি ও ইমেজিং"), ("Pathology Laboratory", "প্যাথলজি ল্যাবরেটরি")]
# Services: (code, name, name_bn, only at medical colleges)
SERVICES = [("emergency", "24/7 Emergency Care", "২৪ ঘণ্টা জরুরি সেবা", False), ("outpatient", "Outpatient Clinic", "বহির্বিভাগ", False), ("inpatient", "Inpatient Care", "অন্তর্বিভাগ", False), ("icu", "Intensive Care Unit", "আইসিইউ", False), ("ambulance", "Ambulance Service", "অ্যাম্বুলেন্স সেবা", False), ("radiology", "Radiology & Imaging", "রেডিওলজি ও ইমেজিং", False), ("laboratory", "Pathology Laboratory", "প্যাথলজি ল্যাবরেটরি", False), ("trauma", "Trauma & Burn Care", "ট্রমা ও বার্ন সেবা", True), ("blood_bank", "Blood Bank", "ব্লাড ব্যাংক", True)]

STAFF_KINDS = [
    ("emergency_desk", ["emergency.create", "ed.manage", "referral.acknowledge"]),
    ("scheduler", ["schedule.manage"]),
    ("coordinator", ["referral.acknowledge", "referral.create"]),
    ("registrar", ["consent.record_assisted"]),
]

# Major Upazilas / Thanas per district across all 64 districts of Bangladesh: district_en -> [(upazila_en, upazila_bn), ...]
UPAZILAS_BY_DISTRICT = {
    # Barishal Division
    "Barguna": [("Barguna Sadar", "বরগুনা সদর"), ("Amtali", "আমতলী"), ("Patharghata", "পাথরঘাটা"), ("Betagi", "বেতাগী")],
    "Barishal": [("Barishal Sadar", "বরিশাল সদর"), ("Bakerganj", "বাকেরগঞ্জ"), ("Banaripara", "বানারীপাড়া"), ("Gournadi", "গৌরনদী"), ("Mehendiganj", "মেহেন্দিগঞ্জ")],
    "Bhola": [("Bhola Sadar", "ভোলা সদর"), ("Char Fasson", "চরফ্যাশন"), ("Lalmohan", "লালমোহন"), ("Burhanuddin", "বোরহানউদ্দিন")],
    "Jhalokati": [("Jhalokati Sadar", "ঝালকাঠি সদর"), ("Nalchity", "নলছিটি"), ("Rajapur", "রাজাপুর"), ("Kathalia", "কাঁঠালিয়া")],
    "Patuakhali": [("Patuakhali Sadar", "পটুয়াখালী সদর"), ("Kalapara", "কলাপাড়া"), ("Galachipa", "গলাচিপা"), ("Bauphal", "বাউফল")],
    "Pirojpur": [("Pirojpur Sadar", "পিরোজপুর সদর"), ("Mathbaria", "মঠবাড়িয়া"), ("Bhandaria", "ভান্ডারিয়া"), ("Nesarabad", "নেছারাবাদ")],
    # Chattogram Division
    "Bandarban": [("Bandarban Sadar", "বান্দরবান সদর"), ("Thanchi", "থানচি"), ("Lama", "লামা"), ("Ruma", "রুমা")],
    "Brahmanbaria": [("Brahmanbaria Sadar", "ব্রাহ্মণবাড়িয়া সদর"), ("Ashuganj", "আশুগঞ্জ"), ("Kasba", "কসবা"), ("Nabinagar", "নবীনগর")],
    "Chandpur": [("Chandpur Sadar", "চাঁদপুর সদর"), ("Hajiganj", "হাজীগঞ্জ"), ("Matlab Uttar", "মতলব উত্তর"), ("Shahrasti", "শাহরাস্তি")],
    "Chattogram": [("Chattogram Sadar", "চট্টগ্রাম সদর"), ("Panchlaish", "পাঁচলাইশ"), ("Sitakunda", "সীতাকুণ্ড"), ("Hathazari", "হাটহাজারী"), ("Patiya", "পটিয়া"), ("Raozan", "রাউজান"), ("Mirsharai", "মীরসরাই"), ("Anwara", "আনোয়ারা")],
    "Cumilla": [("Cumilla Adarsha Sadar", "কুমিল্লা আদর্শ সদর"), ("Daudkandi", "দাউদকান্দি"), ("Laksam", "লাকসাম"), ("Chandina", "চান্দিনা"), ("Chauddagram", "চৌদ্দগ্রাম")],
    "Cox's Bazar": [("Cox's Bazar Sadar", "কক্সবাজার সদর"), ("Teknaf", "টেকনাফ"), ("Ukhia", "উখিয়া"), ("Chakaria", "চকরিয়া"), ("Ramu", "রামু")],
    "Feni": [("Feni Sadar", "ফেনী সদর"), ("Chhagalnaiya", "ছাগলনাইয়া"), ("Daganbhuiyan", "দাগনভূঞা"), ("Sonagazi", "সোনাগাজী")],
    "Khagrachhari": [("Khagrachhari Sadar", "খাগড়াছড়ি সদর"), ("Dighinala", "দীঘিনালা"), ("Matiranga", "মাটিরাঙ্গা"), ("Ramgarh", "রামগড়")],
    "Lakshmipur": [("Lakshmipur Sadar", "লক্ষ্মীপুর সদর"), ("Raipur", "রায়পুর"), ("Ramganj", "রামগঞ্জ"), ("Ramgati", "রামগতি")],
    "Noakhali": [("Noakhali Sadar", "নোয়াখালী সদর"), ("Begumganj", "বেগমগঞ্জ"), ("Companiganj", "কোম্পানীগঞ্জ"), ("Hatiya", "হাতিয়া"), ("Senbagh", "সেনবাগ")],
    "Rangamati": [("Rangamati Sadar", "রাঙামাটি সদর"), ("Kaptai", "কাপ্তাই"), ("Baghaichhari", "বাঘাইছড়ি"), ("Kawkhali", "কাউখালী")],
    # Dhaka Division
    "Dhaka": [("Savar", "সাভার"), ("Dhanmondi", "ধানমন্ডি"), ("Mirpur", "মিরপুর"), ("Uttara", "উত্তরা"), ("Gulshan", "গুলশান"), ("Keraniganj", "কেরানীগঞ্জ"), ("Dhamrai", "ধামরাই"), ("Dohar", "দোহার"), ("Nawabganj", "নবাবগঞ্জ")],
    "Faridpur": [("Faridpur Sadar", "ফরিদপুর সদর"), ("Bhanga", "ভাঙ্গা"), ("Boalmari", "বোয়ালমারী"), ("Nagarkanda", "নগরকান্দা")],
    "Gazipur": [("Gazipur Sadar", "গাজীপুর সদর"), ("Tongi", "টঙ্গী"), ("Kaliakair", "কালিয়াকৈর"), ("Kapasia", "কাপাসিয়া"), ("Sreepur", "শ্রীপুর")],
    "Gopalganj": [("Gopalganj Sadar", "গোপালগঞ্জ সদর"), ("Tungipara", "টুঙ্গিপাড়া"), ("Kashiani", "কাশিয়ানী"), ("Muksudpur", "মুকসুদপুর")],
    "Kishoreganj": [("Kishoreganj Sadar", "কিশোরগঞ্জ সদর"), ("Bhairab", "ভৈরব"), ("Bajitpur", "বাজিতপুর"), ("Katiadi", "কটিয়াদী")],
    "Madaripur": [("Madaripur Sadar", "মাদারীপুর সদর"), ("Shibchar", "শিবচর"), ("Kalkini", "কালকিনি"), ("Rajoir", "রাজৈর")],
    "Manikganj": [("Manikganj Sadar", "মানিকগঞ্জ সদর"), ("Saturia", "সাটুরিয়া"), ("Singair", "সিংগাইর"), ("Shivalaya", "শিবালয়")],
    "Munshiganj": [("Munshiganj Sadar", "মুন্সিগঞ্জ সদর"), ("Sreenagar", "শ্রীনগর"), ("Sirajdikhan", "সিরাজদিখান"), ("Gazaria", "গজারিয়া")],
    "Narayanganj": [("Narayanganj Sadar", "নারায়ণগঞ্জ সদর"), ("Sonargaon", "সোনারগাঁও"), ("Rupganj", "রূপগঞ্জ"), ("Bandar", "বন্দর"), ("Araihazar", "আড়াইহাজার")],
    "Narsingdi": [("Narsingdi Sadar", "নরসিংদী সদর"), ("Palash", "পলাশ"), ("Shibpur", "শিবপুর"), ("Raipura", "রায়পুরা")],
    "Rajbari": [("Rajbari Sadar", "রাজবাড়ী সদর"), ("Goalanda", "গোয়ালন্দ"), ("Pangsha", "পাংশা"), ("Baliakandi", "বালিয়াকান্দি")],
    "Shariatpur": [("Shariatpur Sadar", "শরীয়তপুর সদর"), ("Naria", "নড়িয়া"), ("Zajira", "জাজিরা"), ("Bhedarganj", "ভেদরগঞ্জ")],
    "Tangail": [("Tangail Sadar", "টাঙ্গাইল সদর"), ("Mirzapur", "মির্জাপুর"), ("Kalihati", "কালিহাতী"), ("Madhupur", "মধুপুর"), ("Sakhipur", "সখিপুর")],
    # Khulna Division
    "Bagerhat": [("Bagerhat Sadar", "বাগেরহাট সদর"), ("Mongla", "মোংলা"), ("Fakirhat", "ফকিরহাট"), ("Morrelganj", "মোড়েলগঞ্জ")],
    "Chuadanga": [("Chuadanga Sadar", "চুয়াডাঙ্গা সদর"), ("Alamdanga", "আলমডাঙ্গা"), ("Damurhuda", "দামুড়হুদা"), ("Jibannagar", "জীবননগর")],
    "Jashore": [("Jashore Sadar", "যশোর সদর"), ("Jhikargachha", "ঝিকরগাছা"), ("Sharsha", "শার্শা"), ("Abhaynagar", "অভয়নগর")],
    "Jhenaidah": [("Jhenaidah Sadar", "ঝিনাইদহ সদর"), ("Kaliganj", "কালীগঞ্জ"), ("Shailkupa", "শৈলকুপা"), ("Kotchandpur", "কোটচাঁদপুর")],
    "Khulna": [("Khulna Sadar", "খুলনা সদর"), ("Daulatpur", "দৌলতপুর"), ("Dumuria", "ডুমুরিয়া"), ("Batiaghata", "বটিয়াঘাটা"), ("Paikgachha", "পাইকগাছা")],
    "Kushtia": [("Kushtia Sadar", "কুষ্টিয়া সদর"), ("Kumarkhali", "কুমারখালী"), ("Bheramara", "ভেড়ামারা"), ("Mirpur", "মিরপুর")],
    "Magura": [("Magura Sadar", "মাগুরা সদর"), ("Mohammadpur", "মহম্মদপুর"), ("Shalikha", "শালিখা"), ("Sreepur", "শ্রীপুর")],
    "Meherpur": [("Meherpur Sadar", "মেহেরপুর সদর"), ("Gangni", "গাংনী"), ("Mujibnagar", "মুজিবনগর")],
    "Narail": [("Narail Sadar", "নড়াইল সদর"), ("Lohagara", "লোহাগড়া"), ("Kalia", "কালিয়া")],
    "Satkhira": [("Satkhira Sadar", "সাতক্ষীরা সদর"), ("Shyamnagar", "শ্যামনগর"), ("Kalaroa", "কলারোয়া"), ("Tala", "তালা")],
    # Mymensingh Division
    "Jamalpur": [("Jamalpur Sadar", "জামালপুর সদর"), ("Sarishabari", "সরিষাবাড়ী"), ("Islampur", "ইসলামপুর"), ("Dewanganj", "দেওয়ানগঞ্জ")],
    "Mymensingh": [("Mymensingh Sadar", "ময়মনসিংহ সদর"), ("Trishal", "ত্রিশাল"), ("Muktagacha", "মুক্তাগাছা"), ("Bhaluka", "ভালুকা"), ("Gaffargaon", "গফরগাঁও")],
    "Netrokona": [("Netrokona Sadar", "নেত্রকোনা সদর"), ("Durgapur", "দুর্গাপুর"), ("Kendua", "কেন্দুয়া"), ("Mohanganj", "মোহনগঞ্জ")],
    "Sherpur": [("Sherpur Sadar", "শেরপুর সদর"), ("Nalitabari", "নালিতাবাড়ী"), ("Nakla", "নকলা"), ("Sreebardi", "শ্রীবরদী")],
    # Rajshahi Division
    "Bogura": [("Bogura Sadar", "বগুড়া সদর"), ("Sherpur", "শেরপুর"), ("Shibganj", "শিবগঞ্জ"), ("Gabtali", "গাবতলী")],
    "Joypurhat": [("Joypurhat Sadar", "জয়পুরহাট সদর"), ("Panchbibi", "পাঁচবিবি"), ("Akkelpur", "আক্কেলপুর"), ("Kalai", "কালাই")],
    "Naogaon": [("Naogaon Sadar", "নওগাঁ সদর"), ("Patnitala", "পত্নীতলা"), ("Manda", "মান্দা"), ("Mohadevpur", "মহাদেবপুর")],
    "Natore": [("Natore Sadar", "নাটোর সদর"), ("Singra", "সিংড়া"), ("Baraigram", "বড়াইগ্রাম"), ("Lalpur", "লালপুর")],
    "Chapainawabganj": [("Chapainawabganj Sadar", "চাঁপাইনবাবগঞ্জ সদর"), ("Shibganj", "শিবগঞ্জ"), ("Gomastapur", "গোমস্তাপুর"), ("Nachole", "নাচোল")],
    "Pabna": [("Pabna Sadar", "পাবনা সদর"), ("Ishwardi", "ঈশ্বরদী"), ("Bera", "বেড়া"), ("Santhia", "সাঁথিয়া")],
    "Rajshahi": [("Rajshahi Sadar", "রাজশাহী সদর"), ("Paba", "পবা"), ("Bagha", "বাঘা"), ("Godagari", "গোদাগাড়ী"), ("Charghat", "চারঘাট")],
    "Sirajganj": [("Sirajganj Sadar", "সিরাজগঞ্জ সদর"), ("Shahjadpur", "শাহজাদপুর"), ("Ullahpara", "উল্লাপাড়া"), ("Kazipur", "কাজীপুর")],
    # Rangpur Division
    "Dinajpur": [("Dinajpur Sadar", "দিনাজপুর সদর"), ("Parbatipur", "পার্বতীপুর"), ("Birganj", "বীরগঞ্জ"), ("Fulbari", "ফুলবাড়ী")],
    "Gaibandha": [("Gaibandha Sadar", "গাইবান্ধা সদর"), ("Gobindaganj", "গোবিন্দগঞ্জ"), ("Palashbari", "পলাশবাড়ী"), ("Sundarganj", "সুন্দরগঞ্জ")],
    "Kurigram": [("Kurigram Sadar", "কুড়িগ্রাম সদর"), ("Ulipur", "উলিপুর"), ("Nageshwari", "নাগেশ্বরী"), ("Bhurungamari", "ভুরুঙ্গামারী")],
    "Lalmonirhat": [("Lalmonirhat Sadar", "লালমনিরহাট সদর"), ("Hatibandha", "হাতীবান্ধা"), ("Patgram", "পাটগ্রাম"), ("Kaliganj", "কালীগঞ্জ")],
    "Nilphamari": [("Nilphamari Sadar", "নীলফামারী সদর"), ("Saidpur", "সৈয়দপুর"), ("Domar", "ডোমার"), ("Jaldhaka", "জলঢাকা")],
    "Panchagarh": [("Panchagarh Sadar", "পঞ্চগড় সদর"), ("Tetulia", "তেঁতুলিয়া"), ("Boda", "বোদা"), ("Debiganj", "দেবীগঞ্জ")],
    "Rangpur": [("Rangpur Sadar", "রংপুর সদর"), ("Gangachara", "গংগাচড়া"), ("Pirganj", "পীরগঞ্জ"), ("Mithapukur", "মিঠাপুকুর"), ("Badarganj", "বদরগঞ্জ")],
    "Thakurgaon": [("Thakurgaon Sadar", "ঠাকুরগাঁও সদর"), ("Pirganj", "পীরগঞ্জ"), ("Ranisankail", "রাণীশংকৈল"), ("Baliadangi", "বালিয়াডাঙ্গী")],
    # Sylhet Division
    "Habiganj": [("Habiganj Sadar", "হবিগঞ্জ সদর"), ("Madhabpur", "মাধবপুর"), ("Chunarughat", "চুনারুঘাট"), ("Nabiganj", "নবীগঞ্জ")],
    "Moulvibazar": [("Moulvibazar Sadar", "মৌলভীবাজার সদর"), ("Sreemangal", "শ্রীমঙ্গল"), ("Kulaura", "কুলাউড়া"), ("Kamalganj", "কমলগঞ্জ")],
    "Sunamganj": [("Sunamganj Sadar", "সুনামগঞ্জ সদর"), ("Chhatak", "ছাতক"), ("Jagannathpur", "জগন্নাথপুর"), ("Tahirpur", "তাহিরপুর")],
    "Sylhet": [("Sylhet Sadar", "সিলেট সদর"), ("Beanibazar", "বিয়ানীবাজার"), ("Golapganj", "গোলাপগঞ্জ"), ("Jaintiapur", "জৈন্তাপুর"), ("Fenchuganj", "ফেঞ্চুগঞ্জ")],
}
