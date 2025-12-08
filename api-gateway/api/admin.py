from django.contrib import admin
from .models import User, Studio, Equipment, Booking

admin.site.register(User)
admin.site.register(Studio)
admin.site.register(Equipment)
admin.site.register(Booking)