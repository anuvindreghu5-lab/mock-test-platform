"""
backend/apps/questions/models.py
"""

from django.db import models
from django.db.models.signals import post_delete
from django.dispatch import receiver


class StoredMediaFile(models.Model):
    """Stores uploaded question/option image blobs in the database so they persist on Render."""

    name = models.CharField(max_length=500, unique=True, db_index=True)
    data = models.BinaryField()
    content_type = models.CharField(max_length=100, default="image/jpeg")
    size = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.size} bytes)"


class Question(models.Model):

    # ─────────────────────────────
    # SUBJECTS
    # ─────────────────────────────

    SUBJECT_CHOICES = [
        ("math", "Mathematics"),
        ("english", "English"),
        ("engineering mechanics", "Engineering Mechanics"),
        ("engineering graphics", "Engineering Graphics"),
        ("general engineering civil", "General Engineering (Civil)"),
        ("general engineering mechanical", "General Engineering (Mechanical)"),
        ("general engineering computer", "General Engineering (Computer)"),
        ("general engineering electrical", "General Engineering (Electrical)"),
        ("general engineering electronics", "General Engineering (Electronics)"),
        ("unknown", "Unknown"),
    ]


    # ─────────────────────────────
    # QUESTION TYPES
    # ─────────────────────────────

    TYPE_CHOICES = [

        ("mcq", "Multiple Choice"),
        ("short_answer", "Short Answer"),
        ("long_answer", "Long Answer"),
    ]


    # ─────────────────────────────
    # DIFFICULTY
    # ─────────────────────────────

    DIFFICULTY_CHOICES = [

        ("easy", "Easy"),
        ("medium", "Medium"),
        ("hard", "Hard"),
    ]


    # ─────────────────────────────
    # MAIN FIELDS
    # ─────────────────────────────

    test = models.ForeignKey(
        'tests.MockTest',
        on_delete=models.CASCADE,
        related_name='questions'
    )

    question_number = models.IntegerField()

    subject = models.CharField(
        max_length=50,
        choices=SUBJECT_CHOICES,
        default="unknown"
    )

    question_text = models.TextField(blank=True)

    # PDF image mode — preserves maths / matrices / trig from original PDF
    use_image_display = models.BooleanField(default=False)
    question_image = models.ImageField(
        upload_to="questions/%Y/%m/",
        blank=True,
        null=True,
    )
    option_a_image = models.ImageField(
        upload_to="questions/%Y/%m/",
        blank=True,
        null=True,
    )
    option_b_image = models.ImageField(
        upload_to="questions/%Y/%m/",
        blank=True,
        null=True,
    )
    option_c_image = models.ImageField(
        upload_to="questions/%Y/%m/",
        blank=True,
        null=True,
    )
    option_d_image = models.ImageField(
        upload_to="questions/%Y/%m/",
        blank=True,
        null=True,
    )

    # OPTIONS

    option_a = models.TextField(blank=True)
    option_b = models.TextField(blank=True)
    option_c = models.TextField(blank=True)
    option_d = models.TextField(blank=True)

    # ANSWER

    correct_answer = models.CharField(
        max_length=5,
        blank=True
    )

    # TYPE

    question_type = models.CharField(
        max_length=20,
        choices=TYPE_CHOICES,
        default="mcq"
    )

    # DIFFICULTY

    difficulty = models.CharField(
        max_length=10,
        choices=DIFFICULTY_CHOICES,
        default="medium"
    )

    # CREATED TIME

    created_at = models.DateTimeField(
        auto_now_add=True
    )


    # ─────────────────────────────
    # HELPER METHODS
    # ─────────────────────────────

    def get_options(self):

        return [

            self.option_a,
            self.option_b,
            self.option_c,
            self.option_d,
        ]


    # ─────────────────────────────
    # STRING
    # ─────────────────────────────

    class Meta:

        ordering = ["question_number"]


    def __str__(self):

        return (
            f"Q{self.question_number} "
            f"[{self.subject}]"
        )


@receiver(post_delete, sender=Question)
def cleanup_question_media(sender, instance, **kwargs):
    """Remove StoredMediaFile blobs when a Question is deleted and no other Question uses them."""
    names = []
    for field_name in (
        "question_image",
        "option_a_image",
        "option_b_image",
        "option_c_image",
        "option_d_image",
    ):
        field = getattr(instance, field_name, None)
        name = getattr(field, "name", "") if field else ""
        if name:
            names.append((field_name, name))

    if not names:
        return

    try:
        for field_name, name in names:
            if not Question.objects.filter(**{field_name: name}).exists():
                StoredMediaFile.objects.filter(name=name).delete()
    except Exception:
        pass