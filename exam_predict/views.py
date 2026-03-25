import re
import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.utils.safestring import mark_safe
from django.utils.html import escape
from django.conf import settings
from django.db.models import Avg, Count
import google.generativeai as genai

from .models import CustomUser, PerformanceLog, AIPredictionLog, Exam, StudyPlan
from .forms import RegisterForm, LoginForm, PerformanceLogForm, AIPlanForm

def markdown_to_html(text):
    """Simple markdown to HTML converter as specified."""
    text = escape(text)
    # Headers
    text = re.sub(r'^### (.*)', r'<h3>\1</h3>', text, flags=re.MULTILINE)
    text = re.sub(r'^## (.*)', r'<h2>\1</h2>', text, flags=re.MULTILINE)
    # Bold / Italic
    text = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'\*(.*?)\*', r'<em>\1</em>', text)
    # Horizontal Rule
    text = re.sub(r'^---', r'<hr>', text, flags=re.MULTILINE)
    # Blockquotes
    text = re.sub(r'^> (.*)', r'<blockquote>\1</blockquote>', text, flags=re.MULTILINE)
    # Simple list items (not perfectly wrapped in ul/ol but functional for the requirement)
    text = re.sub(r'^-(.*)', r'<li>\1</li>', text, flags=re.MULTILINE)
    text = re.sub(r'^1\.(.*)', r'<li>\1</li>', text, flags=re.MULTILINE)
    # Newlines
    text = text.replace('\n', '<br>')
    return mark_safe(text)

def home(request):
    if request.user.is_authenticated:
        return redirect('exam_predict:dashboard')
    return render(request, 'exam_predict/landing.html')

def register_view(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Welcome {user.username}! Your account has been created.")
            return redirect('exam_predict:dashboard')
    else:
        form = RegisterForm()
    return render(request, 'registration/signup.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = LoginForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('exam_predict:dashboard')
    else:
        form = LoginForm()
    return render(request, 'registration/login.html', {'form': form})

def logout_view(request):
    if request.method == 'POST':
        logout(request)
        return redirect('exam_predict:login')
    return redirect('exam_predict:home')

@login_required
def dashboard(request):
    user = request.user
    logs = PerformanceLog.objects.filter(user=user).order_by('-date_taken')
    total_logs = logs.count()
    avg_score_val = logs.aggregate(Avg('score'))['score__avg'] or 0
    
    # Subject stats for active dashboard
    subject_stats = list(PerformanceLog.objects.filter(user=user).values('subject').annotate(avg_score=Avg('score'), count=Count('id')))
    
    # Weak areas (< 60%)
    weak_subjects_list = [s['subject'] for s in subject_stats if (s['avg_score'] / 100) < 0.6] # Assuming 100 is total
    # Better: check percentage from logs
    weak_areas = []
    for s in subject_stats:
        total = PerformanceLog.objects.filter(user=user, subject=s['subject']).aggregate(Avg('total_marks'))['total_marks__avg'] or 1
        if (s['avg_score'] / total) < 0.6:
            weak_areas.append(s['subject'])

    latest_ai_plan = AIPredictionLog.objects.filter(user=user).order_by('-created_at').first()
    ai_plan_count = AIPredictionLog.objects.filter(user=user).count()
    
    context = {
        'avg_score': round(avg_score_val, 2),
        'total_logs': total_logs,
        'weak_subjects': weak_subjects_list,
        'weak_areas': weak_areas,
        'latest_ai_plan': latest_ai_plan,
        'recent_logs': logs[:5],
        'subject_stats': subject_stats,
        'log_form': PerformanceLogForm(),
        'ai_plan_count': ai_plan_count,
        'available_exams': Exam.objects.all(),
        'study_plans': StudyPlan.objects.filter(user=user),
    }
    
    template_name = f'exam_predict/{user.category}_dashboard.html'
    return render(request, template_name, context)

@login_required
def log_performance(request):
    if request.method == 'POST':
        form = PerformanceLogForm(request.POST)
        if form.is_valid():
            log = form.save(commit=False)
            log.user = request.user
            log.save()
            messages.success(request, "Performance logged successfully!")
        else:
            messages.error(request, "Error logging performance. Please check the form.")
    return redirect('exam_predict:dashboard')

@login_required
def delete_log(request, pk):
    if request.method == 'POST':
        log = get_object_or_404(PerformanceLog, pk=pk, user=request.user)
        log.delete()
        messages.success(request, "Log deleted.")
    return redirect('exam_predict:dashboard')

@login_required
def ai_plan(request):
    if request.method == 'POST':
        form = AIPlanForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            
            # Build prompt
            category_context = {
                'fresher': 'encouraging beginner',
                'active': 'tactical advice',
                'retaker': 'confidence boost'
            }.get(request.user.category, 'professional')
            
            prompt = f"""
            You are ExamPredict AI — an expert Indian competitive exam coach with 20+ years of experience.

            Student Profile:
            - Name: {data['name']}
            - Category: {request.user.category.capitalize()}
            - Target Exam: {data['exam_name']}
            - Preparation Status: {data['current_status']}
            - Daily Study Hours: {data['study_hours']}
            - Weekly Study Days: {data['study_days']}
            - Mock Score: {data.get('mock_score') or 'N/A'}
            - Previous Score/Rank: {data.get('prev_score') or 'N/A'}
            - Previous Attempts: {data.get('prev_attempts') or 0}
            - Weak Subjects: {data.get('weak_subjects') or 'N/A'}
            - Stress Level: {data.get('stress_level', 'moderate').capitalize()}
            - Confidence Level: {data.get('confidence', 'medium').capitalize()}
            - Syllabus Completion: {data.get('practice_completion') or 0}%
            - Subject Scores: Quant: {data.get('score_quant') or 'N/A'}, Reasoning: {data.get('score_reasoning') or 'N/A'}, GK: {data.get('score_gk') or 'N/A'}, English: {data.get('score_english') or 'N/A'}

            Tailor your entire response for a {request.user.category} who needs {'encouragement and a clear starting point' if request.user.category == 'fresher' else 'tactical advice' if request.user.category == 'active' else 'a strategy for a comeback and confidence boost'}.

            Generate a complete, structured preparation guide using EXACTLY these section headings:

            ## 1. {data['exam_name']} Syllabus Overview
            List all key subjects with important topics and marks/question distribution. Be specific to {data['exam_name']}.

            ## 2. Day-wise Study Schedule ({data['study_hours']} hours/day)
            Give a clear hour-by-hour breakdown for a typical study day.
            Then give a complete Monday to Sunday sample schedule with specific subjects and topics for each day.

            ## 3. Weekly Plan with Subject Rotation
            Provide a 4-week monthly plan. Give extra time to weak subjects: {data['weak_subjects']}.
            Include dedicated mock test days and revision days.

            ## 4. Recommended Books and Resources
            For {data['exam_name']}, list:
            **Must-Have Books:** (title + author)
            **Optional Books:** (title + author)
            **Free Online Resources:** (YouTube channels, websites, apps)

            ## 5. Tips for a {request.user.category.capitalize()} context
            Give exactly 7 specific, actionable tips.
            - Directly address stress level ({data['stress_level']}) with stress management techniques
            - Address confidence ({data['confidence']}) with confidence-building strategies
            - Give specific improvement strategies for: {data['weak_subjects']}

            ## Key Mindset Reminder
            Write 3-4 sentences of powerful, personalised motivation for a {request.user.category.capitalize()} targeting {data['exam_name']}.

            Format rules: Use **bold** for key points, bullet points (-) for lists, *italics* for day/subject labels.
            """
            
            try:
                genai.configure(api_key=settings.GOOGLE_API_KEY)
                model = genai.GenerativeModel(settings.GEMINI_MODEL)
                response = model.generate_content(prompt)
                generated_plan_text = response.text
                generated_plan_html = markdown_to_html(generated_plan_text)
                
                # Save to AIPredictionLog
                AIPredictionLog.objects.create(
                    user=request.user,
                    generated_plan=generated_plan_text,
                    name=data.get('name', ''),
                    age=data.get('age'),
                    attempt_status=data.get('attempt_status', ''),
                    qualification=data.get('qualification', ''),
                    current_status=data.get('current_status', ''),
                    exam_name=data.get('exam_name', ''),
                    study_hours=data.get('study_hours', 0),
                    study_days_per_week=data.get('study_days', 0),
                    coaching_taken=data.get('coaching_taken', 'no'),
                    study_method=data.get('study_method', 'self'),
                    online_courses=data.get('online_courses', ''),
                    target_score=data.get('target_score', 0.0),
                    prev_attempts=data.get('prev_attempts', 0),
                    prev_score_rank=data.get('prev_score', ''),
                    mock_score=data.get('mock_score'),
                    score_quant=data.get('score_quant', 0.0),
                    score_reasoning=data.get('score_reasoning', 0.0),
                    score_gk=data.get('score_gk', 0.0),
                    score_english=data.get('score_english', 0.0),
                    practice_completion=data.get('practice_completion', 0),
                    concentration_level=data.get('concentration', 'medium'),
                    confidence_level=data.get('confidence', 'medium'),
                    stress_level=data.get('stress_level', 'medium'),
                    daily_revision_time=data.get('revision_time', ''),
                    weak_subjects=data.get('weak_subjects', ''),
                    newspaper_reading=data.get('newspaper', 'never'),
                    current_affairs_prep=data.get('current_affairs', ''),
                    study_materials=data.get('materials', ''),
                    online_platforms=data.get('online_platforms', '')
                )
                
                past_plans = AIPredictionLog.objects.filter(user=request.user).order_by('-created_at')
                
                return render(request, 'exam_predict/ai_plan_result.html', {
                    'generated_plan_html': generated_plan_html,
                    'past_plans': past_plans
                })
                
            except Exception as e:
                error_msg = str(e)
                if "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg:
                    messages.error(request, "AI Quota exhausted. Please try again after some time.")
                else:
                    messages.error(request, f"An error occurred: {error_msg}")
                return redirect('exam_predict:generate_ai_plan')
    else:
        # Pre-fill with user info
        initial_data = {
            'exam_name': request.user.target_exam,
            'attempt_status': request.user.category
        }
        form = AIPlanForm(initial=initial_data)
    
    return render(request, 'exam_predict/ai_plan_form.html', {'form': form})

@login_required
def chart_data_api(request):
    logs = PerformanceLog.objects.filter(user=request.user).order_by('date_taken')
    labels = [log.date_taken.strftime('%d %b') for log in logs]
    scores = [log.percentage for log in logs]
    
    subject_stats = {}
    for log in logs:
        if log.subject not in subject_stats:
            subject_stats[log.subject] = []
        subject_stats[log.subject].append(log.percentage)
    
    # Calculate avg per subject
    subject_avgs = {subj: round(sum(scores)/len(scores), 2) for subj, scores in subject_stats.items()}
    
    return JsonResponse({
        'labels': labels,
        'scores': scores,
        'subjects': subject_avgs
    })
