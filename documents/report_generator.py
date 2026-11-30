
from datetime import datetime

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether
)

from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle
)

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from xml.sax.saxutils import escape


def generate_analysis_report(
    file_path,
    project_name,
    requirements,
    test_cases,
    validation_results,
    missing_requirements,
    generated_test_cases,
    requirement_suggestions,
    analysis_mode="Logic-Based"
):

    # --------------------------------------------------
    # 1. PDF SETTINGS
    # --------------------------------------------------

    document = SimpleDocTemplate(
        file_path,
        pagesize=A4,
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=17 * mm
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=21,
        leading=26,
        textColor=colors.HexColor("#17365D"),
        alignment=1,
        spaceAfter=6
    )

    subtitle_style = ParagraphStyle(
        "Subtitle",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        alignment=1,
        textColor=colors.HexColor("#64748B"),
        spaceAfter=16
    )

    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=17,
        textColor=colors.HexColor("#17365D"),
        spaceBefore=14,
        spaceAfter=8,
        keepWithNext=True
    )

    subheading_style = ParagraphStyle(
        "SubHeading",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#334155"),
        spaceBefore=7,
        spaceAfter=5,
        keepWithNext=True
    )

    normal_style = ParagraphStyle(
        "ReportText",
        parent=styles["Normal"],
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#334155"),
        spaceAfter=6
    )

    cell_style = ParagraphStyle(
        "TableCell",
        parent=styles["Normal"],
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#334155"),
        wordWrap="CJK"
    )

    header_style = ParagraphStyle(
        "TableHeader",
        parent=cell_style,
        fontName="Helvetica-Bold",
        textColor=colors.white,
        alignment=1
    )

    content = []

    # --------------------------------------------------
    # 2. HELPER FUNCTIONS
    # --------------------------------------------------

    def safe(value):

        return escape(
            str(value if value is not None else "")
        )

    def para(value, style=cell_style):

        if isinstance(value, dict):
            value = str(value)

        if isinstance(value, list):
            value = "\n".join(str(item) for item in value)

        return Paragraph(
            safe(value).replace("\n", "<br/>"),
            style
        )

    def add_heading(text):

        content.append(
            Paragraph(
                safe(text),
                heading_style
            )
        )

    def make_table(data, widths):

        table = Table(
            data,
            colWidths=widths,
            repeatRows=1,
            hAlign="LEFT"
        )

        table.setStyle(TableStyle([

            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.HexColor("#17365D")
            ),

            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.4,
                colors.HexColor("#CBD5E1")
            ),

            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "TOP"
            ),

            (
                "LEFTPADDING",
                (0, 0),
                (-1, -1),
                6
            ),

            (
                "RIGHTPADDING",
                (0, 0),
                (-1, -1),
                6
            ),

            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                6
            ),

            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                6
            ),

            (
                "ROWBACKGROUNDS",
                (0, 1),
                (-1, -1),
                [
                    colors.white,
                    colors.HexColor("#F1F5F9")
                ]
            )

        ]))

        return table

    def add_detail(label, value):

        content.append(
            Paragraph(
                f"<b>{safe(label)}:</b> {safe(value)}",
                normal_style
            )
        )

    # --------------------------------------------------
    # 3. PROJECT DETAILS
    # --------------------------------------------------

    content.append(
        Paragraph(
            "SMARTTRACE",
            title_style
        )
    )

    content.append(
        Paragraph(
            "Requirements Traceability and Verification Analysis Report",
            subtitle_style
        )
    )

    details_data = [

        [
            para("Project Name"),
            para(project_name)
        ],

        [
            para("Report Date"),
            para(datetime.now().strftime("%d %B %Y"))
        ],

        [
            para("Analysis Mode"),
            para(analysis_mode)
        ]

    ]

    details_table = Table(
        details_data,
        colWidths=[110, 400]
    )

    details_table.setStyle(TableStyle([

        (
            "BACKGROUND",
            (0, 0),
            (0, -1),
            colors.HexColor("#E2E8F0")
        ),

        (
            "FONTNAME",
            (0, 0),
            (0, -1),
            "Helvetica-Bold"
        ),

        (
            "GRID",
            (0, 0),
            (-1, -1),
            0.4,
            colors.HexColor("#CBD5E1")
        ),

        (
            "VALIGN",
            (0, 0),
            (-1, -1),
            "MIDDLE"
        ),

        (
            "LEFTPADDING",
            (0, 0),
            (-1, -1),
            7
        ),

        (
            "RIGHTPADDING",
            (0, 0),
            (-1, -1),
            7
        ),

        (
            "TOPPADDING",
            (0, 0),
            (-1, -1),
            7
        ),

        (
            "BOTTOMPADDING",
            (0, 0),
            (-1, -1),
            7
        )

    ]))

    content.append(details_table)

    # --------------------------------------------------
    # 4. CALCULATE ANALYSIS SUMMARY
    # --------------------------------------------------

    total_requirements = len(requirements)
    total_test_cases = len(test_cases)

    accepted_count = sum(
        1 for result in validation_results
        if result.get("decision") == "ACCEPTED"
    )

    rejected_count = sum(
        1 for result in validation_results
        if result.get("decision") == "REJECTED"
    )

    original_ids = {
        str(req.get("requirement_id", "")).strip().upper()
        for req in requirements
    }

    linked_count = sum(
        1 for result in validation_results
        if str(
            result.get("original_requirement_id", "")
        ).strip().upper() in original_ids
    )

    unlinked_count = total_test_cases - linked_count

    covered_ids = set()

    for result in validation_results:

        if result.get("decision") != "ACCEPTED":
            continue

        requirement_id = str(
            result.get("requirement_id", "")
        ).strip().upper()

        if requirement_id in original_ids:
            covered_ids.add(requirement_id)

    covered_count = len(covered_ids)

    uncovered_count = total_requirements - covered_count

    coverage = (
        covered_count / total_requirements * 100
        if total_requirements else 0
    )

    # --------------------------------------------------
    # 5. ANALYSIS SUMMARY
    # --------------------------------------------------

    add_heading("1. Analysis Summary")

    summary_data = [

        [
            Paragraph("Metric", header_style),
            Paragraph("Result", header_style)
        ],

        [
            para("Total Requirements"),
            para(total_requirements)
        ],

        [
            para("Total Test Cases"),
            para(total_test_cases)
        ],

        [
            para("Linked Test Cases"),
            para(linked_count)
        ],

        [
            para("Unlinked / Invalid Test Cases"),
            para(unlinked_count)
        ],

        [
            para("Accepted Test Cases"),
            para(accepted_count)
        ],

        [
            para("Rejected Test Cases"),
            para(rejected_count)
        ],

        [
            para("Covered Requirements"),
            para(covered_count)
        ],

        [
            para("Uncovered Requirements"),
            para(uncovered_count)
        ],

        [
            para("Requirement Coverage"),
            para(f"{coverage:.2f}%")
        ]

    ]

    content.append(
        make_table(
            summary_data,
            [300, 210]
        )
    )

    # --------------------------------------------------
    # 6. TEST CASE ANALYSIS
    # --------------------------------------------------

    add_heading("2. Test Case Analysis")

    content.append(
        Paragraph(
            "Each test case is evaluated against its original "
            "linked requirement. A similarity score above 50% "
            "is ACCEPTED. A score of 50% or below is REJECTED.",
            normal_style
        )
    )

    test_data = [

        [
            Paragraph("Test Case ID", header_style),
            Paragraph("Original Requirement", header_style),
            Paragraph("Test Case Description", header_style),
            Paragraph("Similarity", header_style),
            Paragraph("Result", header_style)
        ]

    ]

    for result in validation_results:

        test_data.append([

            para(result.get("test_case_id", "")),

            para(result.get("original_requirement_id", "Not Provided")),

            para(result.get("description", "")),

            para(f"{result.get('similarity', 0)}%"),

            para(result.get("decision", ""))

        ])

    if len(test_data) == 1:

        test_data.append([
            para("-"),
            para("-"),
            para("No test cases found"),
            para("-"),
            para("-")
        ])

    content.append(
        make_table(
            test_data,
            [65, 85, 205, 65, 90]
        )
    )

    # --------------------------------------------------
    # 7. REQUIREMENT COVERAGE
    # --------------------------------------------------

    add_heading("3. Requirement Coverage")

    content.append(
        Paragraph(
            f"{covered_count} out of {total_requirements} "
            f"requirements are covered. "
            f"{uncovered_count} requirements need further testing.",
            normal_style
        )
    )

    coverage_data = [

        [
            Paragraph("Requirement ID", header_style),
            Paragraph("Requirement Description", header_style),
            Paragraph("Status", header_style)
        ]

    ]

    for requirement in requirements:

        requirement_id = str(
            requirement.get("requirement_id", "")
        ).strip().upper()

        status = (
            "COVERED"
            if requirement_id in covered_ids
            else "NOT COVERED"
        )

        coverage_data.append([

            para(requirement_id),

            para(requirement.get("description", "")),

            para(status)

        ])

    if len(coverage_data) == 1:

        coverage_data.append([
            para("-"),
            para("No requirements found"),
            para("-")
        ])

    content.append(
        make_table(
            coverage_data,
            [90, 300, 120]
        )
    )

    # --------------------------------------------------
    # 8. AI TEST CASES FOR UNCOVERED REQUIREMENTS
    # --------------------------------------------------

    add_heading("4. AI-Generated Test Cases for Uncovered Requirements")

    content.append(
        Paragraph(
            "SmartTrace generates possible positive and negative "
            "test cases for requirements that do not have accepted "
            "test-case coverage. These are AI suggestions and "
            "must be reviewed before use.",
            normal_style
        )
    )

    if generated_test_cases:

        for index, item in enumerate(
            generated_test_cases,
            start=1
        ):

            suggestion_content = []

            suggestion_content.append(
                Paragraph(
                    f"Uncovered Requirement {index}: "
                    f"{safe(item.get('requirement_id', ''))}",
                    subheading_style
                )
            )

            suggestion_content.append(
                para(
                    item.get("requirement_description", ""),
                    normal_style
                )
            )

            suggestion_content.append(
                Paragraph(
                    "<b>Source:</b> AI-generated from the "
                    "uncovered requirement in the uploaded "
                    "Requirements PDF.",
                    normal_style
                )
            )

            suggestions = item.get("suggestions", {})

            if isinstance(suggestions, dict):

                positive = suggestions.get(
                    "positive_test_case"
                )

                negative = suggestions.get(
                    "negative_test_case"
                )

                if positive:

                    suggestion_content.append(
                        Paragraph(
                            "Positive Test Case",
                            subheading_style
                        )
                    )

                    if isinstance(positive, dict):

                        suggestion_content.append(
                            para(
                                "Title: " + str(
                                    positive.get("title", "")
                                ),
                                normal_style
                            )
                        )

                        suggestion_content.append(
                            para(
                                "Steps: " + str(
                                    positive.get("steps", "")
                                ),
                                normal_style
                            )
                        )

                        suggestion_content.append(
                            para(
                                "Expected Result: " + str(
                                    positive.get("expected_result", "")
                                ),
                                normal_style
                            )
                        )

                    else:

                        suggestion_content.append(
                            para(positive, normal_style)
                        )

                if negative:

                    suggestion_content.append(
                        Paragraph(
                            "Negative Test Case",
                            subheading_style
                        )
                    )

                    if isinstance(negative, dict):

                        suggestion_content.append(
                            para(
                                "Title: " + str(
                                    negative.get("title", "")
                                ),
                                normal_style
                            )
                        )

                        suggestion_content.append(
                            para(
                                "Steps: " + str(
                                    negative.get("steps", "")
                                ),
                                normal_style
                            )
                        )

                        suggestion_content.append(
                            para(
                                "Expected Result: " + str(
                                    negative.get("expected_result", "")
                                ),
                                normal_style
                            )
                        )

                    else:

                        suggestion_content.append(
                            para(negative, normal_style)
                        )

                if not positive and not negative:

                    raw_response = suggestions.get(
                        "raw_response",
                        suggestions.get(
                            "error",
                            str(suggestions)
                        )
                    )

                    suggestion_content.append(
                        para(
                            "AI Response: " + str(raw_response),
                            normal_style
                        )
                    )

            else:

                suggestion_content.append(
                    para(suggestions, normal_style)
                )

            content.append(
                KeepTogether(suggestion_content)
            )

            content.append(Spacer(1, 7))

    else:

        content.append(
            Paragraph(
                "No uncovered requirements were found. "
                "Therefore, no additional AI test cases were generated.",
                normal_style
            )
        )

    # --------------------------------------------------
    # 9. AI REQUIREMENT SUGGESTIONS FOR REJECTED TEST CASES
    # --------------------------------------------------

    add_heading("5. AI-Based Requirement Suggestions for Rejected Test Cases")

    content.append(
        Paragraph(
            "For every rejected test case, SmartTrace checks whether "
            "an existing requirement from the uploaded Requirements "
            "PDF is suitable. If none is suitable, AI proposes a "
            "possible new requirement. These suggestions do not "
            "automatically modify the original Requirements PDF.",
            normal_style
        )
    )

    if requirement_suggestions:

        for index, item in enumerate(
            requirement_suggestions,
            start=1
        ):

            suggestion_content = []

            suggestion_content.append(
                Paragraph(
                    f"Rejected Test Case {index}: "
                    f"{safe(item.get('test_case_id', ''))}",
                    subheading_style
                )
            )

            suggestion_content.append(
                para(
                    "Original Requirement: " +
                    str(item.get("original_requirement_id", "")),
                    normal_style
                )
            )

            suggestion_content.append(
                para(
                    "Original Requirement Description: " +
                    str(
                        item.get(
                            "original_requirement_description",
                            ""
                        )
                    ),
                    normal_style
                )
            )

            suggestion_content.append(
                para(
                    "AI Suggestion Type: " +
                    str(item.get("suggestion_type", "")),
                    normal_style
                )
            )

            suggestion_content.append(
                para(
                    "Suggested Requirement ID: " +
                    str(item.get("suggested_requirement_id", "")),
                    normal_style
                )
            )

            suggestion_content.append(
                para(
                    "Suggested Requirement: " +
                    str(
                        item.get(
                            "suggested_requirement_description",
                            ""
                        )
                    ),
                    normal_style
                )
            )

            suggestion_content.append(
                para(
                    "Reason: " +
                    str(item.get("reason", "")),
                    normal_style
                )
            )

            suggestion_content.append(
                para(
                    "Source: " +
                    str(item.get("source", "")),
                    normal_style
                )
            )

            suggestion_content.append(
                para(
                    "Status: " +
                    str(item.get("status", "")),
                    normal_style
                )
            )

            content.append(
                KeepTogether(suggestion_content)
            )

            content.append(Spacer(1, 7))

    else:

        content.append(
            Paragraph(
                "No rejected test cases were available for "
                "AI requirement suggestions.",
                normal_style
            )
        )

    # --------------------------------------------------
    # 10. CONCLUSION
    # --------------------------------------------------

    add_heading("6. Conclusion")

    conclusion = (
        f"SmartTrace analysed {total_test_cases} test cases "
        f"against {total_requirements} original requirements. "
        f"{accepted_count} test cases were accepted and "
        f"{rejected_count} were rejected. "
        f"The calculated requirement coverage is "
        f"{coverage:.2f}%. "
        f"{uncovered_count} requirements remain uncovered. "
        "AI-generated test cases and requirement suggestions "
        "are proposals and should be reviewed before implementation."
    )

    content.append(
        Paragraph(
            safe(conclusion),
            normal_style
        )
    )

    # --------------------------------------------------
    # 11. PAGE NUMBER
    # --------------------------------------------------

    def add_page_number(canvas, doc):

        canvas.saveState()

        canvas.setFont("Helvetica", 8)

        canvas.setFillColor(
            colors.HexColor("#64748B")
        )

        canvas.drawString(
            15 * mm,
            8 * mm,
            "SmartTrace | Analysis Report"
        )

        canvas.drawRightString(
            A4[0] - 15 * mm,
            8 * mm,
            f"Page {doc.page}"
        )

        canvas.restoreState()

    # --------------------------------------------------
    # 12. BUILD PDF
    # --------------------------------------------------

    document.build(
        content,
        onFirstPage=add_page_number,
        onLaterPages=add_page_number
    )
