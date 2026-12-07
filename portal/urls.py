from django.urls import path

from . import views

app_name = "portal"

urlpatterns = [
    path("eligibility/", views.eligibility_checker, name="eligibility"),
    path("faq/", views.faq_list, name="faq"),
    path("manage/", views.manage_home, name="manage_home"),
    path("manage/schools/", views.manage_schools, name="manage_schools"),
    path("manage/schools/new/", views.manage_school_form, name="manage_school_create"),
    path("manage/schools/<int:pk>/edit/", views.manage_school_form, name="manage_school_edit"),
    path("manage/terms/", views.manage_terms, name="manage_terms"),
    path("manage/terms/new/", views.manage_term_form, name="manage_term_create"),
    path("manage/terms/<int:pk>/edit/", views.manage_term_form, name="manage_term_edit"),
    path("manage/rules/", views.manage_rules, name="manage_rules"),
    path("manage/rules/new/", views.manage_rule_form, name="manage_rule_create"),
    path("manage/rules/<int:pk>/edit/", views.manage_rule_form, name="manage_rule_edit"),
    path("manage/rules/<int:pk>/toggle/", views.manage_rule_toggle, name="manage_rule_toggle"),
    path("manage/faqs/", views.manage_faqs, name="manage_faqs"),
    path("manage/faqs/new/", views.manage_faq_form, name="manage_faq_create"),
    path("manage/faqs/<int:pk>/edit/", views.manage_faq_form, name="manage_faq_edit"),
    path("manage/faqs/<int:pk>/toggle/", views.manage_faq_toggle, name="manage_faq_toggle"),
    path("manage/users/", views.manage_users, name="manage_users"),
    path("manage/users/<int:pk>/update/", views.manage_user_update, name="manage_user_update"),
]
