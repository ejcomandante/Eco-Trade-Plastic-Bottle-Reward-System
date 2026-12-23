from django.urls import path
from . import views

urlpatterns = [
    path("api/health/", views.kiosk_health, name="kiosk_health"),
    path("api/config/", views.kiosk_configuration, name="kiosk_configuration"),
    path("api/config/", views.kiosk_configuration, name="kiosk_configuration"),
    path("api/config/", views.kiosk_configuration, name="kiosk_configuration"),
    path("api/session/complete/", views.finalize_deposit_session, name="finalize_session"),
    path("api/receipts/validate/", views.validate_receipts, name="validate_receipts"),
    path("api/rewards/redeem/", views.redeem_reward, name="redeem_reward"),
    path("dashboard/", views.admin_dashboard, name="admin_dashboard"),
    path("dashboard/export-csv/", views.export_transactions_csv, name="export_csv"),
]
