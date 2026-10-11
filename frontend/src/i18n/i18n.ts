/**
 * i18next internationalization setup supporting English (en), Gujarati (gu), and Hindi (hi).
 */
import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';

// TODO: Support dynamic locale bundle loading from /locales/{lng}/common.json

i18n
  .use(initReactI18next)
  .init({
    lng: 'en',
    fallbackLng: 'en',
    interpolation: {
      escapeValue: false,
    },
    resources: {
      en: {
        translation: {
          app_title: "Astro Platform",
          tagline: "AI-Powered Vedic Astrology with Mathematical Precision and Classical Explanations"
        }
      },
      gu: {
        translation: {
          app_title: "Astro Platform",
          tagline: "ચોક્કસ વૈદિક જ્યોતિષ અને શાસ્ત્રીય સંદર્ભો સાથે AI જ્યોતિષી"
        }
      },
      hi: {
        translation: {
          app_title: "Astro Platform",
          tagline: "सटीक वैदिक ज्योतिष और शास्त्रीय प्रमाणों के साथ AI ज्योतिषी"
        }
      }
    }
  });

export default i18n;
