from django.core.management.base import BaseCommand
from django.core.management import call_command
from api.models import User, Studio, Equipment, Booking


class Command(BaseCommand):
    help = 'Load seed data if database is empty'

    def handle(self, *args, **options):
        # Check if database already has data
        if User.objects.exists():
            self.stdout.write(
                self.style.SUCCESS('Database already contains data. Skipping seed.')
            )
            return

        self.stdout.write('Loading seed data...')
        
        try:
            call_command('loaddata', 'seed_data.json')
            self.stdout.write(
                self.style.SUCCESS('Successfully loaded seed data!')
            )
            self.stdout.write(
                self.style.WARNING(
                    '\nNote: Seed users have placeholder keycloak_ids and cannot log in.'
                )
            )
            self.stdout.write(
                self.style.WARNING(
                    'Register real users through /auth/register to test authentication.'
                )
            )
            
            # Print summary
            self.stdout.write(f'\nCreated:')
            self.stdout.write(f'  - {User.objects.count()} users')
            self.stdout.write(f'  - {Studio.objects.count()} studios')
            self.stdout.write(f'  - {Equipment.objects.count()} equipment items')
            self.stdout.write(f'  - {Booking.objects.count()} bookings')
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error loading seed data: {str(e)}')
            )