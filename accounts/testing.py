def verified_login(client, user):
    """Set up an already verified session for tests unrelated to sign-in."""
    client.force_login(user)
    session = client.session
    session['verified_admin'] = user.pk
    session.save()
