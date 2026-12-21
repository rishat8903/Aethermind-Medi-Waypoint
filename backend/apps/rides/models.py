"""Medi-Ride data models: verified local drivers and medical ride bookings.

Privacy invariant (INV-6): RideBooking stores ONLY logistics/mobility fields (pickup area,
address, phone, mobility assistance flags, and non-clinical pickup instructions). Clinical PHI
such as symptoms, triage summaries, diagnoses, or lab reports is NEVER stored on or exposed
through ride transport models.
"""
from decimal import Decimal
from django.db import models
from apps.common.models import TimeStamped


VEHICLE_TYPE_CHOICES = [
    ("cng", "CNG Auto-Rickshaw"),
    ("car", "Medical AC Car"),
    ("microbus", "Family Microbus"),
    ("ambulance", "Non-Emergency Ambulance"),
]


class RideDriver(TimeStamped):
    """Verified local medical transport partner available across Bangladesh areas."""

    name = models.CharField(max_length=120)
    name_bn = models.CharField(max_length=120, blank=True, default="")
    phone = models.CharField(max_length=32)
    vehicle_type = models.CharField(max_length=20, choices=VEHICLE_TYPE_CHOICES, db_index=True)
    vehicle_model = models.CharField(max_length=120)
    vehicle_plate = models.CharField(max_length=48, unique=True)
    area = models.ForeignKey(
        "directory.Area",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="ride_drivers",
    )
    wheelchair_accessible = models.BooleanField(default=False)
    oxygen_equipped = models.BooleanField(default=False)
    verified = models.BooleanField(default=True, db_index=True)
    active = models.BooleanField(default=True, db_index=True)
    rating_avg = models.DecimalField(max_digits=3, decimal_places=2, default=Decimal("4.80"))
    trips_completed = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-rating_avg", "name"]

    def __str__(self):
        return f"{self.name} ({self.get_vehicle_type_display()} · {self.vehicle_plate})"


class RideBooking(TimeStamped):
    """Scheduled medical ride from patient pickup point to a Medi-Waypoint facility."""

    STATE_CHOICES = [
        ("SCHEDULED", "Scheduled"),
        ("DRIVER_ASSIGNED", "Driver Assigned"),
        ("DRIVER_EN_ROUTE", "Driver En Route"),
        ("ARRIVED_AT_PICKUP", "Arrived at Pickup"),
        ("IN_TRANSIT", "In Transit"),
        ("COMPLETED", "Completed"),
        ("CANCELLED", "Cancelled"),
    ]

    ACTIVE_STATES = (
        "SCHEDULED",
        "DRIVER_ASSIGNED",
        "DRIVER_EN_ROUTE",
        "ARRIVED_AT_PICKUP",
        "IN_TRANSIT",
    )

    patient = models.ForeignKey(
        "identity.Patient",
        on_delete=models.CASCADE,
        related_name="rides",
    )
    appointment = models.ForeignKey(
        "scheduling.Appointment",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="rides",
    )
    destination_facility = models.ForeignKey(
        "organizations.Facility",
        on_delete=models.PROTECT,
        related_name="incoming_rides",
    )
    pickup_area = models.ForeignKey(
        "directory.Area",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pickup_rides",
    )
    pickup_address = models.TextField()
    pickup_phone = models.CharField(max_length=32, blank=True, default="")
    scheduled_pickup_at = models.DateTimeField(db_index=True)
    vehicle_type = models.CharField(max_length=20, choices=VEHICLE_TYPE_CHOICES, default="cng")
    round_trip = models.BooleanField(default=False)
    needs_wheelchair = models.BooleanField(default=False)
    needs_oxygen = models.BooleanField(default=False)
    attendant_count = models.PositiveSmallIntegerField(default=1)
    notes = models.CharField(max_length=300, blank=True, default="")

    driver = models.ForeignKey(
        RideDriver,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="bookings",
    )
    pickup_pin = models.CharField(max_length=6)
    estimated_distance_km = models.DecimalField(max_digits=6, decimal_places=1, default=Decimal("5.0"))
    estimated_duration_min = models.PositiveSmallIntegerField(default=25)
    estimated_fare_bdt = models.PositiveIntegerField(default=150)
    proximity_tier = models.PositiveSmallIntegerField(default=0)

    state = models.CharField(max_length=24, choices=STATE_CHOICES, default="SCHEDULED", db_index=True)
    cancel_reason = models.CharField(max_length=300, blank=True, default="")
    driver_rating = models.PositiveSmallIntegerField(null=True, blank=True)
    driver_feedback = models.TextField(blank=True, default="")
    rated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-scheduled_pickup_at", "-created_at"]
        indexes = [
            models.Index(fields=["patient", "state"]),
            models.Index(fields=["destination_facility", "state"]),
        ]

    def __str__(self):
        return f"Ride {self.public_id} ({self.state}) -> {self.destination_facility_id}"
