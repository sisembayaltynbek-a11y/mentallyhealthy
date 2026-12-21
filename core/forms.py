from django import forms
from django.core.exceptions import ValidationError

from .models import Program, UserProfile


class UserProfileForm(forms.ModelForm):
    interests = forms.CharField(
        label='Қызығушылықтар',
        required=False,
        max_length=500,
        widget=forms.TextInput(
            attrs={'placeholder': 'Кітап оқу, табиғат, музыка'}
        ),
        help_text='Үтірмен бөліп жаз. Ең көбі 10 белгі.',
    )

    class Meta:
        model = UserProfile
        fields = [
            'avatar',
            'frame',
            'banner',
            'accent',
            'display_name',
            'handle',
            'bio',
            'pronouns',
            'location',
            'website_url',
            'instagram_url',
            'telegram_url',
            'github_url',
            'interests',
        ]
        labels = {
            'avatar': 'Дайын аватар',
            'frame': 'Аватар жиегі',
            'banner': 'Мұқаба түсі',
            'accent': 'Профиль екпін түсі',
            'display_name': 'Көрсетілетін есім',
            'handle': '@пайдаланушы аты',
            'bio': 'Өзің туралы',
            'pronouns': 'Есімдіктер',
            'location': 'Орналасқан жер',
            'website_url': 'Веб-сайт',
            'instagram_url': 'Instagram сілтемесі',
            'telegram_url': 'Telegram сілтемесі',
            'github_url': 'GitHub сілтемесі',
        }
        help_texts = {
            'handle': 'Бос емес, латын әріптері мен сандардан тұратын бірегей атау.',
            'bio': '280 таңбаға дейін.',
            'pronouns': 'Міндетті емес.',
            'location': 'Міндетті емес.',
        }
        widgets = {
            'frame': forms.Select(),
            'banner': forms.Select(),
            'accent': forms.Select(),
            'display_name': forms.TextInput(
                attrs={'autocomplete': 'name', 'maxlength': 80}
            ),
            'bio': forms.Textarea(attrs={'rows': 4, 'maxlength': 280}),
            'pronouns': forms.TextInput(attrs={'maxlength': 50}),
            'location': forms.TextInput(attrs={'maxlength': 100}),
            'website_url': forms.URLInput(attrs={'placeholder': 'https://'}),
            'instagram_url': forms.URLInput(attrs={'placeholder': 'https://'}),
            'telegram_url': forms.URLInput(attrs={'placeholder': 'https://'}),
            'github_url': forms.URLInput(attrs={'placeholder': 'https://'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.is_bound and isinstance(self.instance.interests, list):
            self.initial['interests'] = ', '.join(self.instance.interests)

    def clean_handle(self):
        handle = self.cleaned_data['handle'].strip()
        if handle.startswith('@'):
            handle = handle[1:]
        handle = handle.lower()
        if UserProfile.objects.filter(handle__iexact=handle).exclude(
            pk=self.instance.pk
        ).exists():
            raise ValidationError('Бұл @пайдаланушы аты бос емес.')
        return handle

    def clean_interests(self):
        raw_interests = self.cleaned_data['interests'].replace('\n', ',')
        interests = []
        seen = set()
        for raw_interest in raw_interests.split(','):
            interest = raw_interest.strip().lstrip('#')
            normalized = interest.casefold()
            if not interest or normalized in seen:
                continue
            if len(interest) > 30:
                raise ValidationError('Әр қызығушылық 30 таңбадан аспауы керек.')
            interests.append(interest)
            seen.add(normalized)
        if len(interests) > 10:
            raise ValidationError('Ең көбі 10 қызығушылық қоса аласың.')
        return interests


class ProgramDayForm(forms.Form):
    def __init__(self, *args, prompts, **kwargs):
        super().__init__(*args, **kwargs)
        self.prompt_groups = []
        for prompt in prompts:
            count = prompt.get('count', 1)
            field_names = []
            for number in range(1, count + 1):
                key = f"{prompt['key']}_{number}" if count > 1 else prompt['key']
                input_type = prompt.get('input_type', 'text' if count > 1 else 'textarea')
                max_length = prompt.get('max_length', 8000)
                attrs = {'maxlength': max_length}
                if prompt.get('placeholder') and count == 1:
                    attrs['placeholder'] = prompt['placeholder']
                if input_type == 'cell':
                    attrs.update({'inputmode': 'text', 'autocomplete': 'off'})
                    widget = forms.TextInput(attrs=attrs)
                elif input_type == 'text':
                    widget = forms.TextInput(attrs=attrs)
                else:
                    attrs['rows'] = prompt.get('rows', 5)
                    widget = forms.Textarea(attrs=attrs)

                self.fields[key] = forms.CharField(
                    label=f'{number}.' if count > 1 else prompt['label'],
                    required=False,
                    max_length=max_length,
                    widget=widget,
                )
                field_names.append(key)

            self.prompt_groups.append(
                {
                    'label': prompt['label'],
                    'fields': [self[name] for name in field_names],
                    'repeated': count > 1,
                    'help_text': prompt.get('placeholder', ''),
                }
            )


class ProgramForm(forms.ModelForm):
    class Meta:
        model = Program
        fields = ['title', 'description', 'duration_days']
