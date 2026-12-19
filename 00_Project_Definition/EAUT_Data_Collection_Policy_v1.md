# EAUT DATA COLLECTION POLICY V1

## 1. Research purpose
Collect academic indicators for EduPath AI EAUT Edition.
The dataset supports exploratory student clustering.

## 2. Supported majors
- IT
- THERMAL

## 3. Dataset fields
- student_id
- major
- semester
- gpa_4
- credits_earned
- credits_expected
- study_hours_per_week
- attendance_rate
- data_source
- consent_status

## 4. Privacy
- Do not collect names in the analysis dataset.
- Do not collect personal emails or phone numbers.
- Do not use actual university student IDs.
- Generate random, non-identifying student IDs.
- Restrict access to raw research data.
- Do not publish row-level student records.

## 5. Consent
- Participation must be voluntary.
- Explain research purpose before collection.
- Explain how data will be used and stored.
- Allow participants to decline.
- Provide a withdrawal contact and procedure.
- Obtain consent before collecting academic data.
- Only consent_status=yes can be training eligible.

## 6. Data source
- real: collected from consenting participants.
- synthetic: artificially generated test data.
- unknown: source not verified.

Synthetic and unknown data are excluded from
official EAUT K-Means training.

## 7. Validation
- Validate numeric ranges.
- Validate major codes.
- Validate source and consent.
- Quarantine all duplicate student IDs.
- Exclude invalid records from training.

## 8. Data quality
- Define a consistent observation period.
- Standardize the credits_expected calculation.
- Document attendance measurement.
- Document study-hours measurement.
- Do not fabricate missing values.

## 9. Research limitations
- Clusters describe patterns, not diagnoses.
- Results must not automatically determine grades,
  scholarships or academic sanctions.
- Assess representativeness and possible bias.

## 10. Model separation
- Preserve original UCI K-Means.
- Preserve original UCI risk model.
- Train EAUT K-Means separately.
- Keep IT and THERMAL labels for analysis.

## 11. Pending decisions before real collection
- Research supervisor approval.
- Final consent notice and withdrawal process.
- Data retention and deletion schedule.
- Access permissions.
- Credits_expected definition for each major.
- Minimum data quality requirements.