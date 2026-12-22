from rest_framework import serializers
from .models import Event, Reservation
from django.db import transaction

class EventSerializer(serializers.ModelSerializer):

    reservations_count = serializers.SerializerMethodField()
    class Meta:
        model = Event
        fields = ['id',
                   'title',
                   'venue',
                   'date',
                    'status', 
                    'total_seats', 
                    'available_seats', 
                    'created_at',
                    'reservations_count'
                    ]

    def get_reservations_count(self,obj):
        return obj.reservations.filter(status='confirmed').count()

    def validate(self, data):
        available = data.get(
            'available_seats',
            getattr(self.instance,'available_seats',0)
        )
        total = data.get(
            'total_seats',
            getattr(self.instance, 'total_seats', 0)
        )
        if available > total:
            raise serializers.ValidationError(
                'available seats cannot be more than total seats'
            )
        return data



class ReservationSerializer(serializers.ModelSerializer):

    class Meta:
        model = Reservation
        fields = [
            'id',
            'event',
            'attendee_name',
            'attendee_email',
            'seats_reserved',
            'status',
            'created_at'
        ]
        read_only_fields = ['status', 'created_at']

    def validate_seats_reserved(self,value):
        if value < 1:
            raise serializers.ValidationError(
                'seats value must be greater than zero'
            )
        return value
    
    def validate(self,data):
        event = data.get('event', 
                         getattr(self.instance, 'event', None))
        seats_reserved = data.get('seats_reserved',
                                getattr(self.instance,'seats_reserved',0))
        if event.status not in ('upcoming','ongoing'):
            raise serializers.ValidationError(
                f'Cannot reserve seats for an event with status {event.status}'
            )
        if seats_reserved > event.available_seats:
            raise serializers.ValidationError(
                f'Only {event.available_seats} seat(s) are available'
            )
        return data

    def create(self, validated_data):
        seats_requested = validated_data['seats_reserved']

        with transaction.atomic():
            # Lock this specific Event row in the database until the block finishes
            event = Event.objects.select_for_update().get(pk=validated_data['event'].pk)

            # Re-verify status and seats against the fresh, locked row
            if event.status in ('completed', 'cancelled'):
                raise serializers.ValidationError("Cannot book a completed or cancelled event.")

            if seats_requested > event.available_seats:
                raise serializers.ValidationError(
                    f"Only {event.available_seats} seat(s) available."
                )

            # Safely deduct seats and create the reservation inside the same transaction
            event.available_seats -= seats_requested
            event.save(update_fields=['available_seats'])

            return Reservation.objects.create(**validated_data)