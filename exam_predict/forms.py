from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import CustomUser, PerformanceLog

class RegisterForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = ('username', 'email', 'target_exam', 'category')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})
        self.fields['category'].widget.attrs.update({'class': 'form-select'})

class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})

class PerformanceLogForm(forms.ModelForm):
    class Meta:
        model = PerformanceLog
        fields = ['subject', 'score', 'total_marks', 'date_taken', 'feedback']
        widgets = {
            'date_taken': forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}),
            'subject': forms.TextInput(attrs={'class': 'form-control'}),
            'score': forms.NumberInput(attrs={'class': 'form-control'}),
            'total_marks': forms.NumberInput(attrs={'class': 'form-control'}),
            'feedback': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def clean(self):
        cleaned_data = super().clean()
        score = cleaned_data.get('score')
        total_marks = cleaned_data.get('total_marks')
        if score is not None and total_marks is not None:
            if total_marks <= 0:
                raise forms.ValidationError("Total marks must be greater than 0.")
            if score > total_marks:
                raise forms.ValidationError("Score cannot be greater than total marks.")
        return cleaned_data

class AIPlanForm(forms.Form):
    # Section 1: Basic
    name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-control'}))
    age = forms.IntegerField(required=False, widget=forms.NumberInput(attrs={'class': 'form-control'}))
    attempt_status = forms.ChoiceField(choices=[('fresher', 'Fresher'), ('active', 'Active'), ('retaker', 'Retaker')], widget=forms.Select(attrs={'class': 'form-select'}))
    qualification = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-control'}))
    current_status = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-control'}))
    exam_name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-control'}))

    # Section 2: Study
    study_hours = forms.IntegerField(widget=forms.NumberInput(attrs={'class': 'form-control'}))
    study_days = forms.IntegerField(label="Study Days Per Week", widget=forms.NumberInput(attrs={'class': 'form-control'}))
    coaching_taken = forms.ChoiceField(choices=[('yes', 'Yes'), ('no', 'No')], widget=forms.Select(attrs={'class': 'form-select'}))
    study_method = forms.ChoiceField(choices=[('self', 'Self Study'), ('group', 'Group Study'), ('combined', 'Combined')], widget=forms.Select(attrs={'class': 'form-select'}))
    online_courses = forms.CharField(max_length=100, required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    target_score = forms.FloatField(widget=forms.NumberInput(attrs={'class': 'form-control'}))

    # Section 3: Performance
    prev_attempts = forms.IntegerField(initial=0, required=False, widget=forms.NumberInput(attrs={'class': 'form-control'}))
    prev_score = forms.CharField(label="Previous Score/Rank", required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    mock_score = forms.FloatField(required=False, widget=forms.NumberInput(attrs={'class': 'form-control'}))
    score_quant = forms.FloatField(label="Quant Score", required=False, widget=forms.NumberInput(attrs={'class': 'form-control'}))
    score_reasoning = forms.FloatField(label="Reasoning Score", required=False, widget=forms.NumberInput(attrs={'class': 'form-control'}))
    score_gk = forms.FloatField(label="GK Score", required=False, widget=forms.NumberInput(attrs={'class': 'form-control'}))
    score_english = forms.FloatField(label="English Score", required=False, widget=forms.NumberInput(attrs={'class': 'form-control'}))
    practice_completion = forms.IntegerField(label="Practice Completion (%)", required=False, widget=forms.NumberInput(attrs={'class': 'form-control'}))

    # Section 4: Psychology
    concentration = forms.ChoiceField(choices=[('high', 'High'), ('medium', 'Medium'), ('low', 'Low')], widget=forms.Select(attrs={'class': 'form-select'}))
    confidence = forms.ChoiceField(choices=[('high', 'High'), ('medium', 'Medium'), ('low', 'Low')], widget=forms.Select(attrs={'class': 'form-select'}))
    stress_level = forms.ChoiceField(choices=[('high', 'High'), ('medium', 'Medium'), ('low', 'Low')], widget=forms.Select(attrs={'class': 'form-select'}))
    revision_time = forms.CharField(label="Daily Revision Time", widget=forms.TextInput(attrs={'class': 'form-control'}))
    weak_subjects = forms.CharField(widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2}))

    # Section 5: Resources
    newspaper = forms.ChoiceField(label="Newspaper Reading", choices=[('daily', 'Daily'), ('occasionally', 'Occasionally'), ('never', 'Never')], widget=forms.Select(attrs={'class': 'form-select'}))
    current_affairs = forms.CharField(label="Current Affairs Prep", required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    materials = forms.CharField(label="Study Materials", required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    online_platforms = forms.CharField(label="Online Platforms", required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
