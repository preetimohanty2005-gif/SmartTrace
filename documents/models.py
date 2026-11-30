
from django.db import models


class Requirement(models.Model):

    requirement_id = models.CharField(max_length=50)
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.requirement_id


class TestCase(models.Model):

    requirements = models.ManyToManyField(
        Requirement,
        related_name="test_cases",
        blank=True
    )

    test_case_id = models.CharField(max_length=50)
    description = models.TextField()
    expected_result = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.test_case_id


class Project(models.Model):

    project_name = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.project_name


class UploadedDocument(models.Model):

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='documents',
        null=True,
        blank=True
    )

    DOCUMENT_TYPES = [
        ('REQUIREMENT', 'Requirements PDF'),
        ('TEST_CASE', 'Test Cases PDF'),
    ]

    file = models.FileField(upload_to='documents/')

    document_type = models.CharField(
        max_length=20,
        choices=DOCUMENT_TYPES
    )

    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.document_type
