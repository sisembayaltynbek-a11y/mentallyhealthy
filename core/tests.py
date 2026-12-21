from datetime import timedelta
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Program, ProgramDayProgress, ProgramJoinRequest, UserProfile


class AuthenticationTests(TestCase):
    password = 'Q7!vR9#kM2@pL5x'

    def test_sign_up_creates_user_and_redirects_to_login(self):
        response = self.client.post(
            '/accounts/signup/',
            {
                'username': 'jane',
                'password1': self.password,
                'password2': self.password,
            },
        )

        self.assertRedirects(response, '/accounts/login/')
        self.assertTrue(get_user_model().objects.filter(username='jane').exists())

    def test_sign_in_and_sign_out(self):
        user = get_user_model().objects.create_user(
            username='jane',
            password=self.password,
        )

        response = self.client.post(
            '/accounts/login/',
            {'username': user.username, 'password': self.password},
        )

        self.assertRedirects(response, '/')
        self.assertTrue(response.wsgi_request.user.is_authenticated)

        response = self.client.post('/accounts/logout/')

        self.assertRedirects(response, '/')
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_sign_up_rejects_mismatched_passwords(self):
        response = self.client.post(
            '/accounts/signup/',
            {
                'username': 'jane',
                'password1': self.password,
                'password2': 'a-different-password',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(get_user_model().objects.filter(username='jane').exists())

    def test_programs_page_lists_every_program(self):
        Program.objects.create(title='Example program', description='A brief overview.')

        response = self.client.get('/programs/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Example program')
        self.assertContains(response, 'Өзгеріске қадам')

    def test_programs_page_links_to_breathing_practice(self):
        response = self.client.get(reverse('programs'))

        self.assertContains(response, 'Тыныс алу жаттығуы')
        self.assertContains(response, reverse('breathing_practice'))
        self.assertContains(response, 'Тыныс алу жаттығуы бұл шектеуге кірмейді')

    def test_breathing_practice_is_public_and_creates_no_join_request(self):
        response = self.client.get(reverse('breathing_practice'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Жаттығуды қалағаныңша қайта бастай аласың')
        self.assertEqual(ProgramJoinRequest.objects.count(), 0)

    def test_breathing_practice_does_not_affect_active_program_access(self):
        user = get_user_model().objects.create_user(
            username='jane',
            password=self.password,
        )
        program = Program.objects.create(title='Example program')
        join_request = ProgramJoinRequest.objects.create(
            user=user,
            program=program,
            status=ProgramJoinRequest.Status.APPROVED,
        )
        self.client.force_login(user)

        response = self.client.get(reverse('breathing_practice'))
        join_request.refresh_from_db()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(join_request.status, ProgramJoinRequest.Status.APPROVED)
        self.assertEqual(ProgramJoinRequest.objects.filter(user=user).count(), 1)

    def test_join_request_creates_pending_request_and_redirects_to_whatsapp(self):
        user = get_user_model().objects.create_user(
            username='jane',
            password=self.password,
        )
        program = Program.objects.create(title='Example program')
        self.client.force_login(user)

        response = self.client.post(
            reverse('request_program_access', args=[program.pk]),
        )

        self.assertEqual(response.status_code, 302)
        url = urlsplit(response['Location'])
        self.assertEqual(url.netloc, 'wa.me')
        self.assertEqual(url.path, '/87082406575')
        self.assertEqual(
            parse_qs(url.query)['text'],
            [
                'Сәлеметсіз бе Өзгеріске Қадам, сізден білгім келетіні 7 күндік '
                'практикумы еді, осы практикум туралы толық ақпарат көрсете аласыз ба?'
            ],
        )
        self.assertTrue(
            ProgramJoinRequest.objects.filter(
                user=user,
                program=program,
                status=ProgramJoinRequest.Status.PENDING,
            ).exists()
        )

    def test_rejected_join_request_can_be_submitted_again(self):
        user = get_user_model().objects.create_user(
            username='jane',
            password=self.password,
        )
        program = Program.objects.create(title='Example program')
        join_request = ProgramJoinRequest.objects.create(
            user=user,
            program=program,
            status=ProgramJoinRequest.Status.REJECTED,
        )
        self.client.force_login(user)

        self.client.post(reverse('request_program_access', args=[program.pk]))

        join_request.refresh_from_db()
        self.assertEqual(join_request.status, ProgramJoinRequest.Status.PENDING)
        self.assertIsNone(join_request.reviewed_at)

    def test_admin_can_approve_and_reject_join_requests(self):
        program = Program.objects.create(title='Example program')
        first_user = get_user_model().objects.create_user(
            username='first',
            password=self.password,
        )
        second_user = get_user_model().objects.create_user(
            username='second',
            password=self.password,
        )
        approved_request = ProgramJoinRequest.objects.create(
            user=first_user,
            program=program,
        )
        rejected_request = ProgramJoinRequest.objects.create(
            user=second_user,
            program=program,
        )
        admin_user = get_user_model().objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password=self.password,
        )
        self.client.force_login(admin_user)
        changelist_url = reverse('admin:core_programjoinrequest_changelist')

        self.client.post(
            changelist_url,
            {
                'action': 'approve_join_requests',
                '_selected_action': [str(approved_request.pk)],
            },
        )
        self.client.post(
            changelist_url,
            {
                'action': 'reject_join_requests',
                '_selected_action': [str(rejected_request.pk)],
            },
        )

        approved_request.refresh_from_db()
        rejected_request.refresh_from_db()
        self.assertEqual(approved_request.status, ProgramJoinRequest.Status.APPROVED)
        self.assertIsNotNone(approved_request.reviewed_at)
        self.assertEqual(rejected_request.status, ProgramJoinRequest.Status.REJECTED)
        self.assertIsNotNone(rejected_request.reviewed_at)

        self.client.force_login(first_user)
        self.assertContains(self.client.get('/programs/'), 'Қолжетімділік ашық')
        self.client.force_login(second_user)
        self.assertContains(self.client.get('/programs/'), 'Қолжетімділікті қайта сұрау')

    def test_profile_requires_sign_in_and_shows_account_details(self):
        response = self.client.get('/profile/')

        self.assertRedirects(response, '/accounts/login/?next=/profile/')

        user = get_user_model().objects.create_user(
            username='jane',
            email='jane@example.com',
            password=self.password,
        )
        self.client.force_login(user)
        response = self.client.get('/profile/')

        self.assertContains(response, 'jane')
        self.assertContains(response, 'jane@example.com')
        self.assertContains(response, '@jane')
        self.assertContains(response, 'Бұл профиль жеке')

    def test_profile_customizations_save_and_remain_private(self):
        user = get_user_model().objects.create_user(
            username='member',
            password=self.password,
        )
        self.client.force_login(user)
        profile_url = reverse('profile')

        self.assertEqual(self.client.get(profile_url).status_code, 200)
        profile = UserProfile.objects.get(user=user)
        response = self.client.post(
            profile_url,
            {
                'display_name': 'Аружан 🌱',
                'handle': '@Aruzhan',
                'bio': 'Кітап пен табиғатты жақсы көремін.',
                'pronouns': 'ол/оған',
                'location': 'Алматы',
                'website_url': 'https://example.com',
                'instagram_url': 'https://instagram.com/example',
                'telegram_url': 'https://t.me/example',
                'github_url': 'https://github.com/example',
                'interests': 'Кітап оқу, музыка, #кітап оқу, табиғат',
                'avatar': 'flower',
                'frame': 'gold',
                'banner': 'ocean',
                'accent': 'plum',
            },
        )

        self.assertRedirects(response, profile_url)
        profile.refresh_from_db()
        self.assertEqual(profile.display_name, 'Аружан 🌱')
        self.assertEqual(profile.handle, 'aruzhan')
        self.assertEqual(profile.interests, ['Кітап оқу', 'музыка', 'табиғат'])
        self.assertEqual(profile.avatar, 'flower')
        self.assertEqual(profile.frame, 'gold')
        self.assertEqual(profile.banner, 'ocean')
        self.assertEqual(profile.accent, 'plum')

        response = self.client.get(profile_url)
        self.assertContains(response, 'Аружан 🌱')
        self.assertContains(response, 'Алматы')
        self.assertContains(response, 'instagram.com/example')

        other_user = get_user_model().objects.create_user(
            username='another-member',
            password=self.password,
        )
        self.client.force_login(other_user)
        response = self.client.get(profile_url)
        self.assertNotContains(response, 'Аружан 🌱')
        self.assertNotContains(response, 'instagram.com/example')

    def test_profile_rejects_duplicate_handles_and_unsafe_links(self):
        existing_user = get_user_model().objects.create_user(
            username='existing',
            password=self.password,
        )
        UserProfile.objects.create(user=existing_user, handle='taken')
        user = get_user_model().objects.create_user(
            username='member',
            password=self.password,
        )
        self.client.force_login(user)

        response = self.client.post(
            reverse('profile'),
            {
                'display_name': 'Member',
                'handle': 'TAKEN',
                'bio': '',
                'pronouns': '',
                'location': '',
                'website_url': 'javascript:alert(1)',
                'instagram_url': '',
                'telegram_url': '',
                'github_url': '',
                'interests': '',
                'avatar': 'leaf',
                'frame': 'none',
                'banner': 'meadow',
                'accent': 'forest',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Бұл @пайдаланушы аты бос емес.')
        self.assertIn('website_url', response.context['form'].errors)
        profile = UserProfile.objects.get(user=user)
        self.assertNotEqual(profile.handle, 'taken')

    def test_home_and_auth_pages_have_basic_content(self):
        self.assertContains(self.client.get('/'), '7 күндік практикум')
        self.assertContains(self.client.get('/accounts/login/'), 'Кіру')
        self.assertContains(self.client.get('/accounts/signup/'), 'Тіркелу')
        user = get_user_model().objects.create_user(
            username='jane',
            password=self.password,
        )
        self.client.force_login(user)
        self.assertNotContains(self.client.get('/'), 'Hi,')


class StaffDashboardTests(TestCase):
    password = 'Q7!vR9#kM2@pL5x'

    def setUp(self):
        self.admin_user = get_user_model().objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password=self.password,
        )
        self.client.force_login(self.admin_user)

    def test_staff_dashboard_is_restricted_and_shows_admin_controls(self):
        regular_user = get_user_model().objects.create_user(
            username='member',
            password=self.password,
        )
        self.client.force_login(regular_user)
        response = self.client.get(reverse('staff_dashboard'))
        self.assertRedirects(response, '/admin/login/?next=/staff/')

        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('staff_dashboard'))
        self.assertContains(response, 'Admin dashboard')
        self.assertContains(response, 'Manage programs')
        self.assertContains(response, 'Open Django admin')

    def test_staff_can_create_edit_and_delete_programs(self):
        create_response = self.client.post(
            reverse('staff_program_create'),
            {
                'title': 'New program',
                'description': 'A short description.',
                'duration_days': 7,
            },
        )
        self.assertRedirects(create_response, reverse('staff_program_list'))
        program = Program.objects.get(title='New program')

        edit_response = self.client.post(
            reverse('staff_program_edit', args=[program.pk]),
            {
                'title': 'Updated program',
                'description': 'Updated details.',
                'duration_days': 7,
            },
        )
        self.assertRedirects(edit_response, reverse('staff_program_list'))
        program.refresh_from_db()
        self.assertEqual(program.title, 'Updated program')

        delete_url = reverse('staff_program_delete', args=[program.pk])
        self.assertContains(self.client.get(delete_url), 'Delete program?')
        delete_response = self.client.post(delete_url)
        self.assertRedirects(delete_response, reverse('staff_program_list'))
        self.assertFalse(Program.objects.filter(pk=program.pk).exists())

    def test_staff_can_review_join_requests_from_dashboard(self):
        program = Program.objects.create(title='Example program')
        member = get_user_model().objects.create_user(
            username='member',
            password=self.password,
        )
        join_request = ProgramJoinRequest.objects.create(user=member, program=program)

        response = self.client.post(
            reverse(
                'staff_review_join_request',
                args=[join_request.pk, 'approve'],
            )
        )

        self.assertRedirects(response, reverse('staff_dashboard'))
        join_request.refresh_from_db()
        self.assertEqual(join_request.status, ProgramJoinRequest.Status.APPROVED)
        self.assertIsNotNone(join_request.reviewed_at)
        self.assertEqual(
            join_request.ends_at - join_request.started_at,
            timedelta(days=program.duration_days),
        )


class ProgramAccessTests(TestCase):
    password = 'Q7!vR9#kM2@pL5x'

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='member',
            password=self.password,
        )
        self.client.force_login(self.user)

    def test_approved_user_can_open_and_leave_program(self):
        program = Program.objects.create(title='Seven-day program', duration_days=7)
        join_request = ProgramJoinRequest.objects.create(
            user=self.user,
            program=program,
            status=ProgramJoinRequest.Status.APPROVED,
            started_at=timezone.now(),
            ends_at=timezone.now() + timedelta(days=7),
        )

        response = self.client.get(reverse('open_program', args=[program.pk]))

        self.assertContains(response, 'Seven-day program')
        self.assertContains(response, 'Бағдарламадан шығу')

        response = self.client.post(reverse('leave_program', args=[program.pk]))

        self.assertRedirects(response, reverse('programs'))
        join_request.refresh_from_db()
        self.assertEqual(join_request.status, ProgramJoinRequest.Status.LEFT)
        self.assertIsNotNone(join_request.ended_at)
        self.assertEqual(
            self.client.get(reverse('open_program', args=[program.pk])).status_code,
            404,
        )

    def test_active_program_prevents_a_second_request_until_left(self):
        first_program = Program.objects.create(title='First program')
        second_program = Program.objects.create(title='Second program')
        ProgramJoinRequest.objects.create(
            user=self.user,
            program=first_program,
            status=ProgramJoinRequest.Status.APPROVED,
            started_at=timezone.now(),
            ends_at=timezone.now() + timedelta(days=7),
        )

        response = self.client.post(
            reverse('request_program_access', args=[second_program.pk]),
        )

        self.assertRedirects(response, reverse('programs'))
        self.assertFalse(
            ProgramJoinRequest.objects.filter(
                user=self.user,
                program=second_program,
            ).exists()
        )
        self.assertContains(
            self.client.get('/programs/'),
            'алдымен «First program» бағдарламасын аяқта немесе одан шық',
        )

        self.client.post(reverse('leave_program', args=[first_program.pk]))
        response = self.client.post(
            reverse('request_program_access', args=[second_program.pk]),
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            ProgramJoinRequest.objects.filter(
                user=self.user,
                program=second_program,
                status=ProgramJoinRequest.Status.PENDING,
            ).exists()
        )

    def test_expired_program_is_marked_complete(self):
        program = Program.objects.create(title='Finished program')
        ends_at = timezone.now() - timedelta(hours=1)
        join_request = ProgramJoinRequest.objects.create(
            user=self.user,
            program=program,
            status=ProgramJoinRequest.Status.APPROVED,
            started_at=ends_at - timedelta(days=7),
            ends_at=ends_at,
        )

        self.client.get('/programs/')

        join_request.refresh_from_db()
        self.assertEqual(join_request.status, ProgramJoinRequest.Status.COMPLETED)
        self.assertEqual(join_request.ended_at, ends_at)

    def test_staff_cannot_approve_two_active_programs_for_one_user(self):
        first_program = Program.objects.create(title='First program')
        second_program = Program.objects.create(title='Second program')
        first_request = ProgramJoinRequest.objects.create(
            user=self.user,
            program=first_program,
        )
        second_request = ProgramJoinRequest.objects.create(
            user=self.user,
            program=second_program,
        )
        staff_user = get_user_model().objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password=self.password,
        )
        self.client.force_login(staff_user)

        self.client.post(
            reverse('staff_review_join_request', args=[first_request.pk, 'approve']),
        )
        self.client.post(
            reverse('staff_review_join_request', args=[second_request.pk, 'approve']),
        )

        first_request.refresh_from_db()
        second_request.refresh_from_db()
        self.assertEqual(first_request.status, ProgramJoinRequest.Status.APPROVED)
        self.assertEqual(second_request.status, ProgramJoinRequest.Status.PENDING)

    def test_program_day_answers_are_saved_privately_and_completion_is_tracked(self):
        program = Program.objects.create(title='Өзгеріске қадам')
        join_request = ProgramJoinRequest.objects.create(
            user=self.user,
            program=program,
            status=ProgramJoinRequest.Status.APPROVED,
            started_at=timezone.now(),
            ends_at=timezone.now() + timedelta(days=7),
        )
        day_url = reverse('program_day', args=[program.pk, 1])

        response = self.client.get(day_url)

        self.assertContains(response, 'Мен үшін маңызды нәрселер')
        self.assertContains(response, 'Жауаптарың осы аккаунтта жеке сақталады')
        response = self.client.post(
            day_url,
            {
                'three_words': 'Байқағыш, сабырлы, табанды',
                'action': 'save',
            },
        )
        self.assertRedirects(response, day_url)

        progress = join_request.day_progress.get(day_number=1)
        self.assertEqual(progress.answers['three_words'], 'Байқағыш, сабырлы, табанды')
        self.assertIsNone(progress.completed_at)

        response = self.client.post(
            day_url,
            {
                'three_words': 'Байқағыш, сабырлы, табанды',
                'action': 'complete',
            },
        )
        self.assertRedirects(response, day_url)
        progress.refresh_from_db()
        self.assertIsNotNone(progress.completed_at)
        self.assertContains(self.client.get(reverse('open_program', args=[program.pk])), '1 / 7 күн')

    def test_program_days_unlock_in_order_after_completion(self):
        program = Program.objects.create(title='Өзгеріске қадам')
        join_request = ProgramJoinRequest.objects.create(
            user=self.user,
            program=program,
            status=ProgramJoinRequest.Status.APPROVED,
            started_at=timezone.now(),
            ends_at=timezone.now() + timedelta(days=7),
        )
        overview_url = reverse('open_program', args=[program.pk])
        day_titles = [
            'Өзіммен кездесу',
            'Өз құндылығыңды сезін',
            'Ішкі шектеулерді зерттеу',
            'Армандар мен тілектер',
            'Ішкі әлеуетіңді аш',
            'Әйелдік болмыс және өзіңді көрсету',
            'Жаңа мен. Жаңа өмірге қадам',
        ]

        overview = self.client.get(overview_url)
        self.assertEqual(
            [day['unlocked'] for day in overview.context['days']],
            [True, False, False, False, False, False, False],
        )
        self.assertContains(overview, 'Алдыңғы күнді аяқтаған соң ашылады')

        day_seven_url = reverse('program_day', args=[program.pk, 7])
        self.assertRedirects(self.client.get(day_seven_url), overview_url)
        self.assertFalse(join_request.day_progress.filter(day_number=7).exists())

        for day_number, title in enumerate(day_titles, start=1):
            with self.subTest(day=day_number):
                day_url = reverse('program_day', args=[program.pk, day_number])
                response = self.client.get(day_url)
                self.assertContains(response, title)
                if day_number < len(day_titles):
                    next_url = reverse(
                        'program_day',
                        args=[program.pk, day_number + 1],
                    )
                    self.assertRedirects(self.client.get(next_url), overview_url)

                    response = self.client.post(day_url, {'action': 'complete'})
                    self.assertRedirects(response, day_url)
                    overview = self.client.get(overview_url)
                    self.assertEqual(
                        [day['unlocked'] for day in overview.context['days']],
                        [True] * (day_number + 1) + [False] * (len(day_titles) - day_number - 1),
                    )

    def test_completed_program_offers_pdf_export_for_any_program(self):
        program = Program.objects.create(title='Another program')
        join_request = ProgramJoinRequest.objects.create(
            user=self.user,
            program=program,
            status=ProgramJoinRequest.Status.APPROVED,
            started_at=timezone.now(),
            ends_at=timezone.now() + timedelta(days=7),
        )
        overview_url = reverse('open_program', args=[program.pk])

        response = self.client.get(overview_url)
        self.assertFalse(response.context['all_days_completed'])
        self.assertNotContains(response, 'Аяқталған дәптерді PDF ретінде сақтау')

        for day_number in range(1, 7):
            ProgramDayProgress.objects.create(
                join_request=join_request,
                day_number=day_number,
                completed_at=timezone.now(),
            )

        response = self.client.get(overview_url)
        self.assertFalse(response.context['all_days_completed'])
        self.assertNotContains(response, 'Аяқталған дәптерді PDF ретінде сақтау')

        ProgramDayProgress.objects.create(
            join_request=join_request,
            day_number=7,
            completed_at=timezone.now(),
        )
        response = self.client.get(overview_url)
        self.assertTrue(response.context['all_days_completed'])
        self.assertContains(response, 'Аяқталған дәптерді PDF ретінде сақтау')

        workbook_path = reverse('program_workbook', args=[program.pk])
        self.assertContains(
            response,
            f'href="{workbook_path}?print=1"',
        )
        workbook_url = f'{workbook_path}?print=1'
        workbook_response = self.client.get(workbook_url)
        self.assertTrue(workbook_response.context['print_on_load'])
        self.assertContains(workbook_response, 'data-print-on-load')
        self.assertEqual(len(workbook_response.context['pages']), 24)

    def test_a4_workbook_has_all_24_pages_and_saves_numbered_answers(self):
        program = Program.objects.create(title='Өзгеріске қадам')
        join_request = ProgramJoinRequest.objects.create(
            user=self.user,
            program=program,
            status=ProgramJoinRequest.Status.APPROVED,
            started_at=timezone.now(),
            ends_at=timezone.now() + timedelta(days=7),
        )
        workbook_url = reverse('program_workbook', args=[program.pk])

        response = self.client.get(workbook_url)

        self.assertEqual(len(response.context['pages']), 24)
        self.assertFalse(response.context['print_on_load'])
        self.assertEqual(response.context['forms_by_day'][2].fields['good_quality_30'].max_length, 8000)
        self.assertIn('wish_10', response.context['forms_by_day'][4].fields)
        self.assertIn('strength_20', response.context['forms_by_day'][5].fields)
        self.assertContains(response, '30 жақсы қасиетім')
        self.assertContains(response, 'Менің күшті жақтарым')
        self.assertContains(response, 'Кейбір жаттығу жайсыздық тудырса')
        self.assertContains(response, 'Мен өзіңе мейіріммен қарауды үйреніп келемін.')
        self.assertContains(response, 'Бүгінгі сөйлемім: «Мен өзіме ______________________ рұқсат беремін».')
        self.assertContains(response, 'Ішкі талпынысынды аш')
        self.assertContains(response, '30 КҮНДІК ЖОСПАР')
        self.assertContains(response, 'A4')
        response = self.client.post(
            workbook_url,
            {
                'action': 'save',
                'day1-participant_name': 'Айгерім',
                'day2-good_quality_30': 'Табанды',
                'day4-wish_10': 'Саяхаттау',
                'day5-strength_20': 'Жақсы тыңдаймын',
                'day7-crossword_1_1': 'Ө',
                'day7-promise_signature': 'А.',
            },
        )

        self.assertRedirects(response, workbook_url)
        self.assertEqual(
            join_request.day_progress.get(day_number=1).answers['participant_name'],
            'Айгерім',
        )
        self.assertEqual(
            join_request.day_progress.get(day_number=2).answers['good_quality_30'],
            'Табанды',
        )
        self.assertEqual(
            join_request.day_progress.get(day_number=4).answers['wish_10'],
            'Саяхаттау',
        )
        self.assertEqual(
            join_request.day_progress.get(day_number=5).answers['strength_20'],
            'Жақсы тыңдаймын',
        )
        self.assertEqual(
            join_request.day_progress.get(day_number=7).answers['crossword_1_1'],
            'Ө',
        )
        self.assertEqual(
            join_request.day_progress.get(day_number=7).answers['promise_signature'],
            'А.',
        )

    def test_program_day_is_not_available_without_approved_access(self):
        program = Program.objects.create(title='Өзгеріске қадам')

        response = self.client.get(reverse('program_day', args=[program.pk, 1]))

        self.assertEqual(response.status_code, 404)

    def test_program_day_number_outside_seven_day_program_is_not_found(self):
        program = Program.objects.create(title='Өзгеріске қадам')
        ProgramJoinRequest.objects.create(
            user=self.user,
            program=program,
            status=ProgramJoinRequest.Status.APPROVED,
            started_at=timezone.now(),
            ends_at=timezone.now() + timedelta(days=7),
        )

        response = self.client.get(reverse('program_day', args=[program.pk, 8]))

        self.assertEqual(response.status_code, 404)
