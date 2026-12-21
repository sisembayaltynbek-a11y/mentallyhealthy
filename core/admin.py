from django.contrib import admin, messages

from .models import Program, ProgramJoinRequest
from .services import approve_join_request, reject_join_request


@admin.register(Program)
class ProgramAdmin(admin.ModelAdmin):
    list_display = ('title', 'duration_days', 'updated_at')
    search_fields = ('title',)


@admin.register(ProgramJoinRequest)
class ProgramJoinRequestAdmin(admin.ModelAdmin):
    list_display = (
        'user',
        'program',
        'status',
        'requested_at',
        'reviewed_at',
        'ends_at',
    )
    list_filter = ('status', 'requested_at')
    search_fields = ('user__username', 'user__email', 'program__title')
    readonly_fields = (
        'status',
        'requested_at',
        'reviewed_at',
        'started_at',
        'ends_at',
        'ended_at',
    )
    actions = ('approve_join_requests', 'reject_join_requests')

    @admin.action(description='Approve selected join requests')
    def approve_join_requests(self, request, queryset):
        approved = 0
        blocked = 0
        for join_request in queryset.select_related('user', 'program'):
            if approve_join_request(join_request):
                approved += 1
            else:
                blocked += 1

        if approved:
            self.message_user(request, f'{approved} request(s) approved.')
        if blocked:
            self.message_user(
                request,
                f'{blocked} request(s) not approved because the user already has an active program.',
                level=messages.WARNING,
            )

    @admin.action(description='Reject selected join requests')
    def reject_join_requests(self, request, queryset):
        for join_request in queryset:
            reject_join_request(join_request)
        self.message_user(request, 'Selected requests rejected.')
