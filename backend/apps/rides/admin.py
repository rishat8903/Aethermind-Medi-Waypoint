from django.contrib import admin
from .models import RideBooking, RideDriver


@admin.register(RideDriver)
class RideDriverAdmin(admin.ModelAdmin):
    list_display = ("name", "vehicle_type", "vehicle_plate", "area", "verified", "active", "rating_avg", "trips_completed")
    list_filter = ("vehicle_type", "verified", "active", "wheelchair_accessible", "oxygen_equipped")
    search_fields = ("name", "name_bn", "vehicle_plate", "phone")


@admin.register(RideBooking)
class RideBookingAdmin(admin.ModelAdmin):
    list_display = ("public_id", "patient", "destination_facility", "vehicle_type", "state", "scheduled_pickup_at", "estimated_fare_bdt")
    list_filter = ("state", "vehicle_type", "round_trip")
    search_fields = ("pickup_address", "pickup_phone", "pickup_pin")
