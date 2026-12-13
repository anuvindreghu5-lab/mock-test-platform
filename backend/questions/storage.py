import mimetypes
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage
from django.utils.deconstruct import deconstructible


@deconstructible
class HybridDatabaseStorage(FileSystemStorage):
    """
    Stores uploaded media (e.g. question/option images) in PostgreSQL via StoredMediaFile
    so uploaded images survive Render container restarts and redeploys.
    Temporary PDF uploads (temp_pdfs/) stay on local filesystem for PyMuPDF processing.
    """

    TEMP_PREFIXES = ("temp_pdfs/",)

    @staticmethod
    def _normalize_name(name: str) -> str:
        return str(name or "").replace("\\", "/").lstrip("/")

    def _is_temp(self, name: str) -> bool:
        clean = self._normalize_name(name)
        return any(clean.startswith(prefix) for prefix in self.TEMP_PREFIXES)

    def _save(self, name, content):
        clean_name = self._normalize_name(name)
        if self._is_temp(clean_name):
            return super()._save(clean_name, content)

        from questions.models import StoredMediaFile

        if hasattr(content, "seek"):
            try:
                content.seek(0)
            except Exception:
                pass

        raw_bytes = content.read()
        if isinstance(raw_bytes, str):
            raw_bytes = raw_bytes.encode("utf-8")

        content_type = getattr(content, "content_type", None) or (
            mimetypes.guess_type(clean_name)[0] or "application/octet-stream"
        )

        StoredMediaFile.objects.update_or_create(
            name=clean_name,
            defaults={
                "data": raw_bytes,
                "content_type": content_type,
                "size": len(raw_bytes),
            },
        )
        return clean_name

    def exists(self, name):
        clean_name = self._normalize_name(name)
        if self._is_temp(clean_name):
            return super().exists(clean_name)

        from questions.models import StoredMediaFile

        if StoredMediaFile.objects.filter(name=clean_name).exists():
            return True
        return super().exists(clean_name)

    def _open(self, name, mode="rb"):
        clean_name = self._normalize_name(name)
        if not self._is_temp(clean_name):
            from questions.models import StoredMediaFile

            obj = StoredMediaFile.objects.filter(name=clean_name).first()
            if obj is not None:
                return ContentFile(bytes(obj.data), name=clean_name)

        return super()._open(clean_name, mode)

    def delete(self, name):
        clean_name = self._normalize_name(name)
        if not self._is_temp(clean_name):
            from questions.models import StoredMediaFile

            StoredMediaFile.objects.filter(name=clean_name).delete()

        if super().exists(clean_name):
            super().delete(clean_name)

    def size(self, name):
        clean_name = self._normalize_name(name)
        if not self._is_temp(clean_name):
            from questions.models import StoredMediaFile

            stored_size = (
                StoredMediaFile.objects.filter(name=clean_name)
                .values_list("size", flat=True)
                .first()
            )
            if stored_size is not None:
                return stored_size

        return super().size(clean_name)
