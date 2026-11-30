
import re
import pymupdf


# =========================================================
# 1. EXTRACT REQUIREMENT IDs
# =========================================================

def extract_requirement_ids(text):
    return list(dict.fromkeys(
        re.findall(r"\bREQ-\d+\b", text, re.IGNORECASE)
    ))


# =========================================================
# 2. EXTRACT TEST CASE IDs
# =========================================================

def extract_test_case_ids(text):
    return list(dict.fromkeys(
        re.findall(r"\bTC-\d+\b", text, re.IGNORECASE)
    ))


# =========================================================
# 3. COMMON PDF TEXT READER
# =========================================================

def read_pdf_text(file_path):

    with pymupdf.open(file_path) as pdf:
        text = "\n".join(
            page.get_text() for page in pdf
        )

    return text.replace("\r\n", "\n").replace("\r", "\n")


# =========================================================
# 4. EXTRACT REQUIREMENTS FROM PDF
# =========================================================

def extract_requirements(file_path):

    text = read_pdf_text(file_path)

    # Ignore the summary table
    detailed_match = re.search(
        r"Detailed Functional Requirements",
        text,
        re.IGNORECASE
    )

    if detailed_match:
        text = text[detailed_match.end():]

    # Remove page footer
    text = re.sub(
        r"Smart Hospital Patient Monitoring System\s*[—-]\s*SRS\s*Page\s*\d+\s*of\s*\d+",
        "",
        text,
        flags=re.IGNORECASE
    )

    # Split requirement blocks
    blocks = re.split(
        r"(?=Requirement ID\s*:\s*REQ-\d+)",
        text,
        flags=re.IGNORECASE
    )

    field_labels = [
        "Requirement ID",
        "Requirement Title",
        "Title",
        "Requirement Description",
        "Description",
        "Priority",
        "Category"
    ]

    label_pattern = re.compile(
        r"^[ \t]*("
        + "|".join(
            re.escape(label)
            for label in sorted(field_labels, key=len, reverse=True)
        )
        + r")[ \t]*:",
        re.IGNORECASE | re.MULTILINE
    )

    requirements = []

    for block in blocks:

        id_match = re.search(
            r"Requirement ID\s*:\s*(REQ-\d+)",
            block,
            re.IGNORECASE
        )

        if not id_match:
            continue

        requirement_id = id_match.group(1).upper()

        # Find all fields and their positions
        matches = list(label_pattern.finditer(block))

        extracted = {}

        for index, match in enumerate(matches):

            label = match.group(1).strip().lower()

            start = match.end()

            if index + 1 < len(matches):
                end = matches[index + 1].start()
            else:
                end = len(block)

            value = block[start:end]

            extracted[label] = " ".join(
                value.split()
            ).strip()

        title = (
            extracted.get("requirement title")
            or extracted.get("title")
            or ""
        )

        description = (
            extracted.get("requirement description")
            or extracted.get("description")
            or ""
        )

        priority = extracted.get("priority", "")
        category = extracted.get("category", "")

        requirements.append({

            "requirement_id": requirement_id,

            "title": title,

            "description": description,

            "priority": priority,

            "category": category
        })

    return requirements


# =========================================================
# 5. EXTRACT TEST CASES FROM PDF
# =========================================================

def extract_test_cases_from_pdf(file_path):

    text = read_pdf_text(file_path)

    # Remove page footer
    text = re.sub(
        r"Smart Hospital Patient Monitoring System\s*[—-]\s*Test Cases\s*Page\s*\d+\s*of\s*\d+",
        "",
        text,
        flags=re.IGNORECASE
    )

    # Start from detailed test cases
    detailed_match = re.search(
        r"Detailed Test Cases",
        text,
        re.IGNORECASE
    )

    if detailed_match:
        text = text[detailed_match.end():]

    # Split individual test cases
    blocks = re.split(
        r"(?=Test Case ID\s*:\s*TC-\d+)",
        text,
        flags=re.IGNORECASE
    )

    field_labels = [
        "Test Case ID",
        "Test Case Title",
        "Test Case Type",
        "Linked Requirement ID",
        "Linked Requirement",
        "Test Objective",
        "Objective",
        "Preconditions",
        "Precondition",
        "Test Steps",
        "Steps",
        "Expected Result",
        "Test Type",
        "Title"
    ]

    label_pattern = re.compile(
        r"^[ \t]*("
        + "|".join(
            re.escape(label)
            for label in sorted(field_labels, key=len, reverse=True)
        )
        + r")[ \t]*:",
        re.IGNORECASE | re.MULTILINE
    )

    test_cases = []

    for block in blocks:

        id_match = re.search(
            r"Test Case ID\s*:\s*(TC-\d+)",
            block,
            re.IGNORECASE
        )

        if not id_match:
            continue

        test_case_id = id_match.group(1).upper()

        matches = list(label_pattern.finditer(block))

        extracted = {}

        for index, match in enumerate(matches):

            label = match.group(1).strip().lower()

            start = match.end()

            if index + 1 < len(matches):
                end = matches[index + 1].start()
            else:
                end = len(block)

            value = block[start:end]

            extracted[label] = " ".join(
                value.split()
            ).strip()

        title = (
            extracted.get("title")
            or extracted.get("test case title")
            or ""
        )

        test_type = (
            extracted.get("test case type")
            or extracted.get("test type")
            or ""
        )

        linked_requirement = (
            extracted.get("linked requirement")
            or extracted.get("linked requirement id")
            or ""
        )

        objective = (
            extracted.get("objective")
            or extracted.get("test objective")
            or ""
        )

        preconditions = (
            extracted.get("preconditions")
            or extracted.get("precondition")
            or ""
        )

        test_steps = (
            extracted.get("test steps")
            or extracted.get("steps")
            or ""
        )

        expected_result = extracted.get(
            "expected result",
            ""
        )

        requirement_match = re.search(
            r"\bREQ-\d+\b",
            linked_requirement,
            re.IGNORECASE
        )

        if requirement_match:
            linked_requirement = requirement_match.group(0).upper()
        else:
            linked_requirement = ""

        test_cases.append({

            "test_case_id": test_case_id,

            "title": title,
            "test_case_title": title,

            "test_type": test_type,
            "type": test_type,

            "linked_requirement": linked_requirement,

            "objective": objective,
            "description": objective,
            "test_case_description": objective,

            "preconditions": preconditions,

            "test_steps": test_steps,
            "steps": test_steps,

            "expected_result": expected_result
        })

    return test_cases
