
from flask import session


TRANSLATIONS = {
    "en": {
        "app_name": "Urban Air Quality Assistant",
        "tagline": "A little more care for the air you breathe.",
        "login": "Log in",
        "register": "Create account",
        "logout": "Log out",
        "email": "Email address",
        "password": "Password",
        "confirm_password": "Confirm password",
        "dashboard": "Your air quality notebook",
        "onboarding": "Tell us about your household",
        "city": "Your city",
        "manual_aqi": "Manual AQI reading (optional)",
        "children": "Children in the household",
        "elderly": "Older adults in the household",
        "respiratory": "Someone has respiratory sensitivity",
        "purifier": "We have an air purifier",
        "commute": "Usual commute",
        "cooking": "Cooking fuel",
        "heating": "Heating method",
        "home_type": "Home type",
        "free_note": "Anything else we should know?",
        "generate_plan": "Create my protection plan",
        "daily_routine": "Your daily routine",
        "indoor_hacks": "Cleaner air at home",
        "sustainable": "Small changes that help everyone",
        "why_matters": "Why it matters",
        "effort": "Effort",
        "easy": "Easy",
        "medium": "Some effort",
        "high": "More effort",
        "completed": "Completed",
        "pending": "To do",
        "save": "Save",
        "plans": "Saved plans",
        "no_plans": "You haven't saved a plan yet.",
        "live_data": "Live AQI",
        "manual_data": "Manual AQI",
        "unavailable": "Live AQI unavailable",
        "privacy": "Your privacy",
        "consent": "Your household details are used to prepare your plan. Do not include names, addresses or other identifying information in optional notes.",
        "disclaimer": "This service provides general information, not medical advice.",
        "urgent_title": "Please seek urgent medical care",
        "urgent_message": "The symptoms you mentioned may require immediate medical attention. Call 112 or go to the nearest hospital. Do not wait for an air-quality recommendation.",
        "live_unavailable": "Live air-quality data could not be retrieved. We are using your manual reading or precautionary guidance.",
        "aqi": "Air Quality Index",
        "summary": "Today's guidance",
        "health_note": "Health note",
        "privacy_title": "Your information stays private",
        "privacy_text": "Your personal notes and household health information are not shown to administrators. We use only the information necessary to prepare your plan.",
        "admin": "Administration",
        "users": "Users",
        "total_plans": "Total plans",
        "fallback_rate": "Fallback rate",
        "aqi_distribution": "AQI band distribution",
        "plans_per_day": "Plans per day",
        "audit_log": "Audit log",
        "disable": "Disable account",
        "enable": "Enable account",
        "delete_account": "Delete my account",
        "not_found": "We couldn't find that page.",
        "rate_limited": "You've made too many requests. Please wait a little and try again.",
        "server_error": "Something went wrong. Please try again.",
        "home": "Home",
        "no_aqi": "No reliable AQI reading is available.",
        "poor_air": "Take extra care when planning outdoor activities.",
        "privacy_consent": "By continuing, you agree to use your household information to generate your air-quality plan."
    },

    "hi": {
        "app_name": "शहरी वायु गुणवत्ता सहायक",
        "tagline": "आपकी साँसों की हवा के लिए थोड़ी और सावधानी।",
        "login": "लॉग इन करें",
        "register": "खाता बनाएँ",
        "logout": "लॉग आउट",
        "email": "ईमेल पता",
        "password": "पासवर्ड",
        "confirm_password": "पासवर्ड दोबारा लिखें",
        "dashboard": "आपकी हवा की डायरी",
        "onboarding": "अपने परिवार के बारे में बताएँ",
        "city": "आपका शहर",
        "manual_aqi": "AQI की जानकारी (वैकल्पिक)",
        "children": "घर में बच्चे हैं",
        "elderly": "घर में बुज़ुर्ग हैं",
        "respiratory": "किसी को साँस संबंधी परेशानी या संवेदनशीलता है",
        "purifier": "घर में एयर प्यूरिफायर है",
        "commute": "रोज़ाना आने-जाने का तरीका",
        "cooking": "खाना पकाने का ईंधन",
        "heating": "घर गर्म रखने का तरीका",
        "home_type": "घर का प्रकार",
        "free_note": "क्या हमें कोई और बात जाननी चाहिए?",
        "generate_plan": "मेरे परिवार की सुरक्षा योजना बनाएँ",
        "daily_routine": "दिनभर की सावधानियाँ",
        "indoor_hacks": "घर की हवा बेहतर रखें",
        "sustainable": "पर्यावरण के लिए छोटे बदलाव",
        "why_matters": "यह क्यों ज़रूरी है",
        "effort": "कितनी मेहनत",
        "easy": "आसान",
        "medium": "थोड़ी मेहनत",
        "high": "ज़्यादा मेहनत",
        "completed": "पूरा हुआ",
        "pending": "अभी करना है",
        "save": "सहेजें",
        "plans": "आपकी पुरानी योजनाएँ",
        "no_plans": "अभी तक आपने कोई योजना नहीं बनाई है।",
        "live_data": "लाइव AQI",
        "manual_data": "आपकी दी हुई AQI जानकारी",
        "unavailable": "लाइव AQI उपलब्ध नहीं",
        "privacy": "आपकी निजता",
        "consent": "आपके परिवार की जानकारी का उपयोग योजना बनाने के लिए किया जाता है। वैकल्पिक नोट में नाम, पता या पहचान बताने वाली जानकारी न लिखें।",
        "disclaimer": "यह सामान्य जानकारी है, चिकित्सकीय सलाह नहीं।",
        "urgent_title": "कृपया तुरंत चिकित्सा सहायता लें",
        "urgent_message": "आपके बताए लक्षणों में तुरंत चिकित्सा सहायता की ज़रूरत हो सकती है। 112 पर कॉल करें या नज़दीकी अस्पताल जाएँ। हवा की गुणवत्ता संबंधी सुझाव का इंतज़ार न करें।",
        "live_unavailable": "लाइव वायु गुणवत्ता की जानकारी नहीं मिल सकी। आपकी दी हुई AQI जानकारी या सामान्य सावधानियों के आधार पर सुझाव दिए जा रहे हैं।",
        "aqi": "वायु गुणवत्ता सूचकांक",
        "summary": "आज के लिए सुझाव",
        "health_note": "स्वास्थ्य संबंधी जानकारी",
        "privacy_title": "आपकी जानकारी निजी रहती है",
        "privacy_text": "आपके निजी नोट और परिवार की स्वास्थ्य संबंधी जानकारी व्यवस्थापकों को नहीं दिखाई जाती। योजना बनाने के लिए ज़रूरी जानकारी का ही उपयोग किया जाता है।",
        "admin": "प्रशासन",
        "users": "उपयोगकर्ता",
        "total_plans": "कुल योजनाएँ",
        "fallback_rate": "वैकल्पिक योजना दर",
        "aqi_distribution": "AQI श्रेणियों का विवरण",
        "plans_per_day": "प्रतिदिन बनाई गई योजनाएँ",
        "audit_log": "गतिविधि रिकॉर्ड",
        "disable": "खाता बंद करें",
        "enable": "खाता चालू करें",
        "delete_account": "मेरा खाता हटाएँ",
        "not_found": "यह पृष्ठ नहीं मिला।",
        "rate_limited": "बहुत अधिक अनुरोध किए गए हैं। कृपया थोड़ी देर बाद फिर प्रयास करें।",
        "server_error": "कुछ गड़बड़ हो गई। कृपया दोबारा प्रयास करें।",
        "home": "मुखपृष्ठ",
        "no_aqi": "AQI की भरोसेमंद जानकारी उपलब्ध नहीं है।",
        "poor_air": "बाहर जाने की योजना बनाते समय अतिरिक्त सावधानी बरतें।",
        "privacy_consent": "आगे बढ़कर आप अपनी जानकारी से वायु गुणवत्ता संबंधी योजना बनाने की सहमति देते हैं।"
    }
}


def get_language():
    language = session.get("language", "en")

    if language not in TRANSLATIONS:
        return "en"

    return language


def translate(key, language=None):
    language = language or get_language()

    if language not in TRANSLATIONS:
        language = "en"

    return TRANSLATIONS[language].get(
        key,
        TRANSLATIONS["en"].get(key, key)
    )


def get_translations(language=None):
    language = language or get_language()

    if language not in TRANSLATIONS:
        language = "en"

    return TRANSLATIONS[language].copy()


def init_i18n(app):
    @app.context_processor
    def inject_translations():
        language = get_language()

        return {
            "lang": language,
            "t": lambda key: translate(key, language),
            "translations": get_translations(language)
        }
