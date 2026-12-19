(() => {
    "use strict";

    function getActiveProfile() {
        const profile =
            window.EduPathStudentProfile?.load?.();

        if (!profile?.studentId || !profile?.major) {
            throw new Error("Active student profile unavailable");
        }

        return profile;
    }

    function getStorageKey(profile) {
        return "edupath_academic_v2_" +
            encodeURIComponent(profile.studentId) +
            "_" + profile.major;
    }

    function getCurrentRecord() {
        const profile = getActiveProfile();
        const key = getStorageKey(profile);
        const raw = localStorage.getItem(key);

        if (!raw) {
            throw new Error("No V2 academic record found");
        }

        const parsed = JSON.parse(raw);

        // Support direct records or {data: ...} envelopes.
        const record = parsed?.data ?? parsed;

        if (!record || typeof record !== "object" ||
            Array.isArray(record)) {
            throw new Error("Invalid V2 record");
        }

        if (
            String(record.student_id) !==
            String(profile.studentId)
        ) {
            throw new Error("Student ID mismatch");
        }

        if (
            String(record.major) !==
            String(profile.major)
        ) {
            throw new Error("Major mismatch");
        }

        return record;
    }

    function prepareCSV() {
        const exporter = window.EduPathV2CSVExporter;

        if (!exporter) {
            throw new Error("CSV exporter unavailable");
        }

        const record = getCurrentRecord();

        exporter.validateStructure(record);

        return exporter.toCSV([record]);
    }

    function downloadCSV() {
        const profile = getActiveProfile();

        const confirmed = window.confirm(
            "Xuất dữ liệu học thuật v2 của hồ sơ hiện tại " +
            "thành CSV?\n\n" +
            "Tệp có thể chứa thông tin cá nhân. " +
            "Chỉ lưu và chia sẻ khi được phép."
        );

        if (!confirmed) {
            return false;
        }

        const csv = prepareCSV();

        const blob = new Blob([csv], {
            type: "text/csv;charset=utf-8"
        });

        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");

        // Use a fixed filename; avoid putting student IDs
        // or other personal information in the filename.
        link.download = "eaut_academic_v2_export.csv";
        link.href = url;

        document.body.appendChild(link);
        link.click();
        link.remove();

        setTimeout(() => URL.revokeObjectURL(url), 1000);

        return true;
    }

    window.EduPathV2CSVExportController = Object.freeze({
        getCurrentRecord,
        prepareCSV,
        downloadCSV
    });

    console.log("[EAUT V2] CSV export controller ready");
})();
