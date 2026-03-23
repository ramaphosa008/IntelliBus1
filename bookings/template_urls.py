from django.urls import path
from . import template_views as v

app_name = 'passenger'

urlpatterns = [
    path('',                        v.home,            name='home'),
    path('search/',                 v.search_trips,    name='search'),
    path('book/<int:trip_id>/',     v.book_trip,       name='book'),
    path('confirm/<int:booking_id>/',v.confirm_booking,name='confirm'),
    path('bookings/',               v.my_bookings,     name='bookings'),
    path('track/<int:trip_id>/',    v.track_trip,      name='track'),
    path('refund/<int:booking_id>/',v.request_refund,  name='refund'),
    path('chatbot/',                v.chatbot,         name='chatbot'),
]
