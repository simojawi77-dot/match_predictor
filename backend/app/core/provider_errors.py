"""Safe HTTP errors for football data; never expose raw provider bodies."""
from fastapi import HTTPException
from app.core.http_client import ApiError
from app.services.football_service import FootballDataError


def football_provider_http_error(exc: FootballDataError) -> HTTPException:
    """Return helpful, safe diagnostics without leaking upstream bodies or keys."""
    if str(exc) == "football_data_api_key_missing":
        return HTTPException(
            status_code=503,
            detail="مفتاح Football-Data غير مضبوط. ضيف FOOTBALL_API_KEY في .env.",
        )
    cause = exc.__cause__
    if isinstance(cause, ApiError):
        if cause.status_code in (401, 403):
            return HTTPException(
                status_code=503,
                detail="Football-Data رفض المصادقة أو صلاحية البطولة في الخطة المجانية.",
            )
        if cause.status_code == 429:
            return HTTPException(
                status_code=429,
                detail="وصلنا لحد الطلبات المجانية. استعمل الكاش أو رجع بعد تجدد الحصة.",
            )
        if cause.status_code == 503:
            return HTTPException(
                status_code=503,
                detail="مصدر البيانات متوقف مؤقتاً أو Redis غير متاح للحماية من تجاوز الحصة.",
            )
    return HTTPException(
        status_code=502,
        detail="تعذر جلب البيانات من Football-Data. تحقق من الاتصال وتغطية البطولة.",
    )


