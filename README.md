# grade-processor: a serverless grade calculator on AWS Lambda

Source code for the paper *A Serverless Grade-Processing Function on AWS Lambda: Design
and Evaluation* (Group 6, University of Economics Ho Chi Minh City).

The function reads a student's course list in JSON, validates every field and returns
the credit-weighted average score, a classification and the list of failed courses.
Invalid input returns HTTP status 400 with a message that names the wrong field.

## Files

| File | Purpose |
|---|---|
| `lambda_function.py` | Lambda handler (Python 3.12, standard library only) |
| `test_lambda_function.py` | 12 unit tests |
| `events/valid.json` | Valid input: 4 courses, 10 credits, average 7.35 |
| `events/invalid_score.json` | Invalid input: score of 12 |
| `events/missing_courses.json` | Invalid input: no course list |

## Run the tests

```bash
python -m unittest -v
```

## Deploy

1. Create a Lambda function with the Python 3.12 runtime (x86_64, 128 MB, timeout 3 s).
   Use an execution role that has only the `AWSLambdaBasicExecutionRole` policy.
2. Package and upload the code:

   ```bash
   zip function.zip lambda_function.py
   ```

3. Set the handler to `lambda_function.lambda_handler`.
4. In the **Test** tab, paste one of the files in `events/` and run it. Logs appear in
   the CloudWatch log group `/aws/lambda/<function-name>`.

## Example

Input (`events/valid.json`) returns:

```json
{
  "student_id": "SV001",
  "course_count": 4,
  "total_credits": 10,
  "weighted_average": 7.35,
  "classification": "Good",
  "failed_courses": ["Statistics"]
}
```

The classification bands are illustrative and do not follow an official university
regulation.
