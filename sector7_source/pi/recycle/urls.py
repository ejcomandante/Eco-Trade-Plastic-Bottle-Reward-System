from django.urls import path
from . import views

urlpatterns = [
    path("", views.kiosk),
    path("api/deposit/", views.api_deposit),                 # ESP32: bottle accepted / rejected
    path("api/session/", views.api_session),                 # touchscreen: live points
    path("api/session/finish/", views.api_finish),           # close wallet, print QR
    path("receipt/<str:code>.svg", views.receipt_qr),        # on-screen QR
    path("api/scan/", views.api_scan),                       # QR scan -> balance
    path("api/spin/", views.api_spin),                       # spend points, dispense supply
    path("api/spin/<int:spin_id>/", views.api_spin_status),  # did the servo drop it?
]
