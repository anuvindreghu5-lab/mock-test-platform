import os
from django.contrib import admin
from django.http import Http404, HttpResponse
from django.urls import path, include, re_path
from django.conf import settings
from django.utils._os import safe_join
from django.views.static import serve

from rest_framework.routers import DefaultRouter
from users.views import UserViewSet
from tests.views import MockTestViewSet
from results.views import ResultViewSet
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
# ADD THIS
from tests.views_bulk import BulkQuestionUploadView
from questions.models import StoredMediaFile


def serve_media(request, path):
    """Serve media from local disk if present, otherwise from StoredMediaFile in database."""
    clean_path = str(path or "").lstrip("/")
    if not clean_path:
        raise Http404("Media file not found")

    try:
        full_path = safe_join(str(settings.MEDIA_ROOT), clean_path)
    except Exception:
        raise Http404("Invalid media path")

    if os.path.isfile(full_path):
        return serve(request, clean_path, document_root=settings.MEDIA_ROOT)

    media_obj = StoredMediaFile.objects.filter(name=clean_path).first()
    if media_obj is not None:
        raw_bytes = bytes(media_obj.data)
        response = HttpResponse(raw_bytes, content_type=media_obj.content_type)
        response["Content-Length"] = str(len(raw_bytes))
        response["Cache-Control"] = "public, max-age=31536000"
        response["Content-Disposition"] = f'inline; filename="{os.path.basename(clean_path)}"'
        return response

    raise Http404("Media file not found")


router = DefaultRouter()
router.register(r'users', UserViewSet, basename='user')
router.register(r'tests', MockTestViewSet, basename='test')
router.register(r'results', ResultViewSet, basename='result')

urlpatterns = [
    path('admin/', admin.site.urls),

    path('api/', include(router.urls)),

    # ADD THIS
    path(
        'api/tests/<int:test_id>/bulk_questions/',
        BulkQuestionUploadView.as_view()
    ),
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # Serve media files from disk or PostgreSQL StoredMediaFile in production (DEBUG=False)
    re_path(r'^media/(?P<path>.*)$', serve_media),
]