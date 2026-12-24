from django.urls import path

from . import views

urlpatterns = [
    path("", views.overview, name="dashboard"),
    path("forms/", views.forms, name="dashboard_forms"),
    path("forms/<int:pk>/", views.form_detail, name="dashboard_form"),
    path("orders/", views.orders, name="dashboard_orders"),
    path("orders/<uuid:order_id>/", views.order_detail, name="dashboard_order"),
]
