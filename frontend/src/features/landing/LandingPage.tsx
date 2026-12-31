/**
 * Public Landing Page rendered at "/" for logged-out visitors.
 * Mobile-first, dark/light theme aware, EN/GU/HI translated, with zero fabricated social proof.
 */
import React, { useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { MotionFade } from '../../components/ui/primitives.tsx';
import {
  ArrowRight,
  Calendar,
  CheckCircle2,
  Clock,
  Compass,
  HeartHandshake,
  Moon,
  ShieldCheck,
  Sparkles,
  Sun,
} from 'lucide-react';

export const LandingPage: React.FC = () => {
  const { t, i18n } = useTranslation();

  useEffect(() => {
    document.title = `${t('app_title')} — ${t('land_hero_title')}`;
  }, [i18n.language, t]);

  const features = [
    {
      icon: Compass,
      title: t('land_feat_chart_title'),
      desc: t('land_feat_chart_desc'),
      accent: 'text-indigo-600 dark:text-indigo-400 bg-indigo-50 dark:bg-indigo-950/60',
    },
    {
      icon: Clock,
      title: t('land_feat_dasha_title'),
      desc: t('land_feat_dasha_desc'),
      accent: 'text-amber-600 dark:text-amber-400 bg-amber-50 dark:bg-amber-950/50',
    },
    {
      icon: Sparkles,
      title: t('land_feat_ai_title'),
      desc: t('land_feat_ai_desc'),
      accent: 'text-violet-600 dark:text-violet-400 bg-violet-50 dark:bg-violet-950/60',
    },
    {
      icon: Sun,
      title: t('land_feat_panchang_title'),
      desc: t('land_feat_panchang_desc'),
      accent: 'text-orange-600 dark:text-orange-400 bg-orange-50 dark:bg-orange-950/50',
    },
    {
      icon: HeartHandshake,
      title: t('land_feat_matching_title'),
      desc: t('land_feat_matching_desc'),
      accent: 'text-rose-600 dark:text-rose-400 bg-rose-50 dark:bg-rose-950/50',
    },
    {
      icon: Moon,
      title: t('land_feat_daily_title'),
      desc: t('land_feat_daily_desc'),
      accent: 'text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/50',
    },
  ];

  const steps = [
    { num: '01', title: t('land_step1_title'), desc: t('land_step1_desc') },
    { num: '02', title: t('land_step2_title'), desc: t('land_step2_desc') },
    { num: '03', title: t('land_step3_title'), desc: t('land_step3_desc') },
  ];

  const pillars = [
    { title: t('land_why1_title'), desc: t('land_why1_desc') },
    { title: t('land_why2_title'), desc: t('land_why2_desc') },
    { title: t('land_why3_title'), desc: t('land_why3_desc') },
    { title: t('land_why4_title'), desc: t('land_why4_desc') },
  ];

  return (
    <MotionFade className="space-y-16 sm:space-y-20 pb-8">
      {/* 1. Hero */}
      <section className="relative overflow-hidden rounded-3xl bg-[var(--bg-surface)] border border-[var(--border-subtle)] px-6 py-12 sm:px-10 sm:py-16 lg:py-20 shadow-card">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -top-24 -right-24 w-80 h-80 rounded-full bg-indigo-500/10 dark:bg-indigo-500/15 blur-3xl"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -bottom-24 -left-24 w-72 h-72 rounded-full bg-amber-500/10 dark:bg-amber-500/10 blur-3xl"
        />

        <div className="relative max-w-3xl space-y-6">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-semibold bg-indigo-50 dark:bg-indigo-950/70 text-indigo-700 dark:text-indigo-300 border border-indigo-200/70 dark:border-indigo-800/70">
            <Compass className="w-3.5 h-3.5" />
            <span>{t('land_badge')}</span>
          </div>

          <h1 className="text-3xl sm:text-5xl font-extrabold tracking-tight text-slate-900 dark:text-white leading-tight">
            {t('land_hero_title')}
          </h1>

          <p className="text-base sm:text-lg text-slate-600 dark:text-slate-300 max-w-2xl leading-relaxed">
            {t('land_hero_subtitle')}
          </p>

          <div className="flex flex-col sm:flex-row gap-3 pt-2">
            <Link
              to="/register"
              className="inline-flex items-center justify-center gap-2 px-6 py-3 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-semibold shadow-sm transition-colors"
            >
              <span>{t('land_cta_primary')}</span>
              <ArrowRight className="w-4 h-4" />
            </Link>
            <Link
              to="/panchang"
              className="inline-flex items-center justify-center gap-2 px-6 py-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/70 hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-800 dark:text-slate-100 text-sm font-semibold transition-colors"
            >
              <Calendar className="w-4 h-4 text-amber-500" />
              <span>{t('land_cta_secondary')}</span>
            </Link>
          </div>
        </div>
      </section>

      {/* 2. Features Grid */}
      <section className="space-y-6">
        <div className="max-w-2xl space-y-2">
          <h2 className="text-2xl sm:text-3xl font-bold text-slate-900 dark:text-white">
            {t('land_features_title')}
          </h2>
          <p className="text-sm sm:text-base text-slate-600 dark:text-slate-400">
            {t('land_features_subtitle')}
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 sm:gap-5">
          {features.map((item) => {
            const Icon = item.icon;
            return (
              <div
                key={item.title}
                className="p-5 sm:p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-3"
              >
                <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${item.accent}`}>
                  <Icon className="w-5 h-5" />
                </div>
                <h3 className="text-base font-bold text-slate-900 dark:text-white">
                  {item.title}
                </h3>
                <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                  {item.desc}
                </p>
              </div>
            );
          })}
        </div>
      </section>

      {/* 3. How it works */}
      <section className="p-6 sm:p-8 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-6">
        <div className="max-w-2xl space-y-1.5">
          <h2 className="text-2xl sm:text-3xl font-bold text-slate-900 dark:text-white">
            {t('land_how_title')}
          </h2>
          <p className="text-sm sm:text-base text-slate-600 dark:text-slate-400">
            {t('land_how_subtitle')}
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          {steps.map((step) => (
            <div
              key={step.num}
              className="p-5 rounded-2xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200/80 dark:border-slate-700/70 space-y-2.5"
            >
              <span className="inline-block font-mono text-xs font-bold px-2.5 py-1 rounded-md bg-indigo-100 dark:bg-indigo-950/70 text-indigo-700 dark:text-indigo-300">
                {step.num}
              </span>
              <h3 className="text-base font-bold text-slate-900 dark:text-white">
                {step.title}
              </h3>
              <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                {step.desc}
              </p>
            </div>
          ))}
        </div>
      </section>

      {/* 4. Why NAKS */}
      <section className="space-y-6">
        <div className="max-w-2xl space-y-2">
          <h2 className="text-2xl sm:text-3xl font-bold text-slate-900 dark:text-white">
            {t('land_why_title')}
          </h2>
          <p className="text-sm sm:text-base text-slate-600 dark:text-slate-400">
            {t('land_why_subtitle')}
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 sm:gap-5">
          {pillars.map((p) => (
            <div
              key={p.title}
              className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex items-start gap-3.5"
            >
              <CheckCircle2 className="w-5 h-5 text-emerald-500 shrink-0 mt-0.5" />
              <div className="space-y-1">
                <h3 className="text-base font-bold text-slate-900 dark:text-white">
                  {p.title}
                </h3>
                <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                  {p.desc}
                </p>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* 5. Final CTA */}
      <section className="p-6 sm:p-10 rounded-3xl bg-gradient-to-br from-indigo-600 to-indigo-700 dark:from-indigo-950 dark:to-slate-900 border border-indigo-500/40 dark:border-indigo-800/70 text-white shadow-sm flex flex-col lg:flex-row lg:items-center lg:justify-between gap-6">
        <div className="space-y-2 max-w-2xl">
          <h2 className="text-2xl sm:text-3xl font-bold">
            {t('land_final_title')}
          </h2>
          <p className="text-sm sm:text-base text-indigo-100 dark:text-slate-300">
            {t('land_final_subtitle')}
          </p>
          <p className="inline-flex items-center gap-1.5 text-xs text-indigo-100/90 dark:text-slate-400 pt-1">
            <ShieldCheck className="w-4 h-4 shrink-0" />
            <span>{t('footer_disclaimer')}</span>
          </p>
        </div>

        <div className="flex flex-col sm:flex-row gap-3 shrink-0">
          <Link
            to="/register"
            className="inline-flex items-center justify-center gap-2 px-5 py-3 rounded-xl bg-white text-indigo-700 hover:bg-indigo-50 text-sm font-semibold shadow-sm transition-colors"
          >
            <span>{t('land_cta_primary')}</span>
            <ArrowRight className="w-4 h-4" />
          </Link>
          <Link
            to="/panchang"
            className="inline-flex items-center justify-center gap-2 px-5 py-3 rounded-xl border border-white/30 bg-white/10 hover:bg-white/20 text-white text-sm font-semibold transition-colors"
          >
            <Calendar className="w-4 h-4" />
            <span>{t('land_cta_secondary')}</span>
          </Link>
        </div>
      </section>
    </MotionFade>
  );
};
