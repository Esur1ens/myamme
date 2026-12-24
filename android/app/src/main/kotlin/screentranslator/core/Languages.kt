package screentranslator.core

object Languages {
    val NAMES = linkedMapOf(
        "af" to "Afrikaans", "sq" to "Albanian", "ar" to "Arabic", "be" to "Belarusian",
        "bg" to "Bulgarian", "ca" to "Catalan", "zh-CN" to "Chinese (Simplified)",
        "zh-TW" to "Chinese (Traditional)", "hr" to "Croatian", "cs" to "Czech",
        "da" to "Danish", "nl" to "Dutch", "en" to "English", "et" to "Estonian",
        "tl" to "Filipino", "fi" to "Finnish", "fr" to "French", "de" to "German",
        "el" to "Greek", "he" to "Hebrew", "hi" to "Hindi", "hu" to "Hungarian",
        "is" to "Icelandic", "id" to "Indonesian", "ga" to "Irish", "it" to "Italian",
        "ja" to "Japanese", "ko" to "Korean", "la" to "Latin", "lv" to "Latvian",
        "lt" to "Lithuanian", "ms" to "Malay", "mr" to "Marathi", "no" to "Norwegian",
        "fa" to "Persian", "pl" to "Polish", "pt" to "Portuguese", "ro" to "Romanian",
        "ru" to "Russian", "sr" to "Serbian", "sk" to "Slovak", "sl" to "Slovenian",
        "es" to "Spanish", "sw" to "Swahili", "sv" to "Swedish", "ta" to "Tamil",
        "te" to "Telugu", "th" to "Thai", "tr" to "Turkish", "uk" to "Ukrainian",
        "ur" to "Urdu", "vi" to "Vietnamese", "cy" to "Welsh",
    )

    fun name(code: String) = NAMES[code] ?: Codes.NAMES[code] ?: code
}
