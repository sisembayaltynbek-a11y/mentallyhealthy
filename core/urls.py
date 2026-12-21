from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('programs/', views.programs, name='programs'),
    path('breathing/', views.breathing_practice, name='breathing_practice'),
    path(
        'programs/<int:program_id>/request-access/',
        views.request_program_access,
        name='request_program_access',
    ),
    path(
        'programs/<int:program_id>/leave/',
        views.leave_program,
        name='leave_program',
    ),
    path(
        'programs/<int:program_id>/workbook/',
        views.program_workbook,
        name='program_workbook',
    ),
    path(
        'programs/<int:program_id>/day/<int:day_number>/',
        views.program_day,
        name='program_day',
    ),
    path('programs/<int:program_id>/', views.open_program, name='open_program'),
    path('staff/', views.staff_dashboard, name='staff_dashboard'),
    path('staff/programs/', views.staff_program_list, name='staff_program_list'),
    path('staff/programs/new/', views.staff_program_create, name='staff_program_create'),
    path(
        'staff/programs/<int:program_id>/edit/',
        views.staff_program_edit,
        name='staff_program_edit',
    ),
    path(
        'staff/programs/<int:program_id>/delete/',
        views.staff_program_delete,
        name='staff_program_delete',
    ),
    path(
        'staff/requests/<int:request_id>/<str:decision>/',
        views.staff_review_join_request,
        name='staff_review_join_request',
    ),
    path('profile/', views.profile, name='profile'),
    path('accounts/signup/', views.sign_up, name='signup'),
    path(
        'accounts/login/',
        auth_views.LoginView.as_view(template_name='registration/login.html'),
        name='login',
    ),
    path('accounts/logout/', auth_views.LogoutView.as_view(), name='logout'),
]
