from django.urls import path
from . import views

app_name = "user"  # ✅ Important for namespacing

urlpatterns = [
    path('',views.home, name='home'),
    path('check/', views.check_adsense, name='api_check'),
    path('r/<str:domain>/', views.share_result, name='share_result'),
    path('about/', views.about, name='about'),
    path("contact/", views.contact, name="contact"),
    path("about/contact/", views.contact, name="contact"),
]