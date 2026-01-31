"""
Language detection module for Sileti.
Uses lingua-py for accurate offline language detection.
"""
from typing import Optional, Tuple
try:
    from lingua import Language, LanguageDetectorBuilder
    LINGUA_AVAILABLE = True
except ImportError:
    LINGUA_AVAILABLE = False

# Supported languages with their edge-tts neural voices
# Format: language_code -> (display_name, edge_tts_voice_id)
LANGUAGE_VOICES = {
    "en": ("English", "en-US-AriaNeural"),
    "fr": ("French", "fr-FR-DeniseNeural"),
    "de": ("German", "de-DE-KatjaNeural"),
    "es": ("Spanish", "es-ES-ElviraNeural"),
    "it": ("Italian", "it-IT-ElsaNeural"),
    "pt": ("Portuguese", "pt-BR-FranciscaNeural"),
    "nl": ("Dutch", "nl-NL-ColetteNeural"),
    "pl": ("Polish", "pl-PL-AgnieszkaNeural"),
    "ru": ("Russian", "ru-RU-SvetlanaNeural"),
    "ja": ("Japanese", "ja-JP-NanamiNeural"),
    "ko": ("Korean", "ko-KR-SunHiNeural"),
    "zh": ("Chinese", "zh-CN-XiaoxiaoNeural"),
    "ar": ("Arabic", "ar-SA-ZariyahNeural"),
    "hi": ("Hindi", "hi-IN-SwaraNeural"),
    "tr": ("Turkish", "tr-TR-EmelNeural"),
    "sv": ("Swedish", "sv-SE-SofieNeural"),
    "da": ("Danish", "da-DK-ChristelNeural"),
    "no": ("Norwegian", "nb-NO-PernilleNeural"),
    "fi": ("Finnish", "fi-FI-NooraNeural"),
    "cs": ("Czech", "cs-CZ-VlastaNeural"),
    "el": ("Greek", "el-GR-AthinaNeural"),
    "he": ("Hebrew", "he-IL-HilaNeural"),
    "th": ("Thai", "th-TH-PremwadeeNeural"),
    "vi": ("Vietnamese", "vi-VN-HoaiMyNeural"),
    "id": ("Indonesian", "id-ID-GadisNeural"),
    "uk": ("Ukrainian", "uk-UA-PolinaNeural"),
}

# Map lingua Language enum to ISO codes
# Build mapping dynamically to handle different lingua versions
LINGUA_TO_ISO = {}
if LINGUA_AVAILABLE:
    # Core languages that exist in all versions
    _lang_map = {
        "ENGLISH": "en",
        "FRENCH": "fr",
        "GERMAN": "de",
        "SPANISH": "es",
        "ITALIAN": "it",
        "PORTUGUESE": "pt",
        "DUTCH": "nl",
        "POLISH": "pl",
        "RUSSIAN": "ru",
        "JAPANESE": "ja",
        "KOREAN": "ko",
        "CHINESE": "zh",
        "ARABIC": "ar",
        "HINDI": "hi",
        "TURKISH": "tr",
        "SWEDISH": "sv",
        "DANISH": "da",
        "NORWEGIAN": "no",
        "NYNORSK": "no",
        "BOKMAL": "no",
        "FINNISH": "fi",
        "CZECH": "cs",
        "GREEK": "el",
        "HEBREW": "he",
        "THAI": "th",
        "VIETNAMESE": "vi",
        "INDONESIAN": "id",
        "UKRAINIAN": "uk",
    }
    # Build mapping for languages that exist in this version
    for lang_name, iso_code in _lang_map.items():
        if hasattr(Language, lang_name):
            LINGUA_TO_ISO[getattr(Language, lang_name)] = iso_code


class LanguageDetector:
    """Detects language from text and returns appropriate edge-tts voice."""
    
    def __init__(self):
        self._detector = None
        if LINGUA_AVAILABLE:
            # Build detector with supported languages only (saves memory)
            supported_langs = [lang for lang in LINGUA_TO_ISO.keys()]
            self._detector = LanguageDetectorBuilder.from_languages(*supported_langs).build()
    
    @property
    def is_available(self) -> bool:
        """Check if language detection is available."""
        return self._detector is not None
    
    def detect(self, text: str) -> Tuple[str, str, str]:
        """
        Detect language from text.
        
        Returns:
            Tuple of (language_code, language_name, edge_tts_voice_id)
            Defaults to English if detection fails.
        """
        if not self._detector or not text.strip():
            return ("en", "English", LANGUAGE_VOICES["en"][1])
        
        try:
            detected = self._detector.detect_language_of(text)
            if detected and detected in LINGUA_TO_ISO:
                lang_code = LINGUA_TO_ISO[detected]
                if lang_code in LANGUAGE_VOICES:
                    name, voice = LANGUAGE_VOICES[lang_code]
                    return (lang_code, name, voice)
        except Exception:
            pass
        
        # Default to English
        return ("en", "English", LANGUAGE_VOICES["en"][1])
    
    def get_voice_for_language(self, lang_code: str) -> str:
        """Get edge-tts voice ID for a language code."""
        if lang_code in LANGUAGE_VOICES:
            return LANGUAGE_VOICES[lang_code][1]
        return LANGUAGE_VOICES["en"][1]
    
    def get_supported_languages(self) -> list:
        """Get list of supported language codes."""
        return list(LANGUAGE_VOICES.keys())


# Singleton instance
_detector_instance: Optional[LanguageDetector] = None

def get_detector() -> LanguageDetector:
    """Get or create the language detector singleton."""
    global _detector_instance
    if _detector_instance is None:
        _detector_instance = LanguageDetector()
    return _detector_instance
