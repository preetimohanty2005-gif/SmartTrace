
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_POST
from django.http import FileResponse
from django.conf import settings

import os

from .models import Project, UploadedDocument

from .parser import (
    extract_requirements,
    extract_test_cases_from_pdf
)

from .similarity import calculate_similarity

from .ai_generator import (
    suggest_requirement_mapping,
    propose_new_requirement,
    generate_test_cases,
)

from .report_generator import generate_analysis_report


# --------------------------------------------------
# 1. UPLOAD REQUIREMENTS AND TEST CASES PDFs
# --------------------------------------------------

def upload_documents(request):

    if request.method == "POST":

        project_name = request.POST.get("project_name")
        requirement_file = request.FILES.get("requirement_file")
        testcase_file = request.FILES.get("testcase_file")

        if (
            project_name
            and requirement_file
            and testcase_file
            and requirement_file.name.lower().endswith(".pdf")
            and testcase_file.name.lower().endswith(".pdf")
        ):

            project = Project.objects.create(
                project_name=project_name
            )

            UploadedDocument.objects.create(
                project=project,
                file=requirement_file,
                document_type="REQUIREMENT"
            )

            UploadedDocument.objects.create(
                project=project,
                file=testcase_file,
                document_type="TEST_CASE"
            )

            return redirect("upload_documents")

    projects = Project.objects.all().order_by("-created_at")

    return render(
        request,
        "documents/upload.html",
        {
            "projects": projects
        }
    )


# --------------------------------------------------
# 2. READ PDFs AND PREPARE ANALYSIS
# --------------------------------------------------

def prepare_analysis(project, include_ai=False):

    requirement_doc = project.documents.filter(
        document_type="REQUIREMENT"
    ).first()

    testcase_doc = project.documents.filter(
        document_type="TEST_CASE"
    ).first()

    if not requirement_doc or not testcase_doc:

        raise ValueError(
            "Both Requirements PDF and Test Cases PDF must be available."
        )

    # Extract requirements directly from the PDF path.
    requirements = extract_requirements(
        requirement_doc.file.path
    )

    # Extract test cases directly from the PDF path.
    test_cases = extract_test_cases_from_pdf(
        testcase_doc.file.path
    )

    # Create requirement lookup.
    requirement_lookup = {
        str(req["requirement_id"]).strip().upper(): req
        for req in requirements
    }

    validation_results = []

    for index, test_case in enumerate(test_cases):

        linked_requirement_id = str(
            test_case.get("linked_requirement") or ""
        ).strip().upper()

        linked_req = requirement_lookup.get(
            linked_requirement_id
        )

        similarity = 0
        decision = "REJECTED"

        requirement_description = "Requirement not found"
        ai_suggestion = None

        # Collect complete test-case information.
        test_text = " ".join([
            test_case.get("title", ""),
            test_case.get("objective", ""),
            test_case.get("preconditions", ""),
            test_case.get("test_steps", ""),
            test_case.get("expected_result", "")
        ])

        # CASE 1: Original requirement exists.

        if linked_req:

            similarity = calculate_similarity(
                linked_req["description"],
                test_text
            )

            decision = (
                "ACCEPTED" if similarity > 50
                else "REJECTED"
            )

            requirement_description = (
                linked_req["description"]
            )

        # CASE 2: Requirement ID is missing or invalid.

        else:

            if include_ai:

                try:

                    suggestion = suggest_requirement_mapping(
                        test_case,
                        requirements
                    )

                    if suggestion:

                        suggested_id = str(
                            suggestion.get("requirement_id", "")
                        ).strip().upper()

                        suggested_requirement = (
                            requirement_lookup.get(suggested_id)
                        )

                        if suggested_requirement:

                            ai_suggestion = {

                                "type": "EXISTING REQUIREMENT SUGGESTION",

                                "requirement_id": suggested_id,

                                "description": (
                                    suggested_requirement["description"]
                                ),

                                "reason": suggestion.get(
                                    "reason", ""
                                ),

                                "source": "Existing Requirements PDF"
                            }

                            requirement_description = (
                                suggested_requirement["description"]
                            )

                    # If no existing requirement is suitable,
                    # propose a new requirement.

                    if not ai_suggestion:

                        proposed = propose_new_requirement(
                            test_case,
                            requirements
                        )

                        ai_suggestion = {

                            "type": "AI-PROPOSED NEW REQUIREMENT",

                            "description": proposed.get(
                                "proposed_description", ""
                            ),

                            "reason": proposed.get(
                                "reason", ""
                            ),

                            "status": (
                                "AI-GENERATED - NOT PRESENT IN "
                                "REQUIREMENTS PDF"
                            ),

                            "source": "AI-generated proposal"
                        }

                        requirement_description = (
                            "AI-proposed requirement - "
                            "not present in original PDF"
                        )

                except Exception:

                    ai_suggestion = {

                        "type": "AI SUGGESTION UNAVAILABLE",

                        "description": (
                            "AI could not generate a suggestion. "
                            "Please review this test case manually."
                        ),

                        "reason": (
                            "AI service unavailable or response error."
                        ),

                        "source": "Unavailable"
                    }

                    requirement_description = (
                        "Manual review required"
                    )

        # Save validation result.

        validation_results.append({

            "index": index,

            "test_case_id": test_case["test_case_id"],

            "title": test_case.get("title", ""),

            "test_type": test_case.get("test_type", ""),

            "original_requirement_id": (
                linked_requirement_id or "Not Provided"
            ),

            "requirement_id": (
                linked_requirement_id or "Not Provided"
            ),

            "requirement_description": requirement_description,

            "description": test_case.get("description", ""),

            "objective": test_case.get("objective", ""),

            "preconditions": test_case.get("preconditions", ""),

            "test_steps": test_case.get("test_steps", ""),

            "expected_result": test_case.get("expected_result", ""),

            "similarity": similarity,

            "decision": decision,

            "selected_decision": "",

            "ai_suggestion": ai_suggestion,

        })

    return requirements, test_cases, validation_results


# --------------------------------------------------
# 3. FIND REQUIREMENTS WITHOUT ACCEPTED TEST CASES
# --------------------------------------------------

def find_missing_requirements(
    requirements,
    validation_results
):

    original_requirement_ids = {
        str(req["requirement_id"]).strip().upper()
        for req in requirements
    }

    covered_requirement_ids = {
        str(result["requirement_id"]).strip().upper()
        for result in validation_results
        if (
            result["decision"] == "ACCEPTED"
            and str(result["requirement_id"]).strip().upper()
            in original_requirement_ids
        )
    }

    missing_requirements = [
        req for req in requirements
        if str(req["requirement_id"]).strip().upper()
        not in covered_requirement_ids
    ]

    return missing_requirements


# --------------------------------------------------
# 4. CALCULATE MATCHING PERCENTAGE
# --------------------------------------------------

def calculate_match_percentage(validation_results):

    total = len(validation_results)

    if total == 0:
        return 0

    accepted = sum(
        1 for result in validation_results
        if result["decision"] == "ACCEPTED"
    )

    return round(
        (accepted / total) * 100,
        2
    )


# --------------------------------------------------
# 5. GENERATE AI TEST CASES FOR UNCOVERED REQUIREMENTS
# --------------------------------------------------

def generate_suggestions_for_uncovered_requirements(
    missing_requirements
):

    generated_test_cases = []

    for requirement in missing_requirements:

        try:

            ai_response = generate_test_cases(
                requirement
            )

        except Exception:

            ai_response = {
                "error": (
                    "AI test-case generation is unavailable. "
                    "Please review this requirement manually."
                )
            }

        generated_test_cases.append({

            "requirement_id": requirement.get(
                "requirement_id", ""
            ),

            "requirement_description": requirement.get(
                "description", ""
            ),

            "suggestions": ai_response,

            "source": (
                "AI-generated from an uncovered requirement "
                "in the uploaded Requirements PDF"
            )

        })

    return generated_test_cases


# --------------------------------------------------
# 6. GENERATE AI REQUIREMENT SUGGESTIONS FOR REJECTED CASES
# --------------------------------------------------

def generate_requirement_suggestions_for_rejected_cases(
    requirements,
    validation_results
):

    requirement_lookup = {
        str(req["requirement_id"]).strip().upper(): req
        for req in requirements
    }

    requirement_suggestions = []

    for result in validation_results:

        if result.get("decision") != "REJECTED":
            continue

        original_id = str(
            result.get("original_requirement_id", "")
        ).strip()

        original_requirement = requirement_lookup.get(
            original_id.upper()
        )

        suggestion_data = {

            "test_case_id": result.get(
                "test_case_id", ""
            ),

            "original_requirement_id": (
                original_id or "Not Provided"
            ),

            "original_requirement_description": (
                original_requirement["description"]
                if original_requirement
                else "Requirement not found in uploaded PDF"
            ),

            "suggestion_type": "",

            "suggested_requirement_id": "",

            "suggested_requirement_description": "",

            "reason": "",

            "source": "",

            "status": ""

        }

        try:

            existing_suggestion = suggest_requirement_mapping(
                result,
                requirements
            )

            suggested_id = ""

            if existing_suggestion:

                suggested_id = str(
                    existing_suggestion.get(
                        "requirement_id", ""
                    )
                ).strip().upper()

            suggested_requirement = requirement_lookup.get(
                suggested_id
            )

            # CASE A: Existing requirement suggestion.

            if suggested_requirement:

                suggestion_data.update({

                    "suggestion_type": "EXISTING REQUIREMENT",

                    "suggested_requirement_id": (
                        suggested_requirement["requirement_id"]
                    ),

                    "suggested_requirement_description": (
                        suggested_requirement["description"]
                    ),

                    "reason": existing_suggestion.get(
                        "reason", ""
                    ),

                    "source": "Existing Requirements PDF",

                    "status": (
                        "EXISTING REQUIREMENT - AI SUGGESTED"
                    )

                })

            # CASE B: New AI-proposed requirement.

            else:

                proposed = propose_new_requirement(
                    result,
                    requirements
                )

                suggestion_data.update({

                    "suggestion_type": (
                        "NEW AI-PROPOSED REQUIREMENT"
                    ),

                    "suggested_requirement_id": (
                        "New - Not Assigned"
                    ),

                    "suggested_requirement_description": (
                        proposed.get("proposed_description", "")
                    ),

                    "reason": proposed.get("reason", ""),

                    "source": "AI-generated proposal",

                    "status": (
                        "AI-GENERATED - NOT PRESENT IN "
                        "REQUIREMENTS PDF"
                    )

                })

        except Exception:

            suggestion_data.update({

                "suggestion_type": "AI SUGGESTION UNAVAILABLE",

                "suggested_requirement_description": (
                    "AI could not generate a requirement suggestion. "
                    "Please review this test case manually."
                ),

                "reason": (
                    "AI service unavailable or response error."
                ),

                "source": "Unavailable",

                "status": "MANUAL REVIEW REQUIRED"

            })

        requirement_suggestions.append(
            suggestion_data
        )

    return requirement_suggestions


# --------------------------------------------------
# 7. GENERATE FINAL PDF REPORT
# --------------------------------------------------

def create_report(
    project,
    requirements,
    test_cases,
    validation_results,
    missing_requirements,
    analysis_mode
):

    report_folder = os.path.join(
        settings.MEDIA_ROOT,
        "reports"
    )

    os.makedirs(
        report_folder,
        exist_ok=True
    )

    report_path = os.path.join(
        report_folder,
        f"project_{project.id}_analysis.pdf"
    )

    generated_test_cases = (
        generate_suggestions_for_uncovered_requirements(
            missing_requirements
        )
    )

    requirement_suggestions = (
        generate_requirement_suggestions_for_rejected_cases(
            requirements,
            validation_results
        )
    )

    generate_analysis_report(
        file_path=report_path,
        project_name=project.project_name,
        requirements=requirements,
        test_cases=test_cases,
        validation_results=validation_results,
        missing_requirements=missing_requirements,
        generated_test_cases=generated_test_cases,
        requirement_suggestions=requirement_suggestions,
        analysis_mode=analysis_mode
    )

    return FileResponse(
        open(report_path, "rb"),
        as_attachment=True,
        filename=(
            f"{project.project_name}_Analysis_Report.pdf"
        )
    )


# --------------------------------------------------
# 8. SHOW ANALYSIS METHOD CHOICES
# --------------------------------------------------

def analyze_project(request, project_id):

    project = get_object_or_404(
        Project,
        id=project_id
    )

    return render(
        request,
        "documents/analysis_method.html",
        {
            "project": project
        }
    )


# --------------------------------------------------
# 9. LOGIC-BASED ANALYSIS
# --------------------------------------------------

def logic_based_analysis(request, project_id):

    project = get_object_or_404(
        Project,
        id=project_id
    )

    try:

        requirements, test_cases, validation_results = (
            prepare_analysis(
                project,
                include_ai=False
            )
        )

    except ValueError as error:

        return render(
            request,
            "documents/analysis_method.html",
            {
                "project": project,
                "error": str(error)
            }
        )

    missing_requirements = find_missing_requirements(
        requirements,
        validation_results
    )

    return create_report(
        project,
        requirements,
        test_cases,
        validation_results,
        missing_requirements,
        "Logic-Based"
    )


# --------------------------------------------------
# 10. USER-BASED ANALYSIS
# --------------------------------------------------

def user_based_analysis(request, project_id):

    project = get_object_or_404(
        Project,
        id=project_id
    )

    session_key = f"smarttrace_analysis_{project.id}"

    # GET: Prepare and display analysis.

    if request.method == "GET":

        try:

            requirements, test_cases, validation_results = (
                prepare_analysis(
                    project,
                    include_ai=True
                )
            )

        except ValueError as error:

            return render(
                request,
                "documents/analysis_method.html",
                {
                    "project": project,
                    "error": str(error)
                }
            )

        request.session[session_key] = {
            "requirements": requirements,
            "test_cases": test_cases,
            "validation_results": validation_results
        }

        return render(
            request,
            "documents/user_analysis.html",
            {
                "project": project,
                "validation_results": validation_results
            }
        )

    # POST: Retrieve saved analysis.

    saved_analysis = request.session.get(
        session_key
    )

    if not saved_analysis:

        return redirect(
            "user_based_analysis",
            project_id=project.id
        )

    requirements = saved_analysis["requirements"]

    test_cases = saved_analysis["test_cases"]

    validation_results = saved_analysis["validation_results"]

    # Collect user decisions.

    for result in validation_results:

        index = result["index"]

        result["selected_decision"] = request.POST.get(
            f"decision_{index}",
            ""
        )

    # Validate all decisions.

    for result in validation_results:

        selected_decision = result["selected_decision"]

        if selected_decision not in [
            "ACCEPTED",
            "REJECTED"
        ]:

            return render(
                request,
                "documents/user_analysis.html",
                {
                    "project": project,
                    "validation_results": validation_results,
                    "error": (
                        "Please select ACCEPTED or REJECTED "
                        "for every test case."
                    )
                }
            )

        result["decision"] = selected_decision

    # Apply accepted AI-suggested existing mappings.

    requirement_lookup = {
        req["requirement_id"]: req["description"]
        for req in requirements
    }

    for result in validation_results:

        suggestion = result.get("ai_suggestion")

        if (
            result["decision"] == "ACCEPTED"
            and isinstance(suggestion, dict)
            and suggestion.get("type")
            == "EXISTING REQUIREMENT SUGGESTION"
        ):

            suggested_id = suggestion["requirement_id"]

            result["requirement_id"] = suggested_id

            result["requirement_description"] = (
                requirement_lookup.get(
                    suggested_id,
                    result["requirement_description"]
                )
            )

    # AI-proposed requirements are not added to
    # the original uploaded requirements.

    missing_requirements = find_missing_requirements(
        requirements,
        validation_results
    )

    matching_percentage = calculate_match_percentage(
        validation_results
    )

    for result in validation_results:

        result["matching_percentage"] = matching_percentage

    # Remove saved session after successful submission.

    request.session.pop(
        session_key,
        None
    )

    return create_report(
        project,
        requirements,
        test_cases,
        validation_results,
        missing_requirements,
        "User-Based"
    )


# --------------------------------------------------
# 11. VIEW UPLOADED PDF
# --------------------------------------------------

def view_document(request, document_id):

    document = get_object_or_404(
        UploadedDocument,
        id=document_id
    )

    pdf_file = document.file.open("rb")

    return FileResponse(
        pdf_file,
        content_type="application/pdf",
        as_attachment=False
    )


# --------------------------------------------------
# 12. UPDATE UPLOADED PDF
# --------------------------------------------------

@require_POST
def update_document(request, document_id):

    document = get_object_or_404(
        UploadedDocument,
        id=document_id
    )

    new_file = request.FILES.get("file")

    if not new_file:
        return redirect("upload_documents")

    if not new_file.name.lower().endswith(".pdf"):
        return redirect("upload_documents")

    old_file_name = document.file.name

    document.file = new_file
    document.save()

    document.file.storage.delete(
        old_file_name
    )

    return redirect("upload_documents")


# --------------------------------------------------
# 13. DELETE UPLOADED PDF
# --------------------------------------------------

@require_POST
def delete_document(request, document_id):

    document = get_object_or_404(
        UploadedDocument,
        id=document_id
    )

    document.file.delete(save=False)

    document.delete()

    return redirect("upload_documents")


# --------------------------------------------------
# 14. DELETE ENTIRE PROJECT
# --------------------------------------------------

@require_POST
def delete_project(request, project_id):

    project = get_object_or_404(
        Project,
        id=project_id
    )

    for document in project.documents.all():

        document.file.delete(save=False)

    project.delete()

    return redirect("upload_documents")
