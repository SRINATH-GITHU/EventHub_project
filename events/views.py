from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from django.db import transaction

from .models import Event, Reservation
from .serializer import EventSerializer, ReservationSerializer

class EventViewSet(viewsets.ModelViewSet):
    serializer_class = EventSerializer

    def get_queryset(self):
        queryset = Event.objects.all()

        status_params = self.request.query_params.get('status')
        venue_params = self.request.query_params.get('venue')

        if status_params:
            queryset = queryset.filter(status=status_params)
        if venue_params:
            queryset = queryset.filter(venue__icontains= venue_params)

        return queryset


class ReservationViewSet(viewsets.ModelViewSet):
    serializer_class = ReservationSerializer

    def get_queryset(self):
        queryset = Reservation.objects.all()
        event_id = self.request.query_params.get('event_id')

        if event_id:
            queryset = queryset.filter(event_id=event_id)

        return queryset


    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        with transaction.atomic():
            # Lock the reservation row first so two concurrent cancels cannot both pass
            reservation = Reservation.objects.select_for_update().get(pk=pk)

            if reservation.status == 'cancelled':
                return Response(
                    {'error': 'Already cancelled.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Lock the parent event row before incrementing seats
            event = Event.objects.select_for_update().get(pk=reservation.event_id)
            event.available_seats += reservation.seats_reserved
            event.save(update_fields=['available_seats'])

            reservation.status = 'cancelled'
            reservation.save(update_fields=['status'])

        return Response(self.get_serializer(reservation).data)