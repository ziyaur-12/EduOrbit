from accounts.access import role


def menu(request):
    if not request.user.is_authenticated or not request.resolver_match:
        return {}
    current = request.resolver_match.url_name
    kind = role(request.user)
    label = {'principal': 'Admin', 'parent': 'Parent', 'student': 'Student',
             'teacher': 'Teacher'}.get(kind, 'User')
    context = {'portal_role': label, 'family_view': kind in ('parent', 'student')}
    if not request.user.is_superuser and getattr(getattr(request.user, 'profile', None), 'must_change_password', False):
        return context
    if context['family_view']:
        items = [('My dashboard', 'home', current == 'home'),
                 ('Attendance', 'attendance', current == 'attendance'),
                 ('Reports', 'reports', current == 'reports'),
                 ('Settings', 'settings', current in ('settings', 'password'))]
        return dict(context, navigation=items)
    items = [('Dashboard', 'home', current == 'home')]
    for app, model in [('students', 'student'), ('teachers', 'teacher'),
                       ('courses', 'course'), ('attendance', 'attendance')]:
        if request.user.has_perm(f'{app}.view_{model}'):
            route = 'student_list' if app == 'students' else app
            active = request.resolver_match.func.__module__.startswith(app + '.') or request.path.startswith(f'/{app}/')
            items.append((app.title(), route, active and current != 'home'))
    if request.user.has_perm('attendance.view_attendance'):
        items.append(('Reports', 'reports', current == 'reports'))
    if request.user.has_perm('teachers.add_teacher'):
        items.append(('Accounts', 'directory', current in ('directory', 'links', 'provision', 'activity', 'admin_reset', 'admin_email')))
    items.append(('Settings', 'settings', current in ('settings', 'password')))
    return dict(context, navigation=items)
