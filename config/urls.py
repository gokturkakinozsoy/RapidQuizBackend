from django.contrib import admin
from django.http import HttpResponse, JsonResponse
from django.urls import include, path
from django.views.decorators.http import require_GET
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)


@require_GET
def api_root(request):
    """Kök URL için servis bilgisi ve keşif bağlantıları."""
    return JsonResponse(
        {
            "name": "Rapid Quiz API",
            "status": "ok",
            "version": "1.0.0",
            "health": "/api/v1/health/",
            "categories": "/api/v1/categories/",
            "scoreboard": "/api/v1/scoreboard/",
            "docs": "/api/docs/",
            "redoc": "/api/redoc/",
            "schema": "/api/schema/",
            "admin": "/admin/",
        }
    )


@require_GET
def favicon(request):
    return HttpResponse(status=204)


urlpatterns = [
    path("", api_root, name="api-root"),
    path("api/", api_root, name="api-index"),
    path("favicon.ico", favicon, name="favicon"),
    path("admin/", admin.site.urls),
    path("api/v1/", api_root, name="api-v1-root"),
    path("api/v1/", include("quiz.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="api-schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="api-schema"),
        name="swagger-ui",
    ),
    path(
        "api/redoc/",
        SpectacularRedocView.as_view(url_name="api-schema"),
        name="redoc",
    ),
]
