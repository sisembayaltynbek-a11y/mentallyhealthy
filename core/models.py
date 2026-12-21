from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.db.models import Q


class Program(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    duration_days = models.PositiveSmallIntegerField(
        default=7,
        validators=[MinValueValidator(1)],
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['title']

    def __str__(self):
        return self.title


class UserProfile(models.Model):
    AVATAR_CHOICES = (
        ('leaf', 'Жапырақ'),
        ('flower', 'Гүл'),
        ('sun', 'Күн'),
        ('moon', 'Ай'),
        ('wave', 'Толқын'),
        ('star', 'Жұлдыз'),
    )
    FRAME_CHOICES = (
        ('none', 'Жақтаусыз'),
        ('leaf', 'Жапырақ өрнегі'),
        ('gold', 'Алтын жиек'),
        ('starlight', 'Жұлдызды жиек'),
    )
    BANNER_CHOICES = (
        ('meadow', 'Жасыл бақ'),
        ('sunrise', 'Таң шапағы'),
        ('ocean', 'Теңіз толқыны'),
        ('lavender', 'Күлгін тыныштық'),
    )
    ACCENT_CHOICES = (
        ('forest', 'Орман жасылы'),
        ('ocean', 'Теңіз көгі'),
        ('plum', 'Өрік күлгіні'),
        ('sunset', 'Күн шапағы'),
    )

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile',
    )
    display_name = models.CharField(max_length=80, blank=True)
    handle = models.CharField(
        max_length=30,
        unique=True,
        validators=[
            RegexValidator(
                regex=r'^[A-Za-z0-9_.-]+$',
                message='@атыңда латын әріптері, сандар, нүкте, сызықша және астын сызу таңбасы бола алады.',
            )
        ],
    )
    bio = models.CharField(max_length=280, blank=True)
    pronouns = models.CharField(max_length=50, blank=True)
    location = models.CharField(max_length=100, blank=True)
    website_url = models.URLField(max_length=200, blank=True)
    instagram_url = models.URLField(max_length=200, blank=True)
    telegram_url = models.URLField(max_length=200, blank=True)
    github_url = models.URLField(max_length=200, blank=True)
    interests = models.JSONField(default=list, blank=True)
    avatar = models.CharField(max_length=12, choices=AVATAR_CHOICES, default='leaf')
    frame = models.CharField(max_length=12, choices=FRAME_CHOICES, default='none')
    banner = models.CharField(max_length=12, choices=BANNER_CHOICES, default='meadow')
    accent = models.CharField(max_length=12, choices=ACCENT_CHOICES, default='forest')
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'@{self.handle}'


class ProgramJoinRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        APPROVED = 'approved', 'Approved'
        REJECTED = 'rejected', 'Rejected'
        COMPLETED = 'completed', 'Completed'
        LEFT = 'left', 'Left'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='program_join_requests',
    )
    program = models.ForeignKey(
        Program,
        on_delete=models.CASCADE,
        related_name='join_requests',
    )
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
    )
    requested_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(blank=True, null=True)
    started_at = models.DateTimeField(blank=True, null=True)
    ends_at = models.DateTimeField(blank=True, null=True)
    ended_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ['-requested_at']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'program'],
                name='unique_program_join_request',
            ),
            models.UniqueConstraint(
                fields=['user'],
                condition=Q(status='approved'),
                name='one_active_program_per_user',
            ),
        ]

    def __str__(self):
        return f'{self.user} - {self.program} ({self.get_status_display()})'


class ProgramDayProgress(models.Model):
    join_request = models.ForeignKey(
        ProgramJoinRequest,
        on_delete=models.CASCADE,
        related_name='day_progress',
    )
    day_number = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(7)],
    )
    answers = models.JSONField(default=dict)
    completed_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['day_number']
        constraints = [
            models.UniqueConstraint(
                fields=['join_request', 'day_number'],
                name='unique_join_request_day_progress',
            ),
        ]

    def __str__(self):
        return f'{self.join_request} - day {self.day_number}'
