
from django.urls import path
from . import views

urlpatterns = [
    path(
        "upload/",
        views.upload_documents,
        name="upload_documents"
    ),

    # Displays the two analysis choices
    path(
        "analyze/<int:project_id>/",
        views.analyze_project,
        name="analyze_project"
    ),

    # Automatic similarity-based analysis
    path(
        "analyze/<int:project_id>/logic/",
        views.logic_based_analysis,
        name="logic_based_analysis"
    ),

    # Manual user-based analysis
    path(
        "analyze/<int:project_id>/user/",
        views.user_based_analysis,
        name="user_based_analysis"
    ),

    path(
        "view-document/<int:document_id>/",
        views.view_document,
        name="view_document"
    ),

    path(
        "update-document/<int:document_id>/",
        views.update_document,
        name="update_document"
    ),

    path(
        "delete-document/<int:document_id>/",
        views.delete_document,
        name="delete_document"
    ),

    path(
        "delete-project/<int:project_id>/",
        views.delete_project,
        name="delete_project"
    ),
]
