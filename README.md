# ⚽ منصة تحليل مباريات كرة القدم والتنبؤ بنتائجها

منصة متكاملة لتحليل مباراة كرة القدم قبل بدايتها والتنبؤ باحتمالات الفوز والتعادل والخسارة، مع تفسير مفصّل لأسباب التوقع.

## 🧰 التقنيات المستعملة

| الطبقة | التقنية |
| ------ | ------- |
| Backend | FastAPI + Python 3.12 |
| Frontend | Next.js 14 + React 18 + Tailwind CSS + TypeScript |
| قاعدة البيانات | PostgreSQL 15 (SQLAlchemy 2.0) |
| Cache | Redis 7 (مع fallback تلقائي للذاكرة) |
| الحاويات | Docker + Docker Compose |
| الاختبارات | Pytest |

## 📚 مصادر البيانات

1. **Football-Data API** — المباريات، البطولات، الترتيب، النتائج، آخر المباريات.
2. **NewsAPI** — الأخبار الرياضية المتعلقة بالفريقين.
3. **TheSportsDB API** — معلومات الفرق، اللاعبين، والإصابات (لا يحتاج مفتاحاً خاصاً).

## 🏗️ بنية المشروع

```
match_predictor/
├── docker-compose.yml          # تشغيل كل الخدمات معاً
├── .env.example                # نموذج متغيرات البيئة
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py             # نقطة الدخول (CORS + routers)
│       ├── config.py           # إعدادات Pydantic Settings
│       ├── core/
│       │   ├── cache.py        # عميل Redis مع fallback
│       │   └── http_client.py  # عميل HTTP مع retry وكاش
│       ├── database/
│       │   ├── session.py      # SQLAlchemy engine/session
│       │   └── models.py       # نماذج ORM
│       ├── models/schemas.py   # نماذج Pydantic (DTOs)
│       ├── routes/             # نقاط النهاية API
│       ├── services/           # مراحل التحليل العشر
│       └── tests/              # اختبارات Pytest
└── frontend/
    ├── Dockerfile
    ├── pages/                  # المباريات، تحليل المباراة، الإحصائيات
    ├── components/             # مكونات الواجهة
    ├── lib/api.ts              # عميل الواجهة الخلفية
    └── styles/globals.css
```

## ⚙️ المراحل العشر للتحليل

| المرحلة | الوحدة | الوصف |
| ------- | ------ | ----- |
| 1 | `data_collector.py` | جمع بيانات المباراة والفريقين والترتيب وآخر 10 مباريات والأهداف |
| 2 | `news_analyzer.py` | تصنيف الأخبار إلى **مؤكد / مشكوك فيه / زائف** مع نسبة ثقة لكل خبر |
| 3 | `injury_analyzer.py` | الإصابات والإيقافات واللاعبين غير الجاهزين مع حساب تأثير كل غياب |
| 4 | `importance_analyzer.py` | أهمية المباراة: ودية/رسمية/كأس/نهائي/ديربي/تفادي نزول/حسم لقب — نظام ديناميكي يدرس سلوك الفريق |
| 5 | `player_analyzer.py` | دقائق آخر 5 مباريات، الإرهاق، الأداء الفردي، أيام الراحة |
| 6 | `coach_analyzer.py` | أسلوب اللعب، المرونة التكتيكية، الأداء أمام الكبار، داخل/خارج الأرض |
| 7 | `conditions_analyzer.py` | الطقس، الجمهور، السفر، الملعب، الحكم |
| 8 | `scoring.py` | نظام نقاط لكل عامل (أفضلية الأرض +10، غياب أساسي −15، إرهاق −10، نهائي +20...) |
| 9 | `predictor.py` | النسب النهائية، النتيجة المتوقعة، مستوى الثقة |
| 10 | `report.py` | التقرير النهائي: الإحصائيات، الأخبار المؤثرة، الغيابات، العوامل الإيجابية/السلبية، سبب التوقع |

## 🔌 نقاط نهاية API

| Method | Endpoint | الوصف |
| ------ | -------- | ----- |
| GET | `/api/matches` | قائمة المباريات (فلترة حسب التاريخ/البطولة/الحالة) |
| GET | `/api/matches/competitions` | البطولات المتاحة |
| GET | `/api/analysis/{match_id}` | التحليل الشامل لمباراة (المراحل العشر) |
| GET | `/api/analysis/{match_id}/history` | التحليلات المخزنة للمباراة |
| GET | `/api/teams/{team_id}` | معلومات فريق |
| GET | `/api/teams/{team_id}/matches` | مباريات فريق |
| GET | `/api/teams/{team_id}/injuries` | إصابات فريق |
| GET | `/api/standings/{competition_code}` | ترتيب بطولة (PL, PD, SA, BL1, FL1...) |
| GET | `/health` | فحص جاهزية الخدمة |

التوثيق التفاعلي متاح في `/docs` (Swagger UI).

## 🚀 التشغيل

### الطريقة 1: Docker Compose (الموصى بها)

```bash
cp .env.example .env   # ثم ضع مفاتيحك الحقيقية
docker-compose up --build
```

- الواجهة الخلفية: http://localhost:8000
- الوثائق: http://localhost:8000/docs
- الواجهة الأمامية: http://localhost:3000

### الطريقة 2: تشغيل محلي (للتطوير)

**Backend:**
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux/macOS
pip install -r requirements.txt
cp ../.env.example ../.env
uvicorn app.main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

**قاعدة البيانات و Redis محلياً:**
```bash
docker run -d --name mp-db -e POSTGRES_USER=matchpredictor -e POSTGRES_PASSWORD=matchpredictor -e POSTGRES_DB=matchpredictor -p 5432:5432 postgres:15-alpine
docker run -d --name mp-redis -p 6379:6379 redis:7-alpine
```

> 💡 **بدون مفاتيح**: يعمل المشروع حتى لو كانت مفاتيح API فارغة — يعود التحليل بنتائج جزئية مع خفض مستوى الثقة.

## 🧪 الاختبارات

```bash
cd backend
pytest app/tests -v
```

## 📦 أمثلة على الاستخدام

**جلب مباريات اليوم القادمة:**
```bash
curl "http://localhost:8000/api/matches"
```

**تحليل مباراة:**
```bash
curl "http://localhost:8000/api/analysis/409826"
```

**ترتيب الدوري الإنجليزي:**
```bash
curl "http://localhost:8000/api/standings/PL"
```

## 🗂️ متغيرات البيئة

| المتغير | الوصف | الافتراضي |
| ------- | ----- | --------- |
| `FOOTBALL_API_KEY` | مفتاح Football-Data.org | — |
| `NEWS_API_KEY` | مفتاح NewsAPI | — |
| `THE_SPORTS_DB_API_KEY` | مفتاح TheSportsDB (مجاني: `3`) | `3` |
| `DATABASE_URL` | رابط PostgreSQL | `postgresql://matchpredictor:matchpredictor@localhost:5432/matchpredictor` |
| `REDIS_URL` | رابط Redis | `redis://localhost:6379/0` |
| `CACHE_TTL` | مدة الكاش بالثواني | `300` |

## 📈 نموذج التوقع

1. **المرحلة 8** تجمع نقاطاً لكل فريق من: أفضلية الأرض، الفورم، الهجوم، الدفاع، المركز، الغيابات، الإرهاق، أهمية المباراة، الظروف الخارجية.
2. **المرحلة 9** تحوّل فرق النقاط إلى احتمالات عبر دالة لوجستية:
   - `P(home)`, `P(draw)`, `P(away)` — تُعاد تطبيعها لتُجمع 100%.
   - النتيجة المتوقعة من الأهداف المتوقعة لكل فريق.
   - مستوى الثقة من حسم الفرق وكمية البيانات المتاحة.

## 🔮 أفكار للتوسع مستقبلاً

- إضافة مزوّد طقس حقيقي (OpenWeatherMap).
- نماذج تعلّم آلة على بيانات تاريخية (XGBoost/LightGBM).
- خوارزمية تبويز Poisson للنتائج المتوقعة.
- دعم Arabic/RTL كامل في التقارير مع تصنيف الثقة.

## 📄 الترخيص

مشروع مفتوح المصدر للاستخدام التعليمي — البيانات محفوظة الحقوق لأصحابها (Football-Data.org, NewsAPI, TheSportsDB).

