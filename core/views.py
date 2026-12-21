import re
from copy import deepcopy
from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.views import redirect_to_login
from django.db.models import Prefetch
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import ProgramDayForm, ProgramForm, UserProfileForm
from .models import Program, ProgramDayProgress, ProgramJoinRequest, UserProfile
from .program_content import (
    CROSSWORD_CELLS,
    PROGRAM_CROSSWORD_WORD_BANK,
    PROGRAM_CROSSWORD_WORDS,
    PROGRAM_DAYS,
    PROGRAM_DISCLAIMER,
    PROGRAM_GUIDE_STEPS,
    PROGRAM_WORKBOOK_PAGES,
    PROGRAM_WORKBOOK_SECTIONS,
)
from .services import (
    approve_join_request,
    complete_expired_programs,
    reject_join_request,
)

PROFILE_AVATAR_OPTIONS = (
    {'value': 'leaf', 'label': 'Жапырақ', 'icon': '❧'},
    {'value': 'flower', 'label': 'Гүл', 'icon': '✿'},
    {'value': 'sun', 'label': 'Күн', 'icon': '☼'},
    {'value': 'moon', 'label': 'Ай', 'icon': '☾'},
    {'value': 'wave', 'label': 'Толқын', 'icon': '≈'},
    {'value': 'star', 'label': 'Жұлдыз', 'icon': '✦'},
)


def _default_profile_handle(user):
    base = re.sub(r'[^A-Za-z0-9_.-]', '', user.get_username()).lower()
    base = (base or f'user{user.pk}')[:30]
    handle = base
    suffix = 2
    while UserProfile.objects.filter(handle__iexact=handle).exists():
        suffix_text = str(suffix)
        handle = f'{base[:30 - len(suffix_text)]}{suffix_text}'
        suffix += 1
    return handle


def home(request):
    return render(request, 'core/home.html')


def breathing_practice(request):
    return render(request, 'core/breathing_practice.html')


def programs(request):
    programs = Program.objects.all()
    active_program_request = None
    if request.user.is_authenticated:
        complete_expired_programs(user=request.user)
        programs = programs.prefetch_related(
            Prefetch(
                'join_requests',
                queryset=ProgramJoinRequest.objects.filter(user=request.user),
                to_attr='current_user_join_requests',
            )
        )
        active_program_request = (
            ProgramJoinRequest.objects.filter(
                user=request.user,
                status=ProgramJoinRequest.Status.APPROVED,
            )
            .select_related('program')
            .first()
        )

    return render(
        request,
        'core/programs.html',
        {
            'programs': programs,
            'active_program_request': active_program_request,
        },
    )


@require_POST
def request_program_access(request, program_id):
    if not request.user.is_authenticated:
        return redirect_to_login(reverse('programs'))

    program = get_object_or_404(Program, pk=program_id)
    complete_expired_programs(user=request.user)
    active_program_request = ProgramJoinRequest.objects.filter(
        user=request.user,
        status=ProgramJoinRequest.Status.APPROVED,
    ).first()
    if active_program_request and active_program_request.program_id != program.pk:
        messages.warning(
            request,
            'Бір уақытта бір бағдарламаға ғана қатыса аласың. Алдымен қазіргі бағдарламаңды аяқта немесе одан шық.',
        )
        return redirect('programs')

    join_request, created = ProgramJoinRequest.objects.get_or_create(
        user=request.user,
        program=program,
    )

    if not created and join_request.status in (
        ProgramJoinRequest.Status.REJECTED,
        ProgramJoinRequest.Status.COMPLETED,
        ProgramJoinRequest.Status.LEFT,
    ):
        join_request.status = ProgramJoinRequest.Status.PENDING
        join_request.requested_at = timezone.now()
        join_request.reviewed_at = None
        join_request.started_at = None
        join_request.ends_at = None
        join_request.ended_at = None
        join_request.save(
            update_fields=[
                'status',
                'requested_at',
                'reviewed_at',
                'started_at',
                'ends_at',
                'ended_at',
            ]
        )

    if join_request.status == ProgramJoinRequest.Status.APPROVED:
        messages.info(request, 'Бұл бағдарламаға қолжетімділігің ашық.')
        return redirect('programs')

    message = (
        'Сәлеметсіз бе Өзгеріске Қадам, сізден білгім келетіні 7 күндік '
        'практикумы еді, осы практикум туралы толық ақпарат көрсете аласыз ба?'
    )
    whatsapp_url = (
        f'https://wa.me/{settings.PROGRAM_WHATSAPP_PHONE}?'
        f'{urlencode({"text": message})}'
    )
    return redirect(whatsapp_url)


@login_required
def open_program(request, program_id):
    complete_expired_programs(user=request.user)
    join_request = get_object_or_404(
        ProgramJoinRequest.objects.select_related('program'),
        user=request.user,
        program_id=program_id,
        status=ProgramJoinRequest.Status.APPROVED,
    )
    progress_by_day = {
        progress.day_number: progress
        for progress in join_request.day_progress.all()
    }
    days = []
    previous_days_completed = True
    for day in PROGRAM_DAYS:
        progress = progress_by_day.get(day['number'])
        completed = bool(progress and progress.completed_at)
        days.append(
            {
                **day,
                'completed': completed,
                'unlocked': previous_days_completed,
            }
        )
        previous_days_completed = previous_days_completed and completed
    all_days_completed = len(days) == len(PROGRAM_DAYS) and all(
        day['completed'] for day in days
    )
    return render(
        request,
        'core/program_access.html',
        {
            'program': join_request.program,
            'join_request': join_request,
            'days': days,
            'completed_days': sum(day['completed'] for day in days),
            'progress_percent': sum(day['completed'] for day in days) * 100 // len(days),
            'all_days_completed': all_days_completed,
            'disclaimer': PROGRAM_DISCLAIMER,
            'workbook_url': reverse('program_workbook', args=[program_id]),
        },
    )


@login_required
def program_day(request, program_id, day_number):
    complete_expired_programs(user=request.user)
    join_request = get_object_or_404(
        ProgramJoinRequest.objects.select_related('program'),
        user=request.user,
        program_id=program_id,
        status=ProgramJoinRequest.Status.APPROVED,
    )
    if day_number < 1 or day_number > len(PROGRAM_DAYS):
        raise Http404

    completed_previous_days = set(
        join_request.day_progress.filter(
            day_number__lt=day_number,
            completed_at__isnull=False,
        ).values_list('day_number', flat=True)
    )
    if any(
        previous_day not in completed_previous_days
        for previous_day in range(1, day_number)
    ):
        messages.info(request, 'Алдыңғы күнді аяқтаған соң бұл күн ашылады.')
        return redirect('open_program', program_id=program_id)

    day = PROGRAM_DAYS[day_number - 1]
    progress, _ = ProgramDayProgress.objects.get_or_create(
        join_request=join_request,
        day_number=day_number,
    )
    form = ProgramDayForm(
        request.POST or None,
        prompts=day['prompts'],
        initial=progress.answers,
    )
    if request.method == 'POST':
        action = request.POST.get('action')
        if action not in ('save', 'complete'):
            raise Http404
        if form.is_valid():
            progress.answers = {**progress.answers, **form.cleaned_data}
            if action == 'complete':
                progress.completed_at = timezone.now()
            progress.save(update_fields=['answers', 'completed_at', 'updated_at'])
            if action == 'complete':
                messages.success(request, 'Күн аяқталды. Жарайсың!')
            else:
                messages.success(request, 'Жауаптарың сақталды.')
            return redirect('program_day', program_id=program_id, day_number=day_number)

    return render(
        request,
        'core/program_day.html',
        {
            'program': join_request.program,
            'day': day,
            'progress': progress,
            'form': form,
            'disclaimer': PROGRAM_DISCLAIMER,
            'previous_day': day_number - 1 if day_number > 1 else None,
            'next_day': day_number + 1 if day_number < len(PROGRAM_DAYS) else None,
        },
    )


@login_required
def program_workbook(request, program_id):
    complete_expired_programs(user=request.user)
    join_request = get_object_or_404(
        ProgramJoinRequest.objects.select_related('program'),
        user=request.user,
        program_id=program_id,
        status=ProgramJoinRequest.Status.APPROVED,
    )
    progress_by_day = {
        progress.day_number: progress
        for progress in join_request.day_progress.all()
    }
    forms_by_day = {}
    for day in PROGRAM_DAYS:
        progress = progress_by_day.get(day['number'])
        prompts = day['prompts'] + day.get('bonus_prompts', [])
        initial = dict(progress.answers) if progress else {}
        if day['number'] == 1:
            initial.setdefault(
                'participant_name',
                request.user.get_full_name() or request.user.get_username(),
            )
        forms_by_day[day['number']] = ProgramDayForm(
            request.POST if request.method == 'POST' else None,
            prompts=prompts,
            initial=initial,
            prefix=f"day{day['number']}",
        )

    if request.method == 'POST':
        if request.POST.get('action') != 'save':
            raise Http404
        forms_valid = True
        for form in forms_by_day.values():
            forms_valid = form.is_valid() and forms_valid
        if forms_valid:
            for day_number, form in forms_by_day.items():
                progress = progress_by_day.get(day_number)
                if progress is None:
                    ProgramDayProgress.objects.create(
                        join_request=join_request,
                        day_number=day_number,
                        answers=form.cleaned_data,
                    )
                else:
                    progress.answers = form.cleaned_data
                    progress.save(update_fields=['answers', 'updated_at'])
            messages.success(request, 'Жұмыс дәптеріндегі жауаптарың сақталды.')
            return redirect('program_workbook', program_id=program_id)

    pages = deepcopy(PROGRAM_WORKBOOK_PAGES)
    for page in pages:
        if page['kind'] == 'welcome':
            page['steps'] = PROGRAM_GUIDE_STEPS
            page['disclaimer'] = PROGRAM_DISCLAIMER
        elif page['kind'] == 'schedule':
            page['days'] = PROGRAM_DAYS
        elif page['kind'] == 'cover' and page.get('identity'):
            page['participant_field'] = forms_by_day[1]['participant_name']
            page['started_at'] = join_request.started_at
        elif page['kind'] == 'divider':
            day = PROGRAM_DAYS[page['day_number'] - 1]
            page['day_title'] = page.get('display_title', day['title'])
        elif page['kind'] == 'exercise':
            day = PROGRAM_DAYS[page['day_number'] - 1]
            page['day'] = day
            page['heading'] = PROGRAM_WORKBOOK_SECTIONS[page['number']]['heading']
            page['sections'] = deepcopy(
                PROGRAM_WORKBOOK_SECTIONS[page['number']]['sections']
            )
            form = forms_by_day[page['day_number']]
            for section in page['sections']:
                if 'field_keys' in section:
                    section['fields'] = [form[key] for key in section['field_keys']]
                if 'field_rows' in section:
                    section['rows'] = [
                        [form[key] for key in row]
                        for row in section['field_rows']
                    ]
        elif page['kind'] == 'crossword':
            form = forms_by_day[7]
            page['cells'] = [
                {**cell, 'field': form[cell['key']]}
                for cell in CROSSWORD_CELLS
            ]
            page['words'] = PROGRAM_CROSSWORD_WORDS
            page['word_bank'] = PROGRAM_CROSSWORD_WORD_BANK
        elif page['kind'] == 'promise':
            form = forms_by_day[7]
            page['sections'] = deepcopy(PROGRAM_WORKBOOK_SECTIONS[22]['sections'])
            for section in page['sections']:
                section['fields'] = [form[key] for key in section['field_keys']]

    return render(
        request,
        'core/program_workbook.html',
        {
            'program': join_request.program,
            'join_request': join_request,
            'pages': pages,
            'forms_by_day': forms_by_day,
            'print_on_load': (
                request.method == 'GET'
                and request.GET.get('print') == '1'
            ),
        },
    )


@login_required
@require_POST
def leave_program(request, program_id):
    complete_expired_programs(user=request.user)
    join_request = get_object_or_404(
        ProgramJoinRequest,
        user=request.user,
        program_id=program_id,
        status=ProgramJoinRequest.Status.APPROVED,
    )
    join_request.status = ProgramJoinRequest.Status.LEFT
    join_request.ended_at = timezone.now()
    join_request.save(update_fields=['status', 'ended_at'])
    messages.success(request, 'Бағдарламадан шықтың. Енді басқа бағдарламаға сұрау жібере аласың.')
    return redirect('programs')


@login_required
def profile(request):
    profile, _ = UserProfile.objects.get_or_create(
        user=request.user,
        defaults={'handle': _default_profile_handle(request.user)},
    )
    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Профилің сақталды.')
            return redirect('profile')
    else:
        form = UserProfileForm(instance=profile)

    fallback_name = request.user.get_full_name() or request.user.get_username()
    display_name = profile.display_name or fallback_name
    avatar_option = next(
        (
            option
            for option in PROFILE_AVATAR_OPTIONS
            if option['value'] == profile.avatar
        ),
        PROFILE_AVATAR_OPTIONS[0],
    )
    return render(
        request,
        'core/profile.html',
        {
            'profile': profile,
            'form': form,
            'display_name': display_name,
            'fallback_name': fallback_name,
            'avatar_options': PROFILE_AVATAR_OPTIONS,
            'avatar_option': avatar_option,
        },
    )


def sign_up(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your account has been created. Please sign in.')
            return redirect('login')
    else:
        form = UserCreationForm()

    return render(request, 'registration/signup.html', {'form': form})


@staff_member_required
def staff_dashboard(request):
    complete_expired_programs()
    return render(
        request,
        'core/staff_dashboard.html',
        {
            'program_count': Program.objects.count(),
            'user_count': get_user_model().objects.count(),
            'pending_requests': ProgramJoinRequest.objects.filter(
                status=ProgramJoinRequest.Status.PENDING
            ).select_related('user', 'program'),
        },
    )


@staff_member_required
def staff_program_list(request):
    return render(
        request,
        'core/staff_program_list.html',
        {'programs': Program.objects.all()},
    )


@staff_member_required
def staff_program_create(request):
    form = ProgramForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Program created.')
        return redirect('staff_program_list')

    return render(
        request,
        'core/staff_program_form.html',
        {'form': form, 'page_title': 'Add program'},
    )


@staff_member_required
def staff_program_edit(request, program_id):
    program = get_object_or_404(Program, pk=program_id)
    form = ProgramForm(request.POST or None, instance=program)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Program updated.')
        return redirect('staff_program_list')

    return render(
        request,
        'core/staff_program_form.html',
        {'form': form, 'page_title': 'Edit program'},
    )


@staff_member_required
def staff_program_delete(request, program_id):
    program = get_object_or_404(Program, pk=program_id)
    if request.method == 'POST':
        program.delete()
        messages.success(request, 'Program deleted.')
        return redirect('staff_program_list')

    return render(
        request,
        'core/staff_program_confirm_delete.html',
        {'program': program},
    )


@staff_member_required
@require_POST
def staff_review_join_request(request, request_id, decision):
    join_request = get_object_or_404(ProgramJoinRequest, pk=request_id)
    if decision == 'approve':
        if not approve_join_request(join_request):
            messages.warning(
                request,
                'This request was not approved because the user already has an active program.',
            )
            return redirect('staff_dashboard')
        messages.success(request, 'Join request approved.')
    elif decision == 'reject':
        reject_join_request(join_request)
        messages.success(request, 'Join request rejected.')
    else:
        raise Http404

    return redirect('staff_dashboard')
