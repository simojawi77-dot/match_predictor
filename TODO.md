# TODO — Match Predictor Project

## البنية التحتية (Infrastructure)
- [x] إنشاء ملفات الجذر: `.env`, `.env.example`, `.gitignore`, `docker-compose.yml`
- [x] إنشاء `backend/requirements.txt` و `backend/Dockerfile`
- [x] إنشاء `frontend/Dockerfile` وملفات إعداد Next.js

## Backend — Core
- [x] `backend/app/config.py` (Pydantic Settings)
- [x] `backend/app/core/cache.py` (Redis + fallback)
- [x] `backend/app/core/http_client.py` (HTTP مع retry)
- [x] `backend/app/database/session.py` + `models.py` (SQLAlchemy)
- [x] `backend/app/models/schemas.py` (Pydantic DTOs)

## Backend — Services (مراحل التحليل)
- [x] `football_service.py` (Football-Data API)
- [x] `news_service.py` (NewsAPI)
- [x] `thesportsdb_service.py` (TheSportsDB)
- [x] `data_collector.py` — المرحلة 1: جمع البيانات
- [x] `news_analyzer.py` — المرحلة 2: تحليل الأخبار (مؤكد/مشكوك/زائف)
- [x] `injury_analyzer.py` — المرحلة 3: الإصابات والغيابات
- [x] `importance_analyzer.py` — المرحلة 4: أهمية المباراة (نظام ديناميكي)
- [x] `player_analyzer.py` — المرحلة 5: حالة اللاعبين
- [x] `coach_analyzer.py` — المرحلة 6: المدربين
- [x] `conditions_analyzer.py` — المرحلة 7: الظروف الخارجية
- [x] `scoring.py` — المرحلة 8: نظام النقاط
- [x] `predictor.py` — المرحلة 9: التنبؤ النهائي
- [x] `report.py` — المرحلة 10: التقرير النهائي
- [x] `analyzer.py` — المنسّق الرئيسي

## Backend — Routes + Main
- [x] `routes/matches.py`, `routes/analysis.py`, `routes/teams.py`, `routes/standings.py`
- [x] `main.py` (تسجيل CORS + routers)

## Backend — Tests
- [x] `tests/test_scoring.py`
- [x] `tests/test_news_analyzer.py`
- [x] `tests/test_predictor.py`
- [x] `tests/test_analyzer.py`
- [x] **14/14 اختبارات ناجحة** (pytest)

## Frontend — Next.js
- [x] صفحة المباريات `pages/index.tsx`
- [x] صفحة تحليل المباراة `pages/match/[id].tsx`
- [x] لوحة الإحصائيات `pages/stats.tsx`
- [x] المكونات: MatchCard, PredictionResult, NewsList, FactorsList, Layout
- [x] `lib/api.ts` + التنسيقات
- [x] **Build ناجح** (Next.js 14.2.35 — 5 صفحات static)

## التوثيق والاختبار
- [x] `README.md` توثيق كامل
- [x] تشغيل الاختبارات (14 passed)
- [ ] تشغيل `docker-compose up` (يتطلب مفاتيح API صالحة لكل من Football-Data و NewsAPI)

