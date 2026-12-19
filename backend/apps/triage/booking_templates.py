"""Fixed Bengali and English templates filled strictly with database values."""
from apps.scheduling.codes import spoken_digits


def ask_name(lang: str) -> str:
    if lang == "en":
        return "Certainly, I can book the serial. May I have the patient's full name?"
    return "অবশ্যই আমি সিরিয়াল বুক করে দিচ্ছি। রোগীর পূর্ণ নামটি একটু বলবেন?"


def ask_phone(lang: str, name: str) -> str:
    if lang == "en":
        return f"Thank you, {name}. Could you please share the mobile number?"
    return f"ধন্যবাদ {name}। আপনার মোবাইল নম্বরটি একটু বলবেন?"


def ask_phone_again(lang: str) -> str:
    if lang == "en":
        return "I could not catch all 11 digits of the mobile number. Please repeat it slowly."
    return "মোবাইল নম্বরটি পুরোপুরি বুঝতে পারিনি। অনুগ্রহ করে ১১ ডিজিটের নম্বরটি আরেকবার বলবেন?"


def confirm_phone(lang: str, phone: str, *, digits_lang: str | None = None) -> str:
    spoken = spoken_digits(phone, digits_lang or lang)
    if lang == "en":
        return f"Is the number {spoken}?"
    return f"নম্বরটি কি {spoken}?"


def confirm_booking(
    lang: str,
    *,
    name: str,
    phone: str,
    doctor: str,
    day_label: str,
    session_label: str,
    serial_number: int,
    time_label: str,
    fee: int | None,
) -> str:
    if lang == "en":
        fee_part = f" (fee BDT {fee})" if fee else ""
        return (
            f"I am about to book serial {serial_number} (around {time_label}) with Dr. {doctor}{fee_part} "
            f"on {day_label} ({session_label}) for {name}, phone {phone}. Is that right?"
        )
    fee_part = f" (ফি {fee} টাকা)" if fee else ""
    return (
        f"{day_label} {session_label} সেশনে ডাক্তার {doctor}-এর কাছে{fee_part} "
        f"{name} নামের জন্য সিরিয়াল {serial_number} (আনুমানিক {time_label}) বুক করতে যাচ্ছি, ঠিক আছে কি?"
    )


def booking_confirmed(
    lang: str,
    *,
    serial_number: int,
    time_label: str,
    booking_code: str,
) -> str:
    code_spoken = spoken_digits(booking_code, lang)
    if lang == "en":
        return (
            f"Your appointment is confirmed. Serial number {serial_number}, estimated time {time_label}, "
            f"booking code {code_spoken}. A simulated confirmation SMS has been logged. "
            f"Please arrive 30 minutes early. Can I help with anything else?"
        )
    return (
        f"আপনার অ্যাপয়েন্টমেন্ট কনফার্ম হয়ে গেছে। আপনার সিরিয়াল নম্বর {serial_number}, "
        f"আনুমানিক সময় {time_label}, আর বুকিং কোড হলো {code_spoken}। "
        f"অনুগ্রহ করে সিরিয়ালের সময়ের ৩০ মিনিট আগে হাসপাতালে চলে আসবেন। আপনার কি আর কিছু লাগবে?"
    )


def slot_taken_requote(lang: str, *, serial_number: int, time_label: str) -> str:
    if lang == "en":
        return f"That serial was just taken. The next available is serial {serial_number} around {time_label}. Shall I book this one?"
    return f"আগের সিরিয়ালটি বুক হয়ে গেছে। পরবর্তী খালি সিরিয়াল হলো {serial_number}, আনুমানিক সময় {time_label}। এটি কি বুক করবো?"
