from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone

class CustomUser(AbstractUser):
    CATEGORY_CHOICES = [
        ('fresher', 'Fresher'),
        ('active', 'Active'),
        ('retaker', 'Retaker'),
    ]
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='fresher')
    target_exam = models.CharField(max_length=100)

class PerformanceLog(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='performance_logs')
    subject = models.CharField(max_length=100)
    score = models.FloatField()
    total_marks = models.FloatField()
    date_taken = models.DateTimeField(default=timezone.now)
    feedback = models.TextField(blank=True)

    @property
    def percentage(self):
        if self.total_marks > 0:
            return (self.score / self.total_marks) * 100
        return 0

    @property
    def grade(self):
        p = self.percentage
        if p >= 90: return 'A+'
        if p >= 80: return 'A'
        if p >= 70: return 'B'
        if p >= 60: return 'C'
        if p >= 50: return 'D'
        return 'F'

class AIPredictionLog(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='ai_plans')
    created_at = models.DateTimeField(auto_now_add=True)
    generated_plan = models.TextField()
    
    # Section 1: Basic
    name = models.CharField(max_length=100)
    age = models.IntegerField(null=True, blank=True)
    attempt_status = models.CharField(max_length=20)
    qualification = models.CharField(max_length=100)
    current_status = models.CharField(max_length=100)
    exam_name = models.CharField(max_length=100)
    
    # Section 2: Study
    study_hours = models.IntegerField()
    study_days_per_week = models.IntegerField()
    coaching_taken = models.CharField(max_length=20)
    study_method = models.CharField(max_length=50)
    online_courses = models.CharField(max_length=100)
    target_score = models.FloatField()
    
    # Section 3: Performance
    prev_attempts = models.IntegerField(default=0)
    prev_score_rank = models.CharField(max_length=100, blank=True, null=True)
    mock_score = models.FloatField(null=True, blank=True)
    score_quant = models.FloatField(default=0)
    score_reasoning = models.FloatField(default=0)
    score_gk = models.FloatField(default=0)
    score_english = models.FloatField(default=0)
    practice_completion = models.IntegerField(default=0)
    
    # Section 4: Psychology
    concentration_level = models.CharField(max_length=20)
    confidence_level = models.CharField(max_length=20)
    stress_level = models.CharField(max_length=20)
    daily_revision_time = models.CharField(max_length=50)
    weak_subjects = models.TextField()
    
    # Section 5: Resources
    newspaper_reading = models.CharField(max_length=20)
    current_affairs_prep = models.CharField(max_length=50)
    study_materials = models.CharField(max_length=100)
    online_platforms = models.CharField(max_length=100)

class Exam(models.Model):
    name = models.CharField(max_length=100)
    syllabus_link = models.URLField(blank=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name

class StudyPlan(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='study_plans')
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE)
    title = models.CharField(max_length=100)
    schedule_data = models.TextField() # JSON or Markdown
    created_at = models.DateTimeField(auto_now_add=True)
