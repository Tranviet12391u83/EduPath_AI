(() => {
    "use strict";

    const COLUMNS = [
        "student_id",
        "major",
        "semester",
        "academic_year",
        "assessment_date",
        "gpa_4",
        "credits_earned",
        "credits_expected",
        "failed_courses",
        "academic_warning",
        "study_hours_per_week",
        "attendance_rate",
        "data_source",
        "consent_status"
    ];

    function escapeCSV(value) {
        const text = String(value);

        if (/^[=+\-@\t\r]/.test(text)) {
            throw new Error(
                "Potential spreadsheet formula detected"
            );
        }

        if (/[",\r\n]/.test(text)) {
            return '"' + text.replace(/"/g, '""') + '"';
        }

        return text;
    }

    function validateStructure(record) {
        if (!record || typeof record !== "object" ||
            Array.isArray(record)) {
            throw new Error("Invalid record object");
        }

        for (const column of COLUMNS) {
            if (!Object.prototype.hasOwnProperty.call(
                record, column
            )) {
                throw new Error("Missing field: " + column);
            }

            const value = record[column];

            if (
                value === null ||
                value === undefined ||
                String(value).trim() === ""
            ) {
                throw new Error("Empty field: " + column);
            }
        }

        return true;
    }

    function toCSV(records) {
        if (!Array.isArray(records) || records.length === 0) {
            throw new Error("No records to export");
        }

        const rows = [COLUMNS.join(",")];

        for (const record of records) {
            validateStructure(record);

            rows.push(
                COLUMNS.map(column =>
                    escapeCSV(record[column])
                ).join(",")
            );
        }

        return rows.join("\r\n") + "\r\n";
    }

    window.EduPathV2CSVExporter = Object.freeze({
        columns: Object.freeze([...COLUMNS]),
        validateStructure,
        toCSV
    });

    console.log("[EAUT V2] CSV exporter ready");
})();
