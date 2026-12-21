import { LanguageCode, ResolvedLanguage } from '../types';

export interface LanguageMeta {
  code: LanguageCode;
  label: string;
  nativeLabel: string;
  speechLocale: string;
}

export const LANGUAGE_OPTIONS: LanguageMeta[] = [
  { code: 'auto', label: 'Auto Detect', nativeLabel: 'Auto', speechLocale: 'en-IN' },
  { code: 'en', label: 'English', nativeLabel: 'English', speechLocale: 'en-IN' },
  { code: 'hi', label: 'Hindi', nativeLabel: 'हिन्दी', speechLocale: 'hi-IN' },
  { code: 'kn', label: 'Kannada', nativeLabel: 'ಕನ್ನಡ', speechLocale: 'kn-IN' },
];

export interface StarterPrompt {
  id: string;
  category: string;
  title: string;
  prompt: string;
}

interface LocalizedCopy {
  welcomeTitle: string;
  welcomeSubtitle: string;
  inputPlaceholder: string;
  guestBanner: string;
  searchingLabel: string;
  searchFeatureLabel: string;
  starterPrompts: StarterPrompt[];
}

export const UI_COPY: Record<ResolvedLanguage, LocalizedCopy> = {
  en: {
    welcomeTitle: 'How can I help with your college enquiry today?',
    welcomeSubtitle:
      'I check relevant college documents first. When live web search is configured, I also check current web sources.',
    inputPlaceholder: 'Ask about admissions, courses, fees, scholarships, exams, or campus info...',
    guestBanner: 'Guest Mode — Your chat is temporary. Sign in to save history across sessions.',
    searchingLabel: 'Checking college documents and available web sources...',
    searchFeatureLabel: 'Live Web Search (when configured)',
    starterPrompts: [
      {
        id: 'admissions',
        category: 'Admissions',
        title: 'Eligibility & admission timeline',
        prompt: 'What are the general eligibility criteria, required documents, and admission process for undergraduate engineering and degree courses?',
      },
      {
        id: 'scholarships',
        category: 'Scholarships',
        title: 'Scholarships & fee waivers',
        prompt: 'What government and merit-based scholarships are available for college students in India, and how do I apply?',
      },
      {
        id: 'exams',
        category: 'Examinations',
        title: 'Entrance exams & schedules',
        prompt: 'What are the key upcoming college entrance exams, counselling rounds, and important dates?',
      },
      {
        id: 'campus',
        category: 'Campus & Fees',
        title: 'Hostel, fees & student policies',
        prompt: 'Explain typical college fee structure components, hostel facilities, and refund policies.',
      },
    ],
  },
  hi: {
    welcomeTitle: 'आज मैं आपकी कॉलेज संबंधी पूछताछ में कैसे मदद कर सकता हूँ?',
    welcomeSubtitle:
      'मैं पहले संबंधित कॉलेज दस्तावेज़ देखता हूँ। लाइव वेब खोज कॉन्फ़िगर होने पर वर्तमान वेब स्रोत भी देखता हूँ।',
    inputPlaceholder: 'प्रवेश, पाठ्यक्रम, शुल्क, छात्रवृत्ति, परीक्षा या कैंपस के बारे में पूछें...',
    guestBanner: 'गेस्ट मोड — आपकी चैट अस्थायी है। इतिहास सहेजने के लिए साइन इन करें।',
    searchingLabel: 'कॉलेज दस्तावेज़ और उपलब्ध वेब स्रोत देखे जा रहे हैं...',
    searchFeatureLabel: 'लाइव वेब खोज (कॉन्फ़िगर होने पर)',
    starterPrompts: [
      {
        id: 'admissions-hi',
        category: 'प्रवेश',
        title: 'पात्रता और प्रवेश प्रक्रिया',
        prompt: 'स्नातक कॉलेज प्रवेश के लिए सामान्य पात्रता, आवश्यक दस्तावेज़ और आवेदन प्रक्रिया क्या है?',
      },
      {
        id: 'scholarships-hi',
        category: 'छात्रवृत्ति',
        title: 'छात्रवृत्ति और शुल्क छूट',
        prompt: 'कॉलेज छात्रों के लिए उपलब्ध प्रमुख सरकारी और मेरिट छात्रवृत्तियाँ कौन सी हैं और आवेदन कैसे करें?',
      },
      {
        id: 'exams-hi',
        category: 'परीक्षाएँ',
        title: 'प्रवेश परीक्षा और तिथियाँ',
        prompt: 'प्रमुख कॉलेज प्रवेश परीक्षाओं, काउंसलिंग चरणों और महत्वपूर्ण तिथियों की जानकारी दें।',
      },
      {
        id: 'campus-hi',
        category: 'कैंपस और शुल्क',
        title: 'हॉस्टल, शुल्क और नियम',
        prompt: 'कॉलेज शुल्क संरचना, हॉस्टल सुविधाएँ और फीस रिफंड नीति के बारे में बताएं।',
      },
    ],
  },
  kn: {
    welcomeTitle: 'ಇಂದು ನಿಮ್ಮ ಕಾಲೇಜು ವಿಚಾರಣೆಯಲ್ಲಿ ನಾನು ಹೇಗೆ ಸಹಾಯ ಮಾಡಬಹುದು?',
    welcomeSubtitle:
      'ಮೊದಲು ಸಂಬಂಧಿತ ಕಾಲೇಜು ದಾಖಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸುತ್ತೇನೆ. ಲೈವ್ ವೆಬ್ ಹುಡುಕಾಟ ಸಂರಚಿಸಿದಾಗ ಪ್ರಸ್ತುತ ವೆಬ್ ಮೂಲಗಳನ್ನೂ ಪರಿಶೀಲಿಸುತ್ತೇನೆ.',
    inputPlaceholder: 'ಪ್ರವೇಶ, ಕೋರ್ಸ್‌ಗಳು, ಶುಲ್ಕ, ವಿದ್ಯಾರ್ಥಿವೇತನ, ಪರೀಕ್ಷೆ ಅಥವಾ ಕ್ಯಾಂಪಸ್ ಬಗ್ಗೆ ಕೇಳಿ...',
    guestBanner: 'ಅತಿಥಿ ಮೋಡ್ — ನಿಮ್ಮ ಚಾಟ್ ತಾತ್ಕಾಲಿಕವಾಗಿದೆ. ಚಾಟ್ ಇತಿಹಾಸ ಉಳಿಸಲು ಸೈನ್ ಇನ್ ಮಾಡಿ.',
    searchingLabel: 'ಕಾಲೇಜು ದಾಖಲೆಗಳು ಮತ್ತು ಲಭ್ಯವಿರುವ ವೆಬ್ ಮೂಲಗಳನ್ನು ಪರಿಶೀಲಿಸಲಾಗುತ್ತಿದೆ...',
    searchFeatureLabel: 'ಲೈವ್ ವೆಬ್ ಹುಡುಕಾಟ (ಸಂರಚಿಸಿದಾಗ)',
    starterPrompts: [
      {
        id: 'admissions-kn',
        category: 'ಪ್ರವೇಶಾತಿ',
        title: 'ಅರ್ಹತೆ ಮತ್ತು ಪ್ರವೇಶ ಪ್ರಕ್ರಿಯೆ',
        prompt: 'ಪದವಿ ಕಾಲೇಜು ಪ್ರವೇಶಕ್ಕೆ ಸಾಮಾನ್ಯ ಅರ್ಹತಾ ಮಾನದಂಡಗಳು, ಬೇಕಾದ ದಾಖಲೆಗಳು ಮತ್ತು ಅರ್ಜಿ ಪ್ರಕ್ರಿಯೆ ಏನು?',
      },
      {
        id: 'scholarships-kn',
        category: 'ವಿದ್ಯಾರ್ಥಿವೇತನ',
        title: 'ವಿದ್ಯಾರ್ಥಿವೇತನ ಮತ್ತು ಶುಲ್ಕ ರಿಯಾಯಿತಿ',
        prompt: 'ಕಾಲೇಜು ವಿದ್ಯಾರ್ಥಿಗಳಿಗೆ ಲಭ್ಯವಿರುವ ಪ್ರಮುಖ ಸರ್ಕಾರಿ ಮತ್ತು ಮೆರಿಟ್ ವಿದ್ಯಾರ್ಥಿವೇತನಗಳು ಯಾವುವು?',
      },
      {
        id: 'exams-kn',
        category: 'ಪರೀಕ್ಷೆಗಳು',
        title: 'ಪ್ರವೇಶ ಪರೀಕ್ಷೆ ಮತ್ತು ವೇಳಾಪಟ್ಟಿ',
        prompt: 'ಪ್ರಮುಖ ಕಾಲೇಜು ಪ್ರವೇಶ ಪರೀಕ್ಷೆಗಳು, ಕೌನ್ಸೆಲಿಂಗ್ ಹಂತಗಳು ಮತ್ತು ಪ್ರಮುಖ ದಿನಾಂಕಗಳ ಬಗ್ಗೆ ತಿಳಿಸಿ.',
      },
      {
        id: 'campus-kn',
        category: 'ಕ್ಯಾಂಪಸ್ ಮತ್ತು ಶುಲ್ಕ',
        title: 'ಹಾಸ್ಟೆಲ್, ಶುಲ್ಕ ಮತ್ತು ನಿಯಮಗಳು',
        prompt: 'ಕಾಲೇಜು ಶುಲ್ಕ ರಚನೆ, ಹಾಸ್ಟೆಲ್ ಸೌಲಭ್ಯಗಳು ಮತ್ತು ಶುಲ್ಕ ಮರುಪಾವತಿ ನಿಯಮಗಳನ್ನು ವಿವರಿಸಿ.',
      },
    ],
  },
};

export function resolveUiLanguage(code: LanguageCode): ResolvedLanguage {
  return code === 'auto' ? 'en' : code;
}

export function detectQuickScriptLanguage(text: string): ResolvedLanguage {
  if (/[\u0C80-\u0CFF]/.test(text)) return 'kn';
  if (/[\u0900-\u097F]/.test(text)) return 'hi';
  return 'en';
}
