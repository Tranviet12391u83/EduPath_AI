(() => {
    "use strict";

    if (location.origin !== "http://127.0.0.1:5519") {
        throw new Error("Invalid sandbox origin");
    }

    const catalog = window.EduPathProfileCatalogV25;

    if (!catalog) {
        throw new Error("Catalog unavailable");
    }

    const params = new URLSearchParams(location.search);

    const major = params.get("major") || "MECH";

    const studentId =
        params.get("student") || "98000001";

    if (!/^980000\d{2}$/.test(studentId)) {
        throw new Error("Invalid synthetic student");
    }

    if (
        !catalog.isSupported(major) ||
        catalog.getMajorId(major) !== major
    ) {
        throw new Error("Invalid synthetic major");
    }

    const profile = Object.freeze({
        version: 1,
        studentId,
        major,
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString()
    });

    sessionStorage.setItem(
        "edupath_active_student_v1",
        studentId
    );

    window.EduPathStudentProfile = Object.freeze({
        load: () => ({...profile}),
        hasProfile: () => true,
        getMajor: () => profile.major
    });

    window.EduPathSandbox = Object.freeze({
        ready: true,
        synthetic: true,
        studentId,
        major,
        productionBackend: false
    });

    console.log("PASS - Synthetic profile initialized");
    console.log("Major:", major);
    console.log("Student:", studentId);
})();
