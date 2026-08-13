from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from accountability.models import OfficerProfile


class Command(BaseCommand):
    help = "Sets an existing user's role (OFFICER, SUPERVISOR, ADMIN) and optional badge number."

    def add_arguments(self, parser):
        parser.add_argument("username", type=str)
        parser.add_argument("role", type=str, choices=["OFFICER", "SUPERVISOR", "ADMIN"])
        parser.add_argument("--badge", type=str, default="")

    def handle(self, *args, **options):
        try:
            user = User.objects.get(username=options["username"])
        except User.DoesNotExist:
            raise CommandError(f"No user named '{options['username']}'")

        profile, _ = OfficerProfile.objects.get_or_create(user=user)
        profile.role = options["role"]
        if options["badge"]:
            profile.badge_number = options["badge"]
        profile.save()

        self.stdout.write(self.style.SUCCESS(
            f"{user.username} is now {options['role']}" +
            (f" (badge {options['badge']})" if options["badge"] else "")
        ))
