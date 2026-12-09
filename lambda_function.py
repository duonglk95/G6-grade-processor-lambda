"""AWS Lambda function: compute a credit-weighted grade average from JSON input.

Runtime: Python 3.12 or later, standard library only.
Handler: lambda_function.lambda_handler
"""

import base64
import json
import logging
import math

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Cold-start marker: module code runs once per execution environment.
_is_cold_start = True

# Illustrative bands on a 10-point scale (not an official university regulation).
CLASSIFICATION = [
    (9.0, "Excellent"),
    (8.0, "Very good"),
    (7.0, "Good"),
    (5.0, "Average"),
    (0.0, "Below average"),
]


class ValidationError(ValueError):
    """The input JSON does not match the expected structure."""


def _is_number(value):
    # bool is a subclass of int in Python, so it has to be excluded explicitly.
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def parse_event(event):
    """Accept a direct JSON event or an HTTP event that carries a JSON body."""
    if not isinstance(event, dict):
        raise ValidationError("Input must be a JSON object")
    if "body" not in event:
        return event

    body = event["body"] or ""
    try:
        if event.get("isBase64Encoded"):
            body = base64.b64decode(body).decode("utf-8")
        payload = json.loads(body)
    except (TypeError, ValueError) as exc:
        raise ValidationError("Request body is not valid JSON") from exc
    if not isinstance(payload, dict):
        raise ValidationError("Input must be a JSON object")
    return payload


def validate(payload):
    student_id = payload.get("student_id")
    if not isinstance(student_id, str) or not student_id.strip():
        raise ValidationError("'student_id' must be a non-empty string")

    courses = payload.get("courses")
    if not isinstance(courses, list) or not courses:
        raise ValidationError("'courses' must be a non-empty list")

    for i, course in enumerate(courses):
        if not isinstance(course, dict):
            raise ValidationError(f"courses[{i}] must be an object")
        if not isinstance(course.get("name"), str) or not course["name"].strip():
            raise ValidationError(f"courses[{i}].name must be a non-empty string")
        if not _is_number(course.get("credits")) or course["credits"] <= 0:
            raise ValidationError(f"courses[{i}].credits must be a positive number")
        if not _is_number(course.get("score")) or not 0 <= course["score"] <= 10:
            raise ValidationError(f"courses[{i}].score must be between 0 and 10")

    return student_id.strip(), courses


def summarize(student_id, courses):
    total_credits = sum(c["credits"] for c in courses)
    average = sum(c["credits"] * c["score"] for c in courses) / total_credits
    average = round(average, 2)
    label = next(name for floor, name in CLASSIFICATION if average >= floor)
    return {
        "student_id": student_id,
        "course_count": len(courses),
        "total_credits": total_credits,
        "weighted_average": average,
        "classification": label,
        "failed_courses": [c["name"] for c in courses if c["score"] < 5],
    }


def _response(status, body):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body, ensure_ascii=False),
    }


def _log(level, message, **fields):
    logger.log(level, json.dumps({"message": message, **fields}))


def lambda_handler(event, context):
    global _is_cold_start
    cold_start, _is_cold_start = _is_cold_start, False
    request_id = getattr(context, "aws_request_id", "local")

    try:
        student_id, courses = validate(parse_event(event))
    except ValidationError as exc:
        _log(logging.WARNING, "invalid_input", request_id=request_id,
             cold_start=cold_start, error=str(exc))
        return _response(400, {"error": str(exc)})

    result = summarize(student_id, courses)
    # Scores and student identifiers are deliberately kept out of the log.
    _log(logging.INFO, "processed", request_id=request_id,
         cold_start=cold_start, course_count=result["course_count"])
    return _response(200, result)
